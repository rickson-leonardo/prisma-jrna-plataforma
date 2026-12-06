"""Motor fiscal puro do Dossie 3 (F5 Importacao e F8 Auditoria de NFS-e).

Sem acesso a banco de dados e sem aliquotas ou respostas juridicas fixadas:
todos os valores monetarios estao em centavos inteiros e as aliquotas em unidades
micro (1,50% = 15_000), com arredondamento Decimal ROUND_HALF_UP.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Mapping, Sequence

from sistema.erp.motor_contabil import FAIXAS_ANEXO_I, aliquota_efetiva_simples

_UM = Decimal("1")
_ESCALA_MICRO = Decimal("1000000")
_ESCALA_MICRO_INT = 1_000_000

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


_TRIBUTOS_ADICAO: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("ii", ("ii_centavos",)),
    ("ipi", ("ipi_centavos",)),
    ("pis", ("pis_imp_centavos", "pis_centavos")),
    ("cofins", ("cofins_imp_centavos", "cofins_centavos")),
)


def _fmt_brl(centavos: int) -> str:
    sinal = "-" if centavos < 0 else ""
    reais = abs(int(centavos)) / 100.0
    num = f"{reais:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sinal}R$ {num}"


def _fmt_pct_micro(micro: int) -> str:
    pct = Decimal(int(micro)) / Decimal("10000")
    s = f"{pct:.2f}".replace(".", ",")
    return f"{s}%"


def _normalizar_ncm(ncm: Any) -> str:
    return str(ncm or "").strip()


def _ncm_digitos(ncm: str) -> str:
    return "".join(ch for ch in ncm if ch.isdigit())


def _buscar_aliquotas_ncm(
    ncm: str,
    aliquotas_por_ncm: Mapping[str, Mapping[str, int | None]],
) -> Mapping[str, int | None]:
    if not aliquotas_por_ncm:
        return {}
    if ncm in aliquotas_por_ncm:
        return aliquotas_por_ncm[ncm]
    dig = _ncm_digitos(ncm)
    if dig:
        for k, v in aliquotas_por_ncm.items():
            if _ncm_digitos(str(k)) == dig:
                return v
    return {}


def calcular_adicao(
    va_centavos: int,
    aliq: Mapping[str, int | None],
) -> dict[str, Any]:
    """Calcula II, IPI (em cascata sobre VA+II), PIS e COFINS de uma adicao de DI."""
    va = int(va_centavos)
    rates = aliq or {}
    ausentes: list[str] = []

    ii_micro = rates.get("ii")
    if ii_micro is None:
        ausentes.append("ii")
        ii_val: int | None = None
    else:
        ii_val = _aplicar_aliquota(va, int(ii_micro))

    ipi_micro = rates.get("ipi")
    if ipi_micro is None:
        ausentes.append("ipi")
        ipi_val: int | None = None
    elif ii_val is None:
        ipi_val = None
    else:
        ipi_val = _aplicar_aliquota(va + ii_val, int(ipi_micro))

    pis_micro = rates.get("pis")
    if pis_micro is None:
        ausentes.append("pis")
        pis_val: int | None = None
    else:
        pis_val = _aplicar_aliquota(va, int(pis_micro))

    cofins_micro = rates.get("cofins")
    if cofins_micro is None:
        ausentes.append("cofins")
        cofins_val: int | None = None
    else:
        cofins_val = _aplicar_aliquota(va, int(cofins_micro))

    valores = (ii_val, ipi_val, pis_val, cofins_val)
    total_federais = sum(v for v in valores if v is not None) if all(v is not None for v in valores) else None

    return {
        "va_centavos": va,
        "ii_centavos": ii_val,
        "ipi_centavos": ipi_val,
        "pis_centavos": pis_val,
        "cofins_centavos": cofins_val,
        "total_federais_centavos": total_federais,
        "ausentes": ausentes,
    }


def base_icms_importacao(
    componentes_centavos: Sequence[int],
    aliq_icms_micro: int,
) -> dict[str, Any]:
    """Calcula a base e o ICMS-Importacao 'por dentro': base = round(soma / (1 - aliq))."""
    micro = int(aliq_icms_micro)
    if micro < 0 or micro >= 1_000_000:
        raise ValueError("Alíquota de ICMS inválida (deve estar entre 0% e menor que 100%).")

    soma = sum(int(c) for c in componentes_centavos)
    aliq_dec = Decimal(micro) / _ESCALA_MICRO
    divisor = _UM - aliq_dec
    base = int((Decimal(soma) / divisor).quantize(_UM, rounding=ROUND_HALF_UP))
    icms = _aplicar_aliquota(base, micro)

    aliq_txt = _fmt_pct_micro(micro)
    divisor_txt = f"{divisor:.6f}".rstrip("0").rstrip(".").replace(".", ",")
    memoria = (
        f"Base = {_fmt_brl(soma)} / (1 - {aliq_txt}) = {_fmt_brl(soma)} / {divisor_txt} = {_fmt_brl(base)}; "
        f"ICMS = {_fmt_brl(base)} × {aliq_txt} = {_fmt_brl(icms)}"
    )
    return {
        "soma_componentes_centavos": soma,
        "aliquota_micro": micro,
        "base_centavos": base,
        "icms_centavos": icms,
        "memoria": memoria,
    }


def conferir_di(
    adicoes: Sequence[Mapping[str, Any]],
    aliquotas_por_ncm: Mapping[str, Mapping[str, int | None]],
    despesas_centavos: Sequence[int],
    aliq_icms_micro: int | None,
    icms_guia_centavos: int | None,
) -> dict[str, Any]:
    """Recalcula cada adicao da DI, totaliza tributos federais e apura o ICMS 'por dentro'."""
    ausentes: list[str] = []

    def _add_ausente(item: str) -> None:
        if item not in ausentes:
            ausentes.append(item)

    resultados_adicoes: list[dict[str, Any]] = []
    tot_va = 0
    tot_decl: dict[str, int] = {"ii": 0, "ipi": 0, "pis": 0, "cofins": 0}
    tot_rec: dict[str, int | None] = {"ii": 0, "ipi": 0, "pis": 0, "cofins": 0}

    for ad in adicoes or []:
        ncm = _normalizar_ncm(ad.get("ncm"))
        va_raw = ad.get("valor_aduaneiro_centavos")
        if va_raw is None:
            va_raw = ad.get("va_centavos")
        va = int(va_raw or 0)
        tot_va += va

        aliq_ncm = _buscar_aliquotas_ncm(ncm, aliquotas_por_ncm)
        calc = calcular_adicao(va, aliq_ncm)

        for aus in calc["ausentes"]:
            _add_ausente(f"{aus.upper()} (NCM {ncm or '—'})")

        decl_ad: dict[str, int] = {}
        rec_ad: dict[str, int | None] = {}
        dif_ad: dict[str, int | None] = {}

        for trib, cols in _TRIBUTOS_ADICAO:
            decl_val = 0
            for col in cols:
                if col in ad and ad[col] is not None:
                    decl_val = int(ad[col])
                    break
            rec_val = calc[f"{trib}_centavos"]
            dif_val = (rec_val - decl_val) if rec_val is not None else None

            decl_ad[trib] = decl_val
            rec_ad[trib] = rec_val
            dif_ad[trib] = dif_val

            tot_decl[trib] += decl_val
            if rec_val is None or tot_rec[trib] is None:
                tot_rec[trib] = None
            else:
                tot_rec[trib] += rec_val

        decl_ad["total"] = sum(decl_ad[t] for t, _ in _TRIBUTOS_ADICAO)
        rec_ad["total"] = calc["total_federais_centavos"]
        dif_ad["total"] = (rec_ad["total"] - decl_ad["total"]) if rec_ad["total"] is not None else None

        resultados_adicoes.append({
            "numero_adicao": str(ad.get("numero_adicao") or ""),
            "ncm": ncm,
            "va_centavos": va,
            "aliquotas": {t: aliq_ncm.get(t) for t, _ in _TRIBUTOS_ADICAO},
            "declarado": decl_ad,
            "recalculado": rec_ad,
            "diferenca": dif_ad,
            "ausentes": calc["ausentes"],
        })

    if not resultados_adicoes:
        for trib, _ in _TRIBUTOS_ADICAO:
            tot_rec[trib] = None

    tot_dif: dict[str, int | None] = {
        trib: (tot_rec[trib] - tot_decl[trib]) if tot_rec[trib] is not None else None
        for trib, _ in _TRIBUTOS_ADICAO
    }
    tot_decl["total"] = sum(tot_decl[t] for t, _ in _TRIBUTOS_ADICAO)
    if all(tot_rec[t] is not None for t, _ in _TRIBUTOS_ADICAO):
        tot_rec["total"] = sum(int(tot_rec[t]) for t, _ in _TRIBUTOS_ADICAO)  # type: ignore[arg-type]
        tot_dif["total"] = tot_rec["total"] - tot_decl["total"]
    else:
        tot_rec["total"] = None
        tot_dif["total"] = None

    despesas_list = [int(d) for d in (despesas_centavos or [])]
    despesas_total = sum(despesas_list)

    icms_info: dict[str, Any] | None = None
    if aliq_icms_micro is None:
        _add_ausente("ICMS (GO_IMPORTACAO)")
    elif resultados_adicoes and all(tot_rec[t] is not None for t, _ in _TRIBUTOS_ADICAO):
        componentes = [
            tot_va,
            int(tot_rec["ii"]),      # type: ignore[arg-type]
            int(tot_rec["ipi"]),     # type: ignore[arg-type]
            int(tot_rec["pis"]),     # type: ignore[arg-type]
            int(tot_rec["cofins"]),  # type: ignore[arg-type]
            *despesas_list,
        ]
        icms_info = base_icms_importacao(componentes, int(aliq_icms_micro))

    guia_val = int(icms_guia_centavos) if icms_guia_centavos is not None else None
    dif_icms = (
        (icms_info["icms_centavos"] - guia_val)
        if (icms_info is not None and guia_val is not None)
        else None
    )

    return {
        "adicoes": resultados_adicoes,
        "totais": {
            "va_centavos": tot_va,
            "declarado": tot_decl,
            "recalculado": tot_rec,
            "diferenca": tot_dif,
            "despesas_centavos": despesas_total,
        },
        "icms": {
            "aliquota_micro": int(aliq_icms_micro) if aliq_icms_micro is not None else None,
            "soma_componentes_centavos": icms_info["soma_componentes_centavos"] if icms_info else None,
            "base_centavos": icms_info["base_centavos"] if icms_info else None,
            "icms_centavos": icms_info["icms_centavos"] if icms_info else None,
            "memoria": icms_info["memoria"] if icms_info else None,
            "guia_centavos": guia_val,
            "diferenca_centavos": dif_icms,
        },
        "ausentes": ausentes,
    }


def _faixa_anexo_i(rbt12_centavos: int) -> int:
    rbt = max(0, int(rbt12_centavos))
    for idx, (limite, _, _) in enumerate(FAIXAS_ANEXO_I, start=1):
        if rbt <= limite:
            return idx
    return len(FAIXAS_ANEXO_I)


def conferir_das(competencias: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Recalcula o DAS pelo Anexo I (LC 123/2006) e confronta com PGDAS-D e guia DAS.

    # ponytail: segregação de ST/monofásico entra como premissa em versão futura;
    # esta versão aplica a alíquota efetiva integral do Anexo I sobre a receita da competência.
    """
    resultado: list[dict[str, Any]] = []
    for item in competencias or []:
        receita = int(item.get("receita_centavos") or 0)
        rbt12 = int(item.get("rbt12_centavos") or 0)
        das_decl_raw = item.get("das_declarado_centavos")
        das_decl = int(das_decl_raw) if das_decl_raw is not None else None
        das_guia_raw = item.get("das_guia_centavos")
        das_guia = int(das_guia_raw) if das_guia_raw is not None else None

        faixa = _faixa_anexo_i(rbt12)
        aliq_dec = aliquota_efetiva_simples(rbt12, "Anexo_I")
        aliq_micro = int((aliq_dec * _ESCALA_MICRO).quantize(_UM, rounding=ROUND_HALF_UP))
        das_recalc = int((Decimal(receita) * aliq_dec).quantize(_UM, rounding=ROUND_HALF_UP))
        dif_decl = (das_recalc - das_decl) if das_decl is not None else None
        dif_guia = (das_recalc - das_guia) if das_guia is not None else None

        # Revenda de importado pelo importador (equiparado a industrial) vai ao Anexo II
        # (LC 123/2006, art. 18, par. 4o, II; Res. CGSN 140/2018, art. 25, par. 1o, II; ADI RFB 1/2018).
        imp_raw = item.get("receita_importados_centavos")
        das_seg = aliq_ii_micro = None
        if imp_raw is not None:
            imp = min(int(imp_raw), receita)
            aliq_ii = aliquota_efetiva_simples(rbt12, "Anexo_II")
            aliq_ii_micro = int((aliq_ii * _ESCALA_MICRO).quantize(_UM, rounding=ROUND_HALF_UP))
            das_seg = (int((Decimal(imp) * aliq_ii).quantize(_UM, rounding=ROUND_HALF_UP))
                       + int((Decimal(receita - imp) * aliq_dec).quantize(_UM, rounding=ROUND_HALF_UP)))

        linha = dict(item)
        linha.update({
            "competencia": str(item.get("competencia") or ""),
            "receita_centavos": receita,
            "rbt12_centavos": rbt12,
            "das_declarado_centavos": das_decl,
            "das_guia_centavos": das_guia,
            "faixa": faixa,
            "aliquota_efetiva_micro": aliq_micro,
            "das_recalculado_centavos": das_recalc,
            "dif_declarado": dif_decl,
            "dif_guia": dif_guia,
            "aliquota_anexo_ii_micro": aliq_ii_micro,
            "das_segregado_centavos": das_seg,
            "dif_segregado": (das_seg - das_decl) if (das_seg is not None and das_decl is not None) else None,
        })
        resultado.append(linha)
    return resultado


def calcular_st_item(
    valor_centavos: int,
    ipi_centavos: int,
    mva_micro: int,
    aliq_interna_micro: int,
    aliq_propria_micro: int,
) -> dict[str, int]:
    """ICMS-ST de um item: BC = (valor + IPI) x (1 + MVA); ST = BC x aliq. interna - valor x aliq. propria.

    Remetente optante do Simples usa a MVA original, sem ajuste (Conv. ICMS 142/2018, cl. 11a, par. 1o),
    e deduz o ICMS proprio pela aliquota interestadual (cl. 13a, par. 1o) ou interna, se a venda for interna.
    """
    bc = _aplicar_aliquota(int(valor_centavos) + int(ipi_centavos), _ESCALA_MICRO_INT + int(mva_micro))
    st = int((Decimal(bc) * Decimal(int(aliq_interna_micro)) / _ESCALA_MICRO
              - Decimal(int(valor_centavos)) * Decimal(int(aliq_propria_micro)) / _ESCALA_MICRO).quantize(_UM, rounding=ROUND_HALF_UP))
    return {"bc_centavos": bc, "st_centavos": max(st, 0)}


def conferir_st_vendas(
    itens: Sequence[Mapping[str, Any]],
    mva_micro_por_tipo: Mapping[str, int],
    aliq_interna_micro_por_uf: Mapping[str, int],
    aliq_interestadual_micro: int,
    uf_origem: str,
) -> dict[str, Any]:
    """Recalcula o ICMS-ST item a item e confronta com o destacado nas NF-e de venda.

    Item: competencia, uf_destino, contribuinte (bool), tipo_produto, valor_centavos, ipi_centavos, st_centavos.
    So entram itens sujeitos a ST: tipo_produto com MVA cadastrada e destinatario contribuinte.
    Devolve linhas por (competencia, UF) e totais: diferenca nas notas com ST (margem) e ST nao retida.
    """
    linhas: dict[tuple[str, str], dict[str, Any]] = {}
    ausentes: list[str] = []
    tot = {"destacado": 0, "devido": 0, "dif_com_st": 0, "nao_retida": 0, "itens": 0}
    for it in itens or []:
        tipo = str(it.get("tipo_produto") or "")
        if tipo not in mva_micro_por_tipo or not it.get("contribuinte"):
            continue
        uf = str(it.get("uf_destino") or "")
        ai = aliq_interna_micro_por_uf.get(uf)
        if ai is None:
            if f"alíquota interna {uf}" not in ausentes:
                ausentes.append(f"alíquota interna {uf}")
            continue
        ap = ai if uf == uf_origem else int(aliq_interestadual_micro)
        calc = calcular_st_item(int(it.get("valor_centavos") or 0), int(it.get("ipi_centavos") or 0),
                                int(mva_micro_por_tipo[tipo]), int(ai), ap)
        dest = int(it.get("st_centavos") or 0)
        chave = (str(it.get("competencia") or ""), uf)
        ln = linhas.setdefault(chave, {"competencia": chave[0], "uf": uf, "itens": 0, "destacado_centavos": 0,
                                       "devido_centavos": 0, "dif_com_st_centavos": 0, "nao_retida_centavos": 0})
        ln["itens"] += 1
        ln["destacado_centavos"] += dest
        ln["devido_centavos"] += calc["st_centavos"]
        tot["itens"] += 1
        tot["destacado"] += dest
        tot["devido"] += calc["st_centavos"]
        if dest:
            ln["dif_com_st_centavos"] += calc["st_centavos"] - dest
            tot["dif_com_st"] += calc["st_centavos"] - dest
        else:
            ln["nao_retida_centavos"] += calc["st_centavos"]
            tot["nao_retida"] += calc["st_centavos"]
    ordenadas = sorted(linhas.values(), key=lambda x: (x["competencia"][3:] + x["competencia"][:2], x["uf"]))
    for ln in ordenadas:
        ln["diferenca_centavos"] = ln["devido_centavos"] - ln["destacado_centavos"]
    return {
        "linhas": ordenadas,
        "totais": {
            "itens": tot["itens"],
            "destacado_centavos": tot["destacado"],
            "devido_centavos": tot["devido"],
            "diferenca_centavos": tot["devido"] - tot["destacado"],
            "dif_com_st_centavos": tot["dif_com_st"],
            "nao_retida_centavos": tot["nao_retida"],
        },
        "ausentes": ausentes,
    }


def conferir_ipi_vendas(competencias: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """IPI do importador optante: destacado nas vendas x IPI pago na DI x DARF recolhido.

    No Simples o IPI da revenda de importado esta dentro do DAS (Anexo II) e nao ha credito (LC 123/2006, art. 23):
    todo DARF de IPI e pagamento fora do regime; o credito usado e destacado - DARF (nunca negativo).
    DARF maior que o destacado (ex.: competencia sem NF-e no acervo) vai em darf_sem_destaque_centavos.
    Item: competencia, ipi_destacado_centavos, ipi_di_centavos, darf_centavos.
    """
    linhas = []
    tot = {"ipi_destacado_centavos": 0, "ipi_di_centavos": 0, "darf_centavos": 0,
           "credito_usado_centavos": 0, "darf_sem_destaque_centavos": 0}
    for c in competencias or []:
        dest = int(c.get("ipi_destacado_centavos") or 0)
        di = int(c.get("ipi_di_centavos") or 0)
        darf = int(c.get("darf_centavos") or 0)
        lin = {"competencia": str(c.get("competencia") or ""), "ipi_destacado_centavos": dest,
               "ipi_di_centavos": di, "darf_centavos": darf, "credito_usado_centavos": max(dest - darf, 0),
               "darf_sem_destaque_centavos": max(darf - dest, 0)}
        linhas.append(lin)
        for k in tot:
            tot[k] += lin[k]
    return {"linhas": linhas, "totais": tot}
