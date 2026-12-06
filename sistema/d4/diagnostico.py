"""Diagnóstico puro de cobertura dos dados carregados da caixa de areia (Dossiê 4)."""

from __future__ import annotations

import re
from typing import Any, Mapping

from sistema.d4.base import EMPRESAS_D4

MESES_D4: tuple[str, ...] = (
    tuple(f"2025-{m:02d}" for m in range(1, 13))
    + tuple(f"2026-{m:02d}" for m in range(1, 9))
)

FONTES_COBERTURA: tuple[str, ...] = (
    "lancamentos",
    "movimentos_bancarios",
    "nfe_saida",
    "nfe_compra_importacao",
    "cte",
    "nfse",
    "faturas",
    "guias",
    "apuracoes",
)

ROTULOS_FONTES: dict[str, str] = {
    "lancamentos": "Lançamentos",
    "movimentos_bancarios": "Mov. Bancários",
    "nfe_saida": "NF-e Saída",
    "nfe_compra_importacao": "NF-e Compra/Imp.",
    "cte": "CT-e",
    "nfse": "NFS-e",
    "faturas": "Faturas",
    "guias": "Guias",
    "apuracoes": "Apurações",
}

TABELAS_ACERVO_EXT: tuple[tuple[str, str], ...] = (
    ("ext_extrato_linha", "Extrato"),
    ("ext_balancete_linha", "Balancete"),
    ("ext_diario_lancamento", "Diário"),
    ("ext_razao_linha", "Razão"),
    ("ext_estoque_linha", "Estoque"),
    ("ext_documento", "Documentos"),
)

PREFIXOS_ARQUIVOS: tuple[str, ...] = ("M", "F", "Goiania", "outros")

CITACOES_ENUNCIADO: tuple[dict[str, Any], ...] = (
    {
        "chave": "nfe_rota_sul",
        "citacao": "168 NF-e da Rota Sul",
        "citado": 168,
        "fonte": "Atividade D4 Doc 1, seção 4 (NF-e de saída: 168 da Rota Sul)",
    },
    {
        "chave": "nfe_meia_ponte_pj",
        "citacao": "167 NF-e da Meia Ponte para PJ",
        "citado": 167,
        "fonte": "Atividade D4 Doc 1, seção 4 (NF-e de saída: 167 da Meia Ponte para PJ)",
    },
    {
        "chave": "nfe_meia_ponte_pf",
        "citacao": "16 NF-e a pessoa física",
        "citado": 16,
        "fonte": "Atividade D4 Doc 1, seção 4 (Meia Ponte: 16 NF-e a pessoa física)",
    },
    {
        "chave": "cambios_rota_sul",
        "citacao": "13 câmbios da Rota Sul",
        "citado": 13,
        "fonte": "Atividade D4 Doc 1, seção 4 (Extratos: 13 câmbios da Rota Sul e 4 da Meia Ponte)",
    },
    {
        "chave": "cambios_meia_ponte",
        "citacao": "4 câmbios da Meia Ponte",
        "citado": 4,
        "fonte": "Atividade D4 Doc 1, seção 4 (Extratos: 13 câmbios da Rota Sul e 4 da Meia Ponte)",
    },
    {
        "chave": "nfe_capacetes_meia_ponte",
        "citacao": "8 NF-e de capacetes",
        "citado": 8,
        "fonte": "Atividade D4 Doc 1, seção 4 (8 NF-e de capacetes (Meia Ponte))",
    },
)

_RE_PREFIXO_M = re.compile(r"^M\d+(?:_|\.|$)")
_RE_PREFIXO_F = re.compile(r"^F\d+(?:_|\.|$)")
_RE_PREFIXO_G = re.compile(r"^(?:Goiania|G\d+(?:_|\.|$))")
_TIPOS_NFE_COMPRA = {"NFe_compra", "NFe_entrada_importacao", "NFe_importacao"}


def _mes_iso(valor: Any) -> str | None:
    if not isinstance(valor, str):
        return None
    s = valor.strip()
    if len(s) >= 7 and s[4] == "-" and s[:4].isdigit() and s[5:7].isdigit():
        return s[:7]
    if len(s) == 7 and s[2] == "/" and s[:2].isdigit() and s[3:].isdigit():
        return f"{s[3:]}-{s[:2]}"
    return None


def _classificar_documento(
    doc: Mapping[str, Any],
    emp_id: int,
    emp_pessoa: Mapping[int, int],
) -> str | None:
    tipo = doc.get("tipo_documento")
    if tipo == "NFe":
        pessoa_emp = emp_pessoa.get(emp_id)
        if (
            pessoa_emp is not None
            and doc.get("destinatario_pessoa_id") == pessoa_emp
            and doc.get("emitente_pessoa_id") != pessoa_emp
        ):
            return "nfe_compra_importacao"
        return "nfe_saida"
    if tipo in _TIPOS_NFE_COMPRA:
        return "nfe_compra_importacao"
    if tipo == "CTe":
        return "cte"
    if tipo == "NFSe":
        return "nfse"
    if isinstance(tipo, str) and tipo.startswith("Fatura"):
        return "faturas"
    return None


def _classificar_prefixo_arquivo(caminho_relativo: str) -> str:
    nome = caminho_relativo.rsplit("/", 1)[-1]
    if _RE_PREFIXO_M.match(nome):
        return "M"
    if _RE_PREFIXO_F.match(nome):
        return "F"
    if "Goiania" in caminho_relativo or _RE_PREFIXO_G.match(nome):
        return "Goiania"
    return "outros"


def _destinatario_tipo_pessoa(
    doc: Mapping[str, Any],
    pessoas: Mapping[int, Mapping[str, Any]],
) -> str | None:
    dest_id = doc.get("destinatario_pessoa_id")
    if dest_id is not None and dest_id in pessoas:
        tipo = pessoas[dest_id].get("tipo_pessoa")
        if tipo in ("PJ", "PF"):
            return tipo
    ind_ie = doc.get("ind_ie_destinatario")
    if ind_ie == 1:
        return "PJ"
    if ind_ie == 9:
        return "PF"
    return None


def _montar_cobertura(
    base: Mapping[str, Any],
    est_emp: Mapping[int, int],
    cb_emp: Mapping[int, int],
    emp_pessoa: Mapping[int, int],
) -> tuple[dict[int, dict[str, dict[str, int]]], dict[int, dict[str, int]]]:
    cobertura = {
        emp: {mes: {fonte: 0 for fonte in FONTES_COBERTURA} for mes in MESES_D4}
        for emp in EMPRESAS_D4
    }
    totais = {emp: {fonte: 0 for fonte in FONTES_COBERTURA} for emp in EMPRESAS_D4}

    def _somar(emp: int | None, mes: str | None, fonte: str | None) -> None:
        if emp in cobertura and mes in cobertura[emp] and fonte is not None:
            cobertura[emp][mes][fonte] += 1
            totais[emp][fonte] += 1

    for row in base.get("lancamento", ()):
        _somar(row.get("empresa_id"), _mes_iso(row.get("data_lancamento")), "lancamentos")

    for row in base.get("movimento_bancario", ()):
        _somar(
            cb_emp.get(row.get("conta_bancaria_id")),
            _mes_iso(row.get("data_movimento")),
            "movimentos_bancarios",
        )

    for row in base.get("documento_fiscal", ()):
        emp = est_emp.get(row.get("estabelecimento_id"))
        if emp is not None:
            _somar(
                emp,
                _mes_iso(row.get("data_emissao")),
                _classificar_documento(row, emp, emp_pessoa),
            )

    for row in base.get("guia", ()):
        mes = _mes_iso(row.get("data_vencimento")) or _mes_iso(row.get("competencia"))
        _somar(est_emp.get(row.get("estabelecimento_id")), mes, "guias")

    for row in base.get("apuracao", ()):
        _somar(row.get("empresa_id"), _mes_iso(row.get("competencia")), "apuracoes")

    return cobertura, totais


def _montar_lacunas(
    base: Mapping[str, Any],
    cobertura: Mapping[int, Mapping[str, Mapping[str, int]]],
    totais: Mapping[int, Mapping[str, int]],
) -> dict[str, Any]:
    meses_sem_extrato = {
        emp: [m for m in MESES_D4 if cobertura[emp][m]["movimentos_bancarios"] == 0]
        for emp in EMPRESAS_D4
    }
    meses_sem_lancamento = {
        emp: [m for m in MESES_D4 if cobertura[emp][m]["lancamentos"] == 0]
        for emp in EMPRESAS_D4
    }
    empresas_sem_nfe_saida = [
        emp for emp in EMPRESAS_D4 if totais[emp]["nfe_saida"] == 0
    ]

    contas_por_emp = {emp: 0 for emp in EMPRESAS_D4}
    for row in base.get("conta_contabil", ()):
        emp = row.get("empresa_id")
        if emp in contas_por_emp:
            contas_por_emp[emp] += 1
    saldos_por_emp = {emp: 0 for emp in EMPRESAS_D4}
    for row in base.get("saldo", ()):
        emp = row.get("empresa_id")
        if emp in saldos_por_emp:
            saldos_por_emp[emp] += 1
    empresas_sem_contabilidade = [
        emp
        for emp in EMPRESAS_D4
        if totais[emp]["lancamentos"] == 0
        and contas_por_emp[emp] == 0
        and saldos_por_emp[emp] == 0
    ]

    contas_com_saldo_inicial = {
        row.get("conta_bancaria_id")
        for row in base.get("movimento_bancario", ())
        if any(
            termo in (row.get("historico") or "").lower()
            for termo in ("saldo inicial", "saldo anterior")
        )
    }
    contas_sem_saldo_inicial = [
        {
            "id": cb.get("id"),
            "empresa_id": cb.get("empresa_id"),
            "banco_nome": cb.get("banco_nome"),
            "conta_numero": cb.get("conta_numero"),
        }
        for cb in base.get("conta_bancaria", ())
        if cb.get("empresa_id") in EMPRESAS_D4
        and cb.get("saldo_inicial_centavos") is None
        and cb.get("id") not in contas_com_saldo_inicial
    ]

    return {
        "meses_sem_extrato": meses_sem_extrato,
        "meses_sem_lancamento": meses_sem_lancamento,
        "empresas_sem_nfe_saida": empresas_sem_nfe_saida,
        "empresas_sem_contabilidade": empresas_sem_contabilidade,
        "contas_bancarias_sem_saldo_inicial": contas_sem_saldo_inicial,
    }


def _comparar_citacoes(
    base: Mapping[str, Any],
    est_emp: Mapping[int, int],
    emp_pessoa: Mapping[int, int],
) -> list[dict[str, Any]]:
    pessoas = {p["id"]: p for p in base.get("pessoa", ()) if "id" in p}
    itens_capacete_df = {
        it.get("documento_fiscal_id")
        for it in base.get("documento_fiscal_item", ())
        if "capacete" in (it.get("descricao") or "").lower()
    }

    nfe_rota_sul = 0
    nfe_meia_ponte_pj = 0
    nfe_meia_ponte_pf = 0
    capacetes_compra = 0
    capacetes_saida = 0

    for doc in base.get("documento_fiscal", ()):
        emp = est_emp.get(doc.get("estabelecimento_id"))
        if emp not in EMPRESAS_D4:
            continue
        classe = _classificar_documento(doc, emp, emp_pessoa)
        if emp == 2 and classe == "nfe_saida":
            nfe_rota_sul += 1
        elif emp == 3 and classe == "nfe_saida":
            tp = _destinatario_tipo_pessoa(doc, pessoas)
            if tp == "PJ":
                nfe_meia_ponte_pj += 1
            elif tp == "PF":
                nfe_meia_ponte_pf += 1

        tem_capacete = (
            doc.get("id") in itens_capacete_df
            or "capacete" in (doc.get("natureza_operacao") or "").lower()
        )
        if emp == 3 and tem_capacete:
            if classe == "nfe_compra_importacao":
                capacetes_compra += 1
            elif classe == "nfe_saida":
                capacetes_saida += 1

    cambios_rs_total = 0
    cambios_rs_2026 = 0
    cambios_mp_total = 0
    for c in base.get("cambio", ()):
        emp = est_emp.get(c.get("estabelecimento_id"))
        if emp == 2:
            cambios_rs_total += 1
            if str(c.get("data_contratacao") or "").startswith("2026-"):
                cambios_rs_2026 += 1
        elif emp == 3:
            cambios_mp_total += 1

    encontrados = {
        "nfe_rota_sul": (nfe_rota_sul, ""),
        "nfe_meia_ponte_pj": (nfe_meia_ponte_pj, ""),
        "nfe_meia_ponte_pf": (nfe_meia_ponte_pf, ""),
        "cambios_rota_sul": (
            cambios_rs_total,
            f"{cambios_rs_2026} em 2026; {cambios_rs_total - cambios_rs_2026} em 2025"
            if cambios_rs_total != cambios_rs_2026
            else "",
        ),
        "cambios_meia_ponte": (cambios_mp_total, ""),
        "nfe_capacetes_meia_ponte": (
            capacetes_compra,
            f"{capacetes_saida} NF-e de saída também citam capacetes"
            if capacetes_saida
            else "",
        ),
    }

    resultado: list[dict[str, Any]] = []
    for item in CITACOES_ENUNCIADO:
        encontrado, obs = encontrados[item["chave"]]
        resultado.append(
            {
                "chave": item["chave"],
                "citacao": item["citacao"],
                "fonte": item["fonte"],
                "citado": item["citado"],
                "encontrado": encontrado,
                "diferenca": encontrado - item["citado"],
                "observacao": obs,
            }
        )
    return resultado


def montar_diagnostico(base: Mapping[str, Any]) -> dict[str, Any]:
    """Monta diagnóstico completo de cobertura, lacunas, citações e acervo do D4."""
    est_emp = {
        e["id"]: e["empresa_id"]
        for e in base.get("estabelecimento", ())
        if "id" in e and "empresa_id" in e
    }
    cb_emp = {
        c["id"]: c["empresa_id"]
        for c in base.get("conta_bancaria", ())
        if "id" in c and "empresa_id" in c
    }
    emp_pessoa = {
        e["id"]: e["pessoa_id"]
        for e in base.get("empresa", ())
        if "id" in e and e.get("pessoa_id") is not None
    }
    empresas = {emp: f"Empresa {emp}" for emp in EMPRESAS_D4}
    for e in base.get("empresa", ()):
        if e.get("id") in empresas and e.get("nome_curto"):
            empresas[e["id"]] = e["nome_curto"]

    cobertura, totais = _montar_cobertura(base, est_emp, cb_emp, emp_pessoa)
    lacunas = _montar_lacunas(base, cobertura, totais)
    citacoes = _comparar_citacoes(base, est_emp, emp_pessoa)

    acervo_ext = {chave: len(base.get(chave, ())) for chave, _ in TABELAS_ACERVO_EXT}

    arquivos_prefixo = {p: 0 for p in PREFIXOS_ARQUIVOS}
    for arq in base.get("arquivos_d4", ()):
        caminho = arq.get("caminho_relativo") or ""
        arquivos_prefixo[_classificar_prefixo_arquivo(caminho)] += 1
    arquivos_prefixo["total"] = sum(arquivos_prefixo[p] for p in PREFIXOS_ARQUIVOS)

    return {
        "empresas": empresas,
        "meses": list(MESES_D4),
        "fontes": list(FONTES_COBERTURA),
        "cobertura": cobertura,
        "totais_cobertura": totais,
        "lacunas": lacunas,
        "citacoes_enunciado": citacoes,
        "acervo_ext": acervo_ext,
        "arquivos_por_prefixo": arquivos_prefixo,
    }


def renderizar_md(diag: Mapping[str, Any]) -> str:
    """Renderiza o diagnóstico retornado por montar_diagnostico em Markdown."""
    linhas: list[str] = ["# Diagnóstico de cobertura dos dados (Dossiê 4)", ""]

    empresas = diag["empresas"]
    meses = diag["meses"]
    fontes = diag["fontes"]
    cobertura = diag["cobertura"]
    totais = diag["totais_cobertura"]

    linhas.append("## 1. Cobertura por empresa, mês e fonte")
    linhas.append("")
    cab = "| Mês | " + " | ".join(ROTULOS_FONTES.get(f, f) for f in fontes) + " |"
    sep = "|---|" + "|".join("---:" for _ in fontes) + "|"
    for emp in EMPRESAS_D4:
        linhas.append(f"### Empresa {emp} — {empresas.get(emp, emp)}")
        linhas.append("")
        linhas.append(cab)
        linhas.append(sep)
        for mes in meses:
            vals = " | ".join(str(cobertura[emp][mes][f]) for f in fontes)
            linhas.append(f"| {mes} | {vals} |")
        vals_tot = " | ".join(f"**{totais[emp][f]}**" for f in fontes)
        linhas.append(f"| **Total** | {vals_tot} |")
        linhas.append("")

    lac = diag["lacunas"]
    linhas.append("## 2. Lacunas objetivas")
    linhas.append("")
    for emp in EMPRESAS_D4:
        nome = empresas.get(emp, emp)
        sem_ext = lac["meses_sem_extrato"][emp]
        sem_lanc = lac["meses_sem_lancamento"][emp]
        linhas.append(
            f"- **Meses sem extrato (Empresa {emp} — {nome}):** "
            + (", ".join(sem_ext) if sem_ext else "nenhum")
        )
        linhas.append(
            f"- **Meses sem lançamento (Empresa {emp} — {nome}):** "
            + (", ".join(sem_lanc) if sem_lanc else "nenhum")
        )
    sem_nfe = lac["empresas_sem_nfe_saida"]
    linhas.append(
        "- **Empresas sem NF-e de saída:** "
        + (", ".join(f"{e} ({empresas.get(e, e)})" for e in sem_nfe) if sem_nfe else "nenhuma")
    )
    sem_cont = lac["empresas_sem_contabilidade"]
    linhas.append(
        "- **Empresas sem contabilidade:** "
        + (", ".join(f"{e} ({empresas.get(e, e)})" for e in sem_cont) if sem_cont else "nenhuma")
    )
    sem_si = lac["contas_bancarias_sem_saldo_inicial"]
    if sem_si:
        desc_si = ", ".join(
            f"conta {c['id']} (emp {c['empresa_id']}, {c.get('banco_nome') or ''} {c.get('conta_numero') or ''})".strip()
            for c in sem_si
        )
    else:
        desc_si = "nenhuma"
    linhas.append(f"- **Contas bancárias sem saldo inicial:** {desc_si}")
    linhas.append("")

    linhas.append("## 3. Citações do enunciado × base")
    linhas.append("")
    linhas.append("| Citação | Fonte | Citado | Encontrado | Diferença | Observação |")
    linhas.append("|---|---|---:|---:|---:|---|")
    for c in diag["citacoes_enunciado"]:
        linhas.append(
            f"| {c['citacao']} | {c['fonte']} | {c['citado']} | "
            f"{c['encontrado']} | {c['diferenca']:+d} | {c['observacao'] or '—'} |"
        )
    linhas.append("")

    linhas.append("## 4. Acervo extraído (`acervo.ext_*`) e arquivos (`arquivos_d4`)")
    linhas.append("")
    linhas.append("| Tabela `acervo` | Linhas |")
    linhas.append("|---|---:|")
    for chave, rotulo in TABELAS_ACERVO_EXT:
        linhas.append(f"| `{chave}` ({rotulo}) | {diag['acervo_ext'].get(chave, 0)} |")
    linhas.append("")
    linhas.append("| Prefixo `arquivos_d4` | Arquivos |")
    linhas.append("|---|---:|")
    arq = diag["arquivos_por_prefixo"]
    for pref in PREFIXOS_ARQUIVOS:
        linhas.append(f"| `{pref}` | {arq.get(pref, 0)} |")
    linhas.append(f"| **Total** | **{arq.get('total', 0)}** |")
    linhas.append("")

    return "\n".join(linhas)
