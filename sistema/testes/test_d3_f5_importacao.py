"""Testes puros (sem banco) da Estacao F5 — Calculo dos tributos na importacao (Dossie 3)."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

import pytest

from sistema.erp.motor_fiscal import (
    base_icms_importacao,
    calcular_adicao,
    conferir_di,
)
from sistema.web import ajuda, emissor_dossie3, planilha_dossie3, repo_d3, rotulos
from sistema.web.app import create_app


def _parametros_sinteticos() -> list[dict[str, Any]]:
    return [
        {
            "id": 501,
            "categoria": "ii",
            "codigo": "9901.10.00",
            "descricao": "II sintetico item A",
            "aliquota_micro": 100_000,  # 10,00%
            "norma_citada": "Norma sintetica TEC A",
            "link_oficial": "https://exemplo.gov.br/tec-a",
            "data_consulta": "2026-11-20",
            "status_validacao": "pendente_revisao",
            "justificativa_contadora": None,
        },
        {
            "id": 502,
            "categoria": "ipi",
            "codigo": "9901.10.00",
            "descricao": "IPI sintetico item A",
            "aliquota_micro": 200_000,  # 20,00%
            "norma_citada": "Norma sintetica TIPI A",
            "link_oficial": "https://exemplo.gov.br/tipi-a",
            "data_consulta": "2026-11-20",
            "status_validacao": "homologado_contadora",
            "justificativa_contadora": "Conferido em fonte sintetica.",
        },
        {
            "id": 503,
            "categoria": "pis_cofins_imp",
            "codigo": "PIS:9901.10.00",
            "descricao": "PIS-Imp sintetico item A",
            "aliquota_micro": 20_000,  # 2,00%
            "norma_citada": "Norma sintetica PIS A",
            "link_oficial": "https://exemplo.gov.br/pis-a",
            "data_consulta": "2026-11-20",
            "status_validacao": "homologado_contadora",
            "justificativa_contadora": "Conferido em fonte sintetica.",
        },
        {
            "id": 504,
            "categoria": "pis_cofins_imp",
            "codigo": "COFINS:9901.10.00",
            "descricao": "COFINS-Imp sintetico item A",
            "aliquota_micro": 80_000,  # 8,00%
            "norma_citada": "Norma sintetica COFINS A",
            "link_oficial": "https://exemplo.gov.br/cofins-a",
            "data_consulta": "2026-11-20",
            "status_validacao": "homologado_contadora",
            "justificativa_contadora": "Conferido em fonte sintetica.",
        },
        {
            "id": 505,
            "categoria": "ii",
            "codigo": "9902.20.00",
            "descricao": "II sintetico item B",
            "aliquota_micro": 150_000,  # 15,00%
            "norma_citada": "Norma sintetica TEC B",
            "link_oficial": None,
            "data_consulta": "2026-11-20",
            "status_validacao": "pendente_revisao",
            "justificativa_contadora": None,
        },
        {
            "id": 506,
            "categoria": "icms",
            "codigo": "GO_IMPORTACAO",
            "descricao": "ICMS-Importacao sintetico",
            "aliquota_micro": 200_000,  # 20,00%
            "norma_citada": "Norma sintetica ICMS",
            "link_oficial": "https://exemplo.gov.br/icms",
            "data_consulta": "2026-11-20",
            "status_validacao": "pendente_revisao",
            "justificativa_contadora": None,
        },
    ]


def _contexto_f5_sintetico() -> dict[str, Any]:
    emp = {"id": 1, "chave": "emp:rota_sul_d2", "dossie": "D3", "nome_curto": "Empresa Sintetica"}
    dis = [
        {
            "id": 10,
            "numero_di": "99/0000100-1",
            "data_registro": "2026-03-10",
            "moeda": "USD",
            "taxa_micro": 5_000_000,
            "taxa_texto": "5,0000",
            "valor_aduaneiro_brl_centavos": 100_000,
            "doc_ref": "DI-SINT-01",
            "importador_nome": "Importadora Sintetica Alfa Ltda.",
            "importador_cnpj": "00.000.000/0001-11",
        },
        {
            "id": 11,
            "numero_di": "99/0000200-2",
            "data_registro": "2026-04-15",
            "moeda": "USD",
            "taxa_micro": 5_200_000,
            "taxa_texto": "5,2000",
            "valor_aduaneiro_brl_centavos": 50_000,
            "doc_ref": "DI-SINT-02",
            "importador_nome": "Importadora Sintetica Alfa Ltda.",
            "importador_cnpj": "00.000.000/0001-11",
        },
    ]
    adicoes = [
        {
            "id": 101,
            "di_id": 10,
            "numero_adicao": "001",
            "ncm": "9901.10.00",
            "valor_aduaneiro_centavos": 100_000,
            "ii_centavos": 10_000,
            "ipi_centavos": 21_500,  # declarado diferente do recalculado (22_000)
            "pis_imp_centavos": 2_000,
            "cofins_imp_centavos": 8_000,
        },
        {
            "id": 102,
            "di_id": 11,
            "numero_adicao": "001",
            "ncm": "9902.20.00",  # faltam IPI/PIS/COFINS -> gera ausentes
            "valor_aduaneiro_centavos": 50_000,
            "ii_centavos": 7_500,
            "ipi_centavos": 5_000,
            "pis_imp_centavos": 1_000,
            "cofins_imp_centavos": 4_000,
        },
    ]
    guias = [
        {
            "id": 701,
            "tipo_guia": "DARE_GO_ICMS_IMP",
            "competencia": "03/2026",
            "data_vencimento": "2026-03-12",
            "valor_principal_centavos": 35_000,
            "valor_total_centavos": 35_000,
            "uf": "GO",
            "doc_ref": "DARE-SINT-03",
        },
    ]
    return repo_d3._montar_importacao(emp, dis, adicoes, _parametros_sinteticos(), guias)


def test_calcular_adicao_cascata_ipi_sobre_va_mais_ii_e_half_up() -> None:
    # VA = 100_000 (R$ 1.000,00); II 10% = 10_000; IPI 20% sobre (100_000 + 10_000) = 22_000 (nao 20_000)
    res = calcular_adicao(
        100_000,
        {"ii": 100_000, "ipi": 200_000, "pis": 20_000, "cofins": 80_000},
    )
    assert res["ii_centavos"] == 10_000
    assert res["ipi_centavos"] == 22_000
    assert res["pis_centavos"] == 2_000
    assert res["cofins_centavos"] == 8_000
    assert res["total_federais_centavos"] == 42_000
    assert res["ausentes"] == []

    # Arredondamento ROUND_HALF_UP: 100 * 5_000 / 1_000_000 = 0.5 -> 1
    res_r = calcular_adicao(
        100,
        {"ii": 5_000, "ipi": 500_000, "pis": 5_000, "cofins": 5_000},
    )
    assert res_r["ii_centavos"] == 1
    # IPI = (100 + 1) * 50% = 50.5 -> 51
    assert res_r["ipi_centavos"] == 51
    assert res_r["pis_centavos"] == 1
    assert res_r["cofins_centavos"] == 1


def test_calcular_adicao_aliquota_ausente_nao_fabrica_valor() -> None:
    res = calcular_adicao(
        100_000,
        {"ii": 100_000, "ipi": None, "pis": 20_000},
    )
    assert res["ii_centavos"] == 10_000
    assert res["ipi_centavos"] is None
    assert res["pis_centavos"] == 2_000
    assert res["cofins_centavos"] is None
    assert res["total_federais_centavos"] is None
    assert res["ausentes"] == ["ipi", "cofins"]

    # Sem II, o IPI em cascata (VA + II) tambem fica None
    res_sem_ii = calcular_adicao(
        100_000,
        {"ii": None, "ipi": 150_000, "pis": 20_000, "cofins": 80_000},
    )
    assert res_sem_ii["ii_centavos"] is None
    assert res_sem_ii["ipi_centavos"] is None
    assert res_sem_ii["ausentes"] == ["ii"]


def test_base_icms_importacao_por_dentro_e_memoria() -> None:
    # Soma = 80_000; aliq = 20% (200_000) -> base = 80_000 / 0.8 = 100_000; icms = 20_000
    res = base_icms_importacao([50_000, 10_000, 15_000, 5_000], 200_000)
    assert res["soma_componentes_centavos"] == 80_000
    assert res["base_centavos"] == 100_000
    assert res["icms_centavos"] == 20_000
    assert "800,00" in res["memoria"]
    assert "20,00%" in res["memoria"]
    assert "1.000,00" in res["memoria"]
    assert "200,00" in res["memoria"]

    # Teste com arredondamento por dentro: soma 100_000, aliq 19% -> 100_000 / 0.81 = 123_456.7901 -> 123_457
    # ICMS = 123_457 * 0.19 = 23_456.83 -> 23_457
    res19 = base_icms_importacao([100_000], 190_000)
    assert res19["base_centavos"] == 123_457
    assert res19["icms_centavos"] == 23_457

    with pytest.raises(ValueError, match="ICMS"):
        base_icms_importacao([100_000], 1_000_000)


def test_conferir_di_diferencas_icms_com_despesas_e_ausentes() -> None:
    adicoes = [
        {
            "numero_adicao": "001",
            "ncm": "9901.10.00",
            "valor_aduaneiro_centavos": 100_000,
            "ii_centavos": 10_000,
            "ipi_centavos": 21_500,  # dif +500
            "pis_imp_centavos": 2_000,
            "cofins_imp_centavos": 8_000,
        },
        {
            "numero_adicao": "002",
            "ncm": "9901.10.00",
            "valor_aduaneiro_centavos": 50_000,
            "ii_centavos": 5_100,   # dif -100 (recalc 5_000)
            "ipi_centavos": 11_000,
            "pis_imp_centavos": 1_000,
            "cofins_imp_centavos": 4_000,
        },
    ]
    aliq = {
        "9901.10.00": {"ii": 100_000, "ipi": 200_000, "pis": 20_000, "cofins": 80_000},
    }
    # Recalculado total: VA 150_000, II 15_000, IPI 33_000, PIS 3_000, COFINS 12_000, despesas 7_000 -> soma = 220_000
    # ICMS 20%: base = 220_000 / 0.8 = 275_000; icms = 55_000; guia = 54_000 -> dif = +1_000
    res = conferir_di(
        adicoes=adicoes,
        aliquotas_por_ncm=aliq,
        despesas_centavos=[5_000, 2_000],
        aliq_icms_micro=200_000,
        icms_guia_centavos=54_000,
    )
    assert res["ausentes"] == []
    assert res["adicoes"][0]["diferenca"]["ipi"] == 500
    assert res["adicoes"][1]["diferenca"]["ii"] == -100
    assert res["totais"]["va_centavos"] == 150_000
    assert res["totais"]["recalculado"] == {
        "ii": 15_000,
        "ipi": 33_000,
        "pis": 3_000,
        "cofins": 12_000,
        "total": 63_000,
    }
    assert res["totais"]["diferenca"]["total"] == 400
    assert res["totais"]["despesas_centavos"] == 7_000
    assert res["icms"]["soma_componentes_centavos"] == 220_000
    assert res["icms"]["base_centavos"] == 275_000
    assert res["icms"]["icms_centavos"] == 55_000
    assert res["icms"]["guia_centavos"] == 54_000
    assert res["icms"]["diferenca_centavos"] == 1_000
    assert res["icms"]["memoria"] is not None

    # Sem aliquota de ICMS e sem guia
    res_sem_icms = conferir_di(adicoes, aliq, [], None, None)
    assert "ICMS (GO_IMPORTACAO)" in res_sem_icms["ausentes"]
    assert res_sem_icms["icms"]["base_centavos"] is None
    assert res_sem_icms["icms"]["icms_centavos"] is None
    assert res_sem_icms["icms"]["diferenca_centavos"] is None


def test_render_fiscal_importacao_rotas_ajuda_e_doc05() -> None:
    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}
    app.jinja_env.globals["dossie_ativo"] = lambda: "D3"
    ctx = _contexto_f5_sintetico()

    # Verifica casamento da guia: DI 1 casou por mes 2026-03, DI 2 (2026-04) ficou sem guia
    assert ctx["dis"][0]["guia_icms"] is not None
    assert ctx["dis"][0]["resultado"]["icms"]["guia_centavos"] == 35_000
    assert ctx["dis"][1]["guia_icms"] is None
    assert ctx["dis"][1]["resultado"]["icms"]["guia_centavos"] is None
    assert len(ctx["dis"][1]["resultado"]["ausentes"]) == 3

    with app.test_request_context("/fiscal/importacao"):
        html = app.jinja_env.get_template("fiscal_importacao.html").render(**ctx)

    assert "Estação F5 · Dossiê 3" in html
    assert "Cálculo dos tributos na importação" in html
    assert (
        "Operação de Goiânia conduzida pela Meia Ponte Pneus e Acessórios (Carta dos Sócios, itens 1–3)"
    ) in html
    assert "IOF, Siscomex e AFRMM de cada DI" in html
    assert "99/0000100-1" in html
    assert "99/0000200-2" in html
    assert "Importadora Sintetica Alfa Ltda." in html
    assert "9901.10.00" in html
    assert "9902.20.00" in html
    assert "Parâmetros ausentes" in html
    assert 'data-modo="consulta"' in html
    assert "data-help-missing" not in html

    # Todos os fieldsets crud-fs iniciam desabilitados
    fieldsets = re.findall(r'<fieldset\b[^>]*class="[^"]*crud-fs[^"]*"[^>]*>', html)
    assert len(fieldsets) == len(ctx["parametros"])
    for fs in fieldsets:
        assert "disabled" in fs

    # 100% dos <label> possuem icone de ajuda m.tip(...)
    labels = re.findall(r"<label\b.*?</label>", html, flags=re.S)
    assert labels
    sem_tip = [lb[:120] for lb in labels if 'class="tip"' not in lb]
    assert not sem_tip, f"Labels sem tip: {sem_tip[:3]}"

    # Rotas, rotulos e ajuda
    assert "fiscal_importacao" in app.view_functions
    assert "post_fiscal_importacao_parametro_salvar" in app.view_functions
    for cat in ("ii", "ipi", "pis_cofins_imp", "icms"):
        assert cat in rotulos.ROTULOS["categoria_parametro"]
    assert set(ajuda.ESTACOES["fiscal_importacao"].keys()) == {"titulo", "pratica", "desenviesar", "dossie"}

    # Doc 05 (d3_05_importacao)
    info = emissor_dossie3.DOCUMENTOS["d3_05_importacao"]
    assert info["arquivo"] == "05_Calculo_Importacao.pdf"
    assert info["nn"] == "05"
    assert info["curto"] == "Tributos na importação"
    assert info["titulo"] == "Cálculo dos tributos na importação — memória por DI"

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
        "secoes": {},
        "quarentena": [],
        "pendencias_total": 3,
        "importacao": ctx,
    }
    pdf_html = emissor_dossie3.html_documento("d3_05_importacao", para_web=True, dados=dados_doc)
    assert "Cálculo dos tributos na importação — memória por DI" in pdf_html
    assert "Carta dos Sócios, itens 1–3" in pdf_html
    assert "IOF, Siscomex e AFRMM de cada DI" in pdf_html
    assert "99/0000100-1" in pdf_html
    assert "9901.10.00" in pdf_html
    assert "—" in pdf_html


def test_planilha_d3_aba_importacao_com_formulas_vivas() -> None:
    ctx = _contexto_f5_sintetico()
    dados_wb = {
        "parametros_fiscais": ctx["parametros"],
        "importacao": ctx,
        "nfse": {},
    }
    wb = planilha_dossie3._montar_workbook_d3(dados_wb)
    assert "Importacao" in wb.sheetnames
    ws = wb["Importacao"]

    # Linha 6 = adicao 001 da DI 1 (NCM 9901.10.00: todas as aliquotas cadastradas nas linhas 6..9 de Parametros_Fiscais)
    assert ws.cell(6, 1).value == "99/0000100-1"
    assert ws.cell(6, 2).value == "001"
    assert ws.cell(6, 3).value == "9901.10.00"
    assert ws.cell(6, 4).value == 1000.0

    # Aliquotas referenciando Parametros_Fiscais
    assert ws.cell(6, 5).value == "=Parametros_Fiscais!D6"   # II
    assert ws.cell(6, 9).value == "=Parametros_Fiscais!D7"   # IPI
    assert ws.cell(6, 13).value == "=Parametros_Fiscais!D8"  # PIS
    assert ws.cell(6, 17).value == "=Parametros_Fiscais!D9"  # COFINS

    # Formulas de calculo: II = ROUND(VA*aliq,2), IPI sobre VA+II, PIS, COFINS e diferencas
    assert ws.cell(6, 6).value == "=ROUND(D6*E6,2)"
    assert ws.cell(6, 8).value == "=F6-G6"
    assert ws.cell(6, 10).value == "=ROUND((D6+F6)*I6,2)"
    assert ws.cell(6, 12).value == "=J6-K6"
    assert ws.cell(6, 14).value == "=ROUND(D6*M6,2)"
    assert ws.cell(6, 16).value == "=N6-O6"
    assert ws.cell(6, 18).value == "=ROUND(D6*Q6,2)"
    assert ws.cell(6, 20).value == "=R6-S6"
    assert ws.cell(6, 21).value == "=F6+J6+N6+R6"
    assert ws.cell(6, 23).value == "=U6-V6"

    # Linha 7 = adicao 001 da DI 2 (NCM 9902.20.00: so II na linha 10; IPI/PIS/COFINS ausentes -> "—")
    assert ws.cell(7, 5).value == "=Parametros_Fiscais!D10"
    assert ws.cell(7, 6).value == "=ROUND(D7*E7,2)"
    assert ws.cell(7, 9).value == "—"
    assert ws.cell(7, 10).value == "—"

    # Linha 8 = Total Geral com =SUM(...)
    assert ws.cell(8, 1).value == "Total Geral"
    assert ws.cell(8, 4).value == "=SUM(D6:D7)"

    # Bloco ICMS por dentro abaixo (header na linha 10, DI 1 na linha 11)
    assert ws.cell(10, 1).value == "DI"
    assert ws.cell(11, 1).value == "99/0000100-1"
    assert ws.cell(10, 3).value == "Despesas aduaneiras (R$)"
    assert isinstance(ws.cell(11, 3).value, float)  # IOF + Siscomex + AFRMM da DI (premissa lida do documento)
    assert ws.cell(11, 4).value == "=Parametros_Fiscais!D11"
    assert ws.cell(11, 5).value == "=ROUND((B11+C11)/(1-D11),2)"
    assert ws.cell(11, 6).value == "=ROUND(E11*D11,2)"
    assert ws.cell(11, 7).value == 350.0
    assert ws.cell(11, 8).value == "=F11-G11"


def test_montar_importacao_soma_despesas_da_di_na_base_do_icms() -> None:
    emp = {"id": 1, "chave": "emp:sint"}
    dis = [{"id": 1, "numero_di": "X", "data_registro": "2026-02-13",
            "iof_centavos": 1_000, "siscomex_centavos": 2_000, "afrmm_centavos": None}]
    adicoes = [{"id": 1, "di_id": 1, "numero_adicao": "001", "ncm": "9901.10.00",
                "valor_aduaneiro_centavos": 100_000, "ii_centavos": 10_000, "ipi_centavos": 22_000,
                "pis_imp_centavos": 2_000, "cofins_imp_centavos": 8_000}]
    sem = repo_d3._montar_importacao(emp, [{**dis[0], "iof_centavos": None, "siscomex_centavos": None}],
                                     adicoes, _parametros_sinteticos(), [])
    com = repo_d3._montar_importacao(emp, dis, adicoes, _parametros_sinteticos(), [])
    assert com["dis"][0]["resultado"]["totais"]["despesas_centavos"] == 3_000
    soma_sem = sem["dis"][0]["resultado"]["icms"]["soma_componentes_centavos"]
    assert com["dis"][0]["resultado"]["icms"]["soma_componentes_centavos"] == soma_sem + 3_000
