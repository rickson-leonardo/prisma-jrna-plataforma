"""Prepara um pedaço de lote para o validador: texto de cada PDF + linhas do banco que vieram dele. Só leitura.

Uso: python docs/revisao_d3_sql/validacao/preparar_lote.py <pasta relativa a D4> <inicio> <quantidade>
  ex.: python docs/revisao_d3_sql/validacao/preparar_lote.py Goiania_PDFs_individuais/2026-01 0 25
       python docs/revisao_d3_sql/validacao/preparar_lote.py . 0 25   (só os PDFs soltos na raiz de D4)
Lê: ../D4 (PDFs) e docs/revisao_d3_sql/validacao/banco_registros.csv (exportação do banco).
Imprime, para cada PDF: o caminho, as linhas do banco (ou "NENHUM REGISTRO NO BANCO") e o texto do PDF.
"""
import csv
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ_D4 = os.path.normpath(os.path.join(AQUI, "..", "..", "..", "..", "D4"))
CSV = os.path.join(AQUI, "banco_registros.csv")
RUIDO = {"DOCUMENTO", "DIDÁTICO", "SEM", "VALOR", "FISCAL"}


def pdfs(pasta):
    base = os.path.join(RAIZ_D4, pasta)
    if pasta == ".":
        return sorted(os.path.join(base, a) for a in os.listdir(base) if a.lower().endswith(".pdf"))
    return sorted(os.path.join(r, a) for r, _, fs in os.walk(base) for a in fs if a.lower().endswith(".pdf"))


def main(pasta, inicio, qtd):
    linhas = {}
    with open(CSV, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            caminho = row["caminho_pdf"].rsplit(":", 1)[0]
            linhas.setdefault(caminho, []).append(row)
    todos = pdfs(pasta)
    print(f"PASTA {pasta}: {len(todos)} PDFs no total; mostrando {inicio}..{min(inicio + qtd, len(todos)) - 1}\n")
    for p in todos[inicio:inicio + qtd]:
        rel = "D4/" + os.path.relpath(p, RAIZ_D4).replace("\\", "/")
        print("=" * 100)
        print(f"PDF: {rel}")
        regs = linhas.get(rel, [])
        if not regs:
            print("BANCO: NENHUM REGISTRO NO BANCO")
        for r in regs:
            campos = {k: v for k, v in r.items() if v not in ("", None) and k not in ("chave", "caminho_pdf")}
            print("BANCO: " + " ; ".join(f"{k}={v}" for k, v in campos.items()))
        t = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", p, "-"], capture_output=True).stdout.decode("utf-8", "replace")
        t = "\n".join(ln for ln in t.replace("\r", "").splitlines() if ln.strip() and ln.strip() not in RUIDO and "SEM VALOR FISCAL, BANC" not in ln)
        print("TEXTO DO PDF:")
        print(t[:6000])
    print("=" * 100)
    print(f"PROXIMO_INICIO={inicio + qtd if inicio + qtd < len(todos) else 'FIM'}")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
