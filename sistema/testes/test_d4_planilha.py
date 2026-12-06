"""Testes unitários da planilha D4_Memoria_Calculo.xlsx (T09) — fixture mínima em memória."""

from __future__ import annotations

import io
from pathlib import Path

import openpyxl
import pytest

from sistema.d4.indicadores import montar_indicadores
from sistema.d4.motor_reforma import (
    NOTA_PREMISSA_DIDATICA,
    PREMISSAS_ENUNCIADO,
    simular,
)
from sistema.d4.planilha_d4 import (
    CRITERIOS_QUADRO_COMPARATIVO,
    _avaliar_celula_wb,
    gerar_planilha,
    gravar_xlsx_bytes_d4,
    montar_workbook,
    validar_simulacao_a_b,
)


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


def test_gerar_planilha_abas_formatos_e_impressao(tmp_path: Path) -> None:
    base = _fixture_minima()
    saida = tmp_path / "D4_Memoria_Calculo.xlsx"
    caminho = gerar_planilha(base, saida)

    assert caminho == saida
    assert saida.exists()

    wb = openpyxl.load_workbook(saida, data_only=False)
    assert wb.sheetnames == [
        "Premissas",
        "Simulacao_A_B",
        "Quadro_Comparativo",
        "Parte_II",
        "Faturamento_Teto",
        "Conciliacao",
        "Conferencia_Contabil",
        "Evidencias",
        "Divergencias",
    ]

    # Impressão: paisagem e ajustar à largura em todas as abas
    for nome in wb.sheetnames:
        ws = wb[nome]
        assert ws.page_setup.orientation == "landscape", f"Aba {nome} não está em paisagem"
        assert ws.page_setup.fitToWidth == 1, f"Aba {nome} sem fitToWidth=1"
        assert ws.sheet_properties.pageSetUpPr.fitToPage is True, f"Aba {nome} sem fitToPage"

    # Aba Premissas: células azuis (IN), valores em reais (#,##0.00) e nota "premissa didática"
    ws_p = wb["Premissas"]
    c_rec_rs = ws_p["B6"]
    assert c_rec_rs.value == round(PREMISSAS_ENUNCIADO["rota_sul"]["receita_bruta"] / 100.0, 2)
    assert c_rec_rs.number_format == "#,##0.00"
    assert c_rec_rs.font.color.rgb.endswith("1D4ED8")
    assert ws_p["D6"].value == "=C6-B6"
    assert ws_p["H6"].value == "=G6-F6"

    textos_prem = [str(ws_p.cell(r, 3).value or "") for r in range(1, ws_p.max_row + 1)]
    assert any(NOTA_PREMISSA_DIDATICA in t for t in textos_prem)
    assert ws_p["B19"].value == pytest.approx(0.10)
    assert ws_p["B20"].value == pytest.approx(0.035)


def test_formulas_simulacao_a_b_texto_e_recalculo(tmp_path: Path) -> None:
    base = _fixture_minima()
    wb, meta = montar_workbook(base)
    ws = wb["Simulacao_A_B"]

    mapa_en = meta["mapa_simulacao"]["enunciado"]
    mapa_ap = meta["mapa_simulacao"]["apurado"]

    # Confere fórmulas por texto: referência a Premissas e Conjunto com =SUM
    f_das_en_rs = ws[mapa_en["mensal"]["rota_sul"]["modelo_a.ibs_cbs_no_das"]].value
    assert isinstance(f_das_en_rs, str)
    assert f_das_en_rs.startswith("=ROUND(Premissas!")
    assert "Premissas!$B$20" in f_das_en_rs

    f_deb_ap_mp = ws[mapa_ap["mensal"]["meia_ponte"]["modelo_b.debito"]].value
    assert isinstance(f_deb_ap_mp, str)
    assert f_deb_ap_mp.startswith("=ROUND(Premissas!")
    assert "Premissas!$B$19" in f_deb_ap_mp

    for mapa in (mapa_en, mapa_ap):
        for per in ("mensal", "anual"):
            for chave, coord in mapa[per]["conjunto"].items():
                val = ws[coord].value
                assert isinstance(val, str) and val.startswith("=")
                if chave != "comparacao.participacao_b2b":
                    assert val.startswith("=SUM("), f"Conjunto em {coord} deve usar =SUM, obtido {val}"
                    assert ws[coord].number_format == "#,##0.00"

    # Confere recálculo em Python contra motor_reforma.simular
    sim_en = simular(PREMISSAS_ENUNCIADO)
    cache: dict = {}
    coord_liq_conj = mapa_en["anual"]["conjunto"]["modelo_b.liquido"]
    val_recalc = _avaliar_celula_wb(wb, "Simulacao_A_B", coord_liq_conj, cache, set())
    assert int(val_recalc * 100) == sim_en["conjunto"]["anual"]["modelo_b"]["liquido"]

    # Grava em tmp_path e confirma integridade ao reabrir
    saida = tmp_path / "sim.xlsx"
    gerar_planilha(base, saida)
    wb2 = openpyxl.load_workbook(saida, data_only=False)
    assert wb2["Simulacao_A_B"][coord_liq_conj].value == ws[coord_liq_conj].value


def test_validacao_simulacao_a_b_falha_em_divergencia() -> None:
    base = _fixture_minima()
    ind = montar_indicadores(base)
    wb, meta = montar_workbook(base)

    # Altera fórmula de propósito para divergir do motor_reforma
    coord = meta["mapa_simulacao"]["enunciado"]["mensal"]["rota_sul"]["modelo_a.ibs_cbs_no_das"]
    wb["Simulacao_A_B"][coord].value = "=ROUND(Premissas!B6*Premissas!$B$19,2)"
    with pytest.raises(ValueError, match="Divergência"):
        validar_simulacao_a_b(wb, ind["premissas_apuradas"], meta["mapa_simulacao"])

    # Substitui por valor fixo (não fórmula): também deve falhar
    wb["Simulacao_A_B"][coord].value = 123.45
    with pytest.raises(ValueError, match="fórmula Excel"):
        validar_simulacao_a_b(wb, ind["premissas_apuradas"], meta["mapa_simulacao"])


def test_faturamento_teto_parte_ii_e_divergencias(tmp_path: Path) -> None:
    base = _fixture_minima()
    saida = tmp_path / "D4_Memoria_Calculo.xlsx"
    gerar_planilha(base, saida)
    wb = openpyxl.load_workbook(saida, data_only=False)

    # Faturamento_Teto: =SUM, projeção *12 e comparação com teto por fórmula
    ws_ft = wb["Faturamento_Teto"]
    formulas_ft = [
        str(cell.value)
        for row in ws_ft.iter_rows(min_row=6)
        for cell in row
        if isinstance(cell.value, str) and cell.value.startswith("=")
    ]
    assert any(f.startswith("=SUM(") for f in formulas_ft)
    assert any("*12" in f for f in formulas_ft)
    assert any("ULTRAPASSA" in f and f.startswith("=IF(") for f in formulas_ft)

    # Parte_II: seções por pergunta e fonte preenchida em cada linha de indicador
    ws_p2 = wb["Parte_II"]
    perguntas_vistas: set[str] = set()
    for r in range(6, ws_p2.max_row + 1):
        p = ws_p2.cell(r, 1).value
        indic = ws_p2.cell(r, 2).value
        if indic is not None:
            perguntas_vistas.add(str(p))
            fonte = ws_p2.cell(r, 6).value
            assert fonte and str(fonte).strip(), f"Linha {r} de Parte_II sem fonte"
    for esperada in ("[1]", "[2]", "[3]", "[4]", "[5][6]", "[7]", "[10][13][14]", "[15]", "[16]", "[17]"):
        assert esperada in perguntas_vistas

    # Divergencias: contém alertas do motor_reforma e divergências dos indicadores
    ws_div = wb["Divergencias"]
    origens = {ws_div.cell(r, 1).value for r in range(6, ws_div.max_row + 1)}
    assert "motor_reforma_enunciado" in origens
    assert "indicadores" in origens

    # Evidencias, Conciliacao e Conferencia_Contabil preenchidas
    assert wb["Evidencias"].max_row >= 6
    assert wb["Conciliacao"].max_row >= 12
    assert wb["Conferencia_Contabil"].max_row >= 12


def test_planilha_d4_nao_importa_planilhas_anteriores() -> None:
    import ast

    tree = ast.parse(Path("sistema/d4/planilha_d4.py").read_text(encoding="utf-8"))
    modulos = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modulos.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modulos.add(node.module)
    proibidos = ("planilha_dossie1", "planilha_dossie2", "planilha_dossie3", "sistema.web")
    for mod in modulos:
        assert not any(p in mod for p in proibidos), f"Import proibido detectado: {mod}"


def test_quadro_comparativo_criterios_formulas_e_bytes(tmp_path: Path) -> None:
    base = _fixture_minima()
    ind = montar_indicadores(base)
    sim_ap = simular(ind["premissas_apuradas"])

    conteudo = gravar_xlsx_bytes_d4(base)
    assert isinstance(conteudo, bytes)
    assert conteudo.startswith(b"PK")

    wb = openpyxl.load_workbook(io.BytesIO(conteudo), data_only=False)
    assert "Quadro_Comparativo" in wb.sheetnames
    ws = wb["Quadro_Comparativo"]

    # Paginação paisagem e ajuste de largura
    assert ws.page_setup.orientation == "landscape"
    assert ws.page_setup.fitToWidth == 1
    assert ws.sheet_properties.pageSetUpPr.fitToPage is True

    # Cabeçalho (linha 5), 13 critérios (linhas 6..18) e síntese (linha 19) = 15 linhas de tabela
    cab = [ws.cell(5, c).value for c in range(1, 5)]
    assert cab == [
        "Critério",
        "Modelo A — Simples integral",
        "Modelo B — Simples híbrido",
        "Referência numérica / fórmula",
    ]
    assert ws.max_row == 19

    criterios_esperados = [
        "Permanência no Simples Nacional",
        "Forma de recolhimento",
        "Crédito das aquisições das empresas",
        "Crédito dos clientes",
        "Impacto nas vendas B2B",
        "Impacto nas vendas B2C",
        "Impacto sobre preços e margens",
        "Complexidade operacional",
        "Necessidade de sistema",
        "Capital de giro",
        "Riscos",
        "Vantagens",
        "Desvantagens",
    ]
    assert list(CRITERIOS_QUADRO_COMPARATIVO) == criterios_esperados

    criterios_planilha = [ws.cell(r, 1).value for r in range(6, 19)]
    assert criterios_planilha == criterios_esperados
    for r in range(6, 19):
        assert str(ws.cell(r, 2).value or "").strip()
        assert str(ws.cell(r, 3).value or "").strip()
        assert str(ws.cell(r, 4).value or "").strip()

    # Fórmulas ligadas a Simulacao_A_B e recálculo coerente com motor_reforma
    formulas_qc = [
        str(ws.cell(r, c).value)
        for r in range(6, 20)
        for c in range(2, 5)
        if isinstance(ws.cell(r, c).value, str) and str(ws.cell(r, c).value).startswith("=")
    ]
    assert len(formulas_qc) >= 8
    assert all("Simulacao_A_B!" in f for f in formulas_qc)

    cache: dict = {}
    conj_m = sim_ap["conjunto"]["mensal"]
    conj_a = sim_ap["conjunto"]["anual"]

    assert int(_avaliar_celula_wb(wb, "Quadro_Comparativo", "D7", cache, set()) * 100) == conj_m["comparacao"]["diferenca_recolhimento"]
    assert int(_avaliar_celula_wb(wb, "Quadro_Comparativo", "D8", cache, set()) * 100) == conj_m["modelo_b"]["credito_aquisicoes"]
    assert int(_avaliar_celula_wb(wb, "Quadro_Comparativo", "D9", cache, set()) * 100) == conj_m["comparacao"]["ganho_credito_clientes"]
    assert int(_avaliar_celula_wb(wb, "Quadro_Comparativo", "D17", cache, set()) * 100) == conj_a["comparacao"]["ganho_credito_clientes"]
    assert int(_avaliar_celula_wb(wb, "Quadro_Comparativo", "B19", cache, set()) * 100) == conj_a["modelo_a"]["ibs_cbs_no_das"]
    assert int(_avaliar_celula_wb(wb, "Quadro_Comparativo", "C19", cache, set()) * 100) == conj_a["modelo_b"]["liquido"]
    assert int(_avaliar_celula_wb(wb, "Quadro_Comparativo", "D19", cache, set()) * 100) == conj_a["comparacao"]["diferenca_recolhimento"]

    # Compara bytes com arquivo gravado em disco
    arq = tmp_path / "d4.xlsx"
    gerar_planilha(base, arq)
    wb_arq = openpyxl.load_workbook(arq, data_only=False)
    assert wb_arq.sheetnames == wb.sheetnames
    assert [wb_arq["Quadro_Comparativo"].cell(r, 1).value for r in range(5, 20)] == [
        ws.cell(r, 1).value for r in range(5, 20)
    ]
