"""Testes puros (sem banco) do esqueleto de emissao e planilha do Dossie 3."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sistema.web import emissor_dossie3, planilha_dossie3, repo_d3


def _fixture_dados_d3() -> dict[str, Any]:
    parametros_nfse = [
        {
            "categoria": "retencao_federal_in1234",
            "codigo": "IRRF",
            "descricao": "Alíquota sintética IRRF",
            "aliquota_micro": 20_000,
            "norma_citada": "Norma sintética IRRF",
            "link_oficial": "https://exemplo.gov.br/norma-irrf",
            "data_consulta": "2026-11-10",
            "status_validacao": "pendente_revisao",
        },
        {
            "categoria": "retencao_federal_in1234",
            "codigo": "CSLL",
            "descricao": "Alíquota sintética CSLL",
            "aliquota_micro": 10_000,
            "norma_citada": "Norma sintética CSLL",
            "link_oficial": "https://exemplo.gov.br/norma-csll",
            "data_consulta": "2026-11-10",
            "status_validacao": "homologado_contadora",
        },
        {
            "categoria": "retencao_federal_in1234",
            "codigo": "PIS",
            "descricao": "Alíquota sintética PIS",
            "aliquota_micro": 5_000,
            "norma_citada": "Norma sintética PIS",
            "link_oficial": "https://exemplo.gov.br/norma-pis",
            "data_consulta": "2026-11-10",
            "status_validacao": "homologado_contadora",
        },
        {
            "categoria": "retencao_federal_in1234",
            "codigo": "COFINS",
            "descricao": "Alíquota sintética COFINS",
            "aliquota_micro": 20_000,
            "norma_citada": "Norma sintética COFINS",
            "link_oficial": "https://exemplo.gov.br/norma-cofins",
            "data_consulta": "2026-11-10",
            "status_validacao": "homologado_contadora",
        },
    ]
    nfse_doc = {
        "documento_chave": "nrm:df:d3:sintetica_doc08",
        "numero": "2026/999002",
        "data_emissao": "2026-10-20",
        "prestador": "Prestadora Sintética Ltda.",
        "tomador": "Ente Federal Sintético",
        "natureza_operacao": "Prestação de serviços sintéticos",
        "chave_acesso": "NFSE-SINTETICA-08",
        "valor_total_centavos": 100_000,
        "valor_bruto_centavos": 100_000,
        "tributos": [
            {"tributo": "ISS", "base_centavos": 100_000, "aliquota_texto": "2%", "valor_centavos": 2_000},
            {"tributo": "IRRF", "base_centavos": 100_000, "aliquota_texto": "1%", "valor_centavos": 1_000},
            {"tributo": "CSLL", "base_centavos": 100_000, "aliquota_texto": "1%", "valor_centavos": 1_000},
            {"tributo": "PIS", "base_centavos": 100_000, "aliquota_texto": "0,5%", "valor_centavos": 500},
            {"tributo": "COFINS", "base_centavos": 100_000, "aliquota_texto": "2%", "valor_centavos": 2_000},
        ],
        "retencoes_informadas": {"ISS": 2_000, "IRRF": 1_000, "CSLL": 1_000, "PIS": 500, "COFINS": 2_000},
    }
    papel_trabalho = [
        {
            "codigo": "NFSE-L1",
            "titulo": "Código do serviço",
            "norma_referencia": "Norma sintética A",
            "objetivo_ou_evidencia": "99.01",
            "procedimento_ou_risco": "Ajustar enquadramento",
            "conclusao_ou_correcao": "99.02",
            "situacao_achado": "aberto_cliente",
            "status_validacao": "pendente_revisao",
        },
        {
            "codigo": "NFSE-L2",
            "titulo": "Município do ISS",
            "norma_referencia": "Norma sintética B",
            "objetivo_ou_evidencia": "Cidade Alfa/XX",
            "procedimento_ou_risco": "Manter",
            "conclusao_ou_correcao": "Cidade Alfa/XX",
            "situacao_achado": "conforme",
            "status_validacao": "homologado_contadora",
        },
        {
            "codigo": "NFSE-L5",
            "titulo": "ISSQN retido",
            "norma_referencia": "Norma sintética ISS",
            "objetivo_ou_evidencia": "ISS retido na nota",
            "procedimento_ou_risco": "Remover retenção indevida",
            "valor_recalculado_centavos": 0,
            "conclusao_ou_correcao": "Sem retenção pelo tomador",
            "situacao_achado": "aberto_cliente",
            "status_validacao": "pendente_revisao",
        },
    ]
    achados = [
        {
            "codigo": "AUD-NFSE-01",
            "titulo": "Divergência sintética nas retenções",
            "norma_referencia": "Norma sintética IRRF",
            "objetivo_ou_evidencia": "Confronto entre nota e tabela sintética",
            "procedimento_ou_risco": "Risco de recolhimento a menor",
            "conclusao_ou_correcao": "Substituir NFS-e antes do pagamento",
            "responsavel": "Setor fiscal",
            "prazo_texto": "Antes da liquidação",
            "situacao_achado": "aberto_cliente",
            "status_validacao": "pendente_revisao",
        }
    ]
    premissas = [
        {
            "numero_questao": 1,
            "enunciado": "Premissa sintética da F8",
            "norma_citada": "Norma sintética premissa",
            "link_oficial": "https://exemplo.gov.br/premissa-f8",
            "data_acesso": "2026-11-11",
            "status_validacao": "pendente_revisao",
        }
    ]
    resultado_nfse = repo_d3._montar_resultado_nfse(nfse_doc, parametros_nfse, papel_trabalho)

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
        "secoes": {
            "d3_08_auditoria_nfse": [
                {
                    "titulo": "Nota técnica complementar",
                    "conteudo_md": "Texto narrativo sintético da auditoria da NFS-e.",
                    "status_validacao": "pendente_revisao",
                }
            ]
        },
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
            },
            *parametros_nfse,
        ],
        "nfse": {
            "nfse": nfse_doc,
            "parametros": parametros_nfse,
            "papel_trabalho": papel_trabalho,
            "achados": achados,
            "premissas": premissas,
            "resultado": resultado_nfse,
        },
    }


def test_html_documento_indice_d3() -> None:
    html = emissor_dossie3.html_documento("d3_00_indice", para_web=True, dados=_fixture_dados_d3())
    assert "DMA-PRISMA-2026-v3" in html
    assert "Dossiê 3" in html
    assert "00" in html
    assert "Índice geral do Dossiê 3 — Escrituração e fechamento fiscal (Rota Sul)" in html
    assert "F5/F6/F8 · Parâmetros legais" in html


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
    assert {"Parametros_Fiscais", "Auditoria_NFSe", "Importacao"}.issubset(wb.sheetnames)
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


def test_html_documento_doc08_auditoria_nfse() -> None:
    fixture = _fixture_dados_d3()
    html = emissor_dossie3.html_documento("d3_08_auditoria_nfse", para_web=True, dados=fixture)

    for item in (
        "Código do serviço",
        "Município do ISS",
        "IRRF",
        "CSLL / PIS / Cofins",
        "ISSQN",
        "Total / Líquido",
    ):
        assert item in html

    assert fixture["nfse"]["resultado"]["conclusao"] in html
    assert "https://exemplo.gov.br/norma-irrf" in html
    assert "https://exemplo.gov.br/premissa-f8" in html
    assert "AUD-NFSE-01" in html
    assert "Texto narrativo sintético da auditoria da NFS-e." in html


def test_html_documento_doc08_ausentes_exibe_alerta_e_traco() -> None:
    fixture = _fixture_dados_d3()
    parametros_sem_irrf = [
        dict(p, aliquota_micro=None) if p["codigo"] == "IRRF" else p
        for p in fixture["nfse"]["parametros"]
    ]
    fixture["nfse"]["parametros"] = parametros_sem_irrf
    fixture["nfse"]["resultado"] = repo_d3._montar_resultado_nfse(
        fixture["nfse"]["nfse"], parametros_sem_irrf, []
    )
    html = emissor_dossie3.html_documento("d3_08_auditoria_nfse", para_web=True, dados=fixture)

    assert "Alerta de governança" in html
    assert "aliquota IRRF" in html
    assert "premissa retencao ISS" in html
    assert "inconclusivo" in html
    assert "—" in html


def test_html_documento_indice_lista_doc08() -> None:
    html = emissor_dossie3.html_documento("d3_00_indice", para_web=True, dados=_fixture_dados_d3())
    assert "08" in html
    assert "Auditoria da NFS-e (Horizonte): papel de trabalho e conclusão" in html


def test_montar_workbook_d3_auditoria_nfse_formulas() -> None:
    wb = planilha_dossie3._montar_workbook_d3(_fixture_dados_d3())
    ws = wb["Auditoria_NFSe"]

    assert [ws.cell(r, 1).value for r in range(6, 13)] == [
        "IRRF",
        "CSLL",
        "PIS",
        "COFINS",
        "ISS",
        "Total",
        "Líquido",
    ]

    for row_idx, expected_param_row in ((6, 7), (7, 8), (8, 9), (9, 10)):
        aliq_val = ws.cell(row_idx, 3).value
        assert isinstance(aliq_val, str) and aliq_val == f"=Parametros_Fiscais!D{expected_param_row}"

    for row_idx in range(6, 11):
        correto_val = ws.cell(row_idx, 4).value
        dif_val = ws.cell(row_idx, 6).value
        assert isinstance(correto_val, str) and correto_val.startswith("=ROUND(")
        assert isinstance(dif_val, str) and dif_val.startswith("=")

    for col in (4, 5, 6):
        tot_val = ws.cell(11, col).value
        assert isinstance(tot_val, str) and tot_val.startswith("=SUM(")

    for col in (4, 5, 6):
        liq_val = ws.cell(12, col).value
        assert isinstance(liq_val, str) and liq_val.startswith("=")


def test_documentos_e_xlsx_nome_d3() -> None:
    assert {"d3_00_indice", "d3_03_produtos_ti", "d3_08_auditoria_nfse"}.issubset(emissor_dossie3.DOCUMENTOS)
    assert emissor_dossie3.XLSX_NOME == planilha_dossie3.XLSX_D3_NOME == "D3_Memoria_Calculo_Fiscal.xlsx"
