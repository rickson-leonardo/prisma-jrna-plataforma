from decimal import Decimal

import pytest

from sistema.d4.motor_reforma import (
    ALIQUOTAS_DIDATICAS,
    ALIQUOTA_REGULAR,
    FONTE_PREMISSAS_ENUNCIADO,
    NOTA_PREMISSA_DIDATICA,
    OBSERVACAO_MODELO_A,
    PERCENTUAL_DAS,
    PREMISSAS_ENUNCIADO,
    ROTULO_PROJECAO_ANUAL,
    simular,
    simular_cenarios,
)


def _empresa_fixture(
    *,
    receita_bruta: int = 1_000_000,
    vendas_b2b: int = 800_000,
    vendas_b2c: int = 200_000,
    pct_interestadual: Decimal = Decimal("25.00"),
    importados: int = 400_000,
    compras_nacionais: int = 100_000,
    servicos_logisticos_aduaneiros: int = 50_000,
    fretes_sobre_vendas: int = 30_000,
    outras_creditaveis: int = 20_000,
    total_creditaveis: int | None = None,
) -> dict:
    if total_creditaveis is None:
        total_creditaveis = (
            importados
            + compras_nacionais
            + servicos_logisticos_aduaneiros
            + fretes_sobre_vendas
            + outras_creditaveis
        )
    return {
        "receita_bruta": receita_bruta,
        "vendas_b2b": vendas_b2b,
        "vendas_b2c": vendas_b2c,
        "pct_interestadual": pct_interestadual,
        "importados": importados,
        "compras_nacionais": compras_nacionais,
        "servicos_logisticos_aduaneiros": servicos_logisticos_aduaneiros,
        "fretes_sobre_vendas": fretes_sobre_vendas,
        "outras_creditaveis": outras_creditaveis,
        "total_creditaveis": total_creditaveis,
    }


def test_constantes_e_estrutura_premissas_enunciado():
    assert PREMISSAS_ENUNCIADO["fonte"] == FONTE_PREMISSAS_ENUNCIADO
    assert "rota_sul" in PREMISSAS_ENUNCIADO
    assert "meia_ponte" in PREMISSAS_ENUNCIADO
    assert "conjunto" not in PREMISSAS_ENUNCIADO
    assert ALIQUOTA_REGULAR == Decimal("0.10")
    assert PERCENTUAL_DAS == Decimal("0.035")
    assert ALIQUOTAS_DIDATICAS["nota"] == NOTA_PREMISSA_DIDATICA
    assert isinstance(PREMISSAS_ENUNCIADO["rota_sul"]["pct_interestadual"], Decimal)
    assert isinstance(PREMISSAS_ENUNCIADO["meia_ponte"]["pct_interestadual"], Decimal)


def test_formulas_modelo_a_b_comparacao_e_anual():
    premissas = {
        "fonte": "fixture sintética",
        "rota_sul": _empresa_fixture(
            receita_bruta=1_000_000,
            vendas_b2b=800_000,
            vendas_b2c=200_000,
            importados=400_000,
            compras_nacionais=100_000,
            servicos_logisticos_aduaneiros=50_000,
            fretes_sobre_vendas=30_000,
            outras_creditaveis=20_000,
        ),
        "meia_ponte": _empresa_fixture(
            receita_bruta=2_000_000,
            vendas_b2b=1_500_000,
            vendas_b2c=500_000,
            importados=600_000,
            compras_nacionais=200_000,
            servicos_logisticos_aduaneiros=100_000,
            fretes_sobre_vendas=50_000,
            outras_creditaveis=50_000,
        ),
    }

    res = simular(premissas, ALIQUOTA_REGULAR, PERCENTUAL_DAS)

    assert res["alertas"] == []
    assert res["parametros"]["nota"] == NOTA_PREMISSA_DIDATICA

    rs_m = res["rota_sul"]["mensal"]
    assert rs_m["modelo_a"] == {
        "ibs_cbs_no_das": 35_000,
        "credito_clientes_b2b": 28_000,
        "credito_proprio": 0,
        "observacao": OBSERVACAO_MODELO_A,
    }
    assert rs_m["modelo_b"] == {
        "debito": 100_000,
        "credito_aquisicoes": 60_000,
        "liquido": 40_000,
        "credito_clientes_b2b": 80_000,
    }
    assert rs_m["comparacao"] == {
        "diferenca_recolhimento": 5_000,
        "ganho_credito_clientes": 52_000,
        "participacao_b2b": Decimal("0.8"),
    }

    rs_a = res["rota_sul"]["anual"]
    assert rs_a["rotulo"] == ROTULO_PROJECAO_ANUAL
    assert rs_a["modelo_a"]["ibs_cbs_no_das"] == 35_000 * 12
    assert rs_a["modelo_a"]["credito_clientes_b2b"] == 28_000 * 12
    assert rs_a["modelo_a"]["credito_proprio"] == 0
    assert rs_a["modelo_b"]["debito"] == 100_000 * 12
    assert rs_a["modelo_b"]["credito_aquisicoes"] == 60_000 * 12
    assert rs_a["modelo_b"]["liquido"] == 40_000 * 12
    assert rs_a["modelo_b"]["credito_clientes_b2b"] == 80_000 * 12
    assert rs_a["comparacao"]["diferenca_recolhimento"] == 5_000 * 12
    assert rs_a["comparacao"]["ganho_credito_clientes"] == 52_000 * 12
    assert rs_a["comparacao"]["participacao_b2b"] == Decimal("0.8")


def test_conjunto_como_soma_das_duas_empresas():
    premissas = {
        "rota_sul": _empresa_fixture(
            receita_bruta=1_000_000,
            vendas_b2b=750_000,
            vendas_b2c=250_000,
            importados=300_000,
            compras_nacionais=0,
            servicos_logisticos_aduaneiros=0,
            fretes_sobre_vendas=0,
            outras_creditaveis=0,
        ),
        "meia_ponte": _empresa_fixture(
            receita_bruta=3_000_000,
            vendas_b2b=2_250_000,
            vendas_b2c=750_000,
            importados=1_200_000,
            compras_nacionais=0,
            servicos_logisticos_aduaneiros=0,
            fretes_sobre_vendas=0,
            outras_creditaveis=0,
        ),
    }

    res = simular(premissas, ALIQUOTA_REGULAR, PERCENTUAL_DAS)
    rs = res["rota_sul"]
    mp = res["meia_ponte"]
    cj = res["conjunto"]

    assert cj["premissas"]["receita_bruta"] == 4_000_000
    assert cj["premissas"]["vendas_b2b"] == 3_000_000
    assert cj["premissas"]["total_creditaveis"] == 1_500_000

    for bloco, chaves in (
        ("modelo_a", ("ibs_cbs_no_das", "credito_clientes_b2b", "credito_proprio")),
        ("modelo_b", ("debito", "credito_aquisicoes", "liquido", "credito_clientes_b2b")),
        ("comparacao", ("diferenca_recolhimento", "ganho_credito_clientes")),
    ):
        for chave in chaves:
            assert cj["mensal"][bloco][chave] == rs["mensal"][bloco][chave] + mp["mensal"][bloco][chave]
            assert cj["anual"][bloco][chave] == rs["anual"][bloco][chave] + mp["anual"][bloco][chave]

    assert cj["mensal"]["comparacao"]["participacao_b2b"] == Decimal("0.75")
    assert cj["anual"]["rotulo"] == ROTULO_PROJECAO_ANUAL


def test_arredondamento_round_half_up():
    # 25 * 0.10 = 2.5 -> ROUND_HALF_UP = 3 (ROUND_HALF_EVEN seria 2)
    # 15 * 0.10 = 1.5 -> ROUND_HALF_UP = 2
    # 14 * 0.10 = 1.4 -> 1
    # 300 * 0.035 = 10.5 -> ROUND_HALF_UP = 11 (ROUND_HALF_EVEN seria 10)
    premissas = {
        "rota_sul": _empresa_fixture(
            receita_bruta=25,
            vendas_b2b=15,
            vendas_b2c=10,
            importados=14,
            compras_nacionais=0,
            servicos_logisticos_aduaneiros=0,
            fretes_sobre_vendas=0,
            outras_creditaveis=0,
        ),
        "meia_ponte": _empresa_fixture(
            receita_bruta=300,
            vendas_b2b=100,
            vendas_b2c=200,
            importados=25,
            compras_nacionais=0,
            servicos_logisticos_aduaneiros=0,
            fretes_sobre_vendas=0,
            outras_creditaveis=0,
        ),
    }

    res = simular(premissas, Decimal("0.10"), Decimal("0.035"))

    rs_m = res["rota_sul"]["mensal"]
    assert rs_m["modelo_b"]["debito"] == 3
    assert rs_m["modelo_b"]["credito_clientes_b2b"] == 2
    assert rs_m["modelo_b"]["credito_aquisicoes"] == 1
    assert rs_m["modelo_b"]["liquido"] == 2
    # 25 * 0.035 = 0.875 -> 1; 15 * 0.035 = 0.525 -> 1
    assert rs_m["modelo_a"]["ibs_cbs_no_das"] == 1
    assert rs_m["modelo_a"]["credito_clientes_b2b"] == 1

    mp_m = res["meia_ponte"]["mensal"]
    # 300 * 0.035 = 10.5 -> 11; 100 * 0.035 = 3.5 -> 4
    assert mp_m["modelo_a"]["ibs_cbs_no_das"] == 11
    assert mp_m["modelo_a"]["credito_clientes_b2b"] == 4
    assert mp_m["modelo_b"]["credito_aquisicoes"] == 3

    # Conjunto soma os valores já arredondados de cada empresa
    cj_m = res["conjunto"]["mensal"]
    assert cj_m["modelo_b"]["debito"] == rs_m["modelo_b"]["debito"] + mp_m["modelo_b"]["debito"]
    assert cj_m["modelo_b"]["credito_aquisicoes"] == (
        rs_m["modelo_b"]["credito_aquisicoes"] + mp_m["modelo_b"]["credito_aquisicoes"]
    )


def test_alerta_divergencia_total_creditaveis_sem_ajustar():
    premissas = {
        "rota_sul": _empresa_fixture(
            receita_bruta=1_000_000,
            vendas_b2b=500_000,
            vendas_b2c=500_000,
            importados=300_000,
            compras_nacionais=100_000,
            servicos_logisticos_aduaneiros=0,
            fretes_sobre_vendas=0,
            outras_creditaveis=0,
            total_creditaveis=450_000,  # soma dos componentes é 400_000 (+50_000)
        ),
        "meia_ponte": _empresa_fixture(
            receita_bruta=1_000_000,
            vendas_b2b=500_000,
            vendas_b2c=500_000,
            importados=200_000,
            compras_nacionais=0,
            servicos_logisticos_aduaneiros=0,
            fretes_sobre_vendas=0,
            outras_creditaveis=0,
            total_creditaveis=200_000,
        ),
    }

    res = simular(premissas, ALIQUOTA_REGULAR, PERCENTUAL_DAS)

    assert len(res["alertas"]) == 1
    alerta = res["alertas"][0]
    assert alerta["empresa"] == "rota_sul"
    assert alerta["total_informado"] == 450_000
    assert alerta["soma_componentes"] == 400_000
    assert alerta["diferenca"] == 50_000

    # Não ajusta: crédito de aquisições usa o total_creditaveis informado (450_000 * 0.10 = 45_000)
    assert res["rota_sul"]["mensal"]["modelo_b"]["credito_aquisicoes"] == 45_000


def test_simular_cenarios_sem_e_com_apurado():
    sem_apurado = simular_cenarios(None)
    assert sem_apurado["apurado"] is None
    assert sem_apurado["diferencas"] is None
    assert sem_apurado["enunciado"]["fonte"] == FONTE_PREMISSAS_ENUNCIADO
    assert set(sem_apurado["enunciado"].keys()) >= {"rota_sul", "meia_ponte", "conjunto", "alertas"}

    apurado_fix = {
        "fonte": "fixture apurada",
        "rota_sul": _empresa_fixture(receita_bruta=1_000_000, vendas_b2b=700_000, vendas_b2c=300_000),
        "meia_ponte": _empresa_fixture(receita_bruta=2_000_000, vendas_b2b=1_800_000, vendas_b2c=200_000),
    }
    com_apurado = simular_cenarios(apurado_fix)
    en = com_apurado["enunciado"]
    ap = com_apurado["apurado"]
    df = com_apurado["diferencas"]

    for entidade in ("rota_sul", "meia_ponte", "conjunto"):
        assert df[entidade]["premissas"]["receita_bruta"] == (
            ap[entidade]["premissas"]["receita_bruta"] - en[entidade]["premissas"]["receita_bruta"]
        )
        assert df[entidade]["mensal"]["modelo_a"]["ibs_cbs_no_das"] == (
            ap[entidade]["mensal"]["modelo_a"]["ibs_cbs_no_das"]
            - en[entidade]["mensal"]["modelo_a"]["ibs_cbs_no_das"]
        )
        assert df[entidade]["mensal"]["modelo_b"]["liquido"] == (
            ap[entidade]["mensal"]["modelo_b"]["liquido"]
            - en[entidade]["mensal"]["modelo_b"]["liquido"]
        )
        assert df[entidade]["mensal"]["comparacao"]["participacao_b2b"] == (
            ap[entidade]["mensal"]["comparacao"]["participacao_b2b"]
            - en[entidade]["mensal"]["comparacao"]["participacao_b2b"]
        )
        assert df[entidade]["anual"]["modelo_b"]["liquido"] == (
            df[entidade]["mensal"]["modelo_b"]["liquido"] * 12
        )


def test_borda_receita_zero_e_liquido_negativo():
    premissas = {
        "rota_sul": _empresa_fixture(
            receita_bruta=0,
            vendas_b2b=0,
            vendas_b2c=0,
            importados=0,
            compras_nacionais=0,
            servicos_logisticos_aduaneiros=0,
            fretes_sobre_vendas=0,
            outras_creditaveis=0,
        ),
        "meia_ponte": _empresa_fixture(
            receita_bruta=500_000,
            vendas_b2b=500_000,
            vendas_b2c=0,
            importados=800_000,
            compras_nacionais=0,
            servicos_logisticos_aduaneiros=0,
            fretes_sobre_vendas=0,
            outras_creditaveis=0,
        ),
    }

    res = simular(premissas, ALIQUOTA_REGULAR, PERCENTUAL_DAS)
    assert res["rota_sul"]["mensal"]["comparacao"]["participacao_b2b"] == Decimal("0")
    assert res["meia_ponte"]["mensal"]["modelo_b"]["liquido"] == -30_000
    assert res["meia_ponte"]["mensal"]["comparacao"]["diferenca_recolhimento"] == -47_500


def test_validacao_de_entrada():
    premissas_float = {
        "rota_sul": _empresa_fixture(receita_bruta=1000.0),  # type: ignore[arg-type]
        "meia_ponte": _empresa_fixture(),
    }
    with pytest.raises(TypeError):
        simular(premissas_float)

    premissas_ok = {"rota_sul": _empresa_fixture(), "meia_ponte": _empresa_fixture()}
    with pytest.raises(ValueError):
        simular(premissas_ok, aliquota_regular=Decimal("-0.01"))

    with pytest.raises(KeyError):
        simular({"rota_sul": _empresa_fixture()})
