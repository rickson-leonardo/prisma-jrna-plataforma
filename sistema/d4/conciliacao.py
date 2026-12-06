"""Conciliacao bancaria e sinais factuais de grupo economico do Dossie 4.

Funcoes puras sobre o dicionario produzido por ``sistema.d4.base.carregar()``,
usando a classificacao de ``sistema.d4.classificar_banco.classificar()``.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import re
from typing import Any, Mapping, Sequence
import unicodedata

from sistema.d4.base import carregar
from sistema.d4.classificar_banco import classificar

EMPRESA_ROTA_SUL = 2
EMPRESA_MEIA_PONTE = 3

JANELA_ROTA_SUL_DIAS = 3
JANELA_RECEBIMENTO_NFE_DIAS = 60
JANELA_CAMBIO_NFE_IMP_DIAS = 90
JANELA_TRANSF_DIRETA_DIAS = 3

CATEGORIAS_TRIBUTO = frozenset(
    {
        "das",
        "icms_dare",
        "icms_gnre",
        "ipi_darf",
        "tributo_aduaneiro",
        "afrmm",
    }
)

CATEGORIAS_COM_NOME_HISTORICO = frozenset(
    {
        "recebimento_cliente",
        "aporte_socio",
        "retirada_socio",
        "compra_mercadoria",
        "honorarios_contabeis",
        "servico_autonomo",
    }
)

_TIPOS_GUIA_EXATOS: dict[str, frozenset[str]] = {
    "das": frozenset({"DAS"}),
    "ipi_darf": frozenset({"DARF_IPI"}),
    "afrmm": frozenset({"AFRMM"}),
    "tributo_aduaneiro": frozenset({"DARF_II", "DARF_IPI_IMP", "SISCOMEX", "DARF_IMP", "TRIBUTO_ADUANEIRO"}),
}

_RE_SEPARADOR = re.compile(r"\s+[-–—]\s+")
_RE_FICTICIO = re.compile(r"\s*\(fict[ií]ci[oa]\)\s*$", re.IGNORECASE)
_RE_GENERICO_SOCIO = re.compile(r"^s[oó]cios\b", re.IGNORECASE)
_RE_PA = re.compile(r"\bPA\s+(\d{2}/\d{4})\b", re.IGNORECASE)
_RE_UF_HIST = re.compile(r"[-–—]\s*(AC|AL|AM|AP|BA|CE|DF|ES|GO|MA|MG|MS|MT|PA|PB|PE|PI|PR|RJ|RN|RO|RR|RS|SC|SE|SP|TO)\b")
_RE_PROLABORE = re.compile(r"pr[oó]-?labore", re.IGNORECASE)


def _norm(texto: str | None) -> str:
    if not texto:
        return ""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    sem_fict = _RE_FICTICIO.sub("", sem_acento)
    return " ".join(sem_fict.strip().lower().split())


def _parse_data(valor: Any) -> date | None:
    if valor is None:
        return None
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip()
    if len(texto) >= 10:
        return date.fromisoformat(texto[:10])
    return None


def _mes_iso(valor: Any) -> str:
    if valor is None:
        return "sem_data"
    texto = valor.isoformat() if isinstance(valor, date) else str(valor).strip()
    return texto[:7] if len(texto) >= 7 else "sem_data"


def _int_centavos(valor: Any) -> int:
    if isinstance(valor, bool) or valor is None:
        return 0
    return int(valor)


def _eh_abertura(lanc: Mapping[str, Any]) -> bool:
    return _norm(lanc.get("tag_ref")) == "abertura"


def _extrair_parte_final(historico: str | None) -> str | None:
    if not historico:
        return None
    partes = _RE_SEPARADOR.split(historico.strip())
    if len(partes) < 2:
        return None
    candidato = _RE_FICTICIO.sub("", partes[-1]).strip()
    if not candidato or _RE_GENERICO_SOCIO.match(candidato):
        return None
    return candidato


def _nova_divergencia(
    *,
    codigo: str,
    empresa_id: int,
    fonte_a: str,
    fonte_b: str,
    valor_a_centavos: int | None,
    valor_b_centavos: int | None,
    descricao: str,
    evidencia: dict[str, Any],
) -> dict[str, Any]:
    diff = (
        (valor_a_centavos or 0) - (valor_b_centavos or 0)
        if (valor_a_centavos is not None or valor_b_centavos is not None)
        else None
    )
    return {
        "codigo": codigo,
        "empresa_id": empresa_id,
        "fonte_a": fonte_a,
        "fonte_b": fonte_b,
        "valor_a_centavos": valor_a_centavos,
        "valor_b_centavos": valor_b_centavos,
        "diferenca_centavos": diff,
        "descricao": descricao,
        "evidencia": evidencia,
    }


def _identificar_contas_banco(contas_rs: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    contas_banco: list[Mapping[str, Any]] = []
    for c in contas_rs:
        nome_norm = _norm(c.get("nome"))
        codigo = c.get("codigo") or ""
        if "transito" in nome_norm:
            continue
        if codigo.startswith("1.1.02.") or "banco" in nome_norm:
            contas_banco.append(c)
    contas_banco.sort(key=lambda c: (c.get("codigo") or "", c["id"]))
    return contas_banco


def _parear_contas_banco_rs(
    contas_bancarias_rs: Sequence[Mapping[str, Any]],
    contas_contabeis_rs: Sequence[Mapping[str, Any]],
) -> list[tuple[Mapping[str, Any], Mapping[str, Any]]]:
    contas_banco = _identificar_contas_banco(contas_contabeis_rs)
    disponiveis = list(contas_banco)
    pares: list[tuple[Mapping[str, Any], Mapping[str, Any]]] = []
    nao_pareadas: list[Mapping[str, Any]] = []

    for cb in sorted(contas_bancarias_rs, key=lambda c: c["id"]):
        texto_cb = f"{_norm(cb.get('chave'))} {_norm(cb.get('descricao'))}"
        alvo = None
        for token in ("matriz", "filial"):
            if token in texto_cb:
                for cc in disponiveis:
                    if token in _norm(cc.get("nome")):
                        alvo = cc
                        break
            if alvo is not None:
                break
        if alvo is not None:
            disponiveis.remove(alvo)
            pares.append((cb, alvo))
        else:
            nao_pareadas.append(cb)

    for cb, cc in zip(nao_pareadas, disponiveis):
        pares.append((cb, cc))

    pares.sort(key=lambda par: par[0]["id"])
    return pares


def _conciliar_rota_sul(
    base: Mapping[str, Any],
    movs_classificados: Sequence[Mapping[str, Any]],
    divergencias: list[dict[str, Any]],
) -> dict[str, Any]:
    contas_bancarias_rs = [
        c for c in base.get("conta_bancaria", []) if c.get("empresa_id") == EMPRESA_ROTA_SUL
    ]
    contas_contabeis_rs = [
        c for c in base.get("conta_contabil", []) if c.get("empresa_id") == EMPRESA_ROTA_SUL
    ]
    lancs_rs = {
        l["id"]: l for l in base.get("lancamento", []) if l.get("empresa_id") == EMPRESA_ROTA_SUL
    }
    partidas_por_conta: dict[int, list[tuple[Mapping[str, Any], Mapping[str, Any]]]] = defaultdict(list)
    for p in base.get("partida", []):
        lanc = lancs_rs.get(p.get("lancamento_id"))
        if lanc is not None:
            partidas_por_conta[p["conta_id"]].append((p, lanc))

    pares = _parear_contas_banco_rs(contas_bancarias_rs, contas_contabeis_rs)
    por_conta: dict[int, dict[str, Any]] = {}
    todos_conciliados: list[dict[str, Any]] = []
    todos_so_extrato: list[dict[str, Any]] = []
    todos_so_contab: list[dict[str, Any]] = []
    todas_aberturas: list[dict[str, Any]] = []

    for cb, cc in pares:
        cb_id = cb["id"]
        cc_id = cc["id"]
        movs = sorted(
            (m for m in movs_classificados if m.get("conta_bancaria_id") == cb_id),
            key=lambda m: (str(m.get("data_movimento") or ""), m["id"]),
        )
        partidas_conta = sorted(
            partidas_por_conta.get(cc_id, []),
            key=lambda item: (str(item[1].get("data_lancamento") or ""), item[0]["id"]),
        )

        aberturas: list[dict[str, Any]] = []
        partidas_periodo: list[tuple[Mapping[str, Any], Mapping[str, Any]]] = []
        for p, lanc in partidas_conta:
            if _eh_abertura(lanc):
                aberturas.append(
                    {
                        "conta_bancaria_id": cb_id,
                        "conta_contabil_id": cc_id,
                        "partida_id": p["id"],
                        "lancamento_id": lanc["id"],
                        "data_lancamento": lanc.get("data_lancamento"),
                        "dc": p.get("dc"),
                        "valor_centavos": _int_centavos(p.get("valor_centavos")),
                        "tag_ref": lanc.get("tag_ref"),
                    }
                )
            else:
                partidas_periodo.append((p, lanc))

        # Agrupa por (valor_centavos, dc_contabil_esperado) para pareamento 1-para-1 otimo.
        # ponytail: ordenacao gulosa global por (doc_ref_match, abs_delta_dias) dentro de cada bucket de mesmo valor;
        # teto O(k^2) por bucket (k pequeno). Se houver muitos lancamentos identicos no mesmo dia, usar fluxo minimo.
        candidatos: list[tuple[int, int, int, int, Mapping[str, Any], Mapping[str, Any], Mapping[str, Any], int]] = []
        partidas_bucket: dict[tuple[int, str], list[tuple[Mapping[str, Any], Mapping[str, Any]]]] = defaultdict(list)
        for p, lanc in partidas_periodo:
            dc_p = (p.get("dc") or "").strip().upper()
            partidas_bucket[(_int_centavos(p.get("valor_centavos")), dc_p)].append((p, lanc))

        for m in movs:
            dt_m = _parse_data(m.get("data_movimento"))
            if dt_m is None:
                continue
            dc_mov = (m.get("tipo_dc") or "").strip().upper()
            if dc_mov not in ("C", "D"):
                continue
            dc_esperado = "D" if dc_mov == "C" else "C"
            val_m = _int_centavos(m.get("valor_centavos"))
            doc_m = (m.get("doc_ref") or "").strip().upper()

            for p, lanc in partidas_bucket.get((val_m, dc_esperado), []):
                dt_l = _parse_data(lanc.get("data_lancamento"))
                if dt_l is None:
                    continue
                delta = (dt_l - dt_m).days
                if abs(delta) > JANELA_ROTA_SUL_DIAS:
                    continue
                tag_l = (lanc.get("tag_ref") or "").strip().upper()
                hist_l = (lanc.get("historico") or "").upper()
                doc_match = 0 if (doc_m and (doc_m == tag_l or doc_m in hist_l)) else 1
                candidatos.append((doc_match, abs(delta), m["id"], p["id"], m, p, lanc, delta))

        candidatos.sort(key=lambda item: (item[0], item[1], item[2], item[3]))
        movs_casados: set[int] = set()
        partidas_casadas: set[int] = set()
        conciliados: list[dict[str, Any]] = []

        for _, _, mov_id, part_id, m, p, lanc, delta in candidatos:
            if mov_id in movs_casados or part_id in partidas_casadas:
                continue
            movs_casados.add(mov_id)
            partidas_casadas.add(part_id)
            conciliados.append(
                {
                    "conta_bancaria_id": cb_id,
                    "conta_contabil_id": cc_id,
                    "movimento_id": mov_id,
                    "doc_ref": m.get("doc_ref"),
                    "data_movimento": m.get("data_movimento"),
                    "tipo_dc_extrato": m.get("tipo_dc"),
                    "partida_id": part_id,
                    "lancamento_id": lanc["id"],
                    "data_lancamento": lanc.get("data_lancamento"),
                    "dc_contabil": p.get("dc"),
                    "tag_ref": lanc.get("tag_ref"),
                    "valor_centavos": _int_centavos(m.get("valor_centavos")),
                    "delta_dias": delta,
                    "categoria": m.get("categoria"),
                }
            )

        conciliados.sort(key=lambda r: (str(r["data_movimento"] or ""), r["movimento_id"]))

        so_extrato: list[dict[str, Any]] = []
        for m in movs:
            if m["id"] in movs_casados:
                continue
            val = _int_centavos(m.get("valor_centavos"))
            item = {
                "conta_bancaria_id": cb_id,
                "conta_contabil_id": cc_id,
                "movimento_id": m["id"],
                "data_movimento": m.get("data_movimento"),
                "tipo_dc": m.get("tipo_dc"),
                "valor_centavos": val,
                "doc_ref": m.get("doc_ref"),
                "historico": m.get("historico"),
                "categoria": m.get("categoria"),
            }
            so_extrato.append(item)
            divergencias.append(
                _nova_divergencia(
                    codigo="rs_so_no_extrato",
                    empresa_id=EMPRESA_ROTA_SUL,
                    fonte_a=f"movimento_bancario:conta_{cb_id}",
                    fonte_b=f"partida:conta_{cc.get('codigo')}",
                    valor_a_centavos=val,
                    valor_b_centavos=0,
                    descricao=(
                        f"Movimento {m['id']} ({m.get('doc_ref')}) na conta bancaria {cb_id} "
                        f"sem partida correspondente em {cc.get('codigo')} (janela +/-{JANELA_ROTA_SUL_DIAS} dias)."
                    ),
                    evidencia={
                        "conta_bancaria_id": cb_id,
                        "conta_contabil_id": cc_id,
                        "movimento_id": m["id"],
                        "doc_ref": m.get("doc_ref"),
                        "data_movimento": m.get("data_movimento"),
                        "historico": m.get("historico"),
                    },
                )
            )

        so_contab: list[dict[str, Any]] = []
        for p, lanc in partidas_periodo:
            if p["id"] in partidas_casadas:
                continue
            val = _int_centavos(p.get("valor_centavos"))
            item = {
                "conta_bancaria_id": cb_id,
                "conta_contabil_id": cc_id,
                "partida_id": p["id"],
                "lancamento_id": lanc["id"],
                "data_lancamento": lanc.get("data_lancamento"),
                "dc": p.get("dc"),
                "valor_centavos": val,
                "tag_ref": lanc.get("tag_ref"),
                "historico": lanc.get("historico"),
            }
            so_contab.append(item)
            divergencias.append(
                _nova_divergencia(
                    codigo="rs_so_na_contabilidade",
                    empresa_id=EMPRESA_ROTA_SUL,
                    fonte_a=f"movimento_bancario:conta_{cb_id}",
                    fonte_b=f"partida:conta_{cc.get('codigo')}",
                    valor_a_centavos=0,
                    valor_b_centavos=val,
                    descricao=(
                        f"Partida {p['id']} (lancamento {lanc['id']}, {lanc.get('tag_ref')}) "
                        f"em {cc.get('codigo')} sem movimento correspondente na conta bancaria {cb_id}."
                    ),
                    evidencia={
                        "conta_bancaria_id": cb_id,
                        "conta_contabil_id": cc_id,
                        "partida_id": p["id"],
                        "lancamento_id": lanc["id"],
                        "tag_ref": lanc.get("tag_ref"),
                        "data_lancamento": lanc.get("data_lancamento"),
                        "historico": lanc.get("historico"),
                    },
                )
            )

        por_conta[cb_id] = {
            "conta_bancaria_id": cb_id,
            "conta_bancaria_chave": cb.get("chave"),
            "conta_contabil_id": cc_id,
            "conta_contabil_codigo": cc.get("codigo"),
            "conta_contabil_nome": cc.get("nome"),
            "conciliados": conciliados,
            "so_no_extrato": so_extrato,
            "so_na_contabilidade": so_contab,
            "partidas_abertura_excluidas": aberturas,
            "resumo": {
                "qtd_movimentos_extrato": len(movs),
                "qtd_partidas_periodo": len(partidas_periodo),
                "qtd_partidas_abertura_excluidas": len(aberturas),
                "qtd_conciliados": len(conciliados),
                "qtd_so_no_extrato": len(so_extrato),
                "qtd_so_na_contabilidade": len(so_contab),
                "valor_conciliado_centavos": sum(r["valor_centavos"] for r in conciliados),
                "valor_so_no_extrato_centavos": sum(r["valor_centavos"] for r in so_extrato),
                "valor_so_na_contabilidade_centavos": sum(r["valor_centavos"] for r in so_contab),
            },
        }
        todos_conciliados.extend(conciliados)
        todos_so_extrato.extend(so_extrato)
        todos_so_contab.extend(so_contab)
        todas_aberturas.extend(aberturas)

    return {
        "por_conta": por_conta,
        "conciliados": todos_conciliados,
        "so_no_extrato": todos_so_extrato,
        "so_na_contabilidade": todos_so_contab,
        "partidas_abertura_excluidas": todas_aberturas,
        "resumo": {
            "qtd_contas": len(por_conta),
            "qtd_conciliados": len(todos_conciliados),
            "qtd_so_no_extrato": len(todos_so_extrato),
            "qtd_so_na_contabilidade": len(todos_so_contab),
            "qtd_partidas_abertura_excluidas": len(todas_aberturas),
            "valor_conciliado_centavos": sum(r["valor_centavos"] for r in todos_conciliados),
            "valor_so_no_extrato_centavos": sum(r["valor_centavos"] for r in todos_so_extrato),
            "valor_so_na_contabilidade_centavos": sum(r["valor_centavos"] for r in todos_so_contab),
        },
    }


def _nomes_compativeis(nome_a: str, nome_b: str) -> bool:
    if not nome_a or not nome_b:
        return False
    return nome_a == nome_b or nome_a in nome_b or nome_b in nome_a


def _conciliar_mp_recebimentos_nfe(
    movs_mp: Sequence[Mapping[str, Any]],
    nfes_saida_mp: Sequence[Mapping[str, Any]],
    pessoas_por_id: Mapping[int, Mapping[str, Any]],
    comp_pessoa_por_doc: Mapping[tuple[int, str], int],
    est_por_conta: Mapping[int, int | None],
    divergencias: list[dict[str, Any]],
) -> dict[str, Any]:
    recebimentos = sorted(
        (m for m in movs_mp if m.get("categoria") == "recebimento_cliente"),
        key=lambda m: (str(m.get("data_movimento") or ""), m["id"]),
    )
    nfes = sorted(
        nfes_saida_mp,
        key=lambda d: (str(d.get("data_emissao") or ""), d["id"]),
    )

    nfes_por_valor: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
    for nfe in nfes:
        nfes_por_valor[_int_centavos(nfe.get("valor_total_centavos"))].append(nfe)

    candidatos: list[tuple[int, int, int, int, Mapping[str, Any], Mapping[str, Any], str]] = []
    for m in recebimentos:
        dt_m = _parse_data(m.get("data_movimento"))
        if dt_m is None:
            continue
        val_m = _int_centavos(m.get("valor_centavos"))
        cp_bruta = _extrair_parte_final(m.get("historico"))
        cp_norm = _norm(cp_bruta)
        est_id = est_por_conta.get(m["conta_bancaria_id"])
        doc_ref = m.get("doc_ref") or ""
        comp_pid = comp_pessoa_por_doc.get((est_id, doc_ref)) if est_id is not None and doc_ref else None

        for nfe in nfes_por_valor.get(val_m, []):
            dt_n = _parse_data(nfe.get("data_emissao"))
            if dt_n is None:
                continue
            delta = (dt_m - dt_n).days
            if delta < 0 or delta > JANELA_RECEBIMENTO_NFE_DIAS:
                continue
            dest_pid = nfe.get("destinatario_pessoa_id")
            dest_nome = (pessoas_por_id.get(dest_pid) or {}).get("nome_canonico") or ""
            dest_norm = _norm(dest_nome)

            mesmo_pid = comp_pid is not None and dest_pid is not None and comp_pid == dest_pid
            mesmo_nome = _nomes_compativeis(cp_norm, dest_norm)
            if not (mesmo_pid or mesmo_nome):
                continue
            prioridade_id = 0 if mesmo_pid else 1
            candidatos.append((prioridade_id, delta, nfe["id"], m["id"], m, nfe, dest_nome or cp_bruta or ""))

    candidatos.sort(key=lambda item: (item[0], item[1], item[2], item[3]))
    movs_casados: set[int] = set()
    nfes_casadas: set[int] = set()
    conciliados: list[dict[str, Any]] = []

    for _, delta, nfe_id, mov_id, m, nfe, dest_nome in candidatos:
        if mov_id in movs_casados or nfe_id in nfes_casadas:
            continue
        movs_casados.add(mov_id)
        nfes_casadas.add(nfe_id)
        conciliados.append(
            {
                "movimento_id": mov_id,
                "doc_ref_movimento": m.get("doc_ref"),
                "data_movimento": m.get("data_movimento"),
                "documento_fiscal_id": nfe_id,
                "numero_nfe": nfe.get("numero"),
                "doc_ref_nfe": nfe.get("doc_ref"),
                "data_emissao": nfe.get("data_emissao"),
                "destinatario": dest_nome,
                "valor_centavos": _int_centavos(m.get("valor_centavos")),
                "dias_ate_recebimento": delta,
            }
        )

    conciliados.sort(key=lambda r: (str(r["data_emissao"] or ""), r["documento_fiscal_id"]))

    nfe_sem_recebimento: list[dict[str, Any]] = []
    for nfe in nfes:
        if nfe["id"] in nfes_casadas:
            continue
        dest_nome = (pessoas_por_id.get(nfe.get("destinatario_pessoa_id")) or {}).get("nome_canonico")
        val = _int_centavos(nfe.get("valor_total_centavos"))
        item = {
            "documento_fiscal_id": nfe["id"],
            "numero_nfe": nfe.get("numero"),
            "doc_ref": nfe.get("doc_ref"),
            "data_emissao": nfe.get("data_emissao"),
            "destinatario": dest_nome,
            "uf_destino": nfe.get("uf_destino"),
            "valor_total_centavos": val,
        }
        nfe_sem_recebimento.append(item)
        divergencias.append(
            _nova_divergencia(
                codigo="mp_nfe_sem_recebimento",
                empresa_id=EMPRESA_MEIA_PONTE,
                fonte_a="documento_fiscal:NFe_saida",
                fonte_b="movimento_bancario:conta_3",
                valor_a_centavos=val,
                valor_b_centavos=0,
                descricao=(
                    f"NF-e {nfe.get('doc_ref') or nfe.get('numero')} emitida em {nfe.get('data_emissao')} "
                    f"para {dest_nome or 'destinatario'} sem recebimento correspondente no extrato em ate {JANELA_RECEBIMENTO_NFE_DIAS} dias."
                ),
                evidencia={
                    "documento_fiscal_id": nfe["id"],
                    "doc_ref": nfe.get("doc_ref"),
                    "numero_nfe": nfe.get("numero"),
                    "data_emissao": nfe.get("data_emissao"),
                    "destinatario": dest_nome,
                },
            )
        )

    recebimento_sem_nfe: list[dict[str, Any]] = []
    for m in recebimentos:
        if m["id"] in movs_casados:
            continue
        val = _int_centavos(m.get("valor_centavos"))
        cp = _extrair_parte_final(m.get("historico"))
        item = {
            "movimento_id": m["id"],
            "data_movimento": m.get("data_movimento"),
            "doc_ref": m.get("doc_ref"),
            "contraparte": cp,
            "historico": m.get("historico"),
            "valor_centavos": val,
        }
        recebimento_sem_nfe.append(item)
        divergencias.append(
            _nova_divergencia(
                codigo="mp_recebimento_sem_nfe",
                empresa_id=EMPRESA_MEIA_PONTE,
                fonte_a="documento_fiscal:NFe_saida",
                fonte_b="movimento_bancario:conta_3",
                valor_a_centavos=0,
                valor_b_centavos=val,
                descricao=(
                    f"Recebimento {m['id']} ({m.get('doc_ref')}) em {m.get('data_movimento')} "
                    f"sem NF-e de saida correspondente na janela de {JANELA_RECEBIMENTO_NFE_DIAS} dias."
                ),
                evidencia={
                    "movimento_id": m["id"],
                    "doc_ref": m.get("doc_ref"),
                    "data_movimento": m.get("data_movimento"),
                    "historico": m.get("historico"),
                },
            )
        )

    total_nfe = sum(_int_centavos(n.get("valor_total_centavos")) for n in nfes)
    total_rec = sum(_int_centavos(m.get("valor_centavos")) for m in recebimentos)
    return {
        "conciliados": conciliados,
        "nfe_sem_recebimento": nfe_sem_recebimento,
        "recebimento_sem_nfe": recebimento_sem_nfe,
        "resumo": {
            "qtd_nfe_saida": len(nfes),
            "qtd_recebimentos": len(recebimentos),
            "qtd_conciliados": len(conciliados),
            "qtd_nfe_sem_recebimento": len(nfe_sem_recebimento),
            "qtd_recebimento_sem_nfe": len(recebimento_sem_nfe),
            "total_nfe_saida_centavos": total_nfe,
            "total_recebimentos_centavos": total_rec,
            "valor_conciliado_centavos": sum(r["valor_centavos"] for r in conciliados),
            "valor_nfe_sem_recebimento_centavos": sum(r["valor_total_centavos"] for r in nfe_sem_recebimento),
            "valor_recebimento_sem_nfe_centavos": sum(r["valor_centavos"] for r in recebimento_sem_nfe),
            "diferenca_total_centavos": total_nfe - total_rec,
        },
    }


def _tipo_guia_compativel(categoria: str, tipo_guia: str | None) -> bool:
    tg = (tipo_guia or "").strip().upper()
    if not tg:
        return False
    if categoria == "icms_gnre":
        return tg.startswith("GNRE")
    if categoria == "icms_dare":
        return tg.startswith("DARE")
    return tg in _TIPOS_GUIA_EXATOS.get(categoria, frozenset())


def _competencia_movimento(mov: Mapping[str, Any]) -> tuple[str | None, bool]:
    hist = mov.get("historico") or ""
    match = _RE_PA.search(hist)
    if match:
        return match.group(1), True
    dt = _parse_data(mov.get("data_movimento"))
    if dt is not None:
        return f"{dt.month:02d}/{dt.year:04d}", False
    return None, False


def _uf_movimento(mov: Mapping[str, Any]) -> str | None:
    match = _RE_UF_HIST.search(mov.get("historico") or "")
    return match.group(1).upper() if match else None


def _conciliar_mp_tributos_guia(
    movs_mp: Sequence[Mapping[str, Any]],
    guias_mp: Sequence[Mapping[str, Any]],
    divergencias: list[dict[str, Any]],
) -> dict[str, Any]:
    pagamentos = sorted(
        (m for m in movs_mp if m.get("categoria") in CATEGORIAS_TRIBUTO),
        key=lambda m: (str(m.get("data_movimento") or ""), m["id"]),
    )
    guias = sorted(
        guias_mp,
        key=lambda g: (str(g.get("data_vencimento") or ""), g["id"]),
    )
    guias_por_valor: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
    for g in guias:
        guias_por_valor[_int_centavos(g.get("valor_total_centavos"))].append(g)

    candidatos: list[tuple[int, int, int, int, int, int, Mapping[str, Any], Mapping[str, Any]]] = []
    for m in pagamentos:
        val_m = _int_centavos(m.get("valor_centavos"))
        cat = m["categoria"]
        doc_m = (m.get("doc_ref") or "").strip().upper()
        comp_m, comp_explicita = _competencia_movimento(m)
        uf_m = _uf_movimento(m)
        dt_m = _parse_data(m.get("data_movimento"))

        for g in guias_por_valor.get(val_m, []):
            if not _tipo_guia_compativel(cat, g.get("tipo_guia")):
                continue
            comp_g = (g.get("competencia") or "").strip() or None
            if comp_explicita and comp_g and comp_m != comp_g:
                continue
            uf_g = (g.get("uf") or "").strip().upper() or None
            if uf_m and uf_g and uf_m != uf_g:
                continue
            doc_g = (g.get("doc_ref") or "").strip().upper()
            doc_match = 0 if (doc_m and doc_g and doc_m == doc_g) else 1
            comp_match = 0 if (comp_m and comp_g and comp_m == comp_g) else 1
            dt_g = _parse_data(g.get("data_vencimento"))
            dt_diff = abs((dt_m - dt_g).days) if (dt_m and dt_g) else 999
            if doc_match == 1 and dt_g is not None and dt_diff > 35:
                continue
            candidatos.append((doc_match, comp_match, dt_diff, m["id"], g["id"], 0, m, g))

    candidatos.sort(key=lambda item: (item[0], item[1], item[2], item[3], item[4]))
    movs_casados: set[int] = set()
    guias_casadas: set[int] = set()
    conciliados: list[dict[str, Any]] = []

    for _, _, _, mov_id, guia_id, _, m, g in candidatos:
        if mov_id in movs_casados or guia_id in guias_casadas:
            continue
        movs_casados.add(mov_id)
        guias_casadas.add(guia_id)
        conciliados.append(
            {
                "movimento_id": mov_id,
                "doc_ref_movimento": m.get("doc_ref"),
                "data_movimento": m.get("data_movimento"),
                "categoria": m.get("categoria"),
                "guia_id": guia_id,
                "doc_ref_guia": g.get("doc_ref"),
                "tipo_guia": g.get("tipo_guia"),
                "competencia": g.get("competencia"),
                "uf": g.get("uf"),
                "data_vencimento": g.get("data_vencimento"),
                "valor_centavos": _int_centavos(m.get("valor_centavos")),
            }
        )

    conciliados.sort(key=lambda r: (str(r["data_movimento"] or ""), r["movimento_id"]))

    pagamento_sem_guia: list[dict[str, Any]] = []
    for m in pagamentos:
        if m["id"] in movs_casados:
            continue
        val = _int_centavos(m.get("valor_centavos"))
        item = {
            "movimento_id": m["id"],
            "data_movimento": m.get("data_movimento"),
            "categoria": m.get("categoria"),
            "doc_ref": m.get("doc_ref"),
            "historico": m.get("historico"),
            "valor_centavos": val,
        }
        pagamento_sem_guia.append(item)
        divergencias.append(
            _nova_divergencia(
                codigo="mp_tributo_sem_guia",
                empresa_id=EMPRESA_MEIA_PONTE,
                fonte_a="movimento_bancario:tributos",
                fonte_b="guia",
                valor_a_centavos=val,
                valor_b_centavos=0,
                descricao=(
                    f"Pagamento de tributo {m['id']} ({m.get('categoria')}, {m.get('doc_ref')}) "
                    "sem guia correspondente em erp.guia."
                ),
                evidencia={
                    "movimento_id": m["id"],
                    "doc_ref": m.get("doc_ref"),
                    "data_movimento": m.get("data_movimento"),
                    "categoria": m.get("categoria"),
                    "historico": m.get("historico"),
                },
            )
        )

    guia_sem_pagamento: list[dict[str, Any]] = []
    for g in guias:
        if g["id"] in guias_casadas:
            continue
        val = _int_centavos(g.get("valor_total_centavos"))
        item = {
            "guia_id": g["id"],
            "tipo_guia": g.get("tipo_guia"),
            "competencia": g.get("competencia"),
            "uf": g.get("uf"),
            "data_vencimento": g.get("data_vencimento"),
            "doc_ref": g.get("doc_ref"),
            "valor_total_centavos": val,
        }
        guia_sem_pagamento.append(item)
        divergencias.append(
            _nova_divergencia(
                codigo="mp_guia_sem_pagamento",
                empresa_id=EMPRESA_MEIA_PONTE,
                fonte_a="movimento_bancario:tributos",
                fonte_b="guia",
                valor_a_centavos=0,
                valor_b_centavos=val,
                descricao=(
                    f"Guia {g['id']} ({g.get('tipo_guia')}, comp. {g.get('competencia')}, {g.get('doc_ref')}) "
                    "sem pagamento correspondente no extrato da conta 3."
                ),
                evidencia={
                    "guia_id": g["id"],
                    "doc_ref": g.get("doc_ref"),
                    "tipo_guia": g.get("tipo_guia"),
                    "competencia": g.get("competencia"),
                    "data_vencimento": g.get("data_vencimento"),
                },
            )
        )

    total_pag = sum(_int_centavos(m.get("valor_centavos")) for m in pagamentos)
    total_guias = sum(_int_centavos(g.get("valor_total_centavos")) for g in guias)
    return {
        "conciliados": conciliados,
        "pagamento_sem_guia": pagamento_sem_guia,
        "guia_sem_pagamento": guia_sem_pagamento,
        "resumo": {
            "qtd_pagamentos_tributo": len(pagamentos),
            "qtd_guias": len(guias),
            "qtd_conciliados": len(conciliados),
            "qtd_pagamento_sem_guia": len(pagamento_sem_guia),
            "qtd_guia_sem_pagamento": len(guia_sem_pagamento),
            "total_pagamentos_centavos": total_pag,
            "total_guias_centavos": total_guias,
            "diferenca_total_centavos": total_pag - total_guias,
        },
    }


def _conciliar_mp_cambios_importacao(
    movs_mp: Sequence[Mapping[str, Any]],
    cambios_mp: Sequence[Mapping[str, Any]],
    nfes_imp_mp: Sequence[Mapping[str, Any]],
    itens_por_df: Mapping[int, int],
    pessoas_por_id: Mapping[int, Mapping[str, Any]],
    divergencias: list[dict[str, Any]],
) -> dict[str, Any]:
    movs_cambio = sorted(
        (m for m in movs_mp if m.get("categoria") == "cambio_importacao"),
        key=lambda m: (str(m.get("data_movimento") or ""), m["id"]),
    )
    contratos = sorted(
        cambios_mp,
        key=lambda c: (str(c.get("data_contratacao") or ""), c["id"]),
    )
    nfes = sorted(
        nfes_imp_mp,
        key=lambda d: (str(d.get("data_emissao") or ""), d["id"]),
    )

    # 1. Liga movimentos de cambio com registros de erp.cambio (quando existentes).
    contrato_por_mov: dict[int, Mapping[str, Any]] = {}
    contratos_usados: set[int] = set()
    mov_sem_contrato: list[dict[str, Any]] = []
    contrato_sem_mov: list[dict[str, Any]] = []

    for m in movs_cambio:
        doc_m = (m.get("doc_ref") or "").strip().upper()
        val_m = _int_centavos(m.get("valor_centavos"))
        dt_m = _parse_data(m.get("data_movimento"))
        melhor: tuple[int, int, int, Mapping[str, Any]] | None = None
        for c in contratos:
            if c["id"] in contratos_usados:
                continue
            doc_c = (c.get("doc_ref") or c.get("contrato_numero") or "").strip().upper()
            val_c = _int_centavos(c.get("valor_total_brl_centavos"))
            dt_c = _parse_data(c.get("data_contratacao"))
            dt_diff = abs((dt_m - dt_c).days) if (dt_m and dt_c) else 999
            if doc_m and doc_c and doc_m == doc_c:
                score = (0, dt_diff, c["id"], c)
            elif val_c == val_m and dt_diff <= JANELA_ROTA_SUL_DIAS:
                score = (1, dt_diff, c["id"], c)
            else:
                continue
            if melhor is None or score[:3] < melhor[:3]:
                melhor = score
        if melhor is not None:
            c = melhor[3]
            contrato_por_mov[m["id"]] = c
            contratos_usados.add(c["id"])
            val_c = _int_centavos(c.get("valor_total_brl_centavos"))
            if val_c != val_m:
                divergencias.append(
                    _nova_divergencia(
                        codigo="mp_cambio_extrato_vs_contrato",
                        empresa_id=EMPRESA_MEIA_PONTE,
                        fonte_a="movimento_bancario:cambio_importacao",
                        fonte_b="cambio",
                        valor_a_centavos=val_m,
                        valor_b_centavos=val_c,
                        descricao=(
                            f"Divergencia de valor entre movimento {m['id']} ({m.get('doc_ref')}) "
                            f"e contrato de cambio {c['id']}."
                        ),
                        evidencia={
                            "movimento_id": m["id"],
                            "cambio_id": c["id"],
                            "doc_ref": m.get("doc_ref"),
                        },
                    )
                )
        elif contratos:
            mov_sem_contrato.append(
                {
                    "movimento_id": m["id"],
                    "data_movimento": m.get("data_movimento"),
                    "doc_ref": m.get("doc_ref"),
                    "valor_centavos": val_m,
                }
            )
            divergencias.append(
                _nova_divergencia(
                    codigo="mp_cambio_mov_sem_contrato",
                    empresa_id=EMPRESA_MEIA_PONTE,
                    fonte_a="movimento_bancario:cambio_importacao",
                    fonte_b="cambio",
                    valor_a_centavos=val_m,
                    valor_b_centavos=0,
                    descricao=f"Movimento de cambio {m['id']} ({m.get('doc_ref')}) sem registro em erp.cambio.",
                    evidencia={"movimento_id": m["id"], "doc_ref": m.get("doc_ref")},
                )
            )

    for c in contratos:
        if c["id"] in contratos_usados:
            continue
        val_c = _int_centavos(c.get("valor_total_brl_centavos"))
        contrato_sem_mov.append(
            {
                "cambio_id": c["id"],
                "data_contratacao": c.get("data_contratacao"),
                "doc_ref": c.get("doc_ref"),
                "valor_total_brl_centavos": val_c,
            }
        )
        divergencias.append(
            _nova_divergencia(
                codigo="mp_cambio_contrato_sem_mov",
                empresa_id=EMPRESA_MEIA_PONTE,
                fonte_a="movimento_bancario:cambio_importacao",
                fonte_b="cambio",
                valor_a_centavos=0,
                valor_b_centavos=val_c,
                descricao=f"Contrato de cambio {c['id']} ({c.get('doc_ref')}) sem movimento bancario correspondente.",
                evidencia={"cambio_id": c["id"], "doc_ref": c.get("doc_ref")},
            )
        )

    # 2. Pareia cada cambio com sua NF-e de entrada de importacao.
    candidatos: list[tuple[int, int, int, int, Mapping[str, Any], Mapping[str, Any] | None, Mapping[str, Any], int]] = []
    for m in movs_cambio:
        dt_m = _parse_data(m.get("data_movimento"))
        if dt_m is None:
            continue
        c = contrato_por_mov.get(m["id"])
        exp_pid = c.get("exportador_pessoa_id") if c else None
        principal = _int_centavos(c.get("principal_brl_centavos")) if c else _int_centavos(m.get("valor_centavos"))

        for nfe in nfes:
            dt_n = _parse_data(nfe.get("data_emissao"))
            if dt_n is None:
                continue
            delta = (dt_n - dt_m).days
            if delta < 0 or delta > JANELA_CAMBIO_NFE_IMP_DIAS:
                continue
            nfe_estrangeiro_ids = {
                pid
                for pid in (nfe.get("destinatario_pessoa_id"), nfe.get("emitente_pessoa_id"))
                if pid is not None and (pessoas_por_id.get(pid) or {}).get("tipo_pessoa") == "estrangeira"
            }
            if exp_pid is not None and nfe_estrangeiro_ids and exp_pid not in nfe_estrangeiro_ids:
                continue
            soma_itens = itens_por_df.get(nfe["id"])
            ref_nfe = soma_itens if soma_itens is not None else _int_centavos(nfe.get("valor_total_centavos"))
            diff_aprox = abs(ref_nfe - principal)
            candidatos.append((delta, diff_aprox, m["id"], nfe["id"], m, c, nfe, delta))

    candidatos.sort(key=lambda item: (item[0], item[1], item[2], item[3]))
    movs_casados: set[int] = set()
    nfes_casadas: set[int] = set()
    conciliados: list[dict[str, Any]] = []

    for _, _, mov_id, nfe_id, m, c, nfe, delta in candidatos:
        if mov_id in movs_casados or nfe_id in nfes_casadas:
            continue
        movs_casados.add(mov_id)
        nfes_casadas.add(nfe_id)
        val_cambio = _int_centavos(m.get("valor_centavos"))
        principal = _int_centavos(c.get("principal_brl_centavos")) if c else None
        val_nfe = _int_centavos(nfe.get("valor_total_centavos"))
        val_itens = itens_por_df.get(nfe_id)
        diff_total = val_nfe - val_cambio
        diff_itens_principal = (
            val_itens - principal if (val_itens is not None and principal is not None) else None
        )
        exp_pid = c.get("exportador_pessoa_id") if c else nfe.get("destinatario_pessoa_id")
        exportador = (pessoas_por_id.get(exp_pid) or {}).get("nome_canonico")

        conciliados.append(
            {
                "movimento_id": mov_id,
                "doc_ref_cambio": m.get("doc_ref"),
                "data_cambio": m.get("data_movimento"),
                "cambio_id": c["id"] if c else None,
                "invoice_numero": c.get("invoice_numero") if c else None,
                "exportador": exportador,
                "documento_fiscal_id": nfe_id,
                "numero_di_nfe": nfe.get("numero"),
                "doc_ref_nfe": nfe.get("doc_ref"),
                "data_emissao_nfe": nfe.get("data_emissao"),
                "dias_entre_cambio_e_nfe": delta,
                "valor_cambio_extrato_centavos": val_cambio,
                "principal_brl_centavos": principal,
                "valor_nfe_total_centavos": val_nfe,
                "valor_nfe_itens_centavos": val_itens,
                "diferenca_total_centavos": diff_total,
                "diferenca_itens_vs_principal_centavos": diff_itens_principal,
            }
        )
        if diff_total != 0:
            divergencias.append(
                _nova_divergencia(
                    codigo="mp_cambio_vs_nfe_importacao_diferenca",
                    empresa_id=EMPRESA_MEIA_PONTE,
                    fonte_a="documento_fiscal:NFe_entrada_importacao",
                    fonte_b="movimento_bancario:cambio_importacao",
                    valor_a_centavos=val_nfe,
                    valor_b_centavos=val_cambio,
                    descricao=(
                        f"NF-e de importacao {nfe.get('numero')} ({nfe.get('doc_ref')}) difere do cambio "
                        f"{m.get('doc_ref')} em {diff_total} centavos (inclui tributos de importacao/variacao cambial)."
                    ),
                    evidencia={
                        "movimento_id": mov_id,
                        "doc_ref_cambio": m.get("doc_ref"),
                        "cambio_id": c["id"] if c else None,
                        "documento_fiscal_id": nfe_id,
                        "numero_di_nfe": nfe.get("numero"),
                        "doc_ref_nfe": nfe.get("doc_ref"),
                        "valor_nfe_itens_centavos": val_itens,
                        "principal_brl_centavos": principal,
                        "diferenca_itens_vs_principal_centavos": diff_itens_principal,
                    },
                )
            )

    conciliados.sort(key=lambda r: (str(r["data_cambio"] or ""), r["movimento_id"]))

    cambio_sem_nfe: list[dict[str, Any]] = []
    for m in movs_cambio:
        if m["id"] in movs_casados:
            continue
        val = _int_centavos(m.get("valor_centavos"))
        c = contrato_por_mov.get(m["id"])
        item = {
            "movimento_id": m["id"],
            "cambio_id": c["id"] if c else None,
            "data_movimento": m.get("data_movimento"),
            "doc_ref": m.get("doc_ref"),
            "historico": m.get("historico"),
            "valor_centavos": val,
        }
        cambio_sem_nfe.append(item)
        divergencias.append(
            _nova_divergencia(
                codigo="mp_cambio_sem_nfe_importacao",
                empresa_id=EMPRESA_MEIA_PONTE,
                fonte_a="documento_fiscal:NFe_entrada_importacao",
                fonte_b="movimento_bancario:cambio_importacao",
                valor_a_centavos=0,
                valor_b_centavos=val,
                descricao=f"Cambio {m['id']} ({m.get('doc_ref')}) sem NF-e de importacao correspondente.",
                evidencia={"movimento_id": m["id"], "doc_ref": m.get("doc_ref")},
            )
        )

    nfe_sem_cambio: list[dict[str, Any]] = []
    for nfe in nfes:
        if nfe["id"] in nfes_casadas:
            continue
        val = _int_centavos(nfe.get("valor_total_centavos"))
        item = {
            "documento_fiscal_id": nfe["id"],
            "numero_di_nfe": nfe.get("numero"),
            "doc_ref": nfe.get("doc_ref"),
            "data_emissao": nfe.get("data_emissao"),
            "valor_total_centavos": val,
            "valor_nfe_itens_centavos": itens_por_df.get(nfe["id"]),
        }
        nfe_sem_cambio.append(item)
        divergencias.append(
            _nova_divergencia(
                codigo="mp_nfe_importacao_sem_cambio",
                empresa_id=EMPRESA_MEIA_PONTE,
                fonte_a="documento_fiscal:NFe_entrada_importacao",
                fonte_b="movimento_bancario:cambio_importacao",
                valor_a_centavos=val,
                valor_b_centavos=0,
                descricao=f"NF-e de importacao {nfe['id']} ({nfe.get('numero')}) sem cambio correspondente.",
                evidencia={
                    "documento_fiscal_id": nfe["id"],
                    "numero_di_nfe": nfe.get("numero"),
                    "doc_ref": nfe.get("doc_ref"),
                },
            )
        )

    total_cambio = sum(_int_centavos(m.get("valor_centavos")) for m in movs_cambio)
    total_nfe = sum(_int_centavos(n.get("valor_total_centavos")) for n in nfes)
    return {
        "conciliados": conciliados,
        "cambio_sem_nfe_importacao": cambio_sem_nfe,
        "nfe_importacao_sem_cambio": nfe_sem_cambio,
        "contrato_cambio_vs_extrato": {
            "qtd_contratos": len(contratos),
            "qtd_vinculados": len(contrato_por_mov),
            "movimento_sem_contrato": mov_sem_contrato,
            "contrato_sem_movimento": contrato_sem_mov,
        },
        "resumo": {
            "qtd_cambios_extrato": len(movs_cambio),
            "qtd_nfe_importacao": len(nfes),
            "qtd_conciliados": len(conciliados),
            "qtd_cambio_sem_nfe": len(cambio_sem_nfe),
            "qtd_nfe_sem_cambio": len(nfe_sem_cambio),
            "total_cambios_extrato_centavos": total_cambio,
            "total_nfe_importacao_centavos": total_nfe,
            "diferenca_total_centavos": total_nfe - total_cambio,
        },
    }


def _evidencias_resumo(evidencias: Sequence[Mapping[str, Any]]) -> tuple[list[int], list[str]]:
    mov_ids = sorted({e["movimento_id"] for e in evidencias if e.get("movimento_id") is not None})
    doc_refs = sorted({e["doc_ref"] for e in evidencias if e.get("doc_ref")})
    return mov_ids, doc_refs


def _sinal_aportes_retiradas(
    movs_classificados: Sequence[Mapping[str, Any]],
    conta_info: Mapping[int, Mapping[str, Any]],
    comp_pessoa_por_doc: Mapping[tuple[int, str], int],
    pessoas_por_id: Mapping[int, Mapping[str, Any]],
) -> dict[str, Any]:
    evidencias: list[dict[str, Any]] = []
    por_cp: dict[str, dict[str, Any]] = {}
    por_mes: dict[str, dict[str, Any]] = {}
    por_cp_mes: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    por_emp: dict[int, dict[str, Any]] = {}

    def _bucket() -> dict[str, Any]:
        return {
            "aporte_socio_centavos": 0,
            "retirada_socio_centavos": 0,
            "qtd_aportes": 0,
            "qtd_retiradas": 0,
            "movimento_ids": [],
            "doc_refs": [],
        }

    movs_socios = sorted(
        (m for m in movs_classificados if m.get("categoria") in ("aporte_socio", "retirada_socio")),
        key=lambda m: (str(m.get("data_movimento") or ""), m["id"]),
    )

    for m in movs_socios:
        cb_id = m["conta_bancaria_id"]
        cb = conta_info.get(cb_id) or {}
        emp_id = cb.get("empresa_id")
        est_id = cb.get("estabelecimento_id")
        doc_ref = m.get("doc_ref")
        cat = m["categoria"]
        val = _int_centavos(m.get("valor_centavos"))
        mes = _mes_iso(m.get("data_movimento"))

        contraparte = m.get("contraparte")
        origem_cp = "historico" if contraparte else None
        if not contraparte and est_id is not None and doc_ref:
            pid = comp_pessoa_por_doc.get((est_id, doc_ref))
            if pid is not None and pid in pessoas_por_id:
                contraparte = pessoas_por_id[pid].get("nome_canonico")
                origem_cp = "comprovante"
        if not contraparte:
            contraparte = "nao_identificada"
            origem_cp = "nao_identificada"

        ev = {
            "movimento_id": m["id"],
            "doc_ref": doc_ref,
            "conta_bancaria_id": cb_id,
            "empresa_id": emp_id,
            "data_movimento": m.get("data_movimento"),
            "mes": mes,
            "categoria": cat,
            "contraparte": contraparte,
            "origem_contraparte": origem_cp,
            "valor_centavos": val,
        }
        evidencias.append(ev)

        for alvo in (
            por_cp.setdefault(contraparte, {**_bucket(), "empresas": set(), "contas_bancarias": set()}),
            por_mes.setdefault(mes, _bucket()),
            por_cp_mes[contraparte].setdefault(mes, _bucket()),
            por_emp.setdefault(emp_id if emp_id is not None else 0, _bucket()),
        ):
            if cat == "aporte_socio":
                alvo["aporte_socio_centavos"] += val
                alvo["qtd_aportes"] += 1
            else:
                alvo["retirada_socio_centavos"] += val
                alvo["qtd_retiradas"] += 1
            alvo["movimento_ids"].append(m["id"])
            if doc_ref:
                alvo["doc_refs"].append(doc_ref)
            if "empresas" in alvo and emp_id is not None:
                alvo["empresas"].add(emp_id)
            if "contas_bancarias" in alvo:
                alvo["contas_bancarias"].add(cb_id)

    def _finalizar_bucket(b: dict[str, Any]) -> dict[str, Any]:
        out = {
            "aporte_socio_centavos": b["aporte_socio_centavos"],
            "retirada_socio_centavos": b["retirada_socio_centavos"],
            "saldo_liquido_centavos": b["aporte_socio_centavos"] - b["retirada_socio_centavos"],
            "qtd_aportes": b["qtd_aportes"],
            "qtd_retiradas": b["qtd_retiradas"],
            "movimento_ids": sorted(set(b["movimento_ids"])),
            "doc_refs": sorted(set(b["doc_refs"])),
        }
        if "empresas" in b:
            out["empresas"] = sorted(b["empresas"])
        if "contas_bancarias" in b:
            out["contas_bancarias"] = sorted(b["contas_bancarias"])
        return out

    mov_ids, doc_refs = _evidencias_resumo(evidencias)
    total_aportes = sum(e["valor_centavos"] for e in evidencias if e["categoria"] == "aporte_socio")
    total_retiradas = sum(e["valor_centavos"] for e in evidencias if e["categoria"] == "retirada_socio")
    return {
        "por_contraparte": {cp: _finalizar_bucket(por_cp[cp]) for cp in sorted(por_cp)},
        "por_mes": {mes: _finalizar_bucket(por_mes[mes]) for mes in sorted(por_mes)},
        "por_contraparte_mes": {
            cp: {mes: _finalizar_bucket(por_cp_mes[cp][mes]) for mes in sorted(por_cp_mes[cp])}
            for cp in sorted(por_cp_mes)
        },
        "por_empresa": {emp: _finalizar_bucket(por_emp[emp]) for emp in sorted(por_emp)},
        "totais": {
            "aporte_socio_centavos": total_aportes,
            "retirada_socio_centavos": total_retiradas,
            "saldo_liquido_centavos": total_aportes - total_retiradas,
            "qtd_aportes": sum(1 for e in evidencias if e["categoria"] == "aporte_socio"),
            "qtd_retiradas": sum(1 for e in evidencias if e["categoria"] == "retirada_socio"),
        },
        "evidencias": evidencias,
        "movimento_ids": mov_ids,
        "doc_refs": doc_refs,
    }


def _sinal_vinculos_entre_empresas(
    movs_classificados: Sequence[Mapping[str, Any]],
    conta_info: Mapping[int, Mapping[str, Any]],
    comp_pessoa_por_doc: Mapping[tuple[int, str], int],
    df_pessoas_por_doc: Mapping[tuple[int, str], list[int]],
    pessoas_por_id: Mapping[int, Mapping[str, Any]],
) -> dict[str, Any]:
    movs_rs = [
        m
        for m in movs_classificados
        if (conta_info.get(m["conta_bancaria_id"]) or {}).get("empresa_id") == EMPRESA_ROTA_SUL
    ]
    movs_mp = [
        m
        for m in movs_classificados
        if (conta_info.get(m["conta_bancaria_id"]) or {}).get("empresa_id") == EMPRESA_MEIA_PONTE
    ]

    # 1. Movimentos diretos entre contas da Rota Sul e da Meia Ponte (mesmo valor > 0, D/C oposto, +-3 dias).
    mp_por_valor: dict[tuple[int, str], list[Mapping[str, Any]]] = defaultdict(list)
    for m2 in movs_mp:
        val2 = _int_centavos(m2.get("valor_centavos"))
        dc2 = (m2.get("tipo_dc") or "").strip().upper()
        if val2 > 0 and dc2 in ("C", "D"):
            mp_por_valor[(val2, dc2)].append(m2)

    pares_diretos: list[dict[str, Any]] = []
    usados_mp: set[int] = set()
    for m1 in sorted(movs_rs, key=lambda m: (str(m.get("data_movimento") or ""), m["id"])):
        val1 = _int_centavos(m1.get("valor_centavos"))
        dc1 = (m1.get("tipo_dc") or "").strip().upper()
        dt1 = _parse_data(m1.get("data_movimento"))
        if val1 <= 0 or dc1 not in ("C", "D") or dt1 is None:
            continue
        dc_oposto = "C" if dc1 == "D" else "D"
        melhor: tuple[int, int, Mapping[str, Any]] | None = None
        for m2 in mp_por_valor.get((val1, dc_oposto), []):
            if m2["id"] in usados_mp:
                continue
            dt2 = _parse_data(m2.get("data_movimento"))
            if dt2 is None:
                continue
            delta = abs((dt1 - dt2).days)
            if delta <= JANELA_TRANSF_DIRETA_DIAS:
                cand = (delta, m2["id"], m2)
                if melhor is None or cand[:2] < melhor[:2]:
                    melhor = cand
        if melhor is not None:
            delta, _, m2 = melhor
            usados_mp.add(m2["id"])
            pares_diretos.append(
                {
                    "movimento_rota_sul_id": m1["id"],
                    "doc_ref_rota_sul": m1.get("doc_ref"),
                    "conta_rota_sul_id": m1["conta_bancaria_id"],
                    "data_rota_sul": m1.get("data_movimento"),
                    "tipo_dc_rota_sul": dc1,
                    "movimento_meia_ponte_id": m2["id"],
                    "doc_ref_meia_ponte": m2.get("doc_ref"),
                    "conta_meia_ponte_id": m2["conta_bancaria_id"],
                    "data_meia_ponte": m2.get("data_movimento"),
                    "tipo_dc_meia_ponte": m2.get("tipo_dc"),
                    "valor_centavos": val1,
                    "delta_dias": delta,
                }
            )

    ev_diretos: list[dict[str, Any]] = []
    for par in pares_diretos:
        ev_diretos.append(
            {
                "movimento_id": par["movimento_rota_sul_id"],
                "doc_ref": par["doc_ref_rota_sul"],
                "empresa_id": EMPRESA_ROTA_SUL,
            }
        )
        ev_diretos.append(
            {
                "movimento_id": par["movimento_meia_ponte_id"],
                "doc_ref": par["doc_ref_meia_ponte"],
                "empresa_id": EMPRESA_MEIA_PONTE,
            }
        )
    dir_mov_ids, dir_doc_refs = _evidencias_resumo(ev_diretos)

    # 2. Contrapartes em comum entre Rota Sul e Meia Ponte (via comprovante, documento_fiscal ou historico).
    def _registrar_contrapartes(
        movs: Sequence[Mapping[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        por_chave: dict[str, dict[str, Any]] = {}
        for m in movs:
            cb = conta_info.get(m["conta_bancaria_id"]) or {}
            est_id = cb.get("estabelecimento_id")
            doc_ref = m.get("doc_ref") or ""

            identificados: list[tuple[str, str, int | None, str | None, str]] = []
            if est_id is not None and doc_ref:
                pid = comp_pessoa_por_doc.get((est_id, doc_ref))
                if pid is not None and pid in pessoas_por_id:
                    p = pessoas_por_id[pid]
                    nome = p.get("nome_canonico") or ""
                    if nome:
                        identificados.append((_norm(nome), nome, pid, p.get("tipo_pessoa"), "comprovante"))
                for df_pid in df_pessoas_por_doc.get((est_id, doc_ref), []):
                    if df_pid in pessoas_por_id:
                        p = pessoas_por_id[df_pid]
                        nome = p.get("nome_canonico") or ""
                        if nome:
                            identificados.append((_norm(nome), nome, df_pid, p.get("tipo_pessoa"), "documento_fiscal"))

            if not identificados and m.get("categoria") in CATEGORIAS_COM_NOME_HISTORICO:
                nome_hist = m.get("contraparte") or _extrair_parte_final(m.get("historico"))
                if nome_hist:
                    identificados.append((_norm(nome_hist), nome_hist, None, None, "historico"))

            chaves_vistas: set[str] = set()
            for chave_norm, nome_orig, pid, tipo_p, origem in identificados:
                if not chave_norm or chave_norm in chaves_vistas:
                    continue
                chaves_vistas.add(chave_norm)
                reg = por_chave.setdefault(
                    chave_norm,
                    {
                        "nome": nome_orig,
                        "pessoa_id": pid,
                        "tipo_pessoa": tipo_p,
                        "origens": set(),
                        "movimentos": [],
                    },
                )
                if reg["pessoa_id"] is None and pid is not None:
                    reg["pessoa_id"] = pid
                    reg["nome"] = nome_orig
                    reg["tipo_pessoa"] = tipo_p
                reg["origens"].add(origem)
                reg["movimentos"].append(
                    {
                        "movimento_id": m["id"],
                        "doc_ref": m.get("doc_ref"),
                        "conta_bancaria_id": m["conta_bancaria_id"],
                        "data_movimento": m.get("data_movimento"),
                        "tipo_dc": m.get("tipo_dc"),
                        "categoria": m.get("categoria"),
                        "valor_centavos": _int_centavos(m.get("valor_centavos")),
                    }
                )
        return por_chave

    cp_rs = _registrar_contrapartes(movs_rs)
    cp_mp = _registrar_contrapartes(movs_mp)
    chaves_comuns = sorted(set(cp_rs) & set(cp_mp))

    contrapartes_em_comum: list[dict[str, Any]] = []
    ev_comuns: list[dict[str, Any]] = []
    for chave in chaves_comuns:
        r_rs = cp_rs[chave]
        r_mp = cp_mp[chave]
        nome = r_rs["nome"] if r_rs["pessoa_id"] is not None else r_mp["nome"]
        pid = r_rs["pessoa_id"] or r_mp["pessoa_id"]
        tipo_p = r_rs["tipo_pessoa"] or r_mp["tipo_pessoa"]
        evs_cp = [
            {**ev, "empresa_id": EMPRESA_ROTA_SUL} for ev in r_rs["movimentos"]
        ] + [
            {**ev, "empresa_id": EMPRESA_MEIA_PONTE} for ev in r_mp["movimentos"]
        ]
        mov_ids_cp, doc_refs_cp = _evidencias_resumo(evs_cp)
        contrapartes_em_comum.append(
            {
                "contraparte": nome,
                "pessoa_id": pid,
                "tipo_pessoa": tipo_p,
                "origens_identificacao": sorted(r_rs["origens"] | r_mp["origens"]),
                "rota_sul": {
                    "qtd_movimentos": len(r_rs["movimentos"]),
                    "total_creditos_centavos": sum(
                        x["valor_centavos"] for x in r_rs["movimentos"] if x["tipo_dc"] == "C"
                    ),
                    "total_debitos_centavos": sum(
                        x["valor_centavos"] for x in r_rs["movimentos"] if x["tipo_dc"] == "D"
                    ),
                    "categorias": sorted({x["categoria"] for x in r_rs["movimentos"]}),
                    "movimento_ids": sorted(x["movimento_id"] for x in r_rs["movimentos"]),
                    "doc_refs": sorted({x["doc_ref"] for x in r_rs["movimentos"] if x.get("doc_ref")}),
                },
                "meia_ponte": {
                    "qtd_movimentos": len(r_mp["movimentos"]),
                    "total_creditos_centavos": sum(
                        x["valor_centavos"] for x in r_mp["movimentos"] if x["tipo_dc"] == "C"
                    ),
                    "total_debitos_centavos": sum(
                        x["valor_centavos"] for x in r_mp["movimentos"] if x["tipo_dc"] == "D"
                    ),
                    "categorias": sorted({x["categoria"] for x in r_mp["movimentos"]}),
                    "movimento_ids": sorted(x["movimento_id"] for x in r_mp["movimentos"]),
                    "doc_refs": sorted({x["doc_ref"] for x in r_mp["movimentos"] if x.get("doc_ref")}),
                },
                "movimento_ids": mov_ids_cp,
                "doc_refs": doc_refs_cp,
            }
        )
        ev_comuns.extend(evs_cp)

    contrapartes_em_comum.sort(key=lambda item: _norm(item["contraparte"]))
    todas_evs = ev_diretos + ev_comuns
    mov_ids_all, doc_refs_all = _evidencias_resumo(todas_evs)
    return {
        "transferencias_diretas_rs_mp": {
            "qtd": len(pares_diretos),
            "pares": pares_diretos,
            "movimento_ids": dir_mov_ids,
            "doc_refs": dir_doc_refs,
        },
        "contrapartes_em_comum": contrapartes_em_comum,
        "qtd_contrapartes_em_comum": len(contrapartes_em_comum),
        "evidencias": todas_evs,
        "movimento_ids": mov_ids_all,
        "doc_refs": doc_refs_all,
    }


def _sinal_fornecedor_exterior(
    base: Mapping[str, Any],
    movs_classificados: Sequence[Mapping[str, Any]],
    conta_info: Mapping[int, Mapping[str, Any]],
    est_para_empresa: Mapping[int, int],
    pessoas_por_id: Mapping[int, Mapping[str, Any]],
) -> dict[str, Any]:
    mov_por_emp_doc: dict[tuple[int, str], Mapping[str, Any]] = {}
    for m in movs_classificados:
        emp_id = (conta_info.get(m["conta_bancaria_id"]) or {}).get("empresa_id")
        doc_ref = (m.get("doc_ref") or "").strip().upper()
        if emp_id is not None and doc_ref:
            mov_por_emp_doc[(emp_id, doc_ref)] = m

    por_empresa: dict[int, dict[str, dict[str, Any]]] = {
        EMPRESA_ROTA_SUL: {},
        EMPRESA_MEIA_PONTE: {},
    }

    for c in base.get("cambio", []):
        emp_id = est_para_empresa.get(c.get("estabelecimento_id"))
        pid = c.get("exportador_pessoa_id")
        if emp_id not in por_empresa or pid is None:
            continue
        p = pessoas_por_id.get(pid) or {}
        nome = p.get("nome_canonico") or f"pessoa:{pid}"
        chave = _norm(nome)
        doc_ref = (c.get("doc_ref") or c.get("contrato_numero") or "").strip()
        mov = mov_por_emp_doc.get((emp_id, doc_ref.upper())) if doc_ref else None
        reg = por_empresa[emp_id].setdefault(
            chave,
            {
                "fornecedor": nome,
                "pessoa_id": pid,
                "qtd_cambios": 0,
                "total_brl_centavos": 0,
                "cambio_ids": [],
                "movimento_ids": [],
                "doc_refs": [],
                "evidencias": [],
            },
        )
        reg["qtd_cambios"] += 1
        reg["total_brl_centavos"] += _int_centavos(c.get("valor_total_brl_centavos"))
        reg["cambio_ids"].append(c["id"])
        if mov is not None:
            reg["movimento_ids"].append(mov["id"])
        if doc_ref:
            reg["doc_refs"].append(doc_ref)
        reg["evidencias"].append(
            {
                "empresa_id": emp_id,
                "fornecedor": nome,
                "pessoa_id": pid,
                "cambio_id": c["id"],
                "movimento_id": mov["id"] if mov else None,
                "doc_ref": doc_ref or None,
                "data_contratacao": c.get("data_contratacao"),
                "valor_total_brl_centavos": _int_centavos(c.get("valor_total_brl_centavos")),
            }
        )

    def _resumir_empresa(mapa: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for chave in sorted(mapa):
            r = mapa[chave]
            out.append(
                {
                    "fornecedor": r["fornecedor"],
                    "pessoa_id": r["pessoa_id"],
                    "qtd_cambios": r["qtd_cambios"],
                    "total_brl_centavos": r["total_brl_centavos"],
                    "cambio_ids": sorted(r["cambio_ids"]),
                    "movimento_ids": sorted(set(r["movimento_ids"])),
                    "doc_refs": sorted(set(r["doc_refs"])),
                }
            )
        return out

    comuns_chaves = sorted(set(por_empresa[EMPRESA_ROTA_SUL]) & set(por_empresa[EMPRESA_MEIA_PONTE]))
    em_comum: list[dict[str, Any]] = []
    evidencias_comum: list[dict[str, Any]] = []
    for chave in comuns_chaves:
        r_rs = por_empresa[EMPRESA_ROTA_SUL][chave]
        r_mp = por_empresa[EMPRESA_MEIA_PONTE][chave]
        evs = r_rs["evidencias"] + r_mp["evidencias"]
        evidencias_comum.extend(evs)
        m_ids, d_refs = _evidencias_resumo(evs)
        em_comum.append(
            {
                "fornecedor": r_rs["fornecedor"],
                "pessoa_id": r_rs["pessoa_id"],
                "rota_sul_qtd_cambios": r_rs["qtd_cambios"],
                "rota_sul_total_brl_centavos": r_rs["total_brl_centavos"],
                "meia_ponte_qtd_cambios": r_mp["qtd_cambios"],
                "meia_ponte_total_brl_centavos": r_mp["total_brl_centavos"],
                "movimento_ids": m_ids,
                "doc_refs": d_refs,
            }
        )

    todas_evidencias = [
        ev
        for emp_id in (EMPRESA_ROTA_SUL, EMPRESA_MEIA_PONTE)
        for chave in sorted(por_empresa[emp_id])
        for ev in por_empresa[emp_id][chave]["evidencias"]
    ]
    mov_ids_all, doc_refs_all = _evidencias_resumo(todas_evidencias)
    mov_ids_comum, doc_refs_comum = _evidencias_resumo(evidencias_comum)
    return {
        "possui_fornecedor_exterior_em_comum": bool(em_comum),
        "qtd_em_comum": len(em_comum),
        "em_comum": em_comum,
        "por_empresa": {
            "rota_sul": _resumir_empresa(por_empresa[EMPRESA_ROTA_SUL]),
            "meia_ponte": _resumir_empresa(por_empresa[EMPRESA_MEIA_PONTE]),
        },
        "evidencias_em_comum": evidencias_comum,
        "evidencias": todas_evidencias,
        "movimento_ids_em_comum": mov_ids_comum,
        "doc_refs_em_comum": doc_refs_comum,
        "movimento_ids": mov_ids_all,
        "doc_refs": doc_refs_all,
    }


def _sinal_prolabore_socia_formal(
    base: Mapping[str, Any],
    movs_classificados: Sequence[Mapping[str, Any]],
    conta_info: Mapping[int, Mapping[str, Any]],
    pessoas_por_id: Mapping[int, Mapping[str, Any]],
) -> dict[str, Any]:
    recibo_por_est_doc: dict[tuple[int, str], Mapping[str, Any]] = {}
    for rec in base.get("recibo", []):
        est_id = rec.get("estabelecimento_id")
        doc_ref = (rec.get("doc_ref") or "").strip().upper()
        if est_id is not None and doc_ref:
            recibo_por_est_doc[(est_id, doc_ref)] = rec

    movs_prolabore = sorted(
        (
            m
            for m in movs_classificados
            if m.get("categoria") == "folha_prolabore"
            and _RE_PROLABORE.search(m.get("historico") or "")
        ),
        key=lambda m: (str(m.get("data_movimento") or ""), m["id"]),
    )

    evidencias: list[dict[str, Any]] = []
    por_mes: dict[str, dict[str, Any]] = {}
    beneficiarios: set[str] = set()
    valores: list[int] = []

    for m in movs_prolabore:
        cb = conta_info.get(m["conta_bancaria_id"]) or {}
        emp_id = cb.get("empresa_id")
        est_id = cb.get("estabelecimento_id")
        doc_ref = m.get("doc_ref")
        val = _int_centavos(m.get("valor_centavos"))
        mes = _mes_iso(m.get("data_movimento"))
        rec = recibo_por_est_doc.get((est_id, doc_ref.upper())) if (est_id is not None and doc_ref) else None
        benef = None
        if rec is not None and rec.get("beneficiario_pessoa_id") in pessoas_por_id:
            benef = pessoas_por_id[rec["beneficiario_pessoa_id"]].get("nome_canonico")
        if benef:
            beneficiarios.add(benef)
        valores.append(val)

        ev = {
            "movimento_id": m["id"],
            "doc_ref": doc_ref,
            "conta_bancaria_id": m["conta_bancaria_id"],
            "empresa_id": emp_id,
            "data_movimento": m.get("data_movimento"),
            "mes": mes,
            "valor_centavos": val,
            "historico": m.get("historico"),
            "beneficiario": benef,
            "recibo_id": rec["id"] if rec else None,
        }
        evidencias.append(ev)

        bm = por_mes.setdefault(
            mes,
            {"total_centavos": 0, "qtd": 0, "movimento_ids": [], "doc_refs": []},
        )
        bm["total_centavos"] += val
        bm["qtd"] += 1
        bm["movimento_ids"].append(m["id"])
        if doc_ref:
            bm["doc_refs"].append(doc_ref)

    valores_unicos = sorted(set(valores))
    mov_ids, doc_refs = _evidencias_resumo(evidencias)
    return {
        "beneficiarios": sorted(beneficiarios),
        "qtd_pagamentos": len(evidencias),
        "total_centavos": sum(valores),
        "valor_mensal_unico_centavos": valores_unicos[0] if len(valores_unicos) == 1 else None,
        "valores_distintos_centavos": valores_unicos,
        "por_mes": {
            mes: {
                "total_centavos": por_mes[mes]["total_centavos"],
                "qtd": por_mes[mes]["qtd"],
                "movimento_ids": sorted(set(por_mes[mes]["movimento_ids"])),
                "doc_refs": sorted(set(por_mes[mes]["doc_refs"])),
            }
            for mes in sorted(por_mes)
        },
        "evidencias": evidencias,
        "movimento_ids": mov_ids,
        "doc_refs": doc_refs,
    }


def montar_conciliacao(base: Mapping[str, Any]) -> dict[str, Any]:
    """Executa conciliacao bancaria (Rota Sul e Meia Ponte) e extrai sinais factuais do D4."""
    movs_classificados = classificar(base)
    pessoas_por_id = {p["id"]: p for p in base.get("pessoa", [])}
    conta_info = {c["id"]: c for c in base.get("conta_bancaria", [])}
    est_por_conta = {c["id"]: c.get("estabelecimento_id") for c in base.get("conta_bancaria", [])}
    est_para_empresa = {
        e["id"]: e["empresa_id"]
        for e in base.get("estabelecimento", [])
        if "id" in e and "empresa_id" in e
    }
    for c in base.get("conta_bancaria", []):
        if c.get("estabelecimento_id") is not None and c.get("empresa_id") is not None:
            est_para_empresa.setdefault(c["estabelecimento_id"], c["empresa_id"])

    comp_pessoa_por_doc: dict[tuple[int, str], int] = {}
    for comp in base.get("comprovante", []):
        est_id = comp.get("estabelecimento_id")
        doc_ref = comp.get("doc_ref")
        pid = comp.get("contraparte_pessoa_id")
        if est_id is not None and doc_ref and pid is not None:
            comp_pessoa_por_doc[(est_id, doc_ref)] = pid

    df_pessoas_por_doc: dict[tuple[int, str], list[int]] = defaultdict(list)
    for df in base.get("documento_fiscal", []):
        est_id = df.get("estabelecimento_id")
        doc_ref = df.get("doc_ref")
        if est_id is None or not doc_ref:
            continue
        emp_id = est_para_empresa.get(est_id)
        for col in ("emitente_pessoa_id", "destinatario_pessoa_id"):
            pid = df.get(col)
            if pid is None:
                continue
            # Evita incluir a propria empresa emissora/destinataria como contraparte externa.
            if any(e.get("id") == emp_id and e.get("pessoa_id") == pid for e in base.get("empresa", [])):
                continue
            df_pessoas_por_doc[(est_id, doc_ref)].append(pid)

    divergencias: list[dict[str, Any]] = []

    # 1. Rota Sul (contas 1 e 2) vs partidas contabeis das contas de banco correspondentes.
    rota_sul = _conciliar_rota_sul(base, movs_classificados, divergencias)

    # 2. Meia Ponte (conta 3): recebimentos x NF-e saida, tributos x guia, cambios x NF-e importacao.
    contas_mp_ids = {
        c["id"] for c in base.get("conta_bancaria", []) if c.get("empresa_id") == EMPRESA_MEIA_PONTE
    }
    ests_mp_ids = {est for est, emp in est_para_empresa.items() if emp == EMPRESA_MEIA_PONTE}
    movs_mp = [m for m in movs_classificados if m.get("conta_bancaria_id") in contas_mp_ids]

    nfes_saida_mp = [
        d
        for d in base.get("documento_fiscal", [])
        if d.get("estabelecimento_id") in ests_mp_ids and d.get("tipo_documento") == "NFe"
    ]
    nfes_imp_mp = [
        d
        for d in base.get("documento_fiscal", [])
        if d.get("estabelecimento_id") in ests_mp_ids
        and d.get("tipo_documento") == "NFe_entrada_importacao"
    ]
    guias_mp = [g for g in base.get("guia", []) if g.get("estabelecimento_id") in ests_mp_ids]
    cambios_mp = [c for c in base.get("cambio", []) if c.get("estabelecimento_id") in ests_mp_ids]

    itens_por_df: dict[int, int] = defaultdict(int)
    for item in base.get("documento_fiscal_item", []):
        df_id = item.get("documento_fiscal_id")
        if df_id is not None:
            itens_por_df[df_id] += _int_centavos(item.get("valor_total_centavos"))

    meia_ponte = {
        "recebimentos_vs_nfe_saida": _conciliar_mp_recebimentos_nfe(
            movs_mp, nfes_saida_mp, pessoas_por_id, comp_pessoa_por_doc, est_por_conta, divergencias
        ),
        "tributos_vs_guia": _conciliar_mp_tributos_guia(movs_mp, guias_mp, divergencias),
        "cambios_vs_nfe_importacao": _conciliar_mp_cambios_importacao(
            movs_mp, cambios_mp, nfes_imp_mp, itens_por_df, pessoas_por_id, divergencias
        ),
    }

    # 3. Sinais factuais da carta dos socios (sem conclusao juridica).
    sinais = {
        "aportes_e_retiradas_socios": _sinal_aportes_retiradas(
            movs_classificados, conta_info, comp_pessoa_por_doc, pessoas_por_id
        ),
        "vinculos_entre_empresas": _sinal_vinculos_entre_empresas(
            movs_classificados, conta_info, comp_pessoa_por_doc, df_pessoas_por_doc, pessoas_por_id
        ),
        "fornecedor_exterior_em_comum": _sinal_fornecedor_exterior(
            base, movs_classificados, conta_info, est_para_empresa, pessoas_por_id
        ),
        "prolabore_socia_formal": _sinal_prolabore_socia_formal(
            base, movs_classificados, conta_info, pessoas_por_id
        ),
    }

    divergencias.sort(key=lambda d: (d["empresa_id"], d["codigo"], str(d["evidencia"])))
    contagem_div = dict(sorted(Counter(d["codigo"] for d in divergencias).items()))
    return {
        "rota_sul": rota_sul,
        "meia_ponte": meia_ponte,
        "sinais_carta_socios": sinais,
        "divergencias": divergencias,
        "resumo_divergencias": {
            "total": len(divergencias),
            "por_codigo": contagem_div,
        },
    }


def carregar_conciliacao(d4_dir: Path | str | None = None) -> dict[str, Any]:
    """Carrega a base da caixa de areia (lab_d4_caixa) e executa montar_conciliacao."""
    return montar_conciliacao(carregar(d4_dir))
