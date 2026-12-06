"""F5 do D3: roda o motor (motor_fiscal.conferir_di) nas 4 DIs, em dois cenários.

A = alíquotas declaradas na DI (PIS 2,00% / Cofins 9,50%).
B = alíquotas vigentes para pneus e câmaras (Lei 10.865/2004, art. 8º, § 5º,
    redação da Lei 13.137/2015: PIS 2,68% / Cofins 12,35%).
Dados: erp.di_adicao (consulta de 05/12/2026) + despesas tiradas dos PDFs por
conferir_importacoes.py (IOF, Siscomex, AFRMM) + ICMS pago (DARE).
Uso: python docs/revisao_d3_sql/simular_f5.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from sistema.erp import motor_fiscal as m  # noqa: E402

# di, aliq ICMS usada na nota, ICMS pago, [IOF, Siscomex, AFRMM], adições (ncm, va, ii, ipi, pis, cofins)
DIS = [
    ("26/0001505-3", 190000, 8351564, [100182, 29162, 890670], [
        ("4011.40.00", 23133822, 3331270, 3969764, 462676, 2197713),
        ("4013.90.00", 3259105, 521457, 368605, 65182, 309615)]),
    ("26/0001562-4", 190000, 7811581, [92916, 29162, 896775], [
        ("4011.40.00", 21988882, 3166399, 3773292, 439778, 2088944),
        ("4013.90.00", 2634967, 421595, 298015, 52699, 250322)]),
    ("26/0001585-5", 170000, 6154158, [83392, 29162, 894795], [
        ("4011.40.00", 19541387, 2813960, 3353302, 390828, 1856432),
        ("4013.90.00", 2616270, 418603, 295900, 52325, 248546)]),
    ("26/0001619-6", 190000, 11683177, [139597, 29162, 900900], [
        ("4011.40.00", 34309778, 4940608, 5887558, 686196, 3259429),
        ("4013.90.00", 2827449, 452392, 319784, 56549, 268608)]),
]
II_IPI = {"4011.40.00": (144000, 150000), "4013.90.00": (160000, 97500)}
CENARIOS = {"A (DI: 2,00/9,50)": (20000, 95000), "B (lei: 2,68/12,35)": (26800, 123500)}
ICMS_GO = 190000


def brl(c):
    return f"{c / 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


for nome, (pis, cof) in CENARIOS.items():
    aliq = {n: {"ii": ii, "ipi": ipi, "pis": pis, "cofins": cof} for n, (ii, ipi) in II_IPI.items()}
    print(f"\n=== Cenário {nome} ===")
    print("DI | PIS+Cofins recalc | dif PIS+Cofins | base ICMS | ICMS devido | ICMS pago | dif ICMS")
    t = {"pc": 0, "dpc": 0, "icms": 0, "pago": 0}
    for di, _aliq_nota, pago, desp, ads in DIS:
        adicoes = [{"ncm": n, "valor_aduaneiro_centavos": va, "ii_centavos": ii, "ipi_centavos": ipi,
                    "pis_imp_centavos": p, "cofins_imp_centavos": c} for n, va, ii, ipi, p, c in ads]
        r = m.conferir_di(adicoes, aliq, desp, ICMS_GO, pago)
        rec, dif = r["totais"]["recalculado"], r["totais"]["diferenca"]
        assert dif["ii"] == 0 and dif["ipi"] == 0, (di, dif)
        pc, dpc = rec["pis"] + rec["cofins"], dif["pis"] + dif["cofins"]
        icms = r["icms"]["icms_centavos"]
        print(f"{di} | {brl(pc)} | {brl(dpc)} | {brl(r['icms']['base_centavos'])} | {brl(icms)} | {brl(pago)} | {brl(icms - pago)}")
        t["pc"] += pc; t["dpc"] += dpc; t["icms"] += icms; t["pago"] += pago
    print(f"TOTAL | {brl(t['pc'])} | {brl(t['dpc'])} | | {brl(t['icms'])} | {brl(t['pago'])} | {brl(t['icms'] - t['pago'])}")
    print(f"Total a menor (PIS/Cofins + ICMS): {brl(t['dpc'] + t['icms'] - t['pago'])}")
