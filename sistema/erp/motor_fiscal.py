"""Motor fiscal puro para auditoria de retencoes em NFS-e (Dossie 3 — F8).

Sem acesso a banco de dados e sem aliquotas ou respostas juridicas fixadas:
todos os valores monetarios estao em centavos inteiros e as aliquotas em unidades
micro (1,50% = 15_000), com arredondamento Decimal ROUND_HALF_UP.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Mapping, Sequence

_UM = Decimal("1")
_ESCALA_MICRO = Decimal("1000000")

_ITENS_QUALITATIVOS: tuple[tuple[str, str], ...] = (
    ("codigo_servico", "Código do serviço"),
    ("municipio_iss", "Município do ISS"),
)

_TRIBUTOS_CSRF: tuple[str, ...] = ("CSLL", "PIS", "COFINS")


def _aplicar_aliquota(base_centavos: int, aliquota_micro: int) -> int:
    valor = Decimal(base_centavos) * Decimal(aliquota_micro) / _ESCALA_MICRO
    return int(valor.quantize(_UM, rounding=ROUND_HALF_UP))


def _linha_quantitativa(item: str, informado: int, correto: int | None) -> dict[str, Any]:
    diferenca = (correto - informado) if correto is not None else None
    divergente = (diferenca != 0) if diferenca is not None else None
    return {
        "item": item,
        "informado": informado,
        "correto": correto,
        "diferenca_centavos": diferenca,
        "fundamento": "",
        "providencia": "",
        "divergente": divergente,
    }


def auditar_retencoes(
    nfse: Mapping[str, Any],
    aliquotas_micro: Mapping[str, int | None],
    iss_retido_pelo_tomador: bool | None,
    achados_qualitativos: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Audita as retencoes de uma NFS-e e devolve papel de trabalho de 6 linhas.

    # ponytail: 6 linhas fixas no papel de trabalho (Codigo, Municipio, IRRF,
    # CSLL/PIS/Cofins, ISSQN, Total/Liquido); desdobramento tributo a tributo fica
    # para a memoria/planilha quando necessario.
    """
    bruto = int(nfse["valor_bruto_centavos"])
    ret_in = nfse.get("retencoes_informadas") or {}
    ret = {k: int(ret_in.get(k) or 0) for k in ("ISS", "IRRF", "CSLL", "PIS", "COFINS")}
    aliq = aliquotas_micro or {}
    qual_por_item = {str(a["item"]): a for a in (achados_qualitativos or []) if "item" in a}

    ausentes: list[str] = []
    linhas: list[dict[str, Any]] = []

    for chave, rotulo in _ITENS_QUALITATIVOS:
        achado = qual_por_item.get(chave)
        if achado is None:
            ausentes.append(f"achado {chave}")
            linhas.append({
                "item": rotulo,
                "informado": "—",
                "correto": "—",
                "diferenca_centavos": None,
                "fundamento": "",
                "providencia": "",
                "divergente": None,
            })
        else:
            div_raw = achado.get("divergente")
            linhas.append({
                "item": rotulo,
                "informado": str(achado["informado"]),
                "correto": str(achado["correto"]),
                "diferenca_centavos": None,
                "fundamento": str(achado.get("fundamento") or ""),
                "providencia": str(achado.get("providencia") or ""),
                "divergente": bool(div_raw) if div_raw is not None else None,
            })

    irrf_micro = aliq.get("IRRF")
    if irrf_micro is None:
        ausentes.append("aliquota IRRF")
        irrf_correto: int | None = None
    else:
        irrf_correto = _aplicar_aliquota(bruto, int(irrf_micro))
    linhas.append(_linha_quantitativa("IRRF", ret["IRRF"], irrf_correto))

    csrf_informado = ret["CSLL"] + ret["PIS"] + ret["COFINS"]
    csrf_partes: list[int] = []
    for tributo in _TRIBUTOS_CSRF:
        micro = aliq.get(tributo)
        if micro is None:
            ausentes.append(f"aliquota {tributo}")
        else:
            csrf_partes.append(_aplicar_aliquota(bruto, int(micro)))
    csrf_correto: int | None = sum(csrf_partes) if len(csrf_partes) == len(_TRIBUTOS_CSRF) else None
    linhas.append(_linha_quantitativa("CSLL / PIS / Cofins", csrf_informado, csrf_correto))

    if iss_retido_pelo_tomador is True:
        iss_correto: int | None = ret["ISS"]
    elif iss_retido_pelo_tomador is False:
        iss_correto = 0
    else:
        ausentes.append("premissa retencao ISS")
        iss_correto = None
    linhas.append(_linha_quantitativa("ISSQN", ret["ISS"], iss_correto))

    total_informado = ret["IRRF"] + csrf_informado + ret["ISS"]
    if irrf_correto is None or csrf_correto is None or iss_correto is None:
        total_correto: int | None = None
    else:
        total_correto = irrf_correto + csrf_correto + iss_correto
    linhas.append(_linha_quantitativa("Total / Líquido", total_informado, total_correto))

    liquido_informado = bruto - total_informado
    liquido_correto = (bruto - total_correto) if total_correto is not None else None

    if any(linha["divergente"] is True for linha in linhas[2:]):
        conclusao = "não validado"
    elif any(linha["divergente"] is True for linha in linhas[:2]):
        conclusao = "validado com ressalva"
    elif not ausentes and all(linha["divergente"] is False for linha in linhas):
        conclusao = "validado"
    else:
        conclusao = "inconclusivo"

    return {
        "linhas": linhas,
        "ausentes": ausentes,
        "conclusao": conclusao,
        "liquido_informado_centavos": liquido_informado,
        "liquido_correto_centavos": liquido_correto,
    }
