"""Geração de XLSX com escrita atômica no destino escolhido."""
from pathlib import Path
import os
import tempfile

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


HEADERS = ("Nº", "Música", "Artista", "Álbum", "Duração", "Link Spotify", "ID da faixa")
WIDTHS = (8, 45, 35, 35, 12, 48, 26)


def safe_text(value):
    value = str(value or "")
    return "'" + value if value.startswith(("=", "+", "-", "@")) else value


def export_excel(rows, destination, playlist_name):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Músicas"
    sheet.append(HEADERS)
    header_fill = PatternFill("solid", fgColor="172A3A")
    for cell in sheet[1]:
        cell.fill = header_fill
        cell.font = Font(name="Aptos", size=11, bold=True, color="FFFFFF")
        cell.alignment = Alignment(vertical="center")
    sheet.row_dimensions[1].height = 27
    for index, width in enumerate(WIDTHS, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    for row in rows:
        sheet.append((row["number"], safe_text(row["name"]), safe_text(row["artist"]), safe_text(row["album"]), row["duration"], row["url"], safe_text(row["id"])))
        number = sheet.max_row
        fill = PatternFill("solid", fgColor="F1F5F9" if number % 2 == 0 else "FFFFFF")
        for cell in sheet[number]:
            cell.fill = fill
            cell.font = Font(name="Aptos", size=10, color="243447")
            cell.alignment = Alignment(vertical="center")
        sheet.row_dimensions[number].height = 21
        link = sheet.cell(number, 6)
        if row["url"].startswith("https://open.spotify.com/"):
            link.hyperlink = row["url"]
            link.font = Font(name="Aptos", size=10, color="117A65", underline="single")
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.print_title_rows = "1:1"
    sheet.oddHeader.center.text = safe_text(playlist_name)[:200]
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(prefix=".spotify_export_", suffix=".xlsx", dir=destination.parent, delete=False) as temp:
            temp_path = Path(temp.name)
        workbook.save(temp_path)
        os.replace(temp_path, destination)
    finally:
        workbook.close()
        if temp_path and temp_path.exists():
            temp_path.unlink()
    return destination
