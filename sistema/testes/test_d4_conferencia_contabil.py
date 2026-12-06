import copy
import pytest

from sistema.d4.conferencia_contabil import (
    EMPRESA_MEIA_PONTE,
    EMPRESA_ROTA_SUL,
    montar_conferencia,
)


def _fixture_fechada() -> dict:
    """Fixture pequena em memória com abertura, movimento mensal, encerramento e 2 bancos."""
    return {
        "empresa": [
            {"id": EMPRESA_ROTA_SUL, "chave": "emp:rota_sul_d4", "nome_curto": "Rota Sul"},
            {"id": EMPRESA_MEIA_PONTE, "chave": "emp:meia_ponte", "nome_curto": "Meia Ponte"},
        ],
        "conta_contabil": [
            {"id": 1, "empresa_id": 2, "codigo": "1.1.02.001", "nome": "Bancos c/c – Matriz", "natureza": "D"},
            {"id": 2, "empresa_id": 2, "codigo": "1.1.02.002", "nome": "Bancos c/c – Filial", "natureza": "D"},
            {
                "id": 3,
                "empresa_id": 2,
                "codigo": "1.1.02.003",
                "nome": "Transferências entre contas bancárias – em trânsito",
                "natureza": "D",
            },
            {"id": 4, "empresa_id": 2, "codigo": "3.1.01.001", "nome": "Capital social", "natureza": "C"},
            {"id": 5, "empresa_id": 2, "codigo": "3.2.01.001", "nome": "Lucros acumulados", "natureza": "C"},
            {"id": 6, "empresa_id": 2, "codigo": "4.1.01.001", "nome": "Receita de vendas", "natureza": "C"},
        ],
        "lancamento": [
            {
                "id": 10,
                "empresa_id": 2,
                "chave": "lanc:2025:0001",
                "numero_lancamento": 1,
                "data_lancamento": "2025-01-01",
                "tag_ref": "ABERTURA",
                "historico": "Saldos de abertura",
            },
            {
                "id": 11,
                "empresa_id": 2,
                "chave": "lanc:2025:0002",
                "numero_lancamento": 2,
                "data_lancamento": "2025-01-10",
                "tag_ref": "DOC1",
                "historico": "Venda recebida na matriz",
            },
            {
                "id": 12,
                "empresa_id": 2,
                "chave": "lanc:2025:0003",
                "numero_lancamento": 3,
                "data_lancamento": "2025-12-15",
                "tag_ref": "DOC2",
                "historico": "Venda recebida na filial",
            },
            {
                "id": 13,
                "empresa_id": 2,
                "chave": "lanc:2025:0004",
                "numero_lancamento": 4,
                "data_lancamento": "2025-12-31",
                "tag_ref": "APURAÇÃO 2025",
                "historico": "Apuração do resultado de 2025",
            },
        ],
        "partida": [
            # Abertura: Banco Matriz 1000, Banco Filial 500, Capital -1500
            {"id": 1, "lancamento_id": 10, "conta_id": 1, "dc": "D", "valor_centavos": 1000},
            {"id": 2, "lancamento_id": 10, "conta_id": 2, "dc": "D", "valor_centavos": 500},
            {"id": 3, "lancamento_id": 10, "conta_id": 4, "dc": "C", "valor_centavos": 1500},
            # 2025-01: Venda 300 na Matriz
            {"id": 4, "lancamento_id": 11, "conta_id": 1, "dc": "D", "valor_centavos": 300},
            {"id": 5, "lancamento_id": 11, "conta_id": 6, "dc": "C", "valor_centavos": 300},
            # 2025-12: Venda 200 na Filial
            {"id": 6, "lancamento_id": 12, "conta_id": 2, "dc": "D", "valor_centavos": 200},
            {"id": 7, "lancamento_id": 12, "conta_id": 6, "dc": "C", "valor_centavos": 200},
            # 2025-12 encerramento: zera receita 500 para lucros acumulados
            {"id": 8, "lancamento_id": 13, "conta_id": 6, "dc": "D", "valor_centavos": 500},
            {"id": 9, "lancamento_id": 13, "conta_id": 5, "dc": "C", "valor_centavos": 500},
        ],
        "saldo": [
            # abertura_d1 (2024-12)
            {"id": 1, "empresa_id": 2, "conta_id": 1, "periodo": "2024-12", "fonte": "abertura_d1",
             "saldo_anterior_centavos": 0, "debito_centavos": 1000, "credito_centavos": 0, "saldo_atual_centavos": 1000},
            {"id": 2, "empresa_id": 2, "conta_id": 2, "periodo": "2024-12", "fonte": "abertura_d1",
             "saldo_anterior_centavos": 0, "debito_centavos": 500, "credito_centavos": 0, "saldo_atual_centavos": 500},
            {"id": 3, "empresa_id": 2, "conta_id": 4, "periodo": "2024-12", "fonte": "abertura_d1",
             "saldo_anterior_centavos": 0, "debito_centavos": 0, "credito_centavos": 1500, "saldo_atual_centavos": -1500},
            # balancete_xlsx (2025-01)
            {"id": 4, "empresa_id": 2, "conta_id": 1, "periodo": "2025-01", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": 1000, "debito_centavos": 300, "credito_centavos": 0, "saldo_atual_centavos": 1300},
            {"id": 5, "empresa_id": 2, "conta_id": 2, "periodo": "2025-01", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": 500, "debito_centavos": 0, "credito_centavos": 0, "saldo_atual_centavos": 500},
            {"id": 6, "empresa_id": 2, "conta_id": 4, "periodo": "2025-01", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": -1500, "debito_centavos": 0, "credito_centavos": 0, "saldo_atual_centavos": -1500},
            {"id": 7, "empresa_id": 2, "conta_id": 6, "periodo": "2025-01", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": 0, "debito_centavos": 0, "credito_centavos": 300, "saldo_atual_centavos": -300},
            # balancete_xlsx (2025-12-antes e 2025-12-pos)
            {"id": 8, "empresa_id": 2, "conta_id": 1, "periodo": "2025-12-antes", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": 1300, "debito_centavos": 0, "credito_centavos": 0, "saldo_atual_centavos": 1300},
            {"id": 9, "empresa_id": 2, "conta_id": 2, "periodo": "2025-12-antes", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": 500, "debito_centavos": 200, "credito_centavos": 0, "saldo_atual_centavos": 700},
            {"id": 10, "empresa_id": 2, "conta_id": 4, "periodo": "2025-12-antes", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": -1500, "debito_centavos": 0, "credito_centavos": 0, "saldo_atual_centavos": -1500},
            {"id": 11, "empresa_id": 2, "conta_id": 6, "periodo": "2025-12-antes", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": -300, "debito_centavos": 0, "credito_centavos": 200, "saldo_atual_centavos": -500},
            {"id": 12, "empresa_id": 2, "conta_id": 1, "periodo": "2025-12-pos", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": 1300, "debito_centavos": 0, "credito_centavos": 0, "saldo_atual_centavos": 1300},
            {"id": 13, "empresa_id": 2, "conta_id": 2, "periodo": "2025-12-pos", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": 500, "debito_centavos": 200, "credito_centavos": 0, "saldo_atual_centavos": 700},
            {"id": 14, "empresa_id": 2, "conta_id": 4, "periodo": "2025-12-pos", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": -1500, "debito_centavos": 0, "credito_centavos": 0, "saldo_atual_centavos": -1500},
            {"id": 15, "empresa_id": 2, "conta_id": 5, "periodo": "2025-12-pos", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": 0, "debito_centavos": 0, "credito_centavos": 500, "saldo_atual_centavos": -500},
            {"id": 16, "empresa_id": 2, "conta_id": 6, "periodo": "2025-12-pos", "fonte": "balancete_xlsx",
             "saldo_anterior_centavos": -300, "debito_centavos": 500, "credito_centavos": 200, "saldo_atual_centavos": 0},
            # razao anual (2025)
            {"id": 17, "empresa_id": 2, "conta_id": 1, "periodo": "2025", "fonte": "razao",
             "saldo_anterior_centavos": None, "debito_centavos": None, "credito_centavos": None, "saldo_atual_centavos": 1300},
            {"id": 18, "empresa_id": 2, "conta_id": 2, "periodo": "2025", "fonte": "razao",
             "saldo_anterior_centavos": None, "debito_centavos": None, "credito_centavos": None, "saldo_atual_centavos": 700},
            {"id": 19, "empresa_id": 2, "conta_id": 4, "periodo": "2025", "fonte": "razao",
             "saldo_anterior_centavos": None, "debito_centavos": None, "credito_centavos": None, "saldo_atual_centavos": -1500},
            {"id": 20, "empresa_id": 2, "conta_id": 5, "periodo": "2025", "fonte": "razao",
             "saldo_anterior_centavos": None, "debito_centavos": None, "credito_centavos": None, "saldo_atual_centavos": -500},
            {"id": 21, "empresa_id": 2, "conta_id": 6, "periodo": "2025", "fonte": "razao",
             "saldo_anterior_centavos": None, "debito_centavos": None, "credito_centavos": None, "saldo_atual_centavos": 0},
        ],
        "ext_balancete_linha": [
            {"id": 1, "arquivo_id": 99, "fonte": "xlsx", "periodo": "2025-01", "conta_codigo": "1.1.02.001",
             "conta_nome": "Bancos c/c – Matriz", "saldo_anterior_centavos": 1000, "debito_centavos": 300,
             "credito_centavos": 0, "saldo_atual_centavos": 1300},
            {"id": 2, "arquivo_id": 99, "fonte": "xlsx", "periodo": "2025-01", "conta_codigo": "1.1.02.002",
             "conta_nome": "Bancos c/c – Filial", "saldo_anterior_centavos": 500, "debito_centavos": 0,
             "credito_centavos": 0, "saldo_atual_centavos": 500},
            {"id": 3, "arquivo_id": 99, "fonte": "xlsx", "periodo": "2025-01", "conta_codigo": "3.1.01.001",
             "conta_nome": "Capital social", "saldo_anterior_centavos": -1500, "debito_centavos": 0,
             "credito_centavos": 0, "saldo_atual_centavos": -1500},
            {"id": 4, "arquivo_id": 99, "fonte": "xlsx", "periodo": "2025-01", "conta_codigo": "4.1.01.001",
             "conta_nome": "Receita de vendas", "saldo_anterior_centavos": 0, "debito_centavos": 0,
             "credito_centavos": 300, "saldo_atual_centavos": -300},
            {"id": 5, "arquivo_id": 99, "fonte": "xlsx", "periodo": "2025-12-pos", "conta_codigo": "1.1.02.001",
             "conta_nome": "Bancos c/c – Matriz", "saldo_anterior_centavos": 1300, "debito_centavos": 0,
             "credito_centavos": 0, "saldo_atual_centavos": 1300},
            {"id": 6, "arquivo_id": 99, "fonte": "xlsx", "periodo": "2025-12-pos", "conta_codigo": "1.1.02.002",
             "conta_nome": "Bancos c/c – Filial", "saldo_anterior_centavos": 500, "debito_centavos": 200,
             "credito_centavos": 0, "saldo_atual_centavos": 700},
            {"id": 7, "arquivo_id": 99, "fonte": "xlsx", "periodo": "2025-12-pos", "conta_codigo": "3.1.01.001",
             "conta_nome": "Capital social", "saldo_anterior_centavos": -1500, "debito_centavos": 0,
             "credito_centavos": 0, "saldo_atual_centavos": -1500},
            {"id": 8, "arquivo_id": 99, "fonte": "xlsx", "periodo": "2025-12-pos", "conta_codigo": "3.2.01.001",
             "conta_nome": "Lucros acumulados", "saldo_anterior_centavos": 0, "debito_centavos": 0,
             "credito_centavos": 500, "saldo_atual_centavos": -500},
            {"id": 9, "arquivo_id": 99, "fonte": "xlsx", "periodo": "2025-12-pos", "conta_codigo": "4.1.01.001",
             "conta_nome": "Receita de vendas", "saldo_anterior_centavos": -300, "debito_centavos": 500,
             "credito_centavos": 200, "saldo_atual_centavos": 0},
        ],
        "bru_arquivo": [
            {"id": 99, "nome": "Balancetes_Verificacao_Mensais_2025-2026.xlsx"},
        ],
        "conta_bancaria": [
            {"id": 1, "empresa_id": 2, "chave": "cta:meridional:matriz", "descricao": "Conta Matriz"},
            {"id": 2, "empresa_id": 2, "chave": "cta:meridional:filial", "descricao": "Conta Filial"},
            {"id": 3, "empresa_id": 3, "chave": "cta:goiania:meia_ponte", "descricao": "Conta Meia Ponte"},
        ],
        "movimento_bancario": [
            {"id": 1, "conta_bancaria_id": 1, "data_movimento": "2025-01-10", "tipo_dc": "C",
             "valor_centavos": 100, "saldo_apos_centavos": 1100},
            {"id": 2, "conta_bancaria_id": 1, "data_movimento": "2025-01-10", "tipo_dc": "C",
             "valor_centavos": 200, "saldo_apos_centavos": 1300},
            {"id": 3, "conta_bancaria_id": 1, "data_movimento": "2025-12-20", "tipo_dc": "C",
             "valor_centavos": 0, "saldo_apos_centavos": 1300},
            {"id": 4, "conta_bancaria_id": 2, "data_movimento": "2025-01-15", "tipo_dc": "C",
             "valor_centavos": 0, "saldo_apos_centavos": 500},
            {"id": 5, "conta_bancaria_id": 2, "data_movimento": "2025-12-15", "tipo_dc": "C",
             "valor_centavos": 200, "saldo_apos_centavos": 700},
            # Movimento da Meia Ponte não entra na conciliação da Rota Sul
            {"id": 6, "conta_bancaria_id": 3, "data_movimento": "2026-01-10", "tipo_dc": "C",
             "valor_centavos": 999, "saldo_apos_centavos": 999},
        ],
    }


def test_estrutura_saida_e_conferencia_fechada():
    base = _fixture_fechada()
    snapshot = copy.deepcopy(base)

    res = montar_conferencia(base)

    assert set(res.keys()) == {
        "partidas_desbalanceadas",
        "razao_vs_saldo",
        "saldo_vs_balancete",
        "banco_contabil_vs_extrato",
        "achados",
    }
    assert base == snapshot
    assert res["partidas_desbalanceadas"] == []
    assert res["razao_vs_saldo"] == []

    # Apenas a conta em trânsito (1.1.02.003, sem partidas) não aparece no balancete
    assert len(res["saldo_vs_balancete"]) == 1
    assert res["saldo_vs_balancete"][0]["tipo"] == "conta_so_no_banco"
    assert res["saldo_vs_balancete"][0]["conta_codigo"] == "1.1.02.003"
    assert res["saldo_vs_balancete"][0]["qtd_partidas"] == 0

    # 2 bancos × 2 meses = 4 comparações conciliadas; conta em trânsito não entra
    bancos = res["banco_contabil_vs_extrato"]
    assert len(bancos) == 4
    assert {b["conta_contabil_codigo"] for b in bancos} == {"1.1.02.001", "1.1.02.002"}
    assert all(b["conciliado"] and b["diferenca_centavos"] == 0 for b in bancos)
    # Em 2025-01 na matriz há dois movimentos no mesmo dia: deve escolher id=2 (saldo 1300)
    jan_matriz = next(b for b in bancos if b["conta_bancaria_id"] == 1 and b["mes"] == "2025-01")
    assert jan_matriz["ultimo_movimento_id"] == 2
    assert jan_matriz["saldo_extrato_centavos"] == 1300

    # Achado obrigatório da Meia Ponte com contagem 0
    mp = next(a for a in res["achados"] if a["codigo"] == "meia_ponte_sem_contabilidade")
    assert mp["empresa_id"] == EMPRESA_MEIA_PONTE
    assert mp["detalhes"]["qtd_lancamentos"] == 0


def test_detecta_partidas_desbalanceadas_e_lancamento_sem_partidas():
    base = {
        "conta_contabil": [
            {"id": 1, "empresa_id": 2, "codigo": "1.1.01.001", "nome": "Caixa", "natureza": "D"},
            {"id": 2, "empresa_id": 2, "codigo": "4.1.01.001", "nome": "Receita", "natureza": "C"},
        ],
        "lancamento": [
            {"id": 1, "empresa_id": 2, "chave": "l:1", "data_lancamento": "2025-01-02", "numero_lancamento": 1},
            {"id": 2, "empresa_id": 2, "chave": "l:2", "data_lancamento": "2025-01-03", "numero_lancamento": 2},
            {"id": 3, "empresa_id": 2, "chave": "l:3", "data_lancamento": "2025-01-04", "numero_lancamento": 3},
        ],
        "partida": [
            {"id": 1, "lancamento_id": 1, "conta_id": 1, "dc": "D", "valor_centavos": 100},
            {"id": 2, "lancamento_id": 1, "conta_id": 2, "dc": "C", "valor_centavos": 100},
            {"id": 3, "lancamento_id": 2, "conta_id": 1, "dc": "D", "valor_centavos": 250},
            {"id": 4, "lancamento_id": 2, "conta_id": 2, "dc": "C", "valor_centavos": 200},
        ],
    }

    res = montar_conferencia(base)
    desb = res["partidas_desbalanceadas"]

    assert [d["lancamento_id"] for d in desb] == [2, 3]
    assert desb[0]["debito_centavos"] == 250
    assert desb[0]["credito_centavos"] == 200
    assert desb[0]["diferenca_centavos"] == 50
    assert desb[1]["qtd_partidas"] == 0
    assert any(a["codigo"] == "partidas_desbalanceadas" for a in res["achados"])


def test_detecta_diferencas_razao_vs_saldo_por_fonte():
    base = _fixture_fechada()
    # Altera débito e saldo atual em balancete_xlsx (2025-01, conta 1)
    for s in base["saldo"]:
        if s["id"] == 4:
            s["debito_centavos"] = 350
            s["saldo_atual_centavos"] = 1350
        if s["id"] == 17:
            # Altera razão anual 2025 da conta 1
            s["saldo_atual_centavos"] = 1200
    # Remove linha não-nula de 2025-01 da fonte balancete_xlsx (conta 6)
    base["saldo"] = [s for s in base["saldo"] if s["id"] != 7]

    res = montar_conferencia(base)
    diffs = res["razao_vs_saldo"]

    assert len(diffs) == 3
    por_chave = {(d["fonte"], d["periodo"], d["conta_codigo"], d["tipo"]): d for d in diffs}

    d_xlsx = por_chave[("balancete_xlsx", "2025-01", "1.1.02.001", "diferenca_valor")]
    assert d_xlsx["diferenca"]["debito_centavos"] == -50
    assert d_xlsx["diferenca"]["saldo_atual_centavos"] == -50

    d_aus = por_chave[("balancete_xlsx", "2025-01", "4.1.01.001", "ausente_em_saldo")]
    assert d_aus["recalculado"]["saldo_atual_centavos"] == -300

    d_raz = por_chave[("razao", "2025", "1.1.02.001", "diferenca_valor")]
    assert d_raz["diferenca"]["saldo_atual_centavos"] == 100


def test_saldo_vs_balancete_contas_sem_correspondencia_e_diferenca():
    base = _fixture_fechada()
    # Introduz diferença de valor na conta 1.1.02.001 em 2025-01
    base["ext_balancete_linha"][0]["saldo_atual_centavos"] = 1290
    # Introduz conta no balancete que não existe em conta_contabil
    base["ext_balancete_linha"].append(
        {
            "id": 99,
            "arquivo_id": 99,
            "fonte": "xlsx",
            "periodo": "2025-01",
            "conta_codigo": "9.9.99.999",
            "conta_nome": "Conta fantasma no balancete",
            "saldo_anterior_centavos": 0,
            "debito_centavos": 100,
            "credito_centavos": 0,
            "saldo_atual_centavos": 100,
        }
    )

    res = montar_conferencia(base)
    itens = res["saldo_vs_balancete"]
    tipos = {(i["tipo"], i["conta_codigo"]): i for i in itens}

    assert ("conta_so_no_balancete", "9.9.99.999") in tipos
    assert ("conta_so_no_banco", "1.1.02.003") in tipos
    diff_val = tipos[("diferenca_valor", "1.1.02.001")]
    assert diff_val["diferenca"]["saldo_atual_centavos"] == 10
    assert diff_val["arquivo"] == "Balancetes_Verificacao_Mensais_2025-2026.xlsx"


def test_banco_contabil_vs_extrato_divergencia_e_mes_sem_movimento():
    base = _fixture_fechada()
    # Divergência de 50 centavos no extrato da filial em 2025-12
    base["movimento_bancario"][4]["saldo_apos_centavos"] = 650
    # Remove movimento de 2025-01 da filial
    base["movimento_bancario"] = [m for m in base["movimento_bancario"] if m["id"] != 4]

    res = montar_conferencia(base)
    por_par = {(r["conta_bancaria_id"], r["mes"]): r for r in res["banco_contabil_vs_extrato"]}

    filial_dez = por_par[(2, "2025-12")]
    assert filial_dez["conciliado"] is False
    assert filial_dez["saldo_contabil_centavos"] == 700
    assert filial_dez["saldo_extrato_centavos"] == 650
    assert filial_dez["diferenca_centavos"] == 50

    filial_jan = por_par[(2, "2025-01")]
    assert filial_jan["conciliado"] is False
    assert filial_jan["saldo_extrato_centavos"] is None
    assert filial_jan["qtd_movimentos"] == 0
    assert any(a["codigo"] == "divergencia_banco_contabil_vs_extrato" for a in res["achados"])


def test_ignora_empresa_1_e_registra_meia_ponte_zero():
    base = {
        "lancamento": [
            # Empresa 1 (D2/D3 congelada) desbalanceada não deve contaminar o D4
            {"id": 900, "empresa_id": 1, "chave": "l:d3", "data_lancamento": "2025-01-05"},
        ],
        "partida": [
            {"id": 900, "lancamento_id": 900, "conta_id": 1, "dc": "D", "valor_centavos": 500},
        ],
    }

    res = montar_conferencia(base)

    assert res["partidas_desbalanceadas"] == []
    mp = next(a for a in res["achados"] if a["codigo"] == "meia_ponte_sem_contabilidade")
    assert mp["empresa_id"] == 3
    assert mp["detalhes"]["qtd_lancamentos"] == 0


def test_rejeita_dc_invalido():
    base = {
        "lancamento": [{"id": 1, "empresa_id": 2, "data_lancamento": "2025-01-05"}],
        "partida": [{"id": 1, "lancamento_id": 1, "conta_id": 1, "dc": "X", "valor_centavos": 100}],
    }
    with pytest.raises(ValueError, match="dc inválida"):
        montar_conferencia(base)
