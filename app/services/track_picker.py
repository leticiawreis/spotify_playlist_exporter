"""Leitura do Excel exportado e montagem da lista de faixas para escolha manual."""
from pathlib import Path
from urllib.parse import quote
import os
import tempfile
import unicodedata

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill


SHEET_NAME = "Músicas"
REQUIRED_COLUMNS = ("Música", "Artista")
SELECTION_HEADERS = ("Nº", "Música", "Artista", "Álbum", "Duração", "Spotify", "SoundCloud", "Bandcamp", "YouTube Music")
SELECTION_WIDTHS = (8, 42, 32, 32, 12, 16, 16, 16, 18)
LINK_LABELS = {"spotify": "Abrir", "soundcloud": "Buscar", "bandcamp": "Buscar", "youtube_music": "Buscar"}


def fold(text):
    """Texto em minúsculas e sem acento, para a barra de pesquisa."""
    normalized = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(char for char in normalized if not unicodedata.combining(char)).casefold()


def search_links(name, artist):
    query = quote(f"{name} {artist}".strip(), safe="")
    return {
        "soundcloud": f"https://soundcloud.com/search/sounds?q={query}",
        "bandcamp": f"https://bandcamp.com/search?q={query}&item_type=t",
        "youtube_music": f"https://music.youtube.com/search?q={query}",
    }


def load_tracks(source, progress=None):
    """Devolve a lista de faixas do Excel exportado pelo aplicativo."""
    source = Path(source)
    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        sheet = workbook[SHEET_NAME] if SHEET_NAME in workbook.sheetnames else workbook.worksheets[0]
        rows = sheet.iter_rows(values_only=True)
        try:
            header_row = next(rows)
        except StopIteration:
            raise ValueError("A planilha está vazia.")
        headers = {str(value or "").strip(): index for index, value in enumerate(header_row)}
        missing = [column for column in REQUIRED_COLUMNS if column not in headers]
        if missing:
            raise ValueError("A planilha precisa ter as colunas Música e Artista na primeira linha.")

        tracks = []
        for position, values in enumerate(rows, start=1):
            def field(column):
                index = headers.get(column)
                if index is None or index >= len(values):
                    return ""
                return str(values[index] if values[index] is not None else "").strip()

            name = field("Música")
            artist = field("Artista")
            if not name or name.startswith("Faixa removida"):
                continue
            url = field("Link Spotify")
            links = search_links(name, artist)
            links["spotify"] = url if url.startswith("https://open.spotify.com/") else ""
            tracks.append({
                "key": position,
                "number": field("Nº") or str(len(tracks) + 1),
                "name": name,
                "artist": artist,
                "album": field("Álbum"),
                "duration": field("Duração"),
                "links": links,
                "haystack": fold(f"{name} {artist} {field('Álbum')}"),
            })
            if progress and position % 100 == 0:
                progress(min(90, position // 20))
        if not tracks:
            raise ValueError("Nenhuma música válida foi encontrada no Excel.")
        return tracks
    finally:
        workbook.close()


def export_selection(tracks, destination, progress=None):
    """Gera uma planilha só com as faixas escolhidas e os links de busca."""
    destination = Path(destination)
    if not tracks:
        raise ValueError("Escolha pelo menos uma música antes de exportar.")
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Seleção"
    sheet.append(SELECTION_HEADERS)
    for cell in sheet[1]:
        cell.fill = PatternFill("solid", fgColor="172A3A")
        cell.font = Font(name="Aptos", size=11, bold=True, color="FFFFFF")
        cell.alignment = Alignment(vertical="center")
    sheet.row_dimensions[1].height = 27

    total = len(tracks)
    for position, track in enumerate(tracks, start=1):
        links = track.get("links", {})
        sheet.append((
            track.get("number", position),
            track.get("name", ""),
            track.get("artist", ""),
            track.get("album", ""),
            track.get("duration", ""),
            LINK_LABELS["spotify"] if links.get("spotify") else "—",
            LINK_LABELS["soundcloud"],
            LINK_LABELS["bandcamp"],
            LINK_LABELS["youtube_music"],
        ))
        row = sheet.max_row
        fill = PatternFill("solid", fgColor="F1F5F9" if row % 2 == 0 else "FFFFFF")
        for cell in sheet[row]:
            cell.fill = fill
            cell.font = Font(name="Aptos", size=10, color="243447")
            cell.alignment = Alignment(vertical="center")
        sheet.row_dimensions[row].height = 21
        for offset, kind in enumerate(("spotify", "soundcloud", "bandcamp", "youtube_music")):
            url = links.get(kind)
            if not url:
                continue
            cell = sheet.cell(row, 6 + offset)
            cell.hyperlink = url
            cell.font = Font(name="Aptos", size=10, color="117A65", underline="single")
        if progress and position % 25 == 0:
            progress(min(95, int(position / max(total, 1) * 95)))

    for index, width in enumerate(SELECTION_WIDTHS, start=1):
        sheet.column_dimensions[chr(64 + index)].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(prefix=".selecao_", suffix=".xlsx", dir=destination.parent, delete=False) as temp:
            temp_path = Path(temp.name)
        workbook.save(temp_path)
        os.replace(temp_path, destination)
    finally:
        workbook.close()
        if temp_path and temp_path.exists():
            temp_path.unlink()
    if progress:
        progress(100)
    return total
