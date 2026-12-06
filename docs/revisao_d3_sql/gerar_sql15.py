"""Gera o 15_correcao_importacao.sql: corrige no banco o que a importação antiga gravou diferente do PDF.

Uso (de plataforma/): python docs/revisao_d3_sql/gerar_sql15.py
Lê só os PDFs do acervo (../D4). Cada seção corrige um grupo do validador (validacao/achados_agrupados.md).
Cada seção confere a contagem de linhas alteradas; se não bater, o SQL inteiro é desfeito (RAISE EXCEPTION).
Nada do D2 é alterado: só registros dos estabelecimentos 3, 4 (Rota Sul D4) e 5 (Meia Ponte).
"""
import glob
import os
import re
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import conferir_vendas as cv  # noqa: E402
import contraparte_pdf  # noqa: E402

RAIZ_D4 = os.path.normpath(os.path.join(AQUI, "..", "..", "..", "D4"))
SAIDA = os.path.join(AQUI, "15_correcao_importacao.sql")


def q(txt):
    return "'" + str(txt).replace("'", "''") + "'"


def rel_d4(path):
    return "D4/" + os.path.relpath(path, RAIZ_D4).replace("\\", "/")


def conferir(n_esperado, sql_contagem, rotulo):
    """Bloco que aborta a transação se a contagem não for a esperada."""
    return f"""DO $$ DECLARE n int; BEGIN
  SELECT count(*) INTO n FROM ({sql_contagem}) x;
  IF n <> {n_esperado} THEN RAISE EXCEPTION '{rotulo}: esperado {n_esperado}, achado %', n; END IF;
END $$;"""


def secao_g01():
    """E-01: as 183 NF-e de venda de Goiânia vão da Rota Sul (est. 3) para a Meia Ponte (est. 5)."""
    pdfs = sorted(glob.glob(os.path.join(RAIZ_D4, "Goiania_PDFs_individuais", "*", "NFe_emitidas", "*.pdf")))
    linhas = []
    for p in pdfs:
        nf = cv.ler_nfe(p)
        linhas.append(f"  ({q('nrm:df:extdoc:' + rel_d4(p) + ':1')}, {q(nf['uf'])}, {int(nf['ind_ie'])})")
    n = len(linhas)
    valores = ",\n".join(linhas)
    return n, f"""-- ===== G01 (E-01): {n} NF-e de venda de Goiânia → Meia Ponte =====
-- O PDF diz: emitente Meia Ponte Pneus e Acessórios Ltda – ME (CNPJ 41.234.567/0001-01), Goiânia/GO.
CREATE TEMP TABLE g01_nfe (chave text PRIMARY KEY, uf char(2), ind_ie smallint) ON COMMIT DROP;
INSERT INTO g01_nfe VALUES
{valores};

{conferir(n, "SELECT 1 FROM erp.documento_fiscal d JOIN g01_nfe g ON g.chave = d.chave WHERE d.tipo_documento = 'NFe' AND d.estabelecimento_id = (SELECT id FROM erp.estabelecimento WHERE chave = 'est:rota_sul_d4:matriz')", "G01 NF-e na Rota Sul antes da correção")}

-- Transações de uma nota só (tx:NFnnnn): mudam de empresa junto com a nota.
UPDATE erp.transacao t SET
  empresa_id = (SELECT id FROM erp.empresa WHERE chave = 'emp:meia_ponte'),
  estabelecimento_id = (SELECT id FROM erp.estabelecimento WHERE chave = 'est:meia_ponte:matriz')
 WHERE t.id IN (SELECT m.transacao_id FROM erp.transacao_membro m JOIN g01_nfe g ON g.chave = m.membro_chave)
   AND (SELECT count(*) FROM erp.transacao_membro x WHERE x.transacao_id = t.id) = 1;

UPDATE erp.documento_fiscal d SET
  estabelecimento_id = (SELECT id FROM erp.estabelecimento WHERE chave = 'est:meia_ponte:matriz'),
  emitente_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = 'pes:pj:41234567000101'),
  uf_destino = g.uf,
  ind_ie_destinatario = g.ind_ie
  FROM g01_nfe g
 WHERE g.chave = d.chave AND d.tipo_documento = 'NFe';

{conferir(n, "SELECT 1 FROM erp.documento_fiscal d JOIN g01_nfe g ON g.chave = d.chave WHERE d.estabelecimento_id = (SELECT id FROM erp.estabelecimento WHERE chave = 'est:meia_ponte:matriz') AND d.emitente_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = 'pes:pj:41234567000101') AND d.uf_destino IS NOT NULL", "G01 NF-e na Meia Ponte depois da correção")}
{conferir(n, "SELECT 1 FROM erp.transacao t JOIN erp.transacao_membro m ON m.transacao_id = t.id JOIN g01_nfe g ON g.chave = m.membro_chave WHERE t.empresa_id = (SELECT id FROM erp.empresa WHERE chave = 'emp:meia_ponte')", "G01 transações na Meia Ponte")}
"""


PROPRIAS_SQL = ("(SELECT id FROM erp.pessoa WHERE chave IN ('pes:pj:12345678000190', 'pes:pj:12345678000277', "
                "'pes:pj:41234567000101'))")
SUBTIPOS_COMP = ("comprovante_pix_recebido", "comprovante_pix_recebido_pf", "comprovante_ted_recebido",
                 "comprovante_pix_enviado", "comprovante_pagto_tributo", "comprovante_credito_cartao",
                 "aviso_debito_tarifas")


def slug(txt):
    s = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def chaves_pessoa(nome, doc):
    """(tipo, chave principal, chave alternativa) no padrão do cadastro: pes:pj:<CNPJ>, pes:pf:<CPF> ou
    pes:pf:<nome> (sócios), pes:pj:<nome> (órgão ou banco sem CNPJ no PDF)."""
    if doc and len(doc) == 14:
        return "PJ", f"pes:pj:{doc}", f"pes:pj:{doc}"
    if doc and len(doc) == 11:
        return "PF", f"pes:pf:{doc}", f"pes:pf:{slug(nome)}"
    return "PJ", f"pes:pj:{slug(nome)}", f"pes:pj:{slug(nome)}"


EST_D4_SQL = ("(SELECT id FROM erp.estabelecimento WHERE chave IN ('est:rota_sul_d4:matriz', "
              "'est:rota_sul_d4:filial_itajai', 'est:meia_ponte:matriz'))")


def sql_outra_parte(rotulo, tabela, coluna, temp, linhas, explicacao):
    """SQL que troca a própria empresa pela outra parte lida no PDF.
    linhas: (chave do registro, subtipo, nome, CNPJ/CPF). Cria a pessoa que falta; só muda o que aponta para a própria empresa."""
    vals = []
    for chave, st, nome, doc in linhas:
        tipo, ch, alt = chaves_pessoa(nome, doc)
        vals.append(f"  ({q(chave)}, {q(st)}, {q(tipo)}, {q(ch)}, {q(alt)}, {q(nome)})")
    n = len(vals)
    valores = ",\n".join(vals)
    return n, f"""-- ===== {rotulo} ({n} PDFs lidos) =====
{explicacao}
-- Só muda o registro que hoje aponta para a própria empresa; o que já está certo não é tocado.
CREATE TEMP TABLE {temp} (chave text PRIMARY KEY, subtipo text, tipo_pessoa text, chave_pessoa text, chave_alt text, nome text) ON COMMIT DROP;
INSERT INTO {temp} VALUES
{valores};

{conferir(n, f"SELECT 1 FROM erp.{tabela} c JOIN {temp} g ON g.chave = c.chave AND g.subtipo = c.subtipo WHERE c.estabelecimento_id IN {EST_D4_SQL}", rotulo + ": registros achados no banco")}

-- Pessoas que o PDF mostra e o cadastro ainda não tem.
INSERT INTO erp.pessoa (chave, tipo_pessoa, nome_canonico, origem_registro, status_validacao)
SELECT DISTINCT ON (g.chave_pessoa) g.chave_pessoa, g.tipo_pessoa, g.nome, 'acervo_sigaa', 'acervo_referencia'
  FROM {temp} g
  JOIN erp.{tabela} c ON c.chave = g.chave AND c.{coluna} IN {PROPRIAS_SQL}
 WHERE NOT EXISTS (SELECT 1 FROM erp.pessoa p WHERE p.chave IN (g.chave_pessoa, g.chave_alt))
 ORDER BY g.chave_pessoa
ON CONFLICT (chave) DO NOTHING;

UPDATE erp.{tabela} c SET {coluna} = COALESCE(
    (SELECT id FROM erp.pessoa WHERE chave = g.chave_pessoa), (SELECT id FROM erp.pessoa WHERE chave = g.chave_alt))
  FROM {temp} g
 WHERE g.chave = c.chave AND c.{coluna} IN {PROPRIAS_SQL};

{conferir(0, f"SELECT 1 FROM erp.{tabela} c JOIN {temp} g ON g.chave = c.chave WHERE c.{coluna} IN {PROPRIAS_SQL} OR c.{coluna} IS NULL", rotulo + ": ainda com a própria empresa")}
"""


def _pdfs_por_subtipo(subtipos):
    for p in sorted(glob.glob(os.path.join(RAIZ_D4, "**", "*.pdf"), recursive=True)):
        m = re.search(r"_\d\d_([A-Za-z-]+)\.pdf$", p)
        st = m.group(1).lower().replace("-", "_") if m else None
        if st in subtipos:
            yield p, st


def secao_g04_comprovantes():
    """G04: comprovante bancário com a própria empresa como contraparte → a outra parte que o PDF mostra."""
    linhas = []
    for p, st in _pdfs_por_subtipo(SUBTIPOS_COMP):
        cp = contraparte_pdf.contraparte(p, st)
        if cp:  # sem cp o PDF não diz quem é a outra parte (ex.: DAS sem órgão): fica como está
            linhas.append(("nrm:comp:extdoc:" + rel_d4(p) + ":1", st, cp["nome"], cp["doc"]))
    return sql_outra_parte("G04: comprovantes com a própria empresa como contraparte", "comprovante",
                           "contraparte_pessoa_id", "g04_comp", linhas,
                           "-- Regra por tipo (contraparte_pdf.py): PIX/TED recebido → quem pagou; PIX enviado → quem recebeu;\n"
                           "-- tributo → órgão arrecadador; cartão → credenciadora; tarifas → banco. Depósito em espécie fica.")


def secao_g04_recibos():
    """G04: recibo com a própria empresa como beneficiária → quem assina o recibo."""
    linhas = []
    for p, st in _pdfs_por_subtipo({"recibo_aluguel", "recibo_autonomo", "recibo_prolabore", "recibo_retirada_socio"}):
        b = contraparte_pdf.beneficiario_recibo(p)
        linhas.append(("nrm:rec:extdoc:" + rel_d4(p) + ":1", st.removeprefix("recibo_"), b["nome"], b["doc"]))
    return sql_outra_parte("G04: recibos com a própria empresa como beneficiária", "recibo", "beneficiario_pessoa_id",
                           "g04_rec", linhas, "-- Beneficiário é quem assina o recibo (locadora, autônomo, sócio).")


def secao_filial_e07():
    """E-07 e G03: CNPJ da filial (0002-77, como em todos os PDFs), nome da pessoa da filial e as TED entre
    matriz e filial (mesma titularidade) que ficaram sem contraparte."""
    enviadas = sorted(glob.glob(os.path.join(RAIZ_D4, "**", "*Comprovante-TED-enviada.pdf"), recursive=True))
    recebidas = sorted(glob.glob(os.path.join(RAIZ_D4, "**", "*Comprovante-TED-recebida.pdf"), recursive=True))
    nome_filial = None
    for p in enviadas:
        ls = contraparte_pdf._linhas(p)
        i = ls.index("DESTINO (CREDITADA)")
        assert ls[i + 2].endswith("Filial Itajaí/SC") and ls[i + 4].startswith("12.345.678/0002-77"), p
        nome_filial = ls[i + 2]
    for p in recebidas:
        ls = contraparte_pdf._linhas(p)
        assert ls[ls.index("ORIGEM") + 2].endswith("Matriz"), p
    ne, nr = len(enviadas), len(recebidas)
    est4 = "(SELECT id FROM erp.estabelecimento WHERE chave = 'est:rota_sul_d4:filial_itajai')"
    est3 = "(SELECT id FROM erp.estabelecimento WHERE chave = 'est:rota_sul_d4:matriz')"
    return ne + nr, f"""-- ===== E-07 e G03: filial de Itajaí =====
-- Todos os PDFs trazem o CNPJ da filial como 12.345.678/0002-77; o cadastro tinha 0002-71 (erro de digitação).
UPDATE erp.estabelecimento SET cnpj = '12.345.678/0002-77'
 WHERE chave = 'est:rota_sul_d4:filial_itajai' AND cnpj = '12.345.678/0002-71';
{conferir(1, "SELECT 1 FROM erp.estabelecimento WHERE chave = 'est:rota_sul_d4:filial_itajai' AND cnpj = '12.345.678/0002-77'", "E-07 CNPJ da filial")}

-- Pessoa da filial: o nome tinha o CNPJ colado; fica o nome que o PDF escreve.
UPDATE erp.pessoa SET nome_canonico = {q(nome_filial)} WHERE chave = 'pes:pj:12345678000277';

-- TED entre contas de mesma titularidade: a outra parte é o outro estabelecimento da Rota Sul.
-- {ne} TED enviadas pela matriz (destino: filial 0002-77) e {nr} TED recebidas pela filial (origem: matriz).
UPDATE erp.comprovante SET contraparte_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = 'pes:pj:12345678000277')
 WHERE estabelecimento_id = {est3} AND subtipo = 'comprovante_ted_enviada' AND contraparte_pessoa_id IS NULL;
UPDATE erp.comprovante SET contraparte_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = 'pes:pj:12345678000190')
 WHERE estabelecimento_id = {est4} AND subtipo = 'comprovante_ted_recebida' AND contraparte_pessoa_id IS NULL;
{conferir(ne, f"SELECT 1 FROM erp.comprovante WHERE estabelecimento_id = {est3} AND subtipo = 'comprovante_ted_enviada' AND contraparte_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = 'pes:pj:12345678000277')", "G03 TED enviadas à filial")}
{conferir(nr, f"SELECT 1 FROM erp.comprovante WHERE estabelecimento_id = {est4} AND subtipo = 'comprovante_ted_recebida' AND contraparte_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = 'pes:pj:12345678000190')", "G03 TED recebidas da matriz")}
"""


TIPOS_DOC = {"Fatura-energia": "Fatura_energia", "Fatura-telecom": "Fatura_telecom", "NFe-compra": "NFe_compra",
             "NFe-entrada-importacao": "NFe_entrada_importacao"}
# PDF sem CNPJ do emitente/remetente: a pessoa já cadastrada com esse nome (conferido no banco em 05/12/2026).
SEM_CNPJ = {"Energia Sul Distribuidora S.A.": "pes:pj:31445566000151",
            "Energia Centro-Oeste Distribuidora S.A.": "pes:pj:42556677000151",
            "Telecom Sul Comunicações S.A.": "pes:pj:31667788000119",
            "Meia Ponte Pneus e Acessórios Ltda – ME": "pes:pj:41234567000101",
            "Deccan Coast Rubber Industries Pvt Ltd": "pes:ext:deccan_coast_rubber_industries_pvt_ltd_14_marina"}


def secao_g03_documentos():
    """G03 e G04: faturas, NF-e de compra e NF-e de entrada de importação com emitente ou destinatário vazio ou trocado."""
    linhas = []
    for p in sorted(glob.glob(os.path.join(RAIZ_D4, "**", "*.pdf"), recursive=True)):
        m = re.search(r"_\d\d_(Fatura-energia|Fatura-telecom|NFe-compra|NFe-entrada-importacao)", p)
        if not m:
            continue
        tipo = TIPOS_DOC[m.group(1)]
        emit, dest = contraparte_pdf.partes_documento(p, tipo)
        ch_e = f"pes:pj:{emit['doc']}" if emit["doc"] else SEM_CNPJ[emit["nome"]]
        ch_d = f"pes:pj:{dest['doc']}" if dest["doc"] else SEM_CNPJ[dest["nome"]]
        linhas.append(f"  ({q('nrm:df:extdoc:' + rel_d4(p) + ':1')}, {q(tipo)}, {q(ch_e)}, {q(ch_d)})")
    n = len(linhas)
    valores = ",\n".join(linhas)
    cond = f"d.estabelecimento_id IN {EST_D4_SQL}"
    return n, f"""-- ===== G03/G04: emitente e destinatário de faturas e NF-e de compra/entrada ({n} PDFs lidos) =====
-- Faturas: emitente = concessionária do cabeçalho; destinatário = CLIENTE. NF-e de compra: emitente = fornecedor
-- (não a Meia Ponte). NF-e de entrada de importação: emitente = a própria importadora; destinatário = o exportador.
CREATE TEMP TABLE g03_doc (chave text PRIMARY KEY, tipo_documento text, emitente text, destinatario text) ON COMMIT DROP;
INSERT INTO g03_doc VALUES
{valores};

{conferir(n, f"SELECT 1 FROM erp.documento_fiscal d JOIN g03_doc g ON g.chave = d.chave AND g.tipo_documento = d.tipo_documento JOIN erp.pessoa e ON e.chave = g.emitente JOIN erp.pessoa r ON r.chave = g.destinatario WHERE {cond}", "G03 documentos e pessoas achados no banco")}

UPDATE erp.documento_fiscal d SET
  emitente_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = g.emitente),
  destinatario_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = g.destinatario)
  FROM g03_doc g
 WHERE g.chave = d.chave AND {cond};

{conferir(n, f"SELECT 1 FROM erp.documento_fiscal d JOIN g03_doc g ON g.chave = d.chave WHERE d.emitente_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = g.emitente) AND d.destinatario_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = g.destinatario)", "G03 documentos com as partes do PDF")}
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    secoes = [secao_g01(), secao_filial_e07(), secao_g04_comprovantes(), secao_g04_recibos(), secao_g03_documentos()]
    corpo = "\n".join(s for _, s in secoes)
    sql = f"""-- D3 · SQL 15: correção dos dados importados (gerado por docs/revisao_d3_sql/gerar_sql15.py; não editar à mão).
-- Fonte: os próprios PDFs do acervo D4. Achados do validador em validacao/achados_agrupados.md.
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
