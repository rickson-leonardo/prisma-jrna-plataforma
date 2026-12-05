"""Extrator autônomo de adições de DI a partir dos PDFs de Extrato-DI (D3 · F5).

Lê os Extratos-DI via PyMuPDF, valida a soma das adições contra a linha TOTAIS
e gera SQL revisável para substituir as linhas de ``erp.di_adicao`` sem alterar
o pipeline antigo nem a tabela ``erp.di``.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re
from typing import Any

from sistema.config import ACERVO_DIR, DOCS_DIR

_CHAVES_VALOR: tuple[str, ...] = (
    "valor_aduaneiro_centavos",
    "ii_centavos",
    "ipi_centavos",
    "pis_imp_centavos",
    "cofins_imp_centavos",
)

_RE_NUMERO_DI = re.compile(r"^Nº\s+DA\s+DI(?:\s*\(FICT[ÍI]CIA\))?$", re.IGNORECASE)
_RE_PIS = re.compile(r"PIS-Imp\.\s*\((\d+(?:,\d+)?)%\)")
_RE_COFINS = re.compile(r"COFINS-Imp\.\s*\((\d+(?:,\d+)?)%\)")
_RE_SISCOMEX = re.compile(r"^Taxa\s+de\s+utiliza[cç][aã]o\s+do\s+Siscomex\b", re.IGNORECASE)
_RE_ADICAO = re.compile(r"^\d{3}$")
_RE_NCM = re.compile(r"^NCM\s+(\d{4}\.\d{2}\.\d{2})\s*[–—\-·]\s*(.+)$")
_RE_ALIQUOTAS = re.compile(r"^II\s+(\d+(?:,\d+)?)%\s*[·–—\-]\s*IPI\s+(\d+(?:,\d+)?)%$")
_RE_BRL = re.compile(r"^(?:R\$\s*)?(\d+(?:\.\d{3})*,\d{2})$")
_RE_PCT = re.compile(r"^(\d+(?:,\d+)?)%?$")

_GLOB_PDFS = "D4/Goiania_PDFs_individuais/*/Movimentacao/*_Extrato-DI.pdf"
_SAIDA_SQL = DOCS_DIR / "revisao_d3_sql" / "04_f5_reprocessar_dis.sql"


def _brl_centavos(texto: str) -> int:
    m = _RE_BRL.match(texto.strip())
    if not m:
        raise ValueError(f"Valor monetário brasileiro inválido: {texto!r}")
    norm = m.group(1).replace(".", "").replace(",", ".")
    return int((Decimal(norm) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _pct_micro(texto: str) -> int:
    m = _RE_PCT.match(texto.strip())
    if not m:
        raise ValueError(f"Percentual inválido: {texto!r}")
    norm = m.group(1).replace(",", ".")
    return int((Decimal(norm) * 10_000).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _fmt_brl(centavos: int) -> str:
    sinal = "-" if centavos < 0 else ""
    reais, cents = divmod(abs(centavos), 100)
    return f"{sinal}{reais:,}".replace(",", ".") + f",{cents:02d}"


def _fmt_pct(micro: int) -> str:
    return f"{micro / 10_000:.2f}%".replace(".", ",")


def _sql_str(valor: str) -> str:
    return "'" + valor.replace("'", "''") + "'"


def _sql_comentario(texto: str) -> str:
    return " ".join(texto.splitlines())


def ler_di_texto(texto: str) -> dict[str, Any]:
    """Extrai dados, adições e totais do texto de um Extrato-DI e valida somas.

    # ponytail: parser posicional acoplado ao layout didático dos Extratos-DI
    # (um valor por linha após 'ADIÇÕES E TRIBUTOS' até 'TOTAIS'); para layouts
    # oficiais do Siscomex, migrar para extração por coordenadas/blocos.
    """
    linhas = [ln.strip() for ln in texto.splitlines() if ln.strip()]

    numero_di = None
    for i, ln in enumerate(linhas[:-1]):
        if _RE_NUMERO_DI.match(ln):
            numero_di = linhas[i + 1]
            break
    if not numero_di:
        raise ValueError("Número da DI não encontrado no texto.")

    m_pis = _RE_PIS.search(texto)
    m_cofins = _RE_COFINS.search(texto)
    if not m_pis or not m_cofins:
        raise ValueError(f"DI {numero_di}: alíquotas de PIS-Imp./COFINS-Imp. não encontradas.")
    pis_micro = _pct_micro(m_pis.group(1))
    cofins_micro = _pct_micro(m_cofins.group(1))

    siscomex_centavos = None
    for i, ln in enumerate(linhas[:-1]):
        if _RE_SISCOMEX.match(ln):
            siscomex_centavos = _brl_centavos(linhas[i + 1])
            break
    if siscomex_centavos is None:
        raise ValueError(f"DI {numero_di}: taxa Siscomex não encontrada.")

    idx_adic = next((i for i, ln in enumerate(linhas) if ln.upper() == "ADIÇÕES E TRIBUTOS"), None)
    if idx_adic is None:
        raise ValueError(f"DI {numero_di}: seção 'ADIÇÕES E TRIBUTOS' não encontrada.")

    idx_totais = next(
        (i for i in range(idx_adic + 1, len(linhas)) if linhas[i].upper() == "TOTAIS"),
        None,
    )
    if idx_totais is None:
        raise ValueError(f"DI {numero_di}: linha 'TOTAIS' não encontrada.")

    adicoes: list[dict[str, Any]] = []
    i = idx_adic + 1
    while i < idx_totais:
        if not _RE_ADICAO.match(linhas[i]):
            i += 1
            continue
        numero_adicao = linhas[i]
        if i + 2 >= idx_totais:
            raise ValueError(f"DI {numero_di}: adição {numero_adicao} incompleta.")

        m_ncm = _RE_NCM.match(linhas[i + 1])
        if not m_ncm:
            raise ValueError(f"DI {numero_di}: NCM inválido na adição {numero_adicao}: {linhas[i + 1]!r}")
        ncm, desc_partes = m_ncm.group(1), [m_ncm.group(2).strip()]

        j = i + 2
        while j < idx_totais and not _RE_ALIQUOTAS.match(linhas[j]):
            desc_partes.append(linhas[j])
            j += 1
        if j >= idx_totais:
            raise ValueError(f"DI {numero_di}: alíquotas II/IPI não encontradas na adição {numero_adicao}.")
        m_aliq = _RE_ALIQUOTAS.match(linhas[j])
        assert m_aliq is not None

        if j + 5 >= idx_totais:
            raise ValueError(f"DI {numero_di}: valores incompletos na adição {numero_adicao}.")
        valores = {
            chave: _brl_centavos(linhas[j + 1 + k])
            for k, chave in enumerate(_CHAVES_VALOR)
        }
        adicoes.append({
            "numero_adicao": numero_adicao,
            "ncm": ncm,
            "descricao": " ".join(desc_partes),
            "ii_micro": _pct_micro(m_aliq.group(1)),
            "ipi_micro": _pct_micro(m_aliq.group(2)),
            **valores,
        })
        i = j + 6

    if not adicoes:
        raise ValueError(f"DI {numero_di}: nenhuma adição encontrada.")

    if idx_totais + len(_CHAVES_VALOR) >= len(linhas):
        raise ValueError(f"DI {numero_di}: linha TOTAIS incompleta.")
    totais = {
        chave: _brl_centavos(linhas[idx_totais + 1 + k])
        for k, chave in enumerate(_CHAVES_VALOR)
    }

    for chave in _CHAVES_VALOR:
        soma = sum(ad[chave] for ad in adicoes)
        if soma != totais[chave]:
            raise ValueError(
                f"DI {numero_di}: divergência em {chave} "
                f"(soma adições={soma}, total={totais[chave]})"
            )

    return {
        "numero_di": numero_di,
        "pis_micro": pis_micro,
        "cofins_micro": cofins_micro,
        "siscomex_centavos": siscomex_centavos,
        "adicoes": adicoes,
        "totais": totais,
    }


def ler_di_pdf(caminho: Path) -> dict[str, Any]:
    """Lê um PDF de Extrato-DI com PyMuPDF e devolve o dicionário validado."""
    import pymupdf

    with pymupdf.open(caminho) as doc:
        texto = "\n".join(pagina.get_text() for pagina in doc)
    dados = ler_di_texto(texto)
    dados["arquivo"] = caminho.name
    return dados


def gerar_sql(dis: list[dict[str, Any]]) -> str:
    """Gera SQL em transação única para reprocessar ``erp.di_adicao``."""
    fontes = [str(d.get("arquivo") or f"DI {d['numero_di']}") for d in dis]
    linhas: list[str] = [
        "-- D3 · F5 — Reprocessamento de erp.di_adicao a partir dos PDFs de Extrato-DI.",
        "-- Gerado por: python -m sistema.erp.extrair_di",
        "-- Arquivos-fonte: " + _sql_comentario(", ".join(fontes)),
        "-- Alíquotas (II, IPI, PIS-Imp., COFINS-Imp.) e taxa Siscomex registradas apenas em comentários.",
        "BEGIN;",
        "",
    ]

    for di in dis:
        numero_di = str(di["numero_di"])
        n_sql = _sql_str(numero_di)
        fonte = f" ({di['arquivo']})" if di.get("arquivo") else ""
        linhas.append(
            f"-- DI {_sql_comentario(numero_di)}{_sql_comentario(fonte)} | "
            f"PIS-Imp. {_fmt_pct(di['pis_micro'])} | "
            f"COFINS-Imp. {_fmt_pct(di['cofins_micro'])} | "
            f"Siscomex R$ {_fmt_brl(di['siscomex_centavos'])}"
        )
        linhas.append(
            f"DELETE FROM erp.di_adicao WHERE di_id = (SELECT id FROM erp.di WHERE numero_di = {n_sql});"
        )
        for ad in di["adicoes"]:
            n_ad = str(ad["numero_adicao"])
            chave = f"nrm:di_ad:pdf:{numero_di}:{n_ad}"
            linhas.append(
                f"-- Adição {_sql_comentario(n_ad)} | NCM {_sql_comentario(ad['ncm'])} "
                f"({_sql_comentario(ad['descricao'])}) | "
                f"II {_fmt_pct(ad['ii_micro'])} | IPI {_fmt_pct(ad['ipi_micro'])}"
            )
            linhas.append(
                "INSERT INTO erp.di_adicao "
                "(chave, di_id, numero_adicao, ncm, valor_aduaneiro_centavos, "
                "ii_centavos, ipi_centavos, pis_imp_centavos, cofins_imp_centavos)"
            )
            linhas.append(
                f"SELECT {_sql_str(chave)}, id, {_sql_str(n_ad)}, {_sql_str(ad['ncm'])}, "
                f"{ad['valor_aduaneiro_centavos']}, {ad['ii_centavos']}, {ad['ipi_centavos']}, "
                f"{ad['pis_imp_centavos']}, {ad['cofins_imp_centavos']}"
            )
            linhas.append("  FROM erp.di")
            linhas.append(f" WHERE numero_di = {n_sql};")
        linhas.append("")

    linhas.extend([
        "-- Conferência para revisão:",
        "SELECT d.numero_di,",
        "       a.numero_adicao,",
        "       a.ncm,",
        "       a.valor_aduaneiro_centavos,",
        "       a.ii_centavos,",
        "       a.ipi_centavos,",
        "       a.pis_imp_centavos,",
        "       a.cofins_imp_centavos",
        "  FROM erp.di_adicao a",
        "  JOIN erp.di d ON d.id = a.di_id",
        " ORDER BY d.numero_di, a.numero_adicao;",
        "",
        "COMMIT;",
        "",
    ])
    return "\n".join(linhas)


def _imprimir_resumo(dis: list[dict[str, Any]]) -> None:
    cab = (
        f"{'DI':<14} {'Ad':<3} {'NCM':<11} {'VA (R$)':>13} {'II (R$)':>11} "
        f"{'IPI (R$)':>11} {'PIS (R$)':>10} {'COFINS (R$)':>12} {'Siscomex':>9}"
    )
    print(cab)
    print("-" * len(cab))
    for di in dis:
        for idx, ad in enumerate(di["adicoes"]):
            sisc = _fmt_brl(di["siscomex_centavos"]) if idx == 0 else ""
            print(
                f"{di['numero_di']:<14} {ad['numero_adicao']:<3} {ad['ncm']:<11} "
                f"{_fmt_brl(ad['valor_aduaneiro_centavos']):>13} "
                f"{_fmt_brl(ad['ii_centavos']):>11} "
                f"{_fmt_brl(ad['ipi_centavos']):>11} "
                f"{_fmt_brl(ad['pis_imp_centavos']):>10} "
                f"{_fmt_brl(ad['cofins_imp_centavos']):>12} "
                f"{sisc:>9}"
            )


def main() -> Path:
    pdfs = sorted(ACERVO_DIR.glob(_GLOB_PDFS))
    if not pdfs:
        raise FileNotFoundError(f"Nenhum Extrato-DI encontrado em {ACERVO_DIR / _GLOB_PDFS}")

    dis = [ler_di_pdf(p) for p in pdfs]
    _imprimir_resumo(dis)

    sql = gerar_sql(dis)
    _SAIDA_SQL.parent.mkdir(parents=True, exist_ok=True)
    _SAIDA_SQL.write_text(sql, encoding="utf-8", newline="\n")
    print(f"\nSQL gravado em: {_SAIDA_SQL}")
    return _SAIDA_SQL


if __name__ == "__main__":
    main()
