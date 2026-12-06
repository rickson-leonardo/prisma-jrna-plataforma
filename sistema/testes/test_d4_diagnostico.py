from sistema.d4.diagnostico import (
    CITACOES_ENUNCIADO,
    FONTES_COBERTURA,
    MESES_D4,
    montar_diagnostico,
    renderizar_md,
)


def _base_minima() -> dict:
    return {
        "empresa": [
            {"id": 2, "pessoa_id": 20, "nome_curto": "Rota Sul"},
            {"id": 3, "pessoa_id": 30, "nome_curto": "Meia Ponte"},
        ],
        "estabelecimento": [
            {"id": 3, "empresa_id": 2},
            {"id": 4, "empresa_id": 2},
            {"id": 5, "empresa_id": 3},
        ],
        "conta_contabil": [
            {"id": 1, "empresa_id": 2, "codigo": "1.1.01.001"},
        ],
        "saldo": [
            {"id": 1, "empresa_id": 2, "conta_id": 1, "periodo": "2025-01"},
        ],
        "lancamento": [
            {"id": 1, "empresa_id": 2, "data_lancamento": "2025-01-10"},
            {"id": 2, "empresa_id": 2, "data_lancamento": "2026-02-05"},
        ],
        "conta_bancaria": [
            {"id": 1, "empresa_id": 2, "banco_nome": "Banco A", "conta_numero": "1-1"},
            {"id": 2, "empresa_id": 3, "banco_nome": "Banco B", "conta_numero": "2-2"},
            {
                "id": 3,
                "empresa_id": 2,
                "banco_nome": "Banco C",
                "conta_numero": "3-3",
                "saldo_inicial_centavos": 50000,
            },
        ],
        "movimento_bancario": [
            {"id": 1, "conta_bancaria_id": 1, "data_movimento": "2025-01-15", "historico": "PIX venda"},
            {"id": 2, "conta_bancaria_id": 2, "data_movimento": "2026-01-20", "historico": "TED cliente"},
            {"id": 3, "conta_bancaria_id": 3, "data_movimento": "2025-01-01", "historico": "Movimento"},
        ],
        "pessoa": [
            {"id": 20, "tipo_pessoa": "PJ"},
            {"id": 30, "tipo_pessoa": "PJ"},
            {"id": 100, "tipo_pessoa": "PJ"},
            {"id": 101, "tipo_pessoa": "PF"},
        ],
        "documento_fiscal": [
            {
                "id": 1,
                "estabelecimento_id": 3,
                "tipo_documento": "NFe",
                "data_emissao": "2025-02-01",
                "emitente_pessoa_id": 20,
                "destinatario_pessoa_id": 100,
            },
            {
                "id": 2,
                "estabelecimento_id": 4,
                "tipo_documento": "NFe_compra",
                "data_emissao": "2025-03-10",
                "emitente_pessoa_id": 100,
                "destinatario_pessoa_id": 20,
            },
            {
                "id": 3,
                "estabelecimento_id": 3,
                "tipo_documento": "CTe",
                "data_emissao": "2025-04-05",
            },
            {
                "id": 4,
                "estabelecimento_id": 4,
                "tipo_documento": "NFSe",
                "data_emissao": "2025-05-06",
            },
            {
                "id": 5,
                "estabelecimento_id": 3,
                "tipo_documento": "Fatura_energia",
                "data_emissao": "2025-06-07",
            },
            {
                "id": 6,
                "estabelecimento_id": 5,
                "tipo_documento": "NFe",
                "data_emissao": "2026-01-11",
                "emitente_pessoa_id": 30,
                "destinatario_pessoa_id": 100,
                "ind_ie_destinatario": 1,
            },
            {
                "id": 7,
                "estabelecimento_id": 5,
                "tipo_documento": "NFe",
                "data_emissao": "2026-01-12",
                "emitente_pessoa_id": 30,
                "destinatario_pessoa_id": 101,
                "ind_ie_destinatario": 9,
            },
            {
                "id": 8,
                "estabelecimento_id": 5,
                "tipo_documento": "NFe_compra",
                "data_emissao": "2026-01-15",
                "emitente_pessoa_id": 100,
                "destinatario_pessoa_id": 30,
            },
            {
                "id": 9,
                "estabelecimento_id": 5,
                "tipo_documento": "NFe_entrada_importacao",
                "data_emissao": "2026-02-15",
                "emitente_pessoa_id": 100,
                "destinatario_pessoa_id": 30,
            },
        ],
        "documento_fiscal_item": [
            {"id": 1, "documento_fiscal_id": 8, "descricao": "Capacete fechado"},
            {"id": 2, "documento_fiscal_id": 6, "descricao": "Capacete venda"},
        ],
        "guia": [
            {"id": 1, "estabelecimento_id": 3, "competencia": "01/2025", "data_vencimento": "2025-02-20"},
            {"id": 2, "estabelecimento_id": 5, "competencia": None, "data_vencimento": "2026-02-11"},
        ],
        "apuracao": [
            {"id": 1, "empresa_id": 3, "competencia": "01/2026"},
        ],
        "cambio": [
            {"id": 1, "estabelecimento_id": 3, "data_contratacao": "2025-07-01"},
            {"id": 2, "estabelecimento_id": 3, "data_contratacao": "2026-03-01"},
            {"id": 3, "estabelecimento_id": 5, "data_contratacao": "2026-04-01"},
        ],
        "ext_extrato_linha": [{"id": 1}, {"id": 2}],
        "ext_balancete_linha": [{"id": 1}],
        "ext_diario_lancamento": [{"id": 1}, {"id": 2}, {"id": 3}],
        "ext_razao_linha": [],
        "ext_estoque_linha": [{"id": 1}],
        "ext_documento": [{"id": 1}, {"id": 2}],
        "arquivos_d4": [
            {"caminho_relativo": "M01_2025-01-04_TRF1_01_NFe.pdf", "tamanho_bytes": 10},
            {"caminho_relativo": "Individuais/M02_doc.pdf", "tamanho_bytes": 10},
            {"caminho_relativo": "F01_2025-01-02_BOL_01.pdf", "tamanho_bytes": 10},
            {"caminho_relativo": "Goiania_PDFs_individuais/2026-01/NF3181.pdf", "tamanho_bytes": 10},
            {"caminho_relativo": "Goiania_2026-01_consolidado.pdf", "tamanho_bytes": 10},
            {"caminho_relativo": "Ficha_Estoques_Abertura_01-01-2025.xlsx", "tamanho_bytes": 10},
            {"caminho_relativo": "Livro_Diario_2025.pdf", "tamanho_bytes": 10},
        ],
    }


def test_cobertura_por_empresa_mes_e_fonte():
    diag = montar_diagnostico(_base_minima())

    assert len(diag["meses"]) == 20
    assert diag["meses"][0] == "2025-01"
    assert diag["meses"][-1] == "2026-08"
    assert tuple(diag["fontes"]) == FONTES_COBERTURA

    cob = diag["cobertura"]
    assert cob[2]["2025-01"]["lancamentos"] == 1
    assert cob[2]["2025-01"]["movimentos_bancarios"] == 2
    assert cob[2]["2025-02"]["nfe_saida"] == 1
    assert cob[2]["2025-03"]["nfe_compra_importacao"] == 1
    assert cob[2]["2025-04"]["cte"] == 1
    assert cob[2]["2025-05"]["nfse"] == 1
    assert cob[2]["2025-06"]["faturas"] == 1
    assert cob[2]["2025-02"]["guias"] == 1
    assert cob[3]["2026-01"]["nfe_saida"] == 2
    assert cob[3]["2026-01"]["nfe_compra_importacao"] == 1
    assert cob[3]["2026-02"]["nfe_compra_importacao"] == 1
    assert cob[3]["2026-02"]["guias"] == 1
    assert cob[3]["2026-01"]["apuracoes"] == 1


def test_lacunas_objetivas_e_empresa_sem_nfe_saida():
    base = _base_minima()
    diag = montar_diagnostico(base)
    lac = diag["lacunas"]

    assert "2025-02" in lac["meses_sem_extrato"][2]
    assert "2025-01" not in lac["meses_sem_extrato"][2]
    assert "2025-01" in lac["meses_sem_extrato"][3]
    assert "2026-01" not in lac["meses_sem_extrato"][3]

    assert "2025-01" not in lac["meses_sem_lancamento"][2]
    assert lac["meses_sem_lancamento"][3] == list(MESES_D4)
    assert lac["empresas_sem_nfe_saida"] == []
    assert lac["empresas_sem_contabilidade"] == [3]

    ids_sem_saldo = [c["id"] for c in lac["contas_bancarias_sem_saldo_inicial"]]
    assert ids_sem_saldo == [1, 2]

    base["documento_fiscal"] = [
        d for d in base["documento_fiscal"] if d["estabelecimento_id"] != 5 or d["tipo_documento"] != "NFe"
    ]
    diag_sem_nfe = montar_diagnostico(base)
    assert diag_sem_nfe["lacunas"]["empresas_sem_nfe_saida"] == [3]


def test_citacoes_enunciado_e_contagens_acervo():
    diag = montar_diagnostico(_base_minima())

    assert len(CITACOES_ENUNCIADO) == 6
    assert all(c["fonte"] for c in CITACOES_ENUNCIADO)

    por_chave = {c["chave"]: c for c in diag["citacoes_enunciado"]}
    assert por_chave["nfe_rota_sul"]["citado"] == 168
    assert por_chave["nfe_rota_sul"]["encontrado"] == 1
    assert por_chave["nfe_meia_ponte_pj"]["encontrado"] == 1
    assert por_chave["nfe_meia_ponte_pf"]["encontrado"] == 1
    assert por_chave["cambios_rota_sul"]["encontrado"] == 2
    assert "1 em 2026; 1 em 2025" in por_chave["cambios_rota_sul"]["observacao"]
    assert por_chave["cambios_meia_ponte"]["encontrado"] == 1
    assert por_chave["nfe_capacetes_meia_ponte"]["encontrado"] == 1

    assert diag["acervo_ext"] == {
        "ext_extrato_linha": 2,
        "ext_balancete_linha": 1,
        "ext_diario_lancamento": 3,
        "ext_razao_linha": 0,
        "ext_estoque_linha": 1,
        "ext_documento": 2,
    }
    assert diag["arquivos_por_prefixo"] == {
        "M": 2,
        "F": 1,
        "Goiania": 2,
        "outros": 2,
        "total": 7,
    }


def test_renderizar_md_inclui_secoes_e_totais():
    diag = montar_diagnostico(_base_minima())
    md = renderizar_md(diag)

    assert "# Diagnóstico de cobertura dos dados (Dossiê 4)" in md
    assert "### Empresa 2 — Rota Sul" in md
    assert "### Empresa 3 — Meia Ponte" in md
    assert "## 2. Lacunas objetivas" in md
    assert "## 3. Citações do enunciado × base" in md
    assert "168 NF-e da Rota Sul" in md
    assert "## 4. Acervo extraído (`acervo.ext_*`) e arquivos (`arquivos_d4`)" in md
    assert "`ext_extrato_linha`" in md
    assert "| **Total** | **7** |" in md
