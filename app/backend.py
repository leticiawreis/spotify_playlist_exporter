"""Ponte entre a interface QML e as operações de rede/arquivo."""
from pathlib import Path
import subprocess
import sys
import shutil

import requests
from PyQt6.QtCore import QObject, QThread, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QFileDialog
from spotipy.exceptions import SpotifyException

from .services.excel_exporter import export_excel
from .services.spotify_api import LoginCancelled, iter_playlist_items, list_playlists, login, normalize_item
from .services.soundcloud_finder import add_soundcloud_searches
from .services.track_picker import export_selection, fold, load_tracks
from .utils.paths import (MP3_DIR, PLAYLISTS_DIR, SELECTIONS_DIR, OUTPUT_ROOT, ensure_output_directories, safe_filename, unique_path)


def friendly_error(exc):
    if isinstance(exc, LoginCancelled):
        return str(exc)
    if isinstance(exc, SpotifyException):
        messages = {
            401: "Sessão expirada. Conecte ao Spotify novamente.",
            403: "O Spotify não permitiu ler esta playlist. A API exige que você seja proprietário ou colaborador.",
            429: "Limite temporário da API. Aguarde um pouco e tente novamente.",
        }
        return messages.get(exc.http_status, f"Erro da API do Spotify ({exc.http_status}). Tente novamente.")
    if isinstance(exc, (ConnectionError, TimeoutError, OSError, requests.RequestException)):
        return f"Problema de rede ou arquivo: {exc}. Verifique sua conexão e o local de salvamento."
    return str(exc) or "Ocorreu um erro inesperado. Tente novamente."


class Worker(QObject):
    finished = pyqtSignal(object)
    failed = pyqtSignal(str)
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    open_browser = pyqtSignal(str)

    def __init__(self, action, payload=None):
        super().__init__()
        self.action = action
        self.payload = payload

    @pyqtSlot()
    def run(self):
        try:
            if self.action == "login":
                result = login(self.open_browser.emit, self.payload["client_id"], self.payload["client_secret"])
            elif self.action == "playlists":
                result = list_playlists(self.payload["client_id"], self.payload["client_secret"])
            elif self.action == "export":
                result = self._export()
            elif self.action == "soundcloud":
                self.status.emit("Criando links de busca no SoundCloud...")
                count = add_soundcloud_searches(self.payload["source"], self.payload["destination"], self.progress.emit)
                result = {"path": self.payload["destination"], "count": count}
            elif self.action == "loadtracks":
                self.status.emit("Lendo as músicas do Excel...")
                tracks = load_tracks(self.payload["source"], self.progress.emit)
                self.progress.emit(100)
                result = {"tracks": tracks, "source": self.payload["source"]}
            elif self.action == "selection":
                self.status.emit("Gerando a planilha da seleção...")
                count = export_selection(self.payload["tracks"], self.payload["destination"], self.progress.emit)
                result = {"path": self.payload["destination"], "count": count}
            elif self.action == "spotdl":
                result = self._download_spotdl()
            else:
                raise ValueError("Ação desconhecida.")
            self.finished.emit(result)
        except Exception as exc:
            self.failed.emit(friendly_error(exc))

    def _export(self):
        playlist = self.payload["playlist"]
        destination = self.payload["destination"]
        rows = []
        skipped = 0
        seen = 0
        for position, total, item in iter_playlist_items(playlist["id"], self.payload["client_id"], self.payload["client_secret"]):
            seen = position
            row = normalize_item(position, item)
            if row is None:
                skipped += 1
            else:
                rows.append(row)
                self.status.emit(f"Processando: {row['name']} — {row['artist'] or 'Artista indisponível'}")
            self.progress.emit(min(95, int(position / max(total, position) * 95)))
        if seen == 0:
            raise ValueError("Esta playlist está vazia.")
        if not rows:
            raise ValueError("Esta playlist não contém músicas exportáveis.")
        if len(rows) > 1_048_575:
            raise ValueError("A playlist excede o limite de linhas do Excel.")
        self.status.emit("Criando o arquivo Excel...")
        self.progress.emit(97)
        export_excel(rows, destination, playlist["name"])
        self.progress.emit(100)
        return {"path": destination, "count": len(rows), "skipped": skipped}

    def _spotdl_base_command(self):
        """Retorna a forma correta de chamar o spotDL sem abrir CMD no Windows."""
        if getattr(sys, "frozen", False):
            executable = shutil.which("spotdl") or shutil.which("spotdl.exe")
            if executable:
                return [executable]
            raise RuntimeError(
                "O spotDL não foi encontrado junto ao executável. "
                "Na versão .exe, inclua o spotDL no build do projeto."
            )
        return [sys.executable, "-m", "spotdl"]

    def _run_hidden(self, command):
        """Executa um comando em segundo plano sem abrir janela de CMD."""
        startupinfo = None
        creationflags = 0
        if sys.platform == "win32":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            startupinfo=startupinfo,
            creationflags=creationflags,
        )

    def _install_ffmpeg(self, base_command):
        """Pede ao próprio spotDL para preparar o FFmpeg automaticamente."""
        self.status.emit("Preparando o FFmpeg automaticamente...")
        result = self._run_hidden([*base_command, "--download-ffmpeg"])
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "Falha ao preparar o FFmpeg").strip()
            raise RuntimeError(f"Não foi possível preparar o FFmpeg automaticamente.\n{detail[-1600:]}")

    def _download_spotdl(self):
        """Baixa as faixas selecionadas em MP3, sem abrir CMD, para a pasta local do robô."""
        tracks = self.payload["tracks"]
        destination = Path(self.payload["destination"])
        destination.mkdir(parents=True, exist_ok=True)

        urls = [track.get("links", {}).get("spotify", "") for track in tracks]
        urls = [url for url in urls if url.startswith("https://open.spotify.com/track/")]
        if not urls:
            raise ValueError("As músicas escolhidas não possuem links válidos do Spotify.")

        base_command = self._spotdl_base_command()
        total = len(urls)
        ffmpeg_retry_done = False

        # Lotes pequenos evitam o limite de tamanho da linha de comando do Windows.
        for start in range(0, total, 20):
            batch = urls[start:start + 20]
            first = start + 1
            last = min(start + len(batch), total)

            while True:
                self.status.emit(f"Baixando MP3: {first}-{last} de {total} música(s)...")
                command = [
                    *base_command, "download", *batch,
                    "--format", "mp3",
                    "--output", str(destination / "{artists} - {title}.{output-ext}"),
                    "--simple-tui",
                ]
                completed = self._run_hidden(command)
                if completed.returncode == 0:
                    break

                detail = (completed.stderr or completed.stdout or "Erro desconhecido do spotDL").strip()
                if "ffmpeg" in detail.lower() and not ffmpeg_retry_done:
                    self._install_ffmpeg(base_command)
                    ffmpeg_retry_done = True
                    continue
                raise RuntimeError(f"spotDL não conseguiu concluir o download.\n{detail[-1800:]}")

            self.progress.emit(int(last / total * 100))

        self.progress.emit(100)
        return {"path": str(destination), "count": total}


class Backend(QObject):
    changed = pyqtSignal()
    alert = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self._threads = []
        self._busy = False
        self._connected = False
        self._display_name = ""
        self._playlists = []
        self._selected = -1
        self._progress = 0
        self._activity = "Aguardando conexão com o Spotify."
        self._logs = []
        self._all_tracks = []
        self._chosen = set()
        self._search = ""
        self._source_path = ""
        self._visible_limit = 300
        self._output_dirs = ensure_output_directories()
        # Credenciais ficam somente em RAM durante esta execução.
        self._client_id = ""
        self._client_secret = ""

    @pyqtProperty(bool, notify=changed)
    def busy(self):
        return self._busy

    @pyqtProperty(bool, notify=changed)
    def connected(self):
        return self._connected

    @pyqtProperty(str, notify=changed)
    def displayName(self):
        return self._display_name

    @pyqtProperty('QVariantList', notify=changed)
    def playlists(self):
        return self._playlists

    @pyqtProperty(int, notify=changed)
    def selectedIndex(self):
        return self._selected

    @pyqtProperty(str, notify=changed)
    def countText(self):
        if self._selected < 0 or self._selected >= len(self._playlists):
            return "Conecte-se para carregar suas playlists." if not self._connected else "Nenhuma playlist encontrada."
        total = self._playlists[self._selected].get("total")
        return f"{total:,}".replace(",", ".") + " itens na playlist" if total is not None else "Quantidade não informada pelo Spotify"

    @pyqtProperty(int, notify=changed)
    def progress(self):
        return self._progress

    @pyqtProperty(str, notify=changed)
    def activity(self):
        return self._activity

    @pyqtProperty(str, notify=changed)
    def logText(self):
        return "\n".join(self._logs)

    @pyqtProperty(bool, notify=changed)
    def canExport(self):
        return not self._busy and 0 <= self._selected < len(self._playlists)

    @pyqtProperty(bool, notify=changed)
    def canPrepareSearches(self):
        return not self._busy

    # ----- Escolher músicas -----

    def _filtered(self):
        if not self._search:
            return self._all_tracks
        terms = fold(self._search).split()
        return [track for track in self._all_tracks if all(term in track["haystack"] for term in terms)]

    @pyqtProperty('QVariantList', notify=changed)
    def tracks(self):
        rows = []
        for track in self._filtered()[:self._visible_limit]:
            rows.append({
                "key": track["key"],
                "number": track["number"],
                "name": track["name"],
                "artist": track["artist"],
                "album": track["album"],
                "duration": track["duration"],
                "chosen": track["key"] in self._chosen,
                "hasSpotify": bool(track["links"].get("spotify")),
            })
        return rows

    @pyqtProperty(str, notify=changed)
    def searchText(self):
        return self._search

    @pyqtProperty(bool, notify=changed)
    def hasTracks(self):
        return bool(self._all_tracks)

    @pyqtProperty(int, notify=changed)
    def chosenCount(self):
        return len(self._chosen)

    @pyqtProperty(str, notify=changed)
    def pickerSummary(self):
        if not self._all_tracks:
            return "Carregue uma planilha exportada para listar as músicas."
        matches = len(self._filtered())
        shown = min(matches, self._visible_limit)
        text = f"{matches} de {len(self._all_tracks)} música(s)"
        if matches > shown:
            text += f" — mostrando as {shown} primeiras"
        return f"{text} · {len(self._chosen)} escolhida(s)"

    @pyqtProperty(str, notify=changed)
    def sourceName(self):
        return Path(self._source_path).name if self._source_path else "Nenhum arquivo carregado"

    @pyqtProperty(bool, notify=changed)
    def canExportSelection(self):
        return not self._busy and bool(self._chosen)

    @pyqtSlot()
    def loadTracksExcel(self):
        if self._busy:
            return
        source, _ = QFileDialog.getOpenFileName(None, "Escolher Excel exportado", str(PLAYLISTS_DIR), "Excel (*.xlsx)")
        if not source:
            return
        self._progress = 0
        self._log("Abrindo a planilha...")
        self._start("loadtracks", {"source": source})

    @pyqtSlot(str)
    def setSearch(self, text):
        text = (text or "").strip()
        if text != self._search:
            self._search = text
            self.changed.emit()

    @pyqtSlot(int)
    def toggleTrack(self, key):
        if key in self._chosen:
            self._chosen.discard(key)
        else:
            self._chosen.add(key)
        self.changed.emit()

    @pyqtSlot()
    def chooseVisible(self):
        for track in self._filtered()[:self._visible_limit]:
            self._chosen.add(track["key"])
        self.changed.emit()

    @pyqtSlot()
    def clearChoices(self):
        self._chosen.clear()
        self.changed.emit()

    @pyqtSlot(int, str)
    def openTrackLink(self, key, kind):
        for track in self._all_tracks:
            if track["key"] == key:
                url = track["links"].get(kind)
                if url:
                    QDesktopServices.openUrl(QUrl(url))
                else:
                    self.alert.emit("Link indisponível", "Esta faixa não tem link do Spotify na planilha.")
                return

    @pyqtSlot()
    def exportSelection(self):
        if not self.canExportSelection:
            return
        chosen = [track for track in self._all_tracks if track["key"] in self._chosen]
        source_stem = Path(self._source_path).stem if self._source_path else "playlist"
        destination = unique_path(SELECTIONS_DIR, f"{source_stem}_selecao", ".xlsx")
        self._progress = 0
        self._log(f"Exportando {len(chosen)} música(s) escolhida(s)...")
        self._start("selection", {"tracks": chosen, "destination": destination})

    @pyqtSlot()
    def downloadSelectionMp3(self):
        if not self.canExportSelection:
            return
        chosen = [track for track in self._all_tracks if track["key"] in self._chosen]
        valid = [track for track in chosen if track.get("links", {}).get("spotify", "").startswith("https://open.spotify.com/track/")]
        if not valid:
            self.alert.emit("Sem links do Spotify", "Nenhuma das músicas selecionadas possui um link válido do Spotify.")
            return

        destination = MP3_DIR
        destination.mkdir(parents=True, exist_ok=True)
        self._progress = 0
        skipped = len(chosen) - len(valid)
        self._log(f"Iniciando spotDL para {len(valid)} música(s) em {destination}...")
        if skipped:
            self._log(f"{skipped} música(s) sem link do Spotify serão ignoradas.")
        self._start("spotdl", {"tracks": valid, "destination": str(destination)})

    def _log(self, message):
        self._activity = message
        self._logs.append(message)
        self._logs = self._logs[-80:]
        self.changed.emit()

    def _start(self, action, payload=None):
        self._busy = True
        self.changed.emit()
        thread = QThread(self)
        worker = Worker(action, payload)
        thread.worker = worker
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(lambda result: self._done(action, result))
        worker.failed.connect(self._failed)
        worker.status.connect(self._log)
        worker.progress.connect(self._set_progress)
        worker.open_browser.connect(lambda url: QDesktopServices.openUrl(QUrl(url)))
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(lambda: self._threads.remove(thread) if thread in self._threads else None)
        self._threads.append(thread)
        thread.start()

    def _set_progress(self, value):
        self._progress = value
        self.changed.emit()

    def _done(self, action, result):
        self._busy = False
        if action == "login":
            self._connected = True
            self._display_name = result
            self._log("Conectado. Carregando playlists...")
            self._start("playlists", {"client_id": self._client_id, "client_secret": self._client_secret})
        elif action == "playlists":
            self._playlists = result
            self._selected = 0 if result else -1
            self._log(f"{len(result)} playlist(s) encontrada(s)." if result else "Nenhuma playlist encontrada nesta conta.")
        elif action == "export":
            self._log(f"Concluído: {result['count']} música(s) exportada(s).")
            if result["skipped"]:
                self._log(f"{result['skipped']} episódio(s) ignorado(s).")
            self.alert.emit("Exportação concluída", f"Arquivo salvo em:\n{result['path']}")
        elif action == "soundcloud":
            self._log(f"Links criados para {result['count']} música(s).")
            self.alert.emit("Buscas prontas", f"Abra a aba SoundCloud em:\n{result['path']}\n\nO download depende da permissão de cada artista no site.")
        elif action == "loadtracks":
            self._all_tracks = result["tracks"]
            self._source_path = result["source"]
            self._chosen.clear()
            self._search = ""
            self._log(f"{len(self._all_tracks)} música(s) carregada(s) de {Path(self._source_path).name}.")
        elif action == "selection":
            self._log(f"Seleção exportada: {result['count']} música(s).")
            self.alert.emit("Seleção salva", f"Arquivo salvo em:\n{result['path']}\n\nCada linha tem links de busca no SoundCloud, Bandcamp e YouTube Music.")
        elif action == "spotdl":
            self._log(f"Download MP3 concluído: {result['count']} música(s).")
            self.alert.emit("MP3 concluído", f"Os arquivos foram salvos em:\n{result['path']}")
        self.changed.emit()

    def _failed(self, message):
        self._busy = False
        self._log(f"Erro: {message}")
        self.alert.emit("Não foi possível concluir", message)
        self.changed.emit()

    @pyqtSlot(str, str)
    def connectSpotify(self, client_id, client_secret):
        if self._busy:
            return
        client_id = (client_id or "").strip()
        client_secret = (client_secret or "").strip()
        if not client_id or not client_secret:
            self.alert.emit("Credenciais obrigatórias", "Informe o Client ID e o Client Secret do Spotify.")
            return
        # Somente memória: não escreve em arquivo, .env, log ou cache em disco.
        self._client_id = client_id
        self._client_secret = client_secret
        self._log("Aguardando autorização no navegador...")
        self._start("login", {"client_id": client_id, "client_secret": client_secret})

    @pyqtSlot(int)
    def selectPlaylist(self, index):
        if not self._busy and 0 <= index < len(self._playlists):
            self._selected = index
            self.changed.emit()

    @pyqtSlot()
    def exportSelected(self):
        if not self.canExport:
            return
        playlist = self._playlists[self._selected]
        filename = safe_filename(playlist["name"], "playlist")
        destination = unique_path(PLAYLISTS_DIR, filename, ".xlsx")
        self._progress = 0
        self._log(f"Exportando {playlist['name']}...")
        self._start("export", {"playlist": playlist, "destination": destination, "client_id": self._client_id, "client_secret": self._client_secret})

    @pyqtSlot(result=bool)
    def mayClose(self):
        return not self._busy and not any(thread.isRunning() for thread in self._threads)

    @pyqtSlot()
    def prepareSoundCloudSearches(self):
        if self._busy:
            return
        source, _ = QFileDialog.getOpenFileName(None, "Escolher Excel exportado", str(PLAYLISTS_DIR), "Excel (*.xlsx)")
        if not source:
            return
        source_path = Path(source)
        suggested = source_path.with_name(source_path.stem + "_soundcloud.xlsx")
        destination, _ = QFileDialog.getSaveFileName(None, "Salvar Excel com buscas", str(suggested), "Excel (*.xlsx)")
        if not destination:
            return
        if not destination.lower().endswith(".xlsx"):
            destination += ".xlsx"
        if Path(destination).resolve() == source_path.resolve():
            self.alert.emit("Escolha outro nome", "Salve a planilha de buscas com um nome diferente do arquivo original.")
            return
        self._progress = 0
        self._log("Lendo Excel e preparando buscas no SoundCloud...")
        self._start("soundcloud", {"source": source, "destination": destination})
