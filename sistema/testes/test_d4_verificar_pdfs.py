"""Testes sem banco do verificador de qualidade editorial dos PDFs do Dossiê 4."""

from __future__ import annotations

from pathlib import Path

import pymupdf

from sistema.d4.verificar_pdfs_d4 import (
    REGISTRO_REVISAO_PDF,
    TERMOS_JARGAO,
    verificar_pasta_pdfs,
    verificar_pdf_d4,
)

_TEXTO_LONGO = (
    "Análise técnica do enquadramento no Simples Nacional e simulação dos modelos "
    "integral e híbrido de IBS e CBS para as empresas do estudo de caso no exercício "
    "de referência, com lastro documental verificado."
)


def _criar_pdf(
    destino: Path,
    paginas: list[tuple[str, str, str | None]],
) -> Path:
    """Cria PDF sintético em destino.

    Cada item de ``paginas`` é ``(orientacao 'R'|'P', corpo, rodape_ou_None)``.
    """
    doc = pymupdf.open()
    for orient, corpo, rodape in paginas:
        larg, alt = (842, 595) if orient == "P" else (595, 842)
        pag = doc.new_page(width=larg, height=alt)
        if corpo:
            pag.insert_textbox(pymupdf.Rect(50, 100, larg - 50, alt - 100), corpo, fontsize=10)
        if rodape:
            pag.insert_textbox(
                pymupdf.Rect(larg - 220, alt - 36, larg - 40, alt - 14),
                rodape,
                fontsize=8,
            )
    doc.save(destino)
    doc.close()
    return destino


def test_pdf_valido_multipagina_com_capa_e_paisagem(tmp_path: Path) -> None:
    pdf = _criar_pdf(
        tmp_path / "05_Simulacao_Integral_Hibrido.pdf",
        [
            ("R", _TEXTO_LONGO, None),
            ("R", _TEXTO_LONGO, "Página 2 de 3"),
            ("P", "Fechamento natural curto.", "Página 3 de 3"),
        ],
    )
    res = verificar_pdf_d4(pdf)
    assert res == {
        "arquivo": "05_Simulacao_Integral_Hibrido.pdf",
        "paginas": 3,
        "orientacao": "RRP",
        "paginas_curtas": [],
        "tem_paginacao": True,
        "jargao_encontrado": [],
        "ok": True,
    }


def test_pdf_pagina_unica_valida_e_sem_paginacao(tmp_path: Path) -> None:
    ok_pdf = _criar_pdf(tmp_path / "unico_ok.pdf", [("R", _TEXTO_LONGO, "Página 1 de 1")])
    res_ok = verificar_pdf_d4(ok_pdf)
    assert res_ok["paginas"] == 1
    assert res_ok["orientacao"] == "R"
    assert res_ok["tem_paginacao"] is True
    assert res_ok["ok"] is True

    sem_rod = _criar_pdf(tmp_path / "unico_sem_rodape.pdf", [("R", _TEXTO_LONGO, None)])
    res_sem = verificar_pdf_d4(sem_rod)
    assert res_sem["tem_paginacao"] is False
    assert res_sem["ok"] is False


def test_detecta_pagina_intermediaria_curta_mas_permite_ultima_curta(tmp_path: Path) -> None:
    pdf = _criar_pdf(
        tmp_path / "curta.pdf",
        [
            ("R", _TEXTO_LONGO, None),
            ("R", "Texto curto demais.", "Página 2 de 3"),
            ("R", "Fechamento curto.", "Página 3 de 3"),
        ],
    )
    res = verificar_pdf_d4(pdf)
    assert res["paginas_curtas"] == [2]
    assert res["tem_paginacao"] is True
    assert res["ok"] is False


def test_detecta_ausencia_de_paginacao_em_pagina_interna(tmp_path: Path) -> None:
    pdf = _criar_pdf(
        tmp_path / "sem_pag.pdf",
        [
            ("R", _TEXTO_LONGO, None),
            ("R", _TEXTO_LONGO, "Página 2 de 3"),
            ("R", _TEXTO_LONGO, "Rodapé sem numeração"),
        ],
    )
    res = verificar_pdf_d4(pdf)
    assert res["tem_paginacao"] is False
    assert res["ok"] is False


def test_detecta_todos_termos_de_jargao_e_respeita_flag(tmp_path: Path) -> None:
    corpo_com_jargao = f"{_TEXTO_LONGO} Consultas em erp.saldo, d4_classificacao, d4_premissas, d4_evidencia, SQLite e Postgres."
    pdf = _criar_pdf(
        tmp_path / "jargao.pdf",
        [
            ("R", _TEXTO_LONGO, None),
            ("R", corpo_com_jargao, "Página 2 de 2"),
        ],
    )
    res_com = verificar_pdf_d4(pdf, verificar_jargao=True)
    assert res_com["jargao_encontrado"] == list(TERMOS_JARGAO)
    assert res_com["ok"] is False

    res_sem = verificar_pdf_d4(pdf, verificar_jargao=False)
    assert res_sem["jargao_encontrado"] == []
    assert res_sem["ok"] is True


def test_verificar_pasta_pdfs_dispensa_jargao_somente_no_doc_13(tmp_path: Path) -> None:
    _criar_pdf(
        tmp_path / "00_Indice_Geral_Dossie4.pdf",
        [
            ("R", _TEXTO_LONGO, None),
            ("R", _TEXTO_LONGO, "Página 2 de 2"),
        ],
    )
    _criar_pdf(
        tmp_path / REGISTRO_REVISAO_PDF,
        [
            ("R", _TEXTO_LONGO, None),
            ("R", f"{_TEXTO_LONGO} Tabelas erp.d4_premissas_apuradas e postgres.", "Página 2 de 2"),
        ],
    )
    rel = verificar_pasta_pdfs(tmp_path)
    assert rel["total"] == 2
    assert rel["aprovados"] == 2
    assert rel["reprovados"] == []
    assert rel["ok"] is True

    _criar_pdf(
        tmp_path / "02_Com_Vazamento.pdf",
        [
            ("R", _TEXTO_LONGO, None),
            ("R", f"{_TEXTO_LONGO} Tabela erp.saldo no texto.", "Página 2 de 2"),
        ],
    )
    rel2 = verificar_pasta_pdfs(tmp_path)
    assert rel2["total"] == 3
    assert rel2["aprovados"] == 2
    assert rel2["reprovados"] == ["02_Com_Vazamento.pdf"]
    assert rel2["ok"] is False
