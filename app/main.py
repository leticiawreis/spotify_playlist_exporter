"""Inicialização da aplicação desktop em Qt Quick/QML."""
import os
import sys
from pathlib import Path

os.environ["QT_QUICK_CONTROLS_STYLE"] = "Basic"

from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtWidgets import QApplication, QMessageBox

from .backend import Backend
from .utils.paths import ensure_output_directories


def main():
    ensure_output_directories()
    app = QApplication(sys.argv)
    app.setApplicationName("Spotify Playlist Exporter")
    backend = Backend()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("backend", backend)
    qml = Path(__file__).resolve().parent / "ui" / "Main.qml"
    engine.load(str(qml))
    if not engine.rootObjects():
        QMessageBox.critical(None, "Erro ao abrir a interface", "Não foi possível carregar a interface QML.")
        return 1
    return app.exec()
