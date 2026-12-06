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
    assert "Anexo II (V-03). ICMS-ST: retido a menor pela MVA de pneu de caminhão" in html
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
    assert "Achado fiscal — IPI e ICMS-ST" in pdf_html and "(V-03)" in pdf_html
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


# ---- F6 revisada: Anexo II, ICMS-ST do optante e IPI (valores esperados tirados das NF-e do caso) ----
def test_calcular_st_item_confere_com_nfe_interna_e_interestadual() -> None:
    from sistema.erp import motor_fiscal as mf
    # NF-e 3198 (GO, interna): pneu MVA 32%, câmara MVA 45%, alíquota 19% / dedução 19%
    assert mf.calcular_st_item(472_000, 70_800, 320_000, 190_000, 190_000) == {"bc_centavos": 716_496, "st_centavos": 46_454}
    assert mf.calcular_st_item(41_000, 3_998, 450_000, 190_000, 190_000) == {"bc_centavos": 65_247, "st_centavos": 4_607}
    # NF-e 3239 (GO -> DF, optante: MVA original, sem ajuste): alíquota DF 20%, dedução interestadual 4%
    assert mf.calcular_st_item(379_200, 56_880, 320_000, 200_000, 40_000) == {"bc_centavos": 575_626, "st_centavos": 99_957}
    assert mf.calcular_st_item(123_000, 11_993, 450_000, 200_000, 40_000) == {"bc_centavos": 195_740, "st_centavos": 34_228}


def test_conferir_st_vendas_separa_margem_e_st_nao_retida() -> None:
    from sistema.erp import motor_fiscal as mf
    mva = {"pneu": 320_000, "camara": 450_000}
    aliq = {"GO": 190_000, "DF": 200_000}
    itens = [
        # correto (NF 3239): diferença zero
        {"competencia": "03/2026", "uf_destino": "DF", "contribuinte": True, "tipo_produto": "pneu",
         "valor_centavos": 379_200, "ipi_centavos": 56_880, "st_centavos": 99_957},
        # ST destacada a maior (margem ajustada): devido 99_957, destacado 120_000
        {"competencia": "03/2026", "uf_destino": "DF", "contribuinte": True, "tipo_produto": "pneu",
         "valor_centavos": 379_200, "ipi_centavos": 56_880, "st_centavos": 120_000},
        # sem ST para contribuinte: tudo é não retida
        {"competencia": "03/2026", "uf_destino": "DF", "contribuinte": True, "tipo_produto": "pneu",
         "valor_centavos": 379_200, "ipi_centavos": 56_880, "st_centavos": 0},
        # fora do escopo: consumidor final e produto sem MVA
        {"competencia": "03/2026", "uf_destino": "DF", "contribuinte": False, "tipo_produto": "pneu",
         "valor_centavos": 100, "ipi_centavos": 0, "st_centavos": 0},
        {"competencia": "03/2026", "uf_destino": "GO", "contribuinte": True, "tipo_produto": "capacete",
         "valor_centavos": 100, "ipi_centavos": 0, "st_centavos": 0},
        # UF sem alíquota cadastrada: vira ausente, não fabrica valor
        {"competencia": "03/2026", "uf_destino": "MG", "contribuinte": True, "tipo_produto": "pneu",
         "valor_centavos": 100, "ipi_centavos": 0, "st_centavos": 10},
    ]
    r = mf.conferir_st_vendas(itens, mva, aliq, 40_000, "GO")
    t = r["totais"]
    assert t["itens"] == 3
    assert t["dif_com_st_centavos"] == 99_957 - 120_000
    assert t["nao_retida_centavos"] == 99_957
    assert t["diferenca_centavos"] == t["devido_centavos"] - t["destacado_centavos"]
    assert r["ausentes"] == ["alíquota interna MG"]
    assert [(l["competencia"], l["uf"]) for l in r["linhas"]] == [("03/2026", "DF")]


def test_conferir_das_segregado_anexo_ii_bate_com_script_de_conferencia() -> None:
    from sistema.erp import motor_fiscal as mf
    # 01/2026 da Meia Ponte: PGDAS-D declarado R$ 18.836,10 (tudo Anexo I); importados R$ 240.195,00.
    # Valor esperado do DAS segregado tirado de docs/revisao_d3_sql/analisar_f6.py (cálculo independente).
    r = mf.conferir_das([{"competencia": "01/2026", "receita_centavos": 24_793_500, "rbt12_centavos": 72_515_000,
                          "das_declarado_centavos": 1_883_610, "receita_importados_centavos": 24_019_500}])[0]
    assert r["das_recalculado_centavos"] == 1_883_610
    assert r["das_segregado_centavos"] == 2_003_707
    assert r["dif_segregado"] == 2_003_707 - 1_883_610
    sem = mf.conferir_das([{"competencia": "01/2026", "receita_centavos": 100, "rbt12_centavos": 100}])[0]
    assert sem["das_segregado_centavos"] is None


def test_conferir_ipi_vendas_credito_usado() -> None:
    from sistema.erp import motor_fiscal as mf
    r = mf.conferir_ipi_vendas([
        {"competencia": "01/2026", "ipi_destacado_centavos": 3_469_289, "ipi_di_centavos": 0, "darf_centavos": 3_469_289},
        {"competencia": "04/2026", "ipi_destacado_centavos": 4_179_504, "ipi_di_centavos": 4_071_307, "darf_centavos": 108_197},
    ])
    assert r["linhas"][0]["credito_usado_centavos"] == 0
    assert r["linhas"][1]["credito_usado_centavos"] == 4_179_504 - 108_197
    assert r["totais"]["darf_centavos"] == 3_469_289 + 108_197


def test_conferir_ipi_vendas_darf_sem_destaque_nao_vira_credito_negativo() -> None:
    from sistema.erp import motor_fiscal as mf
    r = mf.conferir_ipi_vendas([
        {"competencia": "12/2025", "ipi_destacado_centavos": 0, "ipi_di_centavos": 0, "darf_centavos": 628_417},
        {"competencia": "03/2026", "ipi_destacado_centavos": 3_993_722, "ipi_di_centavos": 0, "darf_centavos": 3_318_023},
    ])
    assert r["linhas"][0]["credito_usado_centavos"] == 0
    assert r["linhas"][0]["darf_sem_destaque_centavos"] == 628_417
    assert r["linhas"][1]["credito_usado_centavos"] == 3_993_722 - 3_318_023
    assert r["totais"]["credito_usado_centavos"] == 3_993_722 - 3_318_023
    assert r["totais"]["darf_sem_destaque_centavos"] == 628_417


def test_montar_vendas_com_itens_liga_st_ipi_e_das_segregado() -> None:
    from datetime import date
    emp = {"id": 1, "chave": "emp:meia_ponte", "dossie": "D3"}
    apuracoes = [{"id": 1, "competencia": "03/2026", "receita_bruta_centavos": 24_793_500, "rbt12_centavos": 72_515_000,
                  "tributo_apurado_centavos": 1_883_610, "doc_ref": "PGDAS"}]
    guias_outras = [{"tipo_guia": "DARF_IPI", "competencia": "03/2026", "qtd": 1, "valor_total_centavos": 50_000}]
    itens = [
        # NF-e 3239 (DF, contribuinte): ST devido 99.957 pelo motor; destacado 120.000 (MVA ajustada).
        {"data_emissao": date(2026, 3, 10), "uf_destino": "DF", "ind_ie_destinatario": 1, "ncm_hs": "4011.40.00",
         "valor_total_centavos": 379_200, "ipi_centavos": 56_880, "st_centavos": 120_000},
        # consumidor final (9): fora da ST; NCM nacional: fora da receita de importados.
        {"data_emissao": date(2026, 3, 11), "uf_destino": "GO", "ind_ie_destinatario": 9, "ncm_hs": "6506.10.00",
         "valor_total_centavos": 10_000, "ipi_centavos": 0, "st_centavos": 0},
    ]
    params = [
        {"categoria": "icms_st_mva", "codigo": "MVA:4011.40.00", "aliquota_micro": 320_000},
        {"categoria": "icms", "codigo": "ALIQ_INTERNA:DF", "aliquota_micro": 200_000},
        {"categoria": "icms", "codigo": "ALIQ_INTERESTADUAL:IMPORTADO", "aliquota_micro": 40_000},
    ]
    adicoes = [{"data_registro": date(2026, 3, 2), "ncm": "4011.40.00", "ipi_centavos": 30_000}]
    r = repo_d3._montar_vendas(emp, apuracoes, [], guias_outras, itens, params, adicoes)

    assert r["st"]["totais"]["devido_centavos"] == 99_957
    assert r["st"]["totais"]["dif_com_st_centavos"] == 99_957 - 120_000
    assert r["st"]["ausentes"] == []
    assert r["competencias"][0]["receita_importados_centavos"] == 379_200
    assert r["competencias"][0]["das_segregado_centavos"] is not None
    ipi = r["ipi"]["linhas"][0]
    assert (ipi["ipi_destacado_centavos"], ipi["ipi_di_centavos"], ipi["darf_centavos"]) == (56_880, 30_000, 50_000)
    assert ipi["credito_usado_centavos"] == 6_880

    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}
    app.jinja_env.globals["dossie_ativo"] = lambda: "D3"
    with app.test_request_context("/fiscal/vendas"):
        html = app.jinja_env.get_template("fiscal_vendas.html").render(**r)
    for marca in ("tabela-das-segregado-f6", "tabela-st-f6", "tabela-ipi-f6", "999,57", "68,80"):
        assert marca in html, marca

    dados_doc = {"emitido_em": datetime(2026, 12, 5, 16, 0, 0),
                 "empresa": {"id": 1, "chave": "emp:rota_sul_d2", "nome_curto": "X", "razao_social": "X Ltda."},
                 "estabelecimentos": [], "rt": {"nome": "RT", "crc": "CRC"}, "secoes": {}, "quarentena": [],
                 "pendencias_total": 0, "vendas": r}
    pdf = emissor_dossie3.html_documento("d3_06_vendas", para_web=True, dados=dados_doc)
    for marca in ("Tabela 3 — DAS com a revenda", "Tabela 4 — ICMS-ST", "Tabela 5 — IPI", "999,57", "68,80"):
        assert marca in pdf, marca

    sem_param = repo_d3._montar_vendas(emp, apuracoes, [], guias_outras, itens, [], adicoes)
    assert sem_param["st"]["totais"] is None and sem_param["st"]["ausentes"]
    sem_itens = repo_d3._montar_vendas(emp, apuracoes, [], guias_outras)
    assert sem_itens["st"] is None and sem_itens["ipi"] is None
    with app.test_request_context("/fiscal/vendas"):
        html = app.jinja_env.get_template("fiscal_vendas.html").render(**sem_itens)
    assert "bloco-nfe-f6" in html and "tabela-st-f6" not in html

    # Planilha: Anexo II e DAS segregado na aba Vendas_Simples; ST item a item na aba ICMS_ST.
    params_wb = [{**p, "descricao": p["codigo"]} for p in params]
    wb = planilha_dossie3._montar_workbook_d3({"parametros_fiscais": params_wb, "importacao": {}, "vendas": r, "nfse": {}})
    ws = wb["Vendas_Simples"]
    assert ws.cell(5, 7).value == "Faixa Anexo II" and ws.cell(6, 10).value == 0.045
    assert ws.cell(14, 13).value == 3792.0
    assert ws.cell(14, 15).value == "=ROUND(M14*N14,2)+ROUND((B14-M14)*G14,2)"
    assert ws.cell(14, 16).value == "=O14-I14"
    st = wb["ICMS_ST"]
    assert [st.cell(6, c).value for c in (1, 2, 3, 4, 5)] == ["03/2026", "DF", "4011.40.00", 3792.0, 568.8]
    assert st.cell(6, 6).value == "=Parametros_Fiscais!D6"   # MVA
    assert st.cell(6, 7).value == "=Parametros_Fiscais!D7"   # alíquota interna DF
    assert st.cell(6, 8).value == "=Parametros_Fiscais!D8"   # interestadual de importado
    assert st.cell(6, 10).value == "=MAX(ROUND(I6*G6-D6*H6,2),0)"
    assert st.cell(7, 1).value == "Total"  # o item de consumidor final fica fora, como no motor
    assert st.cell(12, 10).value == 999.57 and st.cell(12, 12).value == "=J7-J12"
