"""Lê nos PDFs de comprovante bancário quem é a outra parte (contraparte). Só leitura.

Usado pelo gerar_sql15.py (seção G04). Regra por tipo de comprovante, sempre pelo que o PDF escreve:
  PIX/TED recebido      → bloco "QUEM PAGOU"
  PIX enviado           → bloco "QUEM RECEBEU"
  pagamento de tributo  → "ÓRGÃO" do bloco "ARRECADADOR" (se o PDF não traz órgão, não há o que corrigir)
  crédito de cartão     → "ORIGEM" (a credenciadora)
  aviso de tarifas      → o banco que emite o aviso (cabeçalho)
  depósito em espécie   → a própria empresa deposita na própria conta: está certo, não entra
"""
import re

import fitz  # PyMuPDF

FICT = re.compile(r"\s*\((fict[ií]ci[oa]s?|fictitious)\)\s*$", re.I)


def _linhas(path):
    with fitz.open(path) as doc:
        return [ln.strip() for pg in doc for ln in pg.get_text().splitlines() if ln.strip()]


def _depois(ls, rotulo, inicio=0):
    """Valor da linha seguinte ao primeiro rótulo exato a partir de 'inicio'."""
    for i in range(inicio, len(ls) - 1):
        if ls[i] == rotulo:
            return i, ls[i + 1]
    return None, None


def _bloco(ls, titulo):
    """Nome e documento (CNPJ/CPF) do bloco que começa em 'titulo'."""
    i, _ = _depois(ls, titulo)
    if i is None:
        return None
    _, nome = _depois(ls, "NOME", i)
    doc = None
    for j in range(i, min(i + 8, len(ls) - 1)):
        if ls[j] in ("CNPJ", "CPF", "CNPJ / CPF"):
            doc = re.sub(r"\D", "", ls[j + 1].split("(")[0])
            break
    return {"nome": FICT.sub("", nome or "").strip(), "doc": doc}


def contraparte(path, subtipo):
    """Devolve {'nome', 'doc'} da outra parte, ou None se o PDF não permite corrigir."""
    ls = _linhas(path)
    if subtipo in ("comprovante_pix_recebido", "comprovante_pix_recebido_pf", "comprovante_ted_recebido"):
        return _bloco(ls, "QUEM PAGOU")
    if subtipo == "comprovante_pix_enviado":
        return _bloco(ls, "QUEM RECEBEU")
    if subtipo == "comprovante_pagto_tributo":
        _, orgao = _depois(ls, "ÓRGÃO")
        return {"nome": orgao, "doc": None} if orgao else None
    if subtipo == "comprovante_credito_cartao":
        _, origem = _depois(ls, "ORIGEM")
        return {"nome": FICT.sub("", origem), "doc": None} if origem else None
    if subtipo == "aviso_debito_tarifas":
        # Cabeçalho: a 1ª linha que termina em "S.A." antes do título do aviso é o banco emissor.
        for ln in ls[:8]:
            if ln.endswith("S.A."):
                return {"nome": ln, "doc": None}
    return None


def beneficiario_recibo(path):
    """Quem assina o recibo (linha depois do traço de assinatura) e o CNPJ/CPF dele."""
    ls = _linhas(path)
    i = next(k for k, ln in enumerate(ls) if set(ln) == {"_"})
    nome = FICT.sub("", ls[i + 1]).strip()
    m = re.match(r"CNPJ\s+([\d./-]+)", ls[i + 2]) if i + 2 < len(ls) else None
    if not m:  # pessoa física: o CPF vem no texto ("Eu, <nome>, CPF ...")
        m = re.search(r"CPF\s+([\d.-]{14})", " ".join(ls))
    return {"nome": nome, "doc": re.sub(r"\D", "", m.group(1)) if m else None}


def _cabecalho(ls):
    """Nome de quem emite o documento: as linhas do topo, logo depois do aviso didático, até o endereço ou o título."""
    i = next(k for k, ln in enumerate(ls) if ln.startswith("Material de ensino") or ln.endswith("identificadores fictícios"))
    partes = []
    for ln in ls[i + 1:i + 6]:
        if ln in ("PP",) or len(ln) <= 3:
            continue  # logotipo em sigla
        if re.match(r"(Rua|Rod\.|Av\.|Distribuidora fictícia|Operadora fictícia|DANFE|FATURA|CNPJ)", ln):
            break
        partes.append(ln)
    return " ".join(partes)


def _cnpj_apos(ls, rotulos, inicio=0):
    for j in range(inicio, len(ls) - 1):
        if ls[j] in rotulos:
            return re.sub(r"\D", "", ls[j + 1].split("(")[0])
        m = re.match(r"CNPJ\s+([\d./-]{18})", ls[j])
        if m and "CNPJ" in rotulos and j >= inicio:
            return re.sub(r"\D", "", m.group(1))
    return None


def partes_documento(path, tipo):
    """Emitente e destinatário de fatura, NF-e de compra ou NF-e de entrada de importação, como o PDF escreve."""
    ls = _linhas(path)
    emit = {"nome": _cabecalho(ls), "doc": None}
    if tipo in ("Fatura_energia", "Fatura_telecom"):
        i = ls.index("CLIENTE")
        j = next(k for k in range(i + 1, len(ls)) if ls[k] == "CNPJ")
        dest = {"nome": " ".join(ls[i + 1:j]), "doc": re.sub(r"\D", "", ls[j + 1].split("(")[0])}
    elif tipo == "NFe_compra":
        emit["doc"] = _cnpj_apos(ls, ("CNPJ EMITENTE", "CNPJ"))
        i = ls.index("DESTINATÁRIO")
        dest = {"nome": None, "doc": _cnpj_apos(ls, ("CNPJ",), i)}
    elif tipo == "NFe_entrada_importacao":
        i = ls.index("REMETENTE (EXPORTADOR)")
        j = ls.index("PAÍS", i)
        dest = {"nome": " ".join(ls[i + 2:j]), "doc": None}
    else:
        raise ValueError(tipo)
    return emit, dest


def _centavos(txt):
    return int(re.sub(r"\D", "", txt))


def desconto_nfe(path):
    """Desconto comercial da NF-e (linha "(–) Desconto" do quadro de itens), em centavos; None se não há."""
    ls = _linhas(path)
    for k, ln in enumerate(ls[:-1]):
        if ln.startswith("(–) Desconto") or ln.startswith("(-) Desconto"):
            return _centavos(ls[k + 1])
    return None


def tributos_informativos(path):
    """Valores (centavos) do quadro "TRIBUTOS INCLUÍDOS NO VALOR (INFORMATIVO...)" da fatura, na ordem do PDF."""
    ls = _linhas(path)
    i = next((k for k, ln in enumerate(ls) if ln.startswith("TRIBUTOS INCLUÍDOS")), None)
    if i is None:
        return []
    vals, k = [], ls.index("Valor", i) + 1
    while k + 3 < len(ls) and ls[k] in ("ICMS", "PIS", "COFINS", "PIS/COFINS"):
        vals.append(_centavos(ls[k + 3]))
        k += 4
    return vals


def itens_nfse(path):
    """Linhas de serviço da NFS-e (descrição, centavos) e o "VALOR TOTAL DOS SERVIÇOS"."""
    ls = _linhas(path)
    k = ls.index("Valor", ls.index("DISCRIMINAÇÃO DOS SERVIÇOS")) + 1
    itens, buf = [], []
    while ls[k] != "VALOR TOTAL DOS SERVIÇOS":
        if re.fullmatch(r"[\d.]+,\d\d", ls[k]):
            itens.append((" ".join(buf), _centavos(ls[k])))
            buf = []
        else:
            buf.append(ls[k])
        k += 1
    return itens, _centavos(ls[k + 1])


def exportador_cambio(path):
    """Nome do "BENEFICIÁRIO NO EXTERIOR" do contrato de câmbio (o exportador; o banco fica em outro campo)."""
    ls = _linhas(path)
    i = ls.index("BENEFICIÁRIO NO EXTERIOR")
    return " ".join(ls[i + 2:ls.index("PAÍS", i)])


def valor_boleto(path):
    """Valor do boleto (linha depois de "VALOR" e "R$"), em centavos."""
    ls = _linhas(path)
    i = ls.index("VALOR")
    return _centavos(ls[i + 2] if ls[i + 1] == "R$" else ls[i + 1])
