"""Planilha aberta de Memoria de Calculo Fiscal do Dossie 3 (Rota Sul) no padrao DMA-PRISMA-2026-v3."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import openpyxl

from sistema.web.planilha_dossie2 import (
    IN,
    TXT,
    _ajustar_impressao,
    _cell,
    _estilizar_cab_aba,
    _hdr,
    _p,
)

XLSX_D3_NOME = "D3_Memoria_Calculo_Fiscal.xlsx"

CABECALHO_PARAMETROS = [
    "Categoria",
    "Código",
    "Descrição",
    "Alíquota %",
    "Norma",
    "Link",
    "Data consulta",
    "Status",
]


def _montar_workbook_d3(d: dict[str, Any]) -> openpyxl.Workbook:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Parametros_Fiscais"

    r = _estilizar_cab_aba(
        ws,
        "PARÂMETROS FISCAIS — DOSSIÊ 3 (ROTA SUL)",
        "Alíquotas e normas de referência do setor fiscal",
        len(CABECALHO_PARAMETROS),
    )
    _hdr(ws, r, CABECALHO_PARAMETROS)
    r += 1

    for p in d.get("parametros_fiscais", []):
        aliq = _p(p.get("aliquota_micro"))
        data_cons = p.get("data_consulta")
        data_txt = data_cons.isoformat() if hasattr(data_cons, "isoformat") else (str(data_cons) if data_cons else "—")

        _cell(ws, r, 1, p.get("categoria") or "—", TXT, "txt")
        _cell(ws, r, 2, p.get("codigo") or "—", TXT, "txt", True)
        _cell(ws, r, 3, p.get("descricao") or "—", TXT, "txt")
        _cell(ws, r, 4, aliq, IN if aliq is not None else TXT, "pct" if aliq is not None else "txt")
        _cell(ws, r, 5, p.get("norma_citada") or "—", TXT, "txt")
        _cell(ws, r, 6, p.get("link_oficial") or "—", TXT, "txt")
        _cell(ws, r, 7, data_txt, TXT, "txt")
        _cell(ws, r, 8, p.get("status_validacao") or "—", TXT, "txt")
        r += 1

    _ajustar_impressao(ws, {1: 22, 2: 18, 3: 44, 4: 14, 5: 34, 6: 36, 7: 14, 8: 22})
    ws.oddFooter.left.text = "PRISMA JRNA · Rota Sul (Dossiê 3) · &F"
    return wb


def gravar_xlsx_d3(d: dict[str, Any], caminho: Path) -> Path:
    wb = _montar_workbook_d3(d)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    wb.save(caminho)
    return caminho


def gravar_xlsx_bytes_d3(d: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    _montar_workbook_d3(d).save(buf)
    return buf.getvalue()
