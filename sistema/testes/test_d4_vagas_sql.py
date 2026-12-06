"""Testes sem banco de docs/revisao_d4_sql/03_vagas_docs_claude.sql."""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SQL_VAGAS = RAIZ / "docs" / "revisao_d4_sql" / "03_vagas_docs_claude.sql"

SECOES_ESPERADAS: dict[str, list[tuple[str, str, bool]]] = {
    "d4_00_indice": [
        ("sec:d4:00:apresentacao", "apresentacao", False),
        ("sec:d4:00:como_ler", "como_ler", False),
        ("sec:d4:00:analise_mapa", "analise_mapa", False),
        ("sec:d4:00:conclusao", "conclusao", True),
    ],
    "d4_01_normas": [
        ("sec:d4:01:objetivo", "objetivo", False),
        ("sec:d4:01:metodo", "metodo", False),
        ("sec:d4:01:parte_i_regime", "parte_i_regime", True),
        ("sec:d4:01:parte_i_creditos_imp", "parte_i_creditos_imp", True),
        ("sec:d4:01:parte_i_opcao_prazos", "parte_i_opcao_prazos", True),
        ("sec:d4:01:conclusao", "conclusao", True),
    ],
    "d4_05_simulacao": [
        ("sec:d4:05:objetivo", "objetivo", False),
        ("sec:d4:05:metodo", "metodo", False),
        ("sec:d4:05:analise_comparativa", "analise_comparativa", True),
        ("sec:d4:05:conclusao", "conclusao", True),
    ],
    "d4_07_recomendacao": [
        ("sec:d4:07:objetivo", "objetivo", False),
        ("sec:d4:07:recomendacao_preliminar", "recomendacao_preliminar", True),
        ("sec:d4:07:providencias_2027", "providencias_2027", True),
        ("sec:d4:07:conclusao", "conclusao", True),
    ],
    "d4_08_parecer_carta": [
        ("sec:d4:08:objetivo", "objetivo", False),
        ("sec:d4:08:parecer_grupo_economico", "parecer_grupo_economico", True),
        ("sec:d4:08:parecer_receita_pgdas", "parecer_receita_pgdas", True),
        ("sec:d4:08:etica_profissional", "etica_profissional", True),
        ("sec:d4:08:conclusao", "conclusao", True),
    ],
}

JARGOES_PROIBIDOS = (
    "erp.",
    "d4_",
    "motor_",
    "sqlite",
    "postgres",
    "json",
    "select ",
)

PADRAO_TUPLA = re.compile(
    r"\(\s*'([^']+)'\s*,\s*'([^']+)'\s*,\s*(\d+)\s*,\s*'([^']+)'\s*,\s*'([^']+)'\s*,\s*\$md\$(.*?)\$md\$\s*\)",
    flags=re.DOTALL,
)


def _ler_sql() -> str:
    return SQL_VAGAS.read_text(encoding="utf-8")


def _extrair_secoes() -> list[dict[str, object]]:
    sql = _ler_sql()
    secoes: list[dict[str, object]] = []
    for m in PADRAO_TUPLA.finditer(sql):
        secoes.append({
            "chave": m.group(1),
            "documento": m.group(2),
            "ordem": int(m.group(3)),
            "codigo_secao": m.group(4),
            "titulo": m.group(5),
            "conteudo_md": m.group(6),
        })
    return secoes


def test_arquivo_existe_com_transacao_trava_e_conferencia():
    assert SQL_VAGAS.exists()
    sql = _ler_sql()
    sem_comentarios = "\n".join(
        linha for linha in sql.splitlines() if not linha.lstrip().startswith("--")
    ).strip()
    assert sem_comentarios.startswith("BEGIN;")
    assert sem_comentarios.endswith("COMMIT;")

    blocos_do = re.findall(r"DO \$\$(.*?)\$\$;", sql, flags=re.DOTALL)
    assert len(blocos_do) >= 2, "Esperados blocos DO $$ de trava inicial e conferencia final"

    trava = blocos_do[0]
    assert "erp.documento_secao" in trava
    assert "chave LIKE 'sec:d4:00:%'" in trava
    assert "RAISE EXCEPTION" in trava

    conferencia = blocos_do[-1]
    assert "erp.documento_secao" in conferencia
    assert "dossie = 'D4'" in conferencia
    assert "RAISE EXCEPTION" in conferencia
    assert sql.rfind("DO $$") < sql.rfind("COMMIT;")


def test_insert_metadados_obrigatorios():
    sql = _ler_sql()
    assert "INSERT INTO erp.documento_secao" in sql
    assert "'emp:rota_sul_d4'" in sql
    assert "'usuario', 'pendente_revisao', 'D4'" in sql


def test_chaves_documentos_e_ordens_esperadas():
    secoes = _extrair_secoes()
    total_esperado = sum(len(itens) for itens in SECOES_ESPERADAS.values())
    assert len(secoes) == total_esperado

    chaves = [str(s["chave"]) for s in secoes]
    assert len(chaves) == len(set(chaves))
    assert all(c.startswith("sec:d4:") for c in chaves)

    pares_doc_cod = [(str(s["documento"]), str(s["codigo_secao"])) for s in secoes]
    assert len(pares_doc_cod) == len(set(pares_doc_cod))

    por_chave = {str(s["chave"]): s for s in secoes}
    for doc, itens in SECOES_ESPERADAS.items():
        for chave, codigo, eh_vaga in itens:
            assert chave in por_chave, f"Chave ausente: {chave}"
            sec = por_chave[chave]
            assert sec["documento"] == doc
            assert sec["codigo_secao"] == codigo
            assert int(sec["ordem"]) >= 1
            if eh_vaga:
                assert int(sec["ordem"]) >= 50, f"Vaga {chave} deve ter ordem >= 50"

    assert por_chave["sec:d4:00:analise_mapa"]["ordem"] == 50
    assert por_chave["sec:d4:00:conclusao"]["ordem"] == 90
    assert int(por_chave["sec:d4:05:analise_comparativa"]["ordem"]) >= 50
    assert int(por_chave["sec:d4:05:conclusao"]["ordem"]) >= 50

    aberturas = [
        "sec:d4:00:apresentacao",
        "sec:d4:00:como_ler",
        "sec:d4:01:objetivo",
        "sec:d4:01:metodo",
        "sec:d4:05:objetivo",
        "sec:d4:05:metodo",
        "sec:d4:07:objetivo",
        "sec:d4:08:objetivo",
    ]
    for chave in aberturas:
        assert int(por_chave[chave]["ordem"]) < 50, f"Abertura {chave} deve ter ordem < 50"


def test_vagas_contem_em_redacao_pela_rt_e_mapa_cobre_18_itens():
    por_chave = {str(s["chave"]): s for s in _extrair_secoes()}

    for itens in SECOES_ESPERADAS.values():
        for chave, _codigo, eh_vaga in itens:
            md = str(por_chave[chave]["conteudo_md"])
            assert md.strip(), f"Conteudo vazio em {chave}"
            if eh_vaga:
                assert "Em redação pela RT" in md, f"Vaga {chave} sem 'Em redação pela RT'"
            else:
                assert "em redação pela rt" not in md.lower(), (
                    f"Secao de abertura/mapa {chave} nao deve conter marcador de vaga"
                )

    mapa_md = str(por_chave["sec:d4:00:analise_mapa"]["conteudo_md"])
    for item_num in range(1, 19):
        assert f"| {item_num} — " in mapa_md, f"Item {item_num} da secao 10 ausente no mapa"


def test_ausencia_de_jargao_de_sistema_em_conteudo_md():
    for sec in _extrair_secoes():
        chave = str(sec["chave"])
        md_low = str(sec["conteudo_md"]).lower()
        for termo in JARGOES_PROIBIDOS:
            assert termo not in md_low, f"Jargao '{termo}' encontrado em {chave}"
        assert not re.search(r"\bmotor\b", md_low), f"Jargao 'motor' encontrado em {chave}"


def test_ausencia_de_numeros_calculados_digitados_em_conteudo_md():
    for sec in _extrair_secoes():
        chave = str(sec["chave"])
        md = str(sec["conteudo_md"])
        assert "R$" not in md, f"Valor monetario 'R$' encontrado em {chave}"
        assert "%" not in md, f"Percentual '%' encontrado em {chave}"
        assert not re.search(r"\b\d+,\d+\b", md), f"Numero decimal digitado encontrado em {chave}"
        assert not re.search(r"\b\d+\.\d{3}\b", md), f"Numero com separador de milhar encontrado em {chave}"
