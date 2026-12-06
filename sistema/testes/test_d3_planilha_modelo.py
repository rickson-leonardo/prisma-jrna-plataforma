"""Abas no formato do modelo do professor: Estrutura_Tributaria e Simulacao_Produto (sem banco)."""

from __future__ import annotations

import datetime

from sistema.web import planilha_dossie3

PARAMS = [
    {"categoria": "icms", "codigo": "ALIQ_INTERNA:GO", "aliquota_micro": 190000},
    {"categoria": "icms", "codigo": "GO_IMPORTACAO", "aliquota_micro": 190000},
    {"categoria": "icms_st_mva", "codigo": "MVA:4011.40.00", "aliquota_micro": 600000},
    {"categoria": "ii", "codigo": "4011.40.00", "aliquota_micro": 144000},
    {"categoria": "ipi", "codigo": "4011.40.00", "aliquota_micro": 150000},
    {"categoria": "pis_cofins_imp", "codigo": "PIS:4011.40.00", "aliquota_micro": 26800},
    {"categoria": "pis_cofins_imp", "codigo": "COFINS:4011.40.00", "aliquota_micro": 123500},
]

SIMULACAO = {
    "codigo": "PN-9018",
    "entrada": {"numero_di": "26/0001505-3", "data_registro": datetime.date(2026, 2, 13),
                "quantidade_micro": 1_072_000_000, "valor_total_centavos": 6_575_542,
                "va_di_centavos": 26_392_927, "despesas_di_centavos": 1_020_014},
    "venda": {"numero": "3.206 / 1", "data_emissao": datetime.date(2026, 2, 19), "quantidade_micro": 52_000_000,
              "valor_total_centavos": 956_800, "ipi_centavos": 143_520, "st_centavos": 94_168},
}


def _wb(simulacao=SIMULACAO):
    vendas = {"competencias": [{"competencia": "02/2026", "receita_centavos": 26_258_400, "rbt12_centavos": 92_208_500,
                                "das_declarado_centavos": 2_168_912, "receita_importados_centavos": 26_258_400}]}
    return planilha_dossie3._montar_workbook_d3(
        {"parametros_fiscais": PARAMS, "importacao": {}, "nfse": {}, "vendas": vendas, "simulacao": simulacao}
    )


def _celulas(ws):
    return {c.coordinate: c.value for row in ws.iter_rows() for c in row if c.value is not None}


def test_estrutura_tributaria_liga_aliquotas_aos_parametros() -> None:
    wb = _wb()
    ws = wb["Estrutura_Tributaria"]
    linhas = {row[0].value: row for row in ws.iter_rows() if row[0].value}
    assert linhas["Imposto de Importação (II)"][3].value == "=Parametros_Fiscais!D9"
    assert linhas["ICMS-importação"][3].value == "=Parametros_Fiscais!D7"
    assert linhas["ICMS-ST (substituto: o importador)"][3].value == "=Parametros_Fiscais!D8"
    assert linhas["PIS e Cofins"][3].value == "No DAS"
    assert "Lei 10.865/2004" in linhas["Cofins-Importação"][4].value


def test_simulacao_produto_formulas_de_uma_unidade() -> None:
    wb = _wb()
    cel = _celulas(wb["Simulacao_Produto"])
    rot = {v: k for k, v in cel.items() if k.startswith("A") and isinstance(v, str)}
    lin = lambda txt: int(rot[txt][1:])  # noqa: E731

    q, va = lin("Quantidade do item na DI (un.)"), lin("Valor aduaneiro do item (R$)")
    assert cel[f"B{q}"] == 1072 and cel[f"B{va}"] == 65755.42
    vau = lin("Valor aduaneiro unitário (R$)")
    assert cel[f"B{vau}"] == f"=ROUND(B{va}/B{q},2)"
    ii, ipi = lin("Imposto de Importação (II)"), lin("IPI")
    assert cel[f"B{ipi}"] == f"=B{vau}+D{ii}"
    icms = lin("ICMS-importação (por dentro, com as despesas aduaneiras)")
    assert cel[f"B{icms}"].startswith(f"=ROUND((B{vau}+SUM(D{ii}:D{icms - 1})")
    assert cel[f"C{icms}"] == "=Parametros_Fiscais!D7"

    bc = lin("Base da ST = (preço + IPI) × (1 + MVA original)")
    assert cel[f"C{bc}"] == "=Parametros_Fiscais!D8"
    das = lin("DAS da venda — Anexo II de 02/2026 (inclui IPI, PIS, Cofins e ICMS próprio)")
    assert cel[f"C{das}"].startswith("=Vendas_Simples!N")
    assert "Margem bruta por unidade" in rot


def test_simulacao_sem_dados_nao_cria_aba() -> None:
    assert "Simulacao_Produto" not in _wb({}).sheetnames
