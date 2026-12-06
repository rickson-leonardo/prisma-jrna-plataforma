"""Planilha aberta de Memória de Cálculo do Dossiê 4 (D4_Memoria_Calculo.xlsx).

Funções puras sobre o dicionário produzido por ``sistema.d4.base.carregar()``.
Estilo copiado de ``planilha_dossie2.py`` / ``planilha_dossie3.py`` sem importá-los.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
import io
from pathlib import Path
import re
from typing import Any, Mapping

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import column_index_from_string, get_column_letter

from sistema.d4.classificar_banco import classificar, resumo as resumo_banco_fn
from sistema.d4.conciliacao import montar_conciliacao
from sistema.d4.conferencia_contabil import montar_conferencia
from sistema.d4.evidencias import montar_matriz_completa
from sistema.d4.indicadores import (
    CITACOES_CARTA,
    FONTE_TETO_SIMPLES,
    TETO_SIMPLES,
    montar_indicadores,
)
from sistema.d4.motor_reforma import (
    ALIQUOTA_REGULAR,
    EMPRESAS,
    NOTA_PREMISSA_DIDATICA,
    OBSERVACAO_MODELO_A,
    PERCENTUAL_DAS,
    PREMISSAS_ENUNCIADO,
    ROTULO_PROJECAO_ANUAL,
    simular,
    simular_cenarios,
)

XLSX_D4_NOME = "D4_Memoria_Calculo.xlsx"

# Estilo copiado do padrão DMA-PRISMA-2026-v3 (planilha_dossie1/2/3), sem importá-los.
G800, G900, M500, L200 = "1F2937", "111827", "6B7280", "E5E7EB"
IN, FX, LK, TXT, OK, CR = "in", "fx", "lk", "txt", "ok", "cr"
COR_TIPO: dict[str, tuple[str, str | None]] = {
    IN: ("1D4ED8", "EFF6FF"),
    FX: (G900, None),
    LK: ("15803D", None),
    TXT: (G900, None),
    OK: ("166534", "F0FDF4"),
    CR: ("991B1B", "FEF2F2"),
}
NUM_FMT: dict[str, str] = {
    "brl": "#,##0.00",
    "pct": "0.00%",
    "int": "#,##0",
    "num": "#,##0.00",
    "txt": "@",
}

ROTULOS_PREMISSAS: tuple[tuple[str, str, str], ...] = (
    ("receita_bruta", "Receita bruta mensal", "brl"),
    ("vendas_b2b", "Vendas B2B mensal", "brl"),
    ("vendas_b2c", "Vendas B2C mensal", "brl"),
    ("importados", "Aquisições — Importados", "brl"),
    ("compras_nacionais", "Aquisições — Compras nacionais", "brl"),
    ("servicos_logisticos_aduaneiros", "Serviços logísticos e aduaneiros", "brl"),
    ("fretes_sobre_vendas", "Fretes sobre vendas", "brl"),
    ("outras_creditaveis", "Outras despesas creditáveis", "brl"),
    ("total_creditaveis", "Total de aquisições e despesas creditáveis", "brl"),
    ("pct_interestadual", "% vendas interestaduais", "pct"),
)

_NOME_EMPRESA = {
    "rota_sul": "Rota Sul",
    "meia_ponte": "Meia Ponte",
    "conjunto": "Conjunto",
    2: "Rota Sul",
    3: "Meia Ponte",
}


def _r(c: int | None) -> float | None:
    return None if c is None else round(int(c) / 100.0, 2)


def _pct_excel(valor_pct_100: Decimal | int | float | None) -> float | None:
    if valor_pct_100 is None:
        return None
    return float(Decimal(str(valor_pct_100)) / Decimal("100"))


def _fonte(nome: str = "Adwaita Sans", **kw: Any) -> Font:
    return Font(name=nome, size=kw.pop("size", 9), **kw)


def _sanitizar(val: Any, tipo: str) -> Any:
    if tipo != FX and isinstance(val, str) and val[:1] in ("=", "+", "-", "@"):
        return "'" + val
    return val


def _estilizar_cab_aba(ws: Any, titulo: str, subtitulo: str) -> int:
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = G800
    ws.cell(1, 1, titulo).font = _fonte(size=12, bold=True, color=G900)
    ws.cell(2, 1, subtitulo).font = _fonte(size=8.5, color=M500)
    ws.cell(
        3,
        1,
        "Legenda: azul = premissa de entrada | verde = dado apurado (T04–T08) | preto = fórmula dinâmica | valores em R$ (#,##0.00)",
    ).font = _fonte(size=8, color=M500, italic=True)
    return 5


def _cell(
    ws: Any,
    row: int,
    col: int,
    val: Any,
    tipo: str = FX,
    fmt: str = "brl",
    bold: bool = False,
) -> Any:
    c = ws.cell(row, col, _sanitizar(val, tipo))
    cor, fundo = COR_TIPO.get(tipo, COR_TIPO[FX])
    mono = fmt != "txt"
    c.font = _fonte("Adwaita Mono" if mono else "Adwaita Sans", color=cor, bold=bold)
    if fundo:
        c.fill = PatternFill("solid", fgColor=fundo)
    c.number_format = NUM_FMT.get(fmt, NUM_FMT["txt"])
    c.alignment = Alignment(
        horizontal="right" if mono else "left",
        vertical="center",
        wrap_text=not mono,
    )
    c.border = Border(
        bottom=Side(style="thin", color=L200),
        top=Side(style="thin", color=L200),
    )
    return c


def _hdr(ws: Any, row: int, cols: list[str], freezes: bool = True) -> None:
    for j, h in enumerate(cols, start=1):
        c = ws.cell(row, j, h)
        c.font = _fonte(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=G800)
        c.alignment = Alignment(
            horizontal="left" if j <= 2 else "right",
            vertical="center",
            wrap_text=True,
        )
    ws.row_dimensions[row].height = 24
    if freezes:
        ws.freeze_panes = ws.cell(row + 1, 1)
        ws.print_title_rows = f"{row}:{row}"


def _subtitulo_secao(ws: Any, row: int, texto: str) -> int:
    c = ws.cell(row, 1, texto)
    c.font = _fonte(size=10, bold=True, color=G800)
    return row + 1


def _ajustar_impressao(ws: Any, largs: dict[int, int]) -> None:
    for j, w in largs.items():
        ws.column_dimensions[get_column_letter(j)].width = max(w, 12)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.oddFooter.left.text = "PRISMA JRNA · Dossiê 4 (Rota Sul e Meia Ponte) · &F"
    ws.oddFooter.right.text = "Página &P de &N"


# =============================================================================
# ABA 1 — Premissas
# =============================================================================


def _montar_aba_premissas(
    wb: openpyxl.Workbook,
    premissas_apuradas: Mapping[str, Any],
) -> dict[str, Any]:
    ws = wb.active
    ws.title = "Premissas"
    r = _estilizar_cab_aba(
        ws,
        "PREMISSAS — ENUNCIADO × APURADO (MÉDIA MENSAL JAN–AGO/2026)",
        f"{PREMISSAS_ENUNCIADO['fonte']} · {premissas_apuradas.get('fonte') or 'Apuração T04'}",
    )
    _hdr(
        ws,
        r,
        [
            "Premissa / Rubrica",
            "Rota Sul — Enunciado",
            "Rota Sul — Apurado",
            "Rota Sul — Dif.",
            "Rota Sul — Dif. %",
            "Meia Ponte — Enunciado",
            "Meia Ponte — Apurado",
            "Meia Ponte — Dif.",
            "Meia Ponte — Dif. %",
            "Fonte",
        ],
    )
    r += 1

    refs: dict[str, Any] = {
        "enunciado": {"rota_sul": {}, "meia_ponte": {}},
        "apurado": {"rota_sul": {}, "meia_ponte": {}},
    }
    fonte_linhas = f"Enunciado: {PREMISSAS_ENUNCIADO['fonte']} | Apurado: {premissas_apuradas.get('fonte') or 'T04'}"

    for chave, rotulo, fmt in ROTULOS_PREMISSAS:
        eh_total = chave == "total_creditaveis"
        _cell(ws, r, 1, rotulo, TXT, "txt", bold=eh_total)
        for emp, col_en, col_ap, col_dif, col_pct in (
            ("rota_sul", 2, 3, 4, 5),
            ("meia_ponte", 6, 7, 8, 9),
        ):
            val_en = PREMISSAS_ENUNCIADO[emp][chave]
            val_ap = premissas_apuradas[emp][chave]
            v_en = _pct_excel(val_en) if fmt == "pct" else _r(val_en)
            v_ap = _pct_excel(val_ap) if fmt == "pct" else _r(val_ap)

            _cell(ws, r, col_en, v_en, IN, fmt, bold=eh_total)
            _cell(ws, r, col_ap, v_ap, LK, fmt, bold=eh_total)
            ltr_en = get_column_letter(col_en)
            ltr_ap = get_column_letter(col_ap)
            _cell(ws, r, col_dif, f"={ltr_ap}{r}-{ltr_en}{r}", FX, fmt, bold=eh_total)
            _cell(
                ws,
                r,
                col_pct,
                f"=IF({ltr_en}{r}=0,0,({ltr_ap}{r}-{ltr_en}{r})/{ltr_en}{r})",
                FX,
                "pct",
                bold=eh_total,
            )
            refs["enunciado"][emp][chave] = f"Premissas!{ltr_en}{r}"
            refs["apurado"][emp][chave] = f"Premissas!{ltr_ap}{r}"
        _cell(ws, r, 10, fonte_linhas, TXT, "txt")
        r += 1

    r += 1
    r = _subtitulo_secao(ws, r, "ALÍQUOTAS DIDÁTICAS E PARÂMETROS DA SIMULAÇÃO (MODELOS A E B)")
    _hdr(ws, r, ["Parâmetro", "Valor", "Nota / Observação"], freezes=False)
    r += 1

    r_aliq_reg = r
    _cell(ws, r, 1, "Alíquota regular IBS/CBS (Modelo B)", TXT, "txt", True)
    _cell(ws, r, 2, float(ALIQUOTA_REGULAR), IN, "pct", True)
    _cell(ws, r, 3, NOTA_PREMISSA_DIDATICA, TXT, "txt")
    r += 1

    r_pct_das = r
    _cell(ws, r, 1, "Percentual IBS/CBS no DAS (Modelo A)", TXT, "txt", True)
    _cell(ws, r, 2, float(PERCENTUAL_DAS), IN, "pct", True)
    _cell(ws, r, 3, NOTA_PREMISSA_DIDATICA, TXT, "txt")
    r += 1

    r_meses = r
    _cell(ws, r, 1, "Meses para projeção anual", TXT, "txt", True)
    _cell(ws, r, 2, 12, IN, "int", True)
    _cell(ws, r, 3, ROTULO_PROJECAO_ANUAL, TXT, "txt")

    refs["aliquota_regular"] = f"Premissas!$B${r_aliq_reg}"
    refs["percentual_das"] = f"Premissas!$B${r_pct_das}"
    refs["meses_ano"] = f"Premissas!$B${r_meses}"

    _ajustar_impressao(
        ws,
        {1: 42, 2: 18, 3: 18, 4: 16, 5: 14, 6: 18, 7: 18, 8: 16, 9: 14, 10: 46},
    )
    return refs


# =============================================================================
# ABA 2 — Simulacao_A_B (fórmulas Excel ligadas a Premissas + verificação Python)
# =============================================================================


def _escrever_bloco_simulacao(
    ws: Any,
    r: int,
    titulo: str,
    refs_cenario: Mapping[str, Mapping[str, str]],
    ref_aliq_reg: str,
    ref_pct_das: str,
    ref_meses: str,
) -> tuple[int, dict[str, dict[str, dict[str, str]]]]:
    """Escreve um cenário completo (mensal + anual) com fórmulas e devolve o mapa de células."""
    r = _subtitulo_secao(ws, r, titulo)
    _hdr(ws, r, ["Rubrica / Métrica", "Rota Sul", "Meia Ponte", "Conjunto", "Observação"], freezes=False)
    r += 1

    rs_ref = refs_cenario["rota_sul"]
    mp_ref = refs_cenario["meia_ponte"]

    mapa: dict[str, dict[str, dict[str, str]]] = {
        "mensal": {"rota_sul": {}, "meia_ponte": {}, "conjunto": {}},
        "anual": {"rota_sul": {}, "meia_ponte": {}, "conjunto": {}},
    }

    def _linha(
        rotulo: str,
        f_rs: str,
        f_mp: str,
        f_conj: str | None = None,
        *,
        fmt: str = "brl",
        bold: bool = False,
        obs: str = "",
        chave: str | None = None,
        periodo: str | None = None,
    ) -> int:
        nonlocal r
        _cell(ws, r, 1, rotulo, TXT, "txt", bold=bold)
        _cell(ws, r, 2, f_rs, FX, fmt, bold=bold)
        _cell(ws, r, 3, f_mp, FX, fmt, bold=bold)
        _cell(ws, r, 4, f_conj if f_conj is not None else f"=SUM(B{r}:C{r})", FX, fmt, bold=bold)
        _cell(ws, r, 5, obs, TXT, "txt")
        if chave and periodo:
            mapa[periodo]["rota_sul"][chave] = f"B{r}"
            mapa[periodo]["meia_ponte"][chave] = f"C{r}"
            mapa[periodo]["conjunto"][chave] = f"D{r}"
        r += 1
        return r - 1

    # Bases mensais ligadas diretamente a Premissas
    r_rec = _linha("Base — Receita bruta mensal (R$)", f"={rs_ref['receita_bruta']}", f"={mp_ref['receita_bruta']}", obs="Referência à aba Premissas")
    r_b2b = _linha("Base — Vendas B2B mensal (R$)", f"={rs_ref['vendas_b2b']}", f"={mp_ref['vendas_b2b']}", obs="Referência à aba Premissas")
    _linha("Base — Vendas B2C mensal (R$)", f"={rs_ref['vendas_b2c']}", f"={mp_ref['vendas_b2c']}", obs="Referência à aba Premissas")
    _linha("Base — Total creditáveis mensal (R$)", f"={rs_ref['total_creditaveis']}", f"={mp_ref['total_creditaveis']}", obs="Referência à aba Premissas")

    # Modelo A — Mensal
    r_a_das = _linha(
        "Modelo A (mensal) — IBS/CBS no DAS (R$)",
        f"=ROUND({rs_ref['receita_bruta']}*{ref_pct_das},2)",
        f"=ROUND({mp_ref['receita_bruta']}*{ref_pct_das},2)",
        bold=True,
        obs=NOTA_PREMISSA_DIDATICA,
        chave="modelo_a.ibs_cbs_no_das",
        periodo="mensal",
    )
    r_a_cb2b = _linha(
        "Modelo A (mensal) — Crédito clientes B2B (R$)",
        f"=ROUND({rs_ref['vendas_b2b']}*{ref_pct_das},2)",
        f"=ROUND({mp_ref['vendas_b2b']}*{ref_pct_das},2)",
        obs="Vendas B2B × percentual IBS/CBS no DAS",
        chave="modelo_a.credito_clientes_b2b",
        periodo="mensal",
    )
    r_a_cprop = _linha(
        "Modelo A (mensal) — Crédito próprio (R$)",
        "=0",
        "=0",
        obs=OBSERVACAO_MODELO_A,
        chave="modelo_a.credito_proprio",
        periodo="mensal",
    )

    # Modelo B — Mensal
    r_b_deb = _linha(
        "Modelo B (mensal) — Débito sobre receita bruta (R$)",
        f"=ROUND({rs_ref['receita_bruta']}*{ref_aliq_reg},2)",
        f"=ROUND({mp_ref['receita_bruta']}*{ref_aliq_reg},2)",
        obs=NOTA_PREMISSA_DIDATICA,
        chave="modelo_b.debito",
        periodo="mensal",
    )
    r_b_cred = _linha(
        "Modelo B (mensal) — Crédito sobre aquisições/despesas (R$)",
        f"=ROUND({rs_ref['total_creditaveis']}*{ref_aliq_reg},2)",
        f"=ROUND({mp_ref['total_creditaveis']}*{ref_aliq_reg},2)",
        obs="Total creditáveis × alíquota regular",
        chave="modelo_b.credito_aquisicoes",
        periodo="mensal",
    )
    r_b_liq = _linha(
        "Modelo B (mensal) — Recolhimento líquido IBS/CBS (R$)",
        f"=B{r_b_deb}-B{r_b_cred}",
        f"=C{r_b_deb}-C{r_b_cred}",
        bold=True,
        obs="Débito − crédito sobre aquisições",
        chave="modelo_b.liquido",
        periodo="mensal",
    )
    r_b_cb2b = _linha(
        "Modelo B (mensal) — Crédito clientes B2B (R$)",
        f"=ROUND({rs_ref['vendas_b2b']}*{ref_aliq_reg},2)",
        f"=ROUND({mp_ref['vendas_b2b']}*{ref_aliq_reg},2)",
        obs="Vendas B2B × alíquota regular",
        chave="modelo_b.credito_clientes_b2b",
        periodo="mensal",
    )

    # Comparação B vs A — Mensal
    r_dif_rec = _linha(
        "Comparação (mensal) — Diferença de recolhimento (B − A) (R$)",
        f"=B{r_b_liq}-B{r_a_das}",
        f"=C{r_b_liq}-C{r_a_das}",
        bold=True,
        obs="Negativo = economia de caixa no Modelo B",
        chave="comparacao.diferenca_recolhimento",
        periodo="mensal",
    )
    r_ganho = _linha(
        "Comparação (mensal) — Ganho de crédito clientes B2B (B − A) (R$)",
        f"=B{r_b_cb2b}-B{r_a_cb2b}",
        f"=C{r_b_cb2b}-C{r_a_cb2b}",
        bold=True,
        obs="Crédito adicional transferível a clientes PJ no Modelo B",
        chave="comparacao.ganho_credito_clientes",
        periodo="mensal",
    )
    r_part = _linha(
        "Comparação (mensal) — Participação B2B (%)",
        f"=IF({rs_ref['receita_bruta']}=0,0,{rs_ref['vendas_b2b']}/{rs_ref['receita_bruta']})",
        f"=IF({mp_ref['receita_bruta']}=0,0,{mp_ref['vendas_b2b']}/{mp_ref['receita_bruta']})",
        f"=IF(D{r_rec}=0,0,D{r_b2b}/D{r_rec})",
        fmt="pct",
        obs="Vendas B2B ÷ Receita bruta",
        chave="comparacao.participacao_b2b",
        periodo="mensal",
    )

    # Projeção Anual (= mensal × 12)
    anuais = (
        ("Anual — Modelo A: IBS/CBS no DAS (R$)", "modelo_a.ibs_cbs_no_das", r_a_das, True),
        ("Anual — Modelo A: Crédito clientes B2B (R$)", "modelo_a.credito_clientes_b2b", r_a_cb2b, False),
        ("Anual — Modelo A: Crédito próprio (R$)", "modelo_a.credito_proprio", r_a_cprop, False),
        ("Anual — Modelo B: Débito (R$)", "modelo_b.debito", r_b_deb, False),
        ("Anual — Modelo B: Crédito aquisições (R$)", "modelo_b.credito_aquisicoes", r_b_cred, False),
        ("Anual — Modelo B: Recolhimento líquido (R$)", "modelo_b.liquido", r_b_liq, True),
        ("Anual — Modelo B: Crédito clientes B2B (R$)", "modelo_b.credito_clientes_b2b", r_b_cb2b, False),
        ("Anual — Diferença de recolhimento (B − A) (R$)", "comparacao.diferenca_recolhimento", r_dif_rec, True),
        ("Anual — Ganho de crédito clientes B2B (B − A) (R$)", "comparacao.ganho_credito_clientes", r_ganho, True),
    )
    for rotulo, chave, r_m, eh_bold in anuais:
        _linha(
            rotulo,
            f"=B{r_m}*{ref_meses}",
            f"=C{r_m}*{ref_meses}",
            bold=eh_bold,
            obs=ROTULO_PROJECAO_ANUAL,
            chave=chave,
            periodo="anual",
        )
    _linha(
        "Anual — Participação B2B (%)",
        f"=B{r_part}",
        f"=C{r_part}",
        f"=D{r_part}",
        fmt="pct",
        obs=ROTULO_PROJECAO_ANUAL,
        chave="comparacao.participacao_b2b",
        periodo="anual",
    )

    return r + 1, mapa


def _montar_aba_simulacao(
    wb: openpyxl.Workbook,
    refs_prem: Mapping[str, Any],
) -> dict[str, Any]:
    ws = wb.create_sheet("Simulacao_A_B")
    r = _estilizar_cab_aba(
        ws,
        "SIMULAÇÃO — MODELO A (SIMPLES INTEGRAL) × MODELO B (SIMPLES HÍBRIDO)",
        f"Fórmulas dinâmicas ligadas à aba Premissas · {NOTA_PREMISSA_DIDATICA} · {ROTULO_PROJECAO_ANUAL}",
    )

    r, mapa_en = _escrever_bloco_simulacao(
        ws,
        r,
        "CENÁRIO (A) — PREMISSAS DO ENUNCIADO (SEÇÃO 4 DO DOC 1)",
        refs_prem["enunciado"],
        refs_prem["aliquota_regular"],
        refs_prem["percentual_das"],
        refs_prem["meses_ano"],
    )
    r, mapa_ap = _escrever_bloco_simulacao(
        ws,
        r,
        "CENÁRIO (B) — PREMISSAS APURADAS NA BASE (T04, JAN–AGO/2026)",
        refs_prem["apurado"],
        refs_prem["aliquota_regular"],
        refs_prem["percentual_das"],
        refs_prem["meses_ano"],
    )

    # Bloco comparativo Apurado - Enunciado (fórmulas entre os dois blocos acima)
    r = _subtitulo_secao(ws, r, "DIFERENÇA ENTRE CENÁRIOS (APURADO − ENUNCIADO)")
    _hdr(ws, r, ["Métrica", "Rota Sul", "Meia Ponte", "Conjunto", "Observação"], freezes=False)
    r += 1
    comparativos = (
        ("Mensal — Modelo A: IBS/CBS no DAS (R$)", "mensal", "modelo_a.ibs_cbs_no_das", "brl"),
        ("Mensal — Modelo B: Recolhimento líquido (R$)", "mensal", "modelo_b.liquido", "brl"),
        ("Mensal — Diferença de recolhimento (B − A) (R$)", "mensal", "comparacao.diferenca_recolhimento", "brl"),
        ("Mensal — Ganho de crédito clientes B2B (R$)", "mensal", "comparacao.ganho_credito_clientes", "brl"),
        ("Anual — Modelo A: IBS/CBS no DAS (R$)", "anual", "modelo_a.ibs_cbs_no_das", "brl"),
        ("Anual — Modelo B: Recolhimento líquido (R$)", "anual", "modelo_b.liquido", "brl"),
        ("Anual — Diferença de recolhimento (B − A) (R$)", "anual", "comparacao.diferenca_recolhimento", "brl"),
        ("Anual — Ganho de crédito clientes B2B (R$)", "anual", "comparacao.ganho_credito_clientes", "brl"),
    )
    for rotulo, per, chave, fmt in comparativos:
        _cell(ws, r, 1, rotulo, TXT, "txt", bold="Diferença" in rotulo)
        for col, ent in ((2, "rota_sul"), (3, "meia_ponte"), (4, "conjunto")):
            c_en = mapa_en[per][ent][chave]
            c_ap = mapa_ap[per][ent][chave]
            _cell(ws, r, col, f"={c_ap}-{c_en}", FX, fmt, bold="Diferença" in rotulo)
        _cell(ws, r, 5, "Cenário apurado − cenário enunciado", TXT, "txt")
        r += 1

    _ajustar_impressao(ws, {1: 54, 2: 18, 3: 18, 4: 18, 5: 44})
    return {"enunciado": mapa_en, "apurado": mapa_ap}


# =============================================================================
# AVALIADOR DE FÓRMULAS EM PYTHON + VALIDAÇÃO CONTRA motor_reforma.simular
# =============================================================================

_TOKEN_RE = re.compile(
    r"""
    (?P<WS>\s+)
    |(?P<NUM>\d+(?:\.\d+)?)
    |(?P<REF>(?:[A-Za-z_][A-Za-z0-9_]*!)?\$?[A-Z]+\$?\d+)
    |(?P<IDENT>[A-Za-z_][A-Za-z0-9_]*)
    |(?P<OP><=|>=|<>|[+\-*/(),:=<>])
    """,
    re.VERBOSE,
)


def _avaliar_celula_wb(
    wb: openpyxl.Workbook,
    aba: str,
    coord: str,
    cache: dict[tuple[str, str], Decimal],
    pilha: set[tuple[str, str]],
) -> Decimal:
    coord_limpa = coord.replace("$", "").upper()
    chave = (aba, coord_limpa)
    if chave in cache:
        return cache[chave]
    if chave in pilha:
        raise ValueError(f"Referência circular detectada em {aba}!{coord_limpa}")
    pilha.add(chave)
    try:
        raw = wb[aba][coord_limpa].value
        if raw is None:
            res = Decimal("0")
        elif isinstance(raw, (int, float, Decimal)) and not isinstance(raw, bool):
            res = Decimal(str(raw))
        elif isinstance(raw, str) and raw.startswith("="):
            res = _avaliar_expr_excel(raw[1:], wb, aba, cache, pilha)
        else:
            raise ValueError(f"Valor não numérico em {aba}!{coord_limpa}: {raw!r}")
        cache[chave] = res
        return res
    finally:
        pilha.remove(chave)


def _avaliar_expr_excel(
    expr: str,
    wb: openpyxl.Workbook,
    aba_atual: str,
    cache: dict[tuple[str, str], Decimal],
    pilha: set[tuple[str, str]],
) -> Decimal:
    tokens: list[tuple[str, str]] = []
    pos = 0
    while pos < len(expr):
        m = _TOKEN_RE.match(expr, pos)
        if not m:
            raise ValueError(f"Token inválido na fórmula '{expr}' na posição {pos}")
        pos = m.end()
        if m.lastgroup != "WS":
            tokens.append((m.lastgroup or "", m.group()))

    idx = 0

    def _peek() -> tuple[str, str] | None:
        return tokens[idx] if idx < len(tokens) else None

    def _consume(esperado: str | None = None) -> tuple[str, str]:
        nonlocal idx
        tok = _peek()
        if tok is None or (esperado is not None and tok[1] != esperado):
            raise ValueError(f"Esperado {esperado!r} em '{expr}', obtido {tok!r}")
        idx += 1
        return tok

    def _split_ref(ref_str: str) -> tuple[str, str]:
        if "!" in ref_str:
            s, c = ref_str.split("!", 1)
            return s, c.replace("$", "").upper()
        return aba_atual, ref_str.replace("$", "").upper()

    def _somar_faixa(ref_a: str, ref_b: str) -> Decimal:
        aba_a, c_a = _split_ref(ref_a)
        aba_b, c_b = _split_ref(ref_b)
        if aba_a != aba_b and "!" in ref_b:
            raise ValueError(f"Faixa entre abas distintas não suportada: {ref_a}:{ref_b}")
        m_a = re.fullmatch(r"([A-Z]+)(\d+)", c_a)
        m_b = re.fullmatch(r"([A-Z]+)(\d+)", c_b)
        if not m_a or not m_b:
            raise ValueError(f"Faixa inválida: {ref_a}:{ref_b}")
        col1, row1 = column_index_from_string(m_a.group(1)), int(m_a.group(2))
        col2, row2 = column_index_from_string(m_b.group(1)), int(m_b.group(2))
        total = Decimal("0")
        for rr in range(min(row1, row2), max(row1, row2) + 1):
            for cc in range(min(col1, col2), max(col1, col2) + 1):
                total += _avaliar_celula_wb(wb, aba_a, f"{get_column_letter(cc)}{rr}", cache, pilha)
        return total

    def _parse_comp() -> Decimal | bool:
        val = _parse_add()
        tok = _peek()
        if tok and tok[0] == "OP" and tok[1] in ("=", "<>", "<", "<=", ">", ">="):
            op = _consume()[1]
            rhs = _parse_add()
            if op == "=":
                return val == rhs
            if op == "<>":
                return val != rhs
            if op == "<":
                return val < rhs
            if op == "<=":
                return val <= rhs
            if op == ">":
                return val > rhs
            return val >= rhs
        return val

    def _parse_add() -> Decimal:
        val = _parse_mul()
        while (tok := _peek()) is not None and tok[1] in ("+", "-"):
            op = _consume()[1]
            rhs = _parse_mul()
            val = val + rhs if op == "+" else val - rhs
        return val

    def _parse_mul() -> Decimal:
        val = _parse_unary()
        while (tok := _peek()) is not None and tok[1] in ("*", "/"):
            op = _consume()[1]
            rhs = _parse_unary()
            val = val * rhs if op == "*" else val / rhs
        return val

    def _parse_unary() -> Decimal:
        tok = _peek()
        if tok and tok[1] in ("+", "-"):
            op = _consume()[1]
            sub = _parse_unary()
            return -sub if op == "-" else sub
        return _parse_atom()

    def _parse_atom() -> Decimal:
        tok = _peek()
        if tok is None:
            raise ValueError(f"Fim inesperado na fórmula '{expr}'")
        kind, text = tok
        if kind == "NUM":
            _consume()
            return Decimal(text)
        if kind == "OP" and text == "(":
            _consume("(")
            val = _parse_add()
            _consume(")")
            return val
        if kind == "REF":
            _consume()
            s, c = _split_ref(text)
            return _avaliar_celula_wb(wb, s, c, cache, pilha)
        if kind == "IDENT":
            fn = _consume()[1].upper()
            _consume("(")
            if fn == "SUM":
                total = Decimal("0")
                while True:
                    t0 = _peek()
                    if t0 and t0[0] == "REF" and idx + 1 < len(tokens) and tokens[idx + 1][1] == ":":
                        r1 = _consume()[1]
                        _consume(":")
                        r2 = _consume()[1]
                        total += _somar_faixa(r1, r2)
                    else:
                        total += _parse_add()
                    if _peek() and _peek()[1] == ",":
                        _consume(",")
                    else:
                        break
                _consume(")")
                return total
            if fn == "ROUND":
                v = _parse_add()
                _consume(",")
                dig = int(_parse_add())
                _consume(")")
                q = Decimal("1") if dig == 0 else Decimal("10") ** (-dig)
                return v.quantize(q, rounding=ROUND_HALF_UP)
            if fn == "IF":
                cond = _parse_comp()
                _consume(",")
                v_true = _parse_add()
                _consume(",")
                v_false = _parse_add()
                _consume(")")
                return v_true if bool(cond) else v_false
            raise ValueError(f"Função Excel não suportada no avaliador: {fn}")
        raise ValueError(f"Token inesperado {tok!r} na fórmula '{expr}'")

    res = _parse_add()
    if idx != len(tokens):
        raise ValueError(f"Tokens restantes não consumidos em '{expr}': {tokens[idx:]}")
    return res


def validar_simulacao_a_b(
    wb: openpyxl.Workbook,
    premissas_apuradas: Mapping[str, Any],
    mapa_simulacao: Mapping[str, Any],
) -> None:
    """Recalcula as fórmulas da aba Simulacao_A_B em Python e valida contra motor_reforma.simular."""
    sim_enunciado = simular(PREMISSAS_ENUNCIADO)
    sim_apurado = simular(premissas_apuradas)
    ws = wb["Simulacao_A_B"]
    cache: dict[tuple[str, str], Decimal] = {}

    for cenario_nome, esperado_cen in (("enunciado", sim_enunciado), ("apurado", sim_apurado)):
        mapa_cen = mapa_simulacao[cenario_nome]
        for periodo in ("mensal", "anual"):
            for entidade in (*EMPRESAS, "conjunto"):
                for chave, coord in mapa_cen[periodo][entidade].items():
                    bruto = ws[coord].value
                    if not isinstance(bruto, str) or not bruto.startswith("="):
                        raise ValueError(
                            f"Simulacao_A_B!{coord} ({cenario_nome}.{entidade}.{periodo}.{chave}) "
                            f"deve conter fórmula Excel, recebido: {bruto!r}"
                        )
                    secao, campo = chave.split(".", 1)
                    esperado = esperado_cen[entidade][periodo][secao][campo]
                    avaliado = _avaliar_celula_wb(wb, "Simulacao_A_B", coord, cache, set())

                    if campo == "participacao_b2b":
                        if abs(avaliado - Decimal(esperado)) > Decimal("1e-9"):
                            raise ValueError(
                                f"Divergência em Simulacao_A_B!{coord} ({cenario_nome}.{entidade}.{periodo}.{chave}): "
                                f"fórmula={bruto} => {avaliado} != motor_reforma={esperado}"
                            )
                    else:
                        centavos_eval = int((avaliado * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
                        if centavos_eval != int(esperado):
                            raise ValueError(
                                f"Divergência em Simulacao_A_B!{coord} ({cenario_nome}.{entidade}.{periodo}.{chave}): "
                                f"fórmula={bruto} => {centavos_eval} centavos != motor_reforma={esperado} centavos"
                            )


# =============================================================================
# ABA 3 — Quadro_Comparativo (seção 9 do Doc 1)
# =============================================================================

CRITERIOS_QUADRO_COMPARATIVO: tuple[str, ...] = (
    "Permanência no Simples Nacional",
    "Forma de recolhimento",
    "Crédito das aquisições das empresas",
    "Crédito dos clientes",
    "Impacto nas vendas B2B",
    "Impacto nas vendas B2C",
    "Impacto sobre preços e margens",
    "Complexidade operacional",
    "Necessidade de sistema",
    "Capital de giro",
    "Riscos",
    "Vantagens",
    "Desvantagens",
)


def _montar_aba_quadro_comparativo(
    wb: openpyxl.Workbook,
    mapa_simulacao: Mapping[str, Any],
) -> None:
    """Monta a aba Quadro_Comparativo (seção 9 do Doc 1) ligada a Simulacao_A_B."""
    ws = wb.create_sheet("Quadro_Comparativo")
    r = _estilizar_cab_aba(
        ws,
        "QUADRO COMPARATIVO — MODELO A (SIMPLES INTEGRAL) × MODELO B (SIMPLES HÍBRIDO)",
        "Seção 9 do Doc 1 · Fórmulas referenciam o conjunto no cenário apurado da aba Simulacao_A_B (diferença B − A mensal/anual)",
    )
    _hdr(
        ws,
        r,
        [
            "Critério",
            "Modelo A — Simples integral",
            "Modelo B — Simples híbrido",
            "Referência numérica / fórmula",
        ],
    )
    r += 1

    conj_m = mapa_simulacao["apurado"]["mensal"]["conjunto"]
    conj_a = mapa_simulacao["apurado"]["anual"]["conjunto"]

    linhas: tuple[tuple[str, str, str, str, str, str], ...] = (
        (
            "Permanência no Simples Nacional",
            "Permanece integralmente no Simples Nacional (LC 123/2006); empresas isoladas ficam abaixo do teto legal, mas a soma conjunta supera o limite anual.",
            "Permanece no Simples Nacional para os demais tributos do DAS, apurando IBS/CBS pelo regime regular fora do DAS (LC 214/2025); também sujeito à análise de grupo econômico.",
            "Comparação com o teto legal da LC 123/2006 na aba Faturamento_Teto (cenários isolado e conjunto).",
            TXT,
            "txt",
        ),
        (
            "Forma de recolhimento",
            "Recolhimento unificado no DAS mediante percentual reduzido de IBS/CBS sobre a receita bruta mensal, sem aproveitamento de crédito próprio.",
            "DAS sem IBS/CBS combinado à apuração não cumulativa regular (débito sobre a receita bruta menos créditos sobre aquisições e despesas creditáveis).",
            f"=Simulacao_A_B!{conj_m['comparacao.diferenca_recolhimento']}",
            FX,
            "brl",
        ),
        (
            "Crédito das aquisições das empresas",
            "Não apropria crédito próprio de IBS/CBS sobre importações, compras nacionais, fretes ou despesas operacionais.",
            "Apropria crédito integral pela alíquota regular sobre aquisições creditáveis (importações, compras nacionais, logística/aduana, fretes e despesas com lastro fiscal).",
            f"=Simulacao_A_B!{conj_m['modelo_b.credito_aquisicoes']}",
            FX,
            "brl",
        ),
        (
            "Crédito dos clientes",
            "Transfere ao cliente PJ apenas o crédito equivalente ao percentual de IBS/CBS recolhido no DAS, reduzindo o aproveitamento na cadeia.",
            "Transfere ao cliente PJ no regime regular o crédito integral destacado à alíquota regular sobre as vendas B2B.",
            f"=Simulacao_A_B!{conj_m['comparacao.ganho_credito_clientes']}",
            FX,
            "brl",
        ),
        (
            "Impacto nas vendas B2B",
            "Perda de competitividade comercial perante clientes PJ do regime regular devido ao menor crédito transferido.",
            "Preserva competitividade no atacado B2B (predominante nas duas empresas) ao transferir crédito integral ao adquirente.",
            f"=Simulacao_A_B!{conj_m['comparacao.participacao_b2b']}",
            FX,
            "pct",
        ),
        (
            "Impacto nas vendas B2C",
            "Mantém alíquota efetiva menor no varejo ao consumidor final (não tomador de crédito), favorecendo o canal B2C da Rota Sul.",
            "Eleva a carga destacada na ponta para consumidor final que não aproveita crédito, exigindo repasse ou compressão de margem no B2C.",
            f"=1-Simulacao_A_B!{conj_m['comparacao.participacao_b2b']}",
            FX,
            "pct",
        ),
        (
            "Impacto sobre preços e margens",
            "Menor débito nominal na saída, porém o custo tributário embutido nas aquisições sem crédito pressiona a margem ou exige repasse no preço.",
            "Alíquota cheia na saída é compensada pelos créditos de entrada; na Rota Sul reduz o desembolso líquido, enquanto na Meia Ponte eleva o recolhimento direto.",
            "Efeitos opostos por empresa: redução líquida na Rota Sul e aumento na Meia Ponte (ver aba Simulacao_A_B).",
            TXT,
            "txt",
        ),
        (
            "Complexidade operacional",
            "Baixa: apuração centralizada no PGDAS-D sem controle de débito e crédito de IBS/CBS por operação.",
            "Alta: exige conciliação de documentos fiscais de entrada e saída, classificação de itens creditáveis, estoque e escrituração contábil regular.",
            "Modelo B requer escrituração completa; na base apurada a Meia Ponte não possui contabilidade nem controle de estoque (ver aba Conferencia_Contabil).",
            TXT,
            "txt",
        ),
        (
            "Necessidade de sistema",
            "Atendida por emissor fiscal e rotina padrão do Simples Nacional, com baixa exigência de parametrização.",
            "Exige ERP integrado com parametrização de NCM/CFOP, registro completo de NF-e de importação, CT-e/NFS-e, estoque e apuração assistida.",
            "Lacunas atuais na base (NF-e sem UF de destino e ausência de NF-e de importação na Rota Sul; ausência de ERP/contabilidade na Meia Ponte).",
            TXT,
            "txt",
        ),
        (
            "Capital de giro",
            "Desembolso previsível em data única do DAS, porém sem recuperação financeira dos tributos pagos na importação e despesas.",
            "Sensível ao descasamento de prazos entre pagamento de tributos na importação/estoques e aproveitamento dos créditos nas vendas; no conjunto reduz o caixa desembolsado.",
            "Impacto de caixa depende do giro de estoque e do prazo de crédito na importação; variação anual consolidada na linha de síntese.",
            TXT,
            "txt",
        ),
        (
            "Riscos",
            "Perda de clientes B2B por transferência parcial de crédito e risco de exclusão retroativa caso caracterizado grupo econômico acima do teto.",
            "Glosa de créditos por lacunas documentais (despesas sem NF, importações sem registro completo, ausência de contabilidade/estoque na Meia Ponte) e autuação por divergência PGDAS × NF-e.",
            "Divergências e alertas mapeados na aba Divergencias; análise de teto conjunto na aba Faturamento_Teto.",
            TXT,
            "txt",
        ),
        (
            "Vantagens",
            "Simplicidade operacional, menor custo administrativo e menor alíquota nominal nas vendas ao consumidor final (B2C).",
            "Aproveitamento integral de créditos nas aquisições e despesas, transferência de crédito cheio ao cliente B2B e menor recolhimento líquido consolidado.",
            f"=Simulacao_A_B!{conj_a['comparacao.ganho_credito_clientes']}",
            FX,
            "brl",
        ),
        (
            "Desvantagens",
            "Não gera crédito nas aquisições (custo embutido), transfere crédito reduzido no B2B e mantém exposição comercial na cadeia.",
            "Exige estrutura contábil e fiscal completa inexistente na Meia Ponte, eleva o custo de conformidade e exige controle rigoroso de lastro documental.",
            "Exige regularização prévia de contabilidade, estoque e lastro documental antes de eventual opção (ver abas Evidencias e Conferencia_Contabil).",
            TXT,
            "txt",
        ),
    )

    for criterio, txt_a, txt_b, ref_val, ref_tipo, ref_fmt in linhas:
        _cell(ws, r, 1, criterio, TXT, "txt", bold=True)
        _cell(ws, r, 2, txt_a, TXT, "txt")
        _cell(ws, r, 3, txt_b, TXT, "txt")
        _cell(ws, r, 4, ref_val, ref_tipo, ref_fmt, bold=ref_tipo == FX)
        ws.row_dimensions[r].height = 38
        r += 1

    # Linha 15 da tabela (cabeçalho + 13 critérios + síntese): totais anuais do conjunto
    _cell(ws, r, 1, "Síntese numérica — Projeção anual (conjunto, cenário apurado)", TXT, "txt", bold=True)
    _cell(ws, r, 2, f"=Simulacao_A_B!{conj_a['modelo_a.ibs_cbs_no_das']}", FX, "brl", bold=True)
    _cell(ws, r, 3, f"=Simulacao_A_B!{conj_a['modelo_b.liquido']}", FX, "brl", bold=True)
    _cell(ws, r, 4, f"=Simulacao_A_B!{conj_a['comparacao.diferenca_recolhimento']}", FX, "brl", bold=True)
    ws.row_dimensions[r].height = 24

    _ajustar_impressao(ws, {1: 34, 2: 46, 3: 46, 4: 36})


# =============================================================================
# ABA 4 — Parte_II (indicadores T04, uma seção por pergunta, fonte em cada linha)
# =============================================================================


def _montar_aba_parte_ii(wb: openpyxl.Workbook, ind: Mapping[str, Any]) -> None:
    ws = wb.create_sheet("Parte_II")
    r = _estilizar_cab_aba(
        ws,
        "PARTE II — INDICADORES NUMÉRICOS DO DOSSIÊ 4",
        "Indicadores apurados por sistema.d4.indicadores.montar_indicadores(base), organizados por pergunta",
    )
    _hdr(ws, r, ["Pergunta", "Indicador", "Empresa / Escopo", "Valor", "Unidade", "Fonte"])
    r += 1

    def _add(perg: str, nome: str, emp: str, val: Any, unid: str, fonte: str, fmt: str = "brl", bold: bool = False) -> None:
        nonlocal r
        _cell(ws, r, 1, perg, TXT, "txt", bold=bold)
        _cell(ws, r, 2, nome, TXT, "txt", bold=bold)
        _cell(ws, r, 3, emp, TXT, "txt")
        _cell(ws, r, 4, val, LK if fmt != "txt" else TXT, fmt, bold=bold)
        _cell(ws, r, 5, unid, TXT, "txt")
        _cell(ws, r, 6, fonte, TXT, "txt")
        r += 1

    def _sec(titulo: str) -> None:
        nonlocal r
        r += 1
        r = _subtitulo_secao(ws, r, titulo)

    fat = ind["faturamento"]
    teto = ind["teto_simples"]
    carta = teto["comparacao_carta"]

    # [1] Faturamento
    r = _subtitulo_secao(ws, r, "[1] Faturamento acumulado (12 meses e jan–ago/2026)")
    rs_12 = fat["rota_sul"]["acumulados"]["12m_ate_2026_08"]
    rs_26 = fat["rota_sul"]["acumulados"]["ano_2026_jan_ago"]
    mp_12 = fat["meia_ponte"]["acumulados"]["12m_ate_2026_08"]
    mp_26 = fat["meia_ponte"]["acumulados"]["ano_2026_jan_ago"]
    cj_12 = fat["conjunto"]["acumulados"]["12m_ate_2026_08"]
    cj_26 = fat["conjunto"]["acumulados"]["ano_2026_jan_ago"]

    _add("[1]", "Faturamento 12m (contabilidade)", "Rota Sul", _r(rs_12["contabilidade_centavos"]), "R$", "Contabilidade (contas de receita 4.1.01.*)")
    _add("[1]", "Faturamento 12m (extrato classificado)", "Rota Sul", _r(rs_12["extrato_total_centavos"]), "R$", "Extrato bancário classificado (T03)")
    _add("[1]", "Faturamento jan–ago/2026 (contabilidade)", "Rota Sul", _r(rs_26["contabilidade_centavos"]), "R$", "Contabilidade (contas de receita 4.1.01.*)")
    _add("[1]", "Faturamento jan–ago/2026 (extrato classificado)", "Rota Sul", _r(rs_26["extrato_total_centavos"]), "R$", "Extrato bancário classificado (T03)")
    _add("[1]", "Faturamento 12m (NF-e saída)", "Meia Ponte", _r(mp_12["nfe_saida_centavos"]), "R$", "erp.documento_fiscal (NFe saída)")
    _add("[1]", "Faturamento jan–ago/2026 (NF-e saída)", "Meia Ponte", _r(mp_26["nfe_saida_centavos"]), "R$", "erp.documento_fiscal (NFe saída)")
    _add("[1]", "Faturamento jan–ago/2026 (PGDAS-D)", "Meia Ponte", _r(mp_26["apuracao_pgdas_centavos"]), "R$", "erp.apuracao (PGDAS-D)")
    _add("[1]", "Faturamento 12m conjunto (RS contab. + MP NF-e)", "Conjunto", _r(cj_12["contabil_e_nfe_centavos"]), "R$", "Contabilidade RS + NF-e saída MP", bold=True)
    _add("[1]", "Faturamento jan–ago/2026 conjunto (RS contab. + MP NF-e)", "Conjunto", _r(cj_26["contabil_e_nfe_centavos"]), "R$", "Contabilidade RS + NF-e saída MP", bold=True)

    # [2] Teto do Simples e Carta dos Sócios
    _sec("[2] Comparação com o teto do Simples Nacional e com a Carta dos Sócios")
    _add("[2]", "Teto anual do Simples Nacional", "Norma legal", _r(teto["teto_centavos"]), "R$", teto["fonte"], bold=True)
    for rot_ent, bloco, fonte_bl in (
        ("Rota Sul (isolado)", teto["isolado"]["rota_sul"], "Contabilidade RS × LC 123/2006"),
        ("Meia Ponte (isolado)", teto["isolado"]["meia_ponte"], "NF-e saída MP × LC 123/2006"),
        ("Conjunto (soma)", teto["conjunto"], "Contabilidade RS + NF-e MP × LC 123/2006"),
    ):
        _add("[2]", "Acumulado 12m (% do teto)", rot_ent, _pct_excel(bloco["pct_teto_12m"]), "%", fonte_bl, fmt="pct")
        _add("[2]", "Projeção anual 2026 (média jan–ago × 12)", rot_ent, _r(bloco["projecao_anual_2026_centavos"]), "R$", f"{fonte_bl} ({ROTULO_PROJECAO_ANUAL})")
        _add("[2]", "Projeção anual 2026 (% do teto)", rot_ent, _pct_excel(bloco["pct_teto_projecao_2026"]), "%", fonte_bl, fmt="pct")
        _add("[2]", "Ultrapassa o teto na projeção 2026?", rot_ent, "Sim" if bloco["ultrapassa_projecao_2026"] else "Não", "flag", fonte_bl, fmt="txt")
    _add("[2]", "Carta: Rota Sul 12m citado", "Rota Sul", _r(carta["rota_sul_12m"]["citado_centavos"]), "R$", CITACOES_CARTA["rota_sul_12m"]["fonte"])
    _add("[2]", "Carta vs apurado: diferença Rota Sul 12m", "Rota Sul", _r(carta["rota_sul_12m"]["diferenca_contabilidade_centavos"]), "R$", "Contabilidade 12m − Carta dos sócios")
    _add("[2]", "Carta: Meia Ponte faixa mensal máxima citada", "Meia Ponte", _r(carta["meia_ponte_mensal"]["faixa_max_centavos"]), "R$", CITACOES_CARTA["meia_ponte_mensal"]["fonte"])
    _add("[2]", "Meia Ponte média mensal NF-e 2026", "Meia Ponte", _r(carta["meia_ponte_mensal"]["nfe_2026_media_centavos"]), "R$", "erp.documento_fiscal (NFe saída 2026)")

    # [3] Matriz x Filial Rota Sul
    _sec("[3] Participação Matriz × Filial (Rota Sul)")
    mf = ind["matriz_filial_rota_sul"]
    _add("[3]", "Receita extrato — Matriz (Joinville)", "Rota Sul", _r(mf["receita_extrato"]["matriz_centavos"]), "R$", "Extrato bancário conta Matriz (T03)")
    _add("[3]", "Receita extrato — Participação Matriz", "Rota Sul", _pct_excel(mf["receita_extrato"]["matriz_pct"]), "%", "Extrato bancário contas 1 e 2", fmt="pct")
    _add("[3]", "Receita extrato — Filial (Itajaí)", "Rota Sul", _r(mf["receita_extrato"]["filial_centavos"]), "R$", "Extrato bancário conta Filial (T03)")
    _add("[3]", "Saídas operacionais extrato — Matriz", "Rota Sul", _r(mf["saidas_extrato_operacionais"]["matriz_centavos"]), "R$", "Extrato bancário conta Matriz (sem transferências)")
    _add("[3]", "Saídas operacionais extrato — Filial", "Rota Sul", _r(mf["saidas_extrato_operacionais"]["filial_centavos"]), "R$", "Extrato bancário conta Filial (sem transferências)")
    _add("[3]", "Separação contábil matriz × filial", "Rota Sul", mf["observacao"], "texto", "Plano de contas / contas bancárias RS", fmt="txt")

    # [4] Interna x Interestadual
    _sec("[4] Vendas Internas × Interestaduais (2026)")
    ii = ind["interna_interestadual"]
    for slug in EMPRESAS:
        bl = ii[slug]["ano_2026"]
        uf_em = ii[slug]["uf_emitente"]
        nome_e = _NOME_EMPRESA[slug]
        _add("[4]", f"Vendas internas ({uf_em} → {uf_em})", nome_e, _r(bl["interna_centavos"]), "R$", "erp.documento_fiscal.uf_destino")
        _add("[4]", f"Vendas interestaduais ({uf_em} → outras UFs)", nome_e, _r(bl["interestadual_centavos"]), "R$", "erp.documento_fiscal.uf_destino")
        _add("[4]", "% vendas interestaduais", nome_e, _pct_excel(bl["interestadual_pct"]), "%", "erp.documento_fiscal.uf_destino", fmt="pct")
        if bl["sem_uf_destino_qtd"]:
            _add("[4]", "NF-e sem uf_destino preenchido", nome_e, bl["sem_uf_destino_qtd"], "NF-es", "erp.documento_fiscal.uf_destino", fmt="int")

    # [5][6] B2B x B2C
    _sec("[5][6] Perfil de Clientes B2B × B2C (2026)")
    b2b = ind["b2b_b2c"]
    for slug in EMPRESAS:
        bl = b2b[slug]["ano_2026"]
        nome_e = _NOME_EMPRESA[slug]
        crit = b2b[slug]["criterio_b2c"]
        _add("[5][6]", "Vendas B2B (2026)", nome_e, _r(bl["b2b_centavos"]), "R$", "NF-e saída (destinatário CNPJ/PJ)")
        _add("[5][6]", "% B2B (2026)", nome_e, _pct_excel(bl["b2b_pct"]), "%", "NF-e saída + critério B2C", fmt="pct")
        _add("[5][6]", "Vendas B2C (2026)", nome_e, _r(bl["b2c_centavos"]), "R$", crit)
        _add("[5][6]", "% B2C (2026)", nome_e, _pct_excel(bl["b2c_pct"]), "%", crit, fmt="pct")
    cj_b2b = b2b["conjunto_2026"]
    _add("[5][6]", "Vendas B2B conjunto (2026)", "Conjunto", _r(cj_b2b["b2b_centavos"]), "R$", "Soma Rota Sul + Meia Ponte", bold=True)
    _add("[5][6]", "% B2B conjunto (2026)", "Conjunto", _pct_excel(cj_b2b["b2b_pct"]), "%", "Soma Rota Sul + Meia Ponte", fmt="pct", bold=True)

    # [7] Clientes (Top 10, Top 1, Top 5, HHI)
    _sec("[7] Concentração de Clientes (Top 10, Top 1, Top 5 e HHI — 2026)")
    cli = ind["clientes"]
    for slug in EMPRESAS:
        bl = cli[slug]["ano_2026"]
        nome_e = _NOME_EMPRESA[slug]
        _add("[7]", "Total de clientes com NF-e (2026)", nome_e, bl["total_clientes"], "clientes", "erp.documento_fiscal + erp.pessoa", fmt="int")
        _add("[7]", "Concentração Top 1 (%)", nome_e, _pct_excel(bl["top_1_pct"]), "%", "erp.documento_fiscal (2026)", fmt="pct")
        _add("[7]", "Concentração Top 5 (%)", nome_e, _pct_excel(bl["top_5_pct"]), "%", "erp.documento_fiscal (2026)", fmt="pct")
        _add("[7]", "Índice HHI (escala 0–10.000)", nome_e, float(bl["hhi"]), "HHI", "erp.documento_fiscal (2026)", fmt="num")
        for idx_c, item in enumerate(bl["top_10"], start=1):
            _add(
                "[7]",
                f"Top {idx_c}: {item['nome']} ({item['qtd_nfes']} NF-es, {item['participacao_pct']:.2f}%)",
                nome_e,
                _r(item["valor_centavos"]),
                "R$",
                "erp.documento_fiscal + erp.pessoa",
            )

    # [10][13][14] Aquisições por origem
    _sec("[10][13][14] Aquisições por Origem (Importação e Compras Nacionais — 2026)")
    aq = ind["aquisicoes"]
    for slug in EMPRESAS:
        nome_e = _NOME_EMPRESA[slug]
        imp = aq[slug]["importacao"]
        nac = aq[slug]["compras_nacionais"]
        _add("[10][13][14]", "Importação — NF-e entrada importação (total)", nome_e, _r(imp["nfe_importacao_centavos"]), "R$", f"erp.documento_fiscal ({imp['nfe_importacao_qtd']} NF-es)")
        _add("[10][13][14]", "Importação — Contratos de câmbio 2026", nome_e, _r(imp["cambio_2026_total_centavos"]), "R$", f"erp.cambio ({imp['cambio_2026_qtd']} contratos)")
        _add("[10][13][14]", "Importação — Extrato câmbio 2026", nome_e, _r(imp["extrato_cambio_2026_centavos"]), "R$", "Extrato bancário (cambio_importacao)")
        _add("[10][13][14]", "Importação — Tributos aduaneiros e AFRMM (extrato 2026)", nome_e, _r(imp["extrato_tributos_aduaneiros_afrmm_2026_centavos"]), "R$", "Extrato bancário (tributo_aduaneiro + afrmm)")
        _add("[10][13][14]", "Compras nacionais — NF-e revenda 2026", nome_e, _r(nac["nfe_compra_revenda_2026_centavos"]), "R$", f"erp.documento_fiscal ({nac['nfe_compra_revenda_2026_qtd']} NF-es)")
        _add("[10][13][14]", "Compras nacionais — Extrato compra mercadoria 2026", nome_e, _r(nac["extrato_compra_mercadoria_2026_centavos"]), "R$", "Extrato bancário (compra_mercadoria)")

    # [15] Fretes, armazenagem, despacho e outras creditáveis
    _sec("[15] Fretes, Armazenagem, Despacho e Outras Despesas Creditáveis (2026)")
    desp = ind["despesas_creditaveis"]
    for slug in EMPRESAS:
        nome_e = _NOME_EMPRESA[slug]
        d26 = desp[slug]["ano_2026"]
        frt = d26["fretes"]
        arm = d26["armazenagem_despacho"]
        out = d26["outras_creditaveis"]
        _add("[15]", "Fretes — CT-e total 2026", nome_e, _r(frt["cte_total_centavos"]), "R$", f"erp.documento_fiscal ({frt['cte_qtd']} CT-es)")
        _add("[15]", "Fretes — Extrato importação/transferência 2026", nome_e, _r(frt["extrato_importacao_transferencia_centavos"]), "R$", "Extrato bancário (frete)")
        _add("[15]", "Fretes — Extrato sobre vendas 2026", nome_e, _r(frt["extrato_vendas_centavos"]), "R$", "Extrato bancário (frete)")
        _add("[15]", "Armazenagem e despacho — NFS-e 2026", nome_e, _r(arm["nfse_total_centavos"]), "R$", f"erp.documento_fiscal ({arm['nfse_qtd']} NFS-es)")
        _add("[15]", "Armazenagem e despacho — Extrato 2026", nome_e, _r(arm["extrato_total_centavos"]), "R$", "Extrato bancário (armazenagem_despacho)")
        _add("[15]", "Outras creditáveis (critério enunciado — extrato 2026)", nome_e, _r(out["extrato_enunciado_total_centavos"]), "R$", "Extrato: aluguel, energia, telecom, água, manutenção")
        _add("[15]", "Outras despesas a verificar (honorários + autônomos — 2026)", nome_e, _r(out["outras_a_verificar_total_centavos"]), "R$", "Extrato: honorarios_contabeis + servico_autonomo")

    # [16] Transferências matriz <-> filial
    _sec("[16] Transferências Matriz ↔ Filial (Rota Sul)")
    tr = ind["transferencias_matriz_filial"]
    _add("[16]", "NF-e de transferência (CFOP 5.152 / 6.152)", "Rota Sul", f"{tr['nfe_transferencia_cfop_5152_6152']['status']} ({tr['nfe_transferencia_cfop_5152_6152']['qtd']})", "status", "erp.documento_fiscal_item.cfop", fmt="txt")
    _add("[16]", "Fretes filial–matriz (CT-e 2026)", "Rota Sul", _r(tr["fretes_filial_matriz_cte"]["valor_2026_centavos"]), "R$", f"erp.documento_fiscal ({tr['fretes_filial_matriz_cte']['qtd_2026']} CT-es em 2026)")
    _add("[16]", "Transferências financeiras matriz → filial (2026)", "Rota Sul", _r(tr["transferencias_financeiras_entre_contas"]["valor_enviado_matriz_2026_centavos"]), "R$", "Extrato bancário (transferencia_entre_contas)")

    # [17] Estoque
    _sec("[17] Estoque (Movimentação, Ficha de Abertura e Saldo Contábil)")
    est = ind["estoque"]
    est_rs = est["rota_sul"]
    est_mp = est["meia_ponte"]
    _add("[17]", "Status do estoque na base", "Rota Sul", est_rs["status"], "status", "erp.estoque_movimento / acervo.ext_estoque_linha", fmt="txt")
    _add("[17]", "Estoque abertura (erp.estoque_movimento)", "Rota Sul", _r(est_rs["estoque_movimento"]["abertura_valor_centavos"]), "R$", "erp.estoque_movimento (abertura)")
    _add("[17]", "Ficha de abertura (acervo.ext_estoque_linha)", "Rota Sul", _r(est_rs["ficha_abertura_acervo"]["valor_total_centavos"]), "R$", "acervo.ext_estoque_linha")
    if est_rs["ficha_abertura_acervo"]["coerencia_saldo_final_valor_centavos"] is not None:
        _add("[17]", "Coerência saldo final 31/08/2026", "Rota Sul", _r(est_rs["ficha_abertura_acervo"]["coerencia_saldo_final_valor_centavos"]), "R$", "acervo.ext_estoque_linha (Coerência 2025-2026)")
    if est_rs["saldo_contabil_estoques"]["ultimo_2026_08_centavos"] is not None:
        _add("[17]", "Saldo contábil Estoques (2026-08)", "Rota Sul", _r(est_rs["saldo_contabil_estoques"]["ultimo_2026_08_centavos"]), "R$", "erp.saldo (1.1.05.001)")
    _add("[17]", "Status do estoque na base", "Meia Ponte", est_mp["status"], "status", "erp.estoque_movimento (0 registros)", fmt="txt")

    _ajustar_impressao(ws, {1: 14, 2: 52, 3: 22, 4: 20, 5: 12, 6: 46})


# =============================================================================
# ABA 4 — Faturamento_Teto (mensal por empresa, =SUM, teto e projeção com fórmula)
# =============================================================================


def _montar_aba_faturamento_teto(wb: openpyxl.Workbook, ind: Mapping[str, Any]) -> None:
    ws = wb.create_sheet("Faturamento_Teto")
    r = _estilizar_cab_aba(
        ws,
        "FATURAMENTO MENSAL E COMPARAÇÃO COM O TETO DO SIMPLES NACIONAL",
        f"Série 2025-01 a 2026-08 · Acumulados via =SUM · {FONTE_TETO_SIMPLES} · {ROTULO_PROJECAO_ANUAL}",
    )
    _hdr(
        ws,
        r,
        [
            "Competência",
            "Rota Sul — Contab. (R$)",
            "Rota Sul — Extrato (R$)",
            "Rota Sul — Base Enunc. (R$)",
            "Meia Ponte — NF-e (R$)",
            "Meia Ponte — PGDAS (R$)",
            "Meia Ponte — Extrato (R$)",
            "Conjunto — Principal (R$)",
            "Conjunto — Base Enunc. (R$)",
        ],
    )
    r += 1

    meses: list[str] = ind["periodo"]["meses"]
    meses_12m: list[str] = ind["periodo"]["meses_12m"]
    meses_2026: list[str] = ind["periodo"]["meses_2026"]
    rs_m = ind["faturamento"]["rota_sul"]["mensal"]
    mp_m = ind["faturamento"]["meia_ponte"]["mensal"]

    row_por_mes: dict[str, int] = {}
    ini = r
    for mes in meses:
        row_por_mes[mes] = r
        rm = rs_m[mes]
        mm = mp_m[mes]
        _cell(ws, r, 1, mes, TXT, "txt", True)
        _cell(ws, r, 2, _r(rm["contabilidade_total_centavos"]), LK, "brl")
        _cell(ws, r, 3, _r(rm["extrato_total_centavos"]), LK, "brl")
        _cell(ws, r, 4, _r(rm["enunciado_base_centavos"]), LK, "brl")
        _cell(ws, r, 5, _r(mm["nfe_saida_centavos"]), LK, "brl")
        pgdas = mm.get("apuracao_pgdas_centavos")
        _cell(ws, r, 6, _r(pgdas) if pgdas is not None else None, LK if pgdas is not None else TXT, "brl" if pgdas is not None else "txt")
        _cell(ws, r, 7, _r(mm["extrato_recebimento_cliente_centavos"]), LK, "brl")
        _cell(ws, r, 8, f"=B{r}+E{r}", FX, "brl", True)
        _cell(ws, r, 9, f"=D{r}+E{r}", FX, "brl")
        r += 1
    fim = r - 1

    ini_12m = row_por_mes[meses_12m[0]]
    fim_12m = row_por_mes[meses_12m[-1]]
    ini_26 = row_por_mes[meses_2026[0]]
    fim_26 = row_por_mes[meses_2026[-1]]
    n_2026 = len(meses_2026)

    def _linha_formula(rotulo: str, make_f: Any, bold: bool = True) -> int:
        nonlocal r
        _cell(ws, r, 1, rotulo, TXT, "txt", bold=bold)
        for col in range(2, 10):
            ltr = get_column_letter(col)
            _cell(ws, r, col, make_f(ltr), FX, "brl", bold=bold)
        r += 1
        return r - 1

    _linha_formula(f"Total Período ({len(meses)} meses)", lambda c: f"=SUM({c}{ini}:{c}{fim})")
    r_12m = _linha_formula(
        f"Acumulado 12 meses ({meses_12m[0]} a {meses_12m[-1]})",
        lambda c: f"=SUM({c}{ini_12m}:{c}{fim_12m})",
    )
    r_26 = _linha_formula(
        f"Acumulado 2026 ({meses_2026[0]} a {meses_2026[-1]})",
        lambda c: f"=SUM({c}{ini_26}:{c}{fim_26})",
    )
    r_media = _linha_formula(
        f"Média mensal 2026 ({n_2026} meses)",
        lambda c: f"=ROUND({c}{r_26}/{n_2026},2)",
        bold=False,
    )
    r_proj = _linha_formula(
        f"Projeção anual 2026 ({ROTULO_PROJECAO_ANUAL})",
        lambda c: f"={c}{r_media}*12",
    )

    # Quadro comparativo com o Teto do Simples Nacional
    r += 1
    r = _subtitulo_secao(ws, r, "COMPARAÇÃO COM O TETO DO SIMPLES NACIONAL (FÓRMULAS)")
    r_teto = r
    _cell(ws, r, 1, "Teto anual do Simples Nacional (R$)", TXT, "txt", True)
    _cell(ws, r, 2, _r(TETO_SIMPLES), IN, "brl", True)
    _cell(ws, r, 3, FONTE_TETO_SIMPLES, TXT, "txt")
    r += 2

    _hdr(
        ws,
        r,
        [
            "Escopo",
            "Acumulado 12m (R$)",
            "% do Teto (12m)",
            "Diferença vs Teto 12m (R$)",
            "Situação 12m",
            "Projeção Anual 2026 (R$)",
            "% do Teto (Projeção)",
            "Diferença vs Teto Proj. (R$)",
            "Situação Projeção 2026",
        ],
        freezes=False,
    )
    r += 1
    for rotulo, col_ref, eh_bold in (
        ("Rota Sul — Contabilidade (isolado)", "B", False),
        ("Meia Ponte — NF-e Saída (isolado)", "E", False),
        ("Conjunto — RS Contab. + MP NF-e", "H", True),
        ("Conjunto — Base Enunciado", "I", False),
    ):
        _cell(ws, r, 1, rotulo, TXT, "txt", bold=eh_bold)
        _cell(ws, r, 2, f"={col_ref}{r_12m}", FX, "brl", bold=eh_bold)
        _cell(ws, r, 3, f"=B{r}/$B${r_teto}", FX, "pct", bold=eh_bold)
        _cell(ws, r, 4, f"=B{r}-$B${r_teto}", FX, "brl", bold=eh_bold)
        _cell(ws, r, 5, f'=IF(B{r}>$B${r_teto},"ULTRAPASSA","DENTRO DO TETO")', FX, "txt", bold=eh_bold)
        _cell(ws, r, 6, f"={col_ref}{r_proj}", FX, "brl", bold=eh_bold)
        _cell(ws, r, 7, f"=F{r}/$B${r_teto}", FX, "pct", bold=eh_bold)
        _cell(ws, r, 8, f"=F{r}-$B${r_teto}", FX, "brl", bold=eh_bold)
        _cell(ws, r, 9, f'=IF(F{r}>$B${r_teto},"ULTRAPASSA","DENTRO DO TETO")', FX, "txt", bold=eh_bold)
        r += 1

    _ajustar_impressao(ws, {1: 38, 2: 20, 3: 18, 4: 22, 5: 20, 6: 22, 7: 18, 8: 22, 9: 22})


# =============================================================================
# ABA 5 — Conciliacao (resumo T07)
# =============================================================================


def _montar_aba_conciliacao(wb: openpyxl.Workbook, conc: Mapping[str, Any]) -> None:
    ws = wb.create_sheet("Conciliacao")
    r = _estilizar_cab_aba(
        ws,
        "CONCILIAÇÃO BANCÁRIA E SINAIS FACTUAIS (T07)",
        "Rota Sul (extrato × contabilidade), Meia Ponte (extrato × NF-e / guias / câmbio) e sinais factuais da carta dos sócios",
    )

    # Bloco 1: Rota Sul
    r = _subtitulo_secao(ws, r, "1. ROTA SUL — CONCILIAÇÃO EXTRATO × CONTABILIDADE (POR CONTA)")
    _hdr(
        ws,
        r,
        [
            "Conta Bancária",
            "Conta Contábil",
            "Movs Extrato",
            "Partidas Período",
            "Conciliados",
            "Só Extrato",
            "Só Contab.",
            "Valor Conciliado (R$)",
            "Valor Só Extrato (R$)",
            "Valor Só Contab. (R$)",
        ],
    )
    r += 1
    ini_rs = r
    for cb_id, item in sorted(conc["rota_sul"]["por_conta"].items()):
        res = item["resumo"]
        _cell(ws, r, 1, f"Conta {cb_id} ({item.get('conta_bancaria_chave') or '-'})", TXT, "txt", True)
        _cell(ws, r, 2, f"{item.get('conta_contabil_codigo') or '-'} — {item.get('conta_contabil_nome') or ''}", TXT, "txt")
        _cell(ws, r, 3, res["qtd_movimentos_extrato"], LK, "int")
        _cell(ws, r, 4, res["qtd_partidas_periodo"], LK, "int")
        _cell(ws, r, 5, res["qtd_conciliados"], LK, "int")
        _cell(ws, r, 6, res["qtd_so_no_extrato"], LK, "int")
        _cell(ws, r, 7, res["qtd_so_na_contabilidade"], LK, "int")
        _cell(ws, r, 8, _r(res["valor_conciliado_centavos"]), LK, "brl")
        _cell(ws, r, 9, _r(res["valor_so_no_extrato_centavos"]), LK, "brl")
        _cell(ws, r, 10, _r(res["valor_so_na_contabilidade_centavos"]), LK, "brl")
        r += 1
    if r > ini_rs:
        fim_rs = r - 1
        _cell(ws, r, 1, "Total Rota Sul", TXT, "txt", True)
        _cell(ws, r, 2, "—", TXT, "txt")
        for col in range(3, 8):
            ltr = get_column_letter(col)
            _cell(ws, r, col, f"=SUM({ltr}{ini_rs}:{ltr}{fim_rs})", FX, "int", True)
        for col in range(8, 11):
            ltr = get_column_letter(col)
            _cell(ws, r, col, f"=SUM({ltr}{ini_rs}:{ltr}{fim_rs})", FX, "brl", True)
        r += 1
    else:
        _cell(ws, r, 1, "Nenhuma conta bancária da Rota Sul na base.", TXT, "txt")
        r += 1

    # Bloco 2: Meia Ponte
    r += 1
    r = _subtitulo_secao(ws, r, "2. MEIA PONTE — CONCILIAÇÃO EXTRATO × DOCUMENTOS / GUIAS / CÂMBIO")
    _hdr(
        ws,
        r,
        [
            "Frente de Conciliação",
            "Qtd Doc/Guia",
            "Qtd Extrato",
            "Qtd Conciliados",
            "Só Doc/Guia",
            "Só Extrato",
            "Total Doc/Guia (R$)",
            "Total Extrato (R$)",
            "Diferença (R$)",
        ],
        freezes=False,
    )
    r += 1
    mp_c = conc["meia_ponte"]
    rec_r = mp_c["recebimentos_vs_nfe_saida"]["resumo"]
    trb_r = mp_c["tributos_vs_guia"]["resumo"]
    cmb_r = mp_c["cambios_vs_nfe_importacao"]["resumo"]
    linhas_mp = (
        (
            "Recebimentos × NF-e de saída",
            rec_r["qtd_nfe_saida"],
            rec_r["qtd_recebimentos"],
            rec_r["qtd_conciliados"],
            rec_r["qtd_nfe_sem_recebimento"],
            rec_r["qtd_recebimento_sem_nfe"],
            rec_r["total_nfe_saida_centavos"],
            rec_r["total_recebimentos_centavos"],
            rec_r["diferenca_total_centavos"],
        ),
        (
            "Tributos pagos × Guias",
            trb_r["qtd_guias"],
            trb_r["qtd_pagamentos_tributo"],
            trb_r["qtd_conciliados"],
            trb_r["qtd_guia_sem_pagamento"],
            trb_r["qtd_pagamento_sem_guia"],
            trb_r["total_guias_centavos"],
            trb_r["total_pagamentos_centavos"],
            trb_r["diferenca_total_centavos"],
        ),
        (
            "Câmbios × NF-e de importação",
            cmb_r["qtd_nfe_importacao"],
            cmb_r["qtd_cambios_extrato"],
            cmb_r["qtd_conciliados"],
            cmb_r["qtd_nfe_sem_cambio"],
            cmb_r["qtd_cambio_sem_nfe"],
            cmb_r["total_nfe_importacao_centavos"],
            cmb_r["total_cambios_extrato_centavos"],
            cmb_r["diferenca_total_centavos"],
        ),
    )
    for nome, qd, qe, qc, qsd, qse, vd, ve, _ in linhas_mp:
        _cell(ws, r, 1, nome, TXT, "txt", True)
        _cell(ws, r, 2, qd, LK, "int")
        _cell(ws, r, 3, qe, LK, "int")
        _cell(ws, r, 4, qc, LK, "int")
        _cell(ws, r, 5, qsd, LK, "int")
        _cell(ws, r, 6, qse, LK, "int")
        _cell(ws, r, 7, _r(vd), LK, "brl")
        _cell(ws, r, 8, _r(ve), LK, "brl")
        _cell(ws, r, 9, f"=G{r}-H{r}", FX, "brl", True)
        r += 1

    # Bloco 3: Sinais factuais da carta dos sócios
    r += 1
    r = _subtitulo_secao(ws, r, "3. SINAIS FACTUAIS — APORTES/RETIRADAS DE SÓCIOS E VÍNCULOS (SEM CONCLUSÃO JURÍDICA)")
    sinais = conc["sinais_carta_socios"]
    ap_ret = sinais["aportes_e_retiradas_socios"]
    _hdr(
        ws,
        r,
        ["Contraparte", "Empresas", "Qtd Aportes", "Aportes (R$)", "Qtd Retiradas", "Retiradas (R$)", "Saldo Líquido (R$)"],
        freezes=False,
    )
    r += 1
    por_cp = ap_ret.get("por_contraparte") or {}
    if por_cp:
        for cp, dados in sorted(por_cp.items()):
            emps_txt = ", ".join(_NOME_EMPRESA.get(e, str(e)) for e in dados.get("empresas", []))
            _cell(ws, r, 1, cp, TXT, "txt", True)
            _cell(ws, r, 2, emps_txt or "—", TXT, "txt")
            _cell(ws, r, 3, dados["qtd_aportes"], LK, "int")
            _cell(ws, r, 4, _r(dados["aporte_socio_centavos"]), LK, "brl")
            _cell(ws, r, 5, dados["qtd_retiradas"], LK, "int")
            _cell(ws, r, 6, _r(dados["retirada_socio_centavos"]), LK, "brl")
            _cell(ws, r, 7, f"=D{r}-F{r}", FX, "brl", True)
            r += 1
    else:
        _cell(ws, r, 1, "Sem movimentos de aporte/retirada de sócios na base.", TXT, "txt")
        r += 1

    r += 1
    vinc = sinais["vinculos_entre_empresas"]
    forn = sinais["fornecedor_exterior_em_comum"]
    prol = sinais["prolabore_socia_formal"]
    _hdr(ws, r, ["Sinal Factual", "Resumo Quantitativo / Evidência"], freezes=False)
    r += 1
    for rot_s, desc_s in (
        (
            "Transferências diretas Rota Sul ↔ Meia Ponte",
            f"{vinc['transferencias_diretas_rs_mp']['qtd']} par(es) identificado(s).",
        ),
        (
            "Contrapartes em comum (extratos/documentos)",
            f"{vinc['qtd_contrapartes_em_comum']} contraparte(s): "
            + (", ".join(c["contraparte"] for c in vinc["contrapartes_em_comum"]) or "nenhuma"),
        ),
        (
            "Fornecedor no exterior em comum (câmbios)",
            f"{forn['qtd_em_comum']} fornecedor(es): "
            + (", ".join(f["fornecedor"] for f in forn["em_comum"]) or "nenhum"),
        ),
        (
            "Pró-labore sócia formal",
            f"{prol['qtd_pagamentos']} pagamento(s), total R$ {(_r(prol['total_centavos']) or 0.0):,.2f} · "
            f"beneficiários: {', '.join(prol['beneficiarios']) or 'não identificado'}",
        ),
    ):
        _cell(ws, r, 1, rot_s, TXT, "txt", True)
        _cell(ws, r, 2, desc_s, TXT, "txt")
        r += 1

    _ajustar_impressao(ws, {1: 38, 2: 36, 3: 15, 4: 17, 5: 15, 6: 16, 7: 20, 8: 20, 9: 20, 10: 20})


# =============================================================================
# ABA 6 — Conferencia_Contabil (resumo T06)
# =============================================================================


def _montar_aba_conferencia(wb: openpyxl.Workbook, conf: Mapping[str, Any]) -> None:
    ws = wb.create_sheet("Conferencia_Contabil")
    r = _estilizar_cab_aba(
        ws,
        "CONFERÊNCIA CONTÁBIL (T06)",
        "Partidas dobradas, razão × erp.saldo, saldo × balancetes e banco contábil × extrato (Rota Sul); registro de ausência na Meia Ponte",
    )

    # Bloco 1: Achados estruturados
    r = _subtitulo_secao(ws, r, "1. ACHADOS DA CONFERÊNCIA CONTÁBIL")
    _hdr(ws, r, ["Código", "Empresa", "Severidade", "Título", "Descrição"])
    r += 1
    for ach in conf.get("achados", []):
        sev = str(ach.get("severidade") or "info")
        tipo_sev = CR if sev == "critico" else (OK if sev == "info" else TXT)
        _cell(ws, r, 1, ach.get("codigo") or "—", TXT, "txt", True)
        _cell(ws, r, 2, _NOME_EMPRESA.get(ach.get("empresa_id"), str(ach.get("empresa_id"))), TXT, "txt")
        _cell(ws, r, 3, sev, tipo_sev, "txt", True)
        _cell(ws, r, 4, ach.get("titulo") or "—", TXT, "txt", True)
        _cell(ws, r, 5, ach.get("descricao") or "—", TXT, "txt")
        r += 1

    # Bloco 2: Resumo quantitativo
    r += 1
    r = _subtitulo_secao(ws, r, "2. RESUMO QUANTITATIVO DAS CONFERÊNCIAS")
    _hdr(ws, r, ["Verificação", "Quantidade / Divergências", "Status"], freezes=False)
    r += 1
    b_ext = conf.get("banco_contabil_vs_extrato", [])
    b_div = [x for x in b_ext if not x.get("conciliado")]
    for ver, qtd in (
        ("Lançamentos com partidas desbalanceadas (D ≠ C)", len(conf.get("partidas_desbalanceadas", []))),
        ("Divergências Razão recalculado × erp.saldo", len(conf.get("razao_vs_saldo", []))),
        ("Ocorrências Saldo recalculado × balancete extraído", len(conf.get("saldo_vs_balancete", []))),
        ("Comparações mensais Banco Contábil × Extrato com diferença", len(b_div)),
    ):
        _cell(ws, r, 1, ver, TXT, "txt", True)
        _cell(ws, r, 2, qtd, LK, "int", True)
        _cell(ws, r, 3, "OK" if qtd == 0 else "VERIFICAR", OK if qtd == 0 else CR, "txt", True)
        r += 1

    # Bloco 3: Banco contábil x extrato mensal
    r += 1
    r = _subtitulo_secao(ws, r, "3. SALDO CONTÁBIL DE BANCOS × EXTRATO BANCÁRIO (MENSAL)")
    _hdr(
        ws,
        r,
        [
            "Conta Bancária",
            "Conta Contábil",
            "Mês",
            "Saldo Contábil (R$)",
            "Saldo Extrato (R$)",
            "Diferença (R$)",
            "Conciliado",
            "Qtd Movs",
        ],
        freezes=False,
    )
    r += 1
    if b_ext:
        for item in b_ext:
            sc = item.get("saldo_contabil_centavos")
            se = item.get("saldo_extrato_centavos")
            _cell(ws, r, 1, f"Conta {item['conta_bancaria_id']} ({item.get('conta_bancaria_chave') or '-'})", TXT, "txt")
            _cell(ws, r, 2, f"{item.get('conta_contabil_codigo') or '-'} — {item.get('conta_contabil_nome') or ''}", TXT, "txt")
            _cell(ws, r, 3, item["mes"], TXT, "txt", True)
            _cell(ws, r, 4, _r(sc), LK if sc is not None else TXT, "brl" if sc is not None else "txt")
            _cell(ws, r, 5, _r(se), LK if se is not None else TXT, "brl" if se is not None else "txt")
            if sc is not None and se is not None:
                _cell(ws, r, 6, f"=D{r}-E{r}", FX, "brl", True)
            else:
                _cell(ws, r, 6, "—", TXT, "txt")
            ok_flag = bool(item.get("conciliado"))
            _cell(ws, r, 7, "Sim" if ok_flag else "Não", OK if ok_flag else CR, "txt", True)
            _cell(ws, r, 8, int(item.get("qtd_movimentos") or 0), LK, "int")
            r += 1
    else:
        _cell(ws, r, 1, "Sem comparações mensais banco contábil × extrato na base.", TXT, "txt")

    _ajustar_impressao(ws, {1: 30, 2: 34, 3: 14, 4: 26, 5: 56, 6: 18, 7: 14, 8: 12})


# =============================================================================
# ABA 7 — Evidencias (matriz T08)
# =============================================================================


def _montar_aba_evidencias(wb: openpyxl.Workbook, evid: Mapping[str, Any]) -> None:
    ws = wb.create_sheet("Evidencias")
    res = evid["resumo"]
    r = _estilizar_cab_aba(
        ws,
        "MATRIZ DE EVIDÊNCIAS DOCUMENTAIS (T08)",
        f"Selecionadas: {res['total_selecionadas']} (candidatos: {res['total_candidatos']}) · "
        f"Por empresa: {res['por_empresa']} · Todos arquivos existem: {'Sim' if res['todos_arquivos_existem'] else 'Não'}",
    )
    _hdr(
        ws,
        r,
        [
            "#",
            "Categoria",
            "Empresa",
            "Documento",
            "Competência",
            "Valor (R$)",
            "Arquivo (D4)",
            "Existe?",
            "Perguntas Parte II",
            "Indicador",
            "Informação Extraída",
        ],
    )
    r += 1
    for i, item in enumerate(evid.get("selecionadas", []), start=1):
        existe = bool(item.get("arquivo_existe"))
        _cell(ws, r, 1, i, TXT, "int", True)
        _cell(ws, r, 2, item.get("categoria") or "—", TXT, "txt")
        _cell(ws, r, 3, _NOME_EMPRESA.get(item.get("empresa"), str(item.get("empresa") or "—")), TXT, "txt", True)
        _cell(ws, r, 4, item.get("documento") or "—", TXT, "txt")
        _cell(ws, r, 5, item.get("competencia") or "—", TXT, "txt")
        _cell(ws, r, 6, _r(item.get("valor_centavos")), LK, "brl")
        _cell(ws, r, 7, item.get("arquivo") or "—", TXT, "txt")
        _cell(ws, r, 8, "Sim" if existe else "Não", OK if existe else CR, "txt", True)
        _cell(ws, r, 9, item.get("pergunta_parte_ii") or "—", TXT, "txt")
        _cell(ws, r, 10, item.get("indicador") or "—", TXT, "txt")
        _cell(ws, r, 11, item.get("informacao_extraida") or "—", TXT, "txt")
        r += 1

    _ajustar_impressao(ws, {1: 6, 2: 20, 3: 14, 4: 26, 5: 14, 6: 16, 7: 44, 8: 10, 9: 16, 10: 20, 11: 52})


# =============================================================================
# ABA 8 — Divergencias (todas as listas divergencias e alertas)
# =============================================================================


def _formatar_valor_div(valor: Any, eh_centavos: bool) -> tuple[Any, str]:
    if valor is None:
        return "—", "txt"
    if isinstance(valor, Decimal):
        return float(valor), "num"
    if isinstance(valor, int) and not isinstance(valor, bool):
        return (_r(valor), "brl") if eh_centavos else (valor, "int")
    return str(valor), "txt"


def _montar_aba_divergencias(
    wb: openpyxl.Workbook,
    ind: Mapping[str, Any],
    sim: Mapping[str, Any],
    conf: Mapping[str, Any],
    conc: Mapping[str, Any],
    res_banco: Mapping[str, Any],
) -> None:
    ws = wb.create_sheet("Divergencias")
    r = _estilizar_cab_aba(
        ws,
        "DIVERGÊNCIAS E ALERTAS CONSOLIDADOS (REGRA §4.6)",
        "Registro integral de todas as divergências entre fontes e alertas dos módulos T03–T07 (nenhuma divergência omitida ou corrigida)",
    )
    _hdr(
        ws,
        r,
        [
            "Origem",
            "Tipo",
            "Código",
            "Empresa",
            "Período",
            "Fonte A",
            "Fonte B",
            "Valor A",
            "Valor B",
            "Diferença",
            "Evidência / Descrição",
        ],
    )
    r += 1

    def _add_row(
        origem: str,
        tipo: str,
        codigo: str,
        empresa: str,
        periodo: str,
        fonte_a: str,
        fonte_b: str,
        val_a: Any,
        fmt_a: str,
        val_b: Any,
        fmt_b: str,
        diff: Any,
        fmt_d: str,
        evidencia: str,
    ) -> None:
        nonlocal r
        _cell(ws, r, 1, origem, TXT, "txt")
        _cell(ws, r, 2, tipo, CR if tipo == "alerta" else TXT, "txt", True)
        _cell(ws, r, 3, codigo, TXT, "txt", True)
        _cell(ws, r, 4, empresa, TXT, "txt")
        _cell(ws, r, 5, periodo, TXT, "txt")
        _cell(ws, r, 6, fonte_a, TXT, "txt")
        _cell(ws, r, 7, fonte_b, TXT, "txt")
        _cell(ws, r, 8, val_a, LK if fmt_a != "txt" else TXT, fmt_a)
        _cell(ws, r, 9, val_b, LK if fmt_b != "txt" else TXT, fmt_b)
        _cell(ws, r, 10, diff, LK if fmt_d != "txt" else TXT, fmt_d, bold=True)
        _cell(ws, r, 11, evidencia, TXT, "txt")
        r += 1

    # 1. Alertas do motor_reforma (enunciado e apurado)
    for origem_sim, bloco_sim in (
        ("motor_reforma_enunciado", sim.get("enunciado") or {}),
        ("motor_reforma_apurado", sim.get("apurado") or {}),
    ):
        for al in bloco_sim.get("alertas", []):
            _add_row(
                origem_sim,
                "alerta",
                str(al.get("codigo") or "alerta"),
                _NOME_EMPRESA.get(al.get("empresa"), str(al.get("empresa") or "—")),
                "2026-01..2026-08",
                str(al.get("campo") or "total_creditaveis"),
                "soma_componentes",
                _r(al.get("total_informado")),
                "brl",
                _r(al.get("soma_componentes")),
                "brl",
                _r(al.get("diferenca")),
                "brl",
                str(al.get("mensagem") or ""),
            )

    # 2. Divergências dos indicadores (T04)
    codigos_nao_monetarios = {"rota_sul_nfe_sem_uf_destino"}
    for div in ind.get("divergencias", []):
        eh_cent = div.get("codigo") not in codigos_nao_monetarios and not isinstance(div.get("valor_a"), Decimal)
        va, fa = _formatar_valor_div(div.get("valor_a"), eh_cent)
        vb, fb = _formatar_valor_div(div.get("valor_b"), eh_cent)
        vd, fd = _formatar_valor_div(div.get("diferenca"), eh_cent)
        _add_row(
            "indicadores",
            "divergencia",
            str(div.get("codigo") or "—"),
            _NOME_EMPRESA.get(div.get("empresa"), str(div.get("empresa") or "—")),
            str(div.get("periodo") or "—"),
            str(div.get("fonte_a") or "—"),
            str(div.get("fonte_b") or "—"),
            va,
            fa,
            vb,
            fb,
            vd,
            fd,
            str(div.get("evidencia") or ""),
        )

    # 3. Divergências da conciliação bancária (T07)
    for div in conc.get("divergencias", []):
        va, fa = _formatar_valor_div(div.get("valor_a_centavos"), True)
        vb, fb = _formatar_valor_div(div.get("valor_b_centavos"), True)
        vd, fd = _formatar_valor_div(div.get("diferenca_centavos"), True)
        ev_raw = div.get("evidencia")
        desc = str(div.get("descricao") or "")
        ev_txt = f"{desc} | {ev_raw}" if ev_raw else desc
        _add_row(
            "conciliacao",
            "divergencia",
            str(div.get("codigo") or "—"),
            _NOME_EMPRESA.get(div.get("empresa_id"), str(div.get("empresa_id") or "—")),
            "—",
            str(div.get("fonte_a") or "—"),
            str(div.get("fonte_b") or "—"),
            va,
            fa,
            vb,
            fb,
            vd,
            fd,
            ev_txt,
        )

    # 4. Achados não-informativos da conferência contábil (T06)
    for ach in conf.get("achados", []):
        if ach.get("severidade") == "info":
            continue
        _add_row(
            "conferencia_contabil",
            "alerta",
            str(ach.get("codigo") or "—"),
            _NOME_EMPRESA.get(ach.get("empresa_id"), str(ach.get("empresa_id") or "—")),
            "—",
            "contabilidade",
            "conferencia_t06",
            "—",
            "txt",
            "—",
            "txt",
            "—",
            "txt",
            f"[{ach.get('severidade')}] {ach.get('titulo')}: {ach.get('descricao')}",
        )

    # 5. Alerta de movimentos não classificados no extrato (T03), se houver
    nao_cls = res_banco.get("nao_classificados") or []
    if nao_cls:
        tot_nc = sum(int(m.get("valor_centavos") or 0) for m in nao_cls)
        _add_row(
            "classificar_banco",
            "alerta",
            "extrato_nao_classificados",
            "Conjunto",
            "—",
            "movimento_bancario",
            "REGRAS (T03)",
            _r(tot_nc),
            "brl",
            0.0,
            "brl",
            _r(tot_nc),
            "brl",
            f"{len(nao_cls)} movimento(s) classificado(s) como 'outros'.",
        )

    _ajustar_impressao(
        ws,
        {1: 22, 2: 14, 3: 30, 4: 14, 5: 16, 6: 28, 7: 28, 8: 16, 9: 16, 10: 16, 11: 56},
    )


# =============================================================================
# ORQUESTRAÇÃO PÚBLICA
# =============================================================================


def montar_workbook(base: Mapping[str, Any]) -> tuple[openpyxl.Workbook, dict[str, Any]]:
    """Monta o Workbook completo do D4 em memória e valida as fórmulas da aba Simulacao_A_B."""
    ind = montar_indicadores(base)
    premissas_apuradas = ind["premissas_apuradas"]
    sim = simular_cenarios(premissas_apuradas)
    conf = montar_conferencia(base)
    conc = montar_conciliacao(base)
    evid = montar_matriz_completa(base, ind)
    res_banco = resumo_banco_fn(classificar(base))

    wb = openpyxl.Workbook()
    refs_prem = _montar_aba_premissas(wb, premissas_apuradas)
    mapa_sim = _montar_aba_simulacao(wb, refs_prem)
    _montar_aba_quadro_comparativo(wb, mapa_sim)
    _montar_aba_parte_ii(wb, ind)
    _montar_aba_faturamento_teto(wb, ind)
    _montar_aba_conciliacao(wb, conc)
    _montar_aba_conferencia(wb, conf)
    _montar_aba_evidencias(wb, evid)
    _montar_aba_divergencias(wb, ind, sim, conf, conc, res_banco)

    validar_simulacao_a_b(wb, premissas_apuradas, mapa_sim)
    return wb, {"refs_premissas": refs_prem, "mapa_simulacao": mapa_sim}


def gerar_planilha(base: Mapping[str, Any], saida_xlsx: Path | str) -> Path:
    """Gera a planilha D4_Memoria_Calculo.xlsx, valida Simulacao_A_B e grava em saida_xlsx."""
    wb, _ = montar_workbook(base)
    destino = Path(saida_xlsx)
    destino.parent.mkdir(parents=True, exist_ok=True)
    wb.save(destino)
    return destino


def gravar_xlsx_bytes_d4(base: Mapping[str, Any]) -> bytes:
    """Monta a planilha D4_Memoria_Calculo.xlsx, valida Simulacao_A_B e devolve os bytes."""
    wb, _ = montar_workbook(base)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
