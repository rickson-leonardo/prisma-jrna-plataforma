"""Planilha aberta de Memoria de Calculo Fiscal do Dossie 3 (Rota Sul) no padrao DMA-PRISMA-2026-v3."""

from __future__ import annotations

import io
from copy import copy
from pathlib import Path
from typing import Any

import openpyxl

from sistema.erp.motor_contabil import FAIXAS_ANEXO_I, FAIXAS_ANEXO_II
from sistema.web.planilha_dossie2 import (
    FX,
    IN,
    TXT,
    _ajustar_impressao,
    _cell,
    _estilizar_cab_aba,
    _hdr,
    _p,
    _r,
)

XLSX_D3_NOME = "D3_Memoria_Calculo_Fiscal.xlsx"

CABECALHO_PARAMETROS = [
    "Categoria",
    "Código",
    "Descrição",
    "Alíquota %",
    "Norma",
    "Link",
    "Data consulta",
    "Status",
]

CABECALHO_AUDITORIA_NFSE = [
    "Tributo",
    "Base (R$)",
    "Alíquota",
    "Valor correto (R$)",
    "Informado (R$)",
    "Diferença (R$)",
]

CABECALHO_IMPORTACAO = [
    "DI",
    "Adição",
    "NCM",
    "VA (R$)",
    "Alíq. II",
    "II Recalc. (R$)",
    "II Decl. (R$)",
    "Dif. II (R$)",
    "Alíq. IPI",
    "IPI Recalc. (R$)",
    "IPI Decl. (R$)",
    "Dif. IPI (R$)",
    "Alíq. PIS",
    "PIS Recalc. (R$)",
    "PIS Decl. (R$)",
    "Dif. PIS (R$)",
    "Alíq. COFINS",
    "COFINS Recalc. (R$)",
    "COFINS Decl. (R$)",
    "Dif. COFINS (R$)",
    "Total Recalc. (R$)",
    "Total Decl. (R$)",
    "Dif. Total (R$)",
]

CABECALHO_ICMS_IMPORTACAO = [
    "DI",
    "VA + tributos (R$)",
    "Despesas aduaneiras (R$)",
    "Alíq. ICMS",
    "Base ICMS por dentro (R$)",
    "ICMS Recalc. (R$)",
    "Guia DARE-GO (R$)",
    "Dif. ICMS (R$)",
]

CABECALHO_ANEXO_I = [
    "Faixa",
    "RBT12 De (R$)",
    "RBT12 Até (R$)",
    "Alíquota Nominal",
    "Parcela a Deduzir (R$)",
]

CABECALHO_VENDAS_SIMPLES = [
    "Competência",
    "Receita Bruta (R$)",
    "RBT12 (R$)",
    "Faixa",
    "Alíq. Nominal",
    "Parcela a Deduzir (R$)",
    "Alíq. Efetiva",
    "DAS Recalculado (R$)",
    "DAS Declarado PGDAS-D (R$)",
    "Dif. Declarado (R$)",
    "DAS Guia (R$)",
    "Dif. Guia (R$)",
    "Receita Importados (R$)",
    "Alíq. Efetiva Anexo II",
    "DAS Segregado (R$)",
    "Dif. Segregado × Declarado (R$)",
]

CABECALHO_ICMS_ST = [
    "Competência",
    "UF destino",
    "NCM",
    "Valor (R$)",
    "IPI (R$)",
    "MVA original",
    "Alíq. interna UF",
    "Alíq. ICMS próprio",
    "BC ST (R$)",
    "ST devido (R$)",
    "ST destacado (R$)",
    "Diferença (R$)",
]

_TRIBUTOS_AUDITORIA_NFSE = ("IRRF", "CSLL", "PIS", "COFINS", "ISS")


def _montar_workbook_d3(d: dict[str, Any]) -> openpyxl.Workbook:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Parametros_Fiscais"

    r = _estilizar_cab_aba(
        ws,
        "PARÂMETROS FISCAIS — DOSSIÊ 3 (ROTA SUL)",
        "Alíquotas e normas de referência do setor fiscal",
        len(CABECALHO_PARAMETROS),
    )
    _hdr(ws, r, CABECALHO_PARAMETROS)
    r += 1

    linha_param: dict[str, int] = {}
    linha_param_cat: dict[tuple[str, str], int] = {}
    for p in d.get("parametros_fiscais", []):
        aliq = _p(p.get("aliquota_micro"))
        data_cons = p.get("data_consulta")
        data_txt = data_cons.isoformat() if hasattr(data_cons, "isoformat") else (str(data_cons) if data_cons else "—")
        cat_norm = str(p.get("categoria") or "").strip().lower()
        cod_norm = str(p.get("codigo") or "").strip().upper()
        if cod_norm and (cod_norm not in linha_param or cat_norm == "retencao_federal_in1234"):
            linha_param[cod_norm] = r
        if cat_norm and cod_norm:
            linha_param_cat[(cat_norm, cod_norm)] = r

        _cell(ws, r, 1, p.get("categoria") or "—", TXT, "txt")
        _cell(ws, r, 2, p.get("codigo") or "—", TXT, "txt", True)
        _cell(ws, r, 3, p.get("descricao") or "—", TXT, "txt")
        _cell(ws, r, 4, aliq, IN if aliq is not None else TXT, "pct" if aliq is not None else "txt")
        _cell(ws, r, 5, p.get("norma_citada") or "—", TXT, "txt")
        _cell(ws, r, 6, p.get("link_oficial") or "—", TXT, "txt")
        _cell(ws, r, 7, data_txt, TXT, "txt")
        _cell(ws, r, 8, p.get("status_validacao") or "—", TXT, "txt")
        r += 1

    end_par = r - 1
    _ajustar_impressao(ws, {1: 22, 2: 18, 3: 44, 4: 14, 5: 34, 6: 36, 7: 14, 8: 22})
    ws.oddFooter.left.text = "PRISMA JRNA · Rota Sul (Dossiê 3) · &F"

    ws_nfse = wb.create_sheet("Auditoria_NFSe")
    nfse_aud = d.get("nfse") or {}
    nfse_doc = nfse_aud.get("nfse") or {}
    resultado = nfse_aud.get("resultado") or {}
    bruto_c = nfse_doc.get("valor_bruto_centavos")
    if bruto_c is None:
        bruto_c = nfse_doc.get("valor_total_centavos")
    bruto_r = _r(bruto_c) if bruto_c is not None else 0.0

    ret_in = {str(k).upper(): int(v or 0) for k, v in (nfse_doc.get("retencoes_informadas") or {}).items()}
    if not ret_in and nfse_doc.get("tributos"):
        ret_in = {str(t.get("tributo") or "").upper(): int(t.get("valor_centavos") or 0) for t in nfse_doc["tributos"]}

    aliq_iss: float | None = None
    linhas_res = resultado.get("linhas") or []
    if len(linhas_res) >= 5 and linhas_res[4].get("correto") is not None:
        iss_correto_c = int(linhas_res[4]["correto"])
        aliq_iss = round(iss_correto_c / int(bruto_c), 6) if bruto_c else 0.0

    rn = _estilizar_cab_aba(
        ws_nfse,
        "AUDITORIA DA NFS-E (HORIZONTE) — MEMÓRIA DE RETENÇÕES",
        f"NFS-e {nfse_doc.get('numero') or '—'} · Prestador: {nfse_doc.get('prestador') or '—'}",
        len(CABECALHO_AUDITORIA_NFSE),
    )
    _hdr(ws_nfse, rn, CABECALHO_AUDITORIA_NFSE)
    rn += 1
    first_row = rn

    for idx, cod in enumerate(_TRIBUTOS_AUDITORIA_NFSE):
        rr = first_row + idx
        _cell(ws_nfse, rr, 1, cod, TXT, "txt", True)
        if idx == 0:
            _cell(ws_nfse, rr, 2, bruto_r, IN, "brl")
        else:
            _cell(ws_nfse, rr, 2, f"=B{first_row}", FX, "brl")

        if cod in linha_param:
            _cell(ws_nfse, rr, 3, f"=Parametros_Fiscais!D{linha_param[cod]}", FX, "pct")
        elif cod != "ISS" and end_par >= 6:
            _cell(
                ws_nfse,
                rr,
                3,
                f"=IFERROR(INDEX(Parametros_Fiscais!$D$6:$D${end_par},MATCH(A{rr},Parametros_Fiscais!$B$6:$B${end_par},0)),0)",
                FX,
                "pct",
            )
        else:
            _cell(ws_nfse, rr, 3, aliq_iss, IN if aliq_iss is not None else TXT, "pct" if aliq_iss is not None else "txt")

        _cell(ws_nfse, rr, 4, f"=ROUND(B{rr}*C{rr},2)", FX, "brl")
        _cell(ws_nfse, rr, 5, _r(ret_in.get(cod, 0)), IN, "brl")
        _cell(ws_nfse, rr, 6, f"=D{rr}-E{rr}", FX, "brl")

    last_row = first_row + len(_TRIBUTOS_AUDITORIA_NFSE) - 1
    tot_row = last_row + 1
    _cell(ws_nfse, tot_row, 1, "Total", TXT, "txt", True)
    _cell(ws_nfse, tot_row, 2, "—", TXT, "txt")
    _cell(ws_nfse, tot_row, 3, "—", TXT, "txt")
    _cell(ws_nfse, tot_row, 4, f"=SUM(D{first_row}:D{last_row})", FX, "brl", True)
    _cell(ws_nfse, tot_row, 5, f"=SUM(E{first_row}:E{last_row})", FX, "brl", True)
    _cell(ws_nfse, tot_row, 6, f"=SUM(F{first_row}:F{last_row})", FX, "brl", True)

    liq_row = tot_row + 1
    _cell(ws_nfse, liq_row, 1, "Líquido", TXT, "txt", True)
    _cell(ws_nfse, liq_row, 2, f"=B{first_row}", FX, "brl", True)
    _cell(ws_nfse, liq_row, 3, "—", TXT, "txt")
    _cell(ws_nfse, liq_row, 4, f"=B{first_row}-D{tot_row}", FX, "brl", True)
    _cell(ws_nfse, liq_row, 5, f"=B{first_row}-E{tot_row}", FX, "brl", True)
    _cell(ws_nfse, liq_row, 6, f"=D{liq_row}-E{liq_row}", FX, "brl", True)

    _ajustar_impressao(ws_nfse, {1: 16, 2: 16, 3: 14, 4: 18, 5: 18, 6: 18})
    ws_nfse.oddFooter.left.text = "PRISMA JRNA · Rota Sul (Dossiê 3) · &F"

    _montar_aba_importacao(wb, d, linha_param_cat)
    linhas_vs = _montar_aba_vendas_simples(wb, d)
    _montar_aba_icms_st(wb, d, linha_param_cat)
    _montar_aba_estrutura(wb, linha_param_cat)
    _montar_aba_simulacao(wb, d, linha_param_cat, linhas_vs)
    return wb


NCM_PNEU = "4011.40.00"

# Estrutura no formato da aba "Estrutura Tributária" do modelo do professor. A alíquota sai de Parametros_Fiscais.
_ESTRUTURA_IMPORTACAO = (
    ("Imposto de Importação (II)", "Entrada da mercadoria estrangeira no território nacional (registro da DI)",
     "Valor aduaneiro (mercadoria + frete + seguro até o porto de descarga)", ("ii", NCM_PNEU),
     "Decreto-Lei 37/1966, arts. 1º e 23; TEC"),
    ("IPI na importação", "Desembaraço aduaneiro", "Valor aduaneiro + II", ("ipi", NCM_PNEU),
     "RIPI (Decreto 7.212/2010), arts. 35, I, e 190, I, b; TIPI (Decreto 11.158/2022)"),
    ("PIS/Pasep-Importação", "Entrada de bens estrangeiros no território nacional", "Valor aduaneiro",
     ("pis_cofins_imp", f"PIS:{NCM_PNEU}"), "Lei 10.865/2004, arts. 3º, 4º, 7º, I, e 8º, § 5º (alíquota específica de pneus)"),
    ("Cofins-Importação", "Entrada de bens estrangeiros no território nacional", "Valor aduaneiro",
     ("pis_cofins_imp", f"COFINS:{NCM_PNEU}"), "Lei 10.865/2004, arts. 3º, 4º, 7º, I, e 8º, § 5º (alíquota específica de pneus)"),
    ("ICMS-importação", "Desembaraço aduaneiro",
     "Valor aduaneiro + II + IPI + IOF + PIS + Cofins + despesas aduaneiras (Siscomex, AFRMM), com o ICMS na própria base (por dentro)",
     ("icms", "GO_IMPORTACAO"), "LC 87/1996, arts. 12, IX, e 13, V e § 1º, I; RCTE-GO"),
)
_ESTRUTURA_VENDA = (
    ("DAS (Simples Nacional, Anexo II)", "Receita bruta mensal",
     "Receita da revenda de importados (importador equiparado a industrial)", "Alíquota efetiva do Anexo II (aba Vendas_Simples)",
     "LC 123/2006, art. 18, § 4º, II; Resolução CGSN 140/2018, art. 25, § 1º, II"),
    ("IPI na saída (equiparado a industrial)", "Saída do produto importado do estabelecimento importador",
     "Dentro do DAS (Anexo II); o optante não destaca IPI em DARF nem tem crédito do IPI da DI", "No DAS",
     "RIPI, art. 9º, I; LC 123/2006, arts. 13, IV, e 23"),
    ("PIS e Cofins", "Receita bruta", "Dentro do DAS. No regime normal seriam monofásicos no importador (Lei 10.485/2002, art. 5º); ver Dúvida 2 do Doc 09",
     "No DAS", "LC 123/2006, art. 13, V e VI"),
    ("ICMS próprio", "Saída da mercadoria", "Dentro do DAS; entra só como dedução no cálculo da ST",
     ("icms", "ALIQ_INTERNA:GO"), "LC 123/2006, art. 13, VII; RCTE-GO"),
    ("ICMS-ST (substituto: o importador)", "Saídas subsequentes até o consumidor final",
     "(Valor da operação + IPI) × (1 + MVA original) × alíquota interna − ICMS da operação própria",
     ("icms_st_mva", f"MVA:{NCM_PNEU}"), "Convênio ICMS 142/2018, cl. 11ª, § 1º, e Anexo XVI (CEST 16.003.00); RCTE-GO, Anexo VIII"),
)


def _aliq_estrutura(ws: Any, r: int, aliq: Any, linha_param_cat: dict[tuple[str, str], int]) -> None:
    if isinstance(aliq, tuple) and aliq in linha_param_cat:
        c = _cell(ws, r, 4, f"=Parametros_Fiscais!D{linha_param_cat[aliq]}", FX, "pct", True)
        c.number_format = "0.00%"
    else:
        _cell(ws, r, 4, aliq if isinstance(aliq, str) else "—", TXT, "txt")


def _montar_aba_estrutura(wb: openpyxl.Workbook, linha_param_cat: dict[tuple[str, str], int]) -> None:
    """Aba no formato "Estrutura Tributária" do modelo do professor, para o pneu de moto (NCM 4011.40.00)."""
    ws = wb.create_sheet("Estrutura_Tributaria")
    r = _estilizar_cab_aba(
        ws,
        "ESTRUTURA TRIBUTÁRIA — PNEU DE MOTO IMPORTADO (NCM 4011.40.00)",
        "Modelo do professor (aba \"Estrutura Tributária\") aplicado à Rota Sul, optante do Simples · alíquotas ligadas a Parametros_Fiscais",
        5,
    )
    for titulo, linhas in (("NACIONALIZAÇÃO (importação direta)", _ESTRUTURA_IMPORTACAO),
                           ("VENDA PELA IMPORTADORA OPTANTE DO SIMPLES", _ESTRUTURA_VENDA)):
        _cell(ws, r, 1, titulo, TXT, "txt", True)
        r += 1
        _hdr(ws, r, ["Tributo", "Fato gerador", "Base de cálculo", "Alíquota", "Base legal"], freezes=False)
        r += 1
        for trib, fato, base, aliq, lei in linhas:
            _cell(ws, r, 1, trib, TXT, "txt", True)
            _cell(ws, r, 2, fato, TXT, "txt")
            _cell(ws, r, 3, base, TXT, "txt")
            _aliq_estrutura(ws, r, aliq, linha_param_cat)
            _cell(ws, r, 5, lei, TXT, "txt")
            r += 1
        r += 1
    _cell(ws, r, 1, "Valor aduaneiro: valor de transação (preço pago ou a pagar) mais transporte até o porto de descarga, "
          "gastos de carga, descarga e manuseio e seguro (Acordo de Valoração Aduaneira; Regulamento Aduaneiro, art. 77).", TXT, "txt")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5)
    ws.row_dimensions[r].height = 30
    _ajustar_impressao(ws, {1: 30, 2: 36, 3: 52, 4: 14, 5: 46})
    ws.oddFooter.left.text = "PRISMA JRNA · Rota Sul (Dossiê 3) · &F"


def _competencia_mm_aaaa(data: Any) -> str:
    txt = data.isoformat() if hasattr(data, "isoformat") else str(data or "")
    return f"{txt[5:7]}/{txt[:4]}" if len(txt) >= 7 and txt[4] == "-" else txt


def _montar_aba_simulacao(
    wb: openpyxl.Workbook,
    d: dict[str, Any],
    linha_param_cat: dict[tuple[str, str], int],
    linhas_vs: dict[str, int],
) -> None:
    """Uma unidade do pneu, da importação à venda com ST (modelo do professor, aba "Produto A")."""
    sim = d.get("simulacao") or {}
    ent, ven = sim.get("entrada"), sim.get("venda")
    chaves = [("ii", NCM_PNEU), ("ipi", NCM_PNEU), ("pis_cofins_imp", f"PIS:{NCM_PNEU}"),
              ("pis_cofins_imp", f"COFINS:{NCM_PNEU}"), ("icms", "GO_IMPORTACAO")]
    if not ent or any(k not in linha_param_cat for k in chaves):
        return
    par = {k: f"Parametros_Fiscais!D{linha_param_cat[k]}" for k in chaves}

    ws = wb.create_sheet("Simulacao_Produto")
    r = _estilizar_cab_aba(
        ws,
        f"SIMULAÇÃO DE UMA UNIDADE — {sim.get('codigo') or ''} (NCM {NCM_PNEU})",
        "Modelo do professor (aba \"Produto A\") com dados reais do acervo · optante do Simples: tributos da importação são custo, sem crédito",
        4,
    )

    def linha(rotulo: str, val: Any, tipo: str = FX, fmt: str = "brl", col: int = 2, bold: bool = False) -> int:
        nonlocal r
        _cell(ws, r, 1, rotulo, TXT, "txt", bold)
        _cell(ws, r, col, val, tipo, fmt, bold)
        r += 1
        return r - 1

    _cell(ws, r, 1, "DADOS DA IMPORTAÇÃO (NF-e de entrada e DI)", TXT, "txt", True)
    r += 1
    linha("DI", f"{ent.get('numero_di')} de {_competencia_mm_aaaa(ent.get('data_registro'))}", TXT, "txt")
    q = linha("Quantidade do item na DI (un.)", int(ent.get("quantidade_micro") or 0) / 1_000_000, IN, "int")
    va = linha("Valor aduaneiro do item (R$)", _r(ent.get("valor_total_centavos")), IN)
    va_di = linha("Valor aduaneiro total da DI (R$)", _r(ent.get("va_di_centavos")), IN)
    desp = linha("Despesas aduaneiras da DI: IOF, Siscomex e AFRMM (R$)", _r(ent.get("despesas_di_centavos")), IN)
    vau = linha("Valor aduaneiro unitário (R$)", f"=ROUND(B{va}/B{q},2)", bold=True)
    despu = linha("Despesas aduaneiras rateadas por unidade, pelo valor aduaneiro (R$)", f"=ROUND(B{desp}*B{va}/B{va_di}/B{q},2)")
    r += 1

    _cell(ws, r, 1, "IMPORTAÇÃO — POR UNIDADE", TXT, "txt", True)
    r += 1
    _hdr(ws, r, ["Tributo", "Base de cálculo (R$)", "Alíquota", "Valor (R$)"], freezes=False)
    r += 1
    r_ii = r
    for nome, base, k in (
        ("Imposto de Importação (II)", f"=B{vau}", chaves[0]),
        ("IPI", f"=B{vau}+D{r_ii}", chaves[1]),
        ("PIS-Importação", f"=B{vau}", chaves[2]),
        ("Cofins-Importação", f"=B{vau}", chaves[3]),
    ):
        _cell(ws, r, 1, nome, TXT, "txt")
        _cell(ws, r, 2, base, FX, "brl")
        _cell(ws, r, 3, f"={par[k]}", FX, "pct").number_format = "0.00%"
        _cell(ws, r, 4, f"=ROUND(B{r}*C{r},2)", FX, "brl")
        r += 1
    _cell(ws, r, 1, "ICMS-importação (por dentro, com as despesas aduaneiras)", TXT, "txt")
    _cell(ws, r, 2, f"=ROUND((B{vau}+SUM(D{r_ii}:D{r - 1})+B{despu})/(1-C{r}),2)", FX, "brl")
    _cell(ws, r, 3, f"={par[chaves[4]]}", FX, "pct").number_format = "0.00%"
    _cell(ws, r, 4, f"=ROUND(B{r}*C{r},2)", FX, "brl")
    r_icms = r
    r += 1
    tot_imp = linha("Total dos tributos da importação", f"=SUM(D{r_ii}:D{r_icms})", col=4, bold=True)
    custo = linha("Custo unitário da mercadoria (valor aduaneiro + despesas + tributos; sem crédito)",
                  f"=B{vau}+B{despu}+D{tot_imp}", col=4, bold=True)
    r += 1

    if not ven or ("icms_st_mva", f"MVA:{NCM_PNEU}") not in linha_param_cat or ("icms", "ALIQ_INTERNA:GO") not in linha_param_cat:
        _ajustar_impressao(ws, {1: 62, 2: 22, 3: 14, 4: 18})
        ws.oddFooter.left.text = "PRISMA JRNA · Rota Sul (Dossiê 3) · &F"
        return
    mva = f"Parametros_Fiscais!D{linha_param_cat[('icms_st_mva', f'MVA:{NCM_PNEU}')]}"
    aliq_go = f"Parametros_Fiscais!D{linha_param_cat[('icms', 'ALIQ_INTERNA:GO')]}"
    comp = _competencia_mm_aaaa(ven.get("data_emissao"))

    _cell(ws, r, 1, "DADOS DA VENDA (NF-e de venda em GO a contribuinte, CFOP 5.403)", TXT, "txt", True)
    r += 1
    linha("NF-e de venda", f"{ven.get('numero')} de {ven.get('data_emissao')}", TXT, "txt")
    qv = linha("Quantidade do item (un.)", int(ven.get("quantidade_micro") or 0) / 1_000_000, IN, "int")
    vv = linha("Valor do item (R$)", _r(ven.get("valor_total_centavos")), IN)
    iv = linha("IPI destacado no item (R$)", _r(ven.get("ipi_centavos")), IN)
    sv = linha("ICMS-ST destacado no item (R$)", _r(ven.get("st_centavos")), IN)
    pu = linha("Preço de venda unitário (R$)", f"=ROUND(B{vv}/B{qv},2)", bold=True)
    ipu = linha("IPI destacado por unidade (R$)", f"=ROUND(B{iv}/B{qv},2)")
    stu = linha("ICMS-ST destacado por unidade (R$)", f"=ROUND(B{sv}/B{qv},2)")
    r += 1

    _cell(ws, r, 1, "VENDA — POR UNIDADE", TXT, "txt", True)
    r += 1
    _hdr(ws, r, ["Cálculo", "Base de cálculo (R$)", "Alíquota / MVA", "Valor (R$)"], freezes=False)
    r += 1
    _cell(ws, r, 1, "Base da ST = (preço + IPI) × (1 + MVA original)", TXT, "txt")
    _cell(ws, r, 2, f"=ROUND((B{pu}+B{ipu})*(1+C{r}),2)", FX, "brl")
    _cell(ws, r, 3, f"={mva}", FX, "pct").number_format = "0.00%"
    r_bc = r
    r += 1
    _cell(ws, r, 1, "ICMS-ST total sobre a base", TXT, "txt")
    _cell(ws, r, 2, f"=B{r_bc}", FX, "brl")
    _cell(ws, r, 3, f"={aliq_go}", FX, "pct").number_format = "0.00%"
    _cell(ws, r, 4, f"=ROUND(B{r}*C{r},2)", FX, "brl")
    r_tot = r
    r += 1
    _cell(ws, r, 1, "(−) ICMS da operação própria", TXT, "txt")
    _cell(ws, r, 2, f"=B{pu}", FX, "brl")
    _cell(ws, r, 3, f"={aliq_go}", FX, "pct").number_format = "0.00%"
    _cell(ws, r, 4, f"=ROUND(B{r}*C{r},2)", FX, "brl")
    r_prop = r
    r += 1
    st_lei = linha("ICMS-ST a reter pela lei", f"=MAX(D{r_tot}-D{r_prop},0)", col=4, bold=True)
    linha("ICMS-ST destacado na NF-e", f"=B{stu}", col=4)
    linha("Diferença por unidade (lei − nota) — achado V-01", f"=D{st_lei}-B{stu}", col=4, bold=True)
    r_das = None
    if comp in linhas_vs:
        _cell(ws, r, 1, f"DAS da venda — Anexo II de {comp} (inclui IPI, PIS, Cofins e ICMS próprio)", TXT, "txt")
        _cell(ws, r, 2, f"=B{pu}", FX, "brl")
        _cell(ws, r, 3, f"=Vendas_Simples!N{linhas_vs[comp]}", FX, "pct").number_format = "0.00%"
        _cell(ws, r, 4, f"=ROUND(B{r}*C{r},2)", FX, "brl")
        r_das = r
        r += 1
    r += 1

    _cell(ws, r, 1, "RESULTADO POR UNIDADE (sem a ST, que é cobrada do comprador)", TXT, "txt", True)
    r += 1
    linha("Preço de venda", f"=B{pu}", col=4)
    linha("(−) Custo unitário da mercadoria", f"=D{custo}", col=4)
    if r_das is not None:
        linha("(−) DAS da venda", f"=D{r_das}", col=4)
        linha("Margem bruta por unidade", f"=D{r - 3}-D{r - 2}-D{r - 1}", col=4, bold=True)
    else:
        linha("Margem bruta por unidade", f"=D{r - 2}-D{r - 1}", col=4, bold=True)
    r += 1

    _cell(ws, r, 1, "REFERÊNCIA — REGIME NORMAL (modelo do professor; não se aplica ao optante)", TXT, "txt", True)
    r += 1
    for nome in ("PIS monofásico na venda pelo importador", "Cofins monofásica na venda pelo importador"):
        _cell(ws, r, 1, nome, TXT, "txt")
        _cell(ws, r, 2, f"=B{pu}", FX, "brl")
        _cell(ws, r, 3, 0.02 if nome.startswith("PIS") else 0.095, IN, "pct").number_format = "0.00%"
        _cell(ws, r, 4, f"=ROUND(B{r}*C{r},2)", FX, "brl")
        r += 1
    _cell(ws, r, 1, "Lei 10.485/2002, art. 5º. No Simples, PIS e Cofins estão dentro do DAS; se o regime monofásico "
          "alcançar o importador optante, a receita sai da base desses tributos no DAS (Dúvida 2, Doc 09).", TXT, "txt")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4)
    ws.row_dimensions[r].height = 30

    _ajustar_impressao(ws, {1: 62, 2: 22, 3: 14, 4: 18})
    ws.oddFooter.left.text = "PRISMA JRNA · Rota Sul (Dossiê 3) · &F"


def _montar_aba_icms_st(
    wb: openpyxl.Workbook,
    d: dict[str, Any],
    linha_param_cat: dict[tuple[str, str], int],
) -> None:
    """ICMS-ST item a item, com a regra de motor_fiscal.calcular_st_item (MVA original do optante)."""
    vendas = d.get("vendas") or {}
    itens = vendas.get("itens_st") or []
    if not itens:
        return
    r_mva = {cod[4:].replace(".", ""): r for (cat, cod), r in linha_param_cat.items()
             if cat == "icms_st_mva" and cod.startswith("MVA:")}
    r_uf = {cod.split(":", 1)[1]: r for (cat, cod), r in linha_param_cat.items()
            if cat == "icms" and cod.startswith("ALIQ_INTERNA:")}
    r_inter = linha_param_cat.get(("icms", "ALIQ_INTERESTADUAL:IMPORTADO"))
    uf_origem = str(vendas.get("uf_origem_st") or "GO")

    ws = wb.create_sheet("ICMS_ST")
    r = _estilizar_cab_aba(
        ws,
        "ICMS-ST NAS VENDAS — MEMÓRIA ITEM A ITEM",
        "BC = (valor + IPI) × (1 + MVA original); ST = BC × alíq. interna da UF − valor × alíq. própria "
        "(interestadual de importado fora de GO) · Conv. ICMS 142/2018, cl. 11ª, § 1º, e cl. 13ª, § 1º",
        len(CABECALHO_ICMS_ST),
    )
    _hdr(ws, r, CABECALHO_ICMS_ST)
    r += 1
    ini = r
    for it in itens:
        ncm = str(it.get("tipo_produto") or "")
        uf = str(it.get("uf_destino") or "")
        # Mesmo filtro do motor: produto com MVA cadastrada, destinatário contribuinte e UF com alíquota.
        if ncm not in r_mva or not it.get("contribuinte") or uf not in r_uf or (uf != uf_origem and r_inter is None):
            continue
        _cell(ws, r, 1, str(it.get("competencia") or "—"), TXT, "txt", True)
        _cell(ws, r, 2, uf, TXT, "txt")
        _cell(ws, r, 3, f"{ncm[:4]}.{ncm[4:6]}.{ncm[6:]}" if len(ncm) == 8 else ncm, TXT, "txt")
        _cell(ws, r, 4, _r(it.get("valor_centavos")), IN, "brl")
        _cell(ws, r, 5, _r(it.get("ipi_centavos")), IN, "brl")
        _cell(ws, r, 6, f"=Parametros_Fiscais!D{r_mva[ncm]}", FX, "pct")
        _cell(ws, r, 7, f"=Parametros_Fiscais!D{r_uf[uf]}", FX, "pct")
        _cell(ws, r, 8, f"=G{r}" if uf == uf_origem else f"=Parametros_Fiscais!D{r_inter}", FX, "pct")
        _cell(ws, r, 9, f"=ROUND((D{r}+E{r})*(1+F{r}),2)", FX, "brl")
        _cell(ws, r, 10, f"=MAX(ROUND(I{r}*G{r}-D{r}*H{r},2),0)", FX, "brl", True)
        _cell(ws, r, 11, _r(it.get("st_centavos")), IN, "brl")
        _cell(ws, r, 12, f"=J{r}-K{r}", FX, "brl")
        r += 1
    if r == ini:
        return
    fim = r - 1
    _cell(ws, r, 1, "Total", TXT, "txt", True)
    for col in (2, 3, 6, 7, 8):
        _cell(ws, r, col, "—", TXT, "txt")
    for col, ltr in ((4, "D"), (5, "E"), (9, "I"), (10, "J"), (11, "K"), (12, "L")):
        _cell(ws, r, col, f"=SUM({ltr}{ini}:{ltr}{fim})", FX, "brl", True)
    tot = r
    r += 2
    # Separação dos achados do Doc 06: V-01 (notas com ST, retido a menor) e V-02 (notas sem ST retida).
    _cell(ws, r, 1, "Notas com ST: devido − destacado (V-01)", TXT, "txt", True)
    _cell(ws, r, 12, f'=SUMIF(K{ini}:K{fim},">0",L{ini}:L{fim})', FX, "brl", True)
    r += 1
    _cell(ws, r, 1, "Notas sem ST retida: ST devido (V-02)", TXT, "txt", True)
    _cell(ws, r, 12, f'=SUMIF(K{ini}:K{fim},0,J{ini}:J{fim})', FX, "brl", True)
    totais = (vendas.get("st") or {}).get("totais") or {}
    if totais.get("devido_centavos") is not None:
        r += 2
        _cell(ws, r, 1, "Motor (Doc 06): ST devido", TXT, "txt", True)
        _cell(ws, r, 10, _r(totais["devido_centavos"]), IN, "brl")
        _cell(ws, r, 12, f"=J{tot}-J{r}", FX, "brl", True)
        r += 1
        _cell(ws, r, 1, "Motor (Doc 06): ST destacado", TXT, "txt", True)
        _cell(ws, r, 11, _r(totais["destacado_centavos"]), IN, "brl")
        _cell(ws, r, 12, f"=K{tot}-K{r}", FX, "brl", True)

    _ajustar_impressao(ws, {1: 14, 2: 10, 3: 14, 4: 16, 5: 14, 6: 12, 7: 12, 8: 12, 9: 16, 10: 16, 11: 16, 12: 16})
    ws.oddFooter.left.text = "PRISMA JRNA · Rota Sul (Dossiê 3) · &F"


def _montar_aba_importacao(
    wb: openpyxl.Workbook,
    d: dict[str, Any],
    linha_param_cat: dict[tuple[str, str], int],
) -> None:
    ws_imp = wb.create_sheet("Importacao")
    ri = _estilizar_cab_aba(
        ws_imp,
        "CÁLCULO DOS TRIBUTOS NA IMPORTAÇÃO — MEMÓRIA POR DI E ADIÇÃO",
        "II, IPI em cascata (VA+II), PIS/COFINS-Importação e ICMS 'por dentro' com IOF, Siscomex e AFRMM da DI na base",
        len(CABECALHO_IMPORTACAO),
    )
    _hdr(ws_imp, ri, CABECALHO_IMPORTACAO)
    ri += 1
    first_imp = ri

    imp_data = d.get("importacao") or {}
    dis_lista = imp_data.get("dis") or []
    faixas_di: list[tuple[str, int, int, int | None]] = []

    for item in dis_lista:
        di = item.get("di") or {}
        res = item.get("resultado") or {}
        adicoes = res.get("adicoes") or []
        numero_di = str(di.get("numero_di") or "—")
        di_start = ri

        for ad in adicoes:
            ncm = str(ad.get("ncm") or "").strip()
            ncm_up = ncm.upper()
            decl = ad.get("declarado") or {}

            r_ii = linha_param_cat.get(("ii", ncm_up))
            r_ipi = linha_param_cat.get(("ipi", ncm_up))
            r_pis = linha_param_cat.get(("pis_cofins_imp", f"PIS:{ncm_up}"))
            r_cof = linha_param_cat.get(("pis_cofins_imp", f"COFINS:{ncm_up}"))

            _cell(ws_imp, ri, 1, numero_di, TXT, "txt", True)
            _cell(ws_imp, ri, 2, str(ad.get("numero_adicao") or "—"), TXT, "txt")
            _cell(ws_imp, ri, 3, ncm or "—", TXT, "txt")
            _cell(ws_imp, ri, 4, _r(ad.get("va_centavos")), IN, "brl")

            # II: cols 5..8 (E, F, G, H)
            if r_ii is not None:
                _cell(ws_imp, ri, 5, f"=Parametros_Fiscais!D{r_ii}", FX, "pct")
                _cell(ws_imp, ri, 6, f"=ROUND(D{ri}*E{ri},2)", FX, "brl")
                _cell(ws_imp, ri, 7, _r(decl.get("ii", 0)), IN, "brl")
                _cell(ws_imp, ri, 8, f"=F{ri}-G{ri}", FX, "brl")
            else:
                _cell(ws_imp, ri, 5, "—", TXT, "txt")
                _cell(ws_imp, ri, 6, "—", TXT, "txt")
                _cell(ws_imp, ri, 7, _r(decl.get("ii", 0)), IN, "brl")
                _cell(ws_imp, ri, 8, "—", TXT, "txt")

            # IPI (sobre VA + II): cols 9..12 (I, J, K, L)
            if r_ipi is not None:
                _cell(ws_imp, ri, 9, f"=Parametros_Fiscais!D{r_ipi}", FX, "pct")
            else:
                _cell(ws_imp, ri, 9, "—", TXT, "txt")
            if r_ii is not None and r_ipi is not None:
                _cell(ws_imp, ri, 10, f"=ROUND((D{ri}+F{ri})*I{ri},2)", FX, "brl")
                _cell(ws_imp, ri, 11, _r(decl.get("ipi", 0)), IN, "brl")
                _cell(ws_imp, ri, 12, f"=J{ri}-K{ri}", FX, "brl")
            else:
                _cell(ws_imp, ri, 10, "—", TXT, "txt")
                _cell(ws_imp, ri, 11, _r(decl.get("ipi", 0)), IN, "brl")
                _cell(ws_imp, ri, 12, "—", TXT, "txt")

            # PIS-Imp.: cols 13..16 (M, N, O, P)
            if r_pis is not None:
                _cell(ws_imp, ri, 13, f"=Parametros_Fiscais!D{r_pis}", FX, "pct")
                _cell(ws_imp, ri, 14, f"=ROUND(D{ri}*M{ri},2)", FX, "brl")
                _cell(ws_imp, ri, 15, _r(decl.get("pis", 0)), IN, "brl")
                _cell(ws_imp, ri, 16, f"=N{ri}-O{ri}", FX, "brl")
            else:
                _cell(ws_imp, ri, 13, "—", TXT, "txt")
                _cell(ws_imp, ri, 14, "—", TXT, "txt")
                _cell(ws_imp, ri, 15, _r(decl.get("pis", 0)), IN, "brl")
                _cell(ws_imp, ri, 16, "—", TXT, "txt")

            # COFINS-Imp.: cols 17..20 (Q, R, S, T)
            if r_cof is not None:
                _cell(ws_imp, ri, 17, f"=Parametros_Fiscais!D{r_cof}", FX, "pct")
                _cell(ws_imp, ri, 18, f"=ROUND(D{ri}*Q{ri},2)", FX, "brl")
                _cell(ws_imp, ri, 19, _r(decl.get("cofins", 0)), IN, "brl")
                _cell(ws_imp, ri, 20, f"=R{ri}-S{ri}", FX, "brl")
            else:
                _cell(ws_imp, ri, 17, "—", TXT, "txt")
                _cell(ws_imp, ri, 18, "—", TXT, "txt")
                _cell(ws_imp, ri, 19, _r(decl.get("cofins", 0)), IN, "brl")
                _cell(ws_imp, ri, 20, "—", TXT, "txt")

            # Totais federais da adicao: cols 21..23 (U, V, W)
            if all(x is not None for x in (r_ii, r_ipi, r_pis, r_cof)):
                _cell(ws_imp, ri, 21, f"=F{ri}+J{ri}+N{ri}+R{ri}", FX, "brl", True)
            else:
                _cell(ws_imp, ri, 21, "—", TXT, "txt")
            _cell(ws_imp, ri, 22, f"=G{ri}+K{ri}+O{ri}+S{ri}", FX, "brl", True)
            if all(x is not None for x in (r_ii, r_ipi, r_pis, r_cof)):
                _cell(ws_imp, ri, 23, f"=U{ri}-V{ri}", FX, "brl", True)
            else:
                _cell(ws_imp, ri, 23, "—", TXT, "txt")
            ri += 1

        if ri > di_start:
            icms_guia_c = (res.get("icms") or {}).get("guia_centavos")
            despesas_c = int((res.get("totais") or {}).get("despesas_centavos") or 0)
            faixas_di.append((numero_di, di_start, ri - 1, icms_guia_c, despesas_c))

    if ri > first_imp:
        last_imp = ri - 1
        _cell(ws_imp, ri, 1, "Total Geral", TXT, "txt", True)
        _cell(ws_imp, ri, 2, "—", TXT, "txt")
        _cell(ws_imp, ri, 3, "—", TXT, "txt")
        for col_idx, col_ltr in (
            (4, "D"), (6, "F"), (7, "G"), (8, "H"),
            (10, "J"), (11, "K"), (12, "L"),
            (14, "N"), (15, "O"), (16, "P"),
            (18, "R"), (19, "S"), (20, "T"),
            (21, "U"), (22, "V"), (23, "W"),
        ):
            _cell(ws_imp, ri, col_idx, f"=SUM({col_ltr}{first_imp}:{col_ltr}{last_imp})", FX, "brl", True)
        for col_pct in (5, 9, 13, 17):
            _cell(ws_imp, ri, col_pct, "—", TXT, "txt")
        ri += 2

        _hdr(ws_imp, ri, CABECALHO_ICMS_IMPORTACAO, freezes=False)
        ri += 1
        r_icms = linha_param_cat.get(("icms", "GO_IMPORTACAO"))
        for numero_di, di_ini, di_fim, icms_guia_c, despesas_c in faixas_di:
            _cell(ws_imp, ri, 1, numero_di, TXT, "txt", True)
            _cell(
                ws_imp,
                ri,
                2,
                f"=SUM(D{di_ini}:D{di_fim})+SUM(F{di_ini}:F{di_fim})+SUM(J{di_ini}:J{di_fim})+SUM(N{di_ini}:N{di_fim})+SUM(R{di_ini}:R{di_fim})",
                FX,
                "brl",
            )
            # IOF, Siscomex e AFRMM da DI entram na base do ICMS (LC 87/1996, art. 13, V, "e").
            _cell(ws_imp, ri, 3, _r(despesas_c), IN, "brl")
            if r_icms is not None:
                _cell(ws_imp, ri, 4, f"=Parametros_Fiscais!D{r_icms}", FX, "pct")
                _cell(ws_imp, ri, 5, f"=ROUND((B{ri}+C{ri})/(1-D{ri}),2)", FX, "brl")
                _cell(ws_imp, ri, 6, f"=ROUND(E{ri}*D{ri},2)", FX, "brl", True)
            else:
                _cell(ws_imp, ri, 4, "—", TXT, "txt")
                _cell(ws_imp, ri, 5, "—", TXT, "txt")
                _cell(ws_imp, ri, 6, "—", TXT, "txt")
            if icms_guia_c is not None:
                _cell(ws_imp, ri, 7, _r(icms_guia_c), IN, "brl")
            else:
                _cell(ws_imp, ri, 7, "—", TXT, "txt")
            if r_icms is not None and icms_guia_c is not None:
                _cell(ws_imp, ri, 8, f"=F{ri}-G{ri}", FX, "brl", True)
            else:
                _cell(ws_imp, ri, 8, "—", TXT, "txt")
            ri += 1

    _ajustar_impressao(
        ws_imp,
        {
            1: 16, 2: 10, 3: 14, 4: 16,
            5: 12, 6: 15, 7: 15, 8: 14,
            9: 12, 10: 15, 11: 15, 12: 14,
            13: 12, 14: 15, 15: 15, 16: 14,
            17: 13, 18: 16, 19: 16, 20: 14,
            21: 16, 22: 16, 23: 15,
        },
    )
    ws_imp.oddFooter.left.text = "PRISMA JRNA · Rota Sul (Dossiê 3) · &F"


def _montar_aba_vendas_simples(wb: openpyxl.Workbook, d: dict[str, Any]) -> dict[str, int]:
    """Monta a aba e devolve a linha de cada competência (para a Simulacao_Produto buscar a alíquota do Anexo II)."""
    linhas: dict[str, int] = {}
    ws_vs = wb.create_sheet("Vendas_Simples")
    rv = _estilizar_cab_aba(
        ws_vs,
        "VENDAS: SIMPLES NACIONAL (ANEXO I) — MEMÓRIA DE CÁLCULO",
        "LC 123/2006, Anexo I (Comércio) · alíquota efetiva = (RBT12 × alíquota nominal − parcela a deduzir) ÷ RBT12",
        len(CABECALHO_VENDAS_SIMPLES),
    )

    _hdr(ws_vs, rv, CABECALHO_ANEXO_I, freezes=False)
    rv += 1
    anexo_ini = rv
    prev_lim = 0
    for idx, (lim_c, aliq_nom, pd_c) in enumerate(FAIXAS_ANEXO_I, start=1):
        de_c = 0 if idx == 1 else prev_lim + 1
        _cell(ws_vs, rv, 1, idx, TXT, "int", True)
        _cell(ws_vs, rv, 2, _r(de_c), IN, "brl")
        _cell(ws_vs, rv, 3, _r(lim_c), IN, "brl")
        _cell(ws_vs, rv, 4, float(aliq_nom), IN, "pct")
        _cell(ws_vs, rv, 5, _r(pd_c), IN, "brl")
        prev_lim = lim_c
        rv += 1
    anexo_fim = rv - 1

    # Anexo II ao lado (colunas G..K): revenda de importados pelo importador equiparado a industrial
    # (LC 123/2006, art. 18, § 4º, II; Res. CGSN 140/2018, art. 25, § 1º, II).
    for j, h in enumerate(["Faixa Anexo II", *CABECALHO_ANEXO_I[1:]], start=7):
        c = ws_vs.cell(anexo_ini - 1, j, h)
        modelo = ws_vs.cell(anexo_ini - 1, 3)
        c.font, c.fill, c.alignment = copy(modelo.font), copy(modelo.fill), copy(modelo.alignment)
    prev_lim = 0
    for idx, (lim_c, aliq_nom, pd_c) in enumerate(FAIXAS_ANEXO_II, start=1):
        rr = anexo_ini + idx - 1
        _cell(ws_vs, rr, 7, idx, TXT, "int", True)
        _cell(ws_vs, rr, 8, _r(0 if idx == 1 else prev_lim + 1), IN, "brl")
        _cell(ws_vs, rr, 9, _r(lim_c), IN, "brl")
        _cell(ws_vs, rr, 10, float(aliq_nom), IN, "pct")
        _cell(ws_vs, rr, 11, _r(pd_c), IN, "brl")
        prev_lim = lim_c

    rv += 1
    _hdr(ws_vs, rv, CABECALHO_VENDAS_SIMPLES, freezes=False)
    rv += 1
    comp_ini = rv

    vendas = d.get("vendas") or {}
    competencias = vendas.get("competencias") or []
    for c in competencias:
        _cell(ws_vs, rv, 1, str(c.get("competencia") or "—"), TXT, "txt", True)
        _cell(ws_vs, rv, 2, _r(c.get("receita_centavos")), IN, "brl")
        _cell(ws_vs, rv, 3, _r(c.get("rbt12_centavos")), IN, "brl")
        _cell(ws_vs, rv, 4, f"=INDEX($A${anexo_ini}:$A${anexo_fim},MATCH(C{rv},$B${anexo_ini}:$B${anexo_fim},1))", FX, "int")
        _cell(ws_vs, rv, 5, f"=INDEX($D${anexo_ini}:$D${anexo_fim},MATCH(C{rv},$B${anexo_ini}:$B${anexo_fim},1))", FX, "pct")
        _cell(ws_vs, rv, 6, f"=INDEX($E${anexo_ini}:$E${anexo_fim},MATCH(C{rv},$B${anexo_ini}:$B${anexo_fim},1))", FX, "brl")
        _cell(ws_vs, rv, 7, f"=IF(C{rv}<=0,E{rv},(C{rv}*E{rv}-F{rv})/C{rv})", FX, "pct")
        _cell(ws_vs, rv, 8, f"=ROUND(B{rv}*G{rv},2)", FX, "brl", True)

        decl_c = c.get("das_declarado_centavos")
        if decl_c is not None:
            _cell(ws_vs, rv, 9, _r(decl_c), IN, "brl")
            _cell(ws_vs, rv, 10, f"=H{rv}-I{rv}", FX, "brl")
        else:
            _cell(ws_vs, rv, 9, "—", TXT, "txt")
            _cell(ws_vs, rv, 10, "—", TXT, "txt")

        guia_c = c.get("das_guia_centavos")
        if guia_c is not None:
            _cell(ws_vs, rv, 11, _r(guia_c), IN, "brl")
            _cell(ws_vs, rv, 12, f"=H{rv}-K{rv}", FX, "brl")
        else:
            _cell(ws_vs, rv, 11, "—", TXT, "txt")
            _cell(ws_vs, rv, 12, "—", TXT, "txt")

        # DAS segregado (motor_fiscal.conferir_das): importados no Anexo II, o resto no Anexo I.
        imp_raw = c.get("receita_importados_centavos")
        if imp_raw is not None:
            imp_c = min(int(imp_raw), int(c.get("receita_centavos") or 0))
            ii = f"MATCH(C{rv},$H${anexo_ini}:$H${anexo_fim},1)"
            _cell(ws_vs, rv, 13, _r(imp_c), IN, "brl")
            _cell(ws_vs, rv, 14, f"=IF(C{rv}<=0,INDEX($J${anexo_ini}:$J${anexo_fim},1),"
                                  f"(C{rv}*INDEX($J${anexo_ini}:$J${anexo_fim},{ii})-INDEX($K${anexo_ini}:$K${anexo_fim},{ii}))/C{rv})",
                  FX, "pct")
            _cell(ws_vs, rv, 15, f"=ROUND(M{rv}*N{rv},2)+ROUND((B{rv}-M{rv})*G{rv},2)", FX, "brl", True)
            linhas[str(c.get("competencia") or "")] = rv
            if decl_c is not None:
                _cell(ws_vs, rv, 16, f"=O{rv}-I{rv}", FX, "brl")
            else:
                _cell(ws_vs, rv, 16, "—", TXT, "txt")
        else:
            for col_traco in (13, 14, 15, 16):
                _cell(ws_vs, rv, col_traco, "—", TXT, "txt")
        rv += 1

    if rv > comp_ini:
        comp_fim = rv - 1
        _cell(ws_vs, rv, 1, "Total", TXT, "txt", True)
        _cell(ws_vs, rv, 2, f"=SUM(B{comp_ini}:B{comp_fim})", FX, "brl", True)
        for col_traco in (3, 4, 5, 6, 7, 14):
            _cell(ws_vs, rv, col_traco, "—", TXT, "txt")
        for col_idx, col_ltr in ((8, "H"), (9, "I"), (10, "J"), (11, "K"), (12, "L"), (13, "M"), (15, "O"), (16, "P")):
            _cell(ws_vs, rv, col_idx, f"=SUM({col_ltr}{comp_ini}:{col_ltr}{comp_fim})", FX, "brl", True)

    _ajustar_impressao(
        ws_vs,
        {
            1: 14, 2: 18, 3: 18, 4: 10, 5: 14, 6: 18,
            7: 14, 8: 18, 9: 20, 10: 16, 11: 16, 12: 16,
            13: 18, 14: 14, 15: 18, 16: 20,
        },
    )
    ws_vs.oddFooter.left.text = "PRISMA JRNA · Rota Sul (Dossiê 3) · &F"
    return linhas


def gravar_xlsx_d3(d: dict[str, Any], caminho: Path) -> Path:
    wb = _montar_workbook_d3(d)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    wb.save(caminho)
    return caminho


def gravar_xlsx_bytes_d3(d: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    _montar_workbook_d3(d).save(buf)
    return buf.getvalue()
