"""Testes unitarios puros (sem banco) para sistema.d4.evidencias (T08)."""

from __future__ import annotations

from sistema.d4.evidencias import (
    CATEGORIAS_EVIDENCIA,
    MIN_EVIDENCIAS_POR_EMPRESA,
    MIN_EVIDENCIAS_TOTAL,
    montar_candidatos,
    montar_evidencias,
    montar_matriz_completa,
)

CAMPOS_OBRIGATORIOS = {
    "empresa",
    "documento",
    "arquivo",
    "arquivo_existe",
    "competencia",
    "valor_centavos",
    "informacao_extraida",
    "pergunta_parte_ii",
    "indicador",
}


def _indicadores_minimos() -> dict[str, dict]:
    return {
        "faturamento": {},
        "teto_simples": {},
        "interna_interestadual": {},
        "b2b_b2c": {},
        "aquisicoes": {},
        "despesas_creditaveis": {},
    }


def _fixture_base() -> dict:
    arquivos_existentes = [
        "RS/nfe_b2b_100.pdf",
        "RS/nfe_b2b_200.pdf",
        "MP/nfe_pf_10.pdf",
        "MP/nfe_pf_20.pdf",
        "MP/nfe_imp_1.pdf",
        "MP/nfe_compra_1.pdf",
        "RS/cte_1.pdf",
        "RS/cte_2.pdf",
        "RS/cambio_1.pdf",
        "MP/guia_icms_1.pdf",
        "MP/pgdas_1.pdf",
        "RS/das_1.pdf",
        "RS/extrato_rs.xlsx",
        "MP/extrato_mp.xlsx",
        "MP/fatura_energia_1.pdf",
        "RS/recibo_aluguel_1.pdf",
        "MP/boleto_aluguel_1.pdf",
        "RS/balancete.pdf",
    ]
    return {
        "empresa": [
            {"id": 2, "chave": "emp:rota_sul_d4", "pessoa_id": 2},
            {"id": 3, "chave": "emp:meia_ponte", "pessoa_id": 3},
        ],
        "estabelecimento": [
            {"id": 3, "empresa_id": 2, "tipo": "matriz", "uf": "SC"},
            {"id": 5, "empresa_id": 3, "tipo": "matriz", "uf": "GO"},
        ],
        "conta_bancaria": [
            {"id": 1, "empresa_id": 2, "estabelecimento_id": 3},
            {"id": 3, "empresa_id": 3, "estabelecimento_id": 5},
        ],
        "pessoa": [
            {"id": 2, "nome_canonico": "Rota Sul Ltda", "tipo_pessoa": "PJ"},
            {"id": 3, "nome_canonico": "Meia Ponte Ltda", "tipo_pessoa": "PJ"},
            {"id": 10, "nome_canonico": "Cliente PJ Alpha", "tipo_pessoa": "PJ"},
            {"id": 11, "nome_canonico": "Cliente PF Maria", "tipo_pessoa": "PF"},
            {"id": 12, "nome_canonico": "Fornecedor Nacional", "tipo_pessoa": "PJ"},
            {"id": 13, "nome_canonico": "Transportadora Sul", "tipo_pessoa": "PJ"},
            {"id": 14, "nome_canonico": "Exportador Exterior", "tipo_pessoa": "PJ"},
        ],
        "pessoa_identificador": [
            {"id": 1, "pessoa_id": 10, "tipo_id": "CNPJ", "valor": "11.111.111/0001-11"},
            {"id": 2, "pessoa_id": 11, "tipo_id": "CPF", "valor": "111.111.111-11"},
        ],
        "documento_fiscal": [
            # NF-e B2B (dois candidatos para testar preferencia pelo maior valor)
            {
                "id": 1,
                "chave": "nrm:df:extdoc:D4/RS/nfe_b2b_100.pdf:1",
                "estabelecimento_id": 3,
                "tipo_documento": "NFe",
                "numero": "100",
                "data_emissao": "2026-02-10",
                "emitente_pessoa_id": 2,
                "destinatario_pessoa_id": 10,
                "valor_total_centavos": 100_000,
                "uf_destino": "PR",
                "doc_ref": "NF100",
            },
            {
                "id": 2,
                "chave": "nrm:df:extdoc:D4/RS/nfe_b2b_200.pdf:1",
                "estabelecimento_id": 3,
                "tipo_documento": "NFe",
                "numero": "200",
                "data_emissao": "2026-03-10",
                "emitente_pessoa_id": 2,
                "destinatario_pessoa_id": 10,
                "valor_total_centavos": 500_000,
                "uf_destino": "SP",
                "doc_ref": "NF200",
            },
            # NF-e PF (dois candidatos)
            {
                "id": 3,
                "chave": "nrm:df:extdoc:D4/MP/nfe_pf_10.pdf:1",
                "estabelecimento_id": 5,
                "tipo_documento": "NFe",
                "numero": "10",
                "data_emissao": "2026-01-15",
                "emitente_pessoa_id": 3,
                "destinatario_pessoa_id": 11,
                "valor_total_centavos": 20_000,
                "uf_destino": "GO",
                "doc_ref": "NF10",
            },
            {
                "id": 4,
                "chave": "nrm:df:extdoc:D4/MP/nfe_pf_20.pdf:1",
                "estabelecimento_id": 5,
                "tipo_documento": "NFe",
                "numero": "20",
                "data_emissao": "2026-04-15",
                "emitente_pessoa_id": 3,
                "destinatario_pessoa_id": 11,
                "valor_total_centavos": 80_000,
                "uf_destino": "DF",
                "doc_ref": "NF20",
            },
            # NF-e importacao
            {
                "id": 5,
                "chave": "nrm:df:extdoc:D4/MP/nfe_imp_1.pdf:1",
                "estabelecimento_id": 5,
                "tipo_documento": "NFe_entrada_importacao",
                "numero": "DI-01",
                "data_emissao": "2026-05-01",
                "emitente_pessoa_id": 3,
                "destinatario_pessoa_id": 3,
                "valor_total_centavos": 900_000,
                "doc_ref": "IMP01",
            },
            # NF-e compra nacional
            {
                "id": 6,
                "chave": "nrm:df:extdoc:D4/MP/nfe_compra_1.pdf:1",
                "estabelecimento_id": 5,
                "tipo_documento": "NFe_compra",
                "numero": "401",
                "data_emissao": "2026-06-01",
                "emitente_pessoa_id": 12,
                "destinatario_pessoa_id": 3,
                "valor_total_centavos": 300_000,
                "doc_ref": "COMP401",
            },
            # CT-e (um existente menor, um inexistente maior -> deve preferir o existente)
            {
                "id": 7,
                "chave": "nrm:df:extdoc:D4/RS/cte_1.pdf:1",
                "estabelecimento_id": 3,
                "tipo_documento": "CTe",
                "numero": "7001",
                "data_emissao": "2026-02-20",
                "emitente_pessoa_id": 13,
                "destinatario_pessoa_id": 2,
                "valor_total_centavos": 150_000,
                "doc_ref": "CTE7001",
            },
            {
                "id": 8,
                "chave": "nrm:df:extdoc:D4/RS/cte_inexistente.pdf:1",
                "estabelecimento_id": 3,
                "tipo_documento": "CTe",
                "numero": "7002",
                "data_emissao": "2026-02-21",
                "emitente_pessoa_id": 13,
                "destinatario_pessoa_id": 2,
                "valor_total_centavos": 999_000,
                "doc_ref": "CTE7002",
            },
            # Fatura de energia (sem chave extdoc -> resolve por doc_ref via ext_documento)
            {
                "id": 9,
                "chave": "sem_caminho_na_chave",
                "estabelecimento_id": 5,
                "tipo_documento": "Fatura_energia",
                "numero": "UC-99",
                "data_emissao": "2026-07-10",
                "emitente_pessoa_id": 12,
                "destinatario_pessoa_id": 3,
                "valor_total_centavos": 45_000,
                "doc_ref": "DEB999",
            },
        ],
        "cambio": [
            {
                "id": 1,
                "chave": "nrm:camb:extdoc:D4/RS/cambio_1.pdf:1",
                "estabelecimento_id": 3,
                "contrato_numero": "CAMB01",
                "data_contratacao": "2026-03-12",
                "moeda_estrangeira": "USD",
                "valor_total_brl_centavos": 750_000,
                "exportador_pessoa_id": 14,
                "doc_ref": "CAMB01",
            },
        ],
        "guia": [
            {
                "id": 1,
                "chave": "nrm:guia:extdoc:D4/MP/guia_icms_1.pdf:1",
                "estabelecimento_id": 5,
                "tipo_guia": "DARE_GO_ICMS_IMP",
                "competencia": "05/2026",
                "data_vencimento": "2026-05-20",
                "valor_total_centavos": 180_000,
                "uf": "GO",
                "doc_ref": "DARE01",
            },
            {
                "id": 2,
                "chave": "nrm:guia:extdoc:D4/RS/das_1.pdf:1",
                "estabelecimento_id": 3,
                "tipo_guia": "DAS",
                "competencia": "04/2026",
                "data_vencimento": "2026-05-20",
                "valor_total_centavos": 120_000,
                "doc_ref": "DAS01",
            },
        ],
        "apuracao": [
            {
                "id": 1,
                "chave": "nrm:apur:extdoc:D4/MP/pgdas_1.pdf:1",
                "empresa_id": 3,
                "tipo_apuracao": "PGDAS_D",
                "competencia": "04/2026",
                "receita_bruta_centavos": 2_000_000,
                "tributo_apurado_centavos": 160_000,
                "doc_ref": "PGDAS01",
            },
        ],
        "recibo": [
            {
                "id": 1,
                "chave": "nrm:rec:extdoc:D4/RS/recibo_aluguel_1.pdf:1",
                "estabelecimento_id": 3,
                "subtipo": "aluguel",
                "data_recibo": "2026-01-05",
                "competencia": "01/2026",
                "valor_centavos": 65_000,
                "doc_ref": "BOL01",
            },
        ],
        "comprovante": [
            {
                "id": 1,
                "estabelecimento_id": 5,
                "doc_ref": "BOL_GO_01",
                "valor_centavos": 95_000,
            },
        ],
        "movimento_bancario": [],
        "ext_documento": [
            {
                "id": 1,
                "chave": "extdoc:D4/MP/fatura_energia_1.pdf:1",
                "arquivo_id": 50,
                "modelo": "Fatura-energia",
                "doc_ref": "DEB999",
            },
            {
                "id": 2,
                "chave": "extdoc:D4/MP/boleto_aluguel_1.pdf:1",
                "arquivo_id": 51,
                "modelo": "Boleto-aluguel",
                "data_emissao": "2026-02-05",
                "doc_ref": "BOL_GO_01",
                "estabelecimento_prefixo": "G",
                "valor_total_centavos": None,
            },
        ],
        "ext_extrato_linha": [
            {
                "id": 1,
                "arquivo_id": 81,
                "conta_codigo": "matriz_2026",
                "data_movimento": "2026-01-10",
                "credito_centavos": 2_500_000,
                "debito_centavos": None,
            },
            {
                "id": 2,
                "arquivo_id": 80,
                "conta_codigo": "goiania_2026",
                "data_movimento": "2026-01-11",
                "credito_centavos": 1_800_000,
                "debito_centavos": None,
            },
        ],
        "ext_balancete_linha": [
            {
                "id": 1,
                "arquivo_id": 77,
                "periodo": "2026-03",
                "conta_codigo": "4.1.01.001",
                "conta_nome": "Receita de vendas",
                "debito_centavos": 0,
                "credito_centavos": 1_200_000,
                "saldo_atual_centavos": -1_200_000,
            },
        ],
        "bru_arquivo": [
            {"id": 50, "caminho_relativo": "D4/MP/fatura_energia_1.pdf"},
            {"id": 51, "caminho_relativo": "D4/MP/boleto_aluguel_1.pdf"},
            {"id": 77, "caminho_relativo": "D4/RS/balancete.pdf"},
            {"id": 80, "caminho_relativo": "D4/MP/extrato_mp.xlsx"},
            {"id": 81, "caminho_relativo": "D4/RS/extrato_rs.xlsx"},
        ],
        "arquivos_d4": [{"caminho_relativo": c, "tamanho_bytes": 100} for c in arquivos_existentes],
    }


def test_montar_evidencias_cobre_requisitos_e_esquema() -> None:
    base = _fixture_base()
    indicadores = _indicadores_minimos()
    evidencias = montar_evidencias(base, indicadores)

    assert len(evidencias) >= MIN_EVIDENCIAS_TOTAL
    assert {e["categoria"] for e in evidencias} == set(CATEGORIAS_EVIDENCIA)

    por_empresa = {"rota_sul": 0, "meia_ponte": 0}
    for ev in evidencias:
        assert CAMPOS_OBRIGATORIOS.issubset(ev.keys())
        assert isinstance(ev["valor_centavos"], int)
        assert ev["indicador"] in indicadores
        assert ev["arquivo_existe"] is True
        assert ev["selecionada"] is True
        por_empresa[ev["empresa"]] += 1

    assert por_empresa["rota_sul"] >= MIN_EVIDENCIAS_POR_EMPRESA
    assert por_empresa["meia_ponte"] >= MIN_EVIDENCIAS_POR_EMPRESA


def test_prefere_maior_valor_e_arquivo_existente() -> None:
    base = _fixture_base()
    indicadores = _indicadores_minimos()
    evidencias = montar_evidencias(base, indicadores)
    por_cat = {e["categoria"]: e for e in evidencias}

    # Entre NF 100 (100_000) e NF 200 (500_000), escolhe NF 200
    assert por_cat["nfe_saida_b2b"]["documento"] == "NF-e 200"
    assert por_cat["nfe_saida_b2b"]["valor_centavos"] == 500_000

    # Entre NF PF 10 (20_000) e NF PF 20 (80_000), escolhe NF 20
    assert por_cat["nfe_saida_pf"]["documento"] == "NF-e 20"

    # Entre CT-e 7001 (existente, 150_000) e CT-e 7002 (inexistente, 999_000), escolhe 7001
    assert por_cat["cte"]["documento"] == "CT-e 7001"
    assert por_cat["cte"]["arquivo_existe"] is True

    # Fatura de energia resolvida por doc_ref via ext_documento
    assert por_cat["fatura_utilidade"]["arquivo"] == "MP/fatura_energia_1.pdf"
    assert por_cat["fatura_utilidade"]["arquivo_existe"] is True

    # Aluguel: Meia Ponte (95_000 via comprovante) vence Rota Sul (65_000)
    assert por_cat["aluguel"]["empresa"] == "meia_ponte"
    assert por_cat["aluguel"]["valor_centavos"] == 95_000


def test_arquivo_ausente_marca_false_e_nao_inventa_nome() -> None:
    base = _fixture_base()
    base["documento_fiscal"].append(
        {
            "id": 99,
            "chave": "nrm:df:sem_caminho",
            "estabelecimento_id": 5,
            "tipo_documento": "NFe_compra",
            "numero": "999",
            "data_emissao": "2026-08-01",
            "emitente_pessoa_id": 12,
            "destinatario_pessoa_id": 3,
            "valor_total_centavos": 50_000,
            "doc_ref": "REF_INEXISTENTE",
        }
    )
    candidatos = montar_candidatos(base, _indicadores_minimos())
    alvo = [c for c in candidatos if c["documento"] == "NF-e Compra 999"]
    assert len(alvo) == 1
    assert alvo[0]["arquivo"] is None
    assert alvo[0]["arquivo_existe"] is False

    cte_inex = [c for c in candidatos if c["documento"] == "CT-e 7002"]
    assert len(cte_inex) == 1
    assert cte_inex[0]["arquivo"] == "RS/cte_inexistente.pdf"
    assert cte_inex[0]["arquivo_existe"] is False


def test_devolve_lista_completa_de_candidatos_e_flag_provisorio() -> None:
    base = _fixture_base()
    indicadores = _indicadores_minimos()
    matriz = montar_matriz_completa(base, indicadores)

    assert len(matriz["candidatos"]) > len(matriz["selecionadas"])
    assert sum(1 for c in matriz["candidatos"] if c["selecionada"]) == len(matriz["selecionadas"])
    assert matriz["resumo"]["categorias_ausentes"] == []
    assert matriz["resumo"]["todos_arquivos_existem"] is True
    assert matriz["resumo"]["provisorio_ate"] == "PB-T08-1"

    base["d4_evidencia_documental"] = [{"id": 1}]
    matriz_homol = montar_matriz_completa(base, indicadores)
    assert matriz_homol["resumo"]["provisorio_ate"] is None
