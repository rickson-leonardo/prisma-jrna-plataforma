"""Diagrama vetorial (SVG puro) do fluxo do setor fiscal (Aula 17, slide 26).

Modulo independente de bpmn.py: gera um fluxo horizontal em 2 linhas (largura <= 760px,
compativel com A4 retrato) para as 7 etapas "do documento a obrigacao", sem CSS externo.
"""

from __future__ import annotations

from html import escape
from typing import Any, Mapping, Sequence

# ponytail: 7 etapas fixas da Aula 17 (slide 26) no codigo; se o processo fiscal
# passar a variar por empresa ou regime, migrar as etapas para tabela propria.
ETAPAS_FLUXO_FISCAL: tuple[dict[str, Any], ...] = (
    {"etapa": 1, "titulo": "Captura", "controle": "Completude e duplicidade"},
    {"etapa": 2, "titulo": "Conferência", "controle": "Lista de divergências"},
    {"etapa": 3, "titulo": "Classificação", "controle": "Fonte, vigência e responsável"},
    {"etapa": 4, "titulo": "Escrituração", "controle": "Totais e cadastros conciliados"},
    {"etapa": 5, "titulo": "Apuração", "controle": "Memória reproduzível"},
    {"etapa": 6, "titulo": "Obrigação", "controle": "Recibo e arquivo transmitido"},
    {"etapa": 7, "titulo": "Pós-entrega", "controle": "Plano de correção e prevenção"},
)

TITULO_FLUXO_FISCAL = "Fluxo do documento à obrigação — Aula 17, slide 26"

W = 756  # A4 retrato <= 760px
BOX_W = 172
BOX_H = 72
GAP_X = 16
GAP_Y = 30
PAD_Y = 14
PER_ROW = 4

G900, G800, C700, M500, L300, N50 = "#111827", "#1F2937", "#374151", "#6B7280", "#D1D5DB", "#F9FAFB"


def _texto_contagem(qtd: int) -> str:
    return "1 obrigação" if qtd == 1 else f"{qtd} obrigações"


def fluxo_fiscal_svg(etapas: Sequence[Mapping[str, Any]]) -> str:
    """Retorna SVG standalone das etapas do fluxo fiscal com setas, controles e contagens."""
    lista = list(etapas)
    linhas = [lista[i : i + PER_ROW] for i in range(0, len(lista), PER_ROW)] or [[]]
    n_linhas = len(linhas)
    altura = PAD_Y * 2 + n_linhas * BOX_H + max(0, n_linhas - 1) * GAP_Y

    posicoes: list[tuple[float, float, int, int, Mapping[str, Any]]] = []
    for r_idx, linha in enumerate(linhas):
        n_cols = len(linha)
        largura_linha = n_cols * BOX_W + max(0, n_cols - 1) * GAP_X
        x0 = (W - largura_linha) / 2.0
        y0 = PAD_Y + r_idx * (BOX_H + GAP_Y)
        for c_idx, etapa in enumerate(linha):
            posicoes.append((x0 + c_idx * (BOX_W + GAP_X), y0, r_idx, c_idx, etapa))

    partes: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {altura}" '
        f'width="{W}" height="{altura}" role="img" aria-labelledby="fluxo-fiscal-titulo" '
        f'font-family="Adwaita Sans, Segoe UI, sans-serif">',
        f'<title id="fluxo-fiscal-titulo">{escape(TITULO_FLUXO_FISCAL)}</title>',
        f'<defs><marker id="seta-fluxo-fiscal" viewBox="0 0 10 10" refX="9" refY="5" '
        f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{C700}"/></marker></defs>',
    ]

    # Setas entre caixas consecutivas
    for (x1, y1, r1, _, _), (x2, y2, r2, _, _) in zip(posicoes, posicoes[1:]):
        if r1 == r2:
            cy = y1 + BOX_H / 2.0
            d = f"M {x1 + BOX_W:.1f},{cy:.1f} L {x2 - 2.0:.1f},{cy:.1f}"
        else:
            sx = x1 + BOX_W / 2.0
            sy = y1 + BOX_H
            ym = y1 + BOX_H + GAP_Y / 2.0
            ex = x2 + BOX_W / 2.0
            ey = y2 - 2.0
            d = f"M {sx:.1f},{sy:.1f} L {sx:.1f},{ym:.1f} L {ex:.1f},{ym:.1f} L {ex:.1f},{ey:.1f}"
        partes.append(
            f'<path d="{d}" fill="none" stroke="{C700}" stroke-width="1.2" '
            f'marker-end="url(#seta-fluxo-fiscal)"/>'
        )

    # Caixas arredondadas
    for idx, (bx, by, _, _, e) in enumerate(posicoes, start=1):
        num = int(e.get("etapa", e.get("numero", e.get("ordem", idx))))
        titulo = str(e.get("titulo") or "")
        controle = str(e.get("controle") or "")
        qtd = int(e.get("qtd", e.get("total", e.get("count", 0))) or 0)
        cx = bx + BOX_W / 2.0
        fill = "#FFFFFF" if qtd > 0 else N50
        stroke = G800 if qtd > 0 else L300
        partes.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{BOX_W}" height="{BOX_H}" rx="8" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.2" data-etapa="{num}"/>'
        )
        partes.append(
            f'<text x="{cx:.1f}" y="{by + 21:.1f}" text-anchor="middle" '
            f'font-size="11" font-weight="650" fill="{G900}">{escape(f"{num}. {titulo}")}</text>'
        )
        if controle:
            partes.append(
                f'<text x="{cx:.1f}" y="{by + 40:.1f}" text-anchor="middle" '
                f'font-size="8.5" fill="{C700}">{escape(controle)}</text>'
            )
        partes.append(
            f'<text x="{cx:.1f}" y="{by + 58:.1f}" text-anchor="middle" '
            f'font-size="8.5" font-family="Adwaita Mono, Consolas, monospace" '
            f'fill="{M500}">{escape(_texto_contagem(qtd))}</text>'
        )

    partes.append("</svg>")
    return "".join(partes)
