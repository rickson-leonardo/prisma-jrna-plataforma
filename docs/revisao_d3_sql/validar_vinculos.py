"""Valida a empresa dona de cada PDF do acervo D4 pelo CNPJ impresso no documento. Só leitura.

Para cada PDF: lista os CNPJs dos estabelecimentos do caso que aparecem no texto.
Agrupa por (pasta, prefixo do arquivo) e diz quem é o dono em cada grupo; lista as exceções.
A saída serve para cruzar com o banco (estabelecimento_id de cada registro, cuja chave traz o caminho do PDF).
Uso: python docs/revisao_d3_sql/validar_vinculos.py "../D4"
"""
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict

EST = {
    "11.222.333/0001-81": "rota_sul_d2:matriz",
    "11.222.333/0002-62": "rota_sul_d2:filial_itajai",
    "12.345.678/0001-90": "rota_sul_d4:matriz",
    "12.345.678/0002-71": "rota_sul_d4:filial_itajai",  # cadastro antigo (E-07)
    "12.345.678/0002-77": "rota_sul_d4:filial_itajai",
    "41.234.567/0001-01": "meia_ponte:matriz",
    "48.321.765/0001-20": "horizonte:matriz",
    "48.123.456/0001-90": "prisma_jrna:matriz",
}


def texto(p):
    r = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", p, "-"], capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def main(raiz):
    por_pdf = {}
    for base, _, arqs in os.walk(raiz):
        for a in arqs:
            if not a.lower().endswith(".pdf"):
                continue
            p = os.path.join(base, a)
            rel = os.path.relpath(p, os.path.dirname(os.path.abspath(raiz))).replace("\\", "/")
            t = texto(p)
            achados = sorted({EST[c] for c in re.findall(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}", t) if c in EST})
            nomes = sorted({n for n, rx in (("Meia Ponte", r"Meia Ponte"), ("Rota Sul", r"Rota Sul")) if re.search(rx, t)})
            por_pdf[rel] = {"cnpjs": achados, "nomes": nomes}
    grupos = defaultdict(Counter)
    for rel, v in por_pdf.items():
        partes = rel.split("/")
        pasta = partes[1] if len(partes) > 2 else "(raiz)"
        m = re.match(r"([A-Z]+)\d*_", partes[-1])
        prefixo = m.group(1) if m else partes[-1][:6]
        grupos[(pasta, prefixo)][" + ".join(v["cnpjs"]) or "(nenhum CNPJ do caso; nomes: " + ",".join(v["nomes"]) + ")"] += 1
    print(f"PDFs lidos: {len(por_pdf)}\n")
    print("Pasta | prefixo | CNPJs do caso encontrados no PDF -> quantidade")
    for (pasta, pref), cnt in sorted(grupos.items()):
        for k, n in cnt.most_common():
            print(f"{pasta} | {pref} | {k} -> {n}")
    out = os.path.join(os.path.dirname(__file__), "_vinculos_pdf.json")
    json.dump(por_pdf, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"\nDetalhe por PDF: {out}")


if __name__ == "__main__":
    main(sys.argv[1])
