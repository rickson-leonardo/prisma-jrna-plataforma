"""Testes unitarios puros (sem banco) para sistema.d4.gerar_sql_dados."""

from __future__ import annotations

import copy
import re

from sistema.d4.gerar_sql_dados import (
    _preparar_evidencias,
    _sql_str,
    montar_sql_dados,
)


def _fixture_minima() -> dict:
    return {
        "empresa": [
            {"id": 2, "chave": "emp:rota_sul_d4", "pessoa_id": 2},
            {"id": 3, "chave": "emp:meia_ponte", "pessoa_id": 3},
        ],
        "estabelecimento": [
            {"id": 3, "empresa_id": 2, "tipo": "matriz", "uf": "SC"},
            {"id": 4, "empresa_id": 2, "tipo": "filial", "uf": "SC"},
            {"id": 5, "empresa_id": 3, "tipo": "matriz", "uf": "GO"},
        ],
        "conta_bancaria": [
            {"id": 1, "empresa_id": 2, "estabelecimento_id": 3},
            {"id": 2, "empresa_id": 2, "estabelecimento_id": 4},
            {"id": 3, "empresa_id": 3, "estabelecimento_id": 5},
        ],
        "pessoa": [
            {"id": 2, "nome_canonico": "Rota Sul Ltda", "tipo_pessoa": "PJ"},
            {"id": 3, "nome_canonico": "Meia Ponte Ltda", "tipo_pessoa": "PJ"},
            {"id": 10, "nome_canonico": "Auto Peças D'Ávila Ltda", "tipo_pessoa": "PJ"},
            {"id": 11, "nome_canonico": "João D'Orleans", "tipo_pessoa": "PF"},
        ],
        "pessoa_identificador": [
            {"id": 1, "pessoa_id": 10, "tipo_id": "CNPJ", "valor": "11.111.111/0001-11"},
            {"id": 2, "pessoa_id": 11, "tipo_id": "CPF", "valor": "111.111.111-11"},
        ],
        "movimento_bancario": [
            {
                "id": 101,
                "conta_bancaria_id": 1,
                "data_movimento": "2026-02-10",
                "tipo_dc": "C",
                "valor_centavos": 800_000,
                "historico": "Depósito de numerário – loja",
                "doc_ref": "DEP01",
            },
            {
                "id": 102,
                "conta_bancaria_id": 3,
                "data_movimento": "2026-03-05",
                "tipo_dc": "C",
                "valor_centavos": 250_000,
                "historico": "PIX recebido de pessoa física – D'Ávila Sócio (fictício)",
                "doc_ref": "PIX01",
            },
            {
                "id": 103,
                "conta_bancaria_id": 3,
                "data_movimento": "2026-03-10",
                "tipo_dc": "D",
                "valor_centavos": 160_000,
                "historico": "Débito – Frete de vendas",
                "doc_ref": "FRT01",
            },
        ],
        "documento_fiscal": [
            {
                "id": 1,
                "chave": "nrm:df:extdoc:D4/MP/nfe_1.pdf:1",
                "estabelecimento_id": 5,
                "tipo_documento": "NFe",
                "numero": "1001",
                "data_emissao": "2026-02-15",
                "emitente_pessoa_id": 3,
                "destinatario_pessoa_id": 10,
                "valor_total_centavos": 1_600_000,
                "uf_destino": "MG",
                "doc_ref": "NF1001",
            },
            {
                "id": 2,
                "chave": "nrm:df:extdoc:D4/MP/nfe_2.pdf:1",
                "estabelecimento_id": 5,
                "tipo_documento": "NFe",
                "numero": "1002",
                "data_emissao": "2026-02-20",
                "emitente_pessoa_id": 3,
                "destinatario_pessoa_id": 11,
                "valor_total_centavos": 400_000,
                "uf_destino": "GO",
                "doc_ref": "NF1002",
            },
        ],
        "recibo": [
            # Dois recibos com mesma chave UNIQUE (empresa 2, aluguel, Recibo Aluguel BOL005, 2026-01)
            {
                "id": 1,
                "chave": "nrm:rec:extdoc:D4/RS/M01_BOL005_Recibo.pdf:1",
                "estabelecimento_id": 3,
                "subtipo": "aluguel",
                "data_recibo": "2026-01-05",
                "competencia": "01/2026",
                "valor_centavos": 650_000,
                "doc_ref": "BOL005",
            },
            {
                "id": 2,
                "chave": "nrm:rec:extdoc:D4/RS/F01_BOL005_Recibo.pdf:1",
                "estabelecimento_id": 4,
                "subtipo": "aluguel",
                "data_recibo": "2026-01-05",
                "competencia": "01/2026",
                "valor_centavos": 480_000,
                "doc_ref": "BOL005",
            },
        ],
        "arquivos_d4": [
            {"caminho_relativo": "MP/nfe_1.pdf", "tamanho_bytes": 100},
            {"caminho_relativo": "MP/nfe_2.pdf", "tamanho_bytes": 100},
            {"caminho_relativo": "RS/M01_BOL005_Recibo.pdf", "tamanho_bytes": 100},
            {"caminho_relativo": "RS/F01_BOL005_Recibo.pdf", "tamanho_bytes": 100},
        ],
    }


def test_sql_str_escapa_aspas_simples_e_trata_none() -> None:
    assert _sql_str(None) == "NULL"
    assert _sql_str("") == "''"
    assert _sql_str("simples") == "'simples'"
    assert _sql_str("D'Ávila") == "'D''Ávila'"
    assert _sql_str("O'Brien's 'test'") == "'O''Brien''s ''test'''"


def test_montar_sql_dados_estrutura_trava_inserts_e_conferencia() -> None:
    base = _fixture_minima()
    snapshot = copy.deepcopy(base)

    sql = montar_sql_dados(base)
    assert base == snapshot  # funcao pura
    assert sql == montar_sql_dados(base)  # deterministica

    # Comeca com BEGIN; e termina com COMMIT;
    sem_comentarios = [ln for ln in sql.splitlines() if ln.strip() and not ln.lstrip().startswith("--")]
    assert sem_comentarios[0] == "BEGIN;"
    assert sem_comentarios[-1] == "COMMIT;"

    # Trava de reexecucao nas 3 tabelas
    assert "01_popular_tabelas_d4 já aplicado" in sql
    assert "Não rode de novo." in sql
    assert "FROM erp.d4_classificacao_bancaria WHERE origem_registro = 'motor_d4'" in sql
    assert "FROM erp.d4_premissas_apuradas WHERE origem_registro = 'motor_d4'" in sql
    assert "FROM erp.d4_evidencia_documental WHERE origem_registro = 'motor_d4'" in sql

    # INSERTs nas 3 tabelas com origem_registro e status_validacao
    assert "INSERT INTO erp.d4_classificacao_bancaria (" in sql
    assert "INSERT INTO erp.d4_premissas_apuradas (" in sql
    assert "INSERT INTO erp.d4_evidencia_documental (" in sql
    assert "'motor_d4', 'pendente_revisao'" in sql

    # Escape de aspas simples nos dados reais da fixture (D'Avila e D'Orleans)
    assert "'D''Ávila Sócio'" in sql
    assert "D''Ávila Ltda" in sql
    assert "D''Orleans" in sql

    # Premissas das 2 empresas com periodo_referencia e pct_interestadual numerico (80.0000 para MP)
    assert "(2, '2026-01..2026-08', 100000, 0, 100000, 0.0000," in sql
    assert "(3, '2026-01..2026-08', 250000, 200000, 50000, 80.0000," in sql

    # Conferencia final: contagens exatas (3 movs, 2 premissas, 4 evidencias) e guarda empresas 1,4,5,6
    assert "IF n_cls <> 3 THEN" in sql
    assert "IF n_prem <> 2 THEN" in sql
    assert "IF n_evid <> 4 OR n_evid_sel <> 4 THEN" in sql
    assert "empresa_id IN (1, 4, 5, 6)" in sql

    # Recibos duplicados desambiguados: ambos presentes e distintos
    assert "'Recibo Aluguel BOL005'" in sql
    assert "'Recibo Aluguel BOL005 [F01_BOL005_Recibo]'" in sql


def test_preparar_evidencias_desambigua_sem_perder_selecionadas() -> None:
    candidatos = [
        {
            "empresa": "rota_sul",
            "categoria": "fatura_utilidade",
            "documento": "Fatura Energia UC 1",
            "arquivo": "RS/a.pdf",
            "arquivo_existe": True,
            "competencia": "2026-07",
            "valor_centavos": 100,
            "informacao_extraida": "a",
            "pergunta_parte_ii": "15",
            "indicador": "despesas_creditaveis",
            "doc_ref": "DEB1",
            "selecionada": False,
        },
        {
            "empresa": "rota_sul",
            "categoria": "fatura_utilidade",
            "documento": "Fatura Energia UC 1",
            "arquivo": "RS/b.pdf",
            "arquivo_existe": True,
            "competencia": "2026-07",
            "valor_centavos": 200,
            "informacao_extraida": "b",
            "pergunta_parte_ii": "15",
            "indicador": "despesas_creditaveis",
            "doc_ref": "DEB2",
            "selecionada": True,
        },
        {
            "empresa": "rota_sul",
            "categoria": "fatura_utilidade",
            "documento": "Fatura Energia UC 1",
            "arquivo": None,
            "arquivo_existe": False,
            "competencia": "2026-07",
            "valor_centavos": 50,
            "informacao_extraida": "c",
            "pergunta_parte_ii": "15",
            "indicador": "despesas_creditaveis",
            "doc_ref": None,
            "selecionada": True,
        },
    ]
    preparadas = _preparar_evidencias(candidatos)
    assert len(preparadas) == 3
    assert sum(1 for p in preparadas if p["selecionada"]) == 2
    chaves = {(p["empresa_id"], p["categoria"], p["documento"], p["competencia"]) for p in preparadas}
    assert len(chaves) == 3
    # Primeira selecionada preserva o nome original sem sufixo
    assert preparadas[1]["documento"] == "Fatura Energia UC 1"
    # Segunda selecionada (sem doc_ref/arquivo) recebe fallback numerico
    assert re.search(r"\[#2\]$", preparadas[2]["documento"])
    # Nao selecionada recebe doc_ref
    assert preparadas[0]["documento"] == "Fatura Energia UC 1 [DEB1]"


def test_montar_sql_dados_base_vazia_nao_emite_insert_vazio() -> None:
    sql = montar_sql_dados({})
    assert "INSERT INTO erp.d4_classificacao_bancaria" not in sql
    assert "INSERT INTO erp.d4_evidencia_documental" not in sql
    assert "INSERT INTO erp.d4_premissas_apuradas" in sql
    assert "IF n_cls <> 0 THEN" in sql
    assert "IF n_prem <> 2 THEN" in sql
    assert "IF n_evid <> 0 OR n_evid_sel <> 0 THEN" in sql
