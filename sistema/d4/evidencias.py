"""Matriz de evidências documentais do Dossiê 4.

Funções puras sobre o dicionário produzido por ``sistema.d4.base.carregar()`` e
os indicadores de ``sistema.d4.indicadores.montar_indicadores()``.
Dinheiro sempre em centavos inteiros (``int``).
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any, Mapping, Sequence

from sistema.d4.base import carregar
from sistema.d4.indicadores import (
    EMPRESA_MEIA_PONTE,
    EMPRESA_ROTA_SUL,
    SLUG_POR_EMPRESA,
    _classificar_b2b_b2c_doc,
    _eh_nfe_saida,
    _mes_iso,
    montar_indicadores,
)

CATEGORIAS_EVIDENCIA: tuple[str, ...] = (
    "nfe_saida_b2b",
    "nfe_saida_pf",
    "nfe_importacao",
    "nfe_compra_nacional",
    "cte",
    "cambio",
    "guia_icms",
    "das_pgdas",
    "extrato",
    "fatura_utilidade",
    "aluguel",
    "balancete",
)

MIN_EVIDENCIAS_TOTAL = 12
MIN_EVIDENCIAS_POR_EMPRESA = 4


def _strip_d4_prefix(caminho: str | None) -> str | None:
    if not caminho:
        return None
    norm = str(caminho).replace("\\", "/").lstrip("/")
    if norm.startswith("D4/"):
        norm = norm[3:]
    return norm or None


def _extrair_caminho_chave(chave: Any) -> str | None:
    if not isinstance(chave, str) or "extdoc:" not in chave:
        return None
    parte = chave.split("extdoc:", 1)[1]
    if ":" in parte:
        parte = parte.rsplit(":", 1)[0]
    return _strip_d4_prefix(parte)


def _fmt_brl(centavos: int) -> str:
    neg = centavos < 0
    val = abs(int(centavos))
    reais, cents = divmod(val, 100)
    reais_fmt = f"{reais:,}".replace(",", ".")
    sinal = "-" if neg else ""
    return f"{sinal}R$ {reais_fmt},{cents:02d}"


def _construir_indices_arquivos(base: Mapping[str, Any]) -> dict[str, Any]:
    arqs_d4: set[str] = {
        c
        for a in base.get("arquivos_d4", ())
        if (c := _strip_d4_prefix(a.get("caminho_relativo"))) is not None
    }
    bru_por_id: dict[int, str] = {}
    bru_lista: list[str] = []
    for b in base.get("bru_arquivo", ()):
        rel = _strip_d4_prefix(b.get("caminho_relativo"))
        if rel is None:
            continue
        if "id" in b:
            bru_por_id[b["id"]] = rel
        bru_lista.append(rel)

    ext_doc_por_ref: dict[str, list[str]] = defaultdict(list)
    for ed in base.get("ext_documento", ()):
        ref = ed.get("doc_ref")
        if not ref:
            continue
        rel = bru_por_id.get(ed.get("arquivo_id")) or _extrair_caminho_chave(ed.get("chave"))
        if rel and rel not in ext_doc_por_ref[str(ref)]:
            ext_doc_por_ref[str(ref)].append(rel)

    return {
        "arqs_d4": arqs_d4,
        "bru_por_id": bru_por_id,
        "bru_lista": bru_lista,
        "ext_doc_por_ref": ext_doc_por_ref,
    }


def _escolher_caminho_preferido(
    caminhos: Sequence[str],
    arqs_d4: set[str],
    dica_nome: str | None = None,
) -> str | None:
    if not caminhos:
        return None
    dica = (dica_nome or "").lower()

    def _chave_ord(c: str) -> tuple[int, int, str]:
        existe = 0 if c in arqs_d4 else 1
        bate_dica = 0 if (dica and dica in c.lower()) else 1
        return (existe, bate_dica, c)

    return min(caminhos, key=_chave_ord)


def _resolver_arquivo(
    indices: Mapping[str, Any],
    *,
    arquivo_id: int | None = None,
    chave: Any = None,
    doc_ref: Any = None,
    dica_nome: str | None = None,
) -> tuple[str | None, bool]:
    arqs_d4: set[str] = indices["arqs_d4"]
    bru_por_id: Mapping[int, str] = indices["bru_por_id"]

    if arquivo_id is not None and arquivo_id in bru_por_id:
        rel = bru_por_id[arquivo_id]
        return rel, rel in arqs_d4

    rel_chave = _extrair_caminho_chave(chave)
    if rel_chave:
        return rel_chave, rel_chave in arqs_d4

    if doc_ref:
        ref = str(doc_ref).strip()
        cands = list(indices["ext_doc_por_ref"].get(ref, ()))
        if not cands:
            token_a = f"_{ref}_"
            token_b = f"_{ref}."
            for rel in indices["bru_lista"]:
                if token_a in rel or token_b in rel:
                    cands.append(rel)
            if not cands:
                for rel in sorted(arqs_d4):
                    if token_a in rel or token_b in rel:
                        cands.append(rel)
        escolhido = _escolher_caminho_preferido(cands, arqs_d4, dica_nome=dica_nome)
        if escolhido:
            return escolhido, escolhido in arqs_d4

    return None, False


def _chave_indicador_valida(chave: str, indicadores: Mapping[str, Any]) -> str:
    if chave in indicadores:
        return chave
    return next(iter(indicadores.keys()), chave)


def _linha_evidencia(
    *,
    categoria: str,
    empresa: str,
    documento: str,
    arquivo: str | None,
    arquivo_existe: bool,
    competencia: str | None,
    valor_centavos: int,
    informacao_extraida: str,
    pergunta_parte_ii: str,
    indicador: str,
    indicadores: Mapping[str, Any],
    doc_ref: str | None = None,
) -> dict[str, Any]:
    return {
        "categoria": categoria,
        "empresa": empresa,
        "documento": documento,
        "arquivo": arquivo,
        "arquivo_existe": bool(arquivo_existe),
        "competencia": competencia or "",
        "valor_centavos": int(valor_centavos),
        "informacao_extraida": informacao_extraida,
        "pergunta_parte_ii": pergunta_parte_ii,
        "indicador": _chave_indicador_valida(indicador, indicadores),
        "doc_ref": doc_ref,
        "selecionada": False,
    }


def _empresa_por_caminho_ou_conta(caminho: str | None, conta_codigo: str | None) -> str:
    texto = f"{caminho or ''} {conta_codigo or ''}".lower()
    if "meiaponte" in texto or "meia_ponte" in texto or "goiania" in texto:
        return "meia_ponte"
    return "rota_sul"


def _coletar_candidatos(
    base: Mapping[str, Any],
    indicadores: Mapping[str, Any],
) -> list[dict[str, Any]]:
    indices = _construir_indices_arquivos(base)

    emp_pessoa = {
        e["id"]: e["pessoa_id"]
        for e in base.get("empresa", ())
        if "id" in e and e.get("pessoa_id") is not None
    }
    est_emp = {
        e["id"]: e["empresa_id"]
        for e in base.get("estabelecimento", ())
        if "id" in e and "empresa_id" in e
    }
    if not est_emp:
        est_emp = {3: EMPRESA_ROTA_SUL, 4: EMPRESA_ROTA_SUL, 5: EMPRESA_MEIA_PONTE}

    pessoas = {p["id"]: p for p in base.get("pessoa", ()) if "id" in p}
    ids_por_pessoa: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
    for pi in base.get("pessoa_identificador", ()):
        if "pessoa_id" in pi:
            ids_por_pessoa[pi["pessoa_id"]].append(pi)

    # Mapa de valores por (estabelecimento_id, doc_ref) a partir de comprovantes e movimentos
    cb_emp = {c["id"]: c["empresa_id"] for c in base.get("conta_bancaria", ()) if "id" in c and "empresa_id" in c}
    valor_por_emp_ref: dict[tuple[int, str], int] = {}
    for comp in base.get("comprovante", ()):
        emp_id = est_emp.get(comp.get("estabelecimento_id"))
        ref = comp.get("doc_ref")
        val = int(comp.get("valor_centavos") or 0)
        if emp_id and ref and val > 0:
            valor_por_emp_ref[(emp_id, str(ref))] = max(valor_por_emp_ref.get((emp_id, str(ref)), 0), val)
    for mov in base.get("movimento_bancario", ()):
        emp_id = cb_emp.get(mov.get("conta_bancaria_id"))
        ref = mov.get("doc_ref")
        val = int(mov.get("valor_centavos") or 0)
        if emp_id and ref and val > 0:
            valor_por_emp_ref[(emp_id, str(ref))] = max(valor_por_emp_ref.get((emp_id, str(ref)), 0), val)

    candidatos: list[dict[str, Any]] = []

    # 1. Documentos fiscais (NF-e B2B, NF-e PF, NF-e importação, NF-e compra nacional, CT-e, faturas)
    for doc in base.get("documento_fiscal", ()):
        emp_id = est_emp.get(doc.get("estabelecimento_id"))
        slug = SLUG_POR_EMPRESA.get(emp_id)
        if not slug:
            continue
        tipo = str(doc.get("tipo_documento") or "")
        numero = str(doc.get("numero") or doc.get("doc_ref") or doc.get("id") or "")
        valor = int(doc.get("valor_total_centavos") or 0)
        comp = _mes_iso(doc.get("data_emissao"))
        doc_ref = doc.get("doc_ref")
        dest_nome = pessoas.get(doc.get("destinatario_pessoa_id"), {}).get("nome_canonico")
        emit_nome = pessoas.get(doc.get("emitente_pessoa_id"), {}).get("nome_canonico")
        uf_dest = doc.get("uf_destino")

        if _eh_nfe_saida(doc, emp_id, emp_pessoa):
            perfil = _classificar_b2b_b2c_doc(doc, pessoas, ids_por_pessoa)
            if perfil == "B2B":
                arq, existe = _resolver_arquivo(indices, chave=doc.get("chave"), doc_ref=doc_ref, dica_nome="nfe")
                info = (
                    f"NF-e saída B2B nº {numero} para {dest_nome or 'PJ'}"
                    + (f" ({uf_dest})" if uf_dest else "")
                    + f", valor {_fmt_brl(valor)}"
                )
                candidatos.append(
                    _linha_evidencia(
                        categoria="nfe_saida_b2b",
                        empresa=slug,
                        documento=f"NF-e {numero}",
                        arquivo=arq,
                        arquivo_existe=existe,
                        competencia=comp,
                        valor_centavos=valor,
                        informacao_extraida=info,
                        pergunta_parte_ii="1, 4, 5, 7",
                        indicador="b2b_b2c",
                        indicadores=indicadores,
                        doc_ref=doc_ref,
                    )
                )
            elif perfil == "B2C":
                arq, existe = _resolver_arquivo(indices, chave=doc.get("chave"), doc_ref=doc_ref, dica_nome="nfe")
                info = (
                    f"NF-e saída a pessoa física nº {numero} para {dest_nome or 'PF'}"
                    + (f" ({uf_dest})" if uf_dest else "")
                    + f", valor {_fmt_brl(valor)}"
                )
                candidatos.append(
                    _linha_evidencia(
                        categoria="nfe_saida_pf",
                        empresa=slug,
                        documento=f"NF-e {numero}",
                        arquivo=arq,
                        arquivo_existe=existe,
                        competencia=comp,
                        valor_centavos=valor,
                        informacao_extraida=info,
                        pergunta_parte_ii="1, 4, 5, 6",
                        indicador="b2b_b2c",
                        indicadores=indicadores,
                        doc_ref=doc_ref,
                    )
                )
        elif tipo == "NFe_entrada_importacao":
            arq, existe = _resolver_arquivo(indices, chave=doc.get("chave"), doc_ref=doc_ref, dica_nome="nfe")
            info = f"NF-e entrada importação nº {numero} ({emit_nome or 'exterior'}), valor {_fmt_brl(valor)}"
            candidatos.append(
                _linha_evidencia(
                    categoria="nfe_importacao",
                    empresa=slug,
                    documento=f"NF-e Importação {numero}",
                    arquivo=arq,
                    arquivo_existe=existe,
                    competencia=comp,
                    valor_centavos=valor,
                    informacao_extraida=info,
                    pergunta_parte_ii="10, 13, 14",
                    indicador="aquisicoes",
                    indicadores=indicadores,
                    doc_ref=doc_ref,
                )
            )
        elif tipo == "NFe_compra":
            arq, existe = _resolver_arquivo(indices, chave=doc.get("chave"), doc_ref=doc_ref, dica_nome="nfe")
            info = f"NF-e compra nacional nº {numero} de {emit_nome or 'fornecedor nacional'}, valor {_fmt_brl(valor)}"
            candidatos.append(
                _linha_evidencia(
                    categoria="nfe_compra_nacional",
                    empresa=slug,
                    documento=f"NF-e Compra {numero}",
                    arquivo=arq,
                    arquivo_existe=existe,
                    competencia=comp,
                    valor_centavos=valor,
                    informacao_extraida=info,
                    pergunta_parte_ii="10, 13, 14",
                    indicador="aquisicoes",
                    indicadores=indicadores,
                    doc_ref=doc_ref,
                )
            )
        elif tipo == "CTe":
            arq, existe = _resolver_arquivo(indices, chave=doc.get("chave"), doc_ref=doc_ref, dica_nome="cte")
            info = f"CT-e nº {numero} ({emit_nome or 'transportadora'}), frete {_fmt_brl(valor)}"
            candidatos.append(
                _linha_evidencia(
                    categoria="cte",
                    empresa=slug,
                    documento=f"CT-e {numero}",
                    arquivo=arq,
                    arquivo_existe=existe,
                    competencia=comp,
                    valor_centavos=valor,
                    informacao_extraida=info,
                    pergunta_parte_ii="15, 16",
                    indicador="despesas_creditaveis",
                    indicadores=indicadores,
                    doc_ref=doc_ref,
                )
            )
        elif tipo in ("Fatura_energia", "Fatura_telecom"):
            subtipo_label = "Energia" if tipo == "Fatura_energia" else "Telecom"
            dica = "energia" if tipo == "Fatura_energia" else "telecom"
            arq, existe = _resolver_arquivo(indices, chave=doc.get("chave"), doc_ref=doc_ref, dica_nome=dica)
            info = f"Fatura de {subtipo_label.lower()} ({emit_nome or 'concessionária'}), valor {_fmt_brl(valor)}"
            candidatos.append(
                _linha_evidencia(
                    categoria="fatura_utilidade",
                    empresa=slug,
                    documento=f"Fatura {subtipo_label} {numero}",
                    arquivo=arq,
                    arquivo_existe=existe,
                    competencia=comp,
                    valor_centavos=valor,
                    informacao_extraida=info,
                    pergunta_parte_ii="15",
                    indicador="despesas_creditaveis",
                    indicadores=indicadores,
                    doc_ref=doc_ref,
                )
            )

    # 2. Contratos de câmbio
    for camb in base.get("cambio", ()):
        emp_id = est_emp.get(camb.get("estabelecimento_id"))
        slug = SLUG_POR_EMPRESA.get(emp_id)
        if not slug:
            continue
        contrato = str(camb.get("contrato_numero") or camb.get("doc_ref") or camb.get("id") or "")
        valor = int(camb.get("valor_total_brl_centavos") or camb.get("principal_brl_centavos") or 0)
        comp = _mes_iso(camb.get("data_contratacao"))
        doc_ref = camb.get("doc_ref")
        moeda = camb.get("moeda_estrangeira") or "USD"
        exp_nome = pessoas.get(camb.get("exportador_pessoa_id"), {}).get("nome_canonico")
        arq, existe = _resolver_arquivo(indices, chave=camb.get("chave"), doc_ref=doc_ref, dica_nome="cambio")
        info = f"Contrato de câmbio {contrato} ({moeda}, {exp_nome or 'exportador'}), total {_fmt_brl(valor)}"
        candidatos.append(
            _linha_evidencia(
                categoria="cambio",
                empresa=slug,
                documento=f"Câmbio {contrato}",
                arquivo=arq,
                arquivo_existe=existe,
                competencia=comp,
                valor_centavos=valor,
                informacao_extraida=info,
                pergunta_parte_ii="10, 13, 14",
                indicador="aquisicoes",
                indicadores=indicadores,
                doc_ref=doc_ref,
            )
        )

    # 3. Guias (ICMS: DARE / GNRE; Simples: DAS)
    for guia in base.get("guia", ()):
        emp_id = est_emp.get(guia.get("estabelecimento_id"))
        slug = SLUG_POR_EMPRESA.get(emp_id)
        if not slug:
            continue
        tipo_guia = str(guia.get("tipo_guia") or "")
        tipo_up = tipo_guia.upper()
        valor = int(guia.get("valor_total_centavos") or guia.get("valor_principal_centavos") or 0)
        comp = _mes_iso(guia.get("competencia")) or _mes_iso(guia.get("data_vencimento"))
        doc_ref = guia.get("doc_ref")
        ref_label = str(doc_ref or guia.get("id") or "")
        if tipo_up.startswith("DARE") or tipo_up.startswith("GNRE"):
            arq, existe = _resolver_arquivo(indices, chave=guia.get("chave"), doc_ref=doc_ref, dica_nome=tipo_guia.lower())
            uf = guia.get("uf") or ""
            info = f"Guia de ICMS {tipo_guia}" + (f" ({uf})" if uf else "") + f", competência {comp or '-'}, valor {_fmt_brl(valor)}"
            candidatos.append(
                _linha_evidencia(
                    categoria="guia_icms",
                    empresa=slug,
                    documento=f"{tipo_guia} {ref_label}",
                    arquivo=arq,
                    arquivo_existe=existe,
                    competencia=comp,
                    valor_centavos=valor,
                    informacao_extraida=info,
                    pergunta_parte_ii="4, 13, 14",
                    indicador="interna_interestadual",
                    indicadores=indicadores,
                    doc_ref=doc_ref,
                )
            )
        elif tipo_up == "DAS":
            arq, existe = _resolver_arquivo(indices, chave=guia.get("chave"), doc_ref=doc_ref, dica_nome="das")
            info = f"Guia DAS Simples Nacional ({ref_label}), competência {comp or '-'}, valor {_fmt_brl(valor)}"
            candidatos.append(
                _linha_evidencia(
                    categoria="das_pgdas",
                    empresa=slug,
                    documento=f"DAS {ref_label}",
                    arquivo=arq,
                    arquivo_existe=existe,
                    competencia=comp,
                    valor_centavos=valor,
                    informacao_extraida=info,
                    pergunta_parte_ii="1, 2",
                    indicador="teto_simples",
                    indicadores=indicadores,
                    doc_ref=doc_ref,
                )
            )

    # 4. Apurações PGDAS-D
    for apur in base.get("apuracao", ()):
        slug = SLUG_POR_EMPRESA.get(apur.get("empresa_id"))
        if not slug:
            continue
        tipo_ap = str(apur.get("tipo_apuracao") or "PGDAS_D")
        comp = _mes_iso(apur.get("competencia"))
        rec = int(apur.get("receita_bruta_centavos") or 0)
        trib = int(apur.get("tributo_apurado_centavos") or 0)
        valor = trib if trib > 0 else rec
        doc_ref = apur.get("doc_ref")
        ref_label = str(doc_ref or comp or apur.get("id") or "")
        arq, existe = _resolver_arquivo(indices, chave=apur.get("chave"), doc_ref=doc_ref, dica_nome="pgdas")
        info = f"{tipo_ap} {comp or '-'}: receita declarada {_fmt_brl(rec)}, tributo apurado {_fmt_brl(trib)}"
        candidatos.append(
            _linha_evidencia(
                categoria="das_pgdas",
                empresa=slug,
                documento=f"PGDAS-D {ref_label}",
                arquivo=arq,
                arquivo_existe=existe,
                competencia=comp,
                valor_centavos=valor,
                informacao_extraida=info,
                pergunta_parte_ii="1, 2",
                indicador="teto_simples",
                indicadores=indicadores,
                doc_ref=doc_ref,
            )
        )

    # 5. Aluguel (recibos + boletos em ext_documento para empresas sem recibo)
    refs_aluguel_vistos: set[tuple[str, str]] = set()
    for rec in base.get("recibo", ()):
        if str(rec.get("subtipo") or "").lower() != "aluguel":
            continue
        emp_id = est_emp.get(rec.get("estabelecimento_id"))
        slug = SLUG_POR_EMPRESA.get(emp_id)
        if not slug:
            continue
        valor = int(rec.get("valor_centavos") or 0)
        comp = _mes_iso(rec.get("competencia")) or _mes_iso(rec.get("data_recibo"))
        doc_ref = rec.get("doc_ref")
        ref_label = str(doc_ref or rec.get("id") or "")
        if doc_ref:
            refs_aluguel_vistos.add((slug, str(doc_ref)))
        arq, existe = _resolver_arquivo(indices, chave=rec.get("chave"), doc_ref=doc_ref, dica_nome="aluguel")
        info = f"Recibo de aluguel ({ref_label}), competência {comp or '-'}, valor {_fmt_brl(valor)}"
        candidatos.append(
            _linha_evidencia(
                categoria="aluguel",
                empresa=slug,
                documento=f"Recibo Aluguel {ref_label}",
                arquivo=arq,
                arquivo_existe=existe,
                competencia=comp,
                valor_centavos=valor,
                informacao_extraida=info,
                pergunta_parte_ii="15",
                indicador="despesas_creditaveis",
                indicadores=indicadores,
                doc_ref=doc_ref,
            )
        )

    for ed in base.get("ext_documento", ()):
        modelo = str(ed.get("modelo") or "").lower()
        if "aluguel" not in modelo:
            continue
        prefixo = str(ed.get("estabelecimento_prefixo") or "").upper()
        emp_id = EMPRESA_MEIA_PONTE if prefixo == "G" else EMPRESA_ROTA_SUL
        slug = SLUG_POR_EMPRESA[emp_id]
        doc_ref = ed.get("doc_ref")
        if doc_ref and (slug, str(doc_ref)) in refs_aluguel_vistos:
            continue
        valor = int(ed.get("valor_total_centavos") or 0)
        if valor == 0 and doc_ref:
            valor = valor_por_emp_ref.get((emp_id, str(doc_ref)), 0)
        comp = _mes_iso(ed.get("data_emissao")) or _mes_iso(ed.get("data_referencia"))
        ref_label = str(doc_ref or ed.get("numero") or ed.get("id") or "")
        arq, existe = _resolver_arquivo(
            indices,
            arquivo_id=ed.get("arquivo_id"),
            chave=ed.get("chave"),
            doc_ref=doc_ref,
            dica_nome="aluguel",
        )
        info = f"{ed.get('modelo') or 'Aluguel'} ({ref_label}), competência {comp or '-'}, valor {_fmt_brl(valor)}"
        candidatos.append(
            _linha_evidencia(
                categoria="aluguel",
                empresa=slug,
                documento=f"Aluguel {ref_label}",
                arquivo=arq,
                arquivo_existe=existe,
                competencia=comp,
                valor_centavos=valor,
                informacao_extraida=info,
                pergunta_parte_ii="15",
                indicador="despesas_creditaveis",
                indicadores=indicadores,
                doc_ref=doc_ref,
            )
        )

    # 6. Extratos bancários (por arquivo em ext_extrato_linha)
    ext_por_arq: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
    for lin in base.get("ext_extrato_linha", ()):
        if "arquivo_id" in lin:
            ext_por_arq[lin["arquivo_id"]].append(lin)
    for aid, linhas in sorted(ext_por_arq.items()):
        arq, existe = _resolver_arquivo(indices, arquivo_id=aid)
        slug = _empresa_por_caminho_ou_conta(arq, linhas[0].get("conta_codigo"))
        creditos = sum(int(r.get("credito_centavos") or 0) for r in linhas)
        debitos = sum(int(r.get("debito_centavos") or 0) for r in linhas)
        meses = sorted({m for r in linhas if (m := _mes_iso(r.get("data_movimento")))})
        comp = f"{meses[0]}..{meses[-1]}" if len(meses) > 1 else (meses[0] if meses else "")
        nome_arq = Path(arq).name if arq else f"arquivo_{aid}"
        info = (
            f"Extrato bancário ({len(linhas)} lançamentos, {comp or '-'}): "
            f"créditos {_fmt_brl(creditos)}, débitos {_fmt_brl(debitos)}"
        )
        candidatos.append(
            _linha_evidencia(
                categoria="extrato",
                empresa=slug,
                documento=f"Extrato Bancário ({nome_arq})",
                arquivo=arq,
                arquivo_existe=existe,
                competencia=comp,
                valor_centavos=creditos,
                informacao_extraida=info,
                pergunta_parte_ii="1, 3, 6, 15",
                indicador="faturamento",
                indicadores=indicadores,
            )
        )

    # 7. Balancetes de verificação (por arquivo e período em ext_balancete_linha)
    bal_por_arq_per: dict[tuple[int, str], list[Mapping[str, Any]]] = defaultdict(list)
    for lin in base.get("ext_balancete_linha", ()):
        aid = lin.get("arquivo_id")
        per = _mes_iso(lin.get("periodo")) or str(lin.get("periodo") or "")
        if aid is not None and per:
            bal_por_arq_per[(aid, per)].append(lin)
    for (aid, per), linhas in sorted(bal_por_arq_per.items()):
        arq, existe = _resolver_arquivo(indices, arquivo_id=aid)
        slug = _empresa_por_caminho_ou_conta(arq, None)
        receita_mes = sum(
            int(r.get("credito_centavos") or 0) - int(r.get("debito_centavos") or 0)
            for r in linhas
            if str(r.get("conta_codigo") or "").startswith("4.1.01")
            or (
                "receita" in str(r.get("conta_nome") or "").lower()
                and not str(r.get("conta_nome") or "").lstrip().startswith("(")
            )
        )
        nome_arq = Path(arq).name if arq else f"arquivo_{aid}"
        info = f"Balancete de verificação {per} ({len(linhas)} contas): receita bruta do mês {_fmt_brl(receita_mes)}"
        candidatos.append(
            _linha_evidencia(
                categoria="balancete",
                empresa=slug,
                documento=f"Balancete {per} ({nome_arq})",
                arquivo=arq,
                arquivo_existe=existe,
                competencia=per,
                valor_centavos=receita_mes,
                informacao_extraida=info,
                pergunta_parte_ii="1, 2, 3, 17",
                indicador="faturamento",
                indicadores=indicadores,
            )
        )

    # Ordenação determinística: categoria na ordem canônica, arquivo existente, maior valor
    ordem_cat = {c: i for i, c in enumerate(CATEGORIAS_EVIDENCIA)}
    candidatos.sort(
        key=lambda r: (
            ordem_cat.get(r["categoria"], 999),
            0 if r["arquivo_existe"] else 1,
            -r["valor_centavos"],
            r["empresa"],
            r["competencia"],
            r["documento"],
            r["arquivo"] or "",
        )
    )
    return candidatos


def _selecionar_matriz(candidatos: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Seleciona >= 12 evidências e >= 4 por empresa, cobrindo todas as categorias disponíveis."""
    escolhidos_idx: list[int] = []
    usados: set[int] = set()

    def _chave_prioridade(idx: int) -> tuple[int, int, str, str]:
        c = candidatos[idx]
        return (0 if c["arquivo_existe"] else 1, -c["valor_centavos"], c["competencia"], c["documento"])

    def _marcar(idx: int) -> None:
        if idx not in usados:
            usados.add(idx)
            escolhidos_idx.append(idx)

    # Passo 1: maior valor de cada uma das 12 categorias
    for cat in CATEGORIAS_EVIDENCIA:
        idxs = [i for i, c in enumerate(candidatos) if c["categoria"] == cat]
        if idxs:
            _marcar(min(idxs, key=_chave_prioridade))

    # Passo 2: garantir mínimo por empresa (>= 4) priorizando categorias ainda não cobertas pela empresa
    for slug in ("rota_sul", "meia_ponte"):
        atuais = [i for i in escolhidos_idx if candidatos[i]["empresa"] == slug]
        if len(atuais) >= MIN_EVIDENCIAS_POR_EMPRESA:
            continue
        cats_emp = {candidatos[i]["categoria"] for i in atuais}
        restantes_emp = [i for i, c in enumerate(candidatos) if i not in usados and c["empresa"] == slug]
        restantes_emp.sort(
            key=lambda i: (
                0 if candidatos[i]["categoria"] not in cats_emp else 1,
                *_chave_prioridade(i),
            )
        )
        for i in restantes_emp:
            if len(atuais) >= MIN_EVIDENCIAS_POR_EMPRESA:
                break
            _marcar(i)
            atuais.append(i)
            cats_emp.add(candidatos[i]["categoria"])

    # Passo 3: garantir total >= 12 se houver candidatos suficientes
    if len(escolhidos_idx) < MIN_EVIDENCIAS_TOTAL:
        restantes = [i for i in range(len(candidatos)) if i not in usados]
        restantes.sort(key=_chave_prioridade)
        for i in restantes:
            if len(escolhidos_idx) >= MIN_EVIDENCIAS_TOTAL:
                break
            _marcar(i)

    selecionadas: list[dict[str, Any]] = []
    for i in escolhidos_idx:
        candidatos[i]["selecionada"] = True
        selecionadas.append(dict(candidatos[i]))
    return selecionadas


def montar_matriz_completa(
    base: Mapping[str, Any],
    indicadores: Mapping[str, Any],
) -> dict[str, Any]:
    """Monta a matriz selecionada e a lista completa de candidatos para revisão humana."""
    candidatos = _coletar_candidatos(base, indicadores)
    selecionadas = _selecionar_matriz(candidatos)

    por_empresa: dict[str, int] = defaultdict(int)
    for item in selecionadas:
        por_empresa[item["empresa"]] += 1

    categorias_cobertas = sorted({item["categoria"] for item in selecionadas})
    categorias_ausentes = [c for c in CATEGORIAS_EVIDENCIA if c not in categorias_cobertas]

    return {
        "selecionadas": selecionadas,
        "candidatos": candidatos,
        "resumo": {
            "total_selecionadas": len(selecionadas),
            "total_candidatos": len(candidatos),
            "por_empresa": dict(sorted(por_empresa.items())),
            "categorias_cobertas": categorias_cobertas,
            "categorias_ausentes": categorias_ausentes,
            "todos_arquivos_existem": all(item["arquivo_existe"] for item in selecionadas),
            "provisorio_ate": None if base.get("d4_evidencia_documental") else "PB-T08-1",
        },
    }


def montar_evidencias(
    base: Mapping[str, Any],
    indicadores: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Retorna a matriz selecionada de evidências documentais (>= 12; >= 4 por empresa)."""
    return montar_matriz_completa(base, indicadores)["selecionadas"]


def montar_candidatos(
    base: Mapping[str, Any],
    indicadores: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Retorna a lista completa de candidatos (com campo booleano ``selecionada``)."""
    return montar_matriz_completa(base, indicadores)["candidatos"]


def carregar_evidencias(d4_dir: Path | str | None = None) -> dict[str, Any]:
    """Carrega a base da caixa de areia (lab_d4_caixa) e monta a matriz completa de evidências."""
    base = carregar(d4_dir)
    indicadores = montar_indicadores(base)
    return montar_matriz_completa(base, indicadores)
