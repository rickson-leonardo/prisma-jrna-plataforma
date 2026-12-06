"""Emissao dos documentos + planilha aberta do Dossie 3 (Rota Sul) no padrao DMA-PRISMA-2026-v3."""

from __future__ import annotations

import json
import re
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from sistema.config import PLATAFORMA_DIR
from sistema.pg.db import conectar_pg
from sistema.web import repo, repo_d2, repo_d3, rotulos, texto
from sistema.web.emissor_dossie1 import BRAND_DIR, CSS, JS_ORIENTACAO, WEB_DIR, verificar_pdf
from sistema.web.emissor_dossie2 import _fmt_data
from sistema.web.fontes_pdf import garantir_fontes_estaticas
from sistema.web.planilha_dossie3 import XLSX_D3_NOME, gravar_xlsx_d3

EXPORT_D3_DIR = PLATAFORMA_DIR / "exportacoes" / "dossie3"
XLSX_NOME = XLSX_D3_NOME
MANIFESTO = "_manifesto.json"

DOCUMENTOS: dict[str, dict[str, Any]] = {
    "d3_00_indice": {
        "arquivo": "00_Indice_Geral_Dossie3_Rota_Sul.pdf",
        "nn": "00",
        "curto": "Índice Geral do Dossiê 3",
        "titulo": "Índice geral do Dossiê 3 — Escrituração e fechamento fiscal (Rota Sul)",
        "just": False,
        "dossie_label": "Dossiê 3",
    },
    "d3_01_fluxo_obrigacoes": {
        "arquivo": "01_Fluxo_Obrigacoes_Fiscais.pdf",
        "nn": "01",
        "curto": "Fluxo e obrigações",
        "titulo": "Fluxo do setor fiscal e inventário de obrigações",
        "just": False,
        "dossie_label": "Dossiê 3",
    },
    "d3_02_parametrizacao": {
        "arquivo": "02_Parametrizacao_Fiscal.pdf",
        "nn": "02",
        "curto": "Parametrização fiscal",
        "titulo": "Parametrização fiscal dos estabelecimentos",
        "just": False,
        "dossie_label": "Dossiê 3",
    },
    "d3_03_produtos_ti": {
        "arquivo": "03_Ficha_Produto_Chamado_TI.pdf",
        "nn": "03",
        "curto": "Produtos e chamado de TI",
        "titulo": "Ficha do produto e resposta ao chamado de TI",
        "just": False,
        "dossie_label": "Dossiê 3",
    },
    "d3_04_nfe_importacao": {
        "arquivo": "04_Leitura_NFe_Importacao.pdf",
        "nn": "04",
        "curto": "NF-e de importação",
        "titulo": "Leitura comentada da NF-e de entrada de importação",
        "just": False,
        "dossie_label": "Dossiê 3",
    },
    "d3_05_importacao": {
        "arquivo": "05_Calculo_Importacao.pdf",
        "nn": "05",
        "curto": "Tributos na importação",
        "titulo": "Cálculo dos tributos na importação — memória por DI",
        "just": False,
        "dossie_label": "Dossiê 3",
    },
    "d3_06_vendas": {
        "arquivo": "06_Tributos_Vendas_Simples_ST.pdf",
        "nn": "06",
        "curto": "Tributos nas vendas",
        "titulo": "Tributos nas vendas: Simples Nacional e ICMS-ST",
        "just": False,
        "dossie_label": "Dossiê 3",
    },
    "d3_07_fechamento": {
        "arquivo": "07_Fechamento_Fiscal.pdf",
        "nn": "07",
        "curto": "Fechamento fiscal",
        "titulo": "Fechamento fiscal da competência",
        "just": False,
        "dossie_label": "Dossiê 3",
    },
    "d3_08_auditoria_nfse": {
        "arquivo": "08_Auditoria_NFSe_Horizonte.pdf",
        "nn": "08",
        "curto": "Auditoria da NFS-e (Horizonte)",
        "titulo": "Auditoria da NFS-e (Horizonte): papel de trabalho e conclusão",
        "just": False,
        "dossie_label": "Dossiê 3",
    },
    "d3_09_premissas": {
        "arquivo": "09_Premissas_Riscos_Duvidas_Fontes.pdf",
        "nn": "09",
        "curto": "Premissas, riscos e dúvidas",
        "titulo": "Premissas, situações de risco, dúvidas para validação e fontes oficiais",
        "just": False,
        "dossie_label": "Dossiê 3",
    },
    "d3_10_ia": {
        "arquivo": "10_Declaracao_Uso_IA.pdf",
        "nn": "10",
        "curto": "Declaração de uso de IA",
        "titulo": "Declaração de uso de inteligência artificial — Dossiê 3",
        "just": False,
        "dossie_label": "Dossiê 3",
    },
}

_CATEGORIAS_FONTES_D3 = (
    "ii",
    "ipi",
    "pis_cofins_imp",
    "icms",
    "icms_st_mva",
    "pis_cofins_monofasico",
    "simples_anexo_i",
    "retencao_federal_in1234",
)

_env: Environment | None = None


def carregar_dados_dossie3() -> dict[str, Any]:
    with conectar_pg() as conn:
        emp = dict(repo.empresa_em_foco(conn, "D3"))
        if not emp.get("razao_social"):
            emp["razao_social"] = emp.get("razao_social_pessoa") or "—"
        emp_id = int(emp["id"])

        with conn.cursor() as cur:
            cur.execute("SELECT * FROM erp.estabelecimento WHERE empresa_id = %s ORDER BY id", (emp_id,))
            estabelecimentos = cur.fetchall()

            cur.execute(
                "SELECT * FROM erp.documento_secao WHERE empresa_id = %s AND dossie = 'D3' ORDER BY documento, ordem, id",
                (emp_id,),
            )
            secoes: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for s in cur.fetchall():
                secoes[s["documento"]].append(s)

            cur.execute(
                """
                SELECT modulo, COUNT(*) AS total,
                       COUNT(*) FILTER (WHERE status_validacao = 'homologado_contadora') AS homologados,
                       COUNT(*) FILTER (WHERE status_validacao = 'alerta_inconsistencia') AS inconsistencias,
                       COUNT(*) FILTER (WHERE status_validacao = 'pendente_revisao') AS pendentes
                FROM auditoria.vw_pendencias_quarentena
                WHERE dossie = 'D3' AND status_validacao <> 'acervo_referencia'
                GROUP BY modulo ORDER BY modulo
                """
            )
            quarentena = cur.fetchall()

            cur.execute("SELECT * FROM erp.parametro_legal WHERE empresa_id IS NULL ORDER BY categoria, ordem, id")
            parametros_fiscais = cur.fetchall()

            cur.execute(
                """
                SELECT c.matriz, c.bloco, c.bloco_titulo, c.codigo, c.descricao, c.referencia_fonte,
                       av.nota, av.nao_aplicavel, av.status_validacao
                FROM auditoria.criterio_conformidade c
                JOIN auditoria.avaliacao_conformidade av ON av.criterio_id = c.id
                WHERE c.dossie = 'D3' AND av.empresa_id = %s
                ORDER BY NULLIF(substring(c.matriz FROM '[0-9]+$'), '')::int NULLS LAST, c.matriz, c.codigo
                """,
                (emp_id,),
            )
            regua = cur.fetchall()

            cur.execute(
                """
                SELECT * FROM erp.consulta_normativa
                WHERE empresa_id = %s AND dossie = 'D3'
                ORDER BY numero_questao
                """,
                (emp_id,),
            )
            consultas_d3 = cur.fetchall()

            cur.execute("SELECT * FROM auditoria.diario_ia WHERE dossie = 'D3' ORDER BY id")
            diario_ia_d3 = cur.fetchall()

            escritorio = repo_d2.obter_dados_escritorio_d1(cur)

    fontes_d3 = [
        {
            "categoria": p.get("categoria"),
            "codigo": p.get("codigo"),
            "descricao": p.get("descricao"),
            "norma_citada": p.get("norma_citada"),
            "link_oficial": p.get("link_oficial"),
            "data_consulta": p.get("data_consulta"),
            "status_validacao": p.get("status_validacao"),
        }
        for p in parametros_fiscais
        if p.get("categoria") in _CATEGORIAS_FONTES_D3
    ]

    rt_nome = (escritorio or {}).get("rt_nome") or "—"
    rt_crc = (escritorio or {}).get("rt_crc") or "—"

    return {
        "emitido_em": datetime.now(),
        "empresa": emp,
        "estabelecimentos": estabelecimentos,
        "escritorio": escritorio,
        "rt": {"nome": rt_nome, "crc": rt_crc},
        "secoes": secoes,
        "quarentena": quarentena,
        "parametros_fiscais": parametros_fiscais,
        "regua": regua,
        "consultas_d3": consultas_d3,
        "fontes_d3": fontes_d3,
        "diario_ia_d3": diario_ia_d3,
        "obrigacoes_fiscais": repo_d3.carregar_obrigacoes_fiscais(),
        "parametrizacao": repo_d3.carregar_parametrizacao_fiscal(),
        "produtos_ti": repo_d3.carregar_produtos_fiscal(),
        "nfe_importacao": repo_d3.carregar_nfes_importacao(),
        "importacao": repo_d3.carregar_importacao(),
        "vendas": repo_d3.carregar_vendas(),
        "simulacao": repo_d3.carregar_simulacao_produto(),
        "fechamento": repo_d3.carregar_fechamento_fiscal(),
        "nfse": repo_d3.carregar_auditoria_nfse(),
        "pendencias_total": sum(int(q["pendentes"]) + int(q["inconsistencias"]) for q in quarentena),
    }


def _chave_ordem_bloco(bloco: str) -> tuple[int, int, str]:
    m = re.search(r"(\d+)$", bloco)
    return (0, int(m.group(1)), bloco) if m else (1, 0, bloco)


def _matriz_produtos_d3(regua: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grupos: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in regua or []:
        bloco = str(r.get("bloco") or "—").strip() or "—"
        grupos[bloco].append(r)

    linhas: list[dict[str, Any]] = []
    for bloco in sorted(grupos, key=_chave_ordem_bloco):
        itens = grupos[bloco]
        titulo = next(
            (str(i.get("bloco_titulo")).strip() for i in itens if (i.get("bloco_titulo") or "").strip()),
            "—",
        )
        notas = [float(i["nota"]) for i in itens if i.get("nota") is not None and not i.get("nao_aplicavel")]
        media = (sum(notas) / len(notas)) if notas else None
        pendentes = sum(1 for i in itens if i.get("status_validacao") != "homologado_contadora")
        linhas.append({
            "bloco": bloco,
            "bloco_titulo": titulo,
            "total": len(itens),
            "com_nota": len(notas),
            "media_nota": media,
            "pendentes": pendentes,
        })
    return linhas


def _particionar_consultas_d3(
    consultas: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    riscos: list[dict[str, Any]] = []
    duvidas: list[dict[str, Any]] = []
    premissas: list[dict[str, Any]] = []
    for q in consultas or []:
        en = str(q.get("enunciado") or "").lstrip()
        en_low = en.lower()
        if en_low.startswith("risco"):
            riscos.append(q)
        elif en_low.startswith(("dúvida", "duvida")):
            duvidas.append(q)
        else:
            premissas.append(q)
    return riscos, duvidas, premissas


def _jinja() -> Environment:
    global _env
    if _env is None:
        _env = Environment(
            loader=FileSystemLoader(str(WEB_DIR / "templates" / "pdf")),
            autoescape=select_autoescape(["html"]),
        )
        _env.filters.update(md_inline=texto.md_inline, rotulo=rotulos.rotulo)
    return _env


# Só o D3: o CSS comum (emissor_dossie1.CSS) fica intacto para o D1 e o D2.
# Texto em retrato justificado (DMA-PRISMA, seção 3); letra das notas dentro das tabelas no mínimo de 7,8 pt (DMA, seção 3).
CSS_D3 = """
.texto-d3 p,.texto-d3 li{text-align:justify;hyphens:auto}
.texto-d3 table{break-inside:auto}
td small{font-size:7.8pt;color:#374151}
"""


def _secao_no_fim(s: dict[str, Any]) -> bool:
    """Análise e conclusão vão depois das tabelas; o resto (objetivo, contexto, método) abre o documento."""
    cod = str(s.get("codigo_secao") or "")
    return cod.startswith(("conclusao", "analise", "encaminhamento")) or cod == "leitura" or int(s.get("ordem") or 0) >= 50


def html_documento(doc: str, para_web: bool = False, dados: dict[str, Any] | None = None) -> str:
    d = dados if dados is not None else carregar_dados_dossie3()
    info = DOCUMENTOS[doc]
    brand = "/static/brand" if para_web else BRAND_DIR.as_uri()

    emp_raw = d.get("empresa") or {}
    empresa = dict(emp_raw)
    empresa["razao_social"] = emp_raw.get("razao_social") or emp_raw.get("razao_social_pessoa") or "—"
    empresa["nome_curto"] = emp_raw.get("nome_curto") or "—"

    rt_raw = d.get("rt") or {}
    rt = {"nome": rt_raw.get("nome") or "—", "crc": rt_raw.get("crc") or "—"}

    rodape = f"{empresa['razao_social']}  ·  PRISMA JRNA (RT {rt['nome']}, {rt['crc']})"
    hdr = f"DOC. {info['nn']}  ·  {info['curto']}\\A DMA-PRISMA-2026-v3"
    faces = "".join(
        f'@font-face{{font-family:"Adwaita Sans";src:url("{brand}/fonts/estaticas/{arq.name}");font-weight:{peso};font-style:{estilo}}}'
        for arq, peso, estilo in garantir_fontes_estaticas()
    )
    css = CSS % {"B": brand, "SANS": faces, "HDR": hdr.replace('"', "'"), "RODAPE": rodape.replace('"', "'")} + CSS_D3

    sede = (d.get("estabelecimentos") or [{}])[0] or {}
    sede_txt = f"{sede.get('endereco') or '—'} — {sede.get('municipio') or '—'}/{sede.get('uf') or '—'}"
    cnpj_info = {"valor": sede["cnpj"], "eh_ficticio": True} if sede.get("cnpj") else None

    secoes_doc = (d.get("secoes") or {}).get(doc, [])
    quarentena = d.get("quarentena") or []
    obrigacoes_ctx = d.get("obrigacoes_fiscais")
    if isinstance(obrigacoes_ctx, dict):
        obrigacoes_f2 = obrigacoes_ctx.get("obrigacoes") or []
        etapas_f2 = obrigacoes_ctx.get("etapas")
        svg_f2 = obrigacoes_ctx.get("svg")
    else:
        obrigacoes_f2 = d.get("obrigacoes") or []
        etapas_f2 = None
        svg_f2 = None
    if doc == "d3_01_fluxo_obrigacoes" and not svg_f2:
        montado_f2 = repo_d3._montar_obrigacoes_fiscais(empresa, obrigacoes_f2)
        etapas_f2 = etapas_f2 or montado_f2["etapas"]
        svg_f2 = montado_f2["svg"]
    nfe_importacao = d.get("nfe_importacao") or {}
    importacao = d.get("importacao") or {}
    vendas = d.get("vendas") or {}
    fechamento = d.get("fechamento") or {}
    nfse_aud = d.get("nfse") or {}
    regua = d.get("regua") or []
    consultas_d3 = d.get("consultas_d3") or []
    fontes_d3 = d.get("fontes_d3") or []
    diario_ia_d3 = d.get("diario_ia_d3") or []
    matriz_produtos_d3 = _matriz_produtos_d3(regua) if doc == "d3_00_indice" else []
    riscos_d3, duvidas_d3, premissas_d3 = (
        _particionar_consultas_d3(consultas_d3) if doc == "d3_09_premissas" else ([], [], [])
    )
    parametrizacao = d.get("parametrizacao") or {}
    estabs_f1 = parametrizacao.get("estabelecimentos") if isinstance(parametrizacao, dict) else None
    if estabs_f1 is None:
        estabs_f1 = d.get("estabelecimentos_fiscais") or []
    enq_f1 = parametrizacao.get("enquadramento") if isinstance(parametrizacao, dict) else d.get("enquadramento")
    div_f1 = parametrizacao.get("divergencia") if isinstance(parametrizacao, dict) else None
    if div_f1 is None:
        div_f1 = d.get("divergencia") or []
    produtos_ti = d.get("produtos_ti") or {}
    produtos_f3 = produtos_ti.get("produtos") if isinstance(produtos_ti, dict) else None
    if produtos_f3 is None:
        produtos_f3 = d.get("produtos") or []
    regras_f3 = produtos_ti.get("regras") if isinstance(produtos_ti, dict) else None
    if regras_f3 is None:
        regras_f3 = d.get("regras") or []
    pendencias_total = d.get("pendencias_total")
    if pendencias_total is None:
        pendencias_total = sum(int(q.get("pendentes") or 0) + int(q.get("inconsistencias") or 0) for q in quarentena)
    if doc == "d3_00_indice":
        pend_doc = pendencias_total
    else:
        regs_doc = list(secoes_doc)
        if doc == "d3_01_fluxo_obrigacoes":
            regs_doc.extend(obrigacoes_f2)
        elif doc == "d3_02_parametrizacao":
            for est in estabs_f1:
                st = est.get("ef_status") if "ef_status" in est else est.get("status_validacao")
                regs_doc.append({"status_validacao": st or "pendente_revisao"})
        elif doc == "d3_03_produtos_ti":
            regs_doc.extend(p for p in produtos_f3 if p.get("status_validacao") != "acervo_referencia")
            regs_doc.extend(regras_f3)
        elif doc == "d3_05_importacao":
            regs_doc.extend(importacao.get("parametros") or [])
        elif doc == "d3_07_fechamento":
            regs_doc.extend(fechamento.get("etapas") or [])
        elif doc == "d3_08_auditoria_nfse":
            for chave in ("parametros", "papel_trabalho", "achados", "premissas"):
                regs_doc.extend(nfse_aud.get(chave) or [])
        elif doc == "d3_09_premissas":
            regs_doc.extend(consultas_d3)
            regs_doc.extend(fontes_d3)
        elif doc == "d3_10_ia":
            regs_doc.extend(diario_ia_d3)
        pend_doc = sum(
            1 for r in regs_doc if r.get("status_validacao") not in ("homologado_contadora", "acervo_referencia")
        )

    return _jinja().get_template("d3_doc.html").render(
        doc=doc,
        info=info,
        css=Markup(css),
        brand=brand,
        para_web=para_web,
        js_orientacao=Markup(JS_ORIENTACAO),
        empresa=empresa,
        rt=rt,
        cnpj=cnpj_info,
        pend_doc=pend_doc,
        pendencias_total=pendencias_total,
        emitido_em=d.get("emitido_em") or datetime.now(),
        sede_txt=sede_txt,
        secoes=secoes_doc,
        secoes_abertura=[s for s in secoes_doc if not _secao_no_fim(s)],
        secoes_fecho=[s for s in secoes_doc if _secao_no_fim(s)],
        documentos_d3=[{"doc": k, **v} for k, v in DOCUMENTOS.items()],
        quarentena=quarentena,
        obrigacoes_f2=obrigacoes_f2,
        etapas_f2=etapas_f2 or [],
        svg_f2=Markup(svg_f2 or ""),
        estabs_f1=estabs_f1,
        enq_f1=enq_f1,
        div_f1=div_f1,
        produtos_f3=produtos_f3,
        regras_f3=regras_f3,
        nfe_importacao=nfe_importacao,
        importacao=importacao,
        vendas=vendas,
        fechamento=fechamento,
        nfse_aud=nfse_aud,
        matriz_produtos_d3=matriz_produtos_d3,
        riscos_d3=riscos_d3,
        duvidas_d3=duvidas_d3,
        premissas_d3=premissas_d3,
        fontes_d3=fontes_d3,
        diario_ia_d3=diario_ia_d3,
        fmt_data=_fmt_data,
        md=texto.md_html,
        rot=rotulos.rotulo,
        brl=texto.brl,
        brl_tab=texto.brl_tab,
        pct=texto.pct_micro,
        num=texto.num_br,
    )


def emitir_pacote(somente: list[str] | None = None, destino: Path = EXPORT_D3_DIR) -> dict[str, Any]:
    from playwright.sync_api import sync_playwright

    destino.mkdir(parents=True, exist_ok=True)
    tmp = destino / "_html"
    tmp.mkdir(exist_ok=True)
    d = carregar_dados_dossie3()
    docs = [k for k in DOCUMENTOS if not somente or k in somente]
    arquivos: list[str] = []
    verificacoes: list[dict[str, Any]] = []
    if not somente or "xlsx" in somente:
        arquivos.append(str(gravar_xlsx_d3(d, destino / XLSX_NOME)))
    with sync_playwright() as pw:
        navegador = pw.chromium.launch(channel="msedge")
        pagina = navegador.new_page()
        for doc in docs:
            html = html_documento(doc, dados=d)
            hp = tmp / f"{doc}.html"
            hp.write_text(html, encoding="utf-8")
            pagina.goto(hp.as_uri(), wait_until="networkidle")
            pagina.evaluate("document.fonts.ready")
            pagina.evaluate(JS_ORIENTACAO)
            saida = destino / DOCUMENTOS[doc]["arquivo"]
            pagina.pdf(path=str(saida), prefer_css_page_size=True, print_background=True)
            arquivos.append(str(saida))
            verificacoes.append(verificar_pdf(saida))
        navegador.close()

    man_path = destino / MANIFESTO
    manifesto = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else {}
    agora = datetime.now().isoformat(timespec="seconds")
    for v in verificacoes:
        manifesto[v["arquivo"]] = dict(v, emitido_em=agora, pendencias=d["pendencias_total"])
    if any(Path(a).name == XLSX_NOME for a in arquivos):
        manifesto[XLSX_NOME] = {"arquivo": XLSX_NOME, "emitido_em": agora, "ok": True, "pendencias": d["pendencias_total"]}
    man_path.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "diretorio": str(destino),
        "arquivos": arquivos,
        "verificacoes": verificacoes,
        "pendencias_quarentena": d["pendencias_total"],
    }


def _nomes_permitidos() -> list[str]:
    return [v["arquivo"] for v in DOCUMENTOS.values()] + [XLSX_NOME]


def situacao_pacote(destino: Path = EXPORT_D3_DIR) -> list[dict[str, Any]]:
    man_path = destino / MANIFESTO
    manifesto = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else {}
    out = []
    itens = list(DOCUMENTOS.items()) + [
        ("xlsx", {"arquivo": XLSX_NOME, "curto": "Planilha de Memória de Cálculo Fiscal (XLSX)", "nn": "—"})
    ]
    for doc, info in itens:
        p = destino / info["arquivo"]
        m = manifesto.get(info["arquivo"], {})
        out.append({
            "doc": doc,
            "arquivo": info["arquivo"],
            "curto": info["curto"],
            "nn": info["nn"],
            "existe": p.exists(),
            "emitido_em": m.get("emitido_em"),
            "paginas": m.get("paginas"),
            "orientacao": m.get("orientacao"),
            "ok": m.get("ok"),
            "fontes": m.get("fontes"),
            "esparsas": m.get("paginas_esparsas"),
            "pendencias": m.get("pendencias"),
        })
    return out


def caminho_arquivo(nome: str, destino: Path = EXPORT_D3_DIR) -> Path | None:
    if nome not in _nomes_permitidos():
        return None
    p = destino / nome
    return p if p.exists() else None


def compactar_pacote(destino: Path = EXPORT_D3_DIR) -> Path | None:
    existentes = [destino / n for n in _nomes_permitidos() if (destino / n).exists()]
    if not existentes:
        return None
    zp = destino / "_Dossie3_Rota_Sul_G07.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in existentes:
            z.write(p, p.name)
    return zp
