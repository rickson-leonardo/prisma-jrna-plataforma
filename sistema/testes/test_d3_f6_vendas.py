"""Testes puros (sem banco) da Estacao F6 — Vendas: Simples Nacional (Anexo I) e ICMS-ST (Dossie 3)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sistema.erp.motor_contabil import FAIXAS_ANEXO_I, aliquota_efetiva_simples
from sistema.erp.motor_fiscal import conferir_das
from sistema.web import ajuda, emissor_dossie3, planilha_dossie3, repo_d3, rotulos
from sistema.web.app import create_app


def _contexto_f6_sintetico() -> dict[str, Any]:
    emp = {"id": 1, "chave": "emp:rota_sul_d2", "dossie": "D3", "nome_curto": "Empresa Sintetica"}
    # Propositalmente fora de ordem cronologica para validar ordenacao MM/YYYY
    apuracoes = [
        {
            "id": 2,
            "competencia": "05/2026",
            "receita_bruta_centavos": 25_000_000,   # R$ 250.000,00
            "rbt12_centavos": 200_000_000,          # R$ 2.000.000,00 (Faixa 5)
            "tributo_apurado_centavos": 2_480_000,  # R$ 24.800,00
            "doc_ref": "PGDAS-SINT-0526",
        },
        {
            "id": 1,
            "competencia": "12/2025",
            "receita_bruta_centavos": 10_000_000,   # R$ 100.000,00
            "rbt12_centavos": 100_000_000,          # R$ 1.000.000,00 (Faixa 4 -> efetiva 8,45%)
            "tributo_apurado_centavos": 840_000,    # R$ 8.400,00 (dif +50,00)
            "doc_ref": "PGDAS-SINT-1225",
        },
        {
            "id": 3,
            "competencia": "03/2026",
            "receita_bruta_centavos": 15_000_000,   # R$ 150.000,00
            "rbt12_centavos": 120_000_000,          # R$ 1.200.000,00 (Faixa 4)
            "tributo_apurado_centavos": 1_323_750,
            "doc_ref": "PGDAS-SINT-0326",
        },
    ]
    guias_das = [
        {
            "id": 10,
            "tipo_guia": "DAS",
            "competencia": "12/2025",
            "valor_total_centavos": 845_000,  # exatamente igual ao recalculado
        },
        {
            "id": 11,
            "tipo_guia": "DAS",
            "competencia": "05/2026",
            "valor_total_centavos": 2_500_000,
        },
        # 03/2026 sem guia DAS propositalmente
    ]
    guias_outras = [
        {"tipo_guia": "DARE_GO_ST", "competencia": "12/2025", "qtd": 2, "valor_total_centavos": 420_000},
        {"tipo_guia": "GNRE_DF", "competencia": "03/2026", "qtd": 1, "valor_total_centavos": 180_000},
        {"tipo_guia": "GNRE_MG", "competencia": "05/2026", "qtd": 3, "valor_total_centavos": 310_000},
        {"tipo_guia": "GNRE_ES", "competencia": "05/2026", "qtd": 1, "valor_total_centavos": 95_000},
        {"tipo_guia": "DARF_IPI", "competencia": "03/2026", "qtd": 1, "valor_total_centavos": 275_000},
    ]
    return repo_d3._montar_vendas(emp, apuracoes, guias_das, guias_outras)


def test_aliquota_efetiva_anexo_i_faixa_4() -> None:
    assert len(FAIXAS_ANEXO_I) == 6
    # RBT12 = R$ 1.000.000,00 (faixa 4: nominal 10,7%, PD R$ 22.500,00)
    # Efetiva = (100_000_000 * 0.107 - 2_250_000) / 100_000_000 = 0.0845
    assert aliquota_efetiva_simples(100_000_000, "Anexo_I") == Decimal("0.0845")
    # Faixa 1 (ate R$ 180.000,00): 4,0%
    assert aliquota_efetiva_simples(18_000_000, "Anexo_I") == Decimal("0.040")
    # Faixa 6 (R$ 4.000.000,00): (400_000_000 * 0.190 - 37_800_000) / 400_000_000 = 0.0955
    assert aliquota_efetiva_simples(400_000_000, "Anexo_I") == Decimal("0.0955")


def test_aliquota_efetiva_anexo_iii_e_v_inalteradas() -> None:
    # Valores exatos computados antes da adicao de FAIXAS_ANEXO_I
    esperado_iii = [
        (15_000_000, Decimal("0.060")),
        (100_000_000, Decimal("0.12436")),
        (400_000_000, Decimal("0.168")),
    ]
    esperado_v = [
        (15_000_000, Decimal("0.155")),
        (100_000_000, Decimal("0.1879")),
        (400_000_000, Decimal("0.170")),
    ]
    for rbt12, valor in esperado_iii:
        assert aliquota_efetiva_simples(rbt12, "Anexo_III") == valor
    for rbt12, valor in esperado_v:
        assert aliquota_efetiva_simples(rbt12, "Anexo_V") == valor


def test_conferir_das_com_e_sem_guia() -> None:
    entradas = [
        {
            "competencia": "03/2026",
            "receita_centavos": 10_000_000,      # R$ 100.000,00
            "rbt12_centavos": 100_000_000,       # R$ 1.000.000,00 (faixa 4 -> 8,45%)
            "das_declarado_centavos": 840_000,
            "das_guia_centavos": 850_000,
        },
        {
            "competencia": "04/2026",
            "receita_centavos": 15_000_000,      # R$ 150.000,00
            "rbt12_centavos": 200_000_000,       # R$ 2.000.000,00 (faixa 5 -> (200M*0.143-8.73M)/200M = 0.09935)
            "das_declarado_centavos": 1_490_000,
            "das_guia_centavos": None,
        },
    ]
    res = conferir_das(entradas)
    assert len(res) == 2

    c1, c2 = res
    assert c1["faixa"] == 4
    assert c1["aliquota_efetiva_micro"] == 84_500
    assert c1["das_recalculado_centavos"] == 845_000
    assert c1["dif_declarado"] == 5_000
    assert c1["dif_guia"] == -5_000

    assert c2["faixa"] == 5
    assert c2["aliquota_efetiva_micro"] == 99_350
    assert c2["das_recalculado_centavos"] == 1_490_250
    assert c2["dif_declarado"] == 250
    assert c2["dif_guia"] is None


def test_render_fiscal_vendas_rotas_ajuda_e_doc06() -> None:
    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}
    app.jinja_env.globals["dossie_ativo"] = lambda: "D3"
    ctx = _contexto_f6_sintetico()

    # Ordenacao cronologica MM/YYYY garantida
    assert [c["competencia"] for c in ctx["competencias"]] == ["12/2025", "03/2026", "05/2026"]
    assert ctx["competencias"][0]["das_guia_centavos"] == 845_000
    assert ctx["competencias"][1]["das_guia_centavos"] is None
    assert ctx["competencias"][1]["dif_guia"] is None

    # Matriz de guias ST/IPI
    mat = ctx["matriz_guias"]
    assert mat["competencias"] == ["12/2025", "03/2026", "05/2026"]
    assert mat["total_geral_qtd"] == 8
    assert mat["total_geral_centavos"] == 1_280_000

    with app.test_request_context("/fiscal/vendas"):
        html = app.jinja_env.get_template("fiscal_vendas.html").render(**ctx)

    assert "Estação F6 · Dossiê 3" in html
    assert "Vendas: Simples Nacional (Anexo I) e ICMS-ST" in html
    assert (
        "Operação de Goiânia conduzida pela Meia Ponte (Carta dos Sócios, item 1–3); "
        "a questão societária e de regime é tratada no D4."
    ) in html
    assert (
        "alíquota efetiva = (RBT12 × alíquota nominal − parcela a deduzir) ÷ RBT12 "
        "(LC 123/2006, art. 18, §1º-A)"
    ) in html
    assert (
        "DARF de IPI fora do DAS e ICMS-ST para outras UFs: conferir inscrição de substituto "
        "nas UFs de destino e o tratamento do IPI do importador optante (premissa a homologar)."
    ) in html
    assert "12/2025" in html
    assert "03/2026" in html
    assert "05/2026" in html
    assert "DARE_GO_ST" in html
    assert "GNRE_DF" in html
    assert "GNRE_MG" in html
    assert "GNRE_ES" in html
    assert "DARF_IPI" in html
    assert 'data-modo="consulta"' in html
    assert "data-help-missing" not in html

    # Rota, ajuda e rotulos
    assert "fiscal_vendas" in app.view_functions
    assert set(ajuda.ESTACOES["fiscal_vendas"].keys()) == {"titulo", "pratica", "desenviesar", "dossie"}
    for tg in ("DARE_GO_ST", "GNRE_DF", "GNRE_MG", "GNRE_ES", "DARF_IPI", "DAS"):
        assert tg in rotulos.ROTULOS["tipo_guia"]

    # Doc 06 (d3_06_vendas)
    info = emissor_dossie3.DOCUMENTOS["d3_06_vendas"]
    assert info["arquivo"] == "06_Tributos_Vendas_Simples_ST.pdf"
    assert info["nn"] == "06"
    assert info["curto"] == "Tributos nas vendas"
    assert info["titulo"] == "Tributos nas vendas: Simples Nacional e ICMS-ST"

    dados_doc = {
        "emitido_em": datetime(2026, 12, 5, 16, 0, 0),
        "empresa": {
            "id": 1,
            "chave": "emp:rota_sul_d2",
            "nome_curto": "Empresa Sintetica",
            "razao_social": "Empresa Sintetica Ltda.",
        },
        "estabelecimentos": [],
        "rt": {"nome": "Contadora Sintetica", "crc": "CRC-ZZ 000.000/O-0"},
        "secoes": {
            "d3_06_vendas": [
                {
                    "titulo": "Análise complementar das vendas",
                    "conteudo_md": "Texto narrativo sintético das vendas no Simples Nacional.",
                    "status_validacao": "pendente_revisao",
                }
            ]
        },
        "quarentena": [],
        "pendencias_total": 1,
        "vendas": ctx,
    }
    pdf_html = emissor_dossie3.html_documento("d3_06_vendas", para_web=True, dados=dados_doc)
    assert "Tributos nas vendas: Simples Nacional e ICMS-ST" in pdf_html
    assert "Operação de Goiânia conduzida pela Meia Ponte" in pdf_html
    assert "DARF de IPI fora do DAS e ICMS-ST para outras UFs" in pdf_html
    assert "alíquota efetiva = (RBT12 × alíquota nominal − parcela a deduzir) ÷ RBT12" in pdf_html
    assert "Texto narrativo sintético das vendas no Simples Nacional." in pdf_html
    assert "—" in pdf_html


def test_planilha_d3_aba_vendas_simples_com_formulas_vivas() -> None:
    ctx = _contexto_f6_sintetico()
    dados_wb = {
        "parametros_fiscais": [],
        "importacao": {},
        "vendas": ctx,
        "nfse": {},
    }
    wb = planilha_dossie3._montar_workbook_d3(dados_wb)
    assert "Vendas_Simples" in wb.sheetnames
    ws = wb["Vendas_Simples"]

    # Tabela do Anexo I nas linhas 6..11 (6 faixas)
    assert ws.cell(5, 1).value == "Faixa"
    assert [ws.cell(r, 1).value for r in range(6, 12)] == [1, 2, 3, 4, 5, 6]
    assert ws.cell(9, 4).value == 0.107
    assert ws.cell(9, 5).value == 22500.0

    # Tabela de competencias a partir da linha 14 (cabecalho na linha 13)
    assert ws.cell(13, 1).value == "Competência"
    assert ws.cell(14, 1).value == "12/2025"
    assert ws.cell(14, 2).value == 100000.0
    assert ws.cell(14, 3).value == 1000000.0
    assert ws.cell(14, 4).value == "=INDEX($A$6:$A$11,MATCH(C14,$B$6:$B$11,1))"
    assert ws.cell(14, 5).value == "=INDEX($D$6:$D$11,MATCH(C14,$B$6:$B$11,1))"
    assert ws.cell(14, 6).value == "=INDEX($E$6:$E$11,MATCH(C14,$B$6:$B$11,1))"
    assert ws.cell(14, 7).value == "=IF(C14<=0,E14,(C14*E14-F14)/C14)"
    assert ws.cell(14, 8).value == "=ROUND(B14*G14,2)"
    assert ws.cell(14, 9).value == 8400.0
    assert ws.cell(14, 10).value == "=H14-I14"
    assert ws.cell(14, 11).value == 8450.0
    assert ws.cell(14, 12).value == "=H14-K14"

    # Competencia 03/2026 (linha 15) sem guia DAS -> "—"
    assert ws.cell(15, 1).value == "03/2026"
    assert ws.cell(15, 11).value == "—"
    assert ws.cell(15, 12).value == "—"

    # Total na linha 17 com =SUM(...)
    assert ws.cell(17, 1).value == "Total"
    assert ws.cell(17, 2).value == "=SUM(B14:B16)"
    assert ws.cell(17, 8).value == "=SUM(H14:H16)"
    assert ws.cell(17, 10).value == "=SUM(J14:J16)"
    assert ws.cell(17, 12).value == "=SUM(L14:L16)"
