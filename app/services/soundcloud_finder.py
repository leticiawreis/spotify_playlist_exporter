"""Acrescenta links de busca SoundCloud a uma planilha já exportada."""
from pathlib import Path
from urllib.parse import quote
import os
import tempfile

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill


def add_soundcloud_searches(source, destination, progress=None):
    source = Path(source)
    destination = Path(destination)
    workbook = load_workbook(source)
    temp_path = None
    try:
        tracks = workbook["Músicas"] if "Músicas" in workbook else workbook.active
        headers = {str(cell.value or "").strip(): cell.column for cell in tracks[1]}
        if "Música" not in headers or "Artista" not in headers:
            raise ValueError("A planilha precisa ter as colunas Música e Artista na primeira linha.")
        if "SoundCloud" in workbook:
            del workbook["SoundCloud"]
        sheet = workbook.create_sheet("SoundCloud")
        sheet.append(("Nº", "Música", "Artista", "Buscar no SoundCloud", "Disponibilidade"))
        for cell in sheet[1]:
            cell.fill = PatternFill("solid", fgColor="172A3A")
            cell.font = Font(name="Aptos", size=11, bold=True, color="FFFFFF")
        total = max(0, tracks.max_row - 1)
        count = 0
        for index in range(2, tracks.max_row + 1):
            name = str(tracks.cell(index, headers["Música"]).value or "").strip()
            artist = str(tracks.cell(index, headers["Artista"]).value or "").strip()
            if not name or name.startswith("Faixa removida"):
                continue
            number = tracks.cell(index, headers.get("Nº", 1)).value
            query = quote(f"{name} {artist}".strip(), safe="")
            url = f"https://soundcloud.com/search/sounds?q={query}"
            sheet.append((number, name, artist, "Abrir busca", "Confira a faixa e procure Download file"))
            row = sheet.max_row
            link = sheet.cell(row, 4)
            link.hyperlink = url
            link.font = Font(name="Aptos", size=10, color="117A65", underline="single")
            fill = PatternFill("solid", fgColor="F1F5F9" if row % 2 == 0 else "FFFFFF")
            for cell in sheet[row]:
                cell.fill = fill
                cell.alignment = Alignment(vertical="center")
            count += 1
            if progress and (index % 25 == 0 or index == tracks.max_row):
                progress(int((index - 1) / max(total, 1) * 90))
        if count == 0:
            raise ValueError("Nenhuma música válida foi encontrada no Excel.")
        for column, width in {"A": 9, "B": 46, "C": 36, "D": 24, "E": 48}.items():
            sheet.column_dimensions[column].width = width
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(prefix=".soundcloud_", suffix=".xlsx", dir=destination.parent, delete=False) as temp:
            temp_path = Path(temp.name)
        workbook.save(temp_path)
        os.replace(temp_path, destination)
        if progress:
            progress(100)
        return count
    finally:
        workbook.close()
        if temp_path and temp_path.exists():
            temp_path.unlink()
