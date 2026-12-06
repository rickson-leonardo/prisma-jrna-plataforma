"""Conferência contábil pura da Rota Sul (empresa 2) e registro de ausência na Meia Ponte (empresa 3)."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Mapping
import unicodedata

from sistema.d4.base import carregar

EMPRESA_ROTA_SUL = 2
EMPRESA_MEIA_PONTE = 3

SaldoTuple = tuple[int | None, int | None, int | None, int]


def _norm(texto: str | None) -> str:
    if not texto:
        return ""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return sem_acento.strip().lower()


def _mes_anterior(ym: str) -> str:
    ano, mes = int(ym[:4]), int(ym[5:7])
    if mes == 1:
        return f"{ano - 1:04d}-12"
    return f"{ano:04d}-{mes - 1:02d}"


def _eh_abertura(lanc: Mapping[str, Any]) -> bool:
    return _norm(lanc.get("tag_ref")) == "abertura"


def _eh_encerramento(lanc: Mapping[str, Any]) -> bool:
    tag = _norm(lanc.get("tag_ref"))
    return "apura" in tag or "encerr" in tag


def _periodo_base_ym(periodo: str | None) -> str | None:
    if not periodo or len(periodo) < 7 or periodo[4] != "-":
        return None
    ano, mes = periodo[:4], periodo[5:7]
    if ano.isdigit() and mes.isdigit():
        return f"{ano}-{mes}"
    return None


def _saldo_dict(valores: SaldoTuple | None) -> dict[str, int | None]:
    if valores is None:
        return {
            "saldo_anterior_centavos": None,
            "debito_centavos": None,
            "credito_centavos": None,
            "saldo_atual_centavos": None,
        }
    return {
        "saldo_anterior_centavos": valores[0],
        "debito_centavos": valores[1],
        "credito_centavos": valores[2],
        "saldo_atual_centavos": valores[3],
    }


def _diff_saldos(a: SaldoTuple | None, b: SaldoTuple | None) -> dict[str, int | None]:
    chaves = ("saldo_anterior_centavos", "debito_centavos", "credito_centavos", "saldo_atual_centavos")
    out: dict[str, int | None] = {}
    for i, chave in enumerate(chaves):
        va = None if a is None else a[i]
        vb = None if b is None else b[i]
        out[chave] = (va - vb) if (va is not None and vb is not None) else None
    return out


def _conferir_partidas_dobradas(
    lancs_rs: list[Mapping[str, Any]],
    partidas_rs: list[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    soma_dc: dict[int, list[int]] = defaultdict(lambda: [0, 0, 0])  # [D, C, qtd]
    for p in partidas_rs:
        dc = p.get("dc")
        if dc not in ("D", "C"):
            raise ValueError(f"Natureza dc inválida na partida {p.get('id')}: {dc!r}")
        valor = p["valor_centavos"]
        if isinstance(valor, bool) or not isinstance(valor, int):
            raise TypeError(f"valor_centavos deve ser int na partida {p.get('id')}.")
        acc = soma_dc[p["lancamento_id"]]
        acc[0 if dc == "D" else 1] += valor
        acc[2] += 1

    desbalanceados: list[dict[str, Any]] = []
    for lanc in lancs_rs:
        d, c, qtd = soma_dc[lanc["id"]]
        if d != c or qtd == 0:
            desbalanceados.append(
                {
                    "lancamento_id": lanc["id"],
                    "chave": lanc.get("chave"),
                    "data_lancamento": lanc.get("data_lancamento"),
                    "numero_lancamento": lanc.get("numero_lancamento"),
                    "historico": lanc.get("historico"),
                    "debito_centavos": d,
                    "credito_centavos": c,
                    "diferenca_centavos": d - c,
                    "qtd_partidas": qtd,
                }
            )
    desbalanceados.sort(key=lambda item: (item["data_lancamento"] or "", item["lancamento_id"]))
    return desbalanceados


def _recalcular_razao(
    contas_rs: Mapping[int, Mapping[str, Any]],
    lancs_rs: list[Mapping[str, Any]],
    partidas_rs: list[Mapping[str, Any]],
    meses_extra: set[str],
) -> tuple[dict[tuple[int, str], SaldoTuple], set[str], str | None, list[str]]:
    lanc_por_id = {l["id"]: l for l in lancs_rs}
    abertura_ids = {l["id"] for l in lancs_rs if _eh_abertura(l)}
    encerramento_ids = {l["id"] for l in lancs_rs if _eh_encerramento(l)}

    periodo_abertura: str | None = None
    datas_abertura = [l["data_lancamento"] for l in lancs_rs if l["id"] in abertura_ids and l.get("data_lancamento")]
    if datas_abertura:
        periodo_abertura = _mes_anterior(min(datas_abertura)[:7])

    abertura_dc: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    mensal_antes: dict[tuple[int, str], list[int]] = defaultdict(lambda: [0, 0])
    mensal_pos: dict[tuple[int, str], list[int]] = defaultdict(lambda: [0, 0])
    meses_com_encerramento: set[str] = set()
    meses_movimento: set[str] = set(meses_extra)
    contas_ids: set[int] = set(contas_rs.keys())

    for l in lancs_rs:
        if l["id"] not in abertura_ids and l.get("data_lancamento"):
            ym = l["data_lancamento"][:7]
            meses_movimento.add(ym)
            if l["id"] in encerramento_ids:
                meses_com_encerramento.add(ym)

    if periodo_abertura is not None:
        meses_movimento.discard(periodo_abertura)

    for p in partidas_rs:
        lanc = lanc_por_id[p["lancamento_id"]]
        cid = p["conta_id"]
        contas_ids.add(cid)
        idx = 0 if p["dc"] == "D" else 1
        valor = p["valor_centavos"]
        if lanc["id"] in abertura_ids:
            abertura_dc[cid][idx] += valor
        else:
            ym = lanc["data_lancamento"][:7]
            mensal_pos[(cid, ym)][idx] += valor
            if lanc["id"] not in encerramento_ids:
                mensal_antes[(cid, ym)][idx] += valor

    meses_ordenados = sorted(meses_movimento)
    anos_ordenados = sorted({ym[:4] for ym in meses_ordenados})
    recalc: dict[tuple[int, str], SaldoTuple] = {}

    for cid in sorted(contas_ids):
        d0, c0 = abertura_dc[cid]
        saldo = d0 - c0
        if periodo_abertura is not None:
            recalc[(cid, periodo_abertura)] = (0, d0, c0, saldo)
        for ym in meses_ordenados:
            if ym in meses_com_encerramento:
                da, ca = mensal_antes[(cid, ym)]
                recalc[(cid, f"{ym}-antes")] = (saldo, da, ca, saldo + da - ca)
                dp, cp = mensal_pos[(cid, ym)]
                novo_saldo = saldo + dp - cp
                recalc[(cid, f"{ym}-pos")] = (saldo, dp, cp, novo_saldo)
                saldo = novo_saldo
            else:
                dm, cm = mensal_pos[(cid, ym)]
                novo_saldo = saldo + dm - cm
                recalc[(cid, ym)] = (saldo, dm, cm, novo_saldo)
                saldo = novo_saldo
        for ano in anos_ordenados:
            ultimo_ym = max(ym for ym in meses_ordenados if ym.startswith(ano))
            chave_ult = f"{ultimo_ym}-pos" if ultimo_ym in meses_com_encerramento else ultimo_ym
            recalc[(cid, ano)] = (None, None, None, recalc[(cid, chave_ult)][3])

    return recalc, meses_com_encerramento, periodo_abertura, meses_ordenados


def _conferir_razao_vs_saldo(
    contas_rs: Mapping[int, Mapping[str, Any]],
    saldos_rs: list[Mapping[str, Any]],
    recalc: Mapping[tuple[int, str], SaldoTuple],
) -> list[dict[str, Any]]:
    diferencas: list[dict[str, Any]] = []
    chaves_por_fonte: dict[str, set[tuple[int, str]]] = defaultdict(set)
    periodos_por_fonte: dict[str, set[str]] = defaultdict(set)

    for s in saldos_rs:
        fonte = s["fonte"]
        cid = s["conta_id"]
        periodo = s["periodo"]
        chaves_por_fonte[fonte].add((cid, periodo))
        periodos_por_fonte[fonte].add(periodo)

        cc = contas_rs.get(cid)
        codigo = cc["codigo"] if cc else None
        nome = cc["nome"] if cc else None
        rec = recalc.get((cid, periodo))
        val_saldo: SaldoTuple = (
            s.get("saldo_anterior_centavos"),
            s.get("debito_centavos"),
            s.get("credito_centavos"),
            s["saldo_atual_centavos"],
        )

        if rec is None:
            diferencas.append(
                {
                    "tipo": "periodo_sem_recalculo",
                    "fonte": fonte,
                    "periodo": periodo,
                    "conta_id": cid,
                    "conta_codigo": codigo,
                    "conta_nome": nome,
                    "recalculado": _saldo_dict(None),
                    "erp_saldo": _saldo_dict(val_saldo),
                    "diferenca": _diff_saldos(None, val_saldo),
                }
            )
            continue

        if rec != val_saldo:
            diferencas.append(
                {
                    "tipo": "diferenca_valor",
                    "fonte": fonte,
                    "periodo": periodo,
                    "conta_id": cid,
                    "conta_codigo": codigo,
                    "conta_nome": nome,
                    "recalculado": _saldo_dict(rec),
                    "erp_saldo": _saldo_dict(val_saldo),
                    "diferenca": _diff_saldos(rec, val_saldo),
                }
            )

    for fonte in sorted(periodos_por_fonte):
        periodos_cobertos = periodos_por_fonte[fonte]
        presentes = chaves_por_fonte[fonte]
        for (cid, periodo), rec in recalc.items():
            if periodo not in periodos_cobertos or (cid, periodo) in presentes:
                continue
            if any(v for v in rec if v is not None):
                cc = contas_rs.get(cid)
                diferencas.append(
                    {
                        "tipo": "ausente_em_saldo",
                        "fonte": fonte,
                        "periodo": periodo,
                        "conta_id": cid,
                        "conta_codigo": cc["codigo"] if cc else None,
                        "conta_nome": cc["nome"] if cc else None,
                        "recalculado": _saldo_dict(rec),
                        "erp_saldo": _saldo_dict(None),
                        "diferenca": _diff_saldos(rec, None),
                    }
                )

    diferencas.sort(key=lambda d: (d["fonte"], d["periodo"], d["conta_codigo"] or "", d["tipo"]))
    return diferencas


def _conferir_saldo_vs_balancete(
    contas_rs: Mapping[int, Mapping[str, Any]],
    ext_balancete: list[Mapping[str, Any]],
    arquivos_por_id: Mapping[int, str],
    recalc: Mapping[tuple[int, str], SaldoTuple],
    qtd_partidas_conta: Mapping[int, int],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    contas_por_codigo = {c["codigo"]: c for c in contas_rs.values()}
    codigos_balancete: set[str] = set()
    so_balancete_meta: dict[str, dict[str, Any]] = {}
    presentes_por_fonte: dict[str, set[tuple[str, str]]] = defaultdict(set)
    periodos_por_fonte: dict[str, set[str]] = defaultdict(set)
    arquivo_por_fonte: dict[str, str | None] = {}
    resultados: list[dict[str, Any]] = []
    contagem_tipos: Counter[str] = Counter()

    for linha in ext_balancete:
        cod = linha["conta_codigo"]
        periodo = linha["periodo"]
        fonte = linha.get("fonte") or "desconhecida"
        arquivo = arquivos_por_id.get(linha.get("arquivo_id"))
        codigos_balancete.add(cod)
        presentes_por_fonte[fonte].add((cod, periodo))
        periodos_por_fonte[fonte].add(periodo)
        if fonte not in arquivo_por_fonte and arquivo:
            arquivo_por_fonte[fonte] = arquivo

        cc = contas_por_codigo.get(cod)
        if cc is None:
            meta = so_balancete_meta.setdefault(
                cod,
                {"conta_nome": linha.get("conta_nome"), "fontes": set(), "periodos": set()},
            )
            meta["fontes"].add(fonte)
            meta["periodos"].add(periodo)
            continue

        val_ext: SaldoTuple = (
            linha.get("saldo_anterior_centavos"),
            linha.get("debito_centavos"),
            linha.get("credito_centavos"),
            linha["saldo_atual_centavos"],
        )
        rec = recalc.get((cc["id"], periodo))
        if rec is None:
            contagem_tipos["periodo_sem_recalculo"] += 1
            resultados.append(
                {
                    "tipo": "periodo_sem_recalculo",
                    "fonte": fonte,
                    "arquivo": arquivo,
                    "periodo": periodo,
                    "conta_id": cc["id"],
                    "conta_codigo": cod,
                    "conta_nome": cc["nome"],
                    "recalculado": _saldo_dict(None),
                    "balancete": _saldo_dict(val_ext),
                    "diferenca": _diff_saldos(None, val_ext),
                }
            )
        elif rec != val_ext:
            contagem_tipos["diferenca_valor"] += 1
            resultados.append(
                {
                    "tipo": "diferenca_valor",
                    "fonte": fonte,
                    "arquivo": arquivo,
                    "periodo": periodo,
                    "conta_id": cc["id"],
                    "conta_codigo": cod,
                    "conta_nome": cc["nome"],
                    "recalculado": _saldo_dict(rec),
                    "balancete": _saldo_dict(val_ext),
                    "diferenca": _diff_saldos(rec, val_ext),
                }
            )

    for cod in sorted(so_balancete_meta):
        meta = so_balancete_meta[cod]
        contagem_tipos["conta_so_no_balancete"] += 1
        resultados.append(
            {
                "tipo": "conta_so_no_balancete",
                "conta_codigo": cod,
                "conta_nome": meta["conta_nome"],
                "fontes": sorted(meta["fontes"]),
                "periodos": sorted(meta["periodos"]),
            }
        )

    for cod in sorted(set(contas_por_codigo) - codigos_balancete):
        cc = contas_por_codigo[cod]
        contagem_tipos["conta_so_no_banco"] += 1
        resultados.append(
            {
                "tipo": "conta_so_no_banco",
                "conta_id": cc["id"],
                "conta_codigo": cod,
                "conta_nome": cc["nome"],
                "qtd_partidas": qtd_partidas_conta.get(cc["id"], 0),
            }
        )

    for fonte in sorted(periodos_por_fonte):
        periodos_cobertos = periodos_por_fonte[fonte]
        presentes = presentes_por_fonte[fonte]
        for (cid, periodo), rec in recalc.items():
            cc = contas_rs.get(cid)
            if cc is None or periodo not in periodos_cobertos:
                continue
            cod = cc["codigo"]
            if (cod, periodo) in presentes or cod not in codigos_balancete:
                continue
            if any(v for v in rec if v is not None):
                contagem_tipos["ausente_no_balancete"] += 1
                resultados.append(
                    {
                        "tipo": "ausente_no_balancete",
                        "fonte": fonte,
                        "arquivo": arquivo_por_fonte.get(fonte),
                        "periodo": periodo,
                        "conta_id": cid,
                        "conta_codigo": cod,
                        "conta_nome": cc["nome"],
                        "recalculado": _saldo_dict(rec),
                        "balancete": _saldo_dict(None),
                        "diferenca": _diff_saldos(rec, None),
                    }
                )

    resultados.sort(
        key=lambda r: (
            r["tipo"],
            r.get("fonte") or "",
            r.get("periodo") or "",
            r["conta_codigo"],
        )
    )
    return resultados, dict(contagem_tipos)


def _identificar_contas_banco(contas_rs: Mapping[int, Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    contas_banco: list[Mapping[str, Any]] = []
    for c in contas_rs.values():
        nome_norm = _norm(c.get("nome"))
        codigo = c.get("codigo") or ""
        if "transito" in nome_norm:
            continue
        if codigo.startswith("1.1.02.") or "banco" in nome_norm:
            contas_banco.append(c)
    contas_banco.sort(key=lambda c: c["codigo"])
    return contas_banco


def _parear_bancos(
    contas_banco: list[Mapping[str, Any]],
    contas_bancarias_rs: list[Mapping[str, Any]],
) -> list[tuple[Mapping[str, Any], Mapping[str, Any]]]:
    bancos_ord = sorted(contas_bancarias_rs, key=lambda c: c["id"])
    disponiveis = list(contas_banco)
    pares: list[tuple[Mapping[str, Any], Mapping[str, Any]]] = []
    nao_pareados: list[Mapping[str, Any]] = []

    tokens_chave = ("matriz", "filial")
    for cb in bancos_ord:
        texto_cb = f"{_norm(cb.get('chave'))} {_norm(cb.get('descricao'))}"
        alvo = None
        for tok in tokens_chave:
            if tok in texto_cb:
                for cc in disponiveis:
                    if tok in _norm(cc.get("nome")):
                        alvo = cc
                        break
            if alvo is not None:
                break
        if alvo is not None:
            disponiveis.remove(alvo)
            pares.append((cb, alvo))
        else:
            nao_pareados.append(cb)

    for cb, cc in zip(nao_pareados, disponiveis):
        pares.append((cb, cc))

    pares.sort(key=lambda par: par[0]["id"])
    return pares


def _conferir_banco_vs_extrato(
    pares_banco: list[tuple[Mapping[str, Any], Mapping[str, Any]]],
    movs_rs: list[Mapping[str, Any]],
    recalc: Mapping[tuple[int, str], SaldoTuple],
    meses_com_encerramento: set[str],
    meses_lancamento: list[str],
) -> list[dict[str, Any]]:
    movs_por_cb_mes: dict[tuple[int, str], list[Mapping[str, Any]]] = defaultdict(list)
    meses_por_cb: dict[int, set[str]] = defaultdict(set)
    for m in movs_rs:
        ym = m["data_movimento"][:7]
        cb_id = m["conta_bancaria_id"]
        movs_por_cb_mes[(cb_id, ym)].append(m)
        meses_por_cb[cb_id].add(ym)

    linhas: list[dict[str, Any]] = []
    for cb, cc in pares_banco:
        cb_id = cb["id"]
        cc_id = cc["id"]
        meses = sorted(set(meses_lancamento) | meses_por_cb[cb_id])
        for ym in meses:
            periodo_contabil = f"{ym}-pos" if ym in meses_com_encerramento else ym
            rec = recalc.get((cc_id, periodo_contabil))
            saldo_contabil = rec[3] if rec is not None else None

            ms = movs_por_cb_mes.get((cb_id, ym), [])
            if ms:
                ultimo = max(ms, key=lambda m: (m["data_movimento"], m["id"]))
                saldo_extrato = ultimo["saldo_apos_centavos"]
                ultimo_id = ultimo["id"]
                ultimo_data = ultimo["data_movimento"]
            else:
                saldo_extrato = None
                ultimo_id = None
                ultimo_data = None

            if saldo_contabil is not None and saldo_extrato is not None:
                diff = saldo_contabil - saldo_extrato
                conciliado = diff == 0
            else:
                diff = None
                conciliado = False

            linhas.append(
                {
                    "conta_bancaria_id": cb_id,
                    "conta_bancaria_chave": cb.get("chave"),
                    "conta_contabil_id": cc_id,
                    "conta_contabil_codigo": cc["codigo"],
                    "conta_contabil_nome": cc["nome"],
                    "mes": ym,
                    "saldo_contabil_centavos": saldo_contabil,
                    "saldo_extrato_centavos": saldo_extrato,
                    "diferenca_centavos": diff,
                    "conciliado": conciliado,
                    "qtd_movimentos": len(ms),
                    "ultimo_movimento_id": ultimo_id,
                    "ultimo_movimento_data": ultimo_data,
                }
            )

    linhas.sort(key=lambda r: (r["conta_bancaria_id"], r["mes"]))
    return linhas


def montar_conferencia(base: Mapping[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Executa a conferência contábil pura sobre o dicionário retornado por base.carregar()."""
    todas_contas = list(base.get("conta_contabil", []))
    todos_lancs = list(base.get("lancamento", []))
    todas_partidas = list(base.get("partida", []))
    todos_saldos = list(base.get("saldo", []))
    todas_contas_bancarias = list(base.get("conta_bancaria", []))
    todos_movs = list(base.get("movimento_bancario", []))
    ext_balancete = list(base.get("ext_balancete_linha", []))
    arquivos_por_id = {a["id"]: a["nome"] for a in base.get("bru_arquivo", [])}

    contas_rs = {c["id"]: c for c in todas_contas if c.get("empresa_id") == EMPRESA_ROTA_SUL}
    lancs_rs = [l for l in todos_lancs if l.get("empresa_id") == EMPRESA_ROTA_SUL]
    lancs_rs_ids = {l["id"] for l in lancs_rs}
    todos_lancs_ids = {l["id"] for l in todos_lancs}
    partidas_rs = [p for p in todas_partidas if p["lancamento_id"] in lancs_rs_ids]
    partidas_orfas = [p for p in todas_partidas if p["lancamento_id"] not in todos_lancs_ids]

    saldos_rs = [s for s in todos_saldos if s.get("empresa_id") == EMPRESA_ROTA_SUL]
    contas_bancarias_rs = [c for c in todas_contas_bancarias if c.get("empresa_id") == EMPRESA_ROTA_SUL]
    cbs_rs_ids = {c["id"] for c in contas_bancarias_rs}
    movs_rs = [m for m in todos_movs if m["conta_bancaria_id"] in cbs_rs_ids]

    # Contagens da Meia Ponte (empresa 3) — sem inventar contabilidade.
    lancs_mp = [l for l in todos_lancs if l.get("empresa_id") == EMPRESA_MEIA_PONTE]
    lancs_mp_ids = {l["id"] for l in lancs_mp}
    partidas_mp = [p for p in todas_partidas if p["lancamento_id"] in lancs_mp_ids]
    contas_mp = [c for c in todas_contas if c.get("empresa_id") == EMPRESA_MEIA_PONTE]
    saldos_mp = [s for s in todos_saldos if s.get("empresa_id") == EMPRESA_MEIA_PONTE]

    # 1. Partidas dobradas (Rota Sul).
    partidas_desbalanceadas = _conferir_partidas_dobradas(lancs_rs, partidas_rs)

    # Recálculo do razão por conta x período a partir das partidas.
    meses_extra: set[str] = set()
    for s in saldos_rs:
        ym = _periodo_base_ym(s.get("periodo"))
        if ym:
            meses_extra.add(ym)
    for linha in ext_balancete:
        ym = _periodo_base_ym(linha.get("periodo"))
        if ym:
            meses_extra.add(ym)
    for m in movs_rs:
        if m.get("data_movimento"):
            meses_extra.add(m["data_movimento"][:7])

    recalc, meses_com_encerramento, _, meses_ordenados = _recalcular_razao(
        contas_rs, lancs_rs, partidas_rs, meses_extra
    )

    # 2. Razão recalculado vs erp.saldo por fonte.
    razao_vs_saldo = _conferir_razao_vs_saldo(contas_rs, saldos_rs, recalc)

    # 3. Saldo recalculado vs acervo.ext_balancete_linha.
    qtd_partidas_conta = Counter(p["conta_id"] for p in partidas_rs)
    saldo_vs_balancete, contagem_bal = _conferir_saldo_vs_balancete(
        contas_rs, ext_balancete, arquivos_por_id, recalc, qtd_partidas_conta
    )

    # 4. Saldo contábil das contas de banco vs último movimento do mês das contas bancárias 1 e 2.
    contas_banco = _identificar_contas_banco(contas_rs)
    pares_banco = _parear_bancos(contas_banco, contas_bancarias_rs)
    banco_contabil_vs_extrato = _conferir_banco_vs_extrato(
        pares_banco, movs_rs, recalc, meses_com_encerramento, meses_ordenados
    )

    # 5. Achados estruturados.
    achados: list[dict[str, Any]] = []

    if len(lancs_mp) == 0:
        achados.append(
            {
                "codigo": "meia_ponte_sem_contabilidade",
                "empresa_id": EMPRESA_MEIA_PONTE,
                "severidade": "critico",
                "titulo": "Meia Ponte sem lançamentos contábeis",
                "descricao": (
                    "A empresa 3 (Meia Ponte) possui 0 lançamentos contábeis na base; "
                    "nenhuma contabilidade foi inferida ou inventada."
                ),
                "detalhes": {
                    "empresa_id": EMPRESA_MEIA_PONTE,
                    "qtd_lancamentos": 0,
                    "qtd_partidas": len(partidas_mp),
                    "qtd_contas_contabeis": len(contas_mp),
                    "qtd_saldos": len(saldos_mp),
                },
            }
        )

    if partidas_orfas:
        achados.append(
            {
                "codigo": "partidas_orfas",
                "empresa_id": EMPRESA_ROTA_SUL,
                "severidade": "critico",
                "titulo": "Partidas sem lançamento correspondente",
                "descricao": f"Foram encontradas {len(partidas_orfas)} partidas órfãs.",
                "detalhes": {"qtd_partidas_orfas": len(partidas_orfas)},
            }
        )

    if partidas_desbalanceadas:
        achados.append(
            {
                "codigo": "partidas_desbalanceadas",
                "empresa_id": EMPRESA_ROTA_SUL,
                "severidade": "critico",
                "titulo": "Lançamentos com partidas dobradas desbalanceadas",
                "descricao": (
                    f"{len(partidas_desbalanceadas)} de {len(lancs_rs)} lançamentos da Rota Sul não fecham D = C."
                ),
                "detalhes": {
                    "qtd_lancamentos": len(lancs_rs),
                    "qtd_desbalanceados": len(partidas_desbalanceadas),
                },
            }
        )
    else:
        achados.append(
            {
                "codigo": "partidas_dobradas_ok",
                "empresa_id": EMPRESA_ROTA_SUL,
                "severidade": "info",
                "titulo": "Partidas dobradas fechadas na Rota Sul",
                "descricao": f"Todos os {len(lancs_rs)} lançamentos ({len(partidas_rs)} partidas) fecham D = C.",
                "detalhes": {
                    "qtd_lancamentos": len(lancs_rs),
                    "qtd_partidas": len(partidas_rs),
                    "qtd_desbalanceados": 0,
                },
            }
        )

    saldos_por_fonte = dict(sorted(Counter(s["fonte"] for s in saldos_rs).items()))
    if razao_vs_saldo:
        achados.append(
            {
                "codigo": "divergencia_razao_vs_saldo",
                "empresa_id": EMPRESA_ROTA_SUL,
                "severidade": "atencao",
                "titulo": "Divergências entre razão recalculado e erp.saldo",
                "descricao": f"Foram encontradas {len(razao_vs_saldo)} divergências contra erp.saldo.",
                "detalhes": {
                    "qtd_divergencias": len(razao_vs_saldo),
                    "por_fonte": dict(sorted(Counter(d["fonte"] for d in razao_vs_saldo).items())),
                },
            }
        )
    elif saldos_rs:
        achados.append(
            {
                "codigo": "razao_vs_saldo_ok",
                "empresa_id": EMPRESA_ROTA_SUL,
                "severidade": "info",
                "titulo": "Razão recalculado coincide com erp.saldo",
                "descricao": f"Todas as {len(saldos_rs)} linhas de erp.saldo coincidem com o razão recalculado.",
                "detalhes": {
                    "qtd_linhas_saldo": len(saldos_rs),
                    "por_fonte": saldos_por_fonte,
                },
            }
        )

    contas_so_banco = [r["conta_codigo"] for r in saldo_vs_balancete if r["tipo"] == "conta_so_no_banco"]
    contas_so_balancete = [r["conta_codigo"] for r in saldo_vs_balancete if r["tipo"] == "conta_so_no_balancete"]
    diffs_valor_bal = contagem_bal.get("diferenca_valor", 0) + contagem_bal.get("ausente_no_balancete", 0) + contagem_bal.get("periodo_sem_recalculo", 0)

    if contas_so_balancete or diffs_valor_bal:
        achados.append(
            {
                "codigo": "divergencia_saldo_vs_balancete",
                "empresa_id": EMPRESA_ROTA_SUL,
                "severidade": "atencao",
                "titulo": "Divergências entre saldo recalculado e balancete extraído",
                "descricao": (
                    f"{diffs_valor_bal} diferenças de valor/cobertura e "
                    f"{len(contas_so_balancete)} contas só no balancete."
                ),
                "detalhes": {
                    "contagem_por_tipo": contagem_bal,
                    "contas_so_no_balancete": contas_so_balancete,
                },
            }
        )
    elif ext_balancete:
        achados.append(
            {
                "codigo": "saldo_vs_balancete_ok",
                "empresa_id": EMPRESA_ROTA_SUL,
                "severidade": "info",
                "titulo": "Saldo recalculado coincide com balancete extraído",
                "descricao": (
                    f"Todas as {len(ext_balancete)} linhas de ext_balancete_linha coincidem com o razão recalculado."
                ),
                "detalhes": {
                    "qtd_linhas_balancete": len(ext_balancete),
                    "por_fonte": dict(sorted(Counter(l.get("fonte") or "desconhecida" for l in ext_balancete).items())),
                },
            }
        )

    if contas_so_banco:
        com_movimentacao = [
            r["conta_codigo"]
            for r in saldo_vs_balancete
            if r["tipo"] == "conta_so_no_banco" and r["qtd_partidas"] > 0
        ]
        sem_movimentacao = [
            r["conta_codigo"]
            for r in saldo_vs_balancete
            if r["tipo"] == "conta_so_no_banco" and r["qtd_partidas"] == 0
        ]
        achados.append(
            {
                "codigo": "contas_banco_sem_balancete",
                "empresa_id": EMPRESA_ROTA_SUL,
                "severidade": "atencao" if com_movimentacao else "info",
                "titulo": "Contas cadastradas no banco ausentes nos balancetes mensais",
                "descricao": (
                    f"{len(contas_so_banco)} contas de conta_contabil não aparecem em ext_balancete_linha."
                ),
                "detalhes": {
                    "contas": contas_so_banco,
                    "com_movimentacao": com_movimentacao,
                    "sem_movimentacao": sem_movimentacao,
                },
            }
        )

    divergencias_banco = [r for r in banco_contabil_vs_extrato if not r["conciliado"]]
    if divergencias_banco:
        achados.append(
            {
                "codigo": "divergencia_banco_contabil_vs_extrato",
                "empresa_id": EMPRESA_ROTA_SUL,
                "severidade": "atencao",
                "titulo": "Divergências entre saldo contábil de bancos e extrato",
                "descricao": (
                    f"{len(divergencias_banco)} de {len(banco_contabil_vs_extrato)} "
                    "comparações conta × mês apresentam diferença."
                ),
                "detalhes": {
                    "qtd_comparacoes": len(banco_contabil_vs_extrato),
                    "qtd_divergencias": len(divergencias_banco),
                },
            }
        )
    elif banco_contabil_vs_extrato:
        achados.append(
            {
                "codigo": "banco_contabil_vs_extrato_ok",
                "empresa_id": EMPRESA_ROTA_SUL,
                "severidade": "info",
                "titulo": "Saldos contábeis de bancos conciliados com extratos",
                "descricao": (
                    f"Todas as {len(banco_contabil_vs_extrato)} comparações mensais das contas bancárias "
                    "coincidem ao centavo com o extrato."
                ),
                "detalhes": {
                    "qtd_comparacoes": len(banco_contabil_vs_extrato),
                    "pares": [
                        {
                            "conta_bancaria_id": cb["id"],
                            "conta_contabil_codigo": cc["codigo"],
                        }
                        for cb, cc in pares_banco
                    ],
                },
            }
        )

    return {
        "partidas_desbalanceadas": partidas_desbalanceadas,
        "razao_vs_saldo": razao_vs_saldo,
        "saldo_vs_balancete": saldo_vs_balancete,
        "banco_contabil_vs_extrato": banco_contabil_vs_extrato,
        "achados": achados,
    }


def carregar_conferencia(d4_dir: Path | str | None = None) -> dict[str, list[dict[str, Any]]]:
    """Carrega a base da caixa de areia e executa a conferência contábil."""
    return montar_conferencia(carregar(d4_dir))
