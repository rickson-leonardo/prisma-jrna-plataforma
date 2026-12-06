"""F6 do D3: lê as NF-e de venda da Meia Ponte (jan–ago/2026) e as guias do mês.

Só leitura dos PDFs (pdftotext -raw). Totaliza por mês e por tipo:
- receita (total de produtos) separando importados (PN-/CA-, origem 1) e nacionais (CP-, origem 0);
- IPI destacado, ICMS-ST por UF de destino;
- recálculo do ICMS-ST de cada item: BC = (valor + IPI) × (1 + MVA); ST = BC × aliq. interna − valor × aliq. própria
  (MVA, alíquota interna e alíquota própria lidas dos dados adicionais da própria nota).
Uso: python docs/revisao_d3_sql/conferir_vendas.py "../D4/Goiania_PDFs_individuais"
"""
import glob
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

D = Decimal


def num(s):
    return D(s.replace(".", "").replace(",", "."))


def txt(path):
    return subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", path, "-"], capture_output=True).stdout.decode("utf-8", "replace").replace(chr(13), "")


def q(v):
    return v.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def brl(v):
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ler_nfe(path):
    t = txt(path)
    linhas = t.splitlines()
    nf = {"arquivo": os.path.basename(path)}
    nf["numero"] = re.search(r"(\d\.\d{3}) / 1", t).group(1).replace(".", "")
    nf["data"] = re.search(r"DATA DE EMISS.O\n(\d{2}/\d{2}/\d{4})", t).group(1)
    nf["uf"] = re.search(r"MUNIC.PIO / UF\n.*/([A-Z]{2})\n", t).group(1)
    nf["ind_ie"] = re.search(r"INDICADOR DE IE\n(\d)", t).group(1)
    nf["cons_final"] = re.search(r"CONSUMIDOR FINAL\n(\S+)", t).group(1)
    for campo, rot in (("vicms", "VALOR ICMS"), ("bcst", "BASE ICMS ST"), ("st", "VALOR ICMS ST"),
                       ("ipi", "VALOR DO IPI"), ("produtos", "TOTAL PRODUTOS"), ("total", "TOTAL DA NOTA")):
        nf[campo] = num(re.search(rot + r"\nR\$ ([\d.,]+)", t).group(1))
    m = re.search(r"MVA aplicada: ([\d,]+)%; al.quota interna\s+da UF de destino: ([\d,]+)%; ICMS pr.prio considerado na\s+dedu..o: al.quota de ([\d,]+)%", t)
    nf["mva"], nf["aliq_int"], nf["aliq_prop"] = (num(x) / 100 for x in m.groups()) if m else (None, None, None)
    nf["itens"] = []
    dentro = False
    for ln in linhas:
        if re.match(r"C.d\. Descri", ln):
            dentro = True
            continue
        if ln.startswith("TOTAIS"):
            break
        if dentro:
            tk = ln.split()
            qtd, vunit, vtot, ipi, bcst, st = tk[-6:]
            nf["itens"].append({"cod": tk[0], "csosn": tk[-8], "cfop": tk[-7], "ncm": next(x for x in tk if re.fullmatch(r"\d{4}\.\d{2}\.\d{2}", x)),
                                "vtot": num(vtot), "ipi": num(ipi), "bcst": num(bcst), "st": num(st)})
    return nf


def main(raiz):
    nfs = [ler_nfe(p) for p in sorted(glob.glob(os.path.join(raiz, "2026-*", "NFe_emitidas", "*.pdf")))]
    mes = defaultdict(lambda: defaultdict(D))
    erros_soma, erros_st, cfops = [], [], defaultdict(int)
    for nf in nfs:
        comp = nf["data"][3:]
        it = nf["itens"]
        if sum(i["vtot"] for i in it) != nf["produtos"] or sum(i["st"] for i in it) != nf["st"] or sum(i["ipi"] for i in it) != nf["ipi"]:
            erros_soma.append(nf["numero"])
        if nf["total"] != nf["produtos"] + nf["ipi"] + nf["st"]:
            erros_soma.append(nf["numero"] + "(total)")
        m = mes[comp]
        m["n_nfe"] += 1
        m["receita"] += nf["produtos"]
        m["ipi"] += nf["ipi"]
        m["st_" + nf["uf"]] += nf["st"]
        for i in it:
            imp = i["cod"].startswith(("PN-", "CA-"))
            m["receita_importados" if imp else "receita_nacionais"] += i["vtot"]
            cfops[(i["cod"][:2], i["cfop"], i["csosn"], nf["uf"] == "GO", nf["ind_ie"], nf["cons_final"])] += 1
            if i["st"] and nf["mva"] is not None:
                bc = q((i["vtot"] + i["ipi"]) * (1 + nf["mva"]))
                st = q(bc * nf["aliq_int"] - i["vtot"] * nf["aliq_prop"])
                if bc != i["bcst"] or st != i["st"]:
                    erros_st.append((nf["numero"], i["cod"], str(bc), str(i["bcst"]), str(st), str(i["st"])))
    print(f"NF-e lidas: {len(nfs)} | erros de soma: {erros_soma or 'nenhum'} | ST item recalculado diferente: {len(erros_st)}")
    for e in erros_st[:10]:
        print("  ST", e)
    print("\nMês | NF-e | receita | importados | nacionais | IPI destacado | ST por UF")
    for comp in sorted(mes, key=lambda c: c[3:] + c[:2]):
        m = mes[comp]
        sts = " ".join(f"{k[3:]}={brl(v)}" for k, v in sorted(m.items()) if k.startswith("st_"))
        print(f"{comp} | {int(m['n_nfe'])} | {brl(m['receita'])} | {brl(m['receita_importados'])} | {brl(m['receita_nacionais'])} | {brl(m['ipi'])} | {sts}")
    print("\nCombinações (produto, CFOP, CSOSN, interna?, ind. IE, cons. final): qtd de itens")
    for k, v in sorted(cfops.items()):
        print(" ", k, v)
    json.dump({c: {k: str(v) for k, v in m.items()} for c, m in mes.items()}, open(os.path.join(os.path.dirname(__file__), "_vendas_mes.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
