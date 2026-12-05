"""Testes puros (sem banco) do esqueleto de emissao e planilha do Dossie 3."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sistema.web import emissor_dossie3, planilha_dossie3


def _fixture_dados_d3() -> dict[str, Any]:
    return {
        "emitido_em": datetime(2026, 12, 5, 14, 0, 0),
        "empresa": {
            "id": 1,
            "chave": "emp:rota_sul_d2",
            "pessoa_id": 1,
            "nome_curto": "Rota Sul",
            "razao_social": "Rota Sul Importadora, Exportadora, Comércio e Distribuidora Ltda.",
            "status_validacao": "pendente_revisao",
        },
        "estabelecimentos": [
            {
                "id": 1,
                "tipo": "matriz",
                "cnpj": "11.222.333/0001-81",
                "uf": "GO",
                "municipio": "Goiânia",
                "endereco": "Rua das Mangueiras, nº 215",
                "status_validacao": "pendente_revisao",
            }
        ],
        "rt": {"nome": "Contadora Teste", "crc": "CRC-DF 000.000/O-0"},
        "secoes": {},
        "quarentena": [
            {
                "modulo": "fiscal_parametros",
                "total": 1,
                "homologados": 0,
                "inconsistencias": 0,
                "pendentes": 1,
            }
        ],
        "pendencias_total": 1,
        "parametros_fiscais": [
            {
                "categoria": "icms",
                "codigo": "ICMS-GO-INT",
                "descricao": "Alíquota interna ICMS Goiás",
                "aliquota_micro": 190_000,
                "norma_citada": "CTE-GO art. 27",
                "link_oficial": "https://www.economia.go.gov.br",
                "data_consulta": "2026-12-01",
                "status_validacao": "pendente_revisao",
            }
        ],
    }


def test_html_documento_indice_d3() -> None:
    html = emissor_dossie3.html_documento("d3_00_indice", para_web=True, dados=_fixture_dados_d3())
    assert "DMA-PRISMA-2026-v3" in html
    assert "Dossiê 3" in html
    assert "00" in html
    assert "Índice geral do Dossiê 3 — Escrituração e fechamento fiscal (Rota Sul)" in html
    assert "fiscal_parametros" in html


def test_html_documento_ausencia_rt_e_empresa_mostra_traco() -> None:
    dados = _fixture_dados_d3()
    dados["empresa"] = {}
    dados["rt"] = {}
    dados["estabelecimentos"] = []
    html = emissor_dossie3.html_documento("d3_00_indice", para_web=True, dados=dados)
    assert "PRISMA JRNA (RT —, —)" in html
    assert "— — —/—" in html


def test_montar_workbook_d3_parametros_fiscais() -> None:
    wb = planilha_dossie3._montar_workbook_d3(_fixture_dados_d3())
    assert wb.sheetnames == ["Parametros_Fiscais"]
    ws = wb["Parametros_Fiscais"]
    header = [ws.cell(5, col).value for col in range(1, 9)]
    assert header == [
        "Categoria",
        "Código",
        "Descrição",
        "Alíquota %",
        "Norma",
        "Link",
        "Data consulta",
        "Status",
    ]
    row = [ws.cell(6, col).value for col in range(1, 9)]
    assert row == [
        "icms",
        "ICMS-GO-INT",
        "Alíquota interna ICMS Goiás",
        0.19,
        "CTE-GO art. 27",
        "https://www.economia.go.gov.br",
        "2026-12-01",
        "pendente_revisao",
    ]
    assert "%" in ws.cell(6, 4).number_format


def test_documentos_e_xlsx_nome_d3() -> None:
    assert set(emissor_dossie3.DOCUMENTOS) == {"d3_00_indice"}
    assert emissor_dossie3.XLSX_NOME == planilha_dossie3.XLSX_D3_NOME == "D3_Memoria_Calculo_Fiscal.xlsx"
