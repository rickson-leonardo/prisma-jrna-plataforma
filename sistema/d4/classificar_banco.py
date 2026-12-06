"""Classificador deterministico de movimentos bancarios do Dossie 4.

Funcoes puras sobre o dicionario produzido por ``sistema.d4.base.carregar()``.
Regras derivadas dos historicos reais das contas 1, 2 e 3 em ``lab_d4_caixa``
e dos criterios (ii) e (iii) da secao 4 do enunciado do D4.
"""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
import re
from typing import Any, Mapping, Sequence

META_OUTROS_PCT = Decimal("5")

# Lista ordenada de regras: (categoria, tipo_dc, padrao_regex, descricao).
# Avaliadas em ordem; a primeira que casar vence. tipo_dc=None aceita 'C' ou 'D'.
REGRAS: list[tuple[str, str | None, str, str]] = [
    (
        "transferencia_entre_contas",
        None,
        r"transfer[eê]ncia\s+(?:realizada|recebida|entre\s+contas|para\s+conta|da\s+conta)",
        "Transferencia entre contas bancarias da mesma empresa",
    ),
    (
        "venda_numerario",
        "C",
        r"dep[oó]sito\s+de\s+numer[aá]rio",
        "Deposito de numerario referente a vendas em loja/balcao",
    ),
    (
        "venda_cartao",
        "C",
        r"(?:receb[ií]vel|cr[eé]dito|liquida[cç][aã]o)\s+de\s+cart[aã]o",
        "Recebivel ou credito de vendas com cartao",
    ),
    (
        "aporte_socio",
        "C",
        r"(?:pix\s+recebido\s+de\s+pessoa\s+f[ií]sica|aporte\s+(?:de\s+)?s[oó]ci[oa])",
        "Aporte de socio ou pessoa fisica vinculada",
    ),
    (
        "emprestimo_ccb",
        None,
        r"(?:empr[eé]stimo|\bccb\b|c[eé]dula\s+de\s+cr[eé]dito\s+banc[aá]rio)",
        "Captacao ou amortizacao de emprestimo/CCB",
    ),
    (
        "recebimento_cliente",
        "C",
        r"(?:ted\s*/\s*pix\s+recebido|liquida[cç][aã]o\s+de\s+cobran[cç]a|boleto\s+recebido|"
        r"recebimento\s+de\s+cliente|pix\s+recebido\s*[-–—]|ted\s+recebid[oa])",
        "Recebimento de cliente via TED, PIX ou cobranca/boleto",
    ),
    (
        "cambio_importacao",
        "D",
        r"c[aâ]mbio\s+(?:contratado|importa[cç][aã]o|fornecedor)",
        "Contrato de cambio para pagamento de fornecedor estrangeiro",
    ),
    (
        "tributo_aduaneiro",
        "D",
        r"(?:siscomex|tributos?\s+(?:federais|aduaneir)|\bii\b.*imp|ipi\s+imp)",
        "Tributos aduaneiros federais e taxa Siscomex na importacao",
    ),
    (
        "afrmm",
        "D",
        r"\bafrmm\b",
        "Adicional ao Frete para Renovacao da Marinha Mercante (AFRMM)",
    ),
    (
        "icms_dare",
        "D",
        r"\bdare(?:[-–—][a-z]{2})?\b",
        "Pagamento de ICMS ou ICMS-ST estadual via DARE",
    ),
    (
        "icms_gnre",
        "D",
        r"\bgnre\b",
        "Pagamento de ICMS-ST ou DIFAL interestadual via GNRE",
    ),
    (
        "das",
        "D",
        r"\bdas\b|simples\s+nacional",
        "Documento de Arrecadacao do Simples Nacional (DAS)",
    ),
    (
        "ipi_darf",
        "D",
        r"\bdarf\b.*\bipi\b|\bipi\b.*\bdarf\b",
        "Pagamento mensal de IPI via DARF",
    ),
    (
        "tarifa_bancaria",
        "D",
        r"tarifa\s+(?:banc[aá]ria|de\s+servi[cç]os\s+banc[aá]rios|de\s+conta|de\s+manuten[cç][aã]o|pacote|ted|pix|boleto)",
        "Tarifa de pacote PJ e servicos bancarios",
    ),
    (
        "armazenagem_despacho",
        "D",
        r"(?:armazenagem|capatazia|despachante\s+aduaneiro|despacho\s+aduaneiro)",
        "Armazenagem, capatazia portuaria e despachante aduaneiro",
    ),
    (
        "frete",
        "D",
        r"\bfrete\b",
        "Frete rodoviario de importacao, transferencia ou vendas",
    ),
    (
        "aluguel",
        "D",
        r"\baluguel\b",
        "Aluguel comercial de matriz, filial ou galpao",
    ),
    (
        "energia",
        "D",
        r"\benergia\b",
        "Consumo de energia eletrica",
    ),
    (
        "telecom",
        "D",
        r"(?:telefone|internet|telecom)",
        "Telefonia e internet corporativa",
    ),
    (
        "agua",
        "D",
        r"\b[aá]gua\b",
        "Consumo de agua e condominio comercial",
    ),
    (
        "manutencao_material",
        "D",
        r"(?:manuten[cç][aã]o|material\s+de\s+escrit[oó]rio|expediente)",
        "Manutencao predial/equipamentos e material de escritorio",
    ),
    (
        "retirada_socio",
        "D",
        r"(?:pix\s+para\s+pessoa\s+f[ií]sica|saque\s*[-–—]\s*s[oó]cios|retirada\s+(?:de\s+)?s[oó]ci[oa])",
        "Retirada de socio (saque/dividendos ou PIX para pessoa fisica vinculada)",
    ),
    (
        "folha_prolabore",
        "D",
        r"(?:pr[oó]-?labore|folha\s+de\s+pagamento|sal[aá]rio)",
        "Folha de pagamento e pro-labore",
    ),
    (
        "compra_mercadoria",
        "D",
        r"compra\s+de\s+",
        "Compra nacional de mercadoria para revenda",
    ),
    (
        "honorarios_contabeis",
        "D",
        r"honor[aá]rios\s+cont[aá]beis",
        "Honorarios de servicos contabeis",
    ),
    (
        "servico_autonomo",
        "D",
        r"(?:carga\s+e\s+descarga|aut[oô]nomo)",
        "Servico de terceiro autonomo (carga e descarga)",
    ),
]

# Tratamento de credito IBS/CBS conforme criterios (ii) e (iii) da secao 4 do enunciado.
CREDITAVEL_POR_CATEGORIA: dict[str, str] = {
    "venda_numerario": "nao",
    "venda_cartao": "nao",
    "recebimento_cliente": "nao",
    "cambio_importacao": "sim",
    "compra_mercadoria": "sim",
    "tributo_aduaneiro": "nao",
    "afrmm": "nao",
    "icms_dare": "nao",
    "icms_gnre": "nao",
    "das": "nao",
    "ipi_darf": "nao",
    "tarifa_bancaria": "nao",
    "frete": "sim",
    "armazenagem_despacho": "sim",
    "aluguel": "verificar",
    "energia": "sim",
    "telecom": "sim",
    "agua": "sim",
    "manutencao_material": "verificar",
    "honorarios_contabeis": "verificar",
    "servico_autonomo": "verificar",
    "folha_prolabore": "nao",
    "aporte_socio": "nao",
    "retirada_socio": "nao",
    "transferencia_entre_contas": "nao",
    "emprestimo_ccb": "nao",
    "outros": "verificar",
}

_CATEGORIAS_COM_CONTRAPARTE = frozenset({"aporte_socio", "retirada_socio"})
_RE_SEPARADOR_CONTRAPARTE = re.compile(r"\s+[-–—]\s+")
_RE_SUFIXO_FICTICIO = re.compile(r"\s*\(fict[ií]ci[oa]\)\s*$", re.IGNORECASE)
_RE_CONTRAPARTE_GENERICA = re.compile(r"^s[oó]cios\b", re.IGNORECASE)


def _extrair_contraparte(historico: str) -> str | None:
    partes = _RE_SEPARADOR_CONTRAPARTE.split(historico.strip())
    if len(partes) < 2:
        return None
    candidato = _RE_SUFIXO_FICTICIO.sub("", partes[-1]).strip()
    if not candidato or _RE_CONTRAPARTE_GENERICA.match(candidato):
        return None
    return candidato


def _classificar_movimento(historico: str, tipo_dc: str) -> tuple[str, str | None]:
    for categoria, regra_dc, padrao, descricao in REGRAS:
        if regra_dc is not None and regra_dc != tipo_dc:
            continue
        if re.search(padrao, historico, re.IGNORECASE):
            return categoria, descricao
    return "outros", None


def classificar(base: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Classifica cada linha de ``base['movimento_bancario']`` segundo ``REGRAS``."""
    persistidas = {
        row["movimento_bancario_id"]: row
        for row in base.get("d4_classificacao_bancaria", [])
        if "movimento_bancario_id" in row
    }
    saida: list[dict[str, Any]] = []
    for mov in base.get("movimento_bancario", []):
        mov_id = mov.get("id")
        if mov_id in persistidas:
            salva = persistidas[mov_id]
            categoria = salva["categoria"]
            regra = salva.get("regra")
            creditavel = salva.get("creditavel_ibs_cbs") or CREDITAVEL_POR_CATEGORIA.get(
                categoria, "verificar"
            )
            contraparte = salva.get("contraparte")
            provisorio_ate = None
        else:
            historico = mov.get("historico") or ""
            tipo_dc = (mov.get("tipo_dc") or "").strip().upper()
            categoria, regra = _classificar_movimento(historico, tipo_dc)
            creditavel = CREDITAVEL_POR_CATEGORIA.get(categoria, "verificar")
            contraparte = (
                _extrair_contraparte(historico)
                if categoria in _CATEGORIAS_COM_CONTRAPARTE
                else None
            )
            provisorio_ate = "PB-T03-1"
        saida.append(
            {
                **mov,
                "categoria": categoria,
                "regra": regra,
                "creditavel_ibs_cbs": creditavel,
                "contraparte": contraparte,
                "provisorio_ate": provisorio_ate,
            }
        )
    return saida


def _mes_iso(data_movimento: Any) -> str:
    if data_movimento is None:
        return "sem_data"
    texto = str(data_movimento).strip()
    return texto[:7] if len(texto) >= 7 else "sem_data"


def resumo(classificados: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Agrega movimentos classificados por conta x mes x categoria (centavos) e lista nao classificados."""
    por_conta_mes_cat: dict[Any, dict[str, dict[str, int]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(int))
    )
    por_conta_cat: dict[Any, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    totais_conta: dict[Any, int] = defaultdict(int)
    qtd_conta: dict[Any, int] = defaultdict(int)
    nao_classificados: list[dict[str, Any]] = []

    for mov in classificados:
        conta_id = mov["conta_bancaria_id"]
        mes = _mes_iso(mov.get("data_movimento"))
        categoria = mov["categoria"]
        valor = int(mov["valor_centavos"])

        por_conta_mes_cat[conta_id][mes][categoria] += valor
        por_conta_cat[conta_id][categoria] += valor
        totais_conta[conta_id] += valor
        qtd_conta[conta_id] += 1
        if categoria == "outros":
            nao_classificados.append(dict(mov))

    por_conta_mes_categoria = {
        conta_id: {
            mes: dict(sorted(cats.items()))
            for mes, cats in sorted(meses.items())
        }
        for conta_id, meses in sorted(por_conta_mes_cat.items())
    }

    por_conta: dict[Any, dict[str, Any]] = {}
    for conta_id in sorted(totais_conta):
        total = totais_conta[conta_id]
        outros = por_conta_cat[conta_id].get("outros", 0)
        pct_outros = (
            (Decimal(outros) * Decimal("100")) / Decimal(total)
            if total > 0
            else Decimal("0")
        )
        por_conta[conta_id] = {
            "quantidade": qtd_conta[conta_id],
            "total_movimentado_centavos": total,
            "outros_centavos": outros,
            "pct_outros": pct_outros,
            "meta_outros_atingida": pct_outros < META_OUTROS_PCT,
            "por_categoria": dict(sorted(por_conta_cat[conta_id].items())),
        }

    return {
        "por_conta_mes_categoria": por_conta_mes_categoria,
        "por_conta": por_conta,
        "nao_classificados": nao_classificados,
        "meta_outros_pct": META_OUTROS_PCT,
        "todas_contas_na_meta": all(c["meta_outros_atingida"] for c in por_conta.values()),
    }
