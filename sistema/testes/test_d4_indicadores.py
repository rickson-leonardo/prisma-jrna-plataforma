"""Testes unitarios puros (sem banco) para sistema.d4.indicadores."""

from __future__ import annotations

from decimal import Decimal

from sistema.d4.indicadores import (
    CITACOES_CARTA,
    FONTE_TETO_SIMPLES,
    PERIODO_PREMISSAS,
    TETO_SIMPLES,
    montar_indicadores,
)
from sistema.d4.motor_reforma import (
    CHAVES_MONETARIAS,
    PREMISSAS_ENUNCIADO,
    ROTULO_PROJECAO_ANUAL,
    simular_cenarios,
)


def _base_sintetica() -> dict:
    """Fixture pequena em memoria com valores sinteticos (sem gabarito do caso real)."""
    return {
        "empresa": [
            {"id": 2, "chave": "emp:rota_sul_d4", "pessoa_id": 2, "nome_curto": "Rota Sul"},
            {"id": 3, "chave": "emp:meia_ponte", "pessoa_id": 3, "nome_curto": "Meia Ponte"},
        ],
        "estabelecimento": [
            {"id": 3, "empresa_id": 2, "tipo": "matriz", "uf": "SC"},
            {"id": 4, "empresa_id": 2, "tipo": "filial", "uf": "SC"},
            {"id": 5, "empresa_id": 3, "tipo": "unico", "uf": "GO"},
        ],
        "conta_bancaria": [
            {"id": 1, "empresa_id": 2, "estabelecimento_id": 3, "chave": "cta:mat"},
            {"id": 2, "empresa_id": 2, "estabelecimento_id": 4, "chave": "cta:fil"},
            {"id": 3, "empresa_id": 3, "estabelecimento_id": 5, "chave": "cta:mp"},
        ],
        "conta_contabil": [
            {"id": 2, "empresa_id": 2, "codigo": "1.1.02.001", "nome": "Bancos Matriz", "grupo": 1, "natureza": "D"},
            {"id": 3, "empresa_id": 2, "codigo": "1.1.02.002", "nome": "Bancos Filial", "grupo": 1, "natureza": "D"},
            {"id": 7, "empresa_id": 2, "codigo": "1.1.05.001", "nome": "Estoques de mercadorias", "grupo": 1, "natureza": "D"},
            {"id": 15, "empresa_id": 2, "codigo": "4.1.01.001", "nome": "Receita de vendas - B2B (NF-e)", "grupo": 4, "natureza": "C"},
            {"id": 16, "empresa_id": 2, "codigo": "4.1.01.002", "nome": "Receita de vendas - varejo (loja)", "grupo": 4, "natureza": "C"},
            {"id": 17, "empresa_id": 2, "codigo": "4.1.02.001", "nome": "(-) Simples Nacional sobre vendas", "grupo": 4, "natureza": "C"},
            {"id": 18, "empresa_id": 2, "codigo": "4.2.01.001", "nome": "Custo das mercadorias vendidas", "grupo": 4, "natureza": "C"},
        ],
        "lancamento": [
            {"id": 1, "empresa_id": 2, "data_lancamento": "2025-10-10", "tag_ref": "NF-e 10", "historico": "Venda B2B"},
            {"id": 2, "empresa_id": 2, "data_lancamento": "2025-12-31", "tag_ref": "APURACAO 2025", "historico": "Encerramento"},
            {"id": 3, "empresa_id": 2, "data_lancamento": "2026-01-15", "tag_ref": "NF-e 20", "historico": "Venda B2B 2026"},
            {"id": 4, "empresa_id": 2, "data_lancamento": "2026-01-20", "tag_ref": "DOC1", "historico": "Venda varejo loja"},
            {"id": 5, "empresa_id": 2, "data_lancamento": "2026-02-10", "tag_ref": "TED1", "historico": "Transferencia Matriz -> Filial"},
        ],
        "partida": [
            {"id": 1, "lancamento_id": 1, "conta_id": 15, "dc": "C", "valor_centavos": 100_000},
            # Encerramento nao deve ser somado nem abatido da receita mensal
            {"id": 2, "lancamento_id": 2, "conta_id": 15, "dc": "D", "valor_centavos": 100_000},
            {"id": 3, "lancamento_id": 3, "conta_id": 15, "dc": "C", "valor_centavos": 800_000},
            {"id": 4, "lancamento_id": 4, "conta_id": 16, "dc": "C", "valor_centavos": 160_000},
            # Redutora e CMV nao entram na receita bruta
            {"id": 5, "lancamento_id": 3, "conta_id": 17, "dc": "C", "valor_centavos": 50_000},
            {"id": 6, "lancamento_id": 3, "conta_id": 18, "dc": "C", "valor_centavos": 30_000},
        ],
        "saldo": [
            {"id": 1, "empresa_id": 2, "conta_id": 7, "periodo": "2024-12", "fonte": "abertura", "saldo_atual_centavos": 50_000},
            {"id": 2, "empresa_id": 2, "conta_id": 7, "periodo": "2026-08", "fonte": "balancete", "saldo_atual_centavos": 90_000},
        ],
        "pessoa": [
            {"id": 2, "tipo_pessoa": "PJ", "nome_canonico": "Rota Sul"},
            {"id": 3, "tipo_pessoa": "PJ", "nome_canonico": "Meia Ponte"},
            {"id": 10, "tipo_pessoa": "PJ", "nome_canonico": "Cliente Alfa Ltda"},
            {"id": 11, "tipo_pessoa": "PJ", "nome_canonico": "Cliente Beta Ltda"},
            {"id": 12, "tipo_pessoa": "PF", "nome_canonico": "Consumidor Final PF"},
            {"id": 20, "tipo_pessoa": "PJ", "nome_canonico": "Fornecedor Capacetes Ltda"},
            {"id": 21, "tipo_pessoa": "PJ", "nome_canonico": "Papelaria Central Ltda"},
            {"id": 22, "tipo_pessoa": "PJ", "nome_canonico": "Terminal Portuario Ltda"},
            {"id": 23, "tipo_pessoa": "PJ", "nome_canonico": "Contabil Servicos Ltda"},
        ],
        "pessoa_identificador": [
            {"id": 1, "pessoa_id": 10, "tipo_id": "CNPJ", "valor": "11.111.111/0001-11"},
            {"id": 2, "pessoa_id": 11, "tipo_id": "CNPJ", "valor": "22.222.222/0001-22"},
            {"id": 3, "pessoa_id": 12, "tipo_id": "CPF", "valor": "123.456.789-00"},
        ],
        "documento_fiscal": [
            # Rota Sul NF-e saida (sem uf_destino, mas CFOP 5102 = interna)
            {
                "id": 1, "estabelecimento_id": 3, "tipo_documento": "NFe", "data_emissao": "2025-10-10",
                "emitente_pessoa_id": 2, "destinatario_pessoa_id": 10, "valor_total_centavos": 100_000,
                "uf_destino": None, "ind_ie_destinatario": None, "doc_ref": "TRF1",
            },
            {
                "id": 2, "estabelecimento_id": 3, "tipo_documento": "NFe", "data_emissao": "2026-01-15",
                "emitente_pessoa_id": 2, "destinatario_pessoa_id": 10, "valor_total_centavos": 600_000,
                "uf_destino": None, "ind_ie_destinatario": None, "doc_ref": "TRF2",
            },
            {
                "id": 3, "estabelecimento_id": 3, "tipo_documento": "NFe", "data_emissao": "2026-01-20",
                "emitente_pessoa_id": 2, "destinatario_pessoa_id": 11, "valor_total_centavos": 200_000,
                "uf_destino": None, "ind_ie_destinatario": None, "doc_ref": "TRF3",
            },
            # Rota Sul NFe_compra de papelaria (material de consumo, nao revenda)
            {
                "id": 4, "estabelecimento_id": 3, "tipo_documento": "NFe_compra", "data_emissao": "2026-02-05",
                "emitente_pessoa_id": 21, "destinatario_pessoa_id": 2, "valor_total_centavos": 8_000,
                "doc_ref": "DEB_PAP",
            },
            # Rota Sul Filial CTe (Filial -> Matriz) e NFSe portuaria
            {
                "id": 5, "estabelecimento_id": 4, "tipo_documento": "CTe", "data_emissao": "2026-02-10",
                "emitente_pessoa_id": 22, "destinatario_pessoa_id": 2, "valor_total_centavos": 40_000,
                "doc_ref": "FRT_FM",
            },
            {
                "id": 6, "estabelecimento_id": 4, "tipo_documento": "NFSe", "data_emissao": "2026-02-12",
                "emitente_pessoa_id": 22, "destinatario_pessoa_id": 2, "valor_total_centavos": 32_000,
                "doc_ref": "PGT_ARM",
            },
            # Meia Ponte NF-e saida: 1 interna PJ (GO), 1 interestadual PJ (MG), 1 interestadual PF (DF)
            {
                "id": 10, "estabelecimento_id": 5, "tipo_documento": "NFe", "data_emissao": "2026-01-10",
                "emitente_pessoa_id": 3, "destinatario_pessoa_id": 10, "valor_total_centavos": 200_000_000,
                "uf_destino": "GO", "ind_ie_destinatario": 1, "doc_ref": "NF10",
            },
            {
                "id": 11, "estabelecimento_id": 5, "tipo_documento": "NFe", "data_emissao": "2026-02-10",
                "emitente_pessoa_id": 3, "destinatario_pessoa_id": 11, "valor_total_centavos": 200_000_000,
                "uf_destino": "MG", "ind_ie_destinatario": 1, "doc_ref": "NF11",
            },
            {
                "id": 12, "estabelecimento_id": 5, "tipo_documento": "NFe", "data_emissao": "2026-03-10",
                "emitente_pessoa_id": 3, "destinatario_pessoa_id": 12, "valor_total_centavos": 100_000_000,
                "uf_destino": "DF", "ind_ie_destinatario": 9, "doc_ref": "NF12",
            },
            # Meia Ponte NFe_entrada_importacao e NFe_compra revenda
            {
                "id": 13, "estabelecimento_id": 5, "tipo_documento": "NFe_entrada_importacao", "data_emissao": "2026-02-15",
                "emitente_pessoa_id": 3, "destinatario_pessoa_id": 3, "valor_total_centavos": 150_000,
                "doc_ref": "IMP1",
            },
            {
                "id": 14, "estabelecimento_id": 5, "tipo_documento": "NFe_compra", "data_emissao": "2026-03-05",
                "emitente_pessoa_id": 20, "destinatario_pessoa_id": 3, "valor_total_centavos": 16_000,
                "doc_ref": "COMP1",
            },
            # Meia Ponte CTe vendas e CTe importacao, NFSe despacho e NFSe honorarios
            {
                "id": 15, "estabelecimento_id": 5, "tipo_documento": "CTe", "data_emissao": "2026-03-12",
                "emitente_pessoa_id": 22, "destinatario_pessoa_id": 3, "valor_total_centavos": 24_000,
                "doc_ref": "FRT_VND",
            },
            {
                "id": 16, "estabelecimento_id": 5, "tipo_documento": "CTe", "data_emissao": "2026-03-15",
                "emitente_pessoa_id": 22, "destinatario_pessoa_id": 3, "valor_total_centavos": 48_000,
                "doc_ref": "FRT_IMP",
            },
            {
                "id": 17, "estabelecimento_id": 5, "tipo_documento": "NFSe", "data_emissao": "2026-03-16",
                "emitente_pessoa_id": 22, "destinatario_pessoa_id": 3, "valor_total_centavos": 16_000,
                "doc_ref": "PGT_DESP",
            },
            {
                "id": 18, "estabelecimento_id": 5, "tipo_documento": "NFSe", "data_emissao": "2026-03-18",
                "emitente_pessoa_id": 23, "destinatario_pessoa_id": 3, "valor_total_centavos": 8_000,
                "doc_ref": "PIX_HON",
            },
        ],
        "documento_fiscal_item": [
            {"id": 1, "documento_fiscal_id": 1, "descricao": "Pneu A", "ncm_hs": "4011.40.00", "cfop": "5102", "quantidade_micro": 10_000_000, "valor_total_centavos": 100_000},
            {"id": 2, "documento_fiscal_id": 2, "descricao": "Pneu A", "ncm_hs": "4011.40.00", "cfop": "5102", "quantidade_micro": 60_000_000, "valor_total_centavos": 600_000},
            {"id": 3, "documento_fiscal_id": 3, "descricao": "Pneu B", "ncm_hs": "4011.40.00", "cfop": "5102", "quantidade_micro": 20_000_000, "valor_total_centavos": 200_000},
            {"id": 4, "documento_fiscal_id": 4, "descricao": "Papel sulfite A4", "ncm_hs": "4802.56.10", "cfop": "5102", "quantidade_micro": 5_000_000, "valor_total_centavos": 8_000},
            {"id": 5, "documento_fiscal_id": 13, "descricao": "Pneu Moto Imp", "ncm_hs": "4011.40.00", "cfop": None, "quantidade_micro": 100_000_000, "valor_total_centavos": 150_000},
            {"id": 6, "documento_fiscal_id": 14, "descricao": "Capacete Integral", "ncm_hs": "6506.10.00", "cfop": None, "quantidade_micro": 40_000_000, "valor_total_centavos": 16_000},
        ],
        "vw_d4_faturamento_grupo_economico": [
            {"ano_mes": "2025-10", "empresa_chave": "emp:rota_sul_d4", "faturamento_centavos": 100_000},
            {"ano_mes": "2026-01", "empresa_chave": "emp:rota_sul_d4", "faturamento_centavos": 800_000},
            {"ano_mes": "2026-01", "empresa_chave": "emp:meia_ponte", "faturamento_centavos": 200_000_000},
            # Divergencia proposital na view em 2026-02 para testar registro em divergencias
            {"ano_mes": "2026-02", "empresa_chave": "emp:meia_ponte", "faturamento_centavos": 199_999_000},
            {"ano_mes": "2026-03", "empresa_chave": "emp:meia_ponte", "faturamento_centavos": 100_000_000},
        ],
        "apuracao": [
            {"id": 1, "empresa_id": 3, "competencia": "01/2026", "receita_bruta_centavos": 150_000_000, "rbt12_centavos": 200_000_000, "doc_ref": "DAS1"},
            {"id": 2, "empresa_id": 3, "competencia": "02/2026", "receita_bruta_centavos": 200_000_000, "rbt12_centavos": 350_000_000, "doc_ref": "DAS2"},
        ],
        "cambio": [
            {"id": 1, "estabelecimento_id": 3, "data_contratacao": "2026-01-10", "principal_brl_centavos": 79_000, "valor_total_brl_centavos": 80_000},
            {"id": 2, "estabelecimento_id": 5, "data_contratacao": "2026-02-01", "principal_brl_centavos": 95_000, "valor_total_brl_centavos": 96_000},
        ],
        "guia": [
            {"id": 1, "estabelecimento_id": 3, "tipo_guia": "DARE_SC", "data_vencimento": "2026-01-25", "valor_total_centavos": 12_000},
            {"id": 2, "estabelecimento_id": 5, "tipo_guia": "AFRMM", "data_vencimento": "2026-02-14", "valor_total_centavos": 5_000},
        ],
        "recibo": [
            {"id": 1, "estabelecimento_id": 3, "subtipo": "aluguel", "data_recibo": "2026-01-05", "valor_centavos": 24_000},
        ],
        "movimento_bancario": [
            # Conta 1 (Rota Sul Matriz)
            {"id": 1, "conta_bancaria_id": 1, "data_movimento": "2025-10-10", "tipo_dc": "C", "valor_centavos": 100_000, "historico": "TED/PIX recebido - Cliente Alfa", "doc_ref": "TRF1"},
            {"id": 2, "conta_bancaria_id": 1, "data_movimento": "2026-01-15", "tipo_dc": "C", "valor_centavos": 800_000, "historico": "TED/PIX recebido - Clientes", "doc_ref": "TRF2"},
            {"id": 3, "conta_bancaria_id": 1, "data_movimento": "2026-01-18", "tipo_dc": "C", "valor_centavos": 120_000, "historico": "Depósito de numerário loja", "doc_ref": "DEP1"},
            {"id": 4, "conta_bancaria_id": 1, "data_movimento": "2026-01-22", "tipo_dc": "C", "valor_centavos": 80_000, "historico": "Crédito de cartão vendas", "doc_ref": "CAR1"},
            {"id": 5, "conta_bancaria_id": 1, "data_movimento": "2026-01-10", "tipo_dc": "D", "valor_centavos": 80_000, "historico": "Câmbio contratado fornecedor", "doc_ref": "CAMB1"},
            {"id": 6, "conta_bancaria_id": 1, "data_movimento": "2026-01-05", "tipo_dc": "D", "valor_centavos": 24_000, "historico": "Pagamento aluguel matriz", "doc_ref": "BOL1"},
            {"id": 7, "conta_bancaria_id": 1, "data_movimento": "2026-02-05", "tipo_dc": "D", "valor_centavos": 8_000, "historico": "Material de escritório papelaria", "doc_ref": "DEB_PAP"},
            {"id": 8, "conta_bancaria_id": 1, "data_movimento": "2026-02-10", "tipo_dc": "D", "valor_centavos": 100_000, "historico": "Transferência realizada para conta filial", "doc_ref": "TED1"},
            # Conta 2 (Rota Sul Filial)
            {"id": 9, "conta_bancaria_id": 2, "data_movimento": "2026-02-10", "tipo_dc": "C", "valor_centavos": 100_000, "historico": "Transferência recebida da conta matriz", "doc_ref": "TED1"},
            {"id": 10, "conta_bancaria_id": 2, "data_movimento": "2026-02-10", "tipo_dc": "D", "valor_centavos": 40_000, "historico": "Débito - Frete rodoviário Filial-Matriz", "doc_ref": "FRT_FM"},
            {"id": 11, "conta_bancaria_id": 2, "data_movimento": "2026-02-12", "tipo_dc": "D", "valor_centavos": 32_000, "historico": "Armazenagem e capatazia portuária", "doc_ref": "PGT_ARM"},
            # Conta 3 (Meia Ponte)
            {"id": 12, "conta_bancaria_id": 3, "data_movimento": "2026-01-12", "tipo_dc": "C", "valor_centavos": 490_000_000, "historico": "TED/PIX recebido - Clientes MP", "doc_ref": "CLI_MP"},
            {"id": 13, "conta_bancaria_id": 3, "data_movimento": "2026-02-01", "tipo_dc": "D", "valor_centavos": 96_000, "historico": "Câmbio importação Índia", "doc_ref": "CAMB2"},
            {"id": 14, "conta_bancaria_id": 3, "data_movimento": "2026-03-05", "tipo_dc": "D", "valor_centavos": 16_000, "historico": "Compra de capacetes", "doc_ref": "COMP1"},
            {"id": 15, "conta_bancaria_id": 3, "data_movimento": "2026-03-12", "tipo_dc": "D", "valor_centavos": 24_000, "historico": "Débito - Frete de vendas GO/MG", "doc_ref": "FRT_VND"},
            {"id": 16, "conta_bancaria_id": 3, "data_movimento": "2026-03-15", "tipo_dc": "D", "valor_centavos": 48_000, "historico": "Frete rodoviário Santos (mercadoria importada)", "doc_ref": "FRT_IMP"},
            {"id": 17, "conta_bancaria_id": 3, "data_movimento": "2026-03-16", "tipo_dc": "D", "valor_centavos": 16_000, "historico": "Despachante aduaneiro Santos", "doc_ref": "PGT_DESP"},
            {"id": 18, "conta_bancaria_id": 3, "data_movimento": "2026-03-17", "tipo_dc": "D", "valor_centavos": 40_000, "historico": "Pagamento energia elétrica galpão", "doc_ref": "ENE1"},
            {"id": 19, "conta_bancaria_id": 3, "data_movimento": "2026-03-18", "tipo_dc": "D", "valor_centavos": 8_000, "historico": "PIX - honorários contábeis", "doc_ref": "PIX_HON"},
        ],
        "estoque_movimento": [
            {"id": 1, "empresa_id": 2, "tipo_movimento": "abertura", "data_movimento": "2025-01-01", "quantidade": 100, "valor_total_centavos": 50_000},
            {"id": 2, "empresa_id": 2, "tipo_movimento": "entrada_importacao", "data_movimento": "2026-01-15", "quantidade": 200, "valor_total_centavos": 0},
            {"id": 3, "empresa_id": 2, "tipo_movimento": "saldo_mensal", "data_movimento": "2026-08-28", "quantidade": 250, "valor_total_centavos": None},
        ],
        "ext_estoque_linha": [
            {
                "id": 1, "aba": "Ficha abertura 01-01-2025", "produto_codigo": "P1", "descricao": "Pneu A",
                "dados_json": {"Qtd. inicial": "100", "Valor total (R$)": "500.00"},
            },
            {
                "id": 2, "aba": "Coerência 2025-2026", "produto_codigo": "P1", "descricao": "Pneu A",
                "dados_json": {"(=) Saldo em 31/08/2026": "250", "Valor do saldo final (R$)": "1000.00"},
            },
        ],
    }


def test_faturamento_teto_e_carta() -> None:
    ind = montar_indicadores(_base_sintetica())

    # [1] Rota Sul: identifica exatamente 4.1.01.001 e 4.1.01.002, exclui redutora/CMV e encerramento
    rs = ind["faturamento"]["rota_sul"]
    assert [c["codigo"] for c in rs["contas_receita_usadas"]] == ["4.1.01.001", "4.1.01.002"]
    assert rs["mensal"]["2025-10"]["contabilidade_total_centavos"] == 100_000
    assert rs["mensal"]["2025-12"]["contabilidade_total_centavos"] == 0  # encerramento ignorado
    assert rs["mensal"]["2026-01"]["contabilidade_b2b_centavos"] == 800_000
    assert rs["mensal"]["2026-01"]["contabilidade_varejo_centavos"] == 160_000
    assert rs["mensal"]["2026-01"]["extrato_total_centavos"] == 1_000_000
    assert rs["acumulados"]["12m_ate_2026_08"]["contabilidade_centavos"] == 1_060_000
    assert rs["acumulados"]["ano_2026_jan_ago"]["contabilidade_centavos"] == 960_000

    # [1] Meia Ponte: NF-e, view e PGDAS
    mp = ind["faturamento"]["meia_ponte"]
    assert mp["acumulados"]["ano_2026_jan_ago"]["nfe_saida_centavos"] == 500_000_000
    assert mp["mensal"]["2026-01"]["apuracao_pgdas_centavos"] == 150_000_000
    assert mp["mensal"]["2026-03"]["apuracao_pgdas_centavos"] is None

    # [2] Teto Simples e projecao anual com rotulo
    ts = ind["teto_simples"]
    assert ts["teto_centavos"] == TETO_SIMPLES == 480_000_000
    assert ts["fonte"] == FONTE_TETO_SIMPLES
    assert ts["rotulo_projecao_anual"] == ROTULO_PROJECAO_ANUAL
    assert ts["isolado"]["rota_sul"]["ultrapassa_12m"] is False
    assert ts["isolado"]["meia_ponte"]["ultrapassa_2026"] is True
    assert ts["conjunto"]["ultrapassa_2026"] is True
    assert ts["isolado"]["rota_sul"]["projecao_anual_2026_centavos"] == 120_000 * 12
    assert isinstance(ts["conjunto"]["pct_teto_2026"], Decimal)

    # [2] Citacoes da carta
    assert "rota_sul_12m" in CITACOES_CARTA
    assert "meia_ponte_mensal" in CITACOES_CARTA
    assert ts["comparacao_carta"]["meia_ponte_mensal"]["meses_nfe_acima_faixa"] == [
        "2026-01",
        "2026-02",
        "2026-03",
    ]


def test_matriz_filial_interna_b2b_e_clientes_hhi() -> None:
    ind = montar_indicadores(_base_sintetica())

    # [3] Matriz x Filial Rota Sul
    mf = ind["matriz_filial_rota_sul"]
    assert mf["contabilidade_separa_receita"] is False
    assert mf["faturamento_nfe"]["matriz_pct"] == Decimal("100")
    assert mf["faturamento_nfe"]["filial_pct"] == Decimal("0")
    assert mf["receita_extrato"]["matriz_pct"] == Decimal("100")
    assert mf["saidas_extrato_operacionais"]["filial_centavos"] == 72_000

    # [4] Interna x Interestadual
    ii_rs = ind["interna_interestadual"]["rota_sul"]["ano_2026"]
    assert ii_rs["sem_uf_destino_qtd"] == 2
    assert ii_rs["por_cfop"]["interna_pct"] == Decimal("100")
    assert ii_rs["por_cfop"]["interestadual_pct"] == Decimal("0")

    ii_mp = ind["interna_interestadual"]["meia_ponte"]["ano_2026"]
    assert ii_mp["interna_centavos"] == 200_000_000
    assert ii_mp["interestadual_centavos"] == 300_000_000
    assert ii_mp["interestadual_pct"] == Decimal("60")
    assert set(ii_mp["por_uf_destino"]) == {"GO", "MG", "DF"}

    # [5][6] B2B x B2C
    b2b_rs = ind["b2b_b2c"]["rota_sul"]["ano_2026"]
    assert b2b_rs["b2b_centavos"] == 800_000
    assert b2b_rs["b2c_centavos"] == 200_000  # 120k numerario + 80k cartao
    assert b2b_rs["b2b_pct"] == Decimal("80")
    assert b2b_rs["b2c_pct"] == Decimal("20")

    b2b_mp = ind["b2b_b2c"]["meia_ponte"]["ano_2026"]
    assert b2b_mp["b2b_centavos"] == 400_000_000
    assert b2b_mp["b2c_centavos"] == 100_000_000
    assert b2b_mp["b2b_pct"] == Decimal("80")

    # [7] Clientes e HHI exato (Meia Ponte 2026: 40%, 40%, 20% -> HHI = 1600+1600+400 = 3600)
    cl_mp = ind["clientes"]["meia_ponte"]["ano_2026"]
    assert cl_mp["total_clientes"] == 3
    assert cl_mp["top_1_pct"] == Decimal("40")
    assert cl_mp["top_5_pct"] == Decimal("100")
    assert cl_mp["hhi"] == Decimal("3600")
    assert len(cl_mp["top_10"]) == 3


def test_aquisicoes_despesas_transferencias_e_estoque() -> None:
    ind = montar_indicadores(_base_sintetica())

    # [10][13][14] Aquisicoes
    aq_mp = ind["aquisicoes"]["meia_ponte"]
    assert aq_mp["importacao"]["nfe_importacao_centavos"] == 150_000
    assert aq_mp["importacao"]["cambio_2026_total_centavos"] == 96_000
    assert aq_mp["importacao"]["por_produto"][0]["descricao"] == "Pneu Moto Imp"
    assert aq_mp["compras_nacionais"]["nfe_compra_revenda_2026_centavos"] == 16_000
    assert aq_mp["compras_nacionais"]["por_produto"][0]["descricao"] == "Capacete Integral"

    aq_rs = ind["aquisicoes"]["rota_sul"]
    assert aq_rs["compras_nacionais"]["nfe_compra_revenda_2026_centavos"] == 0
    assert aq_rs["compras_nacionais"]["nfe_compra_material_consumo_2026_centavos"] == 8_000

    # [15] Fretes, armazenagem/despacho e outras creditaveis
    desp_mp = ind["despesas_creditaveis"]["meia_ponte"]["ano_2026"]
    assert desp_mp["fretes"]["cte_vendas_centavos"] == 24_000
    assert desp_mp["fretes"]["cte_importacao_transferencia_centavos"] == 48_000
    assert desp_mp["armazenagem_despacho"]["nfse_total_centavos"] == 16_000
    assert desp_mp["outras_creditaveis"]["extrato_enunciado_total_centavos"] == 40_000
    assert desp_mp["outras_creditaveis"]["outras_a_verificar_total_centavos"] == 8_000

    # [16] Transferencias sem CFOP 5.152/6.152 -> "nao localizado"
    tr = ind["transferencias_matriz_filial"]
    assert tr["nfe_transferencia_cfop_5152_6152"]["status"] == "não localizado"
    assert tr["fretes_filial_matriz_cte"]["qtd"] == 1
    assert tr["transferencias_financeiras_entre_contas"]["valor_enviado_matriz_centavos"] == 100_000

    # [17] Estoque
    est = ind["estoque"]
    assert est["rota_sul"]["estoque_movimento"]["abertura_valor_centavos"] == 50_000
    assert est["rota_sul"]["ficha_abertura_acervo"]["valor_total_centavos"] == 50_000
    assert est["rota_sul"]["ficha_abertura_acervo"]["coerencia_saldo_final_valor_centavos"] == 100_000
    assert est["rota_sul"]["saldo_contabil_estoques"]["ultimo_2026_08_centavos"] == 90_000
    assert est["meia_ponte"]["status"] == "não localizado"


def test_transferencia_com_cfop_5152_localizada() -> None:
    base = _base_sintetica()
    base["documento_fiscal"].append(
        {
            "id": 99, "estabelecimento_id": 4, "tipo_documento": "NFe", "data_emissao": "2026-04-01",
            "emitente_pessoa_id": 2, "destinatario_pessoa_id": 2, "valor_total_centavos": 50_000,
            "natureza_operacao": "Transferencia de mercadoria",
        }
    )
    base["documento_fiscal_item"].append(
        {"id": 99, "documento_fiscal_id": 99, "descricao": "Pneu A", "cfop": "5.152", "valor_total_centavos": 50_000}
    )
    ind = montar_indicadores(base)
    tr = ind["transferencias_matriz_filial"]["nfe_transferencia_cfop_5152_6152"]
    assert tr["status"] == "localizado"
    assert tr["qtd"] == 1


def test_premissas_apuradas_compatibilidade_motor_e_divergencias() -> None:
    ind = montar_indicadores(_base_sintetica())
    pa = ind["premissas_apuradas"]

    assert pa["provisorio_ate"] == "PB-T04-1"
    for emp in ("rota_sul", "meia_ponte"):
        assert set(pa[emp].keys()) == set(PREMISSAS_ENUNCIADO[emp].keys())
        for chave in CHAVES_MONETARIAS:
            assert type(pa[emp][chave]) is int
        assert isinstance(pa[emp]["pct_interestadual"], Decimal)

    # Valores medios (/8 meses) exatos da fixture sintetica
    assert pa["rota_sul"]["vendas_b2b"] == 100_000
    assert pa["rota_sul"]["vendas_b2c"] == 25_000
    assert pa["rota_sul"]["receita_bruta"] == 125_000
    assert pa["rota_sul"]["importados"] == 10_000
    assert pa["rota_sul"]["servicos_logisticos_aduaneiros"] == 9_000  # (40k + 32k) / 8
    assert pa["rota_sul"]["outras_creditaveis"] == 4_000  # (24k + 8k) / 8
    assert pa["rota_sul"]["total_creditaveis"] == 23_000

    assert pa["meia_ponte"]["receita_bruta"] == 62_500_000
    assert pa["meia_ponte"]["importados"] == 12_000
    assert pa["meia_ponte"]["compras_nacionais"] == 2_000
    assert pa["meia_ponte"]["servicos_logisticos_aduaneiros"] == 8_000  # (48k + 16k) / 8
    assert pa["meia_ponte"]["fretes_sobre_vendas"] == 3_000
    assert pa["meia_ponte"]["outras_creditaveis"] == 5_000
    assert pa["meia_ponte"]["total_creditaveis"] == 30_000

    # Integracao direta com motor_reforma.simular_cenarios (T05)
    sim = simular_cenarios(pa)
    assert sim["apurado"] is not None
    assert sim["diferencas"] is not None

    # Tabela comparacao_premissas
    assert set(ind["comparacao_premissas"].keys()) == {"rota_sul", "meia_ponte", "conjunto"}
    campos_rs = [r["campo"] for r in ind["comparacao_premissas"]["rota_sul"]]
    assert "receita_bruta" in campos_rs and "pct_interestadual" in campos_rs

    # [12] Divergencias registradas (regra 6 do §4)
    codigos = {d["codigo"] for d in ind["divergencias"]}
    assert "nfe_vs_vw_faturamento" in codigos
    assert "meia_ponte_pgdas_vs_nfe" in codigos
    assert "meia_ponte_pgdas_ausente" in codigos
    assert "rota_sul_contab_vs_extrato" in codigos
    assert "rota_sul_b2c_contab_vs_extrato" in codigos
    assert "nfe_importacao_vs_cambio" in codigos
    assert "nfe_compra_vs_extrato" in codigos
    assert "estoque_ficha_vs_contabil" in codigos
    assert "carta_rota_sul_12m" in codigos
    assert "carta_meia_ponte_mensal" in codigos


def test_premissas_persistidas_sobrepoem_e_registram_divergencia() -> None:
    base = _base_sintetica()
    base["d4_premissas_apuradas"] = [
        {
            "empresa_id": 2,
            "periodo_referencia": PERIODO_PREMISSAS,
            "receita_bruta_centavos": 130_000,
            "vendas_b2b_centavos": 100_000,
            "vendas_b2c_centavos": 30_000,
            "pct_interestadual": "0.00",
            "importados_centavos": 10_000,
            "compras_nacionais_centavos": 0,
            "servicos_logisticos_aduaneiros_centavos": 9_000,
            "fretes_sobre_vendas_centavos": 0,
            "outras_creditaveis_centavos": 4_000,
            "total_creditaveis_centavos": 23_000,
            "fonte": "homologado RT",
        },
        {
            "empresa_id": 3,
            "periodo_referencia": PERIODO_PREMISSAS,
            "receita_bruta_centavos": 62_500_000,
            "vendas_b2b_centavos": 50_000_000,
            "vendas_b2c_centavos": 12_500_000,
            "pct_interestadual": "60.00",
            "importados_centavos": 12_000,
            "compras_nacionais_centavos": 2_000,
            "servicos_logisticos_aduaneiros_centavos": 8_000,
            "fretes_sobre_vendas_centavos": 3_000,
            "outras_creditaveis_centavos": 5_000,
            "total_creditaveis_centavos": 30_000,
            "fonte": "homologado RT",
        },
    ]
    ind = montar_indicadores(base)
    assert ind["premissas_apuradas"]["provisorio_ate"] is None
    assert ind["premissas_apuradas"]["rota_sul"]["receita_bruta"] == 130_000
    assert any(d["codigo"] == "premissas_persistidas_vs_calculadas" for d in ind["divergencias"])


def test_base_vazia_nao_falha() -> None:
    ind = montar_indicadores({})
    assert ind["faturamento"]["conjunto"]["acumulados"]["ano_2026_jan_ago"]["contabil_e_nfe_centavos"] == 0
    assert ind["transferencias_matriz_filial"]["nfe_transferencia_cfop_5152_6152"]["status"] == "não localizado"
    assert ind["estoque"]["meia_ponte"]["status"] == "não localizado"
