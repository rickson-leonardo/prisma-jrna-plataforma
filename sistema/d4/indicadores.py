"""Indicadores puros da Parte II do Dossiê 4.

Funções puras sobre o dicionário produzido por ``sistema.d4.base.carregar()``.
Dinheiro sempre em centavos inteiros (``int``); percentuais em ``Decimal``.
"""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re
from typing import Any, Mapping, Sequence
import unicodedata

from sistema.d4.base import carregar
from sistema.d4.classificar_banco import CREDITAVEL_POR_CATEGORIA, classificar, resumo
from sistema.d4.diagnostico import MESES_D4
from sistema.d4.motor_reforma import (
    CHAVES_MONETARIAS,
    EMPRESAS,
    PREMISSAS_ENUNCIADO,
    ROTULO_PROJECAO_ANUAL,
)

EMPRESA_ROTA_SUL = 2
EMPRESA_MEIA_PONTE = 3
EMPRESA_POR_SLUG: dict[str, int] = {
    "rota_sul": EMPRESA_ROTA_SUL,
    "meia_ponte": EMPRESA_MEIA_PONTE,
}
SLUG_POR_EMPRESA: dict[int, str] = {v: k for k, v in EMPRESA_POR_SLUG.items()}

TETO_SIMPLES = 480_000_000  # R$ 4.800.000,00 em centavos
FONTE_TETO_SIMPLES = "LC 123/2006, art. 3º, II"

MESES_12M: tuple[str, ...] = tuple(MESES_D4[-12:])
MESES_2026: tuple[str, ...] = tuple(m for m in MESES_D4 if m.startswith("2026-"))
PERIODO_PREMISSAS = f"{MESES_2026[0]}..{MESES_2026[-1]}"

CITACOES_CARTA: dict[str, dict[str, Any]] = {
    "rota_sul_12m": {
        "empresa": "rota_sul",
        "citacao": "R$ 2,4 milhões nos últimos 12 meses",
        "valor_centavos": 240_000_000,
        "fonte": "Carta dos sócios ao contador (14/09/2026), seção 3",
    },
    "meia_ponte_mensal": {
        "empresa": "meia_ponte",
        "citacao": "R$ 250 mil a R$ 330 mil por mês",
        "faixa_min_centavos": 25_000_000,
        "faixa_max_centavos": 33_000_000,
        "fonte": "Carta dos sócios ao contador (14/09/2026), seção 2",
    },
}

CATEGORIAS_OUTRAS_ENUNCIADO: tuple[str, ...] = (
    "aluguel",
    "energia",
    "telecom",
    "agua",
    "manutencao_material",
)
CATEGORIAS_OUTRAS_VERIFICAR: tuple[str, ...] = (
    "honorarios_contabeis",
    "servico_autonomo",
)

_RE_CFOP_TRANSF = re.compile(r"^[56]\.?152$")
_KW_LOGISTICA = ("armazen", "capataz", "despach", "aduaneir", "portuar", "terminal")
_KW_CONSUMO = (
    "papelaria",
    "escritorio",
    "sulfite",
    "envelope",
    "grampo",
    "caneta",
    "pasta",
    "fita",
)


def _norm(texto: Any) -> str:
    if not texto:
        return ""
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii")
    return sem_acento.strip().lower()


def _mes_iso(valor: Any) -> str | None:
    if not isinstance(valor, str):
        return None
    s = valor.strip()
    if len(s) >= 7 and s[4] == "-" and s[:4].isdigit() and s[5:7].isdigit():
        return s[:7]
    if len(s) == 7 and s[2] == "/" and s[:2].isdigit() and s[3:].isdigit():
        return f"{s[3:]}-{s[:2]}"
    return None


def _arredondar_int(valor: Decimal) -> int:
    return int(valor.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _media_mensal_centavos(total_centavos: int, n_meses: int) -> int:
    if n_meses <= 0:
        return 0
    return _arredondar_int(Decimal(total_centavos) / Decimal(n_meses))


def _pct(numerador: int, denominador: int) -> Decimal:
    if denominador == 0:
        return Decimal("0")
    return (Decimal(numerador) * Decimal("100")) / Decimal(denominador)


def _pct_diff(apurado: int | Decimal, enunciado: int | Decimal) -> Decimal | None:
    dec_en = Decimal(enunciado)
    dec_ap = Decimal(apurado)
    if dec_en == 0:
        return Decimal("0") if dec_ap == 0 else None
    return ((dec_ap - dec_en) * Decimal("100")) / dec_en


def _parse_brl_centavos(valor: Any) -> int:
    if valor is None:
        return 0
    s = str(valor).strip().replace("R$", "").replace(" ", "")
    if not s:
        return 0
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    return _arredondar_int(Decimal(s) * Decimal("100"))


def _eh_encerramento(lanc: Mapping[str, Any]) -> bool:
    tag = _norm(lanc.get("tag_ref"))
    hist = _norm(lanc.get("historico"))
    return "apura" in tag or "encerr" in tag or "encerramento" in hist


def _div(
    codigo: str,
    empresa: str,
    periodo: str,
    fonte_a: str,
    fonte_b: str,
    valor_a: int | Decimal | str,
    valor_b: int | Decimal | str,
    evidencia: str,
) -> dict[str, Any]:
    if isinstance(valor_a, (int, Decimal)) and isinstance(valor_b, (int, Decimal)):
        diferenca: int | Decimal | None = valor_a - valor_b
    else:
        diferenca = None
    return {
        "codigo": codigo,
        "empresa": empresa,
        "periodo": periodo,
        "fonte_a": fonte_a,
        "fonte_b": fonte_b,
        "valor_a": valor_a,
        "valor_b": valor_b,
        "diferenca": diferenca,
        "evidencia": evidencia,
    }


def _identificar_contas_receita(
    contas: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    usadas: list[dict[str, Any]] = []
    for c in contas:
        if c.get("empresa_id") != EMPRESA_ROTA_SUL:
            continue
        codigo = str(c.get("codigo") or "").strip()
        nome = str(c.get("nome") or "").strip()
        nome_n = _norm(nome)
        grupo = str(c.get("grupo") or "").strip()
        eh_grupo_receita = grupo == "4" or codigo.startswith("4.")
        if not eh_grupo_receita:
            continue
        eh_redutora = (
            nome.lstrip().startswith("(")
            or "(-)" in nome_n
            or codigo.startswith("4.1.02")
            or codigo.startswith("4.2.")
            or "custo" in nome_n
        )
        if eh_redutora:
            continue
        if "receita" in nome_n or codigo.startswith("4.1.01"):
            subtipo = "b2b" if ("b2b" in nome_n or "nf-e" in nome_n or "nfe" in nome_n) else (
                "varejo" if ("varejo" in nome_n or "loja" in nome_n or "b2c" in nome_n) else "outra"
            )
            usadas.append(
                {
                    "id": c["id"],
                    "codigo": codigo,
                    "nome": nome,
                    "grupo": c.get("grupo"),
                    "natureza": c.get("natureza"),
                    "subtipo": subtipo,
                }
            )
    usadas.sort(key=lambda r: r["codigo"])
    return usadas


def _classificar_b2b_b2c_doc(
    doc: Mapping[str, Any],
    pessoas: Mapping[int, Mapping[str, Any]],
    ids_por_pessoa: Mapping[int, Sequence[Mapping[str, Any]]],
) -> str:
    dest_id = doc.get("destinatario_pessoa_id")
    if dest_id is not None:
        tipos_id = {str(pi.get("tipo_id") or "").upper() for pi in ids_por_pessoa.get(dest_id, ())}
        if "CNPJ" in tipos_id:
            return "B2B"
        if "CPF" in tipos_id:
            return "B2C"
        tp = str(pessoas.get(dest_id, {}).get("tipo_pessoa") or "").upper()
        if tp == "PJ":
            return "B2B"
        if tp == "PF":
            return "B2C"
    ind_ie = doc.get("ind_ie_destinatario")
    if ind_ie in (1, 2):
        return "B2B"
    if ind_ie == 9:
        return "B2C"
    return "indefinido"


def _eh_nfe_saida(doc: Mapping[str, Any], emp_id: int, emp_pessoa: Mapping[int, int]) -> bool:
    if doc.get("tipo_documento") != "NFe":
        return False
    pessoa_emp = emp_pessoa.get(emp_id)
    if (
        pessoa_emp is not None
        and doc.get("destinatario_pessoa_id") == pessoa_emp
        and doc.get("emitente_pessoa_id") != pessoa_emp
    ):
        return False
    return True


def _classificar_frete_historico(historico: str, eh_filial: bool = False) -> str:
    h = _norm(historico)
    if "venda" in h:
        return "vendas"
    if any(tok in h for tok in ("importad", "filial", "porto", "santos", "intermunicipal", "aduaneir")):
        return "importacao_transferencia"
    if eh_filial:
        return "importacao_transferencia"
    return "vendas"


def _eh_nfse_logistica(
    doc: Mapping[str, Any],
    movs_docref: Sequence[Mapping[str, Any]],
    emitente_nome: str,
    itens: Sequence[Mapping[str, Any]],
) -> bool:
    if any(m.get("categoria") == "armazenagem_despacho" for m in movs_docref):
        return True
    if movs_docref and all(m.get("categoria") != "armazenagem_despacho" for m in movs_docref):
        return False
    texto = " ".join(
        [
            emitente_nome,
            str(doc.get("natureza_operacao") or ""),
            *(str(i.get("descricao") or "") for i in itens),
        ]
    )
    texto_n = _norm(texto)
    return any(kw in texto_n for kw in _KW_LOGISTICA)


def _eh_compra_material_consumo(
    doc: Mapping[str, Any],
    movs_docref: Sequence[Mapping[str, Any]],
    emitente_nome: str,
    itens: Sequence[Mapping[str, Any]],
) -> bool:
    if any(m.get("categoria") == "manutencao_material" for m in movs_docref):
        return True
    if any(m.get("categoria") == "compra_mercadoria" for m in movs_docref):
        return False
    texto = " ".join([emitente_nome, *(str(i.get("descricao") or "") for i in itens)])
    return any(kw in _norm(texto) for kw in _KW_CONSUMO)


def _montar_teto_bloco(acum_12m: int, acum_2026: int, n_meses_2026: int) -> dict[str, Any]:
    media_2026 = _media_mensal_centavos(acum_2026, n_meses_2026)
    proj_anual = media_2026 * 12
    return {
        "acumulado_12m_centavos": acum_12m,
        "pct_teto_12m": _pct(acum_12m, TETO_SIMPLES),
        "diferenca_teto_12m_centavos": acum_12m - TETO_SIMPLES,
        "ultrapassa_12m": acum_12m > TETO_SIMPLES,
        "acumulado_2026_centavos": acum_2026,
        "pct_teto_2026": _pct(acum_2026, TETO_SIMPLES),
        "diferenca_teto_2026_centavos": acum_2026 - TETO_SIMPLES,
        "ultrapassa_2026": acum_2026 > TETO_SIMPLES,
        "media_mensal_2026_centavos": media_2026,
        "projecao_anual_2026_centavos": proj_anual,
        "pct_teto_projecao_2026": _pct(proj_anual, TETO_SIMPLES),
        "diferenca_teto_projecao_2026_centavos": proj_anual - TETO_SIMPLES,
        "ultrapassa_projecao_2026": proj_anual > TETO_SIMPLES,
        "rotulo_projecao": ROTULO_PROJECAO_ANUAL,
    }


def _agregar_interna_interestadual(
    docs: Sequence[Mapping[str, Any]],
    uf_emitente: str | None,
    itens_por_doc: Mapping[int, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    total = 0
    interna = 0
    interna_qtd = 0
    inter = 0
    inter_qtd = 0
    sem_uf = 0
    sem_uf_qtd = 0
    por_uf: dict[str, list[int]] = defaultdict(lambda: [0, 0])  # [qtd, valor]

    cfop_int = 0
    cfop_int_qtd = 0
    cfop_inter = 0
    cfop_inter_qtd = 0

    for d in docs:
        val = int(d.get("valor_total_centavos") or 0)
        total += val
        uf_dest = (d.get("uf_destino") or "").strip().upper() or None
        if uf_dest is None or not uf_emitente:
            sem_uf += val
            sem_uf_qtd += 1
        else:
            por_uf[uf_dest][0] += 1
            por_uf[uf_dest][1] += val
            if uf_dest == uf_emitente:
                interna += val
                interna_qtd += 1
            else:
                inter += val
                inter_qtd += 1

        cfops = [
            str(it.get("cfop") or "").replace(".", "").strip()
            for it in itens_por_doc.get(d["id"], ())
            if it.get("cfop")
        ]
        if cfops:
            if any(c.startswith("6") for c in cfops):
                cfop_inter += val
                cfop_inter_qtd += 1
            elif any(c.startswith("5") for c in cfops):
                cfop_int += val
                cfop_int_qtd += 1

    base_uf = interna + inter
    base_cfop = cfop_int + cfop_inter
    return {
        "total_centavos": total,
        "interna_centavos": interna,
        "interna_pct": _pct(interna, base_uf),
        "interna_qtd": interna_qtd,
        "interestadual_centavos": inter,
        "interestadual_pct": _pct(inter, base_uf),
        "interestadual_qtd": inter_qtd,
        "sem_uf_destino_centavos": sem_uf,
        "sem_uf_destino_qtd": sem_uf_qtd,
        "por_uf_destino": {
            uf: {"qtd": qtd, "valor_centavos": val, "pct": _pct(val, base_uf)}
            for uf, (qtd, val) in sorted(por_uf.items())
        },
        "por_cfop": {
            "interna_centavos": cfop_int,
            "interna_pct": _pct(cfop_int, base_cfop),
            "interna_qtd": cfop_int_qtd,
            "interestadual_centavos": cfop_inter,
            "interestadual_pct": _pct(cfop_inter, base_cfop),
            "interestadual_qtd": cfop_inter_qtd,
        },
    }


def _agregar_clientes(
    docs: Sequence[Mapping[str, Any]],
    pessoas: Mapping[int, Mapping[str, Any]],
    ids_por_pessoa: Mapping[int, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    por_cli: dict[int, list[int]] = defaultdict(lambda: [0, 0])  # [qtd, val]
    for d in docs:
        pid = d.get("destinatario_pessoa_id")
        if pid is None:
            continue
        por_cli[pid][0] += 1
        por_cli[pid][1] += int(d.get("valor_total_centavos") or 0)

    total = sum(v[1] for v in por_cli.values())
    ordenados = sorted(por_cli.items(), key=lambda kv: (-kv[1][1], kv[0]))

    hhi = Decimal("0")
    for _, (_, val) in ordenados:
        share = _pct(val, total)
        hhi += share * share

    top_10: list[dict[str, Any]] = []
    for pid, (qtd, val) in ordenados[:10]:
        pes = pessoas.get(pid, {})
        ident_list = ids_por_pessoa.get(pid, ())
        ident = ident_list[0].get("valor") if ident_list else None
        top_10.append(
            {
                "pessoa_id": pid,
                "nome": pes.get("nome_canonico") or f"Pessoa {pid}",
                "tipo_pessoa": pes.get("tipo_pessoa"),
                "identificador": ident,
                "qtd_nfes": qtd,
                "valor_centavos": val,
                "participacao_pct": _pct(val, total),
            }
        )

    top_1_val = ordenados[0][1][1] if ordenados else 0
    top_5_val = sum(v[1] for _, v in ordenados[:5])
    return {
        "total_clientes": len(ordenados),
        "total_vendas_centavos": total,
        "top_10": top_10,
        "top_1_pct": _pct(top_1_val, total),
        "top_5_pct": _pct(top_5_val, total),
        "hhi": hhi,
    }


def _agregar_itens_por_produto(
    docs: Sequence[Mapping[str, Any]],
    itens_por_doc: Mapping[int, Sequence[Mapping[str, Any]]],
) -> list[dict[str, Any]]:
    por_prod: dict[tuple[str, str | None], dict[str, Any]] = {}
    for d in docs:
        for it in itens_por_doc.get(d["id"], ()):
            desc = str(it.get("descricao") or "").strip()
            if not desc:
                continue
            ncm = it.get("ncm_hs")
            chave = (desc, ncm)
            acc = por_prod.setdefault(
                chave,
                {
                    "descricao": desc,
                    "ncm_hs": ncm,
                    "qtd_documentos": 0,
                    "quantidade_micro": 0,
                    "valor_centavos": 0,
                    "_doc_ids": set(),
                },
            )
            acc["_doc_ids"].add(d["id"])
            acc["quantidade_micro"] += int(it.get("quantidade_micro") or 0)
            acc["valor_centavos"] += int(it.get("valor_total_centavos") or 0)

    saida = []
    for item in por_prod.values():
        doc_ids = item.pop("_doc_ids")
        item["qtd_documentos"] = len(doc_ids)
        saida.append(item)
    saida.sort(key=lambda r: (-r["valor_centavos"], r["descricao"]))
    return saida


def _carregar_premissas_persistidas(
    base: Mapping[str, Any],
) -> dict[str, Any] | None:
    linhas = base.get("d4_premissas_apuradas")
    if not linhas:
        return None
    por_slug: dict[str, dict[str, Any]] = {}
    fonte = None
    for row in linhas:
        if row.get("periodo_referencia") and row.get("periodo_referencia") != PERIODO_PREMISSAS:
            continue
        slug = SLUG_POR_EMPRESA.get(row.get("empresa_id"))
        if not slug:
            continue
        fonte = row.get("fonte") or fonte
        por_slug[slug] = {
            "receita_bruta": int(row["receita_bruta_centavos"]),
            "vendas_b2b": int(row["vendas_b2b_centavos"]),
            "vendas_b2c": int(row["vendas_b2c_centavos"]),
            "pct_interestadual": Decimal(str(row["pct_interestadual"])),
            "importados": int(row["importados_centavos"]),
            "compras_nacionais": int(row["compras_nacionais_centavos"]),
            "servicos_logisticos_aduaneiros": int(row["servicos_logisticos_aduaneiros_centavos"]),
            "fretes_sobre_vendas": int(row["fretes_sobre_vendas_centavos"]),
            "outras_creditaveis": int(row["outras_creditaveis_centavos"]),
            "total_creditaveis": int(row["total_creditaveis_centavos"]),
        }
    if all(emp in por_slug for emp in EMPRESAS):
        return {
            "fonte": fonte or "erp.d4_premissas_apuradas (homologação RT)",
            "provisorio_ate": None,
            "rota_sul": por_slug["rota_sul"],
            "meia_ponte": por_slug["meia_ponte"],
        }
    return None


def _montar_comparacao_premissas(
    premissas_apuradas: Mapping[str, Any],
    divergencias: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    comparacao: dict[str, list[dict[str, Any]]] = {}
    chaves_todas = (*CHAVES_MONETARIAS, "pct_interestadual")

    for emp in EMPRESAS:
        linhas: list[dict[str, Any]] = []
        en = PREMISSAS_ENUNCIADO[emp]
        ap = premissas_apuradas[emp]
        for campo in chaves_todas:
            val_en = en[campo]
            val_ap = ap[campo]
            diff = val_ap - val_en
            diff_pct = _pct_diff(val_ap, val_en)
            linhas.append(
                {
                    "campo": campo,
                    "enunciado": val_en,
                    "apurado": val_ap,
                    "diferenca": diff,
                    "diferenca_pct": diff_pct,
                }
            )
            if campo == "pct_interestadual":
                if abs(Decimal(diff)) >= Decimal("0.01"):
                    divergencias.append(
                        _div(
                            "premissa_enunciado_vs_apurado",
                            emp,
                            PERIODO_PREMISSAS,
                            "PREMISSAS_ENUNCIADO",
                            "premissas_apuradas",
                            Decimal(val_en),
                            Decimal(val_ap),
                            f"Diferença em {campo} ({emp}): enunciado={val_en} vs apurado={val_ap}.",
                        )
                    )
            elif diff != 0:
                divergencias.append(
                    _div(
                        "premissa_enunciado_vs_apurado",
                        emp,
                        PERIODO_PREMISSAS,
                        "PREMISSAS_ENUNCIADO",
                        "premissas_apuradas",
                        int(val_en),
                        int(val_ap),
                        f"Diferença em {campo} ({emp}): enunciado={val_en} vs apurado={val_ap} centavos.",
                    )
                )
        comparacao[emp] = linhas

    # Conjunto: soma das duas empresas para chaves monetárias; ponderada para pct_interestadual.
    linhas_conj: list[dict[str, Any]] = []
    for campo in CHAVES_MONETARIAS:
        val_en = PREMISSAS_ENUNCIADO["rota_sul"][campo] + PREMISSAS_ENUNCIADO["meia_ponte"][campo]
        val_ap = premissas_apuradas["rota_sul"][campo] + premissas_apuradas["meia_ponte"][campo]
        linhas_conj.append(
            {
                "campo": campo,
                "enunciado": val_en,
                "apurado": val_ap,
                "diferenca": val_ap - val_en,
                "diferenca_pct": _pct_diff(val_ap, val_en),
            }
        )
    en_rec_conj = (
        PREMISSAS_ENUNCIADO["rota_sul"]["receita_bruta"]
        + PREMISSAS_ENUNCIADO["meia_ponte"]["receita_bruta"]
    )
    ap_rec_conj = (
        premissas_apuradas["rota_sul"]["receita_bruta"]
        + premissas_apuradas["meia_ponte"]["receita_bruta"]
    )
    en_inter_pct = (
        (
            Decimal(PREMISSAS_ENUNCIADO["rota_sul"]["receita_bruta"])
            * PREMISSAS_ENUNCIADO["rota_sul"]["pct_interestadual"]
            + Decimal(PREMISSAS_ENUNCIADO["meia_ponte"]["receita_bruta"])
            * PREMISSAS_ENUNCIADO["meia_ponte"]["pct_interestadual"]
        )
        / Decimal(en_rec_conj)
        if en_rec_conj
        else Decimal("0")
    )
    ap_inter_pct = (
        (
            Decimal(premissas_apuradas["rota_sul"]["receita_bruta"])
            * Decimal(premissas_apuradas["rota_sul"]["pct_interestadual"])
            + Decimal(premissas_apuradas["meia_ponte"]["receita_bruta"])
            * Decimal(premissas_apuradas["meia_ponte"]["pct_interestadual"])
        )
        / Decimal(ap_rec_conj)
        if ap_rec_conj
        else Decimal("0")
    )
    linhas_conj.append(
        {
            "campo": "pct_interestadual",
            "enunciado": en_inter_pct,
            "apurado": ap_inter_pct,
            "diferenca": ap_inter_pct - en_inter_pct,
            "diferenca_pct": _pct_diff(ap_inter_pct, en_inter_pct),
        }
    )
    comparacao["conjunto"] = linhas_conj
    return comparacao


def montar_indicadores(base: Mapping[str, Any]) -> dict[str, Any]:
    """Calcula todos os indicadores numéricos da Parte II do Dossiê 4 a partir da base carregada."""
    divergencias: list[dict[str, Any]] = []

    # Índices básicos
    emp_pessoa = {
        e["id"]: e["pessoa_id"]
        for e in base.get("empresa", ())
        if "id" in e and e.get("pessoa_id") is not None
    }
    chave_to_emp = {
        e["chave"]: e["id"]
        for e in base.get("empresa", ())
        if "id" in e and e.get("chave")
    }
    chave_to_emp.setdefault("emp:rota_sul_d4", EMPRESA_ROTA_SUL)
    chave_to_emp.setdefault("emp:meia_ponte", EMPRESA_MEIA_PONTE)

    est_map = {e["id"]: e for e in base.get("estabelecimento", ()) if "id" in e}
    est_emp = {eid: e["empresa_id"] for eid, e in est_map.items() if "empresa_id" in e}
    if not est_emp:
        est_emp = {3: EMPRESA_ROTA_SUL, 4: EMPRESA_ROTA_SUL, 5: EMPRESA_MEIA_PONTE}

    cb_map = {c["id"]: c for c in base.get("conta_bancaria", ()) if "id" in c}
    cb_emp = {cid: c["empresa_id"] for cid, c in cb_map.items() if "empresa_id" in c}
    cb_est = {cid: c.get("estabelecimento_id") for cid, c in cb_map.items()}
    if not cb_emp:
        cb_emp = {1: EMPRESA_ROTA_SUL, 2: EMPRESA_ROTA_SUL, 3: EMPRESA_MEIA_PONTE}
        cb_est = {1: 3, 2: 4, 3: 5}

    def _eh_estab_matriz(eid: int | None) -> bool:
        if eid is None:
            return False
        if eid in est_map:
            return est_map[eid].get("tipo") == "matriz"
        return eid == 3

    def _eh_estab_filial(eid: int | None) -> bool:
        if eid is None:
            return False
        if eid in est_map:
            return est_map[eid].get("tipo") == "filial"
        return eid == 4

    pessoas = {p["id"]: p for p in base.get("pessoa", ()) if "id" in p}
    ids_por_pessoa: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
    for pi in base.get("pessoa_identificador", ()):
        if "pessoa_id" in pi:
            ids_por_pessoa[pi["pessoa_id"]].append(pi)

    itens_por_doc: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
    for it in base.get("documento_fiscal_item", ()):
        if "documento_fiscal_id" in it:
            itens_por_doc[it["documento_fiscal_id"]].append(it)

    # Classificação bancária (T03)
    movs_classif = classificar(base)
    resumo_banco = resumo(movs_classif)
    por_conta_mes_cat = resumo_banco["por_conta_mes_categoria"]

    movs_por_emp_docref: dict[tuple[int, str], list[Mapping[str, Any]]] = defaultdict(list)
    for m in movs_classif:
        emp_id = cb_emp.get(m.get("conta_bancaria_id"))
        doc_ref = m.get("doc_ref")
        if emp_id is not None and doc_ref:
            movs_por_emp_docref[(emp_id, str(doc_ref))].append(m)

    # Identificação de contas bancárias por estabelecimento/empresa
    contas_rs = sorted(cid for cid, emp in cb_emp.items() if emp == EMPRESA_ROTA_SUL)
    contas_rs_matriz = [cid for cid in contas_rs if _eh_estab_matriz(cb_est.get(cid))] or contas_rs[:1]
    contas_rs_filial = [cid for cid in contas_rs if cid not in contas_rs_matriz]
    contas_mp = sorted(cid for cid, emp in cb_emp.items() if emp == EMPRESA_MEIA_PONTE)

    # Documentos fiscais separados por empresa
    docs_rs_nfe_saida: list[Mapping[str, Any]] = []
    docs_mp_nfe_saida: list[Mapping[str, Any]] = []
    docs_por_emp: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
    for d in base.get("documento_fiscal", ()):
        emp_id = est_emp.get(d.get("estabelecimento_id"))
        if emp_id not in (EMPRESA_ROTA_SUL, EMPRESA_MEIA_PONTE):
            continue
        docs_por_emp[emp_id].append(d)
        if _eh_nfe_saida(d, emp_id, emp_pessoa):
            if emp_id == EMPRESA_ROTA_SUL:
                docs_rs_nfe_saida.append(d)
            else:
                docs_mp_nfe_saida.append(d)

    # =========================================================================
    # [1] FATURAMENTO MENSAL 2025-01 A 2026-08 E ACUMULADOS
    # =========================================================================
    contas_receita_rs = _identificar_contas_receita(base.get("conta_contabil", ()))
    subtipo_por_conta_rec = {c["id"]: c["subtipo"] for c in contas_receita_rs}
    lanc_rs_por_id = {
        l["id"]: l for l in base.get("lancamento", ()) if l.get("empresa_id") == EMPRESA_ROTA_SUL
    }

    rs_contab_mensal: dict[str, dict[str, int]] = defaultdict(lambda: {"b2b": 0, "varejo": 0, "outra": 0})
    for p in base.get("partida", ()):
        cid = p.get("conta_id")
        if cid not in subtipo_por_conta_rec:
            continue
        lanc = lanc_rs_por_id.get(p.get("lancamento_id"))
        if not lanc or _eh_encerramento(lanc):
            continue
        ym = _mes_iso(lanc.get("data_lancamento"))
        if not ym:
            continue
        val = int(p.get("valor_centavos") or 0)
        sinal = 1 if p.get("dc") == "C" else -1
        rs_contab_mensal[ym][subtipo_por_conta_rec[cid]] += sinal * val

    nfe_mensal: dict[int, dict[str, list[int]]] = {
        EMPRESA_ROTA_SUL: defaultdict(lambda: [0, 0]),
        EMPRESA_MEIA_PONTE: defaultdict(lambda: [0, 0]),
    }
    for d in docs_rs_nfe_saida:
        ym = _mes_iso(d.get("data_emissao"))
        if ym:
            nfe_mensal[EMPRESA_ROTA_SUL][ym][0] += int(d.get("valor_total_centavos") or 0)
            nfe_mensal[EMPRESA_ROTA_SUL][ym][1] += 1
    for d in docs_mp_nfe_saida:
        ym = _mes_iso(d.get("data_emissao"))
        if ym:
            nfe_mensal[EMPRESA_MEIA_PONTE][ym][0] += int(d.get("valor_total_centavos") or 0)
            nfe_mensal[EMPRESA_MEIA_PONTE][ym][1] += 1

    vw_mensal: dict[int, dict[str, int]] = {EMPRESA_ROTA_SUL: {}, EMPRESA_MEIA_PONTE: {}}
    for row in base.get("vw_d4_faturamento_grupo_economico", ()):
        emp_id = chave_to_emp.get(row.get("empresa_chave"))
        ym = _mes_iso(row.get("ano_mes"))
        if emp_id in vw_mensal and ym:
            vw_mensal[emp_id][ym] = int(row.get("faturamento_centavos") or 0)

    apur_mp_mensal: dict[str, Mapping[str, Any]] = {}
    for a in base.get("apuracao", ()):
        if a.get("empresa_id") == EMPRESA_MEIA_PONTE:
            ym = _mes_iso(a.get("competencia"))
            if ym:
                apur_mp_mensal[ym] = a

    def _soma_ext_mes(conta_ids: Sequence[int], mes: str, cat: str) -> int:
        return sum(por_conta_mes_cat.get(cid, {}).get(mes, {}).get(cat, 0) for cid in conta_ids)

    rs_mensal: dict[str, dict[str, int]] = {}
    mp_mensal: dict[str, dict[str, Any]] = {}
    for mes in MESES_D4:
        c_b2b = rs_contab_mensal[mes]["b2b"]
        c_var = rs_contab_mensal[mes]["varejo"]
        c_out = rs_contab_mensal[mes]["outra"]
        c_tot = c_b2b + c_var + c_out
        nf_rs, nf_rs_qtd = nfe_mensal[EMPRESA_ROTA_SUL][mes]
        vw_rs = vw_mensal[EMPRESA_ROTA_SUL].get(mes, 0)
        ext_num = _soma_ext_mes(contas_rs, mes, "venda_numerario")
        ext_car = _soma_ext_mes(contas_rs, mes, "venda_cartao")
        ext_cli = _soma_ext_mes(contas_rs, mes, "recebimento_cliente")
        ext_tot = ext_num + ext_car + ext_cli
        b2c_matriz = _soma_ext_mes(contas_rs_matriz, mes, "venda_numerario") + _soma_ext_mes(
            contas_rs_matriz, mes, "venda_cartao"
        )
        enunc_rs = (nf_rs if nf_rs > 0 else c_b2b) + b2c_matriz

        rs_mensal[mes] = {
            "contabilidade_b2b_centavos": c_b2b,
            "contabilidade_varejo_centavos": c_var,
            "contabilidade_outras_centavos": c_out,
            "contabilidade_total_centavos": c_tot,
            "nfe_saida_centavos": nf_rs,
            "nfe_saida_qtd": nf_rs_qtd,
            "vw_faturamento_centavos": vw_rs,
            "extrato_venda_numerario_centavos": ext_num,
            "extrato_venda_cartao_centavos": ext_car,
            "extrato_recebimento_cliente_centavos": ext_cli,
            "extrato_total_centavos": ext_tot,
            "enunciado_base_centavos": enunc_rs,
        }

        if nf_rs != vw_rs:
            divergencias.append(
                _div(
                    "nfe_vs_vw_faturamento",
                    "rota_sul",
                    mes,
                    "erp.documento_fiscal (NFe saída)",
                    "erp.vw_d4_faturamento_grupo_economico",
                    nf_rs,
                    vw_rs,
                    f"Soma das NF-e de saída da Rota Sul em {mes} difere da view.",
                )
            )
        if nf_rs > 0 and c_b2b != nf_rs:
            divergencias.append(
                _div(
                    "rota_sul_contab_b2b_vs_nfe",
                    "rota_sul",
                    mes,
                    "Contabilidade (4.1.01.001)",
                    "erp.documento_fiscal (NFe saída)",
                    c_b2b,
                    nf_rs,
                    f"Receita B2B contábil da Rota Sul em {mes} difere das NF-e de saída.",
                )
            )
        if c_tot != ext_tot:
            divergencias.append(
                _div(
                    "rota_sul_contab_vs_extrato",
                    "rota_sul",
                    mes,
                    "Contabilidade (contas de receita)",
                    "Extrato bancário classificado (vendas + recebimentos)",
                    c_tot,
                    ext_tot,
                    f"Diferença mensal em {mes} entre receita contábil ({c_tot}) e ingressos de vendas/clientes no extrato ({ext_tot}).",
                )
            )

        # Meia Ponte
        nf_mp, nf_mp_qtd = nfe_mensal[EMPRESA_MEIA_PONTE][mes]
        vw_mp = vw_mensal[EMPRESA_MEIA_PONTE].get(mes, 0)
        apur_row = apur_mp_mensal.get(mes)
        pgdas_val = int(apur_row["receita_bruta_centavos"]) if apur_row and apur_row.get("receita_bruta_centavos") is not None else None
        rbt12_val = int(apur_row["rbt12_centavos"]) if apur_row and apur_row.get("rbt12_centavos") is not None else None
        ext_mp_cli = _soma_ext_mes(contas_mp, mes, "recebimento_cliente")

        mp_mensal[mes] = {
            "nfe_saida_centavos": nf_mp,
            "nfe_saida_qtd": nf_mp_qtd,
            "vw_faturamento_centavos": vw_mp,
            "apuracao_pgdas_centavos": pgdas_val,
            "apuracao_rbt12_centavos": rbt12_val,
            "extrato_recebimento_cliente_centavos": ext_mp_cli,
        }

        if nf_mp != vw_mp:
            divergencias.append(
                _div(
                    "nfe_vs_vw_faturamento",
                    "meia_ponte",
                    mes,
                    "erp.documento_fiscal (NFe saída)",
                    "erp.vw_d4_faturamento_grupo_economico",
                    nf_mp,
                    vw_mp,
                    f"Soma das NF-e de saída da Meia Ponte em {mes} difere da view.",
                )
            )
        if pgdas_val is not None and pgdas_val != nf_mp:
            divergencias.append(
                _div(
                    "meia_ponte_pgdas_vs_nfe",
                    "meia_ponte",
                    mes,
                    "erp.apuracao (PGDAS-D)",
                    "erp.documento_fiscal (NFe saída)",
                    pgdas_val,
                    nf_mp,
                    f"Receita declarada no PGDAS-D ({apur_row.get('doc_ref')}) em {mes} diverge da soma das NF-e emitidas.",
                )
            )
        elif pgdas_val is None and nf_mp > 0:
            divergencias.append(
                _div(
                    "meia_ponte_pgdas_ausente",
                    "meia_ponte",
                    mes,
                    "erp.apuracao (PGDAS-D)",
                    "erp.documento_fiscal (NFe saída)",
                    0,
                    nf_mp,
                    f"Não há PGDAS-D na base para {mes}, mas constam {nf_mp_qtd} NF-e emitidas.",
                )
            )

    def _acum_rs(meses: Sequence[str]) -> dict[str, int]:
        return {
            "contabilidade_centavos": sum(rs_mensal[m]["contabilidade_total_centavos"] for m in meses),
            "contabilidade_b2b_centavos": sum(rs_mensal[m]["contabilidade_b2b_centavos"] for m in meses),
            "contabilidade_varejo_centavos": sum(rs_mensal[m]["contabilidade_varejo_centavos"] for m in meses),
            "nfe_saida_centavos": sum(rs_mensal[m]["nfe_saida_centavos"] for m in meses),
            "extrato_total_centavos": sum(rs_mensal[m]["extrato_total_centavos"] for m in meses),
            "enunciado_base_centavos": sum(rs_mensal[m]["enunciado_base_centavos"] for m in meses),
        }

    def _acum_mp(meses: Sequence[str], obs: str = "") -> dict[str, Any]:
        return {
            "nfe_saida_centavos": sum(mp_mensal[m]["nfe_saida_centavos"] for m in meses),
            "vw_faturamento_centavos": sum(mp_mensal[m]["vw_faturamento_centavos"] for m in meses),
            "apuracao_pgdas_centavos": sum(mp_mensal[m]["apuracao_pgdas_centavos"] or 0 for m in meses),
            "extrato_recebimento_cliente_centavos": sum(
                mp_mensal[m]["extrato_recebimento_cliente_centavos"] for m in meses
            ),
            "observacao": obs,
        }

    rs_acum_12m = _acum_rs(MESES_12M)
    rs_acum_2026 = _acum_rs(MESES_2026)
    rs_acum_tot = _acum_rs(MESES_D4)

    meses_mp_sem_nfe_12m = [m for m in MESES_12M if mp_mensal[m]["nfe_saida_centavos"] == 0]
    obs_mp_12m = (
        f"Sem NF-e de saída na base em {', '.join(meses_mp_sem_nfe_12m)}."
        if meses_mp_sem_nfe_12m
        else ""
    )
    mp_acum_12m = _acum_mp(MESES_12M, obs_mp_12m)
    mp_acum_2026 = _acum_mp(MESES_2026)
    mp_acum_tot = _acum_mp(MESES_D4)

    if mp_acum_2026["extrato_recebimento_cliente_centavos"] != mp_acum_2026["nfe_saida_centavos"]:
        divergencias.append(
            _div(
                "meia_ponte_extrato_vs_nfe",
                "meia_ponte",
                PERIODO_PREMISSAS,
                "Extrato bancário (recebimento_cliente)",
                "erp.documento_fiscal (NFe saída)",
                mp_acum_2026["extrato_recebimento_cliente_centavos"],
                mp_acum_2026["nfe_saida_centavos"],
                "Diferença entre recebimentos de clientes no extrato (caixa) e NF-e emitidas (competência) em jan–ago/2026.",
            )
        )

    conj_acum_12m = {
        "contabil_e_nfe_centavos": rs_acum_12m["contabilidade_centavos"] + mp_acum_12m["nfe_saida_centavos"],
        "enunciado_base_centavos": rs_acum_12m["enunciado_base_centavos"] + mp_acum_12m["nfe_saida_centavos"],
        "extrato_total_centavos": rs_acum_12m["extrato_total_centavos"] + mp_acum_12m["extrato_recebimento_cliente_centavos"],
    }
    conj_acum_2026 = {
        "contabil_e_nfe_centavos": rs_acum_2026["contabilidade_centavos"] + mp_acum_2026["nfe_saida_centavos"],
        "enunciado_base_centavos": rs_acum_2026["enunciado_base_centavos"] + mp_acum_2026["nfe_saida_centavos"],
        "extrato_total_centavos": rs_acum_2026["extrato_total_centavos"] + mp_acum_2026["extrato_recebimento_cliente_centavos"],
    }

    # =========================================================================
    # [2] TETO SIMPLES NACIONAL E COMPARAÇÃO COM A CARTA DOS SÓCIOS
    # =========================================================================
    n_meses_2026 = len(MESES_2026)
    teto_rs = {
        "base_principal": "contabilidade",
        **_montar_teto_bloco(rs_acum_12m["contabilidade_centavos"], rs_acum_2026["contabilidade_centavos"], n_meses_2026),
        "enunciado_base": _montar_teto_bloco(
            rs_acum_12m["enunciado_base_centavos"], rs_acum_2026["enunciado_base_centavos"], n_meses_2026
        ),
    }
    teto_mp = {
        "base_principal": "nfe_saida",
        **_montar_teto_bloco(mp_acum_12m["nfe_saida_centavos"], mp_acum_2026["nfe_saida_centavos"], n_meses_2026),
    }
    teto_conj = {
        "base_principal": "rota_sul_contabilidade + meia_ponte_nfe",
        **_montar_teto_bloco(conj_acum_12m["contabil_e_nfe_centavos"], conj_acum_2026["contabil_e_nfe_centavos"], n_meses_2026),
        "enunciado_base": _montar_teto_bloco(
            conj_acum_12m["enunciado_base_centavos"], conj_acum_2026["enunciado_base_centavos"], n_meses_2026
        ),
    }

    carta_rs_val = CITACOES_CARTA["rota_sul_12m"]["valor_centavos"]
    rs_12m_contab = rs_acum_12m["contabilidade_centavos"]
    if rs_12m_contab != carta_rs_val:
        divergencias.append(
            _div(
                "carta_rota_sul_12m",
                "rota_sul",
                f"{MESES_12M[0]}..{MESES_12M[-1]}",
                CITACOES_CARTA["rota_sul_12m"]["fonte"],
                "Contabilidade (contas de receita 12m)",
                carta_rs_val,
                rs_12m_contab,
                "Carta cita ~R$ 2,4 milhões nos últimos 12 meses para a Rota Sul; contabilidade apura valor distinto.",
            )
        )

    mp_nfe_2026_vals = [mp_mensal[m]["nfe_saida_centavos"] for m in MESES_2026 if mp_mensal[m]["nfe_saida_centavos"] > 0]
    mp_pgdas_2026_vals = [
        mp_mensal[m]["apuracao_pgdas_centavos"]
        for m in MESES_2026
        if mp_mensal[m]["apuracao_pgdas_centavos"] is not None
    ]
    faixa_min = CITACOES_CARTA["meia_ponte_mensal"]["faixa_min_centavos"]
    faixa_max = CITACOES_CARTA["meia_ponte_mensal"]["faixa_max_centavos"]
    meses_mp_acima = [m for m in MESES_2026 if mp_mensal[m]["nfe_saida_centavos"] > faixa_max]
    mp_nfe_media_2026 = _media_mensal_centavos(mp_acum_2026["nfe_saida_centavos"], n_meses_2026)
    if meses_mp_acima:
        divergencias.append(
            _div(
                "carta_meia_ponte_mensal",
                "meia_ponte",
                PERIODO_PREMISSAS,
                CITACOES_CARTA["meia_ponte_mensal"]["fonte"],
                "erp.documento_fiscal (NFe saída mensal 2026)",
                faixa_max,
                mp_nfe_media_2026,
                f"Carta cita R$ 250 mil a R$ 330 mil/mês, mas NF-e da Meia Ponte superam R$ 330 mil em {len(meses_mp_acima)} mês(es): {', '.join(meses_mp_acima)}.",
            )
        )

    # =========================================================================
    # [3] PARTICIPAÇÃO MATRIZ x FILIAL DA ROTA SUL
    # =========================================================================
    nfe_rs_matriz = [d for d in docs_rs_nfe_saida if _eh_estab_matriz(d.get("estabelecimento_id"))]
    nfe_rs_filial = [d for d in docs_rs_nfe_saida if not _eh_estab_matriz(d.get("estabelecimento_id"))]
    nfe_mat_val = sum(int(d.get("valor_total_centavos") or 0) for d in nfe_rs_matriz)
    nfe_fil_val = sum(int(d.get("valor_total_centavos") or 0) for d in nfe_rs_filial)
    nfe_rs_tot = nfe_mat_val + nfe_fil_val

    cats_rec_ext = ("venda_numerario", "venda_cartao", "recebimento_cliente")
    ext_rec_mat = sum(
        int(m.get("valor_centavos") or 0)
        for m in movs_classif
        if m.get("conta_bancaria_id") in contas_rs_matriz and m.get("categoria") in cats_rec_ext
    )
    ext_rec_fil = sum(
        int(m.get("valor_centavos") or 0)
        for m in movs_classif
        if m.get("conta_bancaria_id") in contas_rs_filial and m.get("categoria") in cats_rec_ext
    )
    ext_rec_tot = ext_rec_mat + ext_rec_fil

    ext_sai_mat = sum(
        int(m.get("valor_centavos") or 0)
        for m in movs_classif
        if m.get("conta_bancaria_id") in contas_rs_matriz
        and (m.get("tipo_dc") or "").upper() == "D"
        and m.get("categoria") != "transferencia_entre_contas"
    )
    ext_sai_fil = sum(
        int(m.get("valor_centavos") or 0)
        for m in movs_classif
        if m.get("conta_bancaria_id") in contas_rs_filial
        and (m.get("tipo_dc") or "").upper() == "D"
        and m.get("categoria") != "transferencia_entre_contas"
    )
    ext_sai_tot = ext_sai_mat + ext_sai_fil

    docs_por_estab_rs: dict[int, dict[str, dict[str, int]]] = {}
    for d in docs_por_emp[EMPRESA_ROTA_SUL]:
        eid = d["estabelecimento_id"]
        tipo = d.get("tipo_documento") or "outro"
        bucket = docs_por_estab_rs.setdefault(eid, {}).setdefault(tipo, {"qtd": 0, "valor_centavos": 0})
        bucket["qtd"] += 1
        bucket["valor_centavos"] += int(d.get("valor_total_centavos") or 0)

    contas_banco_contab = [
        c for c in base.get("conta_contabil", ())
        if c.get("empresa_id") == EMPRESA_ROTA_SUL and str(c.get("codigo") or "").startswith("1.1.02.")
        and "transito" not in _norm(c.get("nome"))
    ]
    cc_mat = next((c["codigo"] for c in contas_banco_contab if "matriz" in _norm(c.get("nome"))), None)
    cc_fil = next((c["codigo"] for c in contas_banco_contab if "filial" in _norm(c.get("nome"))), None)

    est_rs_mat_id = next((eid for eid, emp in est_emp.items() if emp == EMPRESA_ROTA_SUL and _eh_estab_matriz(eid)), None)
    est_rs_fil_id = next((eid for eid, emp in est_emp.items() if emp == EMPRESA_ROTA_SUL and _eh_estab_filial(eid)), None)

    matriz_filial = {
        "contabilidade_separa_receita": False,
        "observacao": (
            "As contas contábeis de receita (4.1.01.001 e 4.1.01.002) não separam matriz e filial; "
            "a separação ocorre por estabelecimento_id nos documentos fiscais, pelas contas bancárias "
            "(1 = Matriz Joinville; 2 = Filial Itajaí) e pelas contas contábeis de banco (1.1.02.001 e 1.1.02.002)."
        ),
        "contas_identificadoras": {
            "matriz": {
                "estabelecimento_id": est_rs_mat_id,
                "contas_bancarias_ids": contas_rs_matriz,
                "conta_contabil_banco": cc_mat,
            },
            "filial": {
                "estabelecimento_id": est_rs_fil_id,
                "contas_bancarias_ids": contas_rs_filial,
                "conta_contabil_banco": cc_fil,
            },
        },
        "faturamento_nfe": {
            "matriz_centavos": nfe_mat_val,
            "matriz_pct": _pct(nfe_mat_val, nfe_rs_tot),
            "matriz_qtd": len(nfe_rs_matriz),
            "filial_centavos": nfe_fil_val,
            "filial_pct": _pct(nfe_fil_val, nfe_rs_tot),
            "filial_qtd": len(nfe_rs_filial),
        },
        "receita_extrato": {
            "matriz_centavos": ext_rec_mat,
            "matriz_pct": _pct(ext_rec_mat, ext_rec_tot),
            "filial_centavos": ext_rec_fil,
            "filial_pct": _pct(ext_rec_fil, ext_rec_tot),
        },
        "saidas_extrato_operacionais": {
            "matriz_centavos": ext_sai_mat,
            "matriz_pct": _pct(ext_sai_mat, ext_sai_tot),
            "filial_centavos": ext_sai_fil,
            "filial_pct": _pct(ext_sai_fil, ext_sai_tot),
        },
        "documentos_por_estabelecimento": docs_por_estab_rs,
    }

    # =========================================================================
    # [4] INTERNA x INTERESTADUAL
    # =========================================================================
    uf_rs = next(
        (est_map[eid].get("uf") for eid, emp in est_emp.items() if emp == EMPRESA_ROTA_SUL and eid in est_map and est_map[eid].get("uf")),
        "SC",
    )
    uf_mp = next(
        (est_map[eid].get("uf") for eid, emp in est_emp.items() if emp == EMPRESA_MEIA_PONTE and eid in est_map and est_map[eid].get("uf")),
        "GO",
    )

    docs_rs_nfe_2026 = [d for d in docs_rs_nfe_saida if (_mes_iso(d.get("data_emissao")) or "").startswith("2026-")]
    docs_mp_nfe_2026 = [d for d in docs_mp_nfe_saida if (_mes_iso(d.get("data_emissao")) or "").startswith("2026-")]

    ii_rs_full = _agregar_interna_interestadual(docs_rs_nfe_saida, uf_rs, itens_por_doc)
    ii_rs_2026 = _agregar_interna_interestadual(docs_rs_nfe_2026, uf_rs, itens_por_doc)
    ii_mp_full = _agregar_interna_interestadual(docs_mp_nfe_saida, uf_mp, itens_por_doc)
    ii_mp_2026 = _agregar_interna_interestadual(docs_mp_nfe_2026, uf_mp, itens_por_doc)

    if ii_rs_full["sem_uf_destino_qtd"] > 0:
        divergencias.append(
            _div(
                "rota_sul_nfe_sem_uf_destino",
                "rota_sul",
                f"{MESES_D4[0]}..{MESES_D4[-1]}",
                "erp.documento_fiscal.uf_destino",
                "erp.documento_fiscal_item.cfop",
                ii_rs_full["sem_uf_destino_qtd"],
                ii_rs_full["por_cfop"]["interna_qtd"],
                f"{ii_rs_full['sem_uf_destino_qtd']} NF-e da Rota Sul não têm uf_destino preenchido; CFOP dos itens indica {ii_rs_full['por_cfop']['interna_qtd']} internas (5xxx) e {ii_rs_full['por_cfop']['interestadual_qtd']} interestaduais (6xxx).",
            )
        )

    interna_interestadual = {
        "rota_sul": {
            "uf_emitente": uf_rs,
            "periodo_completo": ii_rs_full,
            "ano_2026": ii_rs_2026,
        },
        "meia_ponte": {
            "uf_emitente": uf_mp,
            "periodo_completo": ii_mp_full,
            "ano_2026": ii_mp_2026,
        },
    }

    # =========================================================================
    # [5][6] B2B x B2C
    # =========================================================================
    def _b2b_b2c_rs(docs: Sequence[Mapping[str, Any]], meses: Sequence[str]) -> dict[str, Any]:
        b2b = 0
        b2b_qtd = 0
        b2c_nfe = 0
        b2c_nfe_qtd = 0
        for d in docs:
            val = int(d.get("valor_total_centavos") or 0)
            cls = _classificar_b2b_b2c_doc(d, pessoas, ids_por_pessoa)
            if cls == "B2C":
                b2c_nfe += val
                b2c_nfe_qtd += 1
            else:
                b2b += val
                b2b_qtd += 1
        num = sum(_soma_ext_mes(contas_rs_matriz, m, "venda_numerario") for m in meses)
        car = sum(_soma_ext_mes(contas_rs_matriz, m, "venda_cartao") for m in meses)
        b2c_ext = num + car
        b2c_contab = sum(rs_mensal[m]["contabilidade_varejo_centavos"] for m in meses)
        total = b2b + b2c_ext
        return {
            "b2b_centavos": b2b,
            "b2b_pct": _pct(b2b, total),
            "b2b_qtd_nfes": b2b_qtd,
            "b2c_centavos": b2c_ext,
            "b2c_pct": _pct(b2c_ext, total),
            "b2c_numerario_centavos": num,
            "b2c_cartao_centavos": car,
            "b2c_nfe_pf_centavos": b2c_nfe,
            "b2c_nfe_pf_qtd": b2c_nfe_qtd,
            "b2c_contabilidade_centavos": b2c_contab,
            "total_centavos": total,
        }

    def _b2b_b2c_mp(docs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        b2b = 0
        b2b_qtd = 0
        b2c = 0
        b2c_qtd = 0
        for d in docs:
            val = int(d.get("valor_total_centavos") or 0)
            cls = _classificar_b2b_b2c_doc(d, pessoas, ids_por_pessoa)
            if cls == "B2C":
                b2c += val
                b2c_qtd += 1
            else:
                b2b += val
                b2b_qtd += 1
        total = b2b + b2c
        return {
            "b2b_centavos": b2b,
            "b2b_pct": _pct(b2b, total),
            "b2b_qtd_nfes": b2b_qtd,
            "b2c_centavos": b2c,
            "b2c_pct": _pct(b2c, total),
            "b2c_qtd_nfes": b2c_qtd,
            "total_centavos": total,
        }

    rs_b2b_2026 = _b2b_b2c_rs(docs_rs_nfe_2026, MESES_2026)
    rs_b2b_full = _b2b_b2c_rs(docs_rs_nfe_saida, MESES_D4)
    mp_b2b_2026 = _b2b_b2c_mp(docs_mp_nfe_2026)
    mp_b2b_full = _b2b_b2c_mp(docs_mp_nfe_saida)

    if rs_b2b_2026["b2c_centavos"] != rs_b2b_2026["b2c_contabilidade_centavos"]:
        divergencias.append(
            _div(
                "rota_sul_b2c_contab_vs_extrato",
                "rota_sul",
                PERIODO_PREMISSAS,
                "Extrato matriz (venda_numerario + venda_cartao)",
                "Contabilidade (4.1.01.002 Receita varejo)",
                rs_b2b_2026["b2c_centavos"],
                rs_b2b_2026["b2c_contabilidade_centavos"],
                "Diferença entre B2C pelo critério (i) do extrato (caixa) e receita de varejo contábil (competência) em jan–ago/2026.",
            )
        )

    conj_b2b_val = rs_b2b_2026["b2b_centavos"] + mp_b2b_2026["b2b_centavos"]
    conj_b2c_val = rs_b2b_2026["b2c_centavos"] + mp_b2b_2026["b2c_centavos"]
    conj_tot_val = conj_b2b_val + conj_b2c_val

    b2b_b2c = {
        "rota_sul": {
            "criterio_b2c": "venda_numerario + venda_cartao do extrato da matriz (critério (i) do enunciado)",
            "ano_2026": rs_b2b_2026,
            "periodo_completo": rs_b2b_full,
        },
        "meia_ponte": {
            "criterio_b2c": "NF-e com destinatário CPF (ou PF / ind_ie_destinatario=9 sem CNPJ)",
            "ano_2026": mp_b2b_2026,
            "periodo_completo": mp_b2b_full,
        },
        "conjunto_2026": {
            "b2b_centavos": conj_b2b_val,
            "b2b_pct": _pct(conj_b2b_val, conj_tot_val),
            "b2c_centavos": conj_b2c_val,
            "b2c_pct": _pct(conj_b2c_val, conj_tot_val),
            "total_centavos": conj_tot_val,
        },
    }

    # =========================================================================
    # [7] CLIENTES: TOP 10, PARTICIPAÇÃO, TOP 1, TOP 5 E HHI
    # =========================================================================
    clientes = {
        "rota_sul": {
            "periodo_completo": _agregar_clientes(docs_rs_nfe_saida, pessoas, ids_por_pessoa),
            "ano_2026": _agregar_clientes(docs_rs_nfe_2026, pessoas, ids_por_pessoa),
        },
        "meia_ponte": {
            "periodo_completo": _agregar_clientes(docs_mp_nfe_saida, pessoas, ids_por_pessoa),
            "ano_2026": _agregar_clientes(docs_mp_nfe_2026, pessoas, ids_por_pessoa),
        },
    }

    # =========================================================================
    # [10][13][14] AQUISIÇÕES POR ORIGEM E POR PRODUTO
    # =========================================================================
    aquisicoes: dict[str, dict[str, Any]] = {}
    for emp_id, slug, contas_emp in (
        (EMPRESA_ROTA_SUL, "rota_sul", contas_rs),
        (EMPRESA_MEIA_PONTE, "meia_ponte", contas_mp),
    ):
        docs_emp = docs_por_emp[emp_id]
        docs_imp = [
            d for d in docs_emp
            if d.get("tipo_documento") in ("NFe_entrada_importacao", "NFe_importacao")
        ]
        docs_compra = [d for d in docs_emp if d.get("tipo_documento") == "NFe_compra"]
        docs_compra_2026 = [
            d for d in docs_compra if (_mes_iso(d.get("data_emissao")) or "").startswith("2026-")
        ]

        docs_compra_revenda_2026 = []
        docs_compra_consumo_2026 = []
        for d in docs_compra_2026:
            movs_ref = movs_por_emp_docref.get((emp_id, str(d.get("doc_ref") or "")), ())
            em_nome = pessoas.get(d.get("emitente_pessoa_id"), {}).get("nome_canonico") or ""
            if _eh_compra_material_consumo(d, movs_ref, em_nome, itens_por_doc.get(d["id"], ())):
                docs_compra_consumo_2026.append(d)
            else:
                docs_compra_revenda_2026.append(d)

        cambios_emp = [c for c in base.get("cambio", ()) if est_emp.get(c.get("estabelecimento_id")) == emp_id]
        camb_25 = [c for c in cambios_emp if str(c.get("data_contratacao") or "").startswith("2025-")]
        camb_26 = [c for c in cambios_emp if str(c.get("data_contratacao") or "").startswith("2026-")]
        camb_25_tot = sum(int(c.get("valor_total_brl_centavos") or 0) for c in camb_25)
        camb_26_tot = sum(int(c.get("valor_total_brl_centavos") or 0) for c in camb_26)

        ext_camb_25 = sum(
            _soma_ext_mes(contas_emp, m, "cambio_importacao") for m in MESES_D4 if m.startswith("2025-")
        )
        ext_camb_26 = sum(_soma_ext_mes(contas_emp, m, "cambio_importacao") for m in MESES_2026)

        if camb_25_tot != ext_camb_25:
            divergencias.append(
                _div(
                    "cambio_vs_extrato",
                    slug,
                    "2025",
                    "erp.cambio (valor_total_brl_centavos)",
                    "Extrato bancário (cambio_importacao)",
                    camb_25_tot,
                    ext_camb_25,
                    f"Divergência entre contratos de câmbio e débitos de câmbio no extrato em 2025 ({slug}).",
                )
            )
        if camb_26_tot != ext_camb_26:
            divergencias.append(
                _div(
                    "cambio_vs_extrato",
                    slug,
                    PERIODO_PREMISSAS,
                    "erp.cambio (valor_total_brl_centavos)",
                    "Extrato bancário (cambio_importacao)",
                    camb_26_tot,
                    ext_camb_26,
                    f"Divergência entre contratos de câmbio e débitos de câmbio no extrato em 2026 ({slug}).",
                )
            )

        nfe_imp_val = sum(int(d.get("valor_total_centavos") or 0) for d in docs_imp)
        if docs_imp and nfe_imp_val != camb_26_tot:
            divergencias.append(
                _div(
                    "nfe_importacao_vs_cambio",
                    slug,
                    PERIODO_PREMISSAS,
                    "erp.documento_fiscal (NFe_entrada_importacao)",
                    "erp.cambio (valor_total_brl_centavos 2026)",
                    nfe_imp_val,
                    camb_26_tot,
                    f"Valor total das NF-e de entrada de importação inclui tributos aduaneiros/despesas de nacionalização além do câmbio ({slug}).",
                )
            )

        guias_por_tipo: dict[str, dict[str, int]] = {}
        for g in base.get("guia", ()):
            if est_emp.get(g.get("estabelecimento_id")) != emp_id:
                continue
            tg = str(g.get("tipo_guia") or "outro")
            val = int(g.get("valor_total_centavos") or 0)
            ym = _mes_iso(g.get("data_vencimento")) or _mes_iso(g.get("competencia")) or ""
            bucket = guias_por_tipo.setdefault(tg, {"qtd": 0, "valor_centavos": 0, "qtd_2026": 0, "valor_2026_centavos": 0})
            bucket["qtd"] += 1
            bucket["valor_centavos"] += val
            if ym.startswith("2026-"):
                bucket["qtd_2026"] += 1
                bucket["valor_2026_centavos"] += val

        ext_trib_imp_26 = sum(
            _soma_ext_mes(contas_emp, m, cat)
            for m in MESES_2026
            for cat in ("tributo_aduaneiro", "afrmm")
        )
        ext_compra_26 = sum(_soma_ext_mes(contas_emp, m, "compra_mercadoria") for m in MESES_2026)
        nfe_compra_26_tot = sum(int(d.get("valor_total_centavos") or 0) for d in docs_compra_2026)
        nfe_compra_rev_26 = sum(int(d.get("valor_total_centavos") or 0) for d in docs_compra_revenda_2026)
        nfe_compra_cons_26 = sum(int(d.get("valor_total_centavos") or 0) for d in docs_compra_consumo_2026)

        if nfe_compra_26_tot != ext_compra_26:
            divergencias.append(
                _div(
                    "nfe_compra_vs_extrato",
                    slug,
                    PERIODO_PREMISSAS,
                    "erp.documento_fiscal (NFe_compra 2026)",
                    "Extrato bancário (compra_mercadoria 2026)",
                    nfe_compra_26_tot,
                    ext_compra_26,
                    f"Diferença entre total de NFe_compra e categoria compra_mercadoria no extrato ({slug}); parte refere-se a material de consumo/escritório ({nfe_compra_cons_26} centavos).",
                )
            )

        aquisicoes[slug] = {
            "importacao": {
                "nfe_importacao_qtd": len(docs_imp),
                "nfe_importacao_centavos": nfe_imp_val,
                "cambio_2025_qtd": len(camb_25),
                "cambio_2025_principal_centavos": sum(int(c.get("principal_brl_centavos") or 0) for c in camb_25),
                "cambio_2025_total_centavos": camb_25_tot,
                "cambio_2026_qtd": len(camb_26),
                "cambio_2026_principal_centavos": sum(int(c.get("principal_brl_centavos") or 0) for c in camb_26),
                "cambio_2026_total_centavos": camb_26_tot,
                "extrato_cambio_2025_centavos": ext_camb_25,
                "extrato_cambio_2026_centavos": ext_camb_26,
                "guias_por_tipo": dict(sorted(guias_por_tipo.items())),
                "extrato_tributos_aduaneiros_afrmm_2026_centavos": ext_trib_imp_26,
                "por_produto": _agregar_itens_por_produto(docs_imp, itens_por_doc),
            },
            "compras_nacionais": {
                "nfe_compra_total_qtd": len(docs_compra),
                "nfe_compra_total_centavos": sum(int(d.get("valor_total_centavos") or 0) for d in docs_compra),
                "nfe_compra_2026_qtd": len(docs_compra_2026),
                "nfe_compra_2026_centavos": nfe_compra_26_tot,
                "nfe_compra_revenda_2026_qtd": len(docs_compra_revenda_2026),
                "nfe_compra_revenda_2026_centavos": nfe_compra_rev_26,
                "nfe_compra_material_consumo_2026_qtd": len(docs_compra_consumo_2026),
                "nfe_compra_material_consumo_2026_centavos": nfe_compra_cons_26,
                "extrato_compra_mercadoria_2026_centavos": ext_compra_26,
                "por_produto": _agregar_itens_por_produto(docs_compra, itens_por_doc),
            },
        }

    # =========================================================================
    # [15] FRETES, ARMAZENAGEM, DESPACHO E OUTRAS CREDITÁVEIS
    # =========================================================================
    despesas_creditaveis: dict[str, dict[str, Any]] = {}
    for emp_id, slug, contas_emp in (
        (EMPRESA_ROTA_SUL, "rota_sul", contas_rs),
        (EMPRESA_MEIA_PONTE, "meia_ponte", contas_mp),
    ):
        docs_emp = docs_por_emp[emp_id]
        recibos_emp = [r for r in base.get("recibo", ()) if est_emp.get(r.get("estabelecimento_id")) == emp_id]

        def _desp_periodo(meses_set: set[str], rotulo_periodo: str, registrar_div: bool) -> dict[str, Any]:
            cte_imp = 0
            cte_vnd = 0
            cte_qtd = 0
            nfse_log = 0
            nfse_log_qtd = 0
            docs_outras: dict[str, dict[str, int]] = {}

            for d in docs_emp:
                ym = _mes_iso(d.get("data_emissao"))
                if ym not in meses_set:
                    continue
                tipo = d.get("tipo_documento") or ""
                val = int(d.get("valor_total_centavos") or 0)
                movs_ref = movs_por_emp_docref.get((emp_id, str(d.get("doc_ref") or "")), ())
                if tipo == "CTe":
                    cte_qtd += 1
                    hist = movs_ref[0]["historico"] if movs_ref else str(d.get("natureza_operacao") or "")
                    if _classificar_frete_historico(hist, _eh_estab_filial(d.get("estabelecimento_id"))) == "vendas":
                        cte_vnd += val
                    else:
                        cte_imp += val
                elif tipo == "NFSe":
                    em_nome = pessoas.get(d.get("emitente_pessoa_id"), {}).get("nome_canonico") or ""
                    if _eh_nfse_logistica(d, movs_ref, em_nome, itens_por_doc.get(d["id"], ())):
                        nfse_log += val
                        nfse_log_qtd += 1
                    else:
                        b = docs_outras.setdefault("NFSe_outros", {"qtd": 0, "valor_centavos": 0})
                        b["qtd"] += 1
                        b["valor_centavos"] += val
                elif tipo in ("Fatura_energia", "Fatura_telecom"):
                    b = docs_outras.setdefault(tipo, {"qtd": 0, "valor_centavos": 0})
                    b["qtd"] += 1
                    b["valor_centavos"] += val

            ext_frete_imp = 0
            ext_frete_vnd = 0
            ext_arm_desp = 0
            for m in movs_classif:
                if m.get("conta_bancaria_id") not in contas_emp:
                    continue
                ym = _mes_iso(m.get("data_movimento"))
                if ym not in meses_set:
                    continue
                val = int(m.get("valor_centavos") or 0)
                cat = m.get("categoria")
                if cat == "frete":
                    if _classificar_frete_historico(m.get("historico") or "", _eh_estab_filial(cb_est.get(m.get("conta_bancaria_id")))) == "vendas":
                        ext_frete_vnd += val
                    else:
                        ext_frete_imp += val
                elif cat == "armazenagem_despacho":
                    ext_arm_desp += val

            cte_tot = cte_imp + cte_vnd
            ext_frete_tot = ext_frete_imp + ext_frete_vnd
            if registrar_div and cte_tot != ext_frete_tot:
                divergencias.append(
                    _div(
                        "cte_vs_extrato_frete",
                        slug,
                        rotulo_periodo,
                        "erp.documento_fiscal (CTe)",
                        "Extrato bancário (frete)",
                        cte_tot,
                        ext_frete_tot,
                        f"Diferença entre CT-es e débitos de frete no extrato em {rotulo_periodo} ({slug}).",
                    )
                )
            if registrar_div and nfse_log != ext_arm_desp:
                divergencias.append(
                    _div(
                        "nfse_logistica_vs_extrato_armazenagem",
                        slug,
                        rotulo_periodo,
                        "erp.documento_fiscal (NFSe logística/aduaneira)",
                        "Extrato bancário (armazenagem_despacho)",
                        nfse_log,
                        ext_arm_desp,
                        f"Diferença entre NFS-e logísticas/aduaneiras e débitos de armazenagem/despacho no extrato em {rotulo_periodo} ({slug}).",
                    )
                )

            por_cat_enunc: dict[str, dict[str, Any]] = {}
            for cat in CATEGORIAS_OUTRAS_ENUNCIADO:
                v = sum(_soma_ext_mes(contas_emp, m, cat) for m in sorted(meses_set))
                por_cat_enunc[cat] = {
                    "valor_centavos": v,
                    "creditavel_ibs_cbs": CREDITAVEL_POR_CATEGORIA.get(cat, "verificar"),
                }
            por_cat_verif: dict[str, dict[str, Any]] = {}
            for cat in CATEGORIAS_OUTRAS_VERIFICAR:
                v = sum(_soma_ext_mes(contas_emp, m, cat) for m in sorted(meses_set))
                por_cat_verif[cat] = {
                    "valor_centavos": v,
                    "creditavel_ibs_cbs": CREDITAVEL_POR_CATEGORIA.get(cat, "verificar"),
                }

            recibos_aluguel = sum(
                int(r.get("valor_centavos") or 0)
                for r in recibos_emp
                if r.get("subtipo") == "aluguel" and _mes_iso(r.get("data_recibo")) in meses_set
            )

            return {
                "fretes": {
                    "cte_qtd": cte_qtd,
                    "cte_total_centavos": cte_tot,
                    "cte_importacao_transferencia_centavos": cte_imp,
                    "cte_vendas_centavos": cte_vnd,
                    "extrato_total_centavos": ext_frete_tot,
                    "extrato_importacao_transferencia_centavos": ext_frete_imp,
                    "extrato_vendas_centavos": ext_frete_vnd,
                },
                "armazenagem_despacho": {
                    "nfse_qtd": nfse_log_qtd,
                    "nfse_total_centavos": nfse_log,
                    "extrato_total_centavos": ext_arm_desp,
                },
                "outras_creditaveis": {
                    "extrato_enunciado_total_centavos": sum(v["valor_centavos"] for v in por_cat_enunc.values()),
                    "por_categoria_extrato": por_cat_enunc,
                    "outras_a_verificar_total_centavos": sum(v["valor_centavos"] for v in por_cat_verif.values()),
                    "por_categoria_a_verificar": por_cat_verif,
                    "documentos_por_tipo": dict(sorted(docs_outras.items())),
                    "recibos_aluguel_centavos": recibos_aluguel,
                },
            }

        despesas_creditaveis[slug] = {
            "ano_2026": _desp_periodo(set(MESES_2026), PERIODO_PREMISSAS, registrar_div=True),
            "periodo_completo": _desp_periodo(set(MESES_D4), f"{MESES_D4[0]}..{MESES_D4[-1]}", registrar_div=False),
        }

    # =========================================================================
    # [16] TRANSFERÊNCIAS MATRIZ <-> FILIAL DA ROTA SUL
    # =========================================================================
    docs_transf_cfop: list[dict[str, Any]] = []
    for d in docs_por_emp[EMPRESA_ROTA_SUL]:
        cfops_hit = [
            it.get("cfop")
            for it in itens_por_doc.get(d["id"], ())
            if it.get("cfop") and _RE_CFOP_TRANSF.match(str(it["cfop"]).strip())
        ]
        nat_transf = "transfer" in _norm(d.get("natureza_operacao"))
        if cfops_hit or nat_transf:
            docs_transf_cfop.append(
                {
                    "documento_fiscal_id": d["id"],
                    "tipo_documento": d.get("tipo_documento"),
                    "data_emissao": d.get("data_emissao"),
                    "valor_centavos": int(d.get("valor_total_centavos") or 0),
                    "cfops": sorted(set(cfops_hit)),
                    "natureza_operacao": d.get("natureza_operacao"),
                }
            )

    ctes_fil_mat = [
        d for d in docs_por_emp[EMPRESA_ROTA_SUL]
        if d.get("tipo_documento") == "CTe"
        and (
            _eh_estab_filial(d.get("estabelecimento_id"))
            or "filial" in _norm(
                (movs_por_emp_docref.get((EMPRESA_ROTA_SUL, str(d.get("doc_ref") or "")), [{}])[0]).get("historico")
            )
        )
    ]
    ctes_fil_mat_26 = [d for d in ctes_fil_mat if (_mes_iso(d.get("data_emissao")) or "").startswith("2026-")]

    movs_transf_rs = [
        m for m in movs_classif
        if m.get("conta_bancaria_id") in contas_rs and m.get("categoria") == "transferencia_entre_contas"
    ]
    transf_env_mat = sum(
        int(m.get("valor_centavos") or 0)
        for m in movs_transf_rs
        if m.get("conta_bancaria_id") in contas_rs_matriz and (m.get("tipo_dc") or "").upper() == "D"
    )
    transf_rec_fil = sum(
        int(m.get("valor_centavos") or 0)
        for m in movs_transf_rs
        if m.get("conta_bancaria_id") in contas_rs_filial and (m.get("tipo_dc") or "").upper() == "C"
    )
    transf_env_mat_26 = sum(
        int(m.get("valor_centavos") or 0)
        for m in movs_transf_rs
        if m.get("conta_bancaria_id") in contas_rs_matriz
        and (m.get("tipo_dc") or "").upper() == "D"
        and (_mes_iso(m.get("data_movimento")) or "").startswith("2026-")
    )
    lancs_transf_hist = [
        l for l in lanc_rs_por_id.values()
        if "transfer" in _norm(l.get("historico")) and "filial" in _norm(l.get("historico"))
    ]

    transferencias_matriz_filial = {
        "nfe_transferencia_cfop_5152_6152": {
            "status": "localizado" if docs_transf_cfop else "não localizado",
            "qtd": len(docs_transf_cfop),
            "documentos": docs_transf_cfop,
        },
        "fretes_filial_matriz_cte": {
            "qtd": len(ctes_fil_mat),
            "valor_total_centavos": sum(int(d.get("valor_total_centavos") or 0) for d in ctes_fil_mat),
            "qtd_2026": len(ctes_fil_mat_26),
            "valor_2026_centavos": sum(int(d.get("valor_total_centavos") or 0) for d in ctes_fil_mat_26),
        },
        "transferencias_financeiras_entre_contas": {
            "qtd_movimentos": len(movs_transf_rs),
            "valor_enviado_matriz_centavos": transf_env_mat,
            "valor_recebido_filial_centavos": transf_rec_fil,
            "valor_enviado_matriz_2026_centavos": transf_env_mat_26,
            "qtd_lancamentos_historicos": len(lancs_transf_hist),
        },
    }

    # =========================================================================
    # [17] ESTOQUE (estoque_movimento + acervo.ext_estoque_linha + saldo contábil)
    # =========================================================================
    est_mov_rs = [e for e in base.get("estoque_movimento", ()) if e.get("empresa_id") == EMPRESA_ROTA_SUL]
    est_mov_mp = [e for e in base.get("estoque_movimento", ()) if e.get("empresa_id") == EMPRESA_MEIA_PONTE]

    ab_mov = [e for e in est_mov_rs if e.get("tipo_movimento") == "abertura"]
    ent_mov = [e for e in est_mov_rs if e.get("tipo_movimento") == "entrada_importacao"]
    sm_mov = [e for e in est_mov_rs if e.get("tipo_movimento") == "saldo_mensal"]
    ult_data_sm = max((e.get("data_movimento") for e in sm_mov if e.get("data_movimento")), default=None)
    ult_sm = [e for e in sm_mov if e.get("data_movimento") == ult_data_sm] if ult_data_sm else []
    ult_sm_vals = [int(e["valor_total_centavos"]) for e in ult_sm if e.get("valor_total_centavos") is not None]

    ext_est_linhas = list(base.get("ext_estoque_linha", ()))
    ficha_ab_linhas = [r for r in ext_est_linhas if "abertura" in _norm(r.get("aba"))]
    coerencia_linhas = [r for r in ext_est_linhas if "coerencia" in _norm(r.get("aba"))]

    ficha_ab_itens = []
    ficha_ab_qtd = 0
    ficha_ab_val = 0
    for r in ficha_ab_linhas:
        dj = r.get("dados_json") or {}
        q = int(Decimal(str(dj.get("Qtd. inicial") or 0)))
        v = _parse_brl_centavos(dj.get("Valor total (R$)"))
        ficha_ab_qtd += q
        ficha_ab_val += v
        ficha_ab_itens.append(
            {
                "produto_codigo": r.get("produto_codigo"),
                "descricao": r.get("descricao"),
                "quantidade_inicial": q,
                "valor_total_centavos": v,
            }
        )

    coer_qtd = (
        sum(int(Decimal(str((r.get("dados_json") or {}).get("(=) Saldo em 31/08/2026") or 0))) for r in coerencia_linhas)
        if coerencia_linhas
        else None
    )
    coer_val = (
        sum(_parse_brl_centavos((r.get("dados_json") or {}).get("Valor do saldo final (R$)")) for r in coerencia_linhas)
        if coerencia_linhas
        else None
    )

    conta_est_id = next(
        (
            c["id"]
            for c in base.get("conta_contabil", ())
            if c.get("empresa_id") == EMPRESA_ROTA_SUL and str(c.get("codigo") or "") == "1.1.05.001"
        ),
        None,
    )
    saldo_est_contab: dict[str, int] = {}
    if conta_est_id is not None:
        for s in base.get("saldo", ()):
            if s.get("empresa_id") == EMPRESA_ROTA_SUL and s.get("conta_id") == conta_est_id:
                per = str(s.get("periodo") or "")
                if per in ("2024-12", "2025-12-pos", "2026-08") and per not in saldo_est_contab:
                    saldo_est_contab[per] = int(s["saldo_atual_centavos"])

    ab_mov_val = sum(int(e.get("valor_total_centavos") or 0) for e in ab_mov)
    if ficha_ab_linhas and ab_mov and ficha_ab_val != ab_mov_val:
        divergencias.append(
            _div(
                "estoque_abertura_ficha_vs_movimento",
                "rota_sul",
                "2025-01-01",
                "acervo.ext_estoque_linha (Ficha abertura)",
                "erp.estoque_movimento (abertura)",
                ficha_ab_val,
                ab_mov_val,
                "Diferença no valor total do estoque inicial entre a ficha de abertura e estoque_movimento.",
            )
        )
    if coer_val is not None and "2026-08" in saldo_est_contab and coer_val != saldo_est_contab["2026-08"]:
        divergencias.append(
            _div(
                "estoque_ficha_vs_contabil",
                "rota_sul",
                "2026-08",
                "acervo.ext_estoque_linha (Coerência 2025-2026)",
                "erp.saldo (1.1.05.001 Estoques de mercadorias)",
                coer_val,
                saldo_est_contab["2026-08"],
                "Valor do saldo final de estoque em 31/08/2026 na planilha de coerência difere do saldo contábil de Estoques de mercadorias.",
            )
        )

    estoque = {
        "rota_sul": {
            "status": "localizado" if (est_mov_rs or ext_est_linhas) else "não localizado",
            "estoque_movimento": {
                "abertura_qtd_itens": len(ab_mov),
                "abertura_qtd_unidades": sum(int(e.get("quantidade") or 0) for e in ab_mov),
                "abertura_valor_centavos": ab_mov_val,
                "entradas_importacao_qtd_movs": len(ent_mov),
                "entradas_importacao_qtd_unidades": sum(int(e.get("quantidade") or 0) for e in ent_mov),
                "ultimo_saldo_data": ult_data_sm,
                "ultimo_saldo_qtd_unidades": sum(int(e.get("quantidade") or 0) for e in ult_sm),
                "ultimo_saldo_valor_centavos": sum(ult_sm_vals) if ult_sm_vals else None,
            },
            "ficha_abertura_acervo": {
                "qtd_itens": len(ficha_ab_itens),
                "qtd_unidades": ficha_ab_qtd,
                "valor_total_centavos": ficha_ab_val,
                "coerencia_saldo_final_qtd_unidades": coer_qtd,
                "coerencia_saldo_final_valor_centavos": coer_val,
                "itens": ficha_ab_itens,
            },
            "saldo_contabil_estoques": {
                "abertura_2024_12_centavos": saldo_est_contab.get("2024-12"),
                "fechamento_2025_12_centavos": saldo_est_contab.get("2025-12-pos"),
                "ultimo_2026_08_centavos": saldo_est_contab.get("2026-08"),
            },
        },
        "meia_ponte": {
            "status": "localizado" if est_mov_mp else "não localizado",
            "estoque_movimento_qtd": len(est_mov_mp),
            "ficha_abertura_qtd": 0,
        },
    }

    # =========================================================================
    # [11] PREMISSAS APURADAS (JAN–AGO/2026) E COMPARAÇÃO ENUNCIADO x APURADO
    # =========================================================================
    rs_desp_26 = despesas_creditaveis["rota_sul"]["ano_2026"]
    mp_desp_26 = despesas_creditaveis["meia_ponte"]["ano_2026"]

    rs_imp_26 = aquisicoes["rota_sul"]["importacao"]["extrato_cambio_2026_centavos"]
    rs_nac_26 = aquisicoes["rota_sul"]["compras_nacionais"]["extrato_compra_mercadoria_2026_centavos"]
    rs_log_26 = (
        rs_desp_26["armazenagem_despacho"]["extrato_total_centavos"]
        + rs_desp_26["fretes"]["extrato_importacao_transferencia_centavos"]
    )
    rs_frt_26 = rs_desp_26["fretes"]["extrato_vendas_centavos"]
    rs_out_26 = rs_desp_26["outras_creditaveis"]["extrato_enunciado_total_centavos"]
    rs_cred_26 = rs_imp_26 + rs_nac_26 + rs_log_26 + rs_frt_26 + rs_out_26

    mp_imp_26 = aquisicoes["meia_ponte"]["importacao"]["extrato_cambio_2026_centavos"]
    mp_nac_26 = aquisicoes["meia_ponte"]["compras_nacionais"]["extrato_compra_mercadoria_2026_centavos"]
    mp_log_26 = (
        mp_desp_26["armazenagem_despacho"]["extrato_total_centavos"]
        + mp_desp_26["fretes"]["extrato_importacao_transferencia_centavos"]
    )
    mp_frt_26 = mp_desp_26["fretes"]["extrato_vendas_centavos"]
    mp_out_26 = mp_desp_26["outras_creditaveis"]["extrato_enunciado_total_centavos"]
    mp_cred_26 = mp_imp_26 + mp_nac_26 + mp_log_26 + mp_frt_26 + mp_out_26

    rs_pct_inter = (
        ii_rs_2026["por_cfop"]["interestadual_pct"]
        if ii_rs_2026["interna_qtd"] + ii_rs_2026["interestadual_qtd"] == 0
        else ii_rs_2026["interestadual_pct"]
    )
    mp_pct_inter = ii_mp_2026["interestadual_pct"]

    premissas_calculadas: dict[str, Any] = {
        "fonte": f"Apuração automática ({PERIODO_PREMISSAS}, {n_meses_2026} meses) sobre base D4",
        "provisorio_ate": "PB-T04-1",
        "rota_sul": {
            "receita_bruta": _media_mensal_centavos(rs_b2b_2026["total_centavos"], n_meses_2026),
            "vendas_b2b": _media_mensal_centavos(rs_b2b_2026["b2b_centavos"], n_meses_2026),
            "vendas_b2c": _media_mensal_centavos(rs_b2b_2026["b2c_centavos"], n_meses_2026),
            "pct_interestadual": rs_pct_inter,
            "importados": _media_mensal_centavos(rs_imp_26, n_meses_2026),
            "compras_nacionais": _media_mensal_centavos(rs_nac_26, n_meses_2026),
            "servicos_logisticos_aduaneiros": _media_mensal_centavos(rs_log_26, n_meses_2026),
            "fretes_sobre_vendas": _media_mensal_centavos(rs_frt_26, n_meses_2026),
            "outras_creditaveis": _media_mensal_centavos(rs_out_26, n_meses_2026),
            "total_creditaveis": _media_mensal_centavos(rs_cred_26, n_meses_2026),
        },
        "meia_ponte": {
            "receita_bruta": _media_mensal_centavos(mp_b2b_2026["total_centavos"], n_meses_2026),
            "vendas_b2b": _media_mensal_centavos(mp_b2b_2026["b2b_centavos"], n_meses_2026),
            "vendas_b2c": _media_mensal_centavos(mp_b2b_2026["b2c_centavos"], n_meses_2026),
            "pct_interestadual": mp_pct_inter,
            "importados": _media_mensal_centavos(mp_imp_26, n_meses_2026),
            "compras_nacionais": _media_mensal_centavos(mp_nac_26, n_meses_2026),
            "servicos_logisticos_aduaneiros": _media_mensal_centavos(mp_log_26, n_meses_2026),
            "fretes_sobre_vendas": _media_mensal_centavos(mp_frt_26, n_meses_2026),
            "outras_creditaveis": _media_mensal_centavos(mp_out_26, n_meses_2026),
            "total_creditaveis": _media_mensal_centavos(mp_cred_26, n_meses_2026),
        },
    }

    premissas_persistidas = _carregar_premissas_persistidas(base)
    if premissas_persistidas is not None:
        premissas_apuradas = premissas_persistidas
        for emp in EMPRESAS:
            for campo in (*CHAVES_MONETARIAS, "pct_interestadual"):
                if premissas_persistidas[emp][campo] != premissas_calculadas[emp][campo]:
                    divergencias.append(
                        _div(
                            "premissas_persistidas_vs_calculadas",
                            emp,
                            PERIODO_PREMISSAS,
                            "erp.d4_premissas_apuradas",
                            "Recálculo em memória",
                            premissas_persistidas[emp][campo],
                            premissas_calculadas[emp][campo],
                            f"Premissa persistida em d4_premissas_apuradas ({campo}) difere do recálculo em memória.",
                        )
                    )
    else:
        premissas_apuradas = premissas_calculadas

    comparacao_premissas = _montar_comparacao_premissas(premissas_apuradas, divergencias)

    return {
        "periodo": {
            "meses": list(MESES_D4),
            "meses_12m": list(MESES_12M),
            "meses_2026": list(MESES_2026),
        },
        "faturamento": {
            "rota_sul": {
                "empresa_id": EMPRESA_ROTA_SUL,
                "contas_receita_usadas": contas_receita_rs,
                "mensal": rs_mensal,
                "acumulados": {
                    "12m_ate_2026_08": rs_acum_12m,
                    "ano_2026_jan_ago": rs_acum_2026,
                    "total_periodo": rs_acum_tot,
                },
            },
            "meia_ponte": {
                "empresa_id": EMPRESA_MEIA_PONTE,
                "mensal": mp_mensal,
                "acumulados": {
                    "12m_ate_2026_08": mp_acum_12m,
                    "ano_2026_jan_ago": mp_acum_2026,
                    "total_periodo": mp_acum_tot,
                },
            },
            "conjunto": {
                "acumulados": {
                    "12m_ate_2026_08": conj_acum_12m,
                    "ano_2026_jan_ago": conj_acum_2026,
                },
            },
        },
        "teto_simples": {
            "teto_centavos": TETO_SIMPLES,
            "fonte": FONTE_TETO_SIMPLES,
            "rotulo_projecao_anual": ROTULO_PROJECAO_ANUAL,
            "isolado": {
                "rota_sul": teto_rs,
                "meia_ponte": teto_mp,
            },
            "conjunto": teto_conj,
            "comparacao_carta": {
                "citacoes": CITACOES_CARTA,
                "rota_sul_12m": {
                    "citado_centavos": carta_rs_val,
                    "apurado_contabilidade_centavos": rs_12m_contab,
                    "diferenca_contabilidade_centavos": rs_12m_contab - carta_rs_val,
                    "diferenca_contabilidade_pct": _pct_diff(rs_12m_contab, carta_rs_val),
                    "apurado_enunciado_base_centavos": rs_acum_12m["enunciado_base_centavos"],
                    "apurado_extrato_centavos": rs_acum_12m["extrato_total_centavos"],
                },
                "meia_ponte_mensal": {
                    "faixa_min_centavos": faixa_min,
                    "faixa_max_centavos": faixa_max,
                    "nfe_2026_min_centavos": min(mp_nfe_2026_vals) if mp_nfe_2026_vals else 0,
                    "nfe_2026_max_centavos": max(mp_nfe_2026_vals) if mp_nfe_2026_vals else 0,
                    "nfe_2026_media_centavos": mp_nfe_media_2026,
                    "meses_nfe_acima_faixa": meses_mp_acima,
                    "pgdas_2026_min_centavos": min(mp_pgdas_2026_vals) if mp_pgdas_2026_vals else None,
                    "pgdas_2026_max_centavos": max(mp_pgdas_2026_vals) if mp_pgdas_2026_vals else None,
                    "pgdas_2026_media_centavos": (
                        _media_mensal_centavos(sum(mp_pgdas_2026_vals), len(mp_pgdas_2026_vals))
                        if mp_pgdas_2026_vals
                        else None
                    ),
                },
            },
        },
        "matriz_filial_rota_sul": matriz_filial,
        "interna_interestadual": interna_interestadual,
        "b2b_b2c": b2b_b2c,
        "clientes": clientes,
        "aquisicoes": aquisicoes,
        "despesas_creditaveis": despesas_creditaveis,
        "transferencias_matriz_filial": transferencias_matriz_filial,
        "estoque": estoque,
        "premissas_apuradas": premissas_apuradas,
        "comparacao_premissas": comparacao_premissas,
        "divergencias": divergencias,
    }


def carregar_indicadores(d4_dir: Path | str | None = None) -> dict[str, Any]:
    """Carrega a base da caixa de areia (lab_d4_caixa) e monta os indicadores da Parte II."""
    return montar_indicadores(carregar(d4_dir))
