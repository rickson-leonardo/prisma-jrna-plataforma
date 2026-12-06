"""Gerador do SQL de carga inicial das tabelas de homologacao do Dossie 4.

Funcao pura ``montar_sql_dados(base)`` sobre o dicionario produzido por
``sistema.d4.base.carregar()`` e gravacao em ``docs/revisao_d4_sql/01_popular_tabelas_d4.sql``.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Mapping, Sequence

from sistema.d4 import classificar_banco, evidencias, indicadores
from sistema.d4.base import carregar
from sistema.d4.indicadores import EMPRESA_POR_SLUG, PERIODO_PREMISSAS
from sistema.d4.motor_reforma import EMPRESAS

_PLATAFORMA = Path(__file__).resolve().parents[2]
SAIDA_SQL_PADRAO = _PLATAFORMA / "docs" / "revisao_d4_sql" / "01_popular_tabelas_d4.sql"

ORIGEM_MOTOR = "motor_d4"
STATUS_PENDENTE = "pendente_revisao"


def _sql_str(valor: str | None) -> str:
    """Formata string como literal SQL com escape de aspas simples, ou NULL."""
    if valor is None:
        return "NULL"
    return "'" + str(valor).replace("'", "''") + "'"


def _sql_bool(valor: bool) -> str:
    return "TRUE" if valor else "FALSE"


def _sql_num(valor: Decimal | int | str) -> str:
    dec = Decimal(str(valor)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return f"{dec:f}"


def _preparar_evidencias(candidatos: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Converte empresa para empresa_id e desambigua colisoes da chave UNIQUE sem perder linhas."""
    linhas: list[dict[str, Any]] = [
        {**c, "empresa_id": EMPRESA_POR_SLUG[c["empresa"]]} for c in candidatos
    ]
    vistos: set[tuple[int, str, str, str]] = set()
    ordem = [i for i, c in enumerate(linhas) if c.get("selecionada")] + [
        i for i, c in enumerate(linhas) if not c.get("selecionada")
    ]
    for i in ordem:
        item = linhas[i]
        emp_id = int(item["empresa_id"])
        cat = str(item["categoria"])
        doc = str(item["documento"])
        comp = str(item.get("competencia") or "")
        chave = (emp_id, cat, doc, comp)
        if chave in vistos:
            doc_ref = str(item.get("doc_ref") or "").strip()
            arq = item.get("arquivo")
            sufixos: list[str] = []
            if doc_ref and doc_ref not in doc:
                sufixos.append(doc_ref)
            if arq:
                sufixos.append(Path(str(arq)).stem)
            escolhido: str | None = None
            for suf in sufixos:
                tentativa = f"{doc} [{suf}]"
                if (emp_id, cat, tentativa, comp) not in vistos:
                    escolhido = tentativa
                    break
            if escolhido is None:
                n = 2
                while (emp_id, cat, f"{doc} [#{n}]", comp) in vistos:
                    n += 1
                escolhido = f"{doc} [#{n}]"
            doc = escolhido
            chave = (emp_id, cat, doc, comp)
        vistos.add(chave)
        item["documento"] = doc
    return linhas


def montar_sql_dados(base: Mapping[str, Any]) -> str:
    """Gera o SQL de carga das 3 tabelas d4_* a partir da base carregada em memoria."""
    classificados = sorted(classificar_banco.classificar(base), key=lambda r: int(r["id"]))
    ind = indicadores.montar_indicadores(base)
    matriz = evidencias.montar_matriz_completa(base, ind)
    evid_linhas = _preparar_evidencias(matriz["candidatos"])

    premissas = ind["premissas_apuradas"]
    fonte_prem = str(premissas.get("fonte") or f"Apuração automática ({PERIODO_PREMISSAS}) sobre base D4")

    n_cls = len(classificados)
    n_prem = len(EMPRESAS)
    n_evid = len(evid_linhas)
    n_evid_sel = sum(1 for e in evid_linhas if e.get("selecionada"))

    linhas: list[str] = [
        "-- D4 · SQL 01: carga inicial das tabelas de homologacao do Dossie 4.",
        "-- Gerado por sistema/d4/gerar_sql_dados.py (origem_registro = 'motor_d4', status_validacao = 'pendente_revisao').",
        "-- Rodar UMA vez, depois da migracao 014_d4_homologacao.sql. Se rodar de novo, a trava interrompe.",
        "BEGIN;",
        "",
        "DO $$",
        "BEGIN",
        "    IF to_regclass('erp.d4_classificacao_bancaria') IS NULL",
        "       OR to_regclass('erp.d4_premissas_apuradas') IS NULL",
        "       OR to_regclass('erp.d4_evidencia_documental') IS NULL THEN",
        "        RAISE EXCEPTION 'Rode antes a migracao 014_d4_homologacao.sql.';",
        "    END IF;",
        "    IF EXISTS (SELECT 1 FROM erp.d4_classificacao_bancaria WHERE origem_registro = 'motor_d4')",
        "       OR EXISTS (SELECT 1 FROM erp.d4_premissas_apuradas WHERE origem_registro = 'motor_d4')",
        "       OR EXISTS (SELECT 1 FROM erp.d4_evidencia_documental WHERE origem_registro = 'motor_d4') THEN",
        "        RAISE EXCEPTION '01_popular_tabelas_d4 já aplicado (ao menos uma tabela d4_* já possui linhas de motor_d4). Não rode de novo.';",
        "    END IF;",
        "END $$;",
        "",
    ]

    # 1. erp.d4_classificacao_bancaria
    linhas.append(f"-- 1. erp.d4_classificacao_bancaria ({n_cls} linhas)")
    if classificados:
        linhas.append(
            "INSERT INTO erp.d4_classificacao_bancaria ("
            "movimento_bancario_id, categoria, regra, creditavel_ibs_cbs, contraparte, "
            "origem_registro, status_validacao"
            ") VALUES"
        )
        valores_cls = [
            "    ("
            f"{int(m['id'])}, "
            f"{_sql_str(m['categoria'])}, "
            f"{_sql_str(m.get('regra'))}, "
            f"{_sql_str(m['creditavel_ibs_cbs'])}, "
            f"{_sql_str(m.get('contraparte'))}, "
            f"{_sql_str(ORIGEM_MOTOR)}, "
            f"{_sql_str(STATUS_PENDENTE)}"
            ")"
            for m in classificados
        ]
        linhas.append(",\n".join(valores_cls) + ";")
    linhas.append("")

    # 2. erp.d4_premissas_apuradas
    linhas.append(f"-- 2. erp.d4_premissas_apuradas ({n_prem} linhas)")
    linhas.append(
        "INSERT INTO erp.d4_premissas_apuradas ("
        "empresa_id, periodo_referencia, "
        "receita_bruta_centavos, vendas_b2b_centavos, vendas_b2c_centavos, pct_interestadual, "
        "importados_centavos, compras_nacionais_centavos, servicos_logisticos_aduaneiros_centavos, "
        "fretes_sobre_vendas_centavos, outras_creditaveis_centavos, total_creditaveis_centavos, "
        "fonte, origem_registro, status_validacao"
        ") VALUES"
    )
    valores_prem: list[str] = []
    for slug in EMPRESAS:
        emp_id = EMPRESA_POR_SLUG[slug]
        p = premissas[slug]
        valores_prem.append(
            "    ("
            f"{emp_id}, "
            f"{_sql_str(PERIODO_PREMISSAS)}, "
            f"{int(p['receita_bruta'])}, "
            f"{int(p['vendas_b2b'])}, "
            f"{int(p['vendas_b2c'])}, "
            f"{_sql_num(p['pct_interestadual'])}, "
            f"{int(p['importados'])}, "
            f"{int(p['compras_nacionais'])}, "
            f"{int(p['servicos_logisticos_aduaneiros'])}, "
            f"{int(p['fretes_sobre_vendas'])}, "
            f"{int(p['outras_creditaveis'])}, "
            f"{int(p['total_creditaveis'])}, "
            f"{_sql_str(fonte_prem)}, "
            f"{_sql_str(ORIGEM_MOTOR)}, "
            f"{_sql_str(STATUS_PENDENTE)}"
            ")"
        )
    linhas.append(",\n".join(valores_prem) + ";")
    linhas.append("")

    # 3. erp.d4_evidencia_documental
    linhas.append(f"-- 3. erp.d4_evidencia_documental ({n_evid} linhas; {n_evid_sel} selecionadas)")
    if evid_linhas:
        linhas.append(
            "INSERT INTO erp.d4_evidencia_documental ("
            "empresa_id, categoria, documento, arquivo, arquivo_existe, competencia, "
            "valor_centavos, informacao_extraida, pergunta_parte_ii, indicador, doc_ref, "
            "selecionada, origem_registro, status_validacao"
            ") VALUES"
        )
        valores_evid = [
            "    ("
            f"{int(e['empresa_id'])}, "
            f"{_sql_str(e['categoria'])}, "
            f"{_sql_str(e['documento'])}, "
            f"{_sql_str(e.get('arquivo'))}, "
            f"{_sql_bool(bool(e.get('arquivo_existe')))}, "
            f"{_sql_str(e.get('competencia') or '')}, "
            f"{int(e['valor_centavos'])}, "
            f"{_sql_str(e['informacao_extraida'])}, "
            f"{_sql_str(e['pergunta_parte_ii'])}, "
            f"{_sql_str(e['indicador'])}, "
            f"{_sql_str(e.get('doc_ref'))}, "
            f"{_sql_bool(bool(e.get('selecionada')))}, "
            f"{_sql_str(ORIGEM_MOTOR)}, "
            f"{_sql_str(STATUS_PENDENTE)}"
            ")"
            for e in evid_linhas
        ]
        linhas.append(",\n".join(valores_evid) + ";")
    linhas.append("")

    # Conferencia final
    linhas.extend(
        [
            "DO $$",
            "DECLARE",
            "    n_cls BIGINT;",
            "    n_prem BIGINT;",
            "    n_evid BIGINT;",
            "    n_evid_sel BIGINT;",
            "BEGIN",
            "    SELECT count(*) INTO n_cls",
            "      FROM erp.d4_classificacao_bancaria",
            "     WHERE origem_registro = 'motor_d4';",
            f"    IF n_cls <> {n_cls} THEN",
            f"        RAISE EXCEPTION 'Esperadas {n_cls} linhas em erp.d4_classificacao_bancaria (encontradas %); nada foi gravado.', n_cls;",
            "    END IF;",
            "",
            "    SELECT count(*) INTO n_prem",
            "      FROM erp.d4_premissas_apuradas",
            "     WHERE origem_registro = 'motor_d4';",
            f"    IF n_prem <> {n_prem} THEN",
            f"        RAISE EXCEPTION 'Esperadas {n_prem} linhas em erp.d4_premissas_apuradas (encontradas %); nada foi gravado.', n_prem;",
            "    END IF;",
            "",
            "    SELECT count(*), count(*) FILTER (WHERE selecionada) INTO n_evid, n_evid_sel",
            "      FROM erp.d4_evidencia_documental",
            "     WHERE origem_registro = 'motor_d4';",
            f"    IF n_evid <> {n_evid} OR n_evid_sel <> {n_evid_sel} THEN",
            f"        RAISE EXCEPTION 'Esperadas {n_evid} evidências ({n_evid_sel} selecionadas) em erp.d4_evidencia_documental (encontradas %, % selecionadas); nada foi gravado.', n_evid, n_evid_sel;",
            "    END IF;",
            "",
            "    IF EXISTS (",
            "        SELECT 1",
            "          FROM erp.d4_classificacao_bancaria t",
            "          JOIN erp.movimento_bancario m ON m.id = t.movimento_bancario_id",
            "          JOIN erp.conta_bancaria c ON c.id = m.conta_bancaria_id",
            "         WHERE c.empresa_id IN (1, 4, 5, 6)",
            "    ) OR EXISTS (",
            "        SELECT 1 FROM erp.d4_premissas_apuradas WHERE empresa_id IN (1, 4, 5, 6)",
            "    ) OR EXISTS (",
            "        SELECT 1 FROM erp.d4_evidencia_documental WHERE empresa_id IN (1, 4, 5, 6)",
            "    ) THEN",
            "        RAISE EXCEPTION 'Detectada linha de empresa fora do D4 (empresa_id IN (1, 4, 5, 6)); nada foi gravado.';",
            "    END IF;",
            "END $$;",
            "",
            "COMMIT;",
            "",
        ]
    )
    return "\n".join(linhas)


def gravar_sql_dados(
    saida_sql: Path | str | None = None,
    d4_dir: Path | str | None = None,
) -> Path:
    """Carrega a base da caixa de areia (lab_d4_caixa), monta e grava o SQL de carga."""
    destino = Path(saida_sql) if saida_sql is not None else SAIDA_SQL_PADRAO
    destino.parent.mkdir(parents=True, exist_ok=True)
    base = carregar(d4_dir)
    sql = montar_sql_dados(base)
    destino.write_text(sql, encoding="utf-8")
    return destino


if __name__ == "__main__":
    caminho = gravar_sql_dados()
    print(caminho)
