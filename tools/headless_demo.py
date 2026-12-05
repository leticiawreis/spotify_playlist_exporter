"""Simulação offline de processamento headless, sem navegador ou download."""
import argparse
import json
from pathlib import Path
from urllib.parse import quote

from openpyxl import load_workbook


FAKE_BASE = "https://spotdown.org/pt1/track"


def simulate(excel_path: Path) -> list[dict]:
    workbook = load_workbook(excel_path, read_only=True, data_only=True)
    try:
        sheet = workbook["Músicas"] if "Músicas" in workbook else workbook.active
        headers = {str(cell.value or "").strip(): index for index, cell in enumerate(next(sheet.iter_rows(min_row=1, max_row=1)), start=1)}
        required = {"Nº", "Música", "Artista", "ID da faixa"}
        missing = required - headers.keys()
        if missing:
            raise ValueError("Colunas ausentes no Excel: " + ", ".join(sorted(missing)))
        report = []
        for cells in sheet.iter_rows(min_row=2, values_only=True):
            number = cells[headers["Nº"] - 1]
            name = str(cells[headers["Música"] - 1] or "").strip()
            artist = str(cells[headers["Artista"] - 1] or "").strip()
            track_id = str(cells[headers["ID da faixa"] - 1] or "").strip()
            if not track_id or not name:
                report.append({"numero": number, "musica": name, "status": "ignorada: sem faixa válida"})
                continue
            report.append({
                "numero": number,
                "musica": name,
                "artista": artist,
                "url_ficticia": FAKE_BASE + quote(track_id, safe=""),
                "status": "simulado; nenhuma requisição ou download realizado",
            })
        return report
    finally:
        workbook.close()


def main():
    parser = argparse.ArgumentParser(description="Simula em modo headless o processamento de um Excel de playlist, sem acesso à rede.")
    parser.add_argument("excel", type=Path, help="Planilha .xlsx exportada pelo aplicativo")
    parser.add_argument("--relatorio", type=Path, help="Caminho do relatório JSON; padrão: ao lado do Excel")
    args = parser.parse_args()
    if not args.excel.is_file():
        parser.error("Arquivo Excel não encontrado.")
    destination = args.relatorio or args.excel.with_name(args.excel.stem + "_simulacao.json")
    if destination.resolve() == args.excel.resolve():
        parser.error("O relatório deve ter um nome diferente do Excel.")
    report = simulate(args.excel)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(report)} linha(s) simulada(s). Relatório: {destination}")
    print("Nenhuma URL foi acessada e nenhum áudio foi baixado.")


if __name__ == "__main__":
    main()
