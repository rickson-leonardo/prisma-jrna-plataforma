"""Testes sem banco da migracao 015_d4_documentos.sql."""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
MIG_011 = RAIZ / "sistema" / "pg" / "migrations" / "011_d3_setor_fiscal.sql"
MIG_015 = RAIZ / "sistema" / "pg" / "migrations" / "015_d4_documentos.sql"

DOCS_D1 = [
    "indice",
    "pesquisa",
    "plano_negocios",
    "contrato_social",
    "memorando",
    "fluxo_abertura",
]
DOCS_D2 = [
    "d2_00_indice",
    "d2_01_diagnostico",
    "d2_02_proposta",
    "d2_03_contrato",
    "d2_04_termo_rt",
    "d2_05_onboarding",
    "d2_06_prontuario",
    "d2_07_ficha_e1",
    "d2_08_exp_e1",
    "d2_09_ficha_e2",
    "d2_10_exp_e2",
    "d2_11_folha",
    "d2_12_resumo_contab",
    "d2_13_auditoria",
    "d2_14_premissas",
    "d2_15_ia",
    "d2_16_rastreabilidade",
]
DOCS_D3 = [
    "d3_00_indice",
    "d3_01_fluxo_obrigacoes",
    "d3_02_parametrizacao",
    "d3_03_produtos_ti",
    "d3_04_nfe_importacao",
    "d3_05_importacao",
    "d3_06_vendas",
    "d3_07_fechamento",
    "d3_08_auditoria_nfse",
    "d3_09_premissas",
    "d3_10_ia",
]
DOCS_D4 = [
    "d4_00_indice",
    "d4_01_normas",
    "d4_02_enquadramento",
    "d4_03_clientes",
    "d4_04_aquisicoes",
    "d4_05_simulacao",
    "d4_06_divergencias",
    "d4_07_recomendacao",
    "d4_08_parecer_carta",
    "d4_09_evidencias",
    "d4_10_premissas",
    "d4_11_ia",
]

MATRIZES_D1 = ["plano_negocios", "contrato_social", "memorando", "fluxo_abertura"]
MATRIZES_D2 = [f"d2_p{i}" for i in range(1, 10)]
MATRIZES_D3 = [f"d3_p{i}" for i in range(1, 11)]
MATRIZES_D4 = [f"d4_p{i}" for i in range(1, 11)]


def _ler_sql(caminho: Path = MIG_015) -> str:
    return caminho.read_text(encoding="utf-8")


def _extrair_valores_check(sql: str, nome_constraint: str) -> list[str]:
    padrao = rf"ADD CONSTRAINT {re.escape(nome_constraint)} CHECK\s*\((.*?)\);"
    m = re.search(padrao, sql, flags=re.DOTALL)
    assert m is not None, f"Constraint {nome_constraint} nao encontrada no SQL"
    return re.findall(r"'([^']+)'", m.group(1))


def test_arquivo_existe_com_transacao_begin_commit():
    assert MIG_015.exists()
    sql = _ler_sql()
    sem_comentarios = "\n".join(
        linha for linha in sql.splitlines() if not linha.lstrip().startswith("--")
    ).strip()
    assert sem_comentarios.startswith("BEGIN;")
    assert sem_comentarios.endswith("COMMIT;")


def test_trava_reexecucao_em_schema_migration():
    sql = _ler_sql()
    blocos_do = re.findall(r"DO \$\$(.*?)\$\$;", sql, flags=re.DOTALL)
    assert len(blocos_do) >= 2, "Esperados blocos DO $$ de trava inicial e conferencia final"
    trava = blocos_do[0]
    assert "auditoria.schema_migration" in trava
    assert "'015_d4_documentos'" in trava
    assert "RAISE EXCEPTION" in trava
    assert "015_d4_documentos já aplicado" in trava
    assert "Não rode de novo." in trava


def test_vinculo_dossie_d4_empresa_rota_sul():
    sql = _ler_sql()
    m = re.search(
        r"UPDATE\s+erp\.dossie\s+SET\s+empresa_id\s*=.*?;",
        sql,
        flags=re.DOTALL | re.IGNORECASE,
    )
    assert m is not None
    stmt = m.group(0)
    assert "'emp:rota_sul_d4'" in stmt
    assert "codigo = 'D4'" in stmt
    assert "empresa_id IS NULL" in stmt


def test_check_documento_secao_superconjunto_d1_d2_d3_d4():
    sql_015 = _ler_sql(MIG_015)
    sql_011 = _ler_sql(MIG_011)
    assert (
        "ALTER TABLE erp.documento_secao DROP CONSTRAINT IF EXISTS documento_secao_documento_check;"
        in sql_015
    )
    valores_015 = _extrair_valores_check(sql_015, "documento_secao_documento_check")
    valores_011 = _extrair_valores_check(sql_011, "documento_secao_documento_check")

    esperados = DOCS_D1 + DOCS_D2 + DOCS_D3 + DOCS_D4
    assert set(valores_011).issubset(set(valores_015))
    assert valores_015 == esperados
    assert len(valores_015) == len(set(valores_015))


def test_check_criterio_conformidade_matriz_superconjunto_d1_d2_d3_d4():
    sql_015 = _ler_sql(MIG_015)
    sql_011 = _ler_sql(MIG_011)
    assert (
        "ALTER TABLE auditoria.criterio_conformidade DROP CONSTRAINT IF EXISTS d1_matriz_criterio_matriz_check;"
        in sql_015
    )
    assert (
        "ALTER TABLE auditoria.criterio_conformidade DROP CONSTRAINT IF EXISTS criterio_conformidade_matriz_check;"
        in sql_015
    )
    valores_015 = _extrair_valores_check(sql_015, "d1_matriz_criterio_matriz_check")
    valores_011 = _extrair_valores_check(sql_011, "d1_matriz_criterio_matriz_check")

    esperados = MATRIZES_D1 + MATRIZES_D2 + MATRIZES_D3 + MATRIZES_D4
    assert set(valores_011).issubset(set(valores_015))
    assert valores_015 == esperados
    assert len(valores_015) == len(set(valores_015))


def test_views_quarentena_e_placar_com_pg_get_viewdef():
    sql = _ler_sql()
    assert "pg_get_viewdef('auditoria.vw_pendencias_quarentena'::regclass)" in sql
    assert "position('''D4''::text' IN v_def) = 0" in sql

    for trecho in [
        "'d4_classificacao_bancaria'::text",
        "JOIN erp.movimento_bancario",
        "JOIN erp.conta_bancaria",
        "COALESCE(cb.regra, ''::text)",
        "'d4_premissas_apuradas'::text",
        "'Premissas apuradas '::text || pa.periodo_referencia",
        "'d4_evidencia_documental'::text",
        "ev.selecionada = true",
        "'d4_documentos'::text",
        "FROM erp.documento_secao sec",
        "sec.dossie = 'D4'::text",
        "'diario_ia'::text",
        "FROM auditoria.diario_ia ia",
        "ia.dossie = 'D4'::text",
    ]:
        assert trecho in sql, f"Trecho ausente nas views: {trecho}"

    assert "pg_get_viewdef('auditoria.vw_placar_conformidade'::regclass)" in sql
    assert "'ARRAY[''D1''::text, ''D2''::text, ''D3''::text]'" in sql
    assert "'ARRAY[''D1''::text, ''D2''::text, ''D3''::text, ''D4''::text]'" in sql


def test_registro_em_schema_migration():
    sql = _ler_sql()
    m = re.search(
        r"INSERT INTO auditoria\.schema_migration.*?ON CONFLICT DO NOTHING;",
        sql,
        flags=re.DOTALL,
    )
    assert m is not None
    assert "'015_d4_documentos'" in m.group(0)


def test_conferencia_final_antes_do_commit():
    sql = _ler_sql()
    blocos_do = re.findall(r"DO \$\$(.*?)\$\$;", sql, flags=re.DOTALL)
    assert len(blocos_do) >= 2
    conf = blocos_do[-1]
    assert "pg_get_constraintdef" in conf
    assert "documento_secao_documento_check" in conf
    assert "d1_matriz_criterio_matriz_check" in conf
    assert "erp.dossie" in conf
    assert "'emp:rota_sul_d4'" in conf
    assert "pg_get_viewdef('auditoria.vw_pendencias_quarentena'::regclass)" in conf
    assert "pg_get_viewdef('auditoria.vw_placar_conformidade'::regclass)" in conf
    assert "auditoria.schema_migration" in conf
    for v in DOCS_D1 + DOCS_D2 + DOCS_D3 + DOCS_D4 + MATRIZES_D1 + MATRIZES_D2 + MATRIZES_D3 + MATRIZES_D4:
        assert f"'{v}'" in conf
    assert sql.rfind("DO $$") < sql.rfind("COMMIT;")
