"""Gera o 15b_correcao_importacao.sql: o que o SQL 15 não cobriu (achados novos do validador e revisão do banco).

Uso (de plataforma/): python docs/revisao_d3_sql/gerar_sql15b.py
Mesmo padrão do gerar_sql15.py: lê só os PDFs do acervo (../D4), confere contagens, tudo ou nada.
Nada do D2 é alterado: só registros dos estabelecimentos 3, 4 (Rota Sul D4) e 5 (Meia Ponte).
"""
import glob
import os
import re
import sys
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from contraparte_pdf import _bloco, _linhas  # noqa: E402
from gerar_sql15 import EST_D4_SQL, PROPRIAS_SQL, RAIZ_D4, chaves_pessoa, conferir, q, rel_d4  # noqa: E402

SAIDA = os.path.join(AQUI, "15b_correcao_importacao.sql")


def _data_br(txt):
    return datetime.strptime(re.search(r"\d\d/\d\d/\d{4}", txt).group(0), "%d/%m/%Y").date().isoformat()


def secao_g13_nfe_compra():
    """G13: a data de emissão das NF-e de compra é a do quadro "DATA DE EMISSÃO" do PDF (não a do pagamento)."""
    linhas = []
    for p in sorted(glob.glob(os.path.join(RAIZ_D4, "**", "*_NFe-compra-*.pdf"), recursive=True)):
        ls = _linhas(p)
        i = next(k for k, ln in enumerate(ls) if "EMISSÃO" in ln.upper() and re.search(r"\d\d/\d\d/\d{4}", ln + " " + ls[k + 1]))
        data = _data_br(ls[i] if re.search(r"\d\d/\d\d/\d{4}", ls[i]) else ls[i + 1])
        linhas.append(f"  ({q('nrm:df:extdoc:' + rel_d4(p) + ':1')}, DATE {q(data)})")
    n = len(linhas)
    valores = ",\n".join(linhas)
    return n, f"""-- ===== G13: data de emissão das {n} NF-e de compra =====
-- As da Rota Sul foram gravadas com a data do pagamento (nome do arquivo); o PDF traz a emissão 1 a 3 dias antes.
-- As de Goiânia já estão certas e não mudam (o UPDATE só toca a data diferente).
CREATE TEMP TABLE g13_data (chave text PRIMARY KEY, data date) ON COMMIT DROP;
INSERT INTO g13_data VALUES
{valores};

{conferir(n, f"SELECT 1 FROM erp.documento_fiscal d JOIN g13_data g ON g.chave = d.chave WHERE d.tipo_documento = 'NFe_compra' AND d.estabelecimento_id IN ({EST_D4_SQL})", "G13 NF-e de compra achadas")}
UPDATE erp.documento_fiscal d SET data_emissao = g.data FROM g13_data g WHERE g.chave = d.chave AND d.data_emissao <> g.data;
{conferir(n, "SELECT 1 FROM erp.documento_fiscal d JOIN g13_data g ON g.chave = d.chave WHERE d.data_emissao = g.data", "G13 NF-e de compra com a data do PDF")}
"""


def secao_ccb():
    """Liberação de crédito da CCB: a outra parte é a sócia emitente; e o número/data do contrato vêm da CCB."""
    comp = glob.glob(os.path.join(RAIZ_D4, "**", "*_Comprovante-liberacao-credito.pdf"), recursive=True)
    ccb = glob.glob(os.path.join(RAIZ_D4, "**", "*_CCB.pdf"), recursive=True)
    assert len(comp) == 1 and len(ccb) == 1, (comp, ccb)
    devedora = _bloco(_linhas(comp[0]), "DEVEDORA (EMITENTE DA CCB)")
    # Chave pelo nome: o CPF fictício da CCB repete o de outra sócia (Goiânia), então o CPF não identifica a pessoa.
    _, _, chave_pf = chaves_pessoa(devedora["nome"], devedora["doc"])
    assert chave_pf == "pes:pf:helena_duarte_lima", chave_pf
    cab = next(ln for ln in _linhas(ccb[0]) if ln.startswith("Nº CCB-"))
    numero = re.search(r"CCB-\d{4}-\d+", cab).group(0)
    emissao = _data_br(cab.split("emitida em", 1)[1])
    k_comp = "nrm:comp:extdoc:" + rel_d4(comp[0]) + ":1"
    k_ccb = "nrm:ccred:extdoc:" + rel_d4(ccb[0]) + ":1"
    return 2, f"""-- ===== CCB {numero}: liberação de crédito e contrato =====
-- A CCB é dívida pessoal da sócia {devedora['nome']} (emitente/devedora); o crédito entrou na conta da Rota Sul
-- "por ordem expressa da EMITENTE". Para a empresa, a outra parte do comprovante é a sócia, não a própria empresa.
UPDATE erp.comprovante SET contraparte_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = {q(chave_pf)})
 WHERE chave = {q(k_comp)} AND contraparte_pessoa_id IN ({PROPRIAS_SQL});
{conferir(1, f"SELECT 1 FROM erp.comprovante c JOIN erp.pessoa p ON p.id = c.contraparte_pessoa_id WHERE c.chave = {q(k_comp)} AND p.chave = {q(chave_pf)}", "CCB liberação com a sócia como outra parte")}
-- O número do contrato tinha o texto da conta pessoal; a data era a da liberação (a CCB foi emitida antes).
UPDATE erp.contrato_credito SET numero_contrato = {q(numero)}, data_contratacao = DATE {q(emissao)} WHERE chave = {q(k_ccb)};
{conferir(1, f"SELECT 1 FROM erp.contrato_credito WHERE chave = {q(k_ccb)} AND numero_contrato = {q(numero)} AND data_contratacao = DATE {q(emissao)}", "CCB número e data do contrato")}
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    secoes = [secao_g13_nfe_compra(), secao_ccb()]
    corpo = "\n".join(s for _, s in secoes)
    sql = f"""-- D3 · SQL 15b: correções que o SQL 15 não cobriu (gerado por docs/revisao_d3_sql/gerar_sql15b.py; não editar à mão).
-- Fonte: os próprios PDFs do acervo D4. Rodar uma vez só, depois do SQL 15.
-- Tudo ou nada: cada seção confere a contagem; se não bater, nada é gravado. Nada do D2 é alterado.
-- Redigido com apoio de IA (Claude).
BEGIN;

{corpo}
COMMIT;
"""
    with open(SAIDA, "w", encoding="utf-8", newline="\n") as f:
        f.write(sql)
    print(f"{SAIDA}: " + ", ".join(f"seção {i + 1} = {n} registros" for i, (n, _) in enumerate(secoes)))


if __name__ == "__main__":
    main()
