"""Testes sem banco de docs/revisao_d4_sql/02_textos_docs_gemini.sql."""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SQL_TEXTOS = RAIZ / "docs" / "revisao_d4_sql" / "02_textos_docs_gemini.sql"

DOCS_ESPERADOS = {
    "d4_02_enquadramento": "02",
    "d4_03_clientes": "03",
    "d4_04_aquisicoes": "04",
    "d4_06_divergencias": "06",
    "d4_09_evidencias": "09",
    "d4_10_premissas": "10",
    "d4_11_ia": "11",
}

DOCS_PROIBIDOS_CLAUDE = {
    "d4_00_indice",
    "d4_01_normas",
    "d4_05_simulacao",
    "d4_07_recomendacao",
    "d4_08_parecer_carta",
}

PERGUNTAS_POR_DOC = {
    "d4_02_enquadramento": ["II-1", "II-2", "II-3"],
    "d4_03_clientes": ["II-4", "II-5", "II-6", "II-7", "II-8", "II-9"],
    "d4_04_aquisicoes": [
        "II-10",
        "II-11",
        "II-12",
        "II-13",
        "II-14",
        "II-15",
        "II-16",
        "II-17",
    ],
    "d4_06_divergencias": ["II-18", "II-19", "II-20", "II-21"],
}

_PADRAO_SECAO = re.compile(
    r"\(\s*'([^']+)'\s*,\s*'([^']+)'\s*,\s*(\d+)\s*,\s*'([^']+)'\s*,\s*'([^']+)'\s*,\s*\$md\$(.*?)\$md\$\s*\)",
    flags=re.DOTALL,
)


def _ler_sql() -> str:
    return SQL_TEXTOS.read_text(encoding="utf-8")


def _extrair_secoes(sql: str) -> list[dict[str, object]]:
    secoes = []
    for m in _PADRAO_SECAO.finditer(sql):
        secoes.append(
            {
                "chave": m.group(1),
                "documento": m.group(2),
                "ordem": int(m.group(3)),
                "codigo": m.group(4),
                "titulo": m.group(5),
                "conteudo_md": m.group(6),
            }
        )
    return secoes


def test_estrutura_transacao_trava_insert_e_conferencia():
    assert SQL_TEXTOS.exists()
    sql = _ler_sql()
    sem_comentarios = "\n".join(
        linha for linha in sql.splitlines() if not linha.lstrip().startswith("--")
    ).strip()
    assert sem_comentarios.startswith("BEGIN;")
    assert sem_comentarios.endswith("COMMIT;")

    blocos_do = re.findall(r"DO \$\$(.*?)\$\$;", sql, flags=re.DOTALL)
    assert len(blocos_do) == 2

    trava, conferencia = blocos_do
    assert "chave LIKE 'sec:d4:02:%'" in trava
    assert "RAISE EXCEPTION" in trava
    assert "02_textos_docs_gemini já aplicado" in trava

    assert "INSERT INTO erp.documento_secao" in sql
    assert (
        "(chave, empresa_id, documento, ordem, codigo_secao, titulo, conteudo_md, origem_registro, status_validacao, dossie)"
        in sql
    )
    assert "'usuario', 'pendente_revisao', 'D4'" in sql
    assert "WHERE e.chave = 'emp:rota_sul_d4'" in sql

    secoes = _extrair_secoes(sql)
    assert f"<> {len(secoes)}" in conferencia
    assert "RAISE EXCEPTION" in conferencia


def test_documentos_chaves_e_posicionamento_das_secoes():
    secoes = _extrair_secoes(_ler_sql())
    assert len(secoes) > 0

    docs_presentes = {str(s["documento"]) for s in secoes}
    assert docs_presentes == set(DOCS_ESPERADOS)
    assert docs_presentes.isdisjoint(DOCS_PROIBIDOS_CLAUDE)

    chaves: set[str] = set()
    pares_doc_cod: set[tuple[str, str]] = set()
    pares_doc_ordem: set[tuple[str, int]] = set()
    por_doc: dict[str, list[dict[str, object]]] = {d: [] for d in DOCS_ESPERADOS}

    for s in secoes:
        chave = str(s["chave"])
        doc = str(s["documento"])
        ordem = int(s["ordem"])
        cod = str(s["codigo"])
        md = str(s["conteudo_md"])

        nn = DOCS_ESPERADOS[doc]
        assert chave == f"sec:d4:{nn}:{cod}"
        assert chave not in chaves
        chaves.add(chave)

        assert (doc, cod) not in pares_doc_cod
        pares_doc_cod.add((doc, cod))

        assert (doc, ordem) not in pares_doc_ordem
        pares_doc_ordem.add((doc, ordem))

        assert ordem >= 1
        assert len(md.strip()) >= 150

        eh_pos_tabela = cod.startswith(("analise", "conclusao", "encaminhamento"))
        if ordem < 50:
            assert not eh_pos_tabela, f"Secao de abertura com codigo de fechamento: {chave}"
        else:
            assert eh_pos_tabela, f"Secao >= 50 sem codigo analise/conclusao: {chave}"

        por_doc[doc].append(s)

    for doc, lista in por_doc.items():
        aberturas = [s for s in lista if int(s["ordem"]) < 50]
        fechamentos = [s for s in lista if int(s["ordem"]) >= 50]
        codigos = {str(s["codigo"]) for s in lista}
        assert len(aberturas) >= 1, f"{doc} sem abertura (ordem < 50)"
        assert len(fechamentos) >= 2, f"{doc} sem analise + conclusao (ordem >= 50)"
        assert "conclusao" in codigos, f"{doc} sem secao conclusao"


def test_cobertura_perguntas_parte_ii_e_conteudos_obrigatorios():
    secoes = _extrair_secoes(_ler_sql())
    texto_por_doc: dict[str, str] = {}
    for s in secoes:
        doc = str(s["documento"])
        texto_por_doc[doc] = texto_por_doc.get(doc, "") + "\n" + str(s["titulo"]) + "\n" + str(s["conteudo_md"])

    for doc, perguntas in PERGUNTAS_POR_DOC.items():
        corpo = texto_por_doc[doc]
        for p in perguntas:
            assert re.search(rf"\b{re.escape(p)}\b", corpo), f"Pergunta {p} ausente em {doc}"
        assert "Tabela 1" in corpo, f"Sem remissao a Tabela 1 em {doc}"

    assert "Doc 08" in texto_por_doc["d4_02_enquadramento"]
    assert "LC 123/2006" in texto_por_doc["d4_02_enquadramento"]
    assert "HHI" in texto_por_doc["d4_03_clientes"]
    assert "5.152" in texto_por_doc["d4_04_aquisicoes"]
    assert "6.152" in texto_por_doc["d4_04_aquisicoes"]
    assert "Doc 08" in texto_por_doc["d4_06_divergencias"]
    assert "Doc 07" in texto_por_doc["d4_06_divergencias"]

    ev = texto_por_doc["d4_09_evidencias"].lower()
    assert "doze" in ev and "quatro" in ev

    pr = texto_por_doc["d4_10_premissas"].lower()
    assert "premissa" in pr and "risco" in pr and "dúvida" in pr and "fontes oficiais" in pr

    ia = texto_por_doc["d4_11_ia"].lower()
    assert "script" in ia and "responsável técnica" in ia and "nenhum número inventado" in ia


def test_ausencia_de_valores_monetarios_e_percentuais_digitados():
    secoes = _extrair_secoes(_ler_sql())
    padroes_proibidos = [
        (re.compile(r"R\$", re.IGNORECASE), "cifrao monetario R$"),
        (re.compile(r"%"), "simbolo percentual %"),
        (re.compile(r"\bp\.p\.", re.IGNORECASE), "pontos percentuais p.p."),
        (re.compile(r"\b\d{1,3}(?:\.\d{3})+,\d{2}\b"), "valor monetario/decimal formatado"),
    ]
    for s in secoes:
        alvo = f"{s['titulo']}\n{s['conteudo_md']}"
        for padrao, desc in padroes_proibidos:
            m = padrao.search(alvo)
            assert m is None, f"Encontrado {desc} ({m.group(0)!r}) em {s['chave']}"


def test_ausencia_de_jargao_de_sistema_nos_textos():
    secoes = _extrair_secoes(_ler_sql())
    jargoes = [
        re.compile(r"erp\.", re.IGNORECASE),
        re.compile(r"d4_", re.IGNORECASE),
        re.compile(r"motor_", re.IGNORECASE),
        re.compile(r"\bmotor\b", re.IGNORECASE),
        re.compile(r"sqlite", re.IGNORECASE),
        re.compile(r"postgres", re.IGNORECASE),
        re.compile(r"\bjson\b", re.IGNORECASE),
        re.compile(r"\bSELECT\b", re.IGNORECASE),
        re.compile(r"\bacervo\.[a-z_]", re.IGNORECASE),
        re.compile(r"\bauditoria\.[a-z_]", re.IGNORECASE),
        re.compile(r"vw_", re.IGNORECASE),
        re.compile(r"supabase", re.IGNORECASE),
        re.compile(r"lab_d4_caixa", re.IGNORECASE),
    ]
    for s in secoes:
        alvo = f"{s['titulo']}\n{s['conteudo_md']}"
        for padrao in jargoes:
            m = padrao.search(alvo)
            assert m is None, f"Jargao proibido ({m.group(0)!r}) encontrado em {s['chave']}"
