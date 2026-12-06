"""Orquestrador final do Dossiê 4: executa T02 a T09 e gera saídas e relatório técnico."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from sistema.d4.base import EMPRESAS_D4, carregar
from sistema.d4.conciliacao import montar_conciliacao
from sistema.d4.conferencia_contabil import montar_conferencia
from sistema.d4.diagnostico import montar_diagnostico, renderizar_md
from sistema.d4.evidencias import montar_matriz_completa
from sistema.d4.indicadores import (
    CITACOES_CARTA,
    EMPRESA_MEIA_PONTE,
    EMPRESA_ROTA_SUL,
    montar_indicadores,
)
from sistema.d4.motor_reforma import (
    EMPRESAS,
    PREMISSAS_ENUNCIADO,
    ROTULO_PROJECAO_ANUAL,
    simular_cenarios,
)
from sistema.d4.planilha_d4 import XLSX_D4_NOME, montar_workbook

SAIDA_DIR_PADRAO = Path(__file__).resolve().parents[2] / "docs" / "planos_d4" / "saida"

ARQUIVOS_SAIDA: tuple[str, ...] = (
    "00_diagnostico.md",
    "01_indicadores.json",
    "02_simulacao.json",
    "03_conciliacao.json",
    "04_conferencia_contabil.json",
    "05_evidencias.json",
    XLSX_D4_NOME,
    "RELATORIO_TECNICO.md",
)

_NOME_EMPRESA = {
    "rota_sul": "Rota Sul",
    "meia_ponte": "Meia Ponte",
    "conjunto": "Conjunto",
    EMPRESA_ROTA_SUL: "Rota Sul",
    EMPRESA_MEIA_PONTE: "Meia Ponte",
    str(EMPRESA_ROTA_SUL): "Rota Sul",
    str(EMPRESA_MEIA_PONTE): "Meia Ponte",
}

_ROTULOS_PREMISSAS: tuple[tuple[str, str, str], ...] = (
    ("receita_bruta", "Receita bruta mensal", "brl"),
    ("vendas_b2b", "Vendas B2B mensal", "brl"),
    ("vendas_b2c", "Vendas B2C mensal", "brl"),
    ("importados", "Mercadorias importadas (câmbio)", "brl"),
    ("compras_nacionais", "Compras nacionais para revenda", "brl"),
    ("servicos_logisticos_aduaneiros", "Serviços logísticos e aduaneiros", "brl"),
    ("fretes_sobre_vendas", "Fretes sobre vendas", "brl"),
    ("outras_creditaveis", "Outras despesas potencialmente creditáveis", "brl"),
    ("total_creditaveis", "Total de aquisições creditáveis", "brl"),
    ("pct_interestadual", "Participação de vendas interestaduais", "pct"),
)

_ROTULOS_CATEGORIAS_EVIDENCIA: dict[str, str] = {
    "nfe_saida_b2b": "NF-e de saída B2B",
    "nfe_saida_pf": "NF-e a pessoa física",
    "nfe_importacao": "NF-e de importação",
    "nfe_compra_nacional": "NF-e de compra nacional",
    "cte": "CT-e",
    "cambio": "Contrato de câmbio",
    "guia_icms": "Guia de ICMS",
    "das_pgdas": "DAS / PGDAS-D",
    "extrato": "Extrato bancário",
    "fatura_utilidade": "Fatura de energia ou telecomunicação",
    "aluguel": "Recibo de aluguel",
    "balancete": "Balancete contábil",
}


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    if isinstance(obj, set):
        return sorted(obj)
    raise TypeError(f"Tipo não serializável em JSON: {type(obj).__name__}")


def _serializar_json(dados: Any) -> str:
    return json.dumps(dados, ensure_ascii=False, indent=2, default=_json_default) + "\n"


def _fmt_brl(centavos: int | None) -> str:
    if centavos is None:
        return "—"
    val = int(centavos)
    neg = val < 0
    reais, cents = divmod(abs(val), 100)
    reais_txt = f"{reais:,}".replace(",", ".")
    sinal = "-" if neg else ""
    return f"{sinal}R$ {reais_txt},{cents:02d}"


def _fmt_num(valor: Decimal | str | int | float | None, casas: int = 2) -> str:
    if valor is None:
        return "—"
    dec = valor if isinstance(valor, Decimal) else Decimal(str(valor))
    passo = Decimal("1") if casas <= 0 else Decimal("10") ** (-casas)
    arred = dec.quantize(passo, rounding=ROUND_HALF_UP)
    neg = arred < 0
    txt = f"{abs(arred):f}"
    if "." in txt:
        inteira, frac = txt.split(".", 1)
    else:
        inteira, frac = txt, ""
    inteira_fmt = f"{int(inteira):,}".replace(",", ".")
    sinal = "-" if neg else ""
    return f"{sinal}{inteira_fmt},{frac}" if frac else f"{sinal}{inteira_fmt}"


def _fmt_pct(valor: Decimal | str | int | float | None, casas: int = 2) -> str:
    if valor is None:
        return "—"
    return f"{_fmt_num(valor, casas)}%"


def _fmt_int(valor: int | None) -> str:
    if valor is None:
        return "—"
    return f"{int(valor):,}".replace(",", ".")


def _fmt_micro_unid(micro: int | None) -> str:
    if micro is None:
        return "—"
    return _fmt_num(Decimal(int(micro)) / Decimal("1000000"), casas=0)


def _get_emp(mapa: Mapping[Any, Any], emp_id: int | str, padrao: Any = None) -> Any:
    if emp_id in mapa:
        return mapa[emp_id]
    chave_str = str(emp_id)
    if chave_str in mapa:
        return mapa[chave_str]
    return padrao


def _tabela_md(cabecalho: Sequence[str], alinhamentos: Sequence[str], linhas: Sequence[Sequence[str]]) -> list[str]:
    out = [
        "| " + " | ".join(cabecalho) + " |",
        "|" + "|".join(alinhamentos) + "|",
    ]
    for ln in linhas:
        out.append("| " + " | ".join(ln) + " |")
    return out


def _secao_1_resumo(
    diag: Mapping[str, Any],
    ind: Mapping[str, Any],
    sim: Mapping[str, Any],
    conc: Mapping[str, Any],
    conf: Mapping[str, Any],
    evid: Mapping[str, Any],
) -> list[str]:
    fat = ind["faturamento"]
    rs_12 = fat["rota_sul"]["acumulados"]["12m_ate_2026_08"]
    mp_12 = fat["meia_ponte"]["acumulados"]["12m_ate_2026_08"]
    cj_12 = fat["conjunto"]["acumulados"]["12m_ate_2026_08"]
    cj_26 = fat["conjunto"]["acumulados"]["ano_2026_jan_ago"]

    teto = ind["teto_simples"]
    t_rs = teto["isolado"]["rota_sul"]
    t_mp = teto["isolado"]["meia_ponte"]
    t_cj = teto["conjunto"]
    carta = teto["comparacao_carta"]

    b2b_cj = ind["b2b_b2c"]["conjunto_2026"]
    ii_rs = ind["interna_interestadual"]["rota_sul"]["ano_2026"]
    ii_mp = ind["interna_interestadual"]["meia_ponte"]["ano_2026"]

    prem_ap = ind["premissas_apuradas"]
    sim_ap = (sim.get("apurado") or sim["enunciado"])["conjunto"]
    sim_m_a = sim_ap["mensal"]["modelo_a"]
    sim_m_b = sim_ap["mensal"]["modelo_b"]
    sim_m_c = sim_ap["mensal"]["comparacao"]

    conc_rs = conc["rota_sul"]["resumo"]
    conc_mp_rec = conc["meia_ponte"]["recebimentos_vs_nfe_saida"]["resumo"]
    sinais = conc["sinais_carta_socios"]
    aportes_tot = sinais["aportes_e_retiradas_socios"]["totais"]
    prolabore = sinais["prolabore_socia_formal"]

    ach_crit = [a for a in conf["achados"] if a.get("severidade") == "critico"]
    ev_res = evid["resumo"]
    total_divs = len(ind["divergencias"]) + conc["resumo_divergencias"]["total"]

    linhas = [
        "## 1. Resumo dos números principais",
        "",
        f"1. **Faturamento acumulado em 12 meses:** {_fmt_brl(cj_12['contabil_e_nfe_centavos'])} no conjunto, sendo {_fmt_brl(rs_12['contabilidade_centavos'])} na Rota Sul e {_fmt_brl(mp_12['nfe_saida_centavos'])} na Meia Ponte.",
        f"2. **Faturamento em 2026 (jan–ago):** {_fmt_brl(cj_26['contabil_e_nfe_centavos'])} no conjunto pelas fontes principais ({_fmt_brl(cj_26['enunciado_base_centavos'])} pela base de vendas do enunciado).",
        f"3. **Teto do Simples Nacional ({_fmt_brl(teto['teto_centavos'])}):** isoladamente ambas ficam abaixo na projeção de 2026 (Rota Sul {_fmt_pct(t_rs['pct_teto_projecao_2026'])}; Meia Ponte {_fmt_pct(t_mp['pct_teto_projecao_2026'])}); juntas somam {_fmt_pct(t_cj['pct_teto_12m'])} em 12 meses e {_fmt_pct(t_cj['pct_teto_projecao_2026'])} na projeção anual.",
        f"4. **Carta dos sócios × documentos:** a carta citou {_fmt_brl(carta['rota_sul_12m']['citado_centavos'])} na Rota Sul (apurado {_fmt_brl(carta['rota_sul_12m']['apurado_contabilidade_centavos'])}) e {_fmt_brl(carta['meia_ponte_mensal']['faixa_min_centavos'])} a {_fmt_brl(carta['meia_ponte_mensal']['faixa_max_centavos'])}/mês na Meia Ponte (média apurada {_fmt_brl(carta['meia_ponte_mensal']['nfe_2026_media_centavos'])}/mês).",
        f"5. **Perfil de vendas (jan–ago/2026):** o conjunto vende {_fmt_pct(b2b_cj['b2b_pct'])} para pessoas jurídicas (B2B) e {_fmt_pct(b2b_cj['b2c_pct'])} para consumidores finais; vendas interestaduais somam {_fmt_pct(ii_rs['interestadual_pct'])} na Rota Sul e {_fmt_pct(ii_mp['interestadual_pct'])} na Meia Ponte.",
        f"6. **Aquisições e despesas creditáveis (média mensal 2026):** {_fmt_brl(prem_ap['rota_sul']['total_creditaveis'])} na Rota Sul e {_fmt_brl(prem_ap['meia_ponte']['total_creditaveis'])} na Meia Ponte.",
        f"7. **Simulação no conjunto (cenário apurado, alíquotas didáticas):** Modelo A recolhe {_fmt_brl(sim_m_a['ibs_cbs_no_das'])}/mês ({_fmt_brl(sim_ap['anual']['modelo_a']['ibs_cbs_no_das'])}/ano); Modelo B recolhe {_fmt_brl(sim_m_b['liquido'])}/mês ({_fmt_brl(sim_ap['anual']['modelo_b']['liquido'])}/ano), diferença de {_fmt_brl(sim_m_c['diferenca_recolhimento'])}/mês.",
        f"8. **Crédito para clientes B2B no conjunto:** passa de {_fmt_brl(sim_m_a['credito_clientes_b2b'])}/mês no Modelo A para {_fmt_brl(sim_m_b['credito_clientes_b2b'])}/mês no Modelo B, ganho mensal de {_fmt_brl(sim_m_c['ganho_credito_clientes'])}.",
        f"9. **Conciliação e conferência contábil:** Rota Sul conciliou {_fmt_int(conc_rs['qtd_conciliados'])} movimentos bancários com a contabilidade; Meia Ponte não possui contabilidade ({_fmt_int(len(ach_crit))} achado crítico) e teve {_fmt_int(conc_mp_rec['qtd_nfe_sem_recebimento'])} NF-e sem recebimento no extrato.",
        f"10. **Sinais, divergências e evidências:** {_fmt_brl(aportes_tot['aporte_socio_centavos'])} em aportes e {_fmt_brl(aportes_tot['retirada_socio_centavos'])} em retiradas de sócios; {_fmt_int(prolabore['qtd_pagamentos'])} pagamentos de pró-labore; {_fmt_int(total_divs)} divergências registradas; {_fmt_int(ev_res['total_selecionadas'])} evidências selecionadas.",
        "",
    ]
    return linhas


def _secao_2_parte_ii(
    diag: Mapping[str, Any],
    ind: Mapping[str, Any],
    conc: Mapping[str, Any],
    conf: Mapping[str, Any],
) -> list[str]:
    linhas: list[str] = ["## 2. Perguntas da Parte II respondíveis por número", ""]

    fat = ind["faturamento"]
    rs_12 = fat["rota_sul"]["acumulados"]["12m_ate_2026_08"]
    rs_26 = fat["rota_sul"]["acumulados"]["ano_2026_jan_ago"]
    mp_12 = fat["meia_ponte"]["acumulados"]["12m_ate_2026_08"]
    mp_26 = fat["meia_ponte"]["acumulados"]["ano_2026_jan_ago"]
    cj_12 = fat["conjunto"]["acumulados"]["12m_ate_2026_08"]
    cj_26 = fat["conjunto"]["acumulados"]["ano_2026_jan_ago"]
    contas_rec = ", ".join(
        f"{c['codigo']} ({c['nome']})" for c in fat["rota_sul"].get("contas_receita_usadas", ())
    ) or "não identificadas"

    # Pergunta 1
    linhas.extend([
        "### Pergunta 1 — Faturamento acumulado (últimos 12 meses e jan–ago/2026)",
        "",
        f"**Resposta:** Em 12 meses (set/2025 a ago/2026), o conjunto faturou {_fmt_brl(cj_12['contabil_e_nfe_centavos'])} pelas fontes principais; de janeiro a agosto de 2026, faturou {_fmt_brl(cj_26['contabil_e_nfe_centavos'])}.",
        "",
        *_tabela_md(
            ["Empresa / Escopo", "12 meses (set/2025–ago/2026)", "Ano 2026 (jan–ago)", "Fonte"],
            ["---", "---:", "---:", "---"],
            [
                ["Rota Sul (contabilidade)", _fmt_brl(rs_12["contabilidade_centavos"]), _fmt_brl(rs_26["contabilidade_centavos"]), f"Contabilidade: {contas_rec}"],
                ["Rota Sul (extrato bancário)", _fmt_brl(rs_12["extrato_total_centavos"]), _fmt_brl(rs_26["extrato_total_centavos"]), "Extrato bancário (vendas e recebimentos)"],
                ["Rota Sul (base vendas enunciado)", _fmt_brl(rs_12["enunciado_base_centavos"]), _fmt_brl(rs_26["enunciado_base_centavos"]), "NF-e B2B + numerário/cartão na matriz"],
                ["Meia Ponte (NF-e de saída)", _fmt_brl(mp_12["nfe_saida_centavos"]), _fmt_brl(mp_26["nfe_saida_centavos"]), "NF-e de saída emitidas"],
                ["Meia Ponte (PGDAS-D)", _fmt_brl(mp_12["apuracao_pgdas_centavos"]), _fmt_brl(mp_26["apuracao_pgdas_centavos"]), "Apurações PGDAS-D (sem agosto/2026)"],
                ["Meia Ponte (recebimentos extrato)", _fmt_brl(mp_12["extrato_recebimento_cliente_centavos"]), _fmt_brl(mp_26["extrato_recebimento_cliente_centavos"]), "Extrato bancário (recebimento de clientes)"],
                ["Conjunto (Rota Sul contab. + Meia Ponte NF-e)", _fmt_brl(cj_12["contabil_e_nfe_centavos"]), _fmt_brl(cj_26["contabil_e_nfe_centavos"]), "Contabilidade RS + NF-e saída MP"],
                ["Conjunto (base vendas enunciado)", _fmt_brl(cj_12["enunciado_base_centavos"]), _fmt_brl(cj_26["enunciado_base_centavos"]), "Base vendas RS + NF-e saída MP"],
            ],
        ),
        "",
    ])

    # Pergunta 2
    teto = ind["teto_simples"]
    t_rs = teto["isolado"]["rota_sul"]
    t_mp = teto["isolado"]["meia_ponte"]
    t_cj = teto["conjunto"]
    linhas.extend([
        "### Pergunta 2 — Atendimento ao limite do Simples Nacional",
        "",
        f"**Resposta:** Isoladamente, Rota Sul e Meia Ponte permanecem abaixo do limite de {_fmt_brl(teto['teto_centavos'])} em 12 meses e na projeção de 2026; somadas, superam o teto nos dois critérios.",
        "",
        *_tabela_md(
            ["Escopo", "12 meses", "% do teto", "Projeção 2026 (média × 12)", "% do teto (proj.)", "Fonte"],
            ["---", "---:", "---:", "---:", "---:", "---"],
            [
                ["Rota Sul (isolada)", _fmt_brl(t_rs["acumulado_12m_centavos"]), _fmt_pct(t_rs["pct_teto_12m"]), _fmt_brl(t_rs["projecao_anual_2026_centavos"]), _fmt_pct(t_rs["pct_teto_projecao_2026"]), f"Contabilidade × {teto['fonte']}"],
                ["Meia Ponte (isolada)", _fmt_brl(t_mp["acumulado_12m_centavos"]), _fmt_pct(t_mp["pct_teto_12m"]), _fmt_brl(t_mp["projecao_anual_2026_centavos"]), _fmt_pct(t_mp["pct_teto_projecao_2026"]), f"NF-e saída × {teto['fonte']}"],
                ["Conjunto (soma)", _fmt_brl(t_cj["acumulado_12m_centavos"]), _fmt_pct(t_cj["pct_teto_12m"]), _fmt_brl(t_cj["projecao_anual_2026_centavos"]), _fmt_pct(t_cj["pct_teto_projecao_2026"]), f"Soma RS + MP × {teto['fonte']}"],
            ],
        ),
        "",
    ])

    # Pergunta 3
    mf = ind["matriz_filial_rota_sul"]
    mf_rec = mf["receita_extrato"]
    mf_sai = mf["saidas_extrato_operacionais"]
    linhas.extend([
        "### Pergunta 3 — Participação da matriz e da filial da Rota Sul",
        "",
        f"**Resposta:** A contabilidade não separa receitas por estabelecimento; pelos extratos bancários, a matriz concentra {_fmt_pct(mf_rec['matriz_pct'])} das entradas de receita e a filial concentra {_fmt_pct(mf_rec['filial_pct'])}.",
        "",
        f"- **Entradas operacionais (matriz Joinville):** {_fmt_brl(mf_rec['matriz_centavos'])} ({_fmt_pct(mf_rec['matriz_pct'])}). Fonte: extrato bancário da matriz.",
        f"- **Entradas operacionais (filial Itajaí):** {_fmt_brl(mf_rec['filial_centavos'])} ({_fmt_pct(mf_rec['filial_pct'])}). Fonte: extrato bancário da filial.",
        f"- **Saídas operacionais sem transferências:** {_fmt_brl(mf_sai['matriz_centavos'])} na matriz ({_fmt_pct(mf_sai['matriz_pct'])}) e {_fmt_brl(mf_sai['filial_centavos'])} na filial ({_fmt_pct(mf_sai['filial_pct'])}). Fonte: extratos bancários.",
        "",
    ])

    # Pergunta 4
    ii_rs = ind["interna_interestadual"]["rota_sul"]["ano_2026"]
    ii_mp = ind["interna_interestadual"]["meia_ponte"]["ano_2026"]
    ufs_mp = ", ".join(
        f"{uf}: {_fmt_brl(v['valor_centavos'])} ({_fmt_pct(v['pct'])})"
        for uf, v in sorted(ii_mp.get("por_uf_destino", {}).items())
    )
    linhas.extend([
        "### Pergunta 4 — Vendas internas e interestaduais (jan–ago/2026)",
        "",
        f"**Resposta:** A Rota Sul opera apenas dentro de Santa Catarina ({_fmt_pct(ii_rs['interestadual_pct'])} interestadual pelo CFOP), enquanto a Meia Ponte realiza {_fmt_pct(ii_mp['interestadual_pct'])} de vendas interestaduais.",
        "",
        f"- **Rota Sul (2026):** {_fmt_brl(ii_rs['por_cfop']['interna_centavos'])} internas ({_fmt_pct(ii_rs['por_cfop']['interna_pct'])}) e {_fmt_brl(ii_rs['por_cfop']['interestadual_centavos'])} interestaduais; {_fmt_int(ii_rs['sem_uf_destino_qtd'])} NF-e sem UF de destino preenchida. Fonte: NF-e de saída e CFOP dos itens.",
        f"- **Meia Ponte (2026):** {_fmt_brl(ii_mp['interna_centavos'])} internas ({_fmt_pct(ii_mp['interna_pct'])}) e {_fmt_brl(ii_mp['interestadual_centavos'])} interestaduais ({_fmt_pct(ii_mp['interestadual_pct'])}). Distribuição por UF: {ufs_mp or 'sem dados'}. Fonte: UF de destino nas NF-e de saída.",
        "",
    ])

    # Pergunta 5
    b2b = ind["b2b_b2c"]
    b2b_rs = b2b["rota_sul"]["ano_2026"]
    b2b_mp = b2b["meia_ponte"]["ano_2026"]
    b2b_cj = b2b["conjunto_2026"]
    linhas.extend([
        "### Pergunta 5 — Proporção de vendas para pessoas jurídicas (B2B)",
        "",
        f"**Resposta:** Em jan–ago/2026, as vendas para pessoas jurídicas representam {_fmt_pct(b2b_cj['b2b_pct'])} do conjunto ({_fmt_pct(b2b_rs['b2b_pct'])} na Rota Sul e {_fmt_pct(b2b_mp['b2b_pct'])} na Meia Ponte).",
        "",
        f"- **Rota Sul (2026):** {_fmt_brl(b2b_rs['b2b_centavos'])} ({_fmt_pct(b2b_rs['b2b_pct'])}) em {_fmt_int(b2b_rs['b2b_qtd_nfes'])} NF-e. Fonte: NF-e de saída.",
        f"- **Meia Ponte (2026):** {_fmt_brl(b2b_mp['b2b_centavos'])} ({_fmt_pct(b2b_mp['b2b_pct'])}) em {_fmt_int(b2b_mp['b2b_qtd_nfes'])} NF-e. Fonte: NF-e de saída.",
        f"- **Conjunto (2026):** {_fmt_brl(b2b_cj['b2b_centavos'])} ({_fmt_pct(b2b_cj['b2b_pct'])}) sobre {_fmt_brl(b2b_cj['total_centavos'])}. Fonte: soma das duas empresas.",
        "",
    ])

    # Pergunta 6
    linhas.extend([
        "### Pergunta 6 — Proporção de vendas para consumidores finais (B2C)",
        "",
        f"**Resposta:** Em jan–ago/2026, as vendas B2C representam {_fmt_pct(b2b_cj['b2c_pct'])} do conjunto ({_fmt_pct(b2b_rs['b2c_pct'])} na Rota Sul e {_fmt_pct(b2b_mp['b2c_pct'])} na Meia Ponte).",
        "",
        f"- **Rota Sul (2026):** {_fmt_brl(b2b_rs['b2c_centavos'])} ({_fmt_pct(b2b_rs['b2c_pct'])}), compostos por {_fmt_brl(b2b_rs['b2c_numerario_centavos'])} em numerário e {_fmt_brl(b2b_rs['b2c_cartao_centavos'])} em cartão. Na contabilidade, a receita de varejo soma {_fmt_brl(b2b_rs['b2c_contabilidade_centavos'])}. Fonte: depósitos de numerário e recebimentos de cartão no extrato da matriz.",
        f"- **Meia Ponte (2026):** {_fmt_brl(b2b_mp['b2c_centavos'])} ({_fmt_pct(b2b_mp['b2c_pct'])}) em {_fmt_int(b2b_mp['b2c_qtd_nfes'])} NF-e para CPF. Fonte: NF-e com destinatário pessoa física.",
        "",
    ])

    # Pergunta 7
    cli_rs = ind["clientes"]["rota_sul"]["ano_2026"]
    cli_mp = ind["clientes"]["meia_ponte"]["ano_2026"]
    linhas.extend([
        "### Pergunta 7 — Principais clientes e concentração das vendas (jan–ago/2026)",
        "",
        f"**Resposta:** A Rota Sul tem {_fmt_int(cli_rs['total_clientes'])} clientes B2B (Top 5 concentra {_fmt_pct(cli_rs['top_5_pct'])}; HHI {_fmt_num(cli_rs['hhi'])}); a Meia Ponte tem {_fmt_int(cli_mp['total_clientes'])} clientes (Top 5 concentra {_fmt_pct(cli_mp['top_5_pct'])}; HHI {_fmt_num(cli_mp['hhi'])}).",
        "",
    ])
    for slug, c_bl in (("rota_sul", cli_rs), ("meia_ponte", cli_mp)):
        linhas.append(f"**Top 10 clientes — {_NOME_EMPRESA[slug]} (2026)** (Fonte: NF-e de saída e cadastro de pessoas):")
        linhas.append("")
        rows_cli = [
            [
                str(i),
                str(it.get("nome") or "—"),
                str(it.get("identificador") or "—"),
                _fmt_int(it.get("qtd_nfes")),
                _fmt_brl(it.get("valor_centavos")),
                _fmt_pct(it.get("participacao_pct")),
            ]
            for i, it in enumerate(c_bl.get("top_10", ()), start=1)
        ]
        if rows_cli:
            linhas.extend(_tabela_md(["#", "Cliente", "CNPJ/CPF", "NF-es", "Valor", "Participação"], ["---:", "---", "---", "---:", "---:", "---:"], rows_cli))
        else:
            linhas.append("- Nenhum cliente com NF-e localizado.")
        linhas.append("")

    # Pergunta 10
    aq_rs = ind["aquisicoes"]["rota_sul"]
    aq_mp = ind["aquisicoes"]["meia_ponte"]
    linhas.extend([
        "### Pergunta 10 — Volume de aquisições por origem e por tipo de produto (2026)",
        "",
        f"**Resposta:** As importações predominam nas duas empresas ({_fmt_brl(aq_rs['importacao']['extrato_cambio_2026_centavos'])} em câmbios na Rota Sul e {_fmt_brl(aq_mp['importacao']['extrato_cambio_2026_centavos'])} na Meia Ponte); compras nacionais para revenda ocorrem apenas na Meia Ponte ({_fmt_brl(aq_mp['compras_nacionais']['nfe_compra_revenda_2026_centavos'])}).",
        "",
        *_tabela_md(
            ["Origem / Item", "Rota Sul", "Meia Ponte", "Fonte"],
            ["---", "---:", "---:", "---"],
            [
                ["Câmbio de importação (extrato 2026)", _fmt_brl(aq_rs["importacao"]["extrato_cambio_2026_centavos"]), _fmt_brl(aq_mp["importacao"]["extrato_cambio_2026_centavos"]), "Extrato bancário e contratos de câmbio"],
                ["NF-e de entrada de importação (total)", _fmt_brl(aq_rs["importacao"]["nfe_importacao_centavos"]), _fmt_brl(aq_mp["importacao"]["nfe_importacao_centavos"]), "NF-e de entrada de importação"],
                ["Compras nacionais para revenda (2026)", _fmt_brl(aq_rs["compras_nacionais"]["nfe_compra_revenda_2026_centavos"]), _fmt_brl(aq_mp["compras_nacionais"]["nfe_compra_revenda_2026_centavos"]), "NF-e de compra (capacetes na Meia Ponte)"],
                ["Material de consumo/escritório (2026)", _fmt_brl(aq_rs["compras_nacionais"]["nfe_compra_material_consumo_2026_centavos"]), _fmt_brl(aq_mp["compras_nacionais"]["nfe_compra_material_consumo_2026_centavos"]), "NF-e de compra"],
            ],
        ),
        "",
    ])
    top_prod_imp = aq_mp["importacao"].get("por_produto") or []
    top_prod_nac = aq_mp["compras_nacionais"].get("por_produto") or []
    if top_prod_imp or top_prod_nac:
        linhas.append("**Principais produtos adquiridos na Meia Ponte (2026)** (Fonte: itens das NF-e de entrada):")
        linhas.append("")
        rows_prod = [
            ["Importação", str(p["descricao"]), str(p.get("ncm_hs") or "—"), _fmt_micro_unid(p.get("quantidade_micro")), _fmt_brl(p["valor_centavos"])]
            for p in top_prod_imp[:5]
        ] + [
            ["Compra nacional", str(p["descricao"]), str(p.get("ncm_hs") or "—"), _fmt_micro_unid(p.get("quantidade_micro")), _fmt_brl(p["valor_centavos"])]
            for p in top_prod_nac[:5]
        ]
        linhas.extend(_tabela_md(["Origem", "Produto", "NCM", "Unidades", "Valor"], ["---", "---", "---", "---:", "---:"], rows_prod))
        linhas.append("")

    # Pergunta 13
    conc_imp = conc["meia_ponte"]["cambios_vs_nfe_importacao"]["resumo"]
    linhas.extend([
        "### Pergunta 13 — Empresas com importação direta e documentos",
        "",
        f"**Resposta:** Ambas realizam importações diretas: na Rota Sul há {_fmt_int(aq_rs['importacao']['cambio_2026_qtd'])} contratos de câmbio em 2026 (e {_fmt_int(aq_rs['importacao']['cambio_2025_qtd'])} em 2025) sem NF-e de importação na base; na Meia Ponte há {_fmt_int(aq_mp['importacao']['cambio_2026_qtd'])} câmbios conciliados com {_fmt_int(conc_imp['qtd_nfe_importacao'])} NF-e de entrada de importação.",
        "",
        f"- **Rota Sul:** {_fmt_int(aq_rs['importacao']['cambio_2026_qtd'])} câmbios em 2026 ({_fmt_brl(aq_rs['importacao']['cambio_2026_total_centavos'])}) e {_fmt_int(aq_rs['importacao']['cambio_2025_qtd'])} em 2025 ({_fmt_brl(aq_rs['importacao']['cambio_2025_total_centavos'])}). Fonte: contratos de câmbio e extrato bancário.",
        f"- **Meia Ponte:** {_fmt_int(aq_mp['importacao']['cambio_2026_qtd'])} câmbios em 2026 ({_fmt_brl(aq_mp['importacao']['cambio_2026_total_centavos'])}) e {_fmt_int(aq_mp['importacao']['nfe_importacao_qtd'])} NF-e de importação ({_fmt_brl(aq_mp['importacao']['nfe_importacao_centavos'])}). Fonte: contratos de câmbio, extrato e NF-e de importação.",
        "",
    ])

    # Pergunta 14
    guias_mp_imp = aq_mp["importacao"].get("guias_por_tipo", {})
    linhas.extend([
        "### Pergunta 14 — Valores e tributos nos documentos de importação",
        "",
        f"**Resposta:** Na Meia Ponte, as 4 NF-e de importação somam {_fmt_brl(aq_mp['importacao']['nfe_importacao_centavos'])}, contra {_fmt_brl(aq_mp['importacao']['cambio_2026_total_centavos'])} de câmbios, além de tributos federais via Siscomex e AFRMM no extrato ({_fmt_brl(aq_mp['importacao']['extrato_tributos_aduaneiros_afrmm_2026_centavos'])}) e guias estaduais.",
        "",
    ])
    rows_g: list[list[str]] = []
    for emp_nome, aq_emp in (("Rota Sul", aq_rs), ("Meia Ponte", aq_mp)):
        for tipo_g, info_g in sorted(aq_emp["importacao"].get("guias_por_tipo", {}).items()):
            rows_g.append([
                emp_nome,
                tipo_g,
                _fmt_int(info_g.get("qtd_2026")),
                _fmt_brl(info_g.get("valor_2026_centavos")),
                _fmt_int(info_g.get("qtd")),
                _fmt_brl(info_g.get("valor_centavos")),
            ])
    if rows_g:
        linhas.extend(_tabela_md(["Empresa", "Tipo de guia", "Qtd 2026", "Valor 2026", "Qtd total", "Valor total"], ["---", "---", "---:", "---:", "---:", "---:"], rows_g))
        linhas.append("")
    if guias_mp_imp:
        linhas.append("- **Observação:** Os débitos Siscomex de tributos federais aduaneiros constam no extrato bancário sem guia individual associada na base. Fonte: extrato bancário e guias de tributos.")
        linhas.append("")

    # Pergunta 15
    d_rs = ind["despesas_creditaveis"]["rota_sul"]["ano_2026"]
    d_mp = ind["despesas_creditaveis"]["meia_ponte"]["ano_2026"]
    linhas.extend([
        "### Pergunta 15 — Fretes, armazenagem, serviços aduaneiros e outras despesas creditáveis (jan–ago/2026)",
        "",
        f"**Resposta:** Sim. Em 2026, há CT-e de frete, NFS-e de armazenagem/despacho e despesas operacionais nos extratos das duas empresas.",
        "",
        *_tabela_md(
            ["Despesa (jan–ago/2026)", "Rota Sul", "Meia Ponte", "Fonte"],
            ["---", "---:", "---:", "---"],
            [
                ["Fretes — CT-e emitidos", _fmt_brl(d_rs["fretes"]["cte_total_centavos"]), _fmt_brl(d_mp["fretes"]["cte_total_centavos"]), "CT-e"],
                ["Fretes de importação/transferência (extrato)", _fmt_brl(d_rs["fretes"]["extrato_importacao_transferencia_centavos"]), _fmt_brl(d_mp["fretes"]["extrato_importacao_transferencia_centavos"]), "Extrato bancário"],
                ["Fretes sobre vendas (extrato)", _fmt_brl(d_rs["fretes"]["extrato_vendas_centavos"]), _fmt_brl(d_mp["fretes"]["extrato_vendas_centavos"]), "Extrato bancário"],
                ["Armazenagem e despacho (extrato)", _fmt_brl(d_rs["armazenagem_despacho"]["extrato_total_centavos"]), _fmt_brl(d_mp["armazenagem_despacho"]["extrato_total_centavos"]), "Extrato bancário / NFS-e"],
                ["Outras creditáveis do enunciado (aluguel, energia, telecom, água, manutenção)", _fmt_brl(d_rs["outras_creditaveis"]["extrato_enunciado_total_centavos"]), _fmt_brl(d_mp["outras_creditaveis"]["extrato_enunciado_total_centavos"]), "Extrato, recibos de aluguel e faturas"],
                ["Outras despesas a verificar (honorários e autônomos)", _fmt_brl(d_rs["outras_creditaveis"]["outras_a_verificar_total_centavos"]), _fmt_brl(d_mp["outras_creditaveis"]["outras_a_verificar_total_centavos"]), "Extrato bancário"],
            ],
        ),
        "",
    ])

    # Pergunta 16
    tr = ind["transferencias_matriz_filial"]
    tr_nf = tr["nfe_transferencia_cfop_5152_6152"]
    tr_cte = tr["fretes_filial_matriz_cte"]
    tr_fin = tr["transferencias_financeiras_entre_contas"]
    linhas.extend([
        "### Pergunta 16 — Transferências entre matriz e filial da Rota Sul",
        "",
        f"**Resposta:** Não foram localizadas NF-e de transferência de mercadorias (CFOP 5.152/6.152: {tr_nf['status']}), mas há {_fmt_int(tr_cte['qtd'])} CT-e de frete filial–matriz e {_fmt_int(tr_fin['qtd_movimentos'])} transferências financeiras entre as contas bancárias.",
        "",
        f"- **NF-e de transferência (CFOP 5.152 / 6.152):** {tr_nf['status']} ({_fmt_int(tr_nf['qtd'])} documentos). Fonte: itens das NF-e.",
        f"- **Fretes filial–matriz (CT-e):** {_fmt_int(tr_cte['qtd'])} documentos no total ({_fmt_brl(tr_cte['valor_total_centavos'])}), sendo {_fmt_int(tr_cte['qtd_2026'])} em 2026 ({_fmt_brl(tr_cte['valor_2026_centavos'])}). Fonte: CT-e.",
        f"- **Transferências financeiras entre contas:** {_fmt_brl(tr_fin['valor_enviado_matriz_centavos'])} enviados da matriz para a filial no período completo ({_fmt_brl(tr_fin['valor_enviado_matriz_2026_centavos'])} em 2026) e {_fmt_int(tr_fin['qtd_lancamentos_historicos'])} lançamentos contábeis. Fonte: extrato bancário e diário contábil.",
        "",
    ])

    # Pergunta 17
    est_rs = ind["estoque"]["rota_sul"]
    est_mp = ind["estoque"]["meia_ponte"]
    est_mov = est_rs["estoque_movimento"]
    est_ficha = est_rs["ficha_abertura_acervo"]
    est_cont = est_rs["saldo_contabil_estoques"]
    linhas.extend([
        "### Pergunta 17 — Estoque e custo das mercadorias",
        "",
        f"**Resposta:** Na Rota Sul o estoque foi {est_rs['status']} (abertura de {_fmt_brl(est_mov['abertura_valor_centavos'])} e saldo contábil em ago/2026 de {_fmt_brl(est_cont['ultimo_2026_08_centavos'])}); na Meia Ponte o estoque {est_mp['status'].replace('não localizado', 'não foi localizado')}.",
        "",
        f"- **Rota Sul — abertura (01/01/2025):** {_fmt_int(est_mov['abertura_qtd_itens'])} itens, {_fmt_int(est_mov['abertura_qtd_unidades'])} unidades e {_fmt_brl(est_mov['abertura_valor_centavos'])}. Fonte: movimentação de estoque, ficha de abertura e saldo contábil.",
        f"- **Rota Sul — saldo final em 31/08/2026:** {_fmt_int(est_ficha['coerencia_saldo_final_qtd_unidades'])} unidades; valor de {_fmt_brl(est_ficha['coerencia_saldo_final_valor_centavos'])} na planilha de coerência contra {_fmt_brl(est_cont['ultimo_2026_08_centavos'])} no saldo contábil da conta de estoques. Fonte: planilha de coerência e balancete contábil.",
        f"- **Meia Ponte:** {_fmt_int(est_mp['estoque_movimento_qtd'])} registros de estoque e {_fmt_int(est_mp['ficha_abertura_qtd'])} linhas na ficha de abertura. Fonte: base de estoque.",
        "",
    ])

    # Pergunta 18
    lac = diag["lacunas"]
    ach_crit = [a for a in conf["achados"] if a.get("severidade") == "critico"]
    linhas.extend([
        "### Pergunta 18 — Suficiência de informações para controlar débitos e créditos",
        "",
        f"**Resposta:** Não integralmente. A Rota Sul tem contabilidade fechada (partidas dobradas e razão conciliados), mas faltam documentos de balcão (NFC-e) itemizados e NF-e de importação na base; a Meia Ponte não possui escrituração contábil ({_fmt_int(len(ach_crit))} achado crítico) nem controle de estoque.",
        "",
        f"- **Contabilidade Rota Sul:** {len(conf['partidas_desbalanceadas'])} lançamentos desbalanceados e {len(conf['razao_vs_saldo'])} divergências entre razão e saldos. Fonte: conferência contábil.",
        f"- **Contabilidade Meia Ponte:** {_fmt_int(len(_get_emp(lac['meses_sem_lancamento'], EMPRESA_MEIA_PONTE, ())))} meses sem lançamentos contábeis na base. Fonte: diagnóstico de cobertura.",
        f"- **Despesas que exigem comprovação documental:** {_fmt_brl(d_rs['outras_creditaveis']['outras_a_verificar_total_centavos'])} na Rota Sul e {_fmt_brl(d_mp['outras_creditaveis']['outras_a_verificar_total_centavos'])} na Meia Ponte em honorários/autônomos, além dos recibos de aluguel. Fonte: extrato bancário e recibos.",
        "",
    ])

    # Pergunta 20
    sem_ext_mp = _get_emp(lac["meses_sem_extrato"], EMPRESA_MEIA_PONTE, ())
    linhas.extend([
        "### Pergunta 20 — Informações não localizadas no acervo",
        "",
        f"**Resposta:** Não foram localizados a escrituração contábil e o controle de estoque da Meia Ponte, os extratos de 2025 da Meia Ponte ({_fmt_int(len(sem_ext_mp))} meses), o PGDAS-D de 2026-08 da Meia Ponte, as NF-e de transferência matriz–filial da Rota Sul e as NF-e de importação da Rota Sul.",
        "",
        f"- **Contabilidade e estoque da Meia Ponte:** ausentes na base (0 lançamentos e 0 registros de estoque). Fonte: diagnóstico e conferência contábil.",
        f"- **Extratos de 2025 da Meia Ponte:** {_fmt_int(len(sem_ext_mp))} meses sem movimentos bancários ({', '.join(sem_ext_mp) if sem_ext_mp else 'nenhum'}). Fonte: diagnóstico de cobertura.",
        f"- **Saldo inicial em contas bancárias:** {_fmt_int(len(lac['contas_bancarias_sem_saldo_inicial']))} contas sem saldo inicial explícito no extrato. Fonte: diagnóstico de cobertura.",
        f"- **Demais ausências:** {_fmt_int(ii_rs['sem_uf_destino_qtd'])} NF-e da Rota Sul sem UF de destino no registro; {_fmt_int(tr_nf['qtd'])} NF-e de transferência CFOP 5.152/6.152; {_fmt_int(aq_rs['importacao']['nfe_importacao_qtd'])} NF-e de importação da Rota Sul. Fonte: indicadores.",
        "",
    ])

    return linhas


def _secao_3_premissas(ind: Mapping[str, Any]) -> list[str]:
    linhas = [
        '## 3. Tabela "premissa do enunciado × apurado" (média mensal jan–ago/2026)',
        "",
        f"Comparação entre as premissas da seção 4 do enunciado e os valores apurados sobre os documentos (diferença = apurado − enunciado).",
        "",
    ]
    comp = ind["comparacao_premissas"]
    mapa_rotulo = {c: (rot, fmt) for c, rot, fmt in _ROTULOS_PREMISSAS}
    for entidade in (*EMPRESAS, "conjunto"):
        linhas.append(f"### {_NOME_EMPRESA[entidade]}")
        linhas.append("")
        rows: list[list[str]] = []
        for item in comp[entidade]:
            campo = item["campo"]
            rot, fmt = mapa_rotulo.get(campo, (campo, "brl"))
            if fmt == "pct":
                v_en = _fmt_pct(item["enunciado"])
                v_ap = _fmt_pct(item["apurado"])
                v_dif = f"{_fmt_num(item['diferenca'])} p.p."
            else:
                v_en = _fmt_brl(item["enunciado"])
                v_ap = _fmt_brl(item["apurado"])
                v_dif = _fmt_brl(item["diferenca"])
            v_pct = _fmt_pct(item["diferenca_pct"])
            rows.append([rot, v_en, v_ap, v_dif, v_pct])
        linhas.extend(_tabela_md(["Rubrica", "Enunciado", "Apurado", "Diferença", "Diferença %"], ["---", "---:", "---:", "---:", "---:"], rows))
        linhas.append("")
    return linhas


def _bloco_simulacao_cenario(titulo: str, cenario: Mapping[str, Any]) -> list[str]:
    linhas = [f"### {titulo}", ""]
    for periodo, rot_per in (("mensal", "Média mensal (jan–ago/2026)"), ("anual", f"Projeção anual ({ROTULO_PROJECAO_ANUAL})")):
        linhas.append(f"**{rot_per}**")
        linhas.append("")
        rows: list[list[str]] = []
        for entidade in (*EMPRESAS, "conjunto"):
            bl = cenario[entidade][periodo]
            ma = bl["modelo_a"]
            mb = bl["modelo_b"]
            cp = bl["comparacao"]
            rows.append([
                _NOME_EMPRESA[entidade],
                _fmt_brl(ma["ibs_cbs_no_das"]),
                _fmt_brl(ma["credito_clientes_b2b"]),
                _fmt_brl(mb["debito"]),
                _fmt_brl(mb["credito_aquisicoes"]),
                _fmt_brl(mb["liquido"]),
                _fmt_brl(mb["credito_clientes_b2b"]),
                _fmt_brl(cp["diferenca_recolhimento"]),
                _fmt_brl(cp["ganho_credito_clientes"]),
            ])
        linhas.extend(
            _tabela_md(
                [
                    "Entidade",
                    "Mod. A (DAS)",
                    "Mod. A Créd. B2B",
                    "Mod. B Débito",
                    "Mod. B Crédito",
                    "Mod. B Líquido",
                    "Mod. B Créd. B2B",
                    "Dif. Recolh. (B−A)",
                    "Ganho Créd. B2B",
                ],
                ["---", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---:"],
                rows,
            )
        )
        linhas.append("")
    return linhas


def _secao_4_simulacao(sim: Mapping[str, Any]) -> list[str]:
    par = sim["enunciado"]["parametros"]
    aliq_pct = Decimal(str(par["aliquota_regular"])) * Decimal("100")
    das_pct = Decimal(str(par["percentual_das"])) * Decimal("100")
    linhas = [
        "## 4. Simulação Modelo A (Simples integral) × Modelo B (Simples híbrido)",
        "",
        f"Parâmetros utilizados: alíquota regular hipotética de {_fmt_pct(aliq_pct)} e percentual hipotético no DAS de {_fmt_pct(das_pct)} ({par['nota']}).",
        "",
        *_bloco_simulacao_cenario("Cenário 1 — Premissas do enunciado", sim["enunciado"]),
    ]
    if sim.get("apurado") is not None:
        linhas.extend(_bloco_simulacao_cenario("Cenário 2 — Valores apurados nos documentos", sim["apurado"]))
    if sim.get("diferencas") is not None:
        linhas.append("### Diferenças entre cenário apurado e cenário enunciado (anual)")
        linhas.append("")
        rows_dif: list[list[str]] = []
        for entidade in (*EMPRESAS, "conjunto"):
            dan = sim["diferencas"][entidade]["anual"]
            rows_dif.append([
                _NOME_EMPRESA[entidade],
                _fmt_brl(dan["modelo_a"]["ibs_cbs_no_das"]),
                _fmt_brl(dan["modelo_b"]["debito"]),
                _fmt_brl(dan["modelo_b"]["credito_aquisicoes"]),
                _fmt_brl(dan["modelo_b"]["liquido"]),
                _fmt_brl(dan["comparacao"]["diferenca_recolhimento"]),
                _fmt_brl(dan["comparacao"]["ganho_credito_clientes"]),
            ])
        linhas.extend(
            _tabela_md(
                ["Entidade", "Dif. Mod. A", "Dif. Mod. B Déb.", "Dif. Mod. B Créd.", "Dif. Mod. B Líq.", "Dif. (B−A)", "Dif. Ganho B2B"],
                ["---", "---:", "---:", "---:", "---:", "---:", "---:"],
                rows_dif,
            )
        )
        linhas.append("")
    return linhas


def _secao_5_teto(ind: Mapping[str, Any]) -> list[str]:
    teto = ind["teto_simples"]
    carta = teto["comparacao_carta"]
    c_rs = carta["rota_sul_12m"]
    c_mp = carta["meia_ponte_mensal"]
    linhas = [
        "## 5. Teto do Simples Nacional: isolado, conjunto e comparação com a carta",
        "",
        f"Teto legal considerado: {_fmt_brl(teto['teto_centavos'])} ({teto['fonte']}). Projeção anual calculada como {teto['rotulo_projecao_anual']}.",
        "",
        *_tabela_md(
            ["Escopo", "12 meses", "% Teto (12m)", "Jan–Ago/2026", "Projeção 2026", "% Teto (Proj.)", "Excede na proj.?"],
            ["---", "---:", "---:", "---:", "---:", "---:", "---"],
            [
                [
                    rot,
                    _fmt_brl(bl["acumulado_12m_centavos"]),
                    _fmt_pct(bl["pct_teto_12m"]),
                    _fmt_brl(bl["acumulado_2026_centavos"]),
                    _fmt_brl(bl["projecao_anual_2026_centavos"]),
                    _fmt_pct(bl["pct_teto_projecao_2026"]),
                    "Sim" if bl["ultrapassa_projecao_2026"] else "Não",
                ]
                for rot, bl in (
                    ("Rota Sul (isolada)", teto["isolado"]["rota_sul"]),
                    ("Meia Ponte (isolada)", teto["isolado"]["meia_ponte"]),
                    ("Conjunto (soma)", teto["conjunto"]),
                )
            ],
        ),
        "",
        "### Comparação com a carta dos sócios",
        "",
        f"- **Rota Sul (12 meses):** a carta citou {_fmt_brl(c_rs['citado_centavos'])}; a contabilidade apurou {_fmt_brl(c_rs['apurado_contabilidade_centavos'])} (diferença de {_fmt_brl(c_rs['diferenca_contabilidade_centavos'])}, ou {_fmt_pct(c_rs['diferenca_contabilidade_pct'])}). Fonte: {CITACOES_CARTA['rota_sul_12m']['fonte']} × contabilidade.",
        f"- **Meia Ponte (faturamento mensal em 2026):** a carta citou faixa de {_fmt_brl(c_mp['faixa_min_centavos'])} a {_fmt_brl(c_mp['faixa_max_centavos'])}/mês; as NF-e de saída somam de {_fmt_brl(c_mp['nfe_2026_min_centavos'])} a {_fmt_brl(c_mp['nfe_2026_max_centavos'])}/mês, com média de {_fmt_brl(c_mp['nfe_2026_media_centavos'])}/mês. Todos os {_fmt_int(len(c_mp['meses_nfe_acima_faixa']))} meses superam o teto da faixa ({', '.join(c_mp['meses_nfe_acima_faixa'])}). Fonte: {CITACOES_CARTA['meia_ponte_mensal']['fonte']} × NF-e de saída.",
        f"- **Meia Ponte (PGDAS-D jan–jul/2026):** os valores declarados variam de {_fmt_brl(c_mp['pgdas_2026_min_centavos'])} a {_fmt_brl(c_mp['pgdas_2026_max_centavos'])}/mês, com média de {_fmt_brl(c_mp['pgdas_2026_media_centavos'])}/mês. Fonte: apurações PGDAS-D.",
        "",
    ]
    return linhas


def _secao_6_divergencias(
    diag: Mapping[str, Any],
    ind: Mapping[str, Any],
    conc: Mapping[str, Any],
    conf: Mapping[str, Any],
) -> list[str]:
    linhas = ["## 6. Divergências identificadas (com evidência)", ""]

    divs_ind = ind.get("divergencias", ())
    divs_carta = [d for d in divs_ind if str(d.get("codigo", "")).startswith("carta_")]
    divs_fonte_ind = [d for d in divs_ind if not str(d.get("codigo", "")).startswith("carta_")]

    linhas.append("### 6.1 Carta dos sócios × documentos")
    linhas.append("")
    if divs_carta:
        linhas.extend(
            _tabela_md(
                ["Empresa", "Período", "Carta", "Documentos", "Valor Carta", "Valor Apurado", "Diferença", "Evidência"],
                ["---", "---", "---", "---", "---:", "---:", "---:", "---"],
                [
                    [
                        _NOME_EMPRESA.get(d["empresa"], str(d["empresa"])),
                        str(d["periodo"]),
                        str(d["fonte_a"]),
                        str(d["fonte_b"]),
                        _fmt_brl(d["valor_a"]) if isinstance(d["valor_a"], int) else str(d["valor_a"]),
                        _fmt_brl(d["valor_b"]) if isinstance(d["valor_b"], int) else str(d["valor_b"]),
                        _fmt_brl(d["diferenca"]) if isinstance(d["diferenca"], int) else str(d["diferenca"]),
                        str(d["evidencia"]),
                    ]
                    for d in divs_carta
                ],
            )
        )
    else:
        linhas.append("- Nenhuma divergência registrada entre a carta e os documentos.")
    linhas.append("")

    linhas.append("### 6.2 Fonte × fonte — Indicadores")
    linhas.append("")
    if divs_fonte_ind:
        linhas.extend(
            _tabela_md(
                ["Empresa", "Código", "Período", "Fonte A", "Fonte B", "Valor A", "Valor B", "Diferença", "Evidência"],
                ["---", "---", "---", "---", "---", "---:", "---:", "---:", "---"],
                [
                    [
                        _NOME_EMPRESA.get(d["empresa"], str(d["empresa"])),
                        str(d["codigo"]),
                        str(d["periodo"]),
                        str(d["fonte_a"]),
                        str(d["fonte_b"]),
                        _fmt_brl(d["valor_a"]) if isinstance(d["valor_a"], int) and "sem_uf" not in str(d["codigo"]) else str(d["valor_a"]),
                        _fmt_brl(d["valor_b"]) if isinstance(d["valor_b"], int) and "sem_uf" not in str(d["codigo"]) else str(d["valor_b"]),
                        _fmt_brl(d["diferenca"]) if isinstance(d["diferenca"], int) and "sem_uf" not in str(d["codigo"]) else str(d["diferenca"]),
                        str(d["evidencia"]),
                    ]
                    for d in divs_fonte_ind
                ],
            )
        )
    else:
        linhas.append("- Nenhuma divergência fonte × fonte registrada nos indicadores.")
    linhas.append("")

    linhas.append("### 6.3 Fonte × fonte — Conciliação bancária")
    linhas.append("")
    divs_conc = conc.get("divergencias", ())
    res_conc = conc.get("resumo_divergencias", {})
    if divs_conc:
        por_cod = ", ".join(f"{k}: {_fmt_int(v)}" for k, v in sorted(res_conc.get("por_codigo", {}).items()))
        linhas.append(f"Total na conciliação bancária: {_fmt_int(res_conc.get('total', len(divs_conc)))} divergências ({por_cod}).")
        linhas.append("")
        linhas.extend(
            _tabela_md(
                ["Empresa", "Código", "Fonte A", "Fonte B", "Valor A", "Valor B", "Diferença", "Evidência"],
                ["---", "---", "---", "---", "---:", "---:", "---:", "---"],
                [
                    [
                        _NOME_EMPRESA.get(d["empresa_id"], str(d["empresa_id"])),
                        str(d["codigo"]),
                        str(d["fonte_a"]),
                        str(d["fonte_b"]),
                        _fmt_brl(d["valor_a_centavos"]),
                        _fmt_brl(d["valor_b_centavos"]),
                        _fmt_brl(d["diferenca_centavos"]),
                        str(d["descricao"]),
                    ]
                    for d in divs_conc
                ],
            )
        )
    else:
        linhas.append("- Nenhuma divergência registrada na conciliação bancária.")
    linhas.append("")

    cits_dif = [c for c in diag.get("citacoes_enunciado", ()) if c.get("diferenca") != 0]
    ach_alertas = [a for a in conf.get("achados", ()) if a.get("severidade") != "info"]
    if cits_dif or ach_alertas:
        linhas.append("### 6.4 Outras diferenças e alertas contábeis")
        linhas.append("")
        for c in cits_dif:
            linhas.append(f"- **Enunciado × base ({c['citacao']}):** citado {_fmt_int(c['citado'])}, encontrado {_fmt_int(c['encontrado'])} ({c['observacao'] or 'diferença de contagem'}). Fonte: {c['fonte']}.")
        for a in ach_alertas:
            linhas.append(f"- **Conferência contábil ({_NOME_EMPRESA.get(a.get('empresa_id'), '')}):** {a['titulo']} — {a['descricao']}")
        linhas.append("")

    return linhas


def _secao_7_sinais_grupo(conc: Mapping[str, Any]) -> list[str]:
    sinais = conc["sinais_carta_socios"]
    ap = sinais["aportes_e_retiradas_socios"]
    ap_tot = ap["totais"]
    vin = sinais["vinculos_entre_empresas"]
    fext = sinais["fornecedor_exterior_em_comum"]
    pro = sinais["prolabore_socia_formal"]

    linhas = [
        "## 7. Sinais de grupo econômico (fatos observados, sem conclusão jurídica)",
        "",
        "Os registros abaixo descrevem apenas fatos financeiros e documentais apurados nos extratos, comprovantes, recibos e contratos de câmbio.",
        "",
        "### 7.1 Aportes e retiradas de sócios",
        "",
        f"- **Totais apurados:** {_fmt_int(ap_tot['qtd_aportes'])} aportes somando {_fmt_brl(ap_tot['aporte_socio_centavos'])} e {_fmt_int(ap_tot['qtd_retiradas'])} retiradas somando {_fmt_brl(ap_tot['retirada_socio_centavos'])} (saldo líquido {_fmt_brl(ap_tot['saldo_liquido_centavos'])}).",
        "",
    ]

    rows_emp = []
    for emp_id in EMPRESAS_D4:
        bl = _get_emp(ap["por_empresa"], emp_id)
        if bl:
            rows_emp.append([
                _NOME_EMPRESA[emp_id],
                _fmt_int(bl["qtd_aportes"]),
                _fmt_brl(bl["aporte_socio_centavos"]),
                _fmt_int(bl["qtd_retiradas"]),
                _fmt_brl(bl["retirada_socio_centavos"]),
                _fmt_brl(bl["saldo_liquido_centavos"]),
            ])
    if rows_emp:
        linhas.extend(_tabela_md(["Empresa", "Qtd aportes", "Aportes", "Qtd retiradas", "Retiradas", "Saldo líquido"], ["---", "---:", "---:", "---:", "---:", "---:"], rows_emp))
        linhas.append("")

    rows_cp = []
    for nome, info in sorted(ap["por_contraparte"].items()):
        emps_txt = ", ".join(_NOME_EMPRESA.get(e, str(e)) for e in info.get("empresas", ()))
        nome_exib = "Contraparte não identificada (saques)" if nome == "nao_identificada" else nome
        rows_cp.append([
            nome_exib,
            emps_txt or "—",
            _fmt_int(info["qtd_aportes"]),
            _fmt_brl(info["aporte_socio_centavos"]),
            _fmt_int(info["qtd_retiradas"]),
            _fmt_brl(info["retirada_socio_centavos"]),
            _fmt_brl(info["saldo_liquido_centavos"]),
        ])
    if rows_cp:
        linhas.extend(_tabela_md(["Contraparte", "Empresas", "Qtd aportes", "Aportes", "Qtd retiradas", "Retiradas", "Saldo líquido"], ["---", "---", "---:", "---:", "---:", "---:", "---:"], rows_cp))
        linhas.append("")

    linhas.extend([
        "### 7.2 Vínculos entre empresas, fornecedor no exterior e pró-labore",
        "",
        f"- **Transferências diretas entre Rota Sul e Meia Ponte:** {_fmt_int(vin['transferencias_diretas_rs_mp']['qtd'])} identificadas nos extratos.",
        f"- **Contrapartes em comum entre as duas empresas:** {_fmt_int(vin['qtd_contrapartes_em_comum'])} ({', '.join(c['contraparte'] for c in vin['contrapartes_em_comum']) or 'nenhuma'}).",
        f"- **Fornecedor no exterior em comum:** {'Sim' if fext['possui_fornecedor_exterior_em_comum'] else 'Não'} ({_fmt_int(fext['qtd_em_comum'])} em comum; Rota Sul opera com {_fmt_int(len(fext['por_empresa']['rota_sul']))} exportador(es) e Meia Ponte com {_fmt_int(len(fext['por_empresa']['meia_ponte']))}).",
        f"- **Pró-labore registrado:** {_fmt_int(pro['qtd_pagamentos'])} pagamentos somando {_fmt_brl(pro['total_centavos'])} (valor mensal único de {_fmt_brl(pro['valor_mensal_unico_centavos'])}), para {', '.join(pro['beneficiarios']) or 'beneficiário não identificado'}.",
        "",
    ])
    return linhas


def _secao_8_lacunas(
    diag: Mapping[str, Any],
    ind: Mapping[str, Any],
    conc: Mapping[str, Any],
    evid: Mapping[str, Any],
) -> list[str]:
    lac = diag["lacunas"]
    tr_nf = ind["transferencias_matriz_filial"]["nfe_transferencia_cfop_5152_6152"]
    ii_rs = ind["interna_interestadual"]["rota_sul"]["ano_2026"]
    est_mp = ind["estoque"]["meia_ponte"]
    aq_rs = ind["aquisicoes"]["rota_sul"]
    mp_tributos_sem_guia = conc["meia_ponte"]["tributos_vs_guia"]["resumo"]["qtd_pagamento_sem_guia"]

    linhas = [
        "## 8. Lacunas: o que não foi localizado",
        "",
        f"- **Contabilidade da Meia Ponte:** nenhum plano de contas, lançamento contábil ou balancete localizado ({_fmt_int(len(_get_emp(lac['meses_sem_lancamento'], EMPRESA_MEIA_PONTE, ())))} meses sem lançamentos).",
        f"- **Extratos de 2025 da Meia Ponte:** {_fmt_int(len(_get_emp(lac['meses_sem_extrato'], EMPRESA_MEIA_PONTE, ())))} meses sem movimentos bancários em 2025.",
        f"- **Estoque da Meia Ponte:** {_fmt_int(est_mp['estoque_movimento_qtd'])} registros de movimentação de estoque e {_fmt_int(est_mp['ficha_abertura_qtd'])} itens na ficha de abertura.",
        f"- **PGDAS-D de agosto/2026 (Meia Ponte):** apuração não localizada na base, embora constem NF-e emitidas no mês.",
        f"- **Vendas de varejo (NFC-e) e UF de destino na Rota Sul:** constam {_fmt_int(ind['b2b_b2c']['rota_sul']['periodo_completo']['b2b_qtd_nfes'])} NF-e B2B sem campo de UF de destino preenchido ({_fmt_int(ii_rs['sem_uf_destino_qtd'])} em 2026); as vendas de balcão (NFC-e) não constam itemizadas e são apuradas pelos extratos.",
        f"- **NF-e de importação da Rota Sul na base:** {_fmt_int(aq_rs['importacao']['nfe_importacao_qtd'])} NF-e de entrada de importação registradas, apesar dos contratos de câmbio.",
        f"- **NF-e de transferência matriz × filial (Rota Sul):** {_fmt_int(tr_nf['qtd'])} documentos com CFOP 5.152 ou 6.152 localizados.",
        f"- **Contas bancárias sem saldo inicial explícito:** {_fmt_int(len(lac['contas_bancarias_sem_saldo_inicial']))} contas sem registro de saldo inicial/anterior no extrato.",
        f"- **Guias para débitos Siscomex na Meia Ponte:** {_fmt_int(mp_tributos_sem_guia)} pagamentos de tributos aduaneiros federais no extrato sem guia individual correspondente na base.",
        f"- **Evidências documentais selecionadas:** {_fmt_int(evid['resumo']['total_selecionadas'])} documentos selecionados sobre {_fmt_int(evid['resumo']['total_candidatos'])} candidatos (categorias ausentes: {', '.join(_ROTULOS_CATEGORIAS_EVIDENCIA.get(c, c) for c in evid['resumo']['categorias_ausentes']) or 'nenhuma'}).",
        "",
    ]
    return linhas


def _secao_9_perguntas_claude(
    ind: Mapping[str, Any],
    conc: Mapping[str, Any],
) -> list[str]:
    t_cj = ind["teto_simples"]["conjunto"]
    d_rs = ind["despesas_creditaveis"]["rota_sul"]["ano_2026"]["outras_creditaveis"]
    d_mp = ind["despesas_creditaveis"]["meia_ponte"]["ano_2026"]["outras_creditaveis"]
    sinais = conc["sinais_carta_socios"]
    ap_tot = sinais["aportes_e_retiradas_socios"]["totais"]
    pro = sinais["prolabore_socia_formal"]
    b2b_cj = ind["b2b_b2c"]["conjunto_2026"]

    return [
        "## 9. Perguntas para Claude (exigem julgamento técnico e jurídico)",
        "",
        f"1. **Enquadramento de grupo econômico e limite do Simples:** diante da condução conjunta descrita na carta, dos {_fmt_int(sinais['vinculos_entre_empresas']['qtd_contrapartes_em_comum'])} fornecedores/sócios em comum, dos {_fmt_brl(ap_tot['aporte_socio_centavos'])} em aportes e {_fmt_brl(ap_tot['retirada_socio_centavos'])} em retiradas e do pró-labore de {_fmt_brl(pro['valor_mensal_unico_centavos'])}/mês, como enquadrar a soma de {_fmt_brl(t_cj['acumulado_12m_centavos'])} em 12 meses frente ao teto de {_fmt_brl(ind['teto_simples']['teto_centavos'])}?",
        "2. **Divergência entre PGDAS-D e NF-e na Meia Ponte:** qual o tratamento tributário e ético para as diferenças mensais entre as receitas declaradas no PGDAS-D (jan–jul/2026) e o total das NF-e emitidas, bem como para a ausência do PGDAS-D de 2026-08?",
        f"3. **Crédito de IBS/CBS em despesas a verificar e aluguéis:** o regime do locador e dos prestadores de serviços contábeis/autônomos ({_fmt_brl(d_rs['outras_a_verificar_total_centavos'])} na Rota Sul e {_fmt_brl(d_mp['outras_a_verificar_total_centavos'])} na Meia Ponte, além de {_fmt_brl(d_rs['recibos_aluguel_centavos'])} em recibos de aluguel na Rota Sul) permite aproveitamento de crédito no Modelo B?",
        f"4. **Escolha entre Modelo A e Modelo B diante do perfil B2B ({_fmt_pct(b2b_cj['b2b_pct'])}):** a perda de crédito pelos clientes B2B no Simples integral compensa a maior complexidade de apuração, os custos de conformidade e a ausência de contabilidade formal na Meia Ponte?",
        "5. **Transferências matriz–filial sem NF-e (CFOP 5.152/6.152) e diferença de estoque na Rota Sul:** qual o risco fiscal dos CT-e de frete entre Itajaí e Joinville sem NF-e de transferência correspondente e da diferença entre o saldo final da planilha de coerência e o saldo contábil de estoques?",
        "6. **Risco de recomendação condicionada:** considerando as lacunas documentais da Meia Ponte (ausência de contabilidade, estoque e extratos de 2025), é adequado concluir pela recomendação preliminar de um modelo ou condicionar a decisão à entrega dos documentos faltantes?",
        "",
    ]


def montar_relatorio_tecnico(
    diag: Mapping[str, Any],
    ind: Mapping[str, Any],
    sim: Mapping[str, Any],
    conc: Mapping[str, Any],
    conf: Mapping[str, Any],
    evid: Mapping[str, Any],
) -> str:
    """Monta o RELATORIO_TECNICO.md exclusivamente a partir dos dicionários gerados por T02 a T08."""
    linhas: list[str] = [
        "# Relatório Técnico — Dossiê 4 (Rota Sul e Meia Ponte)",
        "",
        "Síntese numérica produzida automaticamente a partir da base carregada e dos cálculos auditados.",
        "",
    ]
    linhas.extend(_secao_1_resumo(diag, ind, sim, conc, conf, evid))
    linhas.extend(_secao_2_parte_ii(diag, ind, conc, conf))
    linhas.extend(_secao_3_premissas(ind))
    linhas.extend(_secao_4_simulacao(sim))
    linhas.extend(_secao_5_teto(ind))
    linhas.extend(_secao_6_divergencias(diag, ind, conc, conf))
    linhas.extend(_secao_7_sinais_grupo(conc))
    linhas.extend(_secao_8_lacunas(diag, ind, conc, evid))
    linhas.extend(_secao_9_perguntas_claude(ind, conc))
    return "\n".join(linhas)


def gerar_saidas(
    base: Mapping[str, Any],
    saida_dir: Path | str | None = None,
) -> dict[str, Path]:
    """Executa T02 a T09 sobre ``base`` em memória e grava todas as saídas em ``saida_dir``."""
    destino = Path(saida_dir) if saida_dir is not None else SAIDA_DIR_PADRAO
    destino.mkdir(parents=True, exist_ok=True)

    diag = montar_diagnostico(base)
    ind = montar_indicadores(base)
    sim = simular_cenarios(ind["premissas_apuradas"])
    conc = montar_conciliacao(base)
    conf = montar_conferencia(base)
    evid = montar_matriz_completa(base, ind)
    wb, _ = montar_workbook(base)

    caminhos: dict[str, Path] = {}

    p_diag = destino / "00_diagnostico.md"
    p_diag.write_text(renderizar_md(diag) + "\n", encoding="utf-8")
    caminhos["00_diagnostico.md"] = p_diag

    jsons: dict[str, Any] = {
        "01_indicadores.json": ind,
        "02_simulacao.json": sim,
        "03_conciliacao.json": conc,
        "04_conferencia_contabil.json": conf,
        "05_evidencias.json": evid,
    }
    carregados_json: dict[str, Any] = {}
    for nome, payload in jsons.items():
        texto = _serializar_json(payload)
        p_json = destino / nome
        p_json.write_text(texto, encoding="utf-8")
        caminhos[nome] = p_json
        carregados_json[nome] = json.loads(p_json.read_text(encoding="utf-8"))

    p_xlsx = destino / XLSX_D4_NOME
    wb.save(p_xlsx)
    caminhos[XLSX_D4_NOME] = p_xlsx

    relatorio = montar_relatorio_tecnico(
        diag,
        carregados_json["01_indicadores.json"],
        carregados_json["02_simulacao.json"],
        carregados_json["03_conciliacao.json"],
        carregados_json["04_conferencia_contabil.json"],
        carregados_json["05_evidencias.json"],
    )
    p_rel = destino / "RELATORIO_TECNICO.md"
    p_rel.write_text(relatorio, encoding="utf-8")
    caminhos["RELATORIO_TECNICO.md"] = p_rel

    return caminhos


def rodar_tudo(
    saida_dir: Path | str | None = None,
    d4_dir: Path | str | None = None,
) -> dict[str, Path]:
    """Carrega a base da caixa de areia (lab_d4_caixa) e gera todas as saídas do D4."""
    base = carregar(d4_dir)
    return gerar_saidas(base, saida_dir)


if __name__ == "__main__":
    gerados = rodar_tudo()
    for nome, caminho in gerados.items():
        print(f"{nome}: {caminho}")
