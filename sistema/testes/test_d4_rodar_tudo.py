"""Testes unitários de sistema.d4.rodar_tudo com fixture mínima em memória e tmp_path."""

from __future__ import annotations

import json
from pathlib import Path

import openpyxl

from sistema.d4.rodar_tudo import ARQUIVOS_SAIDA, gerar_saidas, rodar_tudo


def _fixture_minima() -> dict:
    return {
        "empresa": [
            {"id": 2, "chave": "emp:rota_sul_d4", "nome_curto": "Rota Sul", "pessoa_id": 20},
            {"id": 3, "chave": "emp:meia_ponte", "nome_curto": "Meia Ponte", "pessoa_id": 30},
        ],
        "estabelecimento": [
            {"id": 3, "empresa_id": 2, "tipo": "matriz", "uf": "SC"},
            {"id": 4, "empresa_id": 2, "tipo": "filial", "uf": "SC"},
            {"id": 5, "empresa_id": 3, "tipo": "matriz", "uf": "GO"},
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
            {"id": 20, "nome_canonico": "Rota Sul Importadora", "tipo_pessoa": "PJ"},
            {"id": 30, "nome_canonico": "Meia Ponte Pneus", "tipo_pessoa": "PJ"},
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


def test_gerar_saidas_cria_todos_arquivos_e_secoes_relatorio(tmp_path: Path) -> None:
    saidas = gerar_saidas(_fixture_minima(), tmp_path)

    assert set(saidas.keys()) == set(ARQUIVOS_SAIDA)
    for nome in ARQUIVOS_SAIDA:
        caminho = tmp_path / nome
        assert caminho.exists(), f"Arquivo ausente: {nome}"
        assert caminho.stat().st_size > 0, f"Arquivo vazio: {nome}"

    ind = json.loads((tmp_path / "01_indicadores.json").read_text(encoding="utf-8"))
    sim = json.loads((tmp_path / "02_simulacao.json").read_text(encoding="utf-8"))
    conc = json.loads((tmp_path / "03_conciliacao.json").read_text(encoding="utf-8"))
    conf = json.loads((tmp_path / "04_conferencia_contabil.json").read_text(encoding="utf-8"))
    evid = json.loads((tmp_path / "05_evidencias.json").read_text(encoding="utf-8"))

    assert "faturamento" in ind and "premissas_apuradas" in ind
    assert "enunciado" in sim and "apurado" in sim and "diferencas" in sim
    assert "sinais_carta_socios" in conc and "divergencias" in conc
    assert "achados" in conf
    assert "selecionadas" in evid and "resumo" in evid

    wb = openpyxl.load_workbook(tmp_path / "D4_Memoria_Calculo.xlsx", data_only=False)
    assert "Simulacao_A_B" in wb.sheetnames
    assert "Premissas" in wb.sheetnames

    rel = (tmp_path / "RELATORIO_TECNICO.md").read_text(encoding="utf-8")
    for secao in (
        "## 1. Resumo dos números principais",
        "## 2. Perguntas da Parte II respondíveis por número",
        '## 3. Tabela "premissa do enunciado × apurado"',
        "## 4. Simulação Modelo A (Simples integral) × Modelo B (Simples híbrido)",
        "## 5. Teto do Simples Nacional: isolado, conjunto e comparação com a carta",
        "## 6. Divergências identificadas (com evidência)",
        "## 7. Sinais de grupo econômico (fatos observados, sem conclusão jurídica)",
        "## 8. Lacunas: o que não foi localizado",
        "## 9. Perguntas para Claude",
    ):
        assert secao in rel

    for num in (1, 2, 3, 4, 5, 6, 7, 10, 13, 14, 15, 16, 17, 18, 20):
        assert f"### Pergunta {num} —" in rel

    # Números vêm do JSON da fixture: R$ 17.000,00 (RS contab.) + R$ 21.000,00 (MP NF-e) = R$ 38.000,00
    assert "R$ 38.000,00" in rel
    assert "R$ 17.000,00" in rel
    assert "R$ 21.000,00" in rel


def test_gerar_saidas_deterministico_e_rodar_tudo_sem_banco(tmp_path: Path, monkeypatch) -> None:
    fixture = _fixture_minima()
    dir_a = tmp_path / "exec_a"
    dir_b = tmp_path / "exec_b"

    gerar_saidas(fixture, dir_a)
    monkeypatch.setattr("sistema.d4.rodar_tudo.carregar", lambda _d4_dir=None: fixture)
    rodar_tudo(saida_dir=dir_b)

    for nome in (
        "00_diagnostico.md",
        "01_indicadores.json",
        "02_simulacao.json",
        "03_conciliacao.json",
        "04_conferencia_contabil.json",
        "05_evidencias.json",
        "RELATORIO_TECNICO.md",
    ):
        assert (dir_a / nome).read_text(encoding="utf-8") == (dir_b / nome).read_text(encoding="utf-8")
