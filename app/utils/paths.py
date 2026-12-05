"""Pastas e nomes de saída do aplicativo."""
from pathlib import Path
import re
import sys

OUTPUT_FOLDER_NAME = "Downloads"


def robot_dir() -> Path:
    """Retorna sempre a pasta física onde o robô está sendo executado.

    No .exe, usa a pasta do executável. No .py/.pyw, usa a raiz do projeto.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


OUTPUT_ROOT = robot_dir() / OUTPUT_FOLDER_NAME
PLAYLISTS_DIR = OUTPUT_ROOT / "01 - Playlists"
SELECTIONS_DIR = OUTPUT_ROOT / "02 - Playlist Selecionada"
MP3_DIR = OUTPUT_ROOT / "03 - MP3"


def ensure_output_directories() -> dict[str, Path]:
    """Cria a estrutura de saída dentro da pasta do robô em toda inicialização."""
    folders = {
        "root": OUTPUT_ROOT,
        "playlists": PLAYLISTS_DIR,
        "selections": SELECTIONS_DIR,
        "mp3": MP3_DIR,
    }
    for folder in folders.values():
        folder.mkdir(parents=True, exist_ok=True)
    return folders


def safe_filename(value: str, fallback: str = "arquivo") -> str:
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(value or "")).strip(" .")
    return value[:100] or fallback


def unique_path(folder: Path, stem: str, suffix: str) -> Path:
    """Evita sobrescrever um arquivo existente."""
    folder.mkdir(parents=True, exist_ok=True)
    base = safe_filename(stem)
    path = folder / f"{base}{suffix}"
    counter = 2
    while path.exists():
        path = folder / f"{base} ({counter}){suffix}"
        counter += 1
    return path
