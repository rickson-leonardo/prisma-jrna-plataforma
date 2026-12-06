"""Testes unitarios em memoria para sistema.d4.conciliacao (sem acesso a banco)."""

from __future__ import annotations

import copy
from typing import Any

from sistema.d4.conciliacao import montar_conciliacao


def _base_estrutura() -> dict[str, Any]:
    return {
        "empresa": [
            {"id": 2, "pessoa_id": 100, "chave": "emp:rs"},
            {"id": 3, "pessoa_id": 200, "chave": "emp:mp"},
        ],
        "estabelecimento": [
            {"id": 3, "empresa_id": 2},
            {"id": 4, "empresa_id": 2},
            {"id": 5, "empresa_id": 3},
        ],
        "conta_bancaria": [
            {
                "id": 1,
                "chave": "cta:banco:matriz",
                "empresa_id": 2,
                "estabelecimento_id": 3,
                "descricao": "Conta Matriz",
            },
            {
                "id": 2,
                "chave": "cta:banco:filial",
                "empresa_id": 2,
                "estabelecimento_id": 4,
                "descricao": "Conta Filial",
            },
            {
                "id": 3,
                "chave": "cta:banco:mp",
                "empresa_id": 3,
                "estabelecimento_id": 5,
                "descricao": "Conta Meia Ponte",
            },
        ],
        "conta_contabil": [
            {"id": 10, "codigo": "1.1.02.001", "nome": "Bancos c/c – Matriz", "empresa_id": 2},
            {"id": 11, "codigo": "1.1.02.002", "nome": "Bancos c/c – Filial", "empresa_id": 2},
            {"id": 12, "codigo": "1.1.02.003", "nome": "Transferencias bancarias em transito", "empresa_id": 2},
        ],
        "lancamento": [],
        "partida": [],
        "movimento_bancario": [],
        "documento_fiscal": [],
        "documento_fiscal_item": [],
        "guia": [],
        "cambio": [],
        "comprovante": [],
        "recibo": [],
        "pessoa": [
            {"id": 100, "tipo_pessoa": "PJ", "nome_canonico": "Rota Sul Teste Ltda"},
            {"id": 200, "tipo_pessoa": "PJ", "nome_canonico": "Meia Ponte Teste Ltda"},
        ],
    }


def test_rota_sul_conciliacao_janela_3_dias_dc_e_abertura() -> None:
    base = _base_estrutura()
    base["lancamento"] = [
        # Abertura deve ser excluida da conciliacao do periodo
        {"id": 1, "empresa_id": 2, "data_lancamento": "2026-01-01", "tag_ref": "ABERTURA", "historico": "Abertura"},
        # Match exato conta 1 (extrato C -> contabil D)
        {"id": 2, "empresa_id": 2, "data_lancamento": "2026-01-10", "tag_ref": "DOC1", "historico": "Deposito"},
        # Match +3 dias conta 1 (extrato D -> contabil C)
        {"id": 3, "empresa_id": 2, "data_lancamento": "2026-01-15", "tag_ref": "BOL2", "historico": "Aluguel"},
        # Fora da janela (+4 dias) conta 1 -> nao casa
        {"id": 4, "empresa_id": 2, "data_lancamento": "2026-01-24", "tag_ref": "BOL3", "historico": "Energia"},
        # D/C incoerente conta 2 (extrato D vs contabil D) -> nao casa
        {"id": 5, "empresa_id": 2, "data_lancamento": "2026-01-18", "tag_ref": "TAR1", "historico": "Tarifa"},
        # Match -2 dias conta 2 (extrato D -> contabil C)
        {"id": 6, "empresa_id": 2, "data_lancamento": "2026-01-18", "tag_ref": "FRE1", "historico": "Frete"},
    ]
    base["partida"] = [
        {"id": 101, "lancamento_id": 1, "conta_id": 10, "dc": "D", "valor_centavos": 500000},
        {"id": 102, "lancamento_id": 2, "conta_id": 10, "dc": "D", "valor_centavos": 10000},
        {"id": 103, "lancamento_id": 3, "conta_id": 10, "dc": "C", "valor_centavos": 25000},
        {"id": 104, "lancamento_id": 4, "conta_id": 10, "dc": "C", "valor_centavos": 30000},
        {"id": 105, "lancamento_id": 5, "conta_id": 11, "dc": "D", "valor_centavos": 1500},
        {"id": 106, "lancamento_id": 6, "conta_id": 11, "dc": "C", "valor_centavos": 40000},
    ]
    base["movimento_bancario"] = [
        {"id": 1, "conta_bancaria_id": 1, "data_movimento": "2026-01-10", "tipo_dc": "C", "valor_centavos": 10000, "doc_ref": "DOC1", "historico": "Depósito de numerário – loja"},
        {"id": 2, "conta_bancaria_id": 1, "data_movimento": "2026-01-12", "tipo_dc": "D", "valor_centavos": 25000, "doc_ref": "BOL2", "historico": "Débito – Aluguel comercial"},
        {"id": 3, "conta_bancaria_id": 1, "data_movimento": "2026-01-20", "tipo_dc": "D", "valor_centavos": 30000, "doc_ref": "BOL3", "historico": "Débito – Energia elétrica"},
        {"id": 4, "conta_bancaria_id": 2, "data_movimento": "2026-01-18", "tipo_dc": "D", "valor_centavos": 1500, "doc_ref": "TAR1", "historico": "Tarifa bancária – pacote PJ"},
        {"id": 5, "conta_bancaria_id": 2, "data_movimento": "2026-01-20", "tipo_dc": "D", "valor_centavos": 40000, "doc_ref": "FRE1", "historico": "Débito – Frete rodoviário"},
    ]

    snapshot = copy.deepcopy(base)
    res = montar_conciliacao(base)
    assert base == snapshot  # funcao pura

    rs = res["rota_sul"]
    assert [c["movimento_id"] for c in rs["conciliados"]] == [1, 2, 5]
    assert [c["delta_dias"] for c in rs["conciliados"]] == [0, 3, -2]
    assert [m["movimento_id"] for m in rs["so_no_extrato"]] == [3, 4]
    assert [p["partida_id"] for p in rs["so_na_contabilidade"]] == [104, 105]
    assert [a["partida_id"] for a in rs["partidas_abertura_excluidas"]] == [101]

    codigos = [d["codigo"] for d in res["divergencias"]]
    assert codigos.count("rs_so_no_extrato") == 2
    assert codigos.count("rs_so_na_contabilidade") == 2


def test_meia_ponte_recebimentos_vs_nfe_saida_janela_60_dias() -> None:
    base = _base_estrutura()
    base["pessoa"].extend(
        [
            {"id": 11, "tipo_pessoa": "PJ", "nome_canonico": "Cliente Alfa Ltda"},
            {"id": 12, "tipo_pessoa": "PF", "nome_canonico": "Joao Exemplo"},
            {"id": 13, "tipo_pessoa": "PJ", "nome_canonico": "Cliente Beta Ltda"},
        ]
    )
    base["documento_fiscal"] = [
        # Dia 0 -> casa
        {"id": 1, "estabelecimento_id": 5, "tipo_documento": "NFe", "numero": "101", "doc_ref": "NF101", "data_emissao": "2026-01-05", "destinatario_pessoa_id": 12, "valor_total_centavos": 12000, "uf_destino": "GO"},
        # Dia 60 -> casa (2026-01-01 + 60 dias = 2026-03-02)
        {"id": 2, "estabelecimento_id": 5, "tipo_documento": "NFe", "numero": "102", "doc_ref": "NF102", "data_emissao": "2026-01-01", "destinatario_pessoa_id": 11, "valor_total_centavos": 50000, "uf_destino": "MG"},
        # Dia 61 -> nao casa
        {"id": 3, "estabelecimento_id": 5, "tipo_documento": "NFe", "numero": "103", "doc_ref": "NF103", "data_emissao": "2026-01-01", "destinatario_pessoa_id": 13, "valor_total_centavos": 70000, "uf_destino": "DF"},
        # Sem recebimento
        {"id": 4, "estabelecimento_id": 5, "tipo_documento": "NFe", "numero": "104", "doc_ref": "NF104", "data_emissao": "2026-02-20", "destinatario_pessoa_id": 11, "valor_total_centavos": 88000, "uf_destino": "ES"},
    ]
    base["movimento_bancario"] = [
        {"id": 10, "conta_bancaria_id": 3, "data_movimento": "2026-01-05", "tipo_dc": "C", "valor_centavos": 12000, "doc_ref": "TRF1", "historico": "TED/PIX recebido – João Exemplo (fictício)"},
        {"id": 11, "conta_bancaria_id": 3, "data_movimento": "2026-03-02", "tipo_dc": "C", "valor_centavos": 50000, "doc_ref": "COB2", "historico": "Liquidação de cobrança – Cliente Alfa Ltda"},
        {"id": 12, "conta_bancaria_id": 3, "data_movimento": "2026-03-03", "tipo_dc": "C", "valor_centavos": 70000, "doc_ref": "COB3", "historico": "Liquidação de cobrança – Cliente Beta Ltda"},
        # Mesmo valor da NF 104, mas destinatario diferente -> nao casa
        {"id": 13, "conta_bancaria_id": 3, "data_movimento": "2026-02-22", "tipo_dc": "C", "valor_centavos": 88000, "doc_ref": "TRF4", "historico": "TED/PIX recebido – Outro Cliente Ltda"},
    ]

    res = montar_conciliacao(base)
    mp_rec = res["meia_ponte"]["recebimentos_vs_nfe_saida"]
    assert [(c["documento_fiscal_id"], c["movimento_id"], c["dias_ate_recebimento"]) for c in mp_rec["conciliados"]] == [
        (2, 11, 60),
        (1, 10, 0),
    ]
    assert [n["documento_fiscal_id"] for n in mp_rec["nfe_sem_recebimento"]] == [3, 4]
    assert [m["movimento_id"] for m in mp_rec["recebimento_sem_nfe"]] == [13, 12]
    assert mp_rec["resumo"]["diferenca_total_centavos"] == 0

    div_cods = [d["codigo"] for d in res["divergencias"]]
    assert div_cods.count("mp_nfe_sem_recebimento") == 2
    assert div_cods.count("mp_recebimento_sem_nfe") == 2


def test_meia_ponte_tributos_vs_guia_e_cambios_vs_importacao() -> None:
    base = _base_estrutura()
    base["pessoa"].append({"id": 50, "tipo_pessoa": "estrangeira", "nome_canonico": "Exportador Sul Ltd"})
    base["guia"] = [
        {"id": 1, "estabelecimento_id": 5, "tipo_guia": "DAS", "competencia": "01/2026", "uf": None, "data_vencimento": "2026-02-20", "valor_total_centavos": 150000, "doc_ref": "DAS1"},
        {"id": 2, "estabelecimento_id": 5, "tipo_guia": "GNRE_MG", "competencia": "02/2026", "uf": "MG", "data_vencimento": "2026-02-10", "valor_total_centavos": 42000, "doc_ref": "GNRE1"},
        {"id": 3, "estabelecimento_id": 5, "tipo_guia": "AFRMM", "competencia": None, "uf": None, "data_vencimento": "2026-02-11", "valor_total_centavos": 9000, "doc_ref": "AFR1"},
        # Competencia divergente explicita -> nao deve casar com mov 23
        {"id": 4, "estabelecimento_id": 5, "tipo_guia": "DARF_IPI", "competencia": "03/2026", "uf": None, "data_vencimento": "2026-04-25", "valor_total_centavos": 33000, "doc_ref": "DARF_OUTRO"},
    ]
    base["cambio"] = [
        {
            "id": 1,
            "estabelecimento_id": 5,
            "contrato_numero": "CAMB1",
            "doc_ref": "CAMB1",
            "data_contratacao": "2026-01-10",
            "principal_brl_centavos": 2000000,
            "valor_total_brl_centavos": 2015000,
            "exportador_pessoa_id": 50,
            "invoice_numero": "INV-1",
        },
        # Contrato sem movimento bancario
        {
            "id": 2,
            "estabelecimento_id": 5,
            "contrato_numero": "CAMB2",
            "doc_ref": "CAMB2",
            "data_contratacao": "2026-02-10",
            "principal_brl_centavos": 1000000,
            "valor_total_brl_centavos": 1005000,
            "exportador_pessoa_id": 50,
            "invoice_numero": "INV-2",
        },
    ]
    base["documento_fiscal"] = [
        {
            "id": 300,
            "estabelecimento_id": 5,
            "tipo_documento": "NFe_entrada_importacao",
            "numero": "26/0000001-1",
            "doc_ref": "DARE_IMP1",
            "data_emissao": "2026-02-12",
            "emitente_pessoa_id": 200,
            "destinatario_pessoa_id": 50,
            "valor_total_centavos": 3500000,
        },
        # NF-e de importacao sem cambio correspondente
        {
            "id": 301,
            "estabelecimento_id": 5,
            "tipo_documento": "NFe_entrada_importacao",
            "numero": "26/0000002-2",
            "doc_ref": "DARE_IMP2",
            "data_emissao": "2026-07-01",
            "emitente_pessoa_id": 200,
            "destinatario_pessoa_id": 50,
            "valor_total_centavos": 1800000,
        },
    ]
    base["documento_fiscal_item"] = [
        {"id": 1, "documento_fiscal_id": 300, "valor_total_centavos": 2020000},
    ]
    base["movimento_bancario"] = [
        {"id": 20, "conta_bancaria_id": 3, "data_movimento": "2026-02-20", "tipo_dc": "D", "valor_centavos": 150000, "doc_ref": "DAS1", "historico": "DAS – Simples Nacional – PA 01/2026"},
        {"id": 21, "conta_bancaria_id": 3, "data_movimento": "2026-02-10", "tipo_dc": "D", "valor_centavos": 42000, "doc_ref": "GNRE1", "historico": "GNRE – ICMS-ST – MG – NF 102"},
        {"id": 22, "conta_bancaria_id": 3, "data_movimento": "2026-02-11", "tipo_dc": "D", "valor_centavos": 9000, "doc_ref": "AFR1", "historico": "AFRMM – Mercante – DI 26/0000001-1"},
        {"id": 23, "conta_bancaria_id": 3, "data_movimento": "2026-02-25", "tipo_dc": "D", "valor_centavos": 33000, "doc_ref": "DARF1", "historico": "DARF – IPI – PA 01/2026"},
        {"id": 24, "conta_bancaria_id": 3, "data_movimento": "2026-02-12", "tipo_dc": "D", "valor_centavos": 110000, "doc_ref": "DI1", "historico": "Débito Siscomex – tributos federais e taxa – DI 26/0000001-1"},
        {"id": 25, "conta_bancaria_id": 3, "data_movimento": "2026-01-10", "tipo_dc": "D", "valor_centavos": 2015000, "doc_ref": "CAMB1", "historico": "Câmbio contratado – fornecedor estrangeiro (País Z)"},
    ]

    res = montar_conciliacao(base)
    trib = res["meia_ponte"]["tributos_vs_guia"]
    assert [(c["movimento_id"], c["guia_id"]) for c in trib["conciliados"]] == [(21, 2), (22, 3), (20, 1)]
    assert [m["movimento_id"] for m in trib["pagamento_sem_guia"]] == [24, 23]
    assert [g["guia_id"] for g in trib["guia_sem_pagamento"]] == [4]

    camb = res["meia_ponte"]["cambios_vs_nfe_importacao"]
    assert len(camb["conciliados"]) == 1
    par = camb["conciliados"][0]
    assert par["movimento_id"] == 25
    assert par["documento_fiscal_id"] == 300
    assert par["diferenca_total_centavos"] == 3500000 - 2015000
    assert par["diferenca_itens_vs_principal_centavos"] == 2020000 - 2000000
    assert [n["documento_fiscal_id"] for n in camb["nfe_importacao_sem_cambio"]] == [301]
    assert [c["cambio_id"] for c in camb["contrato_cambio_vs_extrato"]["contrato_sem_movimento"]] == [2]

    codigos = set(res["resumo_divergencias"]["por_codigo"])
    assert {
        "mp_tributo_sem_guia",
        "mp_guia_sem_pagamento",
        "mp_cambio_contrato_sem_mov",
        "mp_cambio_vs_nfe_importacao_diferenca",
        "mp_nfe_importacao_sem_cambio",
    }.issubset(codigos)


def test_sinais_carta_socios_fatos_evidencias_e_fornecedor_comum() -> None:
    base = _base_estrutura()
    base["pessoa"].extend(
        [
            {"id": 9, "tipo_pessoa": "PF", "nome_canonico": "Socio Um"},
            {"id": 10, "tipo_pessoa": "PF", "nome_canonico": "Socia Formal"},
            {"id": 40, "tipo_pessoa": "PJ", "nome_canonico": "Cliente Comum Ltda"},
            {"id": 70, "tipo_pessoa": "estrangeira", "nome_canonico": "Global Rubber Ltd"},
        ]
    )
    base["movimento_bancario"] = [
        # Retirada de socio na Rota Sul (contraparte via comprovante)
        {"id": 1, "conta_bancaria_id": 1, "data_movimento": "2026-01-10", "tipo_dc": "D", "valor_centavos": 500000, "doc_ref": "CHQ1", "historico": "Saque – sócios (Retirada de Pró-labore/Dividendos)"},
        # Retirada sem comprovante -> nao_identificada
        {"id": 2, "conta_bancaria_id": 1, "data_movimento": "2026-01-12", "tipo_dc": "D", "valor_centavos": 100000, "doc_ref": "CHQ2", "historico": "Saque – sócios (Retirada de Pró-labore/Dividendos)"},
        # Aporte e retirada do mesmo socio na Meia Ponte
        {"id": 3, "conta_bancaria_id": 3, "data_movimento": "2026-01-15", "tipo_dc": "C", "valor_centavos": 1200000, "doc_ref": "PIX1", "historico": "PIX recebido de pessoa física – Socio Um (fictício)"},
        {"id": 4, "conta_bancaria_id": 3, "data_movimento": "2026-02-15", "tipo_dc": "D", "valor_centavos": 300000, "doc_ref": "PIX2", "historico": "PIX para pessoa física – Socio Um (fictício)"},
        # Cliente comum nas duas empresas
        {"id": 5, "conta_bancaria_id": 1, "data_movimento": "2026-01-20", "tipo_dc": "C", "valor_centavos": 250000, "doc_ref": "TRF_RS", "historico": "TED/PIX recebido – Cliente Comum Ltda"},
        {"id": 6, "conta_bancaria_id": 3, "data_movimento": "2026-01-25", "tipo_dc": "C", "valor_centavos": 180000, "doc_ref": "TRF_MP", "historico": "TED/PIX recebido – Cliente Comum Ltda"},
        # Transferencia direta RS -> MP (mesmo valor, D/C oposto, +1 dia)
        {"id": 7, "conta_bancaria_id": 1, "data_movimento": "2026-02-01", "tipo_dc": "D", "valor_centavos": 95000, "doc_ref": "TED_OUT", "historico": "Lançamento avulso saída"},
        {"id": 8, "conta_bancaria_id": 3, "data_movimento": "2026-02-02", "tipo_dc": "C", "valor_centavos": 95000, "doc_ref": "TED_IN", "historico": "Lançamento avulso entrada"},
        # Cambios nas duas empresas
        {"id": 9, "conta_bancaria_id": 1, "data_movimento": "2026-02-05", "tipo_dc": "D", "valor_centavos": 4000000, "doc_ref": "CAMB_RS", "historico": "Câmbio contratado – fornecedor estrangeiro (País A)"},
        {"id": 10, "conta_bancaria_id": 3, "data_movimento": "2026-02-06", "tipo_dc": "D", "valor_centavos": 2000000, "doc_ref": "CAMB_MP", "historico": "Câmbio contratado – fornecedor estrangeiro (País A)"},
        # Pro-labore socia formal (2 meses)
        {"id": 11, "conta_bancaria_id": 3, "data_movimento": "2026-01-05", "tipo_dc": "D", "valor_centavos": 162100, "doc_ref": "PIX_PL1", "historico": "PIX – pró-labore sócia administradora"},
        {"id": 12, "conta_bancaria_id": 3, "data_movimento": "2026-02-05", "tipo_dc": "D", "valor_centavos": 162100, "doc_ref": "PIX_PL2", "historico": "PIX – pró-labore sócia administradora"},
    ]
    base["comprovante"] = [
        {"id": 1, "estabelecimento_id": 3, "doc_ref": "CHQ1", "contraparte_pessoa_id": 9},
        {"id": 2, "estabelecimento_id": 5, "doc_ref": "PIX1", "contraparte_pessoa_id": 9},
        {"id": 3, "estabelecimento_id": 5, "doc_ref": "PIX2", "contraparte_pessoa_id": 9},
        {"id": 4, "estabelecimento_id": 3, "doc_ref": "TRF_RS", "contraparte_pessoa_id": 40},
        {"id": 5, "estabelecimento_id": 5, "doc_ref": "TRF_MP", "contraparte_pessoa_id": 40},
    ]
    base["cambio"] = [
        {"id": 1, "estabelecimento_id": 3, "doc_ref": "CAMB_RS", "data_contratacao": "2026-02-05", "valor_total_brl_centavos": 4000000, "exportador_pessoa_id": 70},
        {"id": 2, "estabelecimento_id": 5, "doc_ref": "CAMB_MP", "data_contratacao": "2026-02-06", "valor_total_brl_centavos": 2000000, "exportador_pessoa_id": 70},
    ]
    base["recibo"] = [
        {"id": 1, "estabelecimento_id": 5, "doc_ref": "PIX_PL1", "beneficiario_pessoa_id": 10},
        {"id": 2, "estabelecimento_id": 5, "doc_ref": "PIX_PL2", "beneficiario_pessoa_id": 10},
    ]

    res = montar_conciliacao(base)
    sinais = res["sinais_carta_socios"]

    # 1. Aportes e retiradas
    ar = sinais["aportes_e_retiradas_socios"]
    assert ar["totais"]["aporte_socio_centavos"] == 1200000
    assert ar["totais"]["retirada_socio_centavos"] == 900000
    assert ar["por_contraparte"]["Socio Um"]["aporte_socio_centavos"] == 1200000
    assert ar["por_contraparte"]["Socio Um"]["retirada_socio_centavos"] == 800000
    assert ar["por_contraparte"]["Socio Um"]["empresas"] == [2, 3]
    assert ar["por_contraparte"]["nao_identificada"]["retirada_socio_centavos"] == 100000
    assert ar["por_mes"]["2026-01"]["aporte_socio_centavos"] == 1200000
    assert ar["por_mes"]["2026-02"]["retirada_socio_centavos"] == 300000
    assert ar["movimento_ids"] == [1, 2, 3, 4]
    assert ar["doc_refs"] == ["CHQ1", "CHQ2", "PIX1", "PIX2"]

    # 2. Vinculos entre empresas (transferencia direta + contrapartes em comum)
    vinc = sinais["vinculos_entre_empresas"]
    assert vinc["transferencias_diretas_rs_mp"]["qtd"] == 1
    assert vinc["transferencias_diretas_rs_mp"]["movimento_ids"] == [7, 8]
    assert vinc["transferencias_diretas_rs_mp"]["doc_refs"] == ["TED_IN", "TED_OUT"]
    nomes_comuns = [c["contraparte"] for c in vinc["contrapartes_em_comum"]]
    assert nomes_comuns == ["Cliente Comum Ltda", "Socio Um"]
    assert set(vinc["movimento_ids"]) == {1, 3, 4, 5, 6, 7, 8}

    # 3. Fornecedor exterior em comum
    fe = sinais["fornecedor_exterior_em_comum"]
    assert fe["possui_fornecedor_exterior_em_comum"] is True
    assert fe["qtd_em_comum"] == 1
    assert fe["em_comum"][0]["fornecedor"] == "Global Rubber Ltd"
    assert fe["movimento_ids_em_comum"] == [9, 10]
    assert fe["doc_refs_em_comum"] == ["CAMB_MP", "CAMB_RS"]

    # 4. Pro-labore socia formal
    pl = sinais["prolabore_socia_formal"]
    assert pl["beneficiarios"] == ["Socia Formal"]
    assert pl["qtd_pagamentos"] == 2
    assert pl["total_centavos"] == 324200
    assert pl["valor_mensal_unico_centavos"] == 162100
    assert pl["movimento_ids"] == [11, 12]
    assert pl["doc_refs"] == ["PIX_PL1", "PIX_PL2"]


def test_fornecedor_exterior_sem_comum_e_base_vazia() -> None:
    base = _base_estrutura()
    base["pessoa"].extend(
        [
            {"id": 71, "tipo_pessoa": "estrangeira", "nome_canonico": "Fornecedor Asia A"},
            {"id": 72, "tipo_pessoa": "estrangeira", "nome_canonico": "Fornecedor Asia B"},
        ]
    )
    base["cambio"] = [
        {"id": 1, "estabelecimento_id": 3, "doc_ref": "C1", "data_contratacao": "2026-01-10", "valor_total_brl_centavos": 100000, "exportador_pessoa_id": 71},
        {"id": 2, "estabelecimento_id": 5, "doc_ref": "C2", "data_contratacao": "2026-01-11", "valor_total_brl_centavos": 200000, "exportador_pessoa_id": 72},
    ]
    res = montar_conciliacao(base)
    fe = res["sinais_carta_socios"]["fornecedor_exterior_em_comum"]
    assert fe["possui_fornecedor_exterior_em_comum"] is False
    assert fe["qtd_em_comum"] == 0
    assert fe["em_comum"] == []
    assert fe["doc_refs"] == ["C1", "C2"]

    vazio = montar_conciliacao({})
    assert vazio["rota_sul"]["conciliados"] == []
    assert vazio["meia_ponte"]["recebimentos_vs_nfe_saida"]["conciliados"] == []
    assert vazio["divergencias"] == []
    assert vazio["resumo_divergencias"] == {"total": 0, "por_codigo": {}}
