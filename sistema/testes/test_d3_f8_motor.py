"""Testes puros do motor fiscal da auditoria de NFS-e (Dossie 3 — F8)."""

from __future__ import annotations

from sistema.erp.motor_fiscal import auditar_retencoes

_ITENS_ESPERADOS = [
    "Código do serviço",
    "Município do ISS",
    "IRRF",
    "CSLL / PIS / Cofins",
    "ISSQN",
    "Total / Líquido",
]

_CHAVES_LINHA = {
    "item",
    "informado",
    "correto",
    "diferenca_centavos",
    "fundamento",
    "providencia",
    "divergente",
}


def _achados_conformes() -> list[dict]:
    return [
        {
            "item": "codigo_servico",
            "informado": "99.01",
            "correto": "99.01",
            "fundamento": "Norma sintetica A",
            "providencia": "Nenhuma",
            "divergente": False,
        },
        {
            "item": "municipio_iss",
            "informado": "Cidade Alfa/XX",
            "correto": "Cidade Alfa/XX",
            "fundamento": "Norma sintetica B",
            "providencia": "Nenhuma",
            "divergente": False,
        },
    ]


def test_retorna_exatamente_6_linhas_na_ordem() -> None:
    res = auditar_retencoes(
        nfse={"valor_bruto_centavos": 100_000, "retencoes_informadas": {}},
        aliquotas_micro={"IRRF": 15_000, "CSLL": 10_000, "PIS": 6_500, "COFINS": 30_000},
        iss_retido_pelo_tomador=True,
        achados_qualitativos=_achados_conformes(),
    )
    assert len(res["linhas"]) == 6
    assert [linha["item"] for linha in res["linhas"]] == _ITENS_ESPERADOS
    for linha in res["linhas"]:
        assert set(linha.keys()) == _CHAVES_LINHA


def test_calculo_irrf_e_arredondamento_half_up() -> None:
    res = auditar_retencoes(
        nfse={"valor_bruto_centavos": 100_000, "retencoes_informadas": {"IRRF": 4_800}},
        aliquotas_micro={"IRRF": 48_000, "CSLL": 0, "PIS": 0, "COFINS": 0},
        iss_retido_pelo_tomador=False,
        achados_qualitativos=_achados_conformes(),
    )
    irrf = res["linhas"][2]
    assert irrf["correto"] == 4_800
    assert irrf["diferenca_centavos"] == 0
    assert irrf["divergente"] is False

    res_round = auditar_retencoes(
        nfse={"valor_bruto_centavos": 952_000, "retencoes_informadas": {"PIS": 6_188}},
        aliquotas_micro={"IRRF": 0, "CSLL": 0, "PIS": 6_500, "COFINS": 0},
        iss_retido_pelo_tomador=False,
        achados_qualitativos=_achados_conformes(),
    )
    assert res_round["linhas"][3]["correto"] == 6_188

    # Cada tributo da linha CSLL / PIS / Cofins arredonda separadamente (ROUND_HALF_UP):
    # 100 * 5000 / 1_000_000 = 0.5 -> 1 para cada tributo => soma 3 (e nao round(1.5) = 2).
    res_sep = auditar_retencoes(
        nfse={"valor_bruto_centavos": 100, "retencoes_informadas": {"CSLL": 1, "PIS": 1, "COFINS": 1}},
        aliquotas_micro={"IRRF": 0, "CSLL": 5_000, "PIS": 5_000, "COFINS": 5_000},
        iss_retido_pelo_tomador=False,
        achados_qualitativos=_achados_conformes(),
    )
    assert res_sep["linhas"][3]["correto"] == 3
    assert res_sep["linhas"][3]["divergente"] is False


def test_aliquota_irrf_ausente_nao_fabrica_valor() -> None:
    res = auditar_retencoes(
        nfse={
            "valor_bruto_centavos": 100_000,
            "retencoes_informadas": {"IRRF": 1_500, "CSLL": 1_000, "PIS": 650, "COFINS": 3_000, "ISS": 0},
        },
        aliquotas_micro={"IRRF": None, "CSLL": 10_000, "PIS": 6_500, "COFINS": 30_000},
        iss_retido_pelo_tomador=False,
        achados_qualitativos=_achados_conformes(),
    )
    assert res["linhas"][2]["correto"] is None
    assert res["linhas"][2]["diferenca_centavos"] is None
    assert res["linhas"][2]["divergente"] is None
    assert "aliquota IRRF" in res["ausentes"]
    assert res["linhas"][5]["correto"] is None
    assert res["liquido_informado_centavos"] == 93_850
    assert res["liquido_correto_centavos"] is None
    assert res["conclusao"] == "inconclusivo"


def test_iss_retido_falso_com_iss_informado_nao_validado() -> None:
    res = auditar_retencoes(
        nfse={
            "valor_bruto_centavos": 100_000,
            "retencoes_informadas": {"ISS": 5_000, "IRRF": 1_500, "CSLL": 1_000, "PIS": 650, "COFINS": 3_000},
        },
        aliquotas_micro={"IRRF": 15_000, "CSLL": 10_000, "PIS": 6_500, "COFINS": 30_000},
        iss_retido_pelo_tomador=False,
        achados_qualitativos=_achados_conformes(),
    )
    iss = res["linhas"][4]
    total = res["linhas"][5]
    assert iss["informado"] == 5_000
    assert iss["correto"] == 0
    assert iss["diferenca_centavos"] == -5_000
    assert iss["divergente"] is True
    assert total["informado"] == 11_150
    assert total["correto"] == 6_150
    assert total["diferenca_centavos"] == -5_000
    assert res["liquido_informado_centavos"] == 88_850
    assert res["liquido_correto_centavos"] == 93_850
    assert res["conclusao"] == "não validado"


def test_conclusoes_validado_ressalva_e_ausentes() -> None:
    nfse_ok = {
        "valor_bruto_centavos": 200_000,
        "retencoes_informadas": {"ISS": 4_000, "IRRF": 3_000, "CSLL": 2_000, "PIS": 1_300, "COFINS": 6_000},
    }
    aliq_ok = {"IRRF": 15_000, "CSLL": 10_000, "PIS": 6_500, "COFINS": 30_000}

    res_ok = auditar_retencoes(nfse_ok, aliq_ok, True, _achados_conformes())
    assert res_ok["ausentes"] == []
    assert res_ok["conclusao"] == "validado"
    assert res_ok["liquido_informado_centavos"] == 183_700
    assert res_ok["liquido_correto_centavos"] == 183_700

    achados_ressalva = _achados_conformes()
    achados_ressalva[0]["correto"] = "99.02"
    achados_ressalva[0]["divergente"] = True
    res_ressalva = auditar_retencoes(nfse_ok, aliq_ok, True, achados_ressalva)
    assert res_ressalva["conclusao"] == "validado com ressalva"
    assert res_ressalva["linhas"][0]["divergente"] is True

    res_ausentes = auditar_retencoes(nfse_ok, aliq_ok, None, [])
    assert "premissa retencao ISS" in res_ausentes["ausentes"]
    assert "achado codigo_servico" in res_ausentes["ausentes"]
    assert "achado municipio_iss" in res_ausentes["ausentes"]
    assert res_ausentes["linhas"][0]["informado"] == "—"
    assert res_ausentes["linhas"][0]["correto"] == "—"
    assert res_ausentes["linhas"][0]["divergente"] is None
    assert res_ausentes["conclusao"] == "inconclusivo"
