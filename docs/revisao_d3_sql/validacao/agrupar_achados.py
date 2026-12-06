"""Agrupa os achados do validador (relatorios/*.md) por regra de correção. Só leitura.

Uso: python docs/revisao_d3_sql/validacao/agrupar_achados.py
Lê:  validacao/relatorios/*.md e validacao/banco_registros.csv (empresa de cada registro).
Escreve: validacao/achados_agrupados.md (resumo por grupo, com amostras) e validacao/achados.csv (todas as linhas).
Cada grupo vira uma regra no SQL 15; a amostra serve para conferir o grupo no banco antes da regra.
"""
import csv
import sys
import glob
import os
import re
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
SEP = re.compile(r"(?<!\\)\|")
PROPRIAS = ("meia ponte", "rota sul")


def ler_relatorios():
    linhas = []
    for arq in sorted(glob.glob(os.path.join(AQUI, "relatorios", "*.md"))):
        lote = os.path.basename(arq)[:-3]
        texto = open(arq, encoding="utf-8").read()
        fim = any(ln.startswith("## FIM") for ln in texto.splitlines())
        for ln in texto.splitlines():
            if not ln.startswith("| ") or ln.startswith("| PDF (nome") or ln.startswith("|---"):
                continue
            cel = [c.strip().replace("\\|", "|") for c in SEP.split(ln.strip())[1:-1]]
            if len(cel) < 7:
                continue
            # Se o validador escreveu '|' sem escape no meio, as colunas sobram: junta o excesso no "valor no PDF".
            if len(cel) > 7:
                cel = cel[:4] + [" | ".join(cel[4:-2])] + cel[-2:]
            pdf, ref, campo, banco, no_pdf, tipo, grav = cel
            tab, _, rid = ref.partition("/")
            linhas.append({"lote": lote, "lote_fim": fim, "pdf": pdf, "tabela": tab.strip(), "id": rid.strip(),
                           "campo": campo, "banco": banco, "no_pdf": no_pdf, "tipo": tipo.strip(), "gravidade": grav.strip()})
    return linhas


def empresas_do_banco():
    emp = {}
    with open(os.path.join(AQUI, "banco_registros.csv"), encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            emp[(r["tabela"], r["id"])] = r["estabelecimento"] or ""
    return emp


def grupo(a):
    tipo, campo, banco, no_pdf = a["tipo"], a["campo"].lower(), a["banco"].lower(), a["no_pdf"].lower()
    # Falsos positivos: tabelas que a exportação não trouxe (contrato_credito, di_adicao).
    if tipo == "nao_importado" and re.search(r"_(CCB|Cronograma-pagamentos|Posicao-contrato)", a["pdf"]):
        return "G90 falso positivo — contrato de crédito existe (erp.contrato_credito fora da exportação)"
    if a["tabela"] == "apuracao" and "estabelecimento" in campo:
        return "G92 falso positivo — apuração liga à empresa (empresa_id), não ao estabelecimento"
    if a["tabela"] == "di" and tipo == "tributo" and banco in ("ausente", ""):
        return "G91 falso positivo — tributos da DI ficam em erp.di_adicao (fora da exportação)"
    if a["tabela"] == "di" and "exportador" in campo:
        return "G93 falso positivo — erp.di não tem exportador (fica na NF-e de entrada e no câmbio)"
    if tipo == "empresa_errada" or "estabelecimento" in campo and "cnpj" not in campo:
        return "G01 empresa errada (registro no estabelecimento de outra empresa)"
    if "cnpj_estabelecimento" in campo or "0002-71" in banco:
        return "G02 CNPJ da filial 0002-71 → 0002-77 (E-07)"
    if tipo == "parte_errada":
        papel = re.sub(r"^nome\d\s*\(?|\)$", "", campo).strip() or campo
        if banco in ("", "null", "none", "—", "-"):
            return f"G03 parte vazia no banco — {a['tabela']}/{papel}"
        if any(p in banco for p in PROPRIAS):
            return f"G04 a própria empresa no lugar da outra parte — {a['tabela']}/{papel}"
        return f"G05 outra parte errada — {a['tabela']}/{papel}"
    if "desconto" in no_pdf:
        return "G06 desconto comercial gravado como item positivo"
    if "informativ" in no_pdf:
        return "G07 tributos informativos da fatura gravados como itens"
    if tipo == "nome_sujo":
        return "G08 nome de pessoa com CNPJ, endereço ou (fictício)"
    if tipo == "nao_importado":
        return "G09 PDF sem registro no banco"
    if tipo == "numero":
        return "G10 número do documento"
    if tipo == "valor":
        return "G11 valor"
    if tipo == "tributo":
        return "G12 tributo"
    if tipo == "data":
        return "G13 data"
    if tipo == "documento":
        return "G14 inconsistência dentro do próprio PDF (não corrigir no banco)"
    return "G99 outro"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    achados = ler_relatorios()
    emp = empresas_do_banco()
    for a in achados:
        a["empresa_banco"] = emp.get((a["tabela"], a["id"]), "")
        a["grupo"] = grupo(a)
        a["d2"] = "sim" if "rota_sul_d2" in a["empresa_banco"] else ""
    with open(os.path.join(AQUI, "achados.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(achados[0].keys()) if achados else ["grupo"])
        w.writeheader()
        w.writerows(achados)

    por_grupo = defaultdict(list)
    for a in achados:
        por_grupo[a["grupo"]].append(a)
    lotes = sorted({a["lote"] for a in achados})
    fim = sorted({a["lote"] for a in achados if a["lote_fim"]})
    out = ["# Achados do validador agrupados por regra", "",
           f"Lotes lidos: {len(lotes)} ({len(fim)} concluídos). Achados: {len(achados)}. "
           f"Registros do D2 (não mexer): {sum(1 for a in achados if a['d2'])}.", "",
           "| Grupo | Achados | Registros distintos | Gravidade | Empresas no banco |", "|---|---|---|---|---|"]
    for g in sorted(por_grupo):
        xs = por_grupo[g]
        regs = {(a["tabela"], a["id"]) for a in xs}
        grav = ", ".join(f"{k} {v}" for k, v in Counter(a["gravidade"] for a in xs).most_common())
        emps = ", ".join(f"{k or '?'} {v}" for k, v in Counter(a["empresa_banco"] for a in xs).most_common())
        out.append(f"| {g} | {len(xs)} | {len(regs)} | {grav} | {emps} |")
    for g in sorted(por_grupo):
        out += ["", f"## {g}", "", "| Lote | PDF | tabela/id | campo | banco | PDF |", "|---|---|---|---|---|---|"]
        for a in por_grupo[g][:5]:
            cel = [a["lote"], a["pdf"], f"{a['tabela']}/{a['id']}", a["campo"], a["banco"][:80], a["no_pdf"][:100]]
            out.append("| " + " | ".join(c.replace("|", "\\|") for c in cel) + " |")
    with open(os.path.join(AQUI, "achados_agrupados.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(out[:len(por_grupo) + 6]))


if __name__ == "__main__":
    main()
