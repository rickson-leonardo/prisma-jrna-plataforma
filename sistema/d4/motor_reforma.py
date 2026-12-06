"""Motor puro de simulação dos Modelos A (Simples integral) e B (Simples híbrido) — Dossiê 4."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Mapping

FONTE_PREMISSAS_ENUNCIADO = "Atividade D4 Doc 1, seção 4 (média mensal jan–ago/2026)"
NOTA_PREMISSA_DIDATICA = "premissa didática; não é alíquota oficial"
ROTULO_PROJECAO_ANUAL = "projeção anual = média mensal × 12"
OBSERVACAO_MODELO_A = "no Simples integral a empresa não apropria crédito"

ALIQUOTA_REGULAR = Decimal("0.10")
PERCENTUAL_DAS = Decimal("0.035")

ALIQUOTAS_DIDATICAS: dict[str, Any] = {
    "aliquota_regular": ALIQUOTA_REGULAR,
    "percentual_das": PERCENTUAL_DAS,
    "nota": NOTA_PREMISSA_DIDATICA,
}

EMPRESAS = ("rota_sul", "meia_ponte")
COMPONENTES_CREDITAVEIS = (
    "importados",
    "compras_nacionais",
    "servicos_logisticos_aduaneiros",
    "fretes_sobre_vendas",
    "outras_creditaveis",
)
CHAVES_MONETARIAS = (
    "receita_bruta",
    "vendas_b2b",
    "vendas_b2c",
    *COMPONENTES_CREDITAVEIS,
    "total_creditaveis",
)

PREMISSAS_ENUNCIADO: dict[str, Any] = {
    "fonte": FONTE_PREMISSAS_ENUNCIADO,
    "rota_sul": {
        "receita_bruta": 23421184,
        "vendas_b2b": 17769931,
        "vendas_b2c": 5651253,
        "pct_interestadual": Decimal("0.00"),
        "importados": 19769770,
        "compras_nacionais": 0,
        "servicos_logisticos_aduaneiros": 1648238,
        "fretes_sobre_vendas": 0,
        "outras_creditaveis": 1413427,
        "total_creditaveis": 22831436,
    },
    "meia_ponte": {
        "receita_bruta": 39711163,
        "vendas_b2b": 39635344,
        "vendas_b2c": 75819,
        "pct_interestadual": Decimal("62.23"),
        "importados": 13744507,
        "compras_nacionais": 523600,
        "servicos_logisticos_aduaneiros": 2696698,
        "fretes_sobre_vendas": 1060139,
        "outras_creditaveis": 2112090,
        "total_creditaveis": 20137035,
    },
}


def _para_decimal(valor: Decimal | str | int | float, nome: str) -> Decimal:
    if isinstance(valor, bool):
        raise TypeError(f"{nome} deve ser numérico (Decimal), não bool.")
    dec = valor if isinstance(valor, Decimal) else Decimal(str(valor))
    if dec < 0:
        raise ValueError(f"{nome} não pode ser negativo.")
    return dec


def _exigir_centavos(dados: Mapping[str, Any], chave: str, empresa: str) -> int:
    if chave not in dados:
        raise KeyError(f"Chave obrigatória ausente em '{empresa}': '{chave}'.")
    valor = dados[chave]
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise TypeError(f"'{empresa}.{chave}' deve ser int em centavos, recebido {type(valor).__name__}.")
    return valor


def _arredondar_centavos(valor: Decimal) -> int:
    return int(valor.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _participacao_b2b(vendas_b2b: int, receita_bruta: int) -> Decimal:
    if receita_bruta == 0:
        return Decimal("0")
    return Decimal(vendas_b2b) / Decimal(receita_bruta)


def _projetar_anual(mensal: Mapping[str, Any]) -> dict[str, Any]:
    ma = mensal["modelo_a"]
    mb = mensal["modelo_b"]
    comp = mensal["comparacao"]
    return {
        "rotulo": ROTULO_PROJECAO_ANUAL,
        "modelo_a": {
            "ibs_cbs_no_das": ma["ibs_cbs_no_das"] * 12,
            "credito_clientes_b2b": ma["credito_clientes_b2b"] * 12,
            "credito_proprio": ma["credito_proprio"] * 12,
            "observacao": OBSERVACAO_MODELO_A,
        },
        "modelo_b": {
            "debito": mb["debito"] * 12,
            "credito_aquisicoes": mb["credito_aquisicoes"] * 12,
            "liquido": mb["liquido"] * 12,
            "credito_clientes_b2b": mb["credito_clientes_b2b"] * 12,
        },
        "comparacao": {
            "diferenca_recolhimento": comp["diferenca_recolhimento"] * 12,
            "ganho_credito_clientes": comp["ganho_credito_clientes"] * 12,
            "participacao_b2b": comp["participacao_b2b"],
        },
    }


def _simular_empresa(
    empresa: str,
    dados: Mapping[str, Any],
    aliquota_regular: Decimal,
    percentual_das: Decimal,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    premissas_norm: dict[str, Any] = {}
    for chave in CHAVES_MONETARIAS:
        if chave == "vendas_b2c" and chave not in dados:
            premissas_norm[chave] = 0
        else:
            premissas_norm[chave] = _exigir_centavos(dados, chave, empresa)

    if "pct_interestadual" in dados and dados["pct_interestadual"] is not None:
        premissas_norm["pct_interestadual"] = _para_decimal(
            dados["pct_interestadual"], f"{empresa}.pct_interestadual"
        )

    alertas: list[dict[str, Any]] = []
    soma_componentes = sum(premissas_norm[k] for k in COMPONENTES_CREDITAVEIS)
    total_informado = premissas_norm["total_creditaveis"]
    if total_informado != soma_componentes:
        diff = total_informado - soma_componentes
        alertas.append({
            "empresa": empresa,
            "codigo": "soma_total_creditaveis",
            "campo": "total_creditaveis",
            "total_informado": total_informado,
            "soma_componentes": soma_componentes,
            "diferenca": diff,
            "mensagem": (
                f"{empresa}: total_creditaveis ({total_informado}) diverge da soma dos "
                f"componentes ({soma_componentes}); diferença de {diff} centavo(s). "
                "Valor informado mantido sem ajuste."
            ),
        })

    receita_bruta = premissas_norm["receita_bruta"]
    vendas_b2b = premissas_norm["vendas_b2b"]

    ibs_cbs_no_das = _arredondar_centavos(Decimal(receita_bruta) * percentual_das)
    credito_b2b_a = _arredondar_centavos(Decimal(vendas_b2b) * percentual_das)

    debito_b = _arredondar_centavos(Decimal(receita_bruta) * aliquota_regular)
    credito_aquisicoes_b = _arredondar_centavos(Decimal(total_informado) * aliquota_regular)
    liquido_b = debito_b - credito_aquisicoes_b
    credito_b2b_b = _arredondar_centavos(Decimal(vendas_b2b) * aliquota_regular)

    mensal = {
        "modelo_a": {
            "ibs_cbs_no_das": ibs_cbs_no_das,
            "credito_clientes_b2b": credito_b2b_a,
            "credito_proprio": 0,
            "observacao": OBSERVACAO_MODELO_A,
        },
        "modelo_b": {
            "debito": debito_b,
            "credito_aquisicoes": credito_aquisicoes_b,
            "liquido": liquido_b,
            "credito_clientes_b2b": credito_b2b_b,
        },
        "comparacao": {
            "diferenca_recolhimento": liquido_b - ibs_cbs_no_das,
            "ganho_credito_clientes": credito_b2b_b - credito_b2b_a,
            "participacao_b2b": _participacao_b2b(vendas_b2b, receita_bruta),
        },
    }

    return {
        "premissas": premissas_norm,
        "mensal": mensal,
        "anual": _projetar_anual(mensal),
    }, alertas


def _montar_conjunto(rota_sul: Mapping[str, Any], meia_ponte: Mapping[str, Any]) -> dict[str, Any]:
    premissas_conj = {
        k: rota_sul["premissas"][k] + meia_ponte["premissas"][k]
        for k in CHAVES_MONETARIAS
    }
    rs_m = rota_sul["mensal"]
    mp_m = meia_ponte["mensal"]

    ibs_cbs_no_das = rs_m["modelo_a"]["ibs_cbs_no_das"] + mp_m["modelo_a"]["ibs_cbs_no_das"]
    credito_b2b_a = rs_m["modelo_a"]["credito_clientes_b2b"] + mp_m["modelo_a"]["credito_clientes_b2b"]

    debito_b = rs_m["modelo_b"]["debito"] + mp_m["modelo_b"]["debito"]
    credito_aquisicoes_b = rs_m["modelo_b"]["credito_aquisicoes"] + mp_m["modelo_b"]["credito_aquisicoes"]
    liquido_b = debito_b - credito_aquisicoes_b
    credito_b2b_b = rs_m["modelo_b"]["credito_clientes_b2b"] + mp_m["modelo_b"]["credito_clientes_b2b"]

    mensal = {
        "modelo_a": {
            "ibs_cbs_no_das": ibs_cbs_no_das,
            "credito_clientes_b2b": credito_b2b_a,
            "credito_proprio": 0,
            "observacao": OBSERVACAO_MODELO_A,
        },
        "modelo_b": {
            "debito": debito_b,
            "credito_aquisicoes": credito_aquisicoes_b,
            "liquido": liquido_b,
            "credito_clientes_b2b": credito_b2b_b,
        },
        "comparacao": {
            "diferenca_recolhimento": liquido_b - ibs_cbs_no_das,
            "ganho_credito_clientes": credito_b2b_b - credito_b2b_a,
            "participacao_b2b": _participacao_b2b(
                premissas_conj["vendas_b2b"], premissas_conj["receita_bruta"]
            ),
        },
    }

    return {
        "premissas": premissas_conj,
        "mensal": mensal,
        "anual": _projetar_anual(mensal),
    }


def _diferencas_periodo(en: Mapping[str, Any], ap: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "modelo_a": {
            k: ap["modelo_a"][k] - en["modelo_a"][k]
            for k in ("ibs_cbs_no_das", "credito_clientes_b2b", "credito_proprio")
        },
        "modelo_b": {
            k: ap["modelo_b"][k] - en["modelo_b"][k]
            for k in ("debito", "credito_aquisicoes", "liquido", "credito_clientes_b2b")
        },
        "comparacao": {
            k: ap["comparacao"][k] - en["comparacao"][k]
            for k in ("diferenca_recolhimento", "ganho_credito_clientes", "participacao_b2b")
        },
    }


def _diferencas_cenarios(enunciado: Mapping[str, Any], apurado: Mapping[str, Any]) -> dict[str, Any]:
    """Calcula diferenca por linha (apurado - enunciado) para empresas e conjunto."""
    resultado: dict[str, Any] = {}
    for entidade in (*EMPRESAS, "conjunto"):
        en = enunciado[entidade]
        ap = apurado[entidade]
        diff_premissas: dict[str, Any] = {
            k: ap["premissas"][k] - en["premissas"][k]
            for k in CHAVES_MONETARIAS
        }
        if "pct_interestadual" in en["premissas"] and "pct_interestadual" in ap["premissas"]:
            diff_premissas["pct_interestadual"] = (
                ap["premissas"]["pct_interestadual"] - en["premissas"]["pct_interestadual"]
            )
        diff_anual = _diferencas_periodo(en["anual"], ap["anual"])
        diff_anual["rotulo"] = ROTULO_PROJECAO_ANUAL
        resultado[entidade] = {
            "premissas": diff_premissas,
            "mensal": _diferencas_periodo(en["mensal"], ap["mensal"]),
            "anual": diff_anual,
        }
    return resultado


def simular(
    premissas: Mapping[str, Any],
    aliquota_regular: Decimal | str | int | float = ALIQUOTA_REGULAR,
    percentual_das: Decimal | str | int | float = PERCENTUAL_DAS,
) -> dict[str, Any]:
    """Simula Modelos A e B para rota_sul, meia_ponte e conjunto (soma das duas empresas)."""
    aliq_reg = _para_decimal(aliquota_regular, "aliquota_regular")
    pct_das = _para_decimal(percentual_das, "percentual_das")

    for emp in EMPRESAS:
        if emp not in premissas:
            raise KeyError(f"Empresa obrigatória ausente em premissas: '{emp}'.")

    rota_sul, alertas_rs = _simular_empresa("rota_sul", premissas["rota_sul"], aliq_reg, pct_das)
    meia_ponte, alertas_mp = _simular_empresa("meia_ponte", premissas["meia_ponte"], aliq_reg, pct_das)
    conjunto = _montar_conjunto(rota_sul, meia_ponte)

    return {
        "fonte": premissas.get("fonte"),
        "parametros": {
            "aliquota_regular": aliq_reg,
            "percentual_das": pct_das,
            "nota": NOTA_PREMISSA_DIDATICA,
        },
        "rota_sul": rota_sul,
        "meia_ponte": meia_ponte,
        "conjunto": conjunto,
        "alertas": [*alertas_rs, *alertas_mp],
    }


def simular_cenarios(
    premissas_apuradas: Mapping[str, Any] | None = None,
    aliquota_regular: Decimal | str | int | float = ALIQUOTA_REGULAR,
    percentual_das: Decimal | str | int | float = PERCENTUAL_DAS,
) -> dict[str, Any]:
    """Simula o cenário do enunciado e, se informado, o cenário apurado com diferenças por linha."""
    enunciado = simular(PREMISSAS_ENUNCIADO, aliquota_regular, percentual_das)
    if premissas_apuradas is None:
        return {
            "enunciado": enunciado,
            "apurado": None,
            "diferencas": None,
        }
    apurado = simular(premissas_apuradas, aliquota_regular, percentual_das)
    return {
        "enunciado": enunciado,
        "apurado": apurado,
        "diferencas": _diferencas_cenarios(enunciado, apurado),
    }
