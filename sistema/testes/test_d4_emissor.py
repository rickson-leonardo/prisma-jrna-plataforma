"""Testes sem banco (fixture mínima em memória) do emissor e template do Dossiê 4."""

from __future__ import annotations

import json
import re
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

import pymupdf
import pytest

from sistema.config import PLATAFORMA_DIR
from sistema.d4.planilha_d4 import CRITERIOS_QUADRO_COMPARATIVO
from sistema.web import emissor_dossie4


def _base_minima() -> dict[str, Any]:
    return {
        "empresa": [
            {"id": 2, "chave": "emp:rota_sul_d4", "nome_curto": "Rota Sul", "pessoa_id": 20},
            {"id": 3, "chave": "emp:meia_ponte", "nome_curto": "Meia Ponte", "pessoa_id": 30},
        ],
        "estabelecimento": [
            {
                "id": 3,
                "empresa_id": 2,
                "tipo": "matriz",
                "uf": "SC",
                "municipio": "Joinville",
                "endereco": "Av. Industrial, 100",
                "cnpj": "11.222.333/0001-81",
            },
            {
                "id": 4,
                "empresa_id": 2,
                "tipo": "filial",
                "uf": "SC",
                "municipio": "Itajaí",
                "endereco": "Rua Portuária, 50",
                "cnpj": "11.222.333/0002-62",
            },
            {
                "id": 5,
                "empresa_id": 3,
                "tipo": "matriz",
                "uf": "GO",
                "municipio": "Goiânia",
                "endereco": "Rua das Mangueiras, 215",
                "cnpj": "44.555.666/0001-00",
            },
        ],
        "conta_contabil": [
            {"id": 101, "empresa_id": 2, "codigo": "1.1.02.001", "nome": "Banco Matriz", "grupo": "1"},
            {"id": 102, "empresa_id": 2, "codigo": "4.1.01.001", "nome": "Receita B2B NF-e", "grupo": "4"},
            {"id": 103, "empresa_id": 2, "codigo": "4.1.01.002", "nome": "Receita Varejo Loja", "grupo": "4"},
        ],
        "lancamento": [
            {"id": 1, "empresa_id": 2, "data_lancamento": "2026-01-10", "tag_ref": "M01", "historico": "Venda balcao"},
            {"id": 2, "empresa_id": 2, "data_lancamento": "2026-01-15", "tag_ref": "M02", "historico": "Venda B2B"},
        ],
        "partida": [
            {"id": 1, "lancamento_id": 1, "conta_id": 101, "dc": "D", "valor_centavos": 500_000},
            {"id": 2, "lancamento_id": 1, "conta_id": 103, "dc": "C", "valor_centavos": 500_000},
            {"id": 3, "lancamento_id": 2, "conta_id": 101, "dc": "D", "valor_centavos": 1_200_000},
            {"id": 4, "lancamento_id": 2, "conta_id": 102, "dc": "C", "valor_centavos": 1_200_000},
        ],
        "saldo": [
            {
                "id": 1,
                "empresa_id": 2,
                "conta_id": 101,
                "fonte": "balancete",
                "periodo": "2026-01",
                "saldo_anterior_centavos": 0,
                "debito_centavos": 1_700_000,
                "credito_centavos": 0,
                "saldo_atual_centavos": 1_700_000,
            }
        ],
        "conta_bancaria": [
            {"id": 1, "empresa_id": 2, "estabelecimento_id": 3, "chave": "banco_matriz", "descricao": "Conta Matriz"},
            {"id": 2, "empresa_id": 2, "estabelecimento_id": 4, "chave": "banco_filial", "descricao": "Conta Filial"},
            {"id": 3, "empresa_id": 3, "estabelecimento_id": 5, "chave": "banco_mp", "descricao": "Conta Goiania"},
        ],
        "movimento_bancario": [
            {
                "id": 10,
                "conta_bancaria_id": 1,
                "data_movimento": "2026-01-10",
                "tipo_dc": "C",
                "valor_centavos": 500_000,
                "saldo_apos_centavos": 500_000,
                "doc_ref": "M01",
                "historico": "Deposito de numerario - loja",
            },
            {
                "id": 11,
                "conta_bancaria_id": 1,
                "data_movimento": "2026-01-15",
                "tipo_dc": "C",
                "valor_centavos": 1_200_000,
                "saldo_apos_centavos": 1_700_000,
                "doc_ref": "M02",
                "historico": "TED recebido - Cliente Alfa Ltda",
            },
            {
                "id": 12,
                "conta_bancaria_id": 1,
                "data_movimento": "2026-01-20",
                "tipo_dc": "D",
                "valor_centavos": 400_000,
                "saldo_apos_centavos": 1_300_000,
                "doc_ref": "M03",
                "historico": "Cambio contratado - Exportador Exterior",
            },
            {
                "id": 13,
                "conta_bancaria_id": 1,
                "data_movimento": "2026-01-25",
                "tipo_dc": "D",
                "valor_centavos": 80_000,
                "saldo_apos_centavos": 1_220_000,
                "doc_ref": "M04",
                "historico": "Aluguel galpao comercial",
            },
            {
                "id": 20,
                "conta_bancaria_id": 3,
                "data_movimento": "2026-01-18",
                "tipo_dc": "C",
                "valor_centavos": 2_000_000,
                "saldo_apos_centavos": 2_000_000,
                "doc_ref": "G01",
                "historico": "TED recebido - Cliente Beta SA",
            },
            {
                "id": 21,
                "conta_bancaria_id": 3,
                "data_movimento": "2026-01-22",
                "tipo_dc": "D",
                "valor_centavos": 600_000,
                "saldo_apos_centavos": 1_400_000,
                "doc_ref": "G02",
                "historico": "Compra de capacetes nacionais",
            },
        ],
        "pessoa": [
            {"id": 20, "nome_canonico": "Rota Sul Importadora Ltda.", "tipo_pessoa": "PJ"},
            {"id": 30, "nome_canonico": "Meia Ponte Pneus Ltda.", "tipo_pessoa": "PJ"},
            {"id": 50, "nome_canonico": "Cliente Beta SA", "tipo_pessoa": "PJ"},
            {"id": 51, "nome_canonico": "Joao Consumidor", "tipo_pessoa": "PF"},
            {"id": 60, "nome_canonico": "Fornecedor Asia Co", "tipo_pessoa": "estrangeira"},
        ],
        "pessoa_identificador": [
            {"id": 1, "pessoa_id": 50, "tipo_id": "CNPJ", "valor": "11222333000181"},
            {"id": 2, "pessoa_id": 51, "tipo_id": "CPF", "valor": "12345678901"},
        ],
        "documento_fiscal": [
            {
                "id": 100,
                "estabelecimento_id": 5,
                "tipo_documento": "NFe",
                "numero": "1001",
                "doc_ref": "G01",
                "data_emissao": "2026-01-15",
                "emitente_pessoa_id": 30,
                "destinatario_pessoa_id": 50,
                "ind_ie_destinatario": 1,
                "uf_destino": "SP",
                "valor_total_centavos": 2_000_000,
                "chave": "extdoc:D4/Goiania/G01_NFe_1001.pdf:1",
            },
            {
                "id": 101,
                "estabelecimento_id": 5,
                "tipo_documento": "NFe",
                "numero": "1002",
                "doc_ref": "G03",
                "data_emissao": "2026-01-16",
                "emitente_pessoa_id": 30,
                "destinatario_pessoa_id": 51,
                "ind_ie_destinatario": 9,
                "uf_destino": "GO",
                "valor_total_centavos": 100_000,
                "chave": "extdoc:D4/Goiania/G03_NFe_1002.pdf:1",
            },
            {
                "id": 102,
                "estabelecimento_id": 5,
                "tipo_documento": "NFe_compra",
                "numero": "501",
                "doc_ref": "G02",
                "data_emissao": "2026-01-20",
                "emitente_pessoa_id": 50,
                "destinatario_pessoa_id": 30,
                "valor_total_centavos": 600_000,
                "chave": "extdoc:D4/Goiania/G02_NFe_compra.pdf:1",
            },
        ],
        "documento_fiscal_item": [
            {
                "id": 1,
                "documento_fiscal_id": 100,
                "descricao": "Pneu Moto 90/90-18",
                "ncm_hs": "40114000",
                "cfop": "6102",
                "quantidade_micro": 10_000_000,
                "valor_total_centavos": 2_000_000,
            },
        ],
        "apuracao": [
            {
                "id": 1,
                "empresa_id": 3,
                "tipo_apuracao": "PGDAS_D",
                "competencia": "2026-01",
                "receita_bruta_centavos": 2_100_000,
                "tributo_apurado_centavos": 150_000,
                "doc_ref": "G_PGDAS_01",
            }
        ],
        "cambio": [
            {
                "id": 1,
                "estabelecimento_id": 3,
                "contrato_numero": "C001",
                "doc_ref": "M03",
                "data_contratacao": "2026-01-20",
                "exportador_pessoa_id": 60,
                "moeda_estrangeira": "USD",
                "principal_brl_centavos": 400_000,
                "valor_total_brl_centavos": 400_000,
            }
        ],
        "guia": [],
        "recibo": [
            {
                "id": 1,
                "estabelecimento_id": 3,
                "subtipo": "aluguel",
                "competencia": "2026-01",
                "data_recibo": "2026-01-25",
                "valor_centavos": 80_000,
                "doc_ref": "M04",
            }
        ],
        "comprovante": [],
        "estoque_movimento": [],
        "vw_d4_faturamento_grupo_economico": [
            {"empresa_chave": "emp:meia_ponte", "ano_mes": "2026-01", "faturamento_centavos": 2_100_000}
        ],
        "ext_extrato_linha": [],
        "ext_balancete_linha": [],
        "ext_estoque_linha": [],
        "ext_documento": [],
        "bru_arquivo": [
            {"id": 1, "nome": "G01_NFe_1001.pdf", "caminho_relativo": "D4/Goiania/G01_NFe_1001.pdf"},
            {"id": 2, "nome": "G03_NFe_1002.pdf", "caminho_relativo": "D4/Goiania/G03_NFe_1002.pdf"},
        ],
        "arquivos_d4": [
            {"caminho_relativo": "Goiania/G01_NFe_1001.pdf", "tamanho_bytes": 1024},
            {"caminho_relativo": "Goiania/G03_NFe_1002.pdf", "tamanho_bytes": 1024},
        ],
    }


def _fixture_dados_d4() -> dict[str, Any]:
    base = _base_minima()
    return {
        "emitido_em": datetime(2026, 12, 6, 15, 30, 0),
        "empresa": {
            "id": 2,
            "chave": "emp:rota_sul_d4",
            "nome_curto": "Rota Sul",
            "razao_social": "Rota Sul Importadora Ltda.",
            "status_validacao": "pendente_revisao",
        },
        "rt": {"nome": "Contadora Teste", "crc": "CRC-DF 000.000/O-0"},
        "base": base,
        "secoes": {
            "d4_02_enquadramento": [
                {
                    "codigo_secao": "objetivo",
                    "ordem": 10,
                    "titulo": "Objetivo do levantamento",
                    "conteudo_md": "ABERTURA_ENQUADRAMENTO_MARCA",
                    "status_validacao": "pendente_revisao",
                },
                {
                    "codigo_secao": "conclusao_enquadramento",
                    "ordem": 20,
                    "titulo": "Conclusão descritiva",
                    "conteudo_md": "FECHO_POR_CODIGO_MARCA",
                    "status_validacao": "pendente_revisao",
                },
                {
                    "codigo_secao": "observacoes_finais",
                    "ordem": 60,
                    "titulo": "Encaminhamento de revisão",
                    "conteudo_md": "FECHO_POR_ORDEM_MARCA",
                    "status_validacao": "homologado_contadora",
                },
            ],
            "d4_07_recomendacao": [
                {
                    "codigo_secao": "encaminhamento_2027",
                    "ordem": 15,
                    "titulo": "Encaminhamento preliminar",
                    "conteudo_md": "Em redação pela RT.",
                    "status_validacao": "pendente_revisao",
                }
            ],
        },
        "quarentena": [
            {
                "modulo": "d4_classificacao_bancaria",
                "total": 6,
                "homologados": 4,
                "inconsistencias": 0,
                "pendentes": 2,
            },
            {
                "modulo": "d4_premissas_apuradas",
                "total": 2,
                "homologados": 1,
                "inconsistencias": 0,
                "pendentes": 1,
            },
            {
                "modulo": "d4_evidencia_documental",
                "total": 12,
                "homologados": 12,
                "inconsistencias": 0,
                "pendentes": 0,
            },
        ],
        "regua": [
            {
                "matriz": "d4_p1",
                "bloco": "P1",
                "bloco_titulo": "Apresentação e fundamentação normativa",
                "codigo": "R4-01",
                "descricao": "Critério sintético 1",
                "referencia_fonte": "Doc 1, seção 10, item 1",
                "nota": 4,
                "nao_aplicavel": False,
                "status_validacao": "homologado_contadora",
            },
            {
                "matriz": "d4_p1",
                "bloco": "P1",
                "bloco_titulo": "Apresentação e fundamentação normativa",
                "codigo": "R4-02",
                "descricao": "Critério sintético 2",
                "referencia_fonte": "Doc 1, seção 10, item 2",
                "nota": 3,
                "nao_aplicavel": False,
                "status_validacao": "pendente_revisao",
            },
            {
                "matriz": "d4_p2",
                "bloco": "P2",
                "bloco_titulo": "Levantamento e enquadramento",
                "codigo": "R4-04",
                "descricao": "Critério sem nota",
                "referencia_fonte": "Doc 1, seção 10, item 3",
                "nota": None,
                "nao_aplicavel": False,
                "status_validacao": "pendente_revisao",
            },
        ],
        "consultas_d4": [
            {
                "numero_questao": 1,
                "enunciado": "Risco de exclusão retroativa por soma de receitas de grupo econômico",
                "resposta_autoral": "Submeter à análise societária formal antes da opção para 2027.",
                "norma_citada": "LC 123/2006, art. 3º, § 4º",
                "link_oficial": "https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm",
                "data_acesso": "2026-12-06",
                "impacto_se_alterada": "Impede permanência no Simples Nacional.",
                "status_validacao": "alerta_inconsistencia",
            },
            {
                "numero_questao": 2,
                "enunciado": "Dúvida sobre aproveitamento de crédito em serviços contábeis no Modelo B",
                "resposta_autoral": "Manter segregado até regulamentação definitiva.",
                "norma_citada": "LC 214/2025",
                "link_oficial": "https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm",
                "data_acesso": "2026-12-06",
                "impacto_se_alterada": "Altera o total de despesas creditáveis.",
                "status_validacao": "pendente_revisao",
            },
            {
                "numero_questao": 3,
                "enunciado": "Premissa didática de alíquota regular de 10% para IBS e CBS",
                "resposta_autoral": "Aplicada na simulação conforme seção 4 do enunciado.",
                "norma_citada": "Enunciado Dossiê 4, seção 4",
                "link_oficial": "",
                "data_acesso": "2026-12-06",
                "impacto_se_alterada": "Altera os valores absolutos da simulação.",
                "status_validacao": "homologado_contadora",
            },
        ],
        "diario_ia": [
            {
                "ferramenta": "Assistente IA Sintético",
                "entregavel": "Doc. 05 — Simulação",
                "finalidade": "Organização das tabelas comparativas",
                "prompt_resumo": "Estruturar quadro comparativo de 13 critérios sem alterar números.",
                "fonte_oficial": "https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm",
                "revisao_humana": "Números conferidos contra a planilha de memória de cálculo.",
                "status_validacao": "pendente_revisao",
            }
        ],
        "pendencias_total": 3,
    }


def _texto_visivel(html: str) -> str:
    sem_blocos = re.sub(r"<(style|script)\b[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    sem_tags = re.sub(r"<[^>]+>", " ", sem_blocos)
    return re.sub(r"\s+", " ", sem_tags).strip()


def test_constantes_e_catalogo_12_documentos() -> None:
    assert emissor_dossie4.EXPORT_D4_DIR == PLATAFORMA_DIR / "exportacoes" / "dossie4"
    assert emissor_dossie4.XLSX_NOME == "D4_Memoria_Calculo.xlsx"
    assert emissor_dossie4.MANIFESTO == "_manifesto.json"

    esperado = [
        ("d4_00_indice", "00_Indice_Geral_Dossie4.pdf"),
        ("d4_01_normas", "01_Fundamentacao_Normativa_Parte_I.pdf"),
        ("d4_02_enquadramento", "02_Levantamento_Enquadramento_Simples.pdf"),
        ("d4_03_clientes", "03_Perfil_Clientes_Vendas.pdf"),
        ("d4_04_aquisicoes", "04_Fornecedores_Compras_Importacoes.pdf"),
        ("d4_05_simulacao", "05_Simulacao_Integral_Hibrido.pdf"),
        ("d4_06_divergencias", "06_Divergencias_Lacunas_Documentos.pdf"),
        ("d4_07_recomendacao", "07_Recomendacao_Providencias_2027.pdf"),
        ("d4_08_parecer_carta", "08_Parecer_Carta_Socios_Etica.pdf"),
        ("d4_09_evidencias", "09_Matriz_Evidencias_Documentais.pdf"),
        ("d4_10_premissas", "10_Premissas_Riscos_Fontes.pdf"),
        ("d4_11_ia", "11_Declaracao_Uso_IA.pdf"),
    ]
    assert list(emissor_dossie4.DOCUMENTOS.keys()) == [k for k, _ in esperado]
    for chave, arq in esperado:
        assert emissor_dossie4.DOCUMENTOS[chave]["arquivo"] == arq


def test_todos_12_docs_renderizam_sem_jargao_e_com_fonte_minima() -> None:
    dados = _fixture_dados_d4()
    proibidos = ("erp.", "d4_", "motor_", "sqlite", "postgres")

    for doc in emissor_dossie4.DOCUMENTOS:
        html = emissor_dossie4.html_documento(doc, para_web=True, dados=dados)
        assert "DMA-PRISMA-2026-v3" in html
        assert "Dossiê 4" in html
        assert "font-size:7.8pt" in html

        visivel = _texto_visivel(html).lower()
        for termo in proibidos:
            assert termo not in visivel, f"Termo técnico {termo!r} vazou no texto visível de {doc}"


def test_ordenacao_secoes_abertura_e_fecho() -> None:
    dados = _fixture_dados_d4()
    html = emissor_dossie4.html_documento("d4_02_enquadramento", para_web=True, dados=dados)

    idx_abertura = html.index("ABERTURA_ENQUADRAMENTO_MARCA")
    idx_tabela = html.index("Levantamento Documental — Cobertura Consolidada por Empresa")
    idx_fecho_cod = html.index("FECHO_POR_CODIGO_MARCA")
    idx_fecho_ord = html.index("FECHO_POR_ORDEM_MARCA")

    assert idx_abertura < idx_tabela < idx_fecho_cod < idx_fecho_ord


def test_conteudo_especifico_docs_00_05_06_09_10_11() -> None:
    dados = _fixture_dados_d4()

    # Doc 00: índice, quarentena com rótulos limpos e matriz P1–P10
    html00 = emissor_dossie4.html_documento("d4_00_indice", para_web=True, dados=dados)
    assert "Planilha de Memória de Cálculo (arquivo XLSX)" in html00
    assert "Classificação bancária" in html00
    assert "Premissas apuradas" in html00
    assert "<strong>P1</strong>" in html00
    assert ">3,5<" in html00

    # Doc 05: simulação A x B e quadro comparativo com 13 critérios
    html05 = emissor_dossie4.html_documento("d4_05_simulacao", para_web=True, dados=dados)
    assert '<section class="land">' in html05
    for criterio in CRITERIOS_QUADRO_COMPARATIVO:
        assert criterio in html05
    assert "Síntese numérica — Projeção anual" in html05

    # Doc 06: conferência contábil, conciliação e divergências sanitizadas
    html06 = emissor_dossie4.html_documento("d4_06_divergencias", para_web=True, dados=dados)
    assert "Meia Ponte sem lançamentos contábeis" in html06
    assert "Recebimentos × NF-e de saída" in html06

    # Doc 09: matriz de evidências
    html09 = emissor_dossie4.html_documento("d4_09_evidencias", para_web=True, dados=dados)
    assert "Matriz de Evidências Documentais Selecionadas" in html09
    assert "NF-e de saída (B2B)" in html09

    # Doc 10: partição de riscos, dúvidas, premissas e fontes
    html10 = emissor_dossie4.html_documento("d4_10_premissas", para_web=True, dados=dados)
    i_risco = html10.index("Situações de Risco")
    i_duv = html10.index("Dúvidas para Validação Coletiva")
    i_prem = html10.index("Premissas e Consultas Normativas")
    i_font = html10.index("Fontes Oficiais Consultadas")
    assert i_risco < i_duv < i_prem < i_font
    assert "exclusão retroativa" in html10[i_risco:i_duv]
    assert "serviços contábeis" in html10[i_duv:i_prem]
    assert "alíquota regular de 10%" in html10[i_prem:i_font]
    assert "lcp123.htm" in html10[i_font:]

    # Doc 11: diário de IA
    html11 = emissor_dossie4.html_documento("d4_11_ia", para_web=True, dados=dados)
    assert "Assistente IA Sintético" in html11
    assert "<strong>1</strong> registro(s) deste documento" in html11


def test_doc_invalido_e_ausencia_rt_empresa() -> None:
    with pytest.raises(KeyError):
        emissor_dossie4.html_documento("d4_99_inexistente", dados=_fixture_dados_d4())

    dados = _fixture_dados_d4()
    dados["empresa"] = {}
    dados["rt"] = {}
    dados["estabelecimentos"] = []
    dados.pop("base", None)
    html = emissor_dossie4.html_documento("d4_00_indice", para_web=True, dados=dados)
    assert "PRISMA JRNA (RT —, —)" in html
    assert "— — —/—" in html


def test_carregar_dados_dossie4_seleciona_caixa_ou_pg(monkeypatch: pytest.MonkeyPatch) -> None:
    chamadas: list[str] = []

    class _FakeCursor:
        def __init__(self) -> None:
            self._last_sql = ""

        def __enter__(self) -> _FakeCursor:
            return self

        def __exit__(self, *args: Any) -> None:
            return None

        def execute(self, sql: str, params: Any = None) -> None:
            self._last_sql = sql

        def fetchone(self) -> dict[str, Any] | None:
            if "FROM erp.empresa" in self._last_sql:
                return {"id": 2, "chave": "emp:rota_sul_d4", "nome_curto": "Rota Sul", "razao_social_pessoa": "Rota Sul Ltda."}
            return None

        def fetchall(self) -> list[dict[str, Any]]:
            return []

    class _FakeConn:
        def cursor(self) -> _FakeCursor:
            return _FakeCursor()

        def rollback(self) -> None:
            return None

        def close(self) -> None:
            return None

    monkeypatch.setattr(emissor_dossie4, "conectar_caixa", lambda: (chamadas.append("caixa") or _FakeConn()))
    monkeypatch.setattr(emissor_dossie4, "conectar_pg", lambda: (chamadas.append("pg") or _FakeConn()))
    monkeypatch.setattr(emissor_dossie4, "carregar_base", lambda conn: _base_minima())
    monkeypatch.setattr(
        emissor_dossie4.repo_d2,
        "obter_dados_escritorio_d1",
        lambda cur: {"rt_nome": "RT Caixa", "rt_crc": "CRC-DF 123"},
    )

    monkeypatch.delenv("D4_USAR_CAIXA", raising=False)
    d_pg = emissor_dossie4.carregar_dados_dossie4(usar_caixa=False)
    assert chamadas[-1] == "pg"
    assert d_pg["rt"]["nome"] == "RT Caixa"
    assert {"base", "diagnostico", "indicadores", "simulacao", "conciliacao", "conferencia", "evidencias"}.issubset(d_pg)

    emissor_dossie4.carregar_dados_dossie4(usar_caixa=True)
    assert chamadas[-1] == "caixa"

    monkeypatch.setenv("D4_USAR_CAIXA", "1")
    emissor_dossie4.carregar_dados_dossie4(usar_caixa=False)
    assert chamadas[-1] == "caixa"


def test_carimbar_paginacao_pdf_carimba_paginas_internas_sem_sujar_capa(tmp_path: Path) -> None:
    pdf_path = tmp_path / "teste.pdf"
    doc = pymupdf.open()
    p1 = doc.new_page()
    p1.insert_text((72, 100), "Capa do documento D4")
    p2 = doc.new_page()
    p2.insert_text((72, 100), "Corpo do documento na segunda página.")
    doc.save(pdf_path)
    doc.close()

    assert emissor_dossie4.carimbar_paginacao_pdf(pdf_path) is True
    with pymupdf.open(pdf_path) as conferido:
        assert "Página" not in conferido[0].get_text()
        assert "Página 2 de 2" in conferido[1].get_text()

    # Segunda execução é idempotente
    assert emissor_dossie4.carimbar_paginacao_pdf(pdf_path) is False


def test_situacao_caminho_compactar_e_emitir_pacote_mockado(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert emissor_dossie4.compactar_pacote(tmp_path) is None
    assert emissor_dossie4.caminho_arquivo("../segredo.txt", tmp_path) is None
    assert emissor_dossie4.caminho_arquivo("00_Indice_Geral_Dossie4.pdf", tmp_path) is None

    dados = emissor_dossie4._garantir_calculos(_fixture_dados_d4())
    monkeypatch.setattr(emissor_dossie4, "carregar_dados_dossie4", lambda usar_caixa=False: dados)

    class _FakePage:
        def goto(self, uri: str, wait_until: str = "networkidle") -> None:
            return None

        def evaluate(self, script: str) -> int:
            return 0

        def pdf(self, path: str, **kw: Any) -> None:
            pdf_doc = pymupdf.open()
            p1 = pdf_doc.new_page()
            p1.insert_text((72, 100), "Capa sintética D4")
            p2 = pdf_doc.new_page()
            p2.insert_text((72, 100), "Conteúdo sintético " * 30)
            pdf_doc.save(path)
            pdf_doc.close()

    class _FakeBrowser:
        def new_page(self) -> _FakePage:
            return _FakePage()

        def close(self) -> None:
            return None

    class _FakeChromium:
        def launch(self, channel: str = "msedge") -> _FakeBrowser:
            return _FakeBrowser()

    class _FakePW:
        chromium = _FakeChromium()

        def __enter__(self) -> _FakePW:
            return self

        def __exit__(self, *args: Any) -> None:
            return None

    import playwright.sync_api as pw_sync

    monkeypatch.setattr(pw_sync, "sync_playwright", lambda: _FakePW())

    res = emissor_dossie4.emitir_pacote(somente=["d4_00_indice", "xlsx"], destino=tmp_path, usar_caixa=True)
    assert res["diretorio"] == str(tmp_path)
    assert (tmp_path / emissor_dossie4.XLSX_NOME).exists()
    pdf00 = tmp_path / "00_Indice_Geral_Dossie4.pdf"
    assert pdf00.exists()

    with pymupdf.open(pdf00) as pdf_out:
        assert "Página" not in pdf_out[0].get_text()
        assert "Página 2 de 2" in pdf_out[1].get_text()

    man_path = tmp_path / emissor_dossie4.MANIFESTO
    assert man_path.exists()
    manifesto = json.loads(man_path.read_text(encoding="utf-8"))
    assert "00_Indice_Geral_Dossie4.pdf" in manifesto
    assert emissor_dossie4.XLSX_NOME in manifesto

    assert emissor_dossie4.caminho_arquivo("00_Indice_Geral_Dossie4.pdf", tmp_path) == pdf00
    sit = emissor_dossie4.situacao_pacote(tmp_path)
    assert len(sit) == 13
    item00 = next(x for x in sit if x["doc"] == "d4_00_indice")
    assert item00["existe"] is True
    assert item00["paginas"] == 2

    zp = emissor_dossie4.compactar_pacote(tmp_path)
    assert zp == tmp_path / "_Dossie4_Rota_Sul_Meia_Ponte.zip"
    assert zp is not None and zp.exists()
    with zipfile.ZipFile(zp) as z:
        assert set(z.namelist()) == {"00_Indice_Geral_Dossie4.pdf", emissor_dossie4.XLSX_NOME}
