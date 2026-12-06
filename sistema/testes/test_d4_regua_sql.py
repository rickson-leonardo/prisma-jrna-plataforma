"""Testes sem banco do SQL da regua de conformidade do D4 (04_regua_d4.sql)."""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SQL_REGUA = RAIZ / "docs" / "revisao_d4_sql" / "04_regua_d4.sql"

CODIGOS_ESPERADOS = [f"R4-{i:02d}" for i in range(1, 23)]
MATRIZES_ESPERADAS = [f"d4_p{i}" for i in range(1, 11)]
BLOCOS_ESPERADOS = [f"P{i}" for i in range(1, 11)]


def _ler_sql() -> str:
    return SQL_REGUA.read_text(encoding="utf-8")


def _extrair_criterios(sql: str) -> list[tuple[str, str, str, str, int, str, str, str, str]]:
    m = re.search(
        r"INSERT INTO auditoria\.criterio_conformidade.*?VALUES\s*(.*?)\s*ON CONFLICT \(chave\) DO NOTHING;",
        sql,
        flags=re.DOTALL,
    )
    assert m is not None, "INSERT de auditoria.criterio_conformidade nao encontrado"
    padrao = re.compile(
        r"\('([^']+)',\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*(\d+),\s*'([^']+)',\s*"
        r"'([^']+)',\s*'([^']+)',\s*'([^']+)'\)"
    )
    rows = padrao.findall(m.group(1))
    return [
        (ch, mat, blk, tit, int(peso), cod, desc, ref, dos)
        for ch, mat, blk, tit, peso, cod, desc, ref, dos in rows
    ]


def _extrair_avaliacoes(sql: str) -> list[tuple[str, str, str, str]]:
    m = re.search(
        r"INSERT INTO auditoria\.avaliacao_conformidade.*?\(VALUES\s*(.*?)\)\s*AS v",
        sql,
        flags=re.DOTALL,
    )
    assert m is not None, "INSERT de auditoria.avaliacao_conformidade nao encontrado"
    padrao = re.compile(
        r"\('([^']+)',\s*(NULL::int|\d+),\s*'([^']+)',\s*'([^']+)'\)"
    )
    return padrao.findall(m.group(1))


def test_arquivo_existe_e_usa_transacao():
    assert SQL_REGUA.exists()
    sql = _ler_sql()
    sem_comentarios = "\n".join(
        linha for linha in sql.splitlines() if not linha.lstrip().startswith("--")
    ).strip()
    assert sem_comentarios.startswith("BEGIN;")
    assert sem_comentarios.endswith("COMMIT;")


def test_trava_reexecucao_inicial():
    sql = _ler_sql()
    blocos_do = re.findall(r"DO \$\$(.*?)\$\$;", sql, flags=re.DOTALL)
    assert len(blocos_do) >= 2, "Esperados blocos DO $$ de trava inicial e conferencia final"
    trava = blocos_do[0]
    assert "auditoria.criterio_conformidade" in trava
    assert "dossie = 'D4'" in trava
    assert "RAISE EXCEPTION" in trava
    assert "04_regua_d4 já aplicado" in trava


def test_quantidade_criterios_matrizes_e_blocos():
    sql = _ler_sql()
    criterios = _extrair_criterios(sql)
    assert len(criterios) == 22

    chaves = [c[0] for c in criterios]
    matrizes = [c[1] for c in criterios]
    blocos = [c[2] for c in criterios]
    pesos = [c[4] for c in criterios]
    codigos = [c[5] for c in criterios]
    dossies = [c[8] for c in criterios]

    assert codigos == CODIGOS_ESPERADOS
    assert chaves == [f"crit:d4:{cod}" for cod in CODIGOS_ESPERADOS]
    assert set(matrizes) == set(MATRIZES_ESPERADAS)
    assert set(blocos) == set(BLOCOS_ESPERADOS)
    assert all(p == 100 for p in pesos)
    assert set(dossies) == {"D4"}


def test_cobertura_18_itens_secao_10():
    sql = _ler_sql()
    criterios = _extrair_criterios(sql)
    textos = [f"{c[6]} | {c[7]}".lower() for c in criterios]

    for item in range(1, 19):
        padrao = re.compile(rf"\bitem {item} da seção 10:")
        assert any(padrao.search(t) for t in textos), f"Item {item} da secao 10 ausente"

    topicos_secao_10 = [
        "consulta dos sócios",
        "regras aplicáveis",
        "levantamento documental",
        "limite do simples",
        "perfil dos clientes",
        "perfil dos fornecedores",
        "compras e importações",
        "simples integral",
        "simples híbrido",
        "quadro comparativo",
        "vantagens, desvantagens e riscos",
        "divergências identificadas",
        "informações não localizadas",
        "documentos adicionais",
        "recomendação preliminar",
        "providências para 2027",
        "referências oficiais",
        "matriz de evidências documentais",
    ]
    tudo = "\n".join(textos)
    for topico in topicos_secao_10:
        assert topico in tudo, f"Topico obrigatorio ausente: {topico}"


def test_cobertura_exigencias_secoes_5_a_9():
    sql = _ler_sql()
    criterios = _extrair_criterios(sql)
    tudo = "\n".join(f"{c[6]} | {c[7]}".lower() for c in criterios)

    # Secao 6: fontes oficiais precisas para as 13 perguntas da Parte I
    assert "seção 6" in tudo
    assert "13 perguntas da parte i" in tudo or "13 respostas da parte i" in tudo
    assert "lc 214/2025" in tudo
    assert "lc 123/2006" in tudo
    assert "cgsn 186/2026" in tudo

    # Secao 5/7: simulacao A x B nos cenarios enunciado e apurado + Parte II
    assert "enunciado" in tudo and "apurado" in tudo
    assert "parte ii" in tudo

    # Secao 8: matriz com no minimo 12 documentos distintos, >= 4 por empresa
    assert "seção 8" in tudo
    assert "12 documentos distintos" in tudo
    assert "4 por empresa" in tudo or "4 de cada empresa" in tudo

    # Secao 9: quadro comparativo obrigatorio com todos os criterios
    assert "seção 9" in tudo
    assert "quadro comparativo obrigatório" in tudo
    for crit_s9 in [
        "permanência no simples nacional",
        "forma de recolhimento",
        "crédito das aquisições",
        "crédito dos clientes",
        "impacto b2b",
        "impacto b2c",
        "preços e margens",
        "complexidade operacional",
        "necessidade de sistema",
        "capital de giro",
    ]:
        assert crit_s9 in tudo, f"Criterio da secao 9 ausente: {crit_s9}"


def test_avaliacoes_iniciais_emp_rota_sul_d4():
    sql = _ler_sql()
    assert "e.chave = 'emp:rota_sul_d4'" in sql
    assert "'av:d4:' || c.codigo" in sql
    assert "'usuario'" in sql
    assert "'pendente_revisao'" in sql

    avs = _extrair_avaliacoes(sql)
    assert [a[0] for a in avs] == CODIGOS_ESPERADOS

    notas_nulas = [a[0] for a in avs if a[1] == "NULL::int"]
    notas_objetivas = [a[0] for a in avs if a[1] != "NULL::int"]
    assert len(notas_nulas) > 0, "Criterios dependentes de redacao Claude devem iniciar com nota NULL"
    assert len(notas_objetivas) > 0, "Itens tecnicos concluidos devem ter nota preliminar objetiva"
    for _, nota, _, _ in avs:
        if nota != "NULL::int":
            assert 0 <= int(nota) <= 4


def test_conferencia_final_antes_do_commit():
    sql = _ler_sql()
    blocos_do = re.findall(r"DO \$\$(.*?)\$\$;", sql, flags=re.DOTALL)
    assert len(blocos_do) >= 2
    conf = blocos_do[-1]
    assert "auditoria.criterio_conformidade" in conf
    assert "auditoria.avaliacao_conformidade" in conf
    assert "22" in conf
    assert "10" in conf
    assert "emp:rota_sul_d4" in conf
    assert "pendente_revisao" in conf
    assert sql.rfind("DO $$") < sql.rfind("COMMIT;")
