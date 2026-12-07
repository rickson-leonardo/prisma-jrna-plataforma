"""Emissao dos 12 documentos + planilha aberta do Dossie 4 (Rota Sul e Meia Ponte) no padrao DMA-PRISMA-2026-v3."""

from __future__ import annotations

import json
import os
import re
import zipfile
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Mapping

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from sistema.config import PLATAFORMA_DIR
from sistema.d4.base import carregar_base
from sistema.d4.conciliacao import montar_conciliacao
from sistema.d4.conferencia_contabil import montar_conferencia
from sistema.d4.conexao import conectar_caixa
from sistema.d4.diagnostico import ROTULOS_FONTES, montar_diagnostico
from sistema.d4.evidencias import montar_matriz_completa
from sistema.d4.indicadores import montar_indicadores
from sistema.d4.motor_reforma import (
    NOTA_PREMISSA_DIDATICA,
    OBSERVACAO_MODELO_A,
    PREMISSAS_ENUNCIADO,
    ROTULO_PROJECAO_ANUAL,
    simular_cenarios,
)
from sistema.d4.planilha_d4 import (
    ROTULOS_PREMISSAS,
    XLSX_D4_NOME,
    gravar_xlsx_bytes_d4,
)
from sistema.pg.db import conectar_pg
from sistema.web import repo_d2, rotulos, texto
from sistema.web.emissor_dossie1 import BRAND_DIR, CSS, JS_ORIENTACAO, WEB_DIR, verificar_pdf
from sistema.web.emissor_dossie2 import _fmt_data
from sistema.web.fontes_pdf import garantir_fontes_estaticas

EXPORT_D4_DIR = PLATAFORMA_DIR / "exportacoes" / "dossie4"
XLSX_NOME = XLSX_D4_NOME
MANIFESTO = "_manifesto.json"
ZIP_NOME = "_Dossie4_Rota_Sul_Meia_Ponte.zip"

DOCUMENTOS: dict[str, dict[str, Any]] = {
    "d4_00_indice": {
        "arquivo": "00_Indice_Geral_Dossie4.pdf",
        "nn": "00",
        "curto": "Índice Geral do Dossiê 4",
        "titulo": "Índice geral e apresentação da consulta — Dossiê 4 (Rota Sul e Meia Ponte)",
        "itens": "Item 1",
        "just": False,
        "dossie_label": "Dossiê 4",
    },
    "d4_01_normas": {
        "arquivo": "01_Fundamentacao_Normativa_Parte_I.pdf",
        "nn": "01",
        "curto": "Fundamentação normativa (Parte I)",
        "titulo": "Fundamentação normativa: Simples Nacional e Reforma Tributária (Parte I)",
        "itens": "Itens 2 e 17 · Parte I (1–13)",
        "just": False,
        "dossie_label": "Dossiê 4",
    },
    "d4_02_enquadramento": {
        "arquivo": "02_Levantamento_Enquadramento_Simples.pdf",
        "nn": "02",
        "curto": "Levantamento e enquadramento",
        "titulo": "Levantamento documental e enquadramento no Simples Nacional",
        "itens": "Itens 3 e 4 · Parte II (1–3)",
        "just": False,
        "dossie_label": "Dossiê 4",
    },
    "d4_03_clientes": {
        "arquivo": "03_Perfil_Clientes_Vendas.pdf",
        "nn": "03",
        "curto": "Perfil de clientes e vendas",
        "titulo": "Perfil de clientes e de vendas (B2B, B2C, internas e interestaduais)",
        "itens": "Item 5 · Parte II (4–9)",
        "just": False,
        "dossie_label": "Dossiê 4",
    },
    "d4_04_aquisicoes": {
        "arquivo": "04_Fornecedores_Compras_Importacoes.pdf",
        "nn": "04",
        "curto": "Fornecedores, compras e importações",
        "titulo": "Fornecedores, compras nacionais, importações e despesas creditáveis",
        "itens": "Itens 6 e 7 · Parte II (10–17)",
        "just": False,
        "dossie_label": "Dossiê 4",
    },
    "d4_05_simulacao": {
        "arquivo": "05_Simulacao_Integral_Hibrido.pdf",
        "nn": "05",
        "curto": "Simulação integral × híbrido",
        "titulo": "Simulação: Simples integral × Simples híbrido e quadro comparativo",
        "itens": "Itens 8 a 11 · Seções 5 e 9",
        "just": False,
        "dossie_label": "Dossiê 4",
    },
    "d4_06_divergencias": {
        "arquivo": "06_Divergencias_Lacunas_Documentos.pdf",
        "nn": "06",
        "curto": "Divergências, lacunas e documentos",
        "titulo": "Divergências, lacunas documentais e documentos adicionais solicitados",
        "itens": "Itens 12 a 14 · Parte II (18–21)",
        "just": False,
        "dossie_label": "Dossiê 4",
    },
    "d4_07_recomendacao": {
        "arquivo": "07_Recomendacao_Providencias_2027.pdf",
        "nn": "07",
        "curto": "Recomendação e providências 2027",
        "titulo": "Recomendação preliminar e providências para a transição de 2027",
        "itens": "Itens 15 e 16 · Seção 11",
        "just": False,
        "dossie_label": "Dossiê 4",
    },
    "d4_08_parecer_carta": {
        "arquivo": "08_Parecer_Carta_Socios_Etica.pdf",
        "nn": "08",
        "curto": "Parecer sobre a carta dos sócios",
        "titulo": "Parecer sobre a carta dos sócios: grupo econômico, receita declarada e ética",
        "itens": "Complementar (Carta dos sócios)",
        "just": False,
        "dossie_label": "Dossiê 4",
    },
    "d4_09_evidencias": {
        "arquivo": "09_Matriz_Evidencias_Documentais.pdf",
        "nn": "09",
        "curto": "Matriz de evidências documentais",
        "titulo": "Matriz de evidências documentais — Dossiê 4",
        "itens": "Item 18 · Seção 8",
        "just": False,
        "dossie_label": "Dossiê 4",
    },
    "d4_10_premissas": {
        "arquivo": "10_Premissas_Riscos_Fontes.pdf",
        "nn": "10",
        "curto": "Premissas, riscos e fontes",
        "titulo": "Premissas, riscos, dúvidas para validação e fontes oficiais",
        "itens": "Item 17",
        "just": False,
        "dossie_label": "Dossiê 4",
    },
    "d4_11_ia": {
        "arquivo": "11_Declaracao_Uso_IA.pdf",
        "nn": "11",
        "curto": "Declaração de uso de IA",
        "titulo": "Declaração de uso de inteligência artificial — Dossiê 4",
        "itens": "Plano de Ensino",
        "just": False,
        "dossie_label": "Dossiê 4",
    },
}

_ROTULOS_D4: dict[str, dict[str, str]] = {
    "modulo": {
        "d4_classificacao_bancaria": "Classificação bancária",
        "d4_premissas_apuradas": "Premissas apuradas",
        "d4_evidencia_documental": "Evidências documentais",
        "d4_documentos": "Textos dos documentos",
        "diario_ia": "Diário de uso de IA",
        "consultas_normativas": "Consultas normativas",
        "conformidade_criterios": "Critérios de conformidade",
    },
    "empresa": {
        "rota_sul": "Rota Sul",
        "meia_ponte": "Meia Ponte",
        "conjunto": "Conjunto",
        "2": "Rota Sul",
        "3": "Meia Ponte",
    },
    "categoria_evidencia": {
        "nfe_saida_b2b": "NF-e de saída (B2B)",
        "nfe_saida_pf": "NF-e de saída (PF / B2C)",
        "nfe_importacao": "NF-e de importação",
        "nfe_compra_nacional": "NF-e de compra nacional",
        "cte": "CT-e (frete)",
        "cambio": "Contrato de câmbio",
        "guia_icms": "Guia de ICMS",
        "das_pgdas": "PGDAS-D / DAS",
        "extrato": "Extrato bancário",
        "fatura_utilidade": "Fatura de utilidade",
        "aluguel": "Recibo de aluguel",
        "balancete": "Balancete contábil",
    },
    "severidade": {
        "critico": "Crítico",
        "atencao": "Atenção",
        "alerta": "Atenção",
        "info": "Conforme / Nota",
    },
    "indicador_evidencia": {
        "faturamento": "Faturamento",
        "teto_simples": "Teto do Simples",
        "matriz_filial_rota_sul": "Matriz × Filial",
        "interna_interestadual": "Internas × Interestaduais",
        "b2b_b2c": "Perfil B2B × B2C",
        "clientes": "Concentração de clientes",
        "aquisicoes": "Aquisições e importações",
        "despesas_creditaveis": "Despesas creditáveis",
        "transferencias_matriz_filial": "Transferências Matriz ↔ Filial",
        "estoque": "Estoques",
        "premissas_apuradas": "Premissas apuradas",
    },
}

_SUBST_EDITORIAL: tuple[tuple[str, str], ...] = (
    (r"\berp\.d4_premissas_apuradas\b", "premissas apuradas"),
    (r"\berp\.d4_classificacao_bancaria\b", "classificação bancária"),
    (r"\berp\.d4_evidencia_documental\b", "evidências documentais"),
    (r"\berp\.documento_fiscal_item\b", "itens das notas fiscais"),
    (r"\berp\.documento_fiscal\b", "documentos fiscais"),
    (r"\berp\.movimento_bancario\b", "extratos bancários"),
    (r"\berp\.estoque_movimento\b", "movimentação de estoques"),
    (r"\berp\.conta_contabil\b", "plano de contas"),
    (r"\berp\.apuracao\b", "apurações PGDAS-D"),
    (r"\berp\.saldo\b", "saldos contábeis"),
    (r"\berp\.cambio\b", "contratos de câmbio"),
    (r"\berp\.guia\b", "guias fiscais"),
    (r"\berp\.pessoa\b", "cadastro de contrapartes"),
    (r"\bacervo\.ext_balancete_linha\b", "balancetes extraídos"),
    (r"\bacervo\.ext_estoque_linha\b", "ficha de estoque extraída"),
    (r"\bext_balancete_linha\b", "balancetes extraídos"),
    (r"\bext_estoque_linha\b", "ficha de estoque extraída"),
    (r"\bconta_contabil\b", "plano de contas"),
    (r"\bmovimento_bancario\b", "extratos bancários"),
    (r"\bPREMISSAS_ENUNCIADO\b", "Premissas do enunciado"),
    (r"\bpremissas_apuradas\b", "Premissas apuradas"),
    (r"\bd4_premissas_apuradas\b", "premissas apuradas"),
    (r"\bd4_classificacao_bancaria\b", "classificação bancária"),
    (r"\bd4_evidencia_documental\b", "evidências documentais"),
    (r"\bd4_documentos\b", "textos dos documentos"),
    (r"\bmotor_reforma\b", "simulação tributária"),
    (r"\bmotor_d4\b", "apuração automatizada"),
    (r"\bpostgresql\b", "base contábil"),
    (r"\bpostgres\b", "base contábil"),
    (r"\bsqlite\b", "base local"),
    (r"\berp\.", ""),
    (r"\bd4_", ""),
    (r"\bmotor_", ""),
)

_env: Environment | None = None

# Só o D4: o CSS comum (emissor_dossie1.CSS) fica intacto para D1, D2 e D3.
# Letra mínima de 7,8 pt em todo o corpo, notas, fontes, badges e URLs.
CSS_D4 = """
.texto-d4 p,.texto-d4 li{text-align:justify;hyphens:auto}
.texto-d4 table{break-inside:auto}
td small,.fonte,.legenda,.mono.url,.url,.badge,.xl td,.xl th{font-size:7.8pt}
td small{color:#374151}
"""


def _limpar_jargao(valor: Any) -> str:
    """Remove termos tecnicos de banco/motor de textos visiveis dos Docs 00-11."""
    if valor is None:
        return "—"
    s = str(valor)
    for padrao, troca in _SUBST_EDITORIAL:
        s = re.sub(padrao, troca, s, flags=re.IGNORECASE)
    return s.strip() or "—"


def _rotulo_d4(valor: Any, grupo: str = "status") -> str:
    if valor is None:
        return "—"
    chave = str(valor)
    mapa = _ROTULOS_D4.get(grupo)
    if mapa and chave in mapa:
        return mapa[chave]
    trad = rotulos.rotulo(valor, grupo)
    return _limpar_jargao(trad)


def _pct_dec(valor: Decimal | float | int | None, casas: int = 2) -> str:
    """Formata percentual na escala 0..100 (ex.: Decimal('62.23') -> '62,23%')."""
    if valor is None:
        return "—"
    return texto.num_br(float(valor), casas) + "%"


def _pct_prop(valor: Decimal | float | int | None, casas: int = 2) -> str:
    """Formata proporcao na escala 0..1 (ex.: Decimal('0.10') -> '10,00%')."""
    if valor is None:
        return "—"
    return texto.num_br(float(valor) * 100.0, casas) + "%"


def _valor_div(valor: Any) -> str:
    """Formata valor de divergencia (centavos int, percentual Decimal ou texto)."""
    if valor is None:
        return "—"
    if isinstance(valor, bool):
        return "Sim" if valor else "Não"
    if isinstance(valor, int):
        return texto.brl(valor)
    if isinstance(valor, Decimal):
        return _pct_dec(valor)
    return _limpar_jargao(valor)


def _chave_ordem_bloco(bloco: str) -> tuple[int, int, str]:
    m = re.search(r"(\d+)$", bloco)
    return (0, int(m.group(1)), bloco) if m else (1, 0, bloco)


def _matriz_produtos_d4(regua: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grupos: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in regua or []:
        bloco = str(r.get("bloco") or "—").strip() or "—"
        grupos[bloco].append(r)

    linhas: list[dict[str, Any]] = []
    for bloco in sorted(grupos, key=_chave_ordem_bloco):
        itens = grupos[bloco]
        titulo = next(
            (str(i.get("bloco_titulo")).strip() for i in itens if (i.get("bloco_titulo") or "").strip()),
            "—",
        )
        notas = [float(i["nota"]) for i in itens if i.get("nota") is not None and not i.get("nao_aplicavel")]
        media = (sum(notas) / len(notas)) if notas else None
        pendentes = sum(1 for i in itens if i.get("status_validacao") != "homologado_contadora")
        linhas.append(
            {
                "bloco": bloco,
                "bloco_titulo": titulo,
                "total": len(itens),
                "com_nota": len(notas),
                "media_nota": media,
                "pendentes": pendentes,
            }
        )
    return linhas


def _particionar_consultas_d4(
    consultas: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    riscos: list[dict[str, Any]] = []
    duvidas: list[dict[str, Any]] = []
    premissas: list[dict[str, Any]] = []
    fontes: list[dict[str, Any]] = []
    vistos: set[tuple[str, str]] = set()
    for q in consultas or []:
        en = str(q.get("enunciado") or "").lstrip()
        en_low = en.lower()
        if en_low.startswith("risco"):
            riscos.append(q)
        elif en_low.startswith(("dúvida", "duvida")):
            duvidas.append(q)
        else:
            premissas.append(q)
        norma = str(q.get("norma_citada") or "").strip()
        link = str(q.get("link_oficial") or "").strip()
        if norma or link:
            chave = (norma, link)
            if chave not in vistos:
                vistos.add(chave)
                fontes.append(
                    {
                        "numero_questao": q.get("numero_questao"),
                        "norma_citada": norma or "—",
                        "link_oficial": link,
                        "data_acesso": q.get("data_acesso"),
                        "status_validacao": q.get("status_validacao"),
                    }
                )
    return riscos, duvidas, premissas, fontes


def _montar_quadro_comparativo(simulacao: Mapping[str, Any]) -> dict[str, Any]:
    """Monta as 13 linhas do quadro comparativo (Secao 9) + sintese anual com numeros vivos."""
    cen = simulacao.get("apurado") or simulacao.get("enunciado") or {}
    conj = cen.get("conjunto") or {}
    conj_m = conj.get("mensal") or {}
    conj_a = conj.get("anual") or {}
    ma_a = conj_a.get("modelo_a") or {}
    mb_m = conj_m.get("modelo_b") or {}
    mb_a = conj_a.get("modelo_b") or {}
    cmp_m = conj_m.get("comparacao") or {}
    cmp_a = conj_a.get("comparacao") or {}

    part_b2b = cmp_m.get("participacao_b2b")
    part_b2c = (Decimal("1") - Decimal(str(part_b2b))) if part_b2b is not None else None

    linhas = [
        (
            "Permanência no Simples Nacional",
            "Permanece integralmente no Simples Nacional (LC 123/2006); empresas isoladas ficam abaixo do teto legal, mas a soma conjunta supera o limite anual.",
            "Permanece no Simples Nacional para os demais tributos do DAS, apurando IBS/CBS pelo regime regular fora do DAS (LC 214/2025); também sujeito à análise de grupo econômico.",
            "Ver comparação com o teto legal (Doc. 02).",
        ),
        (
            "Forma de recolhimento",
            "Recolhimento unificado no DAS mediante percentual reduzido de IBS/CBS sobre a receita bruta mensal, sem aproveitamento de crédito próprio.",
            "DAS sem IBS/CBS combinado à apuração não cumulativa regular (débito sobre a receita bruta menos créditos sobre aquisições e despesas creditáveis).",
            f"Diferença mensal (B − A): {texto.brl(cmp_m.get('diferenca_recolhimento'))}" if cmp_m.get("diferenca_recolhimento") is not None else "—",
        ),
        (
            "Crédito das aquisições das empresas",
            "Não apropria crédito próprio de IBS/CBS sobre importações, compras nacionais, fretes ou despesas operacionais.",
            "Apropria crédito integral pela alíquota regular sobre aquisições creditáveis (importações, compras nacionais, logística/aduana, fretes e despesas com lastro fiscal).",
            f"Crédito mensal conjunto: {texto.brl(mb_m.get('credito_aquisicoes'))}" if mb_m.get("credito_aquisicoes") is not None else "—",
        ),
        (
            "Crédito dos clientes",
            "Transfere ao cliente PJ apenas o crédito equivalente ao percentual de IBS/CBS recolhido no DAS, reduzindo o aproveitamento na cadeia.",
            "Transfere ao cliente PJ no regime regular o crédito integral destacado à alíquota regular sobre as vendas B2B.",
            f"Ganho mensal B2B (B − A): {texto.brl(cmp_m.get('ganho_credito_clientes'))}" if cmp_m.get("ganho_credito_clientes") is not None else "—",
        ),
        (
            "Impacto nas vendas B2B",
            "Perda de competitividade comercial perante clientes PJ do regime regular devido ao menor crédito transferido.",
            "Preserva competitividade no atacado B2B (predominante nas duas empresas) ao transferir crédito integral ao adquirente.",
            f"Participação B2B conjunta: {_pct_prop(part_b2b)}" if part_b2b is not None else "—",
        ),
        (
            "Impacto nas vendas B2C",
            "Mantém alíquota efetiva menor no varejo ao consumidor final (não tomador de crédito), favorecendo o canal B2C da Rota Sul.",
            "Eleva a carga destacada na ponta para consumidor final que não aproveita crédito, exigindo repasse ou compressão de margem no B2C.",
            f"Participação B2C conjunta: {_pct_prop(part_b2c)}" if part_b2c is not None else "—",
        ),
        (
            "Impacto sobre preços e margens",
            "Menor débito nominal na saída, porém o custo tributário embutido nas aquisições sem crédito pressiona a margem ou exige repasse no preço.",
            "Alíquota cheia na saída é compensada pelos créditos de entrada; produz efeitos distintos entre Rota Sul e Meia Ponte conforme a relação crédito/receita.",
            "Ver tabelas mensais e anuais por empresa.",
        ),
        (
            "Complexidade operacional",
            "Baixa: apuração centralizada no PGDAS-D sem controle de débito e crédito de IBS/CBS por operação.",
            "Alta: exige conciliação de documentos fiscais de entrada e saída, classificação de itens creditáveis, estoque e escrituração contábil regular.",
            "Exige contabilidade e estoque estruturados nas duas empresas.",
        ),
        (
            "Necessidade de sistema",
            "Atendida por emissor fiscal e rotina padrão do Simples Nacional, com baixa exigência de parametrização.",
            "Exige sistema integrado com parametrização fiscal por produto, registro de importações, CT-e/NFS-e, controle de estoque e apuração assistida.",
            "Ver lacunas de parametrização e cobertura no Doc. 06.",
        ),
        (
            "Capital de giro",
            "Desembolso previsível em data única do DAS, porém sem recuperação financeira dos tributos pagos na importação e despesas.",
            "Sensível ao descasamento de prazos entre pagamento de tributos na importação/estoques e aproveitamento dos créditos nas vendas.",
            "Ver variação anual consolidada na linha de síntese.",
        ),
        (
            "Riscos",
            "Perda de clientes B2B por transferência parcial de crédito e risco de exclusão retroativa caso caracterizado grupo econômico acima do teto.",
            "Glosa de créditos por lacunas documentais (despesas sem nota fiscal, importações sem registro completo, ausência de contabilidade/estoque na Meia Ponte).",
            "Ver divergências e riscos nos Docs. 06 e 08.",
        ),
        (
            "Vantagens",
            "Simplicidade operacional, menor custo administrativo e menor alíquota nominal nas vendas ao consumidor final (B2C).",
            "Aproveitamento integral de créditos nas aquisições e despesas, transferência de crédito cheio ao cliente B2B e comparação favorável no conjunto.",
            f"Ganho anual B2B: {texto.brl(cmp_a.get('ganho_credito_clientes'))}" if cmp_a.get("ganho_credito_clientes") is not None else "—",
        ),
        (
            "Desvantagens",
            "Não gera crédito nas aquisições (custo embutido), transfere crédito reduzido no B2B e mantém exposição comercial na cadeia.",
            "Exige estrutura contábil e fiscal completa inexistente na Meia Ponte, eleva o custo de conformidade e exige controle rigoroso de lastro documental.",
            "Requer regularização prévia de contabilidade e estoques.",
        ),
    ]
    return {
        "linhas": [
            {"criterio": c, "modelo_a": a, "modelo_b": b, "referencia": r}
            for c, a, b, r in linhas
        ],
        "sintese": {
            "modelo_a_anual": ma_a.get("ibs_cbs_no_das"),
            "modelo_b_anual": mb_a.get("liquido"),
            "diferenca_anual": cmp_a.get("diferenca_recolhimento"),
        },
    }


def _secao_no_fim(s: dict[str, Any]) -> bool:
    """Analise, conclusao e encaminhamento (ou ordem >= 50) vao depois das tabelas."""
    cod = str(s.get("codigo_secao") or "")
    return (
        cod.startswith(("conclusao", "analise", "encaminhamento"))
        or cod == "leitura"
        or int(s.get("ordem") or 0) >= 50
    )


def _jinja() -> Environment:
    global _env
    if _env is None:
        _env = Environment(
            loader=FileSystemLoader(str(WEB_DIR / "templates" / "pdf")),
            autoescape=select_autoescape(["html"]),
        )
        _env.filters.update(
            md_inline=texto.md_inline,
            rotulo=_rotulo_d4,
            limpo=_limpar_jargao,
        )
    return _env


def _enriquecer_estabelecimentos(
    estabelecimentos: list[dict[str, Any]],
    empresas: list[dict[str, Any]],
    pessoas: list[dict[str, Any]],
    identificadores: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    emp_por_id = {e.get("id"): e for e in empresas if e.get("id") is not None}
    pessoa_por_id = {p.get("id"): p for p in pessoas if p.get("id") is not None}
    cnpj_por_pessoa = {
        pi.get("pessoa_id"): pi.get("valor")
        for pi in identificadores
        if str(pi.get("tipo_id") or "").upper() == "CNPJ" and pi.get("valor")
    }
    saida: list[dict[str, Any]] = []
    for est in estabelecimentos:
        item = dict(est)
        emp = emp_por_id.get(est.get("empresa_id")) or {}
        pid = emp.get("pessoa_id")
        pes = pessoa_por_id.get(pid) or {}
        item.setdefault("empresa_nome", emp.get("nome_curto") or pes.get("nome_canonico") or "—")
        if not item.get("cnpj") and pid in cnpj_por_pessoa:
            item["cnpj"] = cnpj_por_pessoa[pid]
        saida.append(item)
    return saida


def carregar_dados_dossie4(usar_caixa: bool = False) -> dict[str, Any]:
    """Carrega base, calculos puros do D4 e tabelas de governanca/textos da caixa ou PostgreSQL."""
    via_caixa = usar_caixa or os.environ.get("D4_USAR_CAIXA", "").strip() == "1"
    conn = conectar_caixa() if via_caixa else conectar_pg()
    try:
        base = carregar_base(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT e.*, p.nome_canonico AS razao_social_pessoa
                FROM erp.empresa e
                LEFT JOIN erp.pessoa p ON p.id = e.pessoa_id
                WHERE e.chave = 'emp:rota_sul_d4' OR e.id = 2
                ORDER BY CASE WHEN e.chave = 'emp:rota_sul_d4' THEN 0 ELSE 1 END, e.id
                LIMIT 1
                """
            )
            emp_row = cur.fetchone()
            emp = dict(emp_row) if emp_row else dict((base.get("empresa") or [{}])[0])
            if not emp.get("razao_social"):
                emp["razao_social"] = emp.get("razao_social_pessoa") or emp.get("nome_curto") or "Rota Sul e Meia Ponte"
            emp_id = int(emp.get("id") or 2)

            cur.execute(
                "SELECT * FROM erp.documento_secao WHERE dossie = 'D4' ORDER BY documento, ordem, id"
            )
            secoes: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for s in cur.fetchall():
                secoes[s["documento"]].append(dict(s))

            cur.execute(
                """
                SELECT modulo, COUNT(*) AS total,
                       COUNT(*) FILTER (WHERE status_validacao = 'homologado_contadora') AS homologados,
                       COUNT(*) FILTER (WHERE status_validacao = 'alerta_inconsistencia') AS inconsistencias,
                       COUNT(*) FILTER (WHERE status_validacao = 'pendente_revisao') AS pendentes
                FROM auditoria.vw_pendencias_quarentena
                WHERE dossie = 'D4' AND status_validacao <> 'acervo_referencia'
                  -- o bloco genérico de seções da view repete as seções do D4 já contadas em d4_documentos
                  AND modulo <> 'documentos_dossie1'
                GROUP BY modulo ORDER BY modulo
                """
            )
            quarentena = [dict(r) for r in cur.fetchall()]

            cur.execute(
                """
                SELECT c.matriz, c.bloco, c.bloco_titulo, c.codigo, c.descricao, c.referencia_fonte,
                       av.nota, av.nao_aplicavel, av.status_validacao
                FROM auditoria.criterio_conformidade c
                JOIN auditoria.avaliacao_conformidade av ON av.criterio_id = c.id
                WHERE c.dossie = 'D4' AND av.empresa_id = %s
                ORDER BY NULLIF(substring(c.matriz FROM '[0-9]+$'), '')::int NULLS LAST, c.matriz, c.codigo
                """,
                (emp_id,),
            )
            regua = [dict(r) for r in cur.fetchall()]

            cur.execute(
                """
                SELECT * FROM erp.consulta_normativa
                WHERE dossie = 'D4'
                ORDER BY numero_questao NULLS LAST, id
                """
            )
            consultas_d4 = [dict(r) for r in cur.fetchall()]

            cur.execute("SELECT * FROM auditoria.diario_ia WHERE dossie = 'D4' ORDER BY id")
            diario_ia = [dict(r) for r in cur.fetchall()]

            escritorio_raw = repo_d2.obter_dados_escritorio_d1(cur)
            escritorio = dict(escritorio_raw) if escritorio_raw else None

        rollback = getattr(conn, "rollback", None)
        if callable(rollback):
            rollback()
    finally:
        conn.close()

    diagnostico = montar_diagnostico(base)
    indicadores = montar_indicadores(base)
    simulacao = simular_cenarios(indicadores["premissas_apuradas"])
    conciliacao = montar_conciliacao(base)
    conferencia = montar_conferencia(base)
    evidencias = montar_matriz_completa(base, indicadores)

    estabelecimentos = _enriquecer_estabelecimentos(
        list(base.get("estabelecimento") or []),
        list(base.get("empresa") or []),
        list(base.get("pessoa") or []),
        list(base.get("pessoa_identificador") or []),
    )

    rt_nome = (escritorio or {}).get("rt_nome") or "—"
    rt_crc = (escritorio or {}).get("rt_crc") or "—"

    return {
        "emitido_em": datetime.now(),
        "empresa": emp,
        "empresas_d4": list(base.get("empresa") or []),
        "estabelecimentos": estabelecimentos,
        "escritorio": escritorio,
        "rt": {"nome": rt_nome, "crc": rt_crc},
        "base": base,
        "diagnostico": diagnostico,
        "indicadores": indicadores,
        "simulacao": simulacao,
        "conciliacao": conciliacao,
        "conferencia": conferencia,
        "evidencias": evidencias,
        "secoes": dict(secoes),
        "quarentena": quarentena,
        "regua": regua,
        "consultas_d4": consultas_d4,
        "diario_ia": diario_ia,
        "pendencias_total": sum(
            int(q.get("pendentes") or 0) + int(q.get("inconsistencias") or 0) for q in quarentena
        ),
    }


def _garantir_calculos(d: Mapping[str, Any]) -> dict[str, Any]:
    """Completa calculos puros em memoria quando a fixture fornece apenas ``base``."""
    out = dict(d)
    base = out.get("base")
    if isinstance(base, Mapping):
        if "diagnostico" not in out:
            out["diagnostico"] = montar_diagnostico(base)
        if "indicadores" not in out:
            out["indicadores"] = montar_indicadores(base)
        if "simulacao" not in out:
            out["simulacao"] = simular_cenarios(out["indicadores"]["premissas_apuradas"])
        if "conciliacao" not in out:
            out["conciliacao"] = montar_conciliacao(base)
        if "conferencia" not in out:
            out["conferencia"] = montar_conferencia(base)
        if "evidencias" not in out:
            out["evidencias"] = montar_matriz_completa(base, out["indicadores"])
        if not out.get("estabelecimentos") and base.get("estabelecimento"):
            out["estabelecimentos"] = _enriquecer_estabelecimentos(
                list(base.get("estabelecimento") or []),
                list(base.get("empresa") or []),
                list(base.get("pessoa") or []),
                list(base.get("pessoa_identificador") or []),
            )
        if not out.get("empresas_d4") and base.get("empresa"):
            out["empresas_d4"] = list(base.get("empresa") or [])
    return out


def html_documento(
    doc: str,
    para_web: bool = False,
    dados: dict[str, Any] | None = None,
    usar_caixa: bool = False,
) -> str:
    if doc not in DOCUMENTOS:
        raise KeyError(f"Documento desconhecido no Dossie 4: {doc!r}")

    d = _garantir_calculos(dados if dados is not None else carregar_dados_dossie4(usar_caixa=usar_caixa))
    info = DOCUMENTOS[doc]
    brand = "/static/brand" if para_web else BRAND_DIR.as_uri()

    emp_raw = d.get("empresa") or {}
    empresa = dict(emp_raw)
    empresa["razao_social"] = (
        emp_raw.get("razao_social")
        or emp_raw.get("razao_social_pessoa")
        or emp_raw.get("nome_curto")
        or "—"
    )
    empresa["nome_curto"] = emp_raw.get("nome_curto") or "—"

    rt_raw = d.get("rt") or {}
    rt = {"nome": rt_raw.get("nome") or "—", "crc": rt_raw.get("crc") or "—"}

    rodape = f"{empresa['razao_social']}  ·  PRISMA JRNA (RT {rt['nome']}, {rt['crc']})"
    hdr = f"DOC. {info['nn']}  ·  {info['curto']}\\A DMA-PRISMA-2026-v3"
    faces = "".join(
        f'@font-face{{font-family:"Adwaita Sans";src:url("{brand}/fonts/estaticas/{arq.name}");font-weight:{peso};font-style:{estilo}}}'
        for arq, peso, estilo in garantir_fontes_estaticas()
    )
    css = CSS % {"B": brand, "SANS": faces, "HDR": hdr.replace('"', "'"), "RODAPE": rodape.replace('"', "'")} + CSS_D4

    estabelecimentos = list(d.get("estabelecimentos") or [])
    sede = estabelecimentos[0] if estabelecimentos else {}
    sede_txt = f"{sede.get('endereco') or '—'} — {sede.get('municipio') or '—'}/{sede.get('uf') or '—'}"
    cnpj_info = {"valor": sede["cnpj"], "eh_ficticio": True} if sede.get("cnpj") else None

    secoes_doc = list((d.get("secoes") or {}).get(doc, []))
    quarentena = list(d.get("quarentena") or [])
    regua = list(d.get("regua") or [])
    consultas_d4 = list(d.get("consultas_d4") or [])
    diario_ia = list(d.get("diario_ia") or d.get("diario_ia_d4") or [])

    diagnostico = d.get("diagnostico") or {}
    indicadores = d.get("indicadores") or {}
    simulacao = d.get("simulacao") or {}
    conciliacao = d.get("conciliacao") or {}
    conferencia = d.get("conferencia") or {}
    evidencias = d.get("evidencias") or {}

    matriz_produtos_d4 = _matriz_produtos_d4(regua) if doc == "d4_00_indice" else []
    riscos_d4, duvidas_d4, premissas_d4, fontes_d4 = (
        _particionar_consultas_d4(consultas_d4) if doc in ("d4_01_normas", "d4_10_premissas") else ([], [], [], [])
    )
    quadro_comparativo = _montar_quadro_comparativo(simulacao) if doc == "d4_05_simulacao" else {}

    pendencias_total = d.get("pendencias_total")
    if pendencias_total is None:
        pendencias_total = sum(int(q.get("pendentes") or 0) + int(q.get("inconsistencias") or 0) for q in quarentena)

    if doc == "d4_00_indice":
        pend_doc = pendencias_total
    else:
        regs_doc = list(secoes_doc)
        if doc in ("d4_01_normas", "d4_10_premissas"):
            regs_doc.extend(consultas_d4)
        elif doc == "d4_11_ia":
            regs_doc.extend(diario_ia)
        pend_doc = sum(
            1 for r in regs_doc if r.get("status_validacao") not in ("homologado_contadora", "acervo_referencia")
        )

    return _jinja().get_template("d4_doc.html").render(
        doc=doc,
        info=info,
        css=Markup(css),
        brand=brand,
        para_web=para_web,
        js_orientacao=Markup(JS_ORIENTACAO),
        empresa=empresa,
        empresas_d4=list(d.get("empresas_d4") or []),
        estabelecimentos=estabelecimentos,
        rt=rt,
        cnpj=cnpj_info,
        pend_doc=pend_doc,
        pendencias_total=pendencias_total,
        emitido_em=d.get("emitido_em") or datetime.now(),
        sede_txt=sede_txt,
        secoes=secoes_doc,
        secoes_abertura=[s for s in secoes_doc if not _secao_no_fim(s)],
        secoes_fecho=[s for s in secoes_doc if _secao_no_fim(s)],
        documentos_d4=[{"doc": k, **v} for k, v in DOCUMENTOS.items()],
        xlsx_nome=XLSX_NOME,
        quarentena=quarentena,
        regua=regua,
        matriz_produtos_d4=matriz_produtos_d4,
        consultas_d4=consultas_d4,
        riscos_d4=riscos_d4,
        duvidas_d4=duvidas_d4,
        premissas_d4=premissas_d4,
        fontes_d4=fontes_d4,
        diario_ia=diario_ia,
        diagnostico=diagnostico,
        indicadores=indicadores,
        simulacao=simulacao,
        conciliacao=conciliacao,
        conferencia=conferencia,
        evidencias=evidencias,
        quadro_comparativo=quadro_comparativo,
        rotulos_fontes=ROTULOS_FONTES,
        rotulos_premissas=ROTULOS_PREMISSAS,
        premissas_enunciado=PREMISSAS_ENUNCIADO,
        nota_premissa_didatica=NOTA_PREMISSA_DIDATICA,
        observacao_modelo_a=OBSERVACAO_MODELO_A,
        rotulo_projecao_anual=ROTULO_PROJECAO_ANUAL,
        fmt_data=_fmt_data,
        md=texto.md_html,
        rot=_rotulo_d4,
        limpo=_limpar_jargao,
        brl=texto.brl,
        brl_tab=texto.brl_tab,
        pct=texto.pct_micro,
        pct_dec=_pct_dec,
        pct_prop=_pct_prop,
        val_div=_valor_div,
        num=texto.num_br,
    )


def carimbar_paginacao_pdf(caminho: Path) -> bool:
    """Carimba 'Pagina X de Y' no rodape (paginas 2..N) caso o navegador nao tenha carimbado."""
    import pymupdf

    caminho = Path(caminho)
    fonte_mono = BRAND_DIR / "fonts" / "AdwaitaMono-Regular.ttf"
    alterado = False
    tmp_path = caminho.with_suffix(".tmp.pdf")

    with pymupdf.open(caminho) as pdf:
        total = pdf.page_count
        if total > 1:
            faltam = [i for i in range(1, total) if "Página" not in pdf[i].get_text()]
            if faltam:
                for idx in faltam:
                    pag = pdf[idx]
                    rect = pag.rect
                    rotulo = f"Página {idx + 1} de {total}"
                    caixa = pymupdf.Rect(rect.width - 170, rect.height - 34, rect.width - 50, rect.height - 14)
                    if fonte_mono.exists():
                        pag.insert_textbox(
                            caixa,
                            rotulo,
                            fontsize=7.8,
                            fontname="adwmono",
                            fontfile=str(fonte_mono),
                            color=(31 / 255, 41 / 255, 55 / 255),
                            align=pymupdf.TEXT_ALIGN_RIGHT,
                        )
                    else:
                        pag.insert_textbox(
                            caixa,
                            rotulo,
                            fontsize=7.8,
                            color=(31 / 255, 41 / 255, 55 / 255),
                            align=pymupdf.TEXT_ALIGN_RIGHT,
                        )
                pdf.save(tmp_path)
                alterado = True

    if alterado:
        tmp_path.replace(caminho)
    return alterado


def emitir_pacote(
    somente: list[str] | None = None,
    destino: Path = EXPORT_D4_DIR,
    usar_caixa: bool = False,
) -> dict[str, Any]:
    """Gera PDFs (+ XLSX) do Dossie 4, carimba paginacao se ausente e atualiza _manifesto.json."""
    from playwright.sync_api import sync_playwright

    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    tmp = destino / "_html"
    tmp.mkdir(exist_ok=True)

    d = carregar_dados_dossie4(usar_caixa=usar_caixa)
    docs = [k for k in DOCUMENTOS if not somente or k in somente]
    arquivos: list[str] = []
    verificacoes: list[dict[str, Any]] = []

    if not somente or "xlsx" in somente:
        xlsx_path = destino / XLSX_NOME
        xlsx_path.write_bytes(gravar_xlsx_bytes_d4(d["base"]))
        arquivos.append(str(xlsx_path))

    if docs:
        with sync_playwright() as pw:
            navegador = pw.chromium.launch(channel="msedge")
            pagina = navegador.new_page()
            for doc in docs:
                html = html_documento(doc, dados=d, usar_caixa=usar_caixa)
                hp = tmp / f"{doc}.html"
                hp.write_text(html, encoding="utf-8")
                pagina.goto(hp.resolve().as_uri(), wait_until="networkidle")
                pagina.evaluate("document.fonts.ready")
                pagina.evaluate(JS_ORIENTACAO)
                saida = destino / DOCUMENTOS[doc]["arquivo"]
                pagina.pdf(path=str(saida), prefer_css_page_size=True, print_background=True)
                carimbar_paginacao_pdf(saida)
                arquivos.append(str(saida))
                verificacoes.append(verificar_pdf(saida))
            navegador.close()

    man_path = destino / MANIFESTO
    manifesto = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else {}
    agora = datetime.now().isoformat(timespec="seconds")
    for v in verificacoes:
        manifesto[v["arquivo"]] = dict(v, emitido_em=agora, pendencias=d["pendencias_total"])
    if any(Path(a).name == XLSX_NOME for a in arquivos):
        manifesto[XLSX_NOME] = {
            "arquivo": XLSX_NOME,
            "emitido_em": agora,
            "ok": True,
            "pendencias": d["pendencias_total"],
        }
    man_path.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "diretorio": str(destino),
        "arquivos": arquivos,
        "verificacoes": verificacoes,
        "pendencias_quarentena": d["pendencias_total"],
    }


def _nomes_permitidos() -> list[str]:
    return [v["arquivo"] for v in DOCUMENTOS.values()] + [XLSX_NOME]


def situacao_pacote(destino: Path = EXPORT_D4_DIR) -> list[dict[str, Any]]:
    destino = Path(destino)
    man_path = destino / MANIFESTO
    manifesto = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else {}
    out: list[dict[str, Any]] = []
    itens = list(DOCUMENTOS.items()) + [
        ("xlsx", {"arquivo": XLSX_NOME, "curto": "Planilha de Memória de Cálculo (XLSX)", "nn": "12"})
    ]
    for doc, info in itens:
        p = destino / info["arquivo"]
        m = manifesto.get(info["arquivo"], {})
        out.append(
            {
                "doc": doc,
                "arquivo": info["arquivo"],
                "curto": info["curto"],
                "nn": info["nn"],
                "existe": p.exists(),
                "emitido_em": m.get("emitido_em"),
                "paginas": m.get("paginas"),
                "orientacao": m.get("orientacao"),
                "ok": m.get("ok"),
                "fontes": m.get("fontes"),
                "esparsas": m.get("paginas_esparsas"),
                "pendencias": m.get("pendencias"),
            }
        )
    return out


def caminho_arquivo(nome: str, destino: Path = EXPORT_D4_DIR) -> Path | None:
    if nome not in _nomes_permitidos():
        return None
    p = Path(destino) / nome
    return p if p.exists() else None


def compactar_pacote(destino: Path = EXPORT_D4_DIR) -> Path | None:
    destino = Path(destino)
    existentes = [destino / n for n in _nomes_permitidos() if (destino / n).exists()]
    if not existentes:
        return None
    zp = destino / ZIP_NOME
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in existentes:
            z.write(p, p.name)
    return zp
