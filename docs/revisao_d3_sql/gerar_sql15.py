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


ITEM_FALSO = "i.descricao = 'Item' AND i.codigo_item_documento IS NULL AND i.quantidade_micro IS NULL"


def _fora_goiania(p):
    return "Goiania_PDFs_individuais" not in p


def _valores(linhas):
    return ",\n".join(linhas)


def secao_g06_descontos():
    """G06: o desconto comercial da NF-e virou um item positivo "Item". Passa a ser a linha "(–) Desconto comercial",
    negativa, como no quadro de itens do PDF (a soma dos itens volta a bater com o total da nota)."""
    linhas = []
    for p in sorted(glob.glob(os.path.join(RAIZ_D4, "**", "*.pdf"), recursive=True)):
        if _fora_goiania(p) and re.search(r"_\d\d_NFe-(compra-)?\d+\.pdf$", p):
            d = contraparte_pdf.desconto_nfe(p)
            if d:
                linhas.append(f"  ({q('nrm:df:extdoc:' + rel_d4(p) + ':1')}, {d})")
    n = len(linhas)
    base = f"FROM g06_desc g JOIN erp.documento_fiscal d ON d.chave = g.chave JOIN erp.documento_fiscal_item i ON i.documento_fiscal_id = d.id WHERE d.estabelecimento_id IN {EST_D4_SQL}"
    return n, f"""-- ===== G06: desconto comercial gravado como item positivo ({n} NF-e da Rota Sul) =====
CREATE TEMP TABLE g06_desc (chave text PRIMARY KEY, desconto bigint) ON COMMIT DROP;
INSERT INTO g06_desc VALUES
{_valores(linhas)};

{conferir(n, f"SELECT 1 {base} AND {ITEM_FALSO} AND i.valor_total_centavos = g.desconto", "G06 item falso com o valor do desconto do PDF")}
{conferir(n, f"SELECT 1 {base} AND {ITEM_FALSO}", "G06 um único item falso por nota")}

UPDATE erp.documento_fiscal_item i SET descricao = '(–) Desconto comercial', valor_total_centavos = -g.desconto
  FROM g06_desc g JOIN erp.documento_fiscal d ON d.chave = g.chave
 WHERE i.documento_fiscal_id = d.id AND d.estabelecimento_id IN {EST_D4_SQL} AND {ITEM_FALSO} AND i.valor_total_centavos = g.desconto;

{conferir(n, f"SELECT 1 {base} AND i.descricao = '(–) Desconto comercial' AND i.valor_total_centavos = -g.desconto", "G06 descontos negativos")}
"""


def secao_g07_tributos_fatura():
    """G07: os tributos do quadro informativo da fatura (ICMS, PIS, COFINS já incluídos no valor) viraram itens.
    Saem: o total da fatura já está certo sem eles. (As faturas de Goiânia foram importadas sem esses itens.)"""
    linhas = []
    for p in sorted(glob.glob(os.path.join(RAIZ_D4, "**", "*Fatura-*.pdf"), recursive=True)):
        if _fora_goiania(p):
            v = contraparte_pdf.tributos_informativos(p)
            if v:
                linhas.append(f"  ({q('nrm:df:extdoc:' + rel_d4(p) + ':1')}, {len(v)}, {sum(v)})")
    n = len(linhas)
    agg = (f"SELECT g.chave FROM g07_trib g JOIN erp.documento_fiscal d ON d.chave = g.chave "
           f"JOIN erp.documento_fiscal_item i ON i.documento_fiscal_id = d.id WHERE d.estabelecimento_id IN {EST_D4_SQL} AND {ITEM_FALSO} "
           f"GROUP BY g.chave, g.n, g.soma HAVING count(*) = g.n AND sum(i.valor_total_centavos) = g.soma")
    return n, f"""-- ===== G07: tributos informativos de fatura gravados como itens ({n} faturas da Rota Sul) =====
CREATE TEMP TABLE g07_trib (chave text PRIMARY KEY, n int, soma bigint) ON COMMIT DROP;
INSERT INTO g07_trib VALUES
{_valores(linhas)};

{conferir(n, agg, "G07 itens falsos iguais aos tributos informativos do PDF")}

DELETE FROM erp.documento_fiscal_item i
 USING g07_trib g, erp.documento_fiscal d
 WHERE d.chave = g.chave AND i.documento_fiscal_id = d.id AND d.estabelecimento_id IN {EST_D4_SQL} AND {ITEM_FALSO};

{conferir(n, "SELECT 1 FROM g07_trib g JOIN erp.documento_fiscal d ON d.chave = g.chave WHERE d.valor_total_centavos = (SELECT sum(i.valor_total_centavos) FROM erp.documento_fiscal_item i WHERE i.documento_fiscal_id = d.id)", "G07 total da fatura = soma dos itens")}
"""


def secao_g11_nfse():
    """G11: NFS-e do despachante (Cais Norte) com total zero e só a linha de honorários. Entram a linha de
    reembolso de despesas e o "VALOR TOTAL DOS SERVIÇOS" do PDF."""
    itens, docs = [], []
    for p in sorted(glob.glob(os.path.join(RAIZ_D4, "**", "*_NFSe-*.pdf"), recursive=True)):
        if not _fora_goiania(p):
            continue
        linhas_pdf, total = contraparte_pdf.itens_nfse(p)
        if not linhas_pdf[0][0].startswith("Honorários – serviços de despacho"):
            continue
        ch = rel_d4(p) + ":1"
        docs.append(f"  ({q('nrm:df:extdoc:' + ch)}, {total}, {len(linhas_pdf)})")
        for k, (desc, v) in enumerate(linhas_pdf, 1):
            itens.append(f"  ({q('nrm:df:extdoc:' + ch)}, {q('nrm:dfi:extdoc:' + ch + ':' + str(k))}, {k}, {q(desc)}, {v})")
    n = len(docs)
    return n, f"""-- ===== G11: NFS-e do despachante com total zero ({n} notas) =====
CREATE TEMP TABLE g11_doc (chave text PRIMARY KEY, total bigint, n int) ON COMMIT DROP;
INSERT INTO g11_doc VALUES
{_valores(docs)};
CREATE TEMP TABLE g11_item (doc text, chave text PRIMARY KEY, n_item int, descricao text, valor bigint) ON COMMIT DROP;
INSERT INTO g11_item VALUES
{_valores(itens)};

{conferir(n, f"SELECT 1 FROM g11_doc g JOIN erp.documento_fiscal d ON d.chave = g.chave WHERE d.tipo_documento = 'NFSe' AND d.valor_total_centavos = 0 AND d.estabelecimento_id IN {EST_D4_SQL}", "G11 NFS-e com total zero")}
-- A linha que já existe tem de ser a do PDF (mesma chave, mesmo valor).
{conferir(0, "SELECT 1 FROM erp.documento_fiscal_item i JOIN g11_item g ON g.chave = i.chave WHERE i.valor_total_centavos <> g.valor", "G11 linha existente diferente do PDF")}

INSERT INTO erp.documento_fiscal_item (chave, documento_fiscal_id, n_item, descricao, valor_total_centavos, moeda)
SELECT g.chave, d.id, g.n_item, g.descricao, g.valor, 'BRL'
  FROM g11_item g JOIN erp.documento_fiscal d ON d.chave = g.doc
ON CONFLICT (chave) DO NOTHING;

UPDATE erp.documento_fiscal d SET valor_total_centavos = g.total FROM g11_doc g WHERE g.chave = d.chave AND d.valor_total_centavos = 0;

{conferir(n, "SELECT 1 FROM g11_doc g JOIN erp.documento_fiscal d ON d.chave = g.chave WHERE d.valor_total_centavos = g.total AND g.total = (SELECT sum(i.valor_total_centavos) FROM erp.documento_fiscal_item i WHERE i.documento_fiscal_id = d.id) AND g.n = (SELECT count(*) FROM erp.documento_fiscal_item i WHERE i.documento_fiscal_id = d.id)", "G11 NFS-e com total e linhas do PDF")}
"""


def secao_g11_boletos():
    """G11: boletos de aluguel de Goiânia gravados com valor zero → o VALOR do boleto."""
    linhas = [f"  ({q('nrm:tit:extdoc:' + rel_d4(p) + ':1')}, {contraparte_pdf.valor_boleto(p)})"
              for p in sorted(glob.glob(os.path.join(RAIZ_D4, "Goiania_PDFs_individuais", "**", "*Boleto-aluguel.pdf"), recursive=True))]
    n = len(linhas)
    return n, f"""-- ===== G11: boletos de aluguel de Goiânia com valor zero ({n}) =====
CREATE TEMP TABLE g11_bol (chave text PRIMARY KEY, valor bigint) ON COMMIT DROP;
INSERT INTO g11_bol VALUES
{_valores(linhas)};

{conferir(n, f"SELECT 1 FROM erp.titulo t JOIN g11_bol g ON g.chave = t.chave WHERE t.valor_centavos = 0 AND t.estabelecimento_id IN {EST_D4_SQL}", "G11 boletos com valor zero")}
UPDATE erp.titulo t SET valor_centavos = g.valor FROM g11_bol g WHERE g.chave = t.chave AND t.valor_centavos = 0;
{conferir(n, "SELECT 1 FROM erp.titulo t JOIN g11_bol g ON g.chave = t.chave WHERE t.valor_centavos = g.valor", "G11 boletos com o valor do PDF")}
"""


# Exportadores estrangeiros já cadastrados (o nome no cadastro tem o endereço colado; a seção G08 limpa).
EXPORTADORES = {"Deccan Coast Rubber Industries Pvt Ltd": "pes:ext:deccan_coast_rubber_industries_pvt_ltd_14_marina",
                "Lion Harbour Rubber & Moto Parts Pte Ltd": "pes:ext:lion_harbour_rubber_moto_parts_pte_ltd_88_marina",
                "Dragon Pearl Rubber & Moto Parts Co., Ltd": "pes:ext:dragon_pearl_rubber_moto_parts_co_ltd_18_harbour"}


def secao_g05_cambio():
    """G05: no contrato de câmbio o exportador gravado era o banco no exterior → o BENEFICIÁRIO NO EXTERIOR."""
    linhas = [f"  ({q('nrm:camb:extdoc:' + rel_d4(p) + ':1')}, {q(EXPORTADORES[contraparte_pdf.exportador_cambio(p)])})"
              for p in sorted(glob.glob(os.path.join(RAIZ_D4, "**", "*Contrato-cambio.pdf"), recursive=True))]
    n = len(linhas)
    return n, f"""-- ===== G05: exportador do contrato de câmbio ({n} contratos) =====
CREATE TEMP TABLE g05_camb (chave text PRIMARY KEY, exportador text) ON COMMIT DROP;
INSERT INTO g05_camb VALUES
{_valores(linhas)};

{conferir(n, f"SELECT 1 FROM erp.cambio c JOIN g05_camb g ON g.chave = c.chave JOIN erp.pessoa p ON p.chave = g.exportador WHERE c.estabelecimento_id IN {EST_D4_SQL}", "G05 contratos e exportadores achados")}
UPDATE erp.cambio c SET exportador_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = g.exportador) FROM g05_camb g WHERE g.chave = c.chave;
{conferir(n, "SELECT 1 FROM erp.cambio c JOIN g05_camb g ON g.chave = c.chave WHERE c.exportador_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = g.exportador)", "G05 contratos com o exportador do PDF")}
"""


def secao_g08_g10():
    """G08: nomes de pessoa com CNPJ ou endereço colado. G10: número da fatura de telefone (era o texto do plano)
    e número da NF-e de entrada (número da DI com espaço)."""
    nomes = "\n".join(f"UPDATE erp.pessoa SET nome_canonico = {q(nome)} WHERE chave = {q(ch)};" for nome, ch in EXPORTADORES.items())
    meia = "(SELECT id FROM erp.estabelecimento WHERE chave = 'est:meia_ponte:matriz')"
    return 3, f"""-- ===== G08: nomes de pessoa com CNPJ ou endereço colado =====
-- Locadoras e condomínio: tira o " CNPJ ..." do fim do nome (o CNPJ já está na chave da pessoa).
UPDATE erp.pessoa SET nome_canonico = regexp_replace(nome_canonico, '\\s+CNPJ\\s+[0-9./-]+$', '')
 WHERE chave IN ('pes:pj:31112233000101', 'pes:pj:30445566000199', 'pes:pj:31778899000101');
-- Exportadores: o nome como o contrato de câmbio escreve, sem o endereço.
{nomes}
{conferir(0, "SELECT 1 FROM erp.pessoa WHERE chave IN ('pes:pj:31112233000101', 'pes:pj:30445566000199', 'pes:pj:31778899000101', " + ", ".join(q(c) for c in EXPORTADORES.values()) + ") AND (nome_canonico ~ 'CNPJ' OR nome_canonico ~ 'fictitious')", "G08 nomes ainda sujos")}

-- ===== G10: números de documento =====
-- Fatura de telefone de Goiânia: o PDF não tem número; o campo tinha o texto do plano (as da Rota Sul já estão vazias).
UPDATE erp.documento_fiscal SET numero = NULL
 WHERE estabelecimento_id = {meia} AND tipo_documento = 'Fatura_telecom' AND numero = 'Internet fibra 500 Mb + telefonia fixa';
-- NF-e de entrada de importação: o número da DI quebrou linha no PDF e ficou com espaço.
UPDATE erp.documento_fiscal SET numero = replace(numero, '- ', '-')
 WHERE estabelecimento_id = {meia} AND tipo_documento = 'NFe_entrada_importacao' AND numero LIKE '%- %';
{conferir(0, f"SELECT 1 FROM erp.documento_fiscal WHERE estabelecimento_id = {meia} AND tipo_documento = 'Fatura_telecom' AND numero IS NOT NULL", "G10 faturas de telefone com número")}
{conferir(4, f"SELECT 1 FROM erp.documento_fiscal d JOIN erp.di ON di.numero_di = d.numero WHERE d.estabelecimento_id = {meia} AND d.tipo_documento = 'NFe_entrada_importacao'", "G10 NF-e de entrada com o número da DI")}
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    secoes = [secao_g01(), secao_filial_e07(), secao_g04_comprovantes(), secao_g04_recibos(), secao_g03_documentos(),
              secao_g06_descontos(), secao_g07_tributos_fatura(), secao_g11_nfse(), secao_g11_boletos(),
              secao_g05_cambio(), secao_g08_g10()]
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
