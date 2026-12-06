"""F6 do D3: confronta as NF-e de venda da Meia Ponte com guias e PGDAS-D e simula as regras legais.

Entradas: NF-e (lidas por conferir_vendas.ler_nfe), guias e PGDAS-D do banco (consulta de 05/12/2026),
IPI pago nas DIs (erp.di_adicao). Saídas: tabelas por mês. Só leitura.
Regras simuladas:
- ICMS-ST de optante do Simples: MVA original (Conv. ICMS 142/2018, cl. 11ª, § 1º), sem MVA ajustada;
  dedução do ICMS próprio: alíquota interestadual (4%, importado) ou interna (cl. 13ª, § 1º).
  MVA original por produto, pela lei: pneu de moto 60% (RCTE-GO, Anexo VIII, Ap. II, item 3.0; RICMS-MG/2023,
  Anexo VII, Parte 2, item 16.003.00), câmara 45% (item 16.008.00). As notas do caso partem de 32%, que é a MVA
  de pneus de caminhão e ônibus (16.002.00): erro do caso, corrigido em 06/12/2026.
- DAS: receita de revenda de importados no Anexo II (importador equiparado a industrial) e nacionais no Anexo I.
Uso: python docs/revisao_d3_sql/analisar_f6.py "../D4/Goiania_PDFs_individuais"
"""
import glob
import os
import sys
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal as D

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import conferir_vendas as cv  # noqa: E402
from sistema.erp.motor_contabil import aliquota_efetiva_simples  # noqa: E402

MVA = {"PN": D("0.60"), "CA": D("0.45")}
MVA_DAS_NOTAS = D("0.32")  # base que as NF-e do caso usam; acima disso, a nota aplicou MVA ajustada
ALIQ_INTER_IMPORTADO = D("0.04")
ANEXO_II = [(18000000, D("0.045"), 0), (36000000, D("0.078"), 594000), (72000000, D("0.10"), 1386000),
            (180000000, D("0.112"), 2250000), (360000000, D("0.147"), 8550000), (480000000, D("0.30"), 72000000)]
# guias do banco (centavos): tipo -> competência -> valor
GUIAS = {
    "DARE_GO_ST": {"01/2026": 695161, "02/2026": 1551486, "03/2026": 1389587, "04/2026": 852516, "05/2026": 1796558, "06/2026": 1499376, "07/2026": 1053467},
    "GNRE_DF": {"01/2026": 1974513, "02/2026": 1993514, "03/2026": 1581319, "04/2026": 2327966, "05/2026": 1486049, "06/2026": 1155101, "07/2026": 818428, "08/2026": 2170224},
    "GNRE_ES": {"01/2026": 1015627, "02/2026": 1092126, "03/2026": 610338, "04/2026": 1141502, "05/2026": 393160, "06/2026": 675655, "07/2026": 218202, "08/2026": 1923755},
    "GNRE_MG": {"01/2026": 1992804, "03/2026": 1560775, "04/2026": 2104918, "05/2026": 1203222, "06/2026": 2660712, "07/2026": 4892330, "08/2026": 2263311},
    "DARF_IPI": {"01/2026": 3469289, "03/2026": 3318023, "04/2026": 108197, "05/2026": 4521285, "06/2026": 899652, "07/2026": 4597242},
}
# PGDAS-D do banco: competência -> (receita, RBT12, DAS declarado) em centavos
PGDAS = {"01/2026": (24793500, 72515000, 1883610), "02/2026": (26258400, 92208500, 2168912), "03/2026": (28759000, 113516900, 2507186),
         "04/2026": (29690400, 136955900, 2689100), "05/2026": (31652800, 161366300, 2945501), "06/2026": (32680550, 187409100, 3150974),
         "07/2026": (32181150, 214249650, 3290624)}
IPI_DI = {k: sum(v) for k, v in {"02/2026": (3969764, 368605), "04/2026": (3773292, 298015), "06/2026": (3353302, 295900), "08/2026": (5887558, 319784)}.items()}  # IPI das adições (erp.di_adicao)


def c(v):  # reais -> centavos
    return int((v * 100).quantize(D("1"), rounding=ROUND_HALF_UP))


def brl(cent):
    return cv.brl(D(cent) / 100)


def aliq_anexo_ii(rbt12):
    for teto, nom, ded in ANEXO_II:
        if rbt12 <= teto:
            return (D(rbt12) * nom - ded) / D(rbt12)
    raise ValueError(rbt12)


def main(raiz):
    nfs = [cv.ler_nfe(p) for p in sorted(glob.glob(os.path.join(raiz, "2026-*", "NFe_emitidas", "*.pdf")))]
    aliq_uf = {nf["uf"]: nf["aliq_int"] for nf in nfs if nf["aliq_int"] is not None}
    m = defaultdict(lambda: defaultdict(int))
    omitidas, mva_aj = set(), set()
    for nf in nfs:
        comp = nf["data"][3:]
        interna = nf["uf"] == "GO"
        m[comp]["ipi"] += c(nf["ipi"])
        for i in nf["itens"]:
            vt = i["vtot"]
            imp = i["cod"][:2] in MVA
            m[comp]["rec_imp" if imp else "rec_nac"] += c(vt)
            m[comp]["st_dest_" + nf["uf"]] += c(i["st"])
            if imp and nf["ind_ie"] == "1":  # contribuinte: ST devida
                ai = aliq_uf[nf["uf"]]
                ap = ai if interna else ALIQ_INTER_IMPORTADO
                bc = cv.q((vt + i["ipi"]) * (1 + MVA[i["cod"][:2]]))
                st = cv.q(bc * ai - vt * ap)
                m[comp]["st_ok_" + nf["uf"]] += c(st)
                if i["st"] == 0:
                    omitidas.add(nf["numero"])
                    m["_tot"]["st_omitida"] += c(st)
                else:
                    m["_tot"]["st_dif_mva"] += c(st) - c(i["st"])
                    if nf["mva"] is not None and not interna and nf["mva"] != MVA_DAS_NOTAS:
                        mva_aj.add(nf["numero"])
    resumo = m.pop("_tot")
    difal = {uf: sum(GUIAS["GNRE_" + uf].values()) - sum(m[k]["st_dest_" + uf] for k in m) for uf in ("DF", "ES", "MG")}
    print(f"ST não retida (NF-e sem ST para contribuinte): {brl(resumo['st_omitida'])}")
    print(f"ST devido pela lei − destacado nas NF-e com ST (positivo = retido a menor): {brl(resumo['st_dif_mva'])}")
    print(f"GNRE além do ST das notas (DIFAL de vendas a consumidor final), por UF: " + ", ".join(f"{k}={brl(v)}" for k, v in difal.items()) + f" | total {brl(sum(difal.values()))}")
    comps = sorted(m, key=lambda x: x[3:] + x[:2])
    print(f"NF-e: {len(nfs)} | sem ST para contribuinte (pneu/câmara): {sorted(omitidas)}")
    print(f"NF-e interestaduais com MVA ajustada (indevida para optante): {len(mva_aj)}")
    print("\n1) ICMS-ST: destacado × guia × devido (regra do optante)")
    print("Mês | UF | destacado | guia | dif guia | devido | dif devido−destacado")
    tot = defaultdict(int)
    for comp in comps:
        for uf, tg in (("GO", "DARE_GO_ST"), ("DF", "GNRE_DF"), ("ES", "GNRE_ES"), ("MG", "GNRE_MG")):
            dest, ok = m[comp]["st_dest_" + uf], m[comp]["st_ok_" + uf]
            g = GUIAS[tg].get(comp, 0)
            if dest or g or ok:
                print(f"{comp} | {uf} | {brl(dest)} | {brl(g)} | {brl(g - dest)} | {brl(ok)} | {brl(ok - dest)}")
                tot["dest"] += dest; tot["guia"] += g; tot["ok"] += ok
                tot["dif_" + uf] += ok - dest
    print(f"TOTAL | | {brl(tot['dest'])} | {brl(tot['guia'])} | {brl(tot['guia'] - tot['dest'])} | {brl(tot['ok'])} | {brl(tot['ok'] - tot['dest'])}")
    print("Por UF (devido − destacado): " + ", ".join(f"{k[4:]}={brl(v)}" for k, v in tot.items() if k.startswith("dif_")))
    print("\n2) IPI: destacado nas vendas × crédito da DI × DARF")
    print("Mês | IPI destacado | IPI pago na DI | destacado − DI | DARF")
    for comp in comps:
        ipi, di = m[comp]["ipi"], IPI_DI.get(comp, 0)
        print(f"{comp} | {brl(ipi)} | {brl(di)} | {brl(ipi - di)} | {brl(GUIAS['DARF_IPI'].get(comp, 0))}")
    print(f"Total DARF IPI jan–jul: {brl(sum(v for k, v in GUIAS['DARF_IPI'].items()))}")
    print("\n3) DAS: declarado (tudo Anexo I) × segregado (importados Anexo II, nacionais Anexo I)")
    print("Mês | receita NF-e | receita PGDAS | DAS declarado | DAS Anexo I (motor) | DAS segregado | segregado − declarado")
    t3 = defaultdict(int)
    for comp in comps:
        if comp not in PGDAS:
            continue
        rec, rbt12, das = PGDAS[comp]
        imp, nac = m[comp]["rec_imp"], m[comp]["rec_nac"]
        a1 = aliquota_efetiva_simples(rbt12, "Anexo_I")
        das_a1 = c(D(rec) * a1 / 100)
        das_seg = c(D(imp) * aliq_anexo_ii(rbt12) / 100) + c(D(nac) * a1 / 100)
        print(f"{comp} | {brl(imp + nac)} | {brl(rec)} | {brl(das)} | {brl(das_a1)} | {brl(das_seg)} | {brl(das_seg - das)}")
        t3["das"] += das; t3["a1"] += das_a1; t3["seg"] += das_seg
    print(f"TOTAL | | | {brl(t3['das'])} | {brl(t3['a1'])} | {brl(t3['seg'])} | {brl(t3['seg'] - t3['das'])}")


if __name__ == "__main__":
    main(sys.argv[1])
