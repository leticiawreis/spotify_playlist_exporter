"""Entrada Windows sem console."""
import ctypes
import sys
import traceback
from pathlib import Path


def _robot_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


if __name__ == "__main__":
    try:
        from app.main import main
        raise SystemExit(main())
    except Exception:
        log = _robot_dir() / "Downloads" / "startup_error.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(traceback.format_exc(), encoding="utf-8")
        ctypes.windll.user32.MessageBoxW(0, f"Não foi possível iniciar. Veja {log}", "Spotify Playlist Exporter", 0x10)
