"""Planilha aberta de Memoria de Calculo Fiscal do Dossie 3 (Rota Sul) no padrao DMA-PRISMA-2026-v3."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import openpyxl

from sistema.web.planilha_dossie2 import (
    FX,
    IN,
    TXT,
    _ajustar_impressao,
    _cell,
    _estilizar_cab_aba,
    _hdr,
    _p,
    _r,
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

CABECALHO_AUDITORIA_NFSE = [
    "Tributo",
    "Base (R$)",
    "Alíquota",
    "Valor correto (R$)",
    "Informado (R$)",
    "Diferença (R$)",
]

_TRIBUTOS_AUDITORIA_NFSE = ("IRRF", "CSLL", "PIS", "COFINS", "ISS")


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

    linha_param: dict[str, int] = {}
    for p in d.get("parametros_fiscais", []):
        aliq = _p(p.get("aliquota_micro"))
        data_cons = p.get("data_consulta")
        data_txt = data_cons.isoformat() if hasattr(data_cons, "isoformat") else (str(data_cons) if data_cons else "—")
        cod_norm = str(p.get("codigo") or "").strip().upper()
        if cod_norm and (cod_norm not in linha_param or p.get("categoria") == "retencao_federal_in1234"):
            linha_param[cod_norm] = r

        _cell(ws, r, 1, p.get("categoria") or "—", TXT, "txt")
        _cell(ws, r, 2, p.get("codigo") or "—", TXT, "txt", True)
        _cell(ws, r, 3, p.get("descricao") or "—", TXT, "txt")
        _cell(ws, r, 4, aliq, IN if aliq is not None else TXT, "pct" if aliq is not None else "txt")
        _cell(ws, r, 5, p.get("norma_citada") or "—", TXT, "txt")
        _cell(ws, r, 6, p.get("link_oficial") or "—", TXT, "txt")
        _cell(ws, r, 7, data_txt, TXT, "txt")
        _cell(ws, r, 8, p.get("status_validacao") or "—", TXT, "txt")
        r += 1

    end_par = r - 1
    _ajustar_impressao(ws, {1: 22, 2: 18, 3: 44, 4: 14, 5: 34, 6: 36, 7: 14, 8: 22})
    ws.oddFooter.left.text = "PRISMA JRNA · Rota Sul (Dossiê 3) · &F"

    ws_nfse = wb.create_sheet("Auditoria_NFSe")
    nfse_aud = d.get("nfse") or {}
    nfse_doc = nfse_aud.get("nfse") or {}
    resultado = nfse_aud.get("resultado") or {}
    bruto_c = nfse_doc.get("valor_bruto_centavos")
    if bruto_c is None:
        bruto_c = nfse_doc.get("valor_total_centavos")
    bruto_r = _r(bruto_c) if bruto_c is not None else 0.0

    ret_in = {str(k).upper(): int(v or 0) for k, v in (nfse_doc.get("retencoes_informadas") or {}).items()}
    if not ret_in and nfse_doc.get("tributos"):
        ret_in = {str(t.get("tributo") or "").upper(): int(t.get("valor_centavos") or 0) for t in nfse_doc["tributos"]}

    aliq_iss: float | None = None
    linhas_res = resultado.get("linhas") or []
    if len(linhas_res) >= 5 and linhas_res[4].get("correto") is not None:
        iss_correto_c = int(linhas_res[4]["correto"])
        aliq_iss = round(iss_correto_c / int(bruto_c), 6) if bruto_c else 0.0

    rn = _estilizar_cab_aba(
        ws_nfse,
        "AUDITORIA DA NFS-E (HORIZONTE) — MEMÓRIA DE RETENÇÕES",
        f"NFS-e {nfse_doc.get('numero') or '—'} · Prestador: {nfse_doc.get('prestador') or '—'}",
        len(CABECALHO_AUDITORIA_NFSE),
    )
    _hdr(ws_nfse, rn, CABECALHO_AUDITORIA_NFSE)
    rn += 1
    first_row = rn

    for idx, cod in enumerate(_TRIBUTOS_AUDITORIA_NFSE):
        rr = first_row + idx
        _cell(ws_nfse, rr, 1, cod, TXT, "txt", True)
        if idx == 0:
            _cell(ws_nfse, rr, 2, bruto_r, IN, "brl")
        else:
            _cell(ws_nfse, rr, 2, f"=B{first_row}", FX, "brl")

        if cod in linha_param:
            _cell(ws_nfse, rr, 3, f"=Parametros_Fiscais!D{linha_param[cod]}", FX, "pct")
        elif cod != "ISS" and end_par >= 6:
            _cell(
                ws_nfse,
                rr,
                3,
                f"=IFERROR(INDEX(Parametros_Fiscais!$D$6:$D${end_par},MATCH(A{rr},Parametros_Fiscais!$B$6:$B${end_par},0)),0)",
                FX,
                "pct",
            )
        else:
            _cell(ws_nfse, rr, 3, aliq_iss, IN if aliq_iss is not None else TXT, "pct" if aliq_iss is not None else "txt")

        _cell(ws_nfse, rr, 4, f"=ROUND(B{rr}*C{rr},2)", FX, "brl")
        _cell(ws_nfse, rr, 5, _r(ret_in.get(cod, 0)), IN, "brl")
        _cell(ws_nfse, rr, 6, f"=D{rr}-E{rr}", FX, "brl")

    last_row = first_row + len(_TRIBUTOS_AUDITORIA_NFSE) - 1
    tot_row = last_row + 1
    _cell(ws_nfse, tot_row, 1, "Total", TXT, "txt", True)
    _cell(ws_nfse, tot_row, 2, "—", TXT, "txt")
    _cell(ws_nfse, tot_row, 3, "—", TXT, "txt")
    _cell(ws_nfse, tot_row, 4, f"=SUM(D{first_row}:D{last_row})", FX, "brl", True)
    _cell(ws_nfse, tot_row, 5, f"=SUM(E{first_row}:E{last_row})", FX, "brl", True)
    _cell(ws_nfse, tot_row, 6, f"=SUM(F{first_row}:F{last_row})", FX, "brl", True)

    liq_row = tot_row + 1
    _cell(ws_nfse, liq_row, 1, "Líquido", TXT, "txt", True)
    _cell(ws_nfse, liq_row, 2, f"=B{first_row}", FX, "brl", True)
    _cell(ws_nfse, liq_row, 3, "—", TXT, "txt")
    _cell(ws_nfse, liq_row, 4, f"=B{first_row}-D{tot_row}", FX, "brl", True)
    _cell(ws_nfse, liq_row, 5, f"=B{first_row}-E{tot_row}", FX, "brl", True)
    _cell(ws_nfse, liq_row, 6, f"=D{liq_row}-E{liq_row}", FX, "brl", True)

    _ajustar_impressao(ws_nfse, {1: 16, 2: 16, 3: 14, 4: 18, 5: 18, 6: 18})
    ws_nfse.oddFooter.left.text = "PRISMA JRNA · Rota Sul (Dossiê 3) · &F"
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
