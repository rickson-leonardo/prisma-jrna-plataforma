"""Verificador de qualidade editorial e emissão do Registro de Revisão do Dossiê 4."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

MIN_CHARS_PAGINA = 150
TERMOS_JARGAO: tuple[str, ...] = (
    "erp.",
    "d4_classificacao",
    "d4_premissas",
    "d4_evidencia",
    "sqlite",
    "postgres",
)
REGISTRO_REVISAO_PDF = "13_Registro_Revisao_D4.pdf"
ARQUIVOS_SEM_CHECAGEM_JARGAO = frozenset({REGISTRO_REVISAO_PDF})
_RE_DE = re.compile(r"\bde\b")


def _texto_util_pagina(pag: Any) -> str:
    """Extrai texto do corpo útil (excluindo cabeçalho e rodapé, no molde de verificar_pdf)."""
    h = pag.rect.height
    topo, base = h * 0.09, h * 0.92
    blocos = [b for b in pag.get_text("blocks") if b[1] > topo and b[3] < base]
    return "".join(b[4] for b in blocos).strip()


def _tem_paginacao_rodape(pag: Any) -> bool:
    """Confere presença de 'Página' e 'de' na faixa inferior (rodapé) da página."""
    h = pag.rect.height
    rodape = " ".join(b[4] for b in pag.get_text("blocks") if b[1] >= h * 0.90)
    return "Página" in rodape and bool(_RE_DE.search(rodape))


def verificar_pdf_d4(caminho: Path, verificar_jargao: bool = True) -> dict[str, Any]:
    """Verifica densidade, paginação, orientação e ausência de jargão em um PDF do Dossiê 4.

    No padrão DMA-PRISMA-2026-v3, a página 1 de documentos multipágina é a capa sem rodapé
    (@page :first); a paginação 'Página X de Y' é exigida em todas as páginas internas (2..N)
    ou na página 1 quando o PDF possui apenas uma página.
    """
    import pymupdf

    caminho = Path(caminho)
    with pymupdf.open(caminho) as pdf:
        paginas = pdf.page_count
        orientacao = "".join("P" if p.rect.width > p.rect.height else "R" for p in pdf)
        paginas_curtas: list[int] = []
        for p in pdf:
            texto_util = _texto_util_pagina(p)
            eh_ultima = p.number == paginas - 1
            if paginas == 1:
                if len(texto_util) < MIN_CHARS_PAGINA:
                    paginas_curtas.append(1)
            elif not eh_ultima:
                if len(texto_util) < MIN_CHARS_PAGINA:
                    paginas_curtas.append(p.number + 1)
            elif not texto_util:
                paginas_curtas.append(p.number + 1)

        if paginas == 0:
            tem_paginacao = False
        elif paginas == 1:
            tem_paginacao = _tem_paginacao_rodape(pdf[0])
        else:
            tem_paginacao = all(_tem_paginacao_rodape(pdf[i]) for i in range(1, paginas))

        if verificar_jargao:
            texto_total = "\n".join(p.get_text() for p in pdf).lower()
            jargao_encontrado = [termo for termo in TERMOS_JARGAO if termo in texto_total]
        else:
            jargao_encontrado = []

    ok = paginas > 0 and not paginas_curtas and tem_paginacao and not jargao_encontrado
    return {
        "arquivo": caminho.name,
        "paginas": paginas,
        "orientacao": orientacao,
        "paginas_curtas": paginas_curtas,
        "tem_paginacao": tem_paginacao,
        "jargao_encontrado": jargao_encontrado,
        "ok": ok,
    }


def verificar_pasta_pdfs(pasta: Path) -> dict[str, Any]:
    """Verifica todos os *.pdf da pasta, dispensando checagem de jargão no Doc 13."""
    pasta = Path(pasta)
    arquivos = [
        verificar_pdf_d4(
            pdf_path,
            verificar_jargao=pdf_path.name not in ARQUIVOS_SEM_CHECAGEM_JARGAO,
        )
        for pdf_path in sorted(pasta.glob("*.pdf"))
    ]
    reprovados = [item["arquivo"] for item in arquivos if not item["ok"]]
    return {
        "pasta": str(pasta),
        "total": len(arquivos),
        "aprovados": len(arquivos) - len(reprovados),
        "reprovados": reprovados,
        "ok": bool(arquivos) and not reprovados,
        "arquivos": arquivos,
    }


def html_registro_revisao_d4(
    origem_md: Path,
    *,
    rt_nome: str = "—",
    rt_crc: str = "—",
    empresa_nome: str = "Rota Sul Importadora Ltda. e Meia Ponte Pneus e Acessórios Ltda.",
    emitido_em: datetime | None = None,
) -> str:
    """Renderiza docs/D4_REGISTRO_REVISAO.md em HTML no padrão visual DMA-PRISMA-2026-v3."""
    from html import escape

    from sistema.web import texto
    from sistema.web.emissor_dossie1 import BRAND_DIR, CSS
    from sistema.web.emissor_dossie4 import CSS_D4
    from sistema.web.fontes_pdf import garantir_fontes_estaticas

    md_bruto = Path(origem_md).read_text(encoding="utf-8")
    md_corpo = re.sub(r"^\s*#\s+[^\r\n]+\r?\n*", "", md_bruto, count=1)
    corpo_html = str(texto.md_html(md_corpo))

    brand = BRAND_DIR.as_uri()
    hdr = "DOC. 13  ·  Registro de revisão\\A DMA-PRISMA-2026-v3"
    rodape = f"{empresa_nome}  ·  PRISMA JRNA (RT {rt_nome}, {rt_crc})"
    faces = "".join(
        f'@font-face{{font-family:"Adwaita Sans";src:url("{brand}/fonts/estaticas/{arq.name}");'
        f"font-weight:{peso};font-style:{estilo}}}"
        for arq, peso, estilo in garantir_fontes_estaticas()
    )
    css = (
        CSS % {"B": brand, "SANS": faces, "HDR": hdr.replace('"', "'"), "RODAPE": rodape.replace('"', "'")}
        + CSS_D4
        + "\n.texto-d4 code{white-space:normal;word-break:break-word}\n"
    )
    agora = (emitido_em or datetime.now()).strftime("%d/%m/%Y %H:%M")
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Registro de revisão do Dossiê 4</title>
<style>{css}</style>
</head>
<body>
<img class="wm" src="{brand}/simbolo_prisma_jrna.png" alt="">
<section class="capa">
  <div class="band"></div>
  <img class="logo" src="{brand}/logo_prisma_jrna_hd.png" alt="PRISMA JRNA">
  <h1>Registro de revisão do Dossiê 4</h1>
  <div class="meta">Doc. <span class="mono">13</span> · Dossiê 4 · Laboratório Contábil (CCA 0174 / UnB)</div>
  <div class="rule"></div>
  <table class="ficha keep">
    <tbody>
      <tr><td>Documento</td><td>Doc. <span class="mono">13</span> — Registro de revisão (governança e trilha técnica)</td></tr>
      <tr><td>Escopo</td><td>{escape(empresa_nome)}</td></tr>
      <tr><td>Fonte</td><td><span class="mono">{escape(Path(origem_md).name)}</span></td></tr>
      <tr><td>Responsável técnica</td><td>{escape(rt_nome)}{f' — <span class="mono">{escape(rt_crc)}</span>' if rt_crc and rt_crc != '—' else ''}</td></tr>
      <tr><td>Emissão</td><td><span class="mono">{agora}</span> — gerado a partir do registro técnico do Dossiê 4</td></tr>
    </tbody>
  </table>
</section>
<main class="texto-d4">
{corpo_html}
</main>
</body>
</html>
"""


def emitir_registro_revisao_pdf(
    origem_md: Path,
    destino_pdf: Path,
    *,
    rt_nome: str = "—",
    rt_crc: str = "—",
    empresa_nome: str = "Rota Sul Importadora Ltda. e Meia Ponte Pneus e Acessórios Ltda.",
) -> Path:
    """Converte docs/D4_REGISTRO_REVISAO.md em PDF DMA-PRISMA via Playwright Edge."""
    from playwright.sync_api import sync_playwright

    from sistema.web.emissor_dossie1 import JS_ORIENTACAO
    from sistema.web.emissor_dossie4 import carimbar_paginacao_pdf

    destino_pdf = Path(destino_pdf)
    destino_pdf.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = destino_pdf.parent / "_html"
    tmp_dir.mkdir(exist_ok=True)
    html_path = tmp_dir / "d4_13_registro_revisao.html"
    html_path.write_text(
        html_registro_revisao_d4(
            origem_md,
            rt_nome=rt_nome,
            rt_crc=rt_crc,
            empresa_nome=empresa_nome,
        ),
        encoding="utf-8",
    )

    with sync_playwright() as pw:
        navegador = pw.chromium.launch(channel="msedge")
        pagina = navegador.new_page()
        pagina.goto(html_path.resolve().as_uri(), wait_until="networkidle")
        pagina.evaluate("document.fonts.ready")
        pagina.evaluate(JS_ORIENTACAO)
        pagina.pdf(path=str(destino_pdf), prefer_css_page_size=True, print_background=True)
        navegador.close()

    carimbar_paginacao_pdf(destino_pdf)
    return destino_pdf


def emitir_e_verificar_pacote_teste(
    destino: Path = Path("docs/planos_d4/saida/pdf_teste"),
    origem_registro_md: Path = Path("docs/D4_REGISTRO_REVISAO.md"),
) -> dict[str, Any]:
    """Emite Docs 00-11 (+ XLSX) da caixa local, gera Doc 13 e grava _qualidade.json."""
    from sistema.web import emissor_dossie4

    destino = Path(destino)
    emissao = emissor_dossie4.emitir_pacote(destino=destino, usar_caixa=True)
    dados = emissor_dossie4.carregar_dados_dossie4(usar_caixa=True)
    rt = dados.get("rt") or {}
    emp = dados.get("empresa") or {}
    emitir_registro_revisao_pdf(
        origem_registro_md,
        destino / REGISTRO_REVISAO_PDF,
        rt_nome=rt.get("nome") or "—",
        rt_crc=rt.get("crc") or "—",
        empresa_nome=emp.get("razao_social") or "Rota Sul Importadora Ltda.",
    )
    qualidade = verificar_pasta_pdfs(destino)
    (destino / "_qualidade.json").write_text(
        json.dumps(qualidade, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return {"emissao": emissao, "qualidade": qualidade}


if __name__ == "__main__":
    resultado = emitir_e_verificar_pacote_teste()
    print(json.dumps(resultado["qualidade"], ensure_ascii=False, indent=2))
