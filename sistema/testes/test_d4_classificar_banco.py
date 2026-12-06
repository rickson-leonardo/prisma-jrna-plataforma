"""Testes unitarios em memoria para sistema.d4.classificar_banco (sem acesso a banco)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import re

import pytest

from sistema.d4.classificar_banco import (
    CREDITAVEL_POR_CATEGORIA,
    META_OUTROS_PCT,
    REGRAS,
    classificar,
    resumo,
)

CATEGORIAS_MINIMAS = {
    "venda_numerario",
    "venda_cartao",
    "recebimento_cliente",
    "cambio_importacao",
    "tributo_aduaneiro",
    "afrmm",
    "icms_dare",
    "icms_gnre",
    "das",
    "tarifa_bancaria",
    "frete",
    "armazenagem_despacho",
    "aluguel",
    "energia",
    "telecom",
    "agua",
    "manutencao_material",
    "folha_prolabore",
    "aporte_socio",
    "retirada_socio",
    "transferencia_entre_contas",
    "emprestimo_ccb",
    "outros",
}


def _mov(
    mov_id: int,
    conta_id: int,
    data: str | date,
    tipo_dc: str,
    valor_centavos: int,
    historico: str,
    doc_ref: str = "DOC001",
) -> dict:
    return {
        "id": mov_id,
        "conta_bancaria_id": conta_id,
        "data_movimento": data,
        "tipo_dc": tipo_dc,
        "valor_centavos": valor_centavos,
        "historico": historico,
        "doc_ref": doc_ref,
    }


def test_regras_estrutura_e_cobertura_minima() -> None:
    assert isinstance(REGRAS, list) and len(REGRAS) > 0
    categorias_regras = set()
    for regra in REGRAS:
        assert len(regra) == 4
        categoria, tipo_dc, padrao, descricao = regra
        assert isinstance(categoria, str) and categoria
        assert tipo_dc in ("C", "D", None)
        assert isinstance(padrao, str) and padrao
        assert isinstance(descricao, str) and descricao
        re.compile(padrao, re.IGNORECASE)
        categorias_regras.add(categoria)

    assert (CATEGORIAS_MINIMAS - {"outros"}).issubset(categorias_regras)
    for cat in categorias_regras | {"outros"}:
        assert CREDITAVEL_POR_CATEGORIA[cat] in {"sim", "nao", "verificar"}


@pytest.mark.parametrize(
    ("tipo_dc", "historico", "cat_esperada", "cred_esperado"),
    [
        ("C", "Depósito de numerário – loja exemplo", "venda_numerario", "nao"),
        ("C", "Recebível de cartão – administradora – parcela", "venda_cartao", "nao"),
        ("C", "TED/PIX recebido – Cliente Oficina Exemplo Ltda", "recebimento_cliente", "nao"),
        ("C", "Liquidação de cobrança – Cliente Boleto Ltda", "recebimento_cliente", "nao"),
        ("D", "Câmbio contratado – fornecedor estrangeiro (País X)", "cambio_importacao", "sim"),
        ("D", "Débito Siscomex – tributos federais e taxa – DI 26/0009999-0", "tributo_aduaneiro", "nao"),
        ("D", "DARF II e IPI importação – DI 26/0009999-0", "tributo_aduaneiro", "nao"),
        ("D", "AFRMM – Mercante – DI 26/0009999-0", "afrmm", "nao"),
        ("D", "DARE-SC – antecipação ICMS importação", "icms_dare", "nao"),
        ("D", "DARE-GO – ICMS-ST operações internas – PA 02/2026", "icms_dare", "nao"),
        ("D", "GNRE – ICMS-ST – MG – NF 9001", "icms_gnre", "nao"),
        ("D", "GNRE – ICMS DIFAL – DF – NF 9002", "icms_gnre", "nao"),
        ("D", "Débito – DAS março (Simples Nacional)", "das", "nao"),
        ("D", "DARF – IPI – PA 02/2026", "ipi_darf", "nao"),
        ("D", "Tarifa bancária – pacote PJ e serviços", "tarifa_bancaria", "nao"),
        ("D", "Tarifa de serviços bancários e administração", "tarifa_bancaria", "nao"),
        ("D", "Débito – Frete de vendas (GO/DF/MG/ES)", "frete", "sim"),
        ("D", "Frete rodoviário Santos/SP -> Goiânia/GO", "frete", "sim"),
        ("D", "Armazenagem e capatazia – terminal alfandegado", "armazenagem_despacho", "sim"),
        ("D", "Débito – Despesas com despachante aduaneiro", "armazenagem_despacho", "sim"),
        ("D", "Débito – Aluguel comercial (galpão exemplo)", "aluguel", "verificar"),
        ("D", "Débito – Energia elétrica - Concessionária", "energia", "sim"),
        ("D", "Débito – Telefone e Internet corporativa", "telecom", "sim"),
        ("D", "Débito – Água e condomínio comercial", "agua", "sim"),
        ("D", "Débito – Manutenção preventiva de ar-condicionado", "manutencao_material", "verificar"),
        ("D", "Débito – Material de escritório e expediente", "manutencao_material", "verificar"),
        ("D", "PIX – pró-labore sócia administradora", "folha_prolabore", "nao"),
        ("D", "Folha de pagamento mensal", "folha_prolabore", "nao"),
        ("C", "PIX recebido de pessoa física – Fulano Teste (fictício)", "aporte_socio", "nao"),
        ("D", "PIX para pessoa física – Ciclana Teste (fictícia)", "retirada_socio", "nao"),
        ("D", "Saque – sócios (Retirada de Pró-labore/Dividendos)", "retirada_socio", "nao"),
        ("D", "Transferência realizada para conta filial (Teste-SC)", "transferencia_entre_contas", "nao"),
        ("C", "Transferência recebida da conta matriz", "transferencia_entre_contas", "nao"),
        ("D", "Transferência recebida da conta matriz", "transferencia_entre_contas", "nao"),
        ("C", "Empréstimo captado", "emprestimo_ccb", "nao"),
        ("D", "Amortização CCB contrato 001", "emprestimo_ccb", "nao"),
        ("D", "PIX – compra de capacetes – Fornecedor Nacional Ltda", "compra_mercadoria", "sim"),
        ("D", "PIX – honorários contábeis – Escritório Exemplo Ltda", "honorarios_contabeis", "verificar"),
        ("D", "PIX – carga e descarga (autônomo) – Prestador Teste (fictício)", "servico_autonomo", "verificar"),
        ("D", "Lançamento avulso não identificado XYZ", "outros", "verificar"),
    ],
)
def test_classificar_todas_categorias(
    tipo_dc: str,
    historico: str,
    cat_esperada: str,
    cred_esperado: str,
) -> None:
    base = {"movimento_bancario": [_mov(1, 1, "2026-02-10", tipo_dc, 10000, historico)]}
    resultado = classificar(base)
    assert len(resultado) == 1
    item = resultado[0]
    assert item["categoria"] == cat_esperada
    assert item["creditavel_ibs_cbs"] == cred_esperado
    if cat_esperada == "outros":
        assert item["regra"] is None
    else:
        assert isinstance(item["regra"], str) and item["regra"]


def test_precedencia_tipo_dc_e_contraparte_socios() -> None:
    movs = [
        _mov(1, 3, "2026-01-09", "C", 50000, "PIX recebido de pessoa física – João Fictício (fictício)"),
        _mov(2, 3, "2026-01-10", "D", 20000, "PIX para pessoa física – Maria Fictícia (fictícia)"),
        _mov(3, 1, "2026-01-14", "D", 30000, "Saque – sócios (Retirada de Pró-labore/Dividendos)"),
        _mov(4, 3, "2026-01-15", "C", 15000, "TED/PIX recebido – Cliente PF Exemplo (fictício)"),
        # Mesmo texto de deposito de numerario, mas com D nao deve casar venda_numerario
        _mov(5, 1, "2026-01-16", "D", 5000, "Depósito de numerário – estorno"),
    ]
    orig_snapshot = [dict(m) for m in movs]
    resultado = classificar({"movimento_bancario": movs})

    assert movs == orig_snapshot  # funcao pura: nao altera entrada
    assert resultado[0]["categoria"] == "aporte_socio"
    assert resultado[0]["contraparte"] == "João Fictício"
    assert resultado[1]["categoria"] == "retirada_socio"
    assert resultado[1]["contraparte"] == "Maria Fictícia"
    assert resultado[2]["categoria"] == "retirada_socio"
    assert resultado[2]["contraparte"] is None
    assert resultado[3]["categoria"] == "recebimento_cliente"
    assert resultado[3]["contraparte"] is None
    assert resultado[4]["categoria"] == "outros"
    assert resultado[4]["regra"] is None


def test_classificacao_persistida_pb_t03_1_e_fallback() -> None:
    base = {
        "movimento_bancario": [
            _mov(10, 1, "2026-03-01", "D", 10000, "Texto ambiguo qualquer"),
            _mov(11, 1, "2026-03-02", "D", 20000, "Débito – Aluguel comercial"),
        ],
        "d4_classificacao_bancaria": [
            {
                "movimento_bancario_id": 10,
                "categoria": "frete",
                "regra": "homologado_rt",
                "creditavel_ibs_cbs": "sim",
                "contraparte": None,
            }
        ],
    }
    resultado = classificar(base)
    assert resultado[0]["categoria"] == "frete"
    assert resultado[0]["regra"] == "homologado_rt"
    assert resultado[0]["creditavel_ibs_cbs"] == "sim"
    assert resultado[0]["provisorio_ate"] is None
    assert resultado[1]["categoria"] == "aluguel"
    assert resultado[1]["provisorio_ate"] == "PB-T03-1"


def test_resumo_por_conta_mes_categoria_e_meta_outros() -> None:
    movs = [
        _mov(1, 1, "2026-01-05", "C", 100000, "Depósito de numerário – loja"),
        _mov(2, 1, "2026-01-12", "C", 50000, "Depósito de numerário – loja"),
        _mov(3, 1, date(2026, 2, 10), "D", 4000, "Evento desconhecido A"),
        _mov(4, 2, "2026-01-15", "D", 90000, "Débito – Aluguel comercial"),
        _mov(5, 2, "2026-01-20", "D", 10000, "Evento desconhecido B"),
    ]
    cls = classificar({"movimento_bancario": movs})
    res = resumo(cls)

    assert res["meta_outros_pct"] == META_OUTROS_PCT
    assert res["por_conta_mes_categoria"] == {
        1: {
            "2026-01": {"venda_numerario": 150000},
            "2026-02": {"outros": 4000},
        },
        2: {
            "2026-01": {"aluguel": 90000, "outros": 10000},
        },
    }
    assert res["por_conta"][1]["total_movimentado_centavos"] == 154000
    assert res["por_conta"][1]["outros_centavos"] == 4000
    assert isinstance(res["por_conta"][1]["pct_outros"], Decimal)
    assert res["por_conta"][1]["meta_outros_atingida"] is True  # 2.597% < 5%

    assert res["por_conta"][2]["total_movimentado_centavos"] == 100000
    assert res["por_conta"][2]["outros_centavos"] == 10000
    assert res["por_conta"][2]["pct_outros"] == Decimal("10")
    assert res["por_conta"][2]["meta_outros_atingida"] is False

    assert res["todas_contas_na_meta"] is False
    assert [m["id"] for m in res["nao_classificados"]] == [3, 5]


def test_resumo_vazio_e_historico_nulo() -> None:
    cls = classificar({"movimento_bancario": [_mov(1, 1, None, "D", 0, None)]})  # type: ignore[arg-type]
    assert cls[0]["categoria"] == "outros"
    res_zero = resumo(cls)
    assert res_zero["por_conta"][1]["pct_outros"] == Decimal("0")
    assert res_zero["por_conta"][1]["meta_outros_atingida"] is True
    assert res_zero["por_conta_mes_categoria"][1]["sem_data"]["outros"] == 0

    res_vazio = resumo([])
    assert res_vazio["por_conta"] == {}
    assert res_vazio["nao_classificados"] == []
    assert res_vazio["todas_contas_na_meta"] is True
