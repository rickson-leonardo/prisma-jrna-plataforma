"""Testes puros (sem banco) das Estacoes F4 (NF-e de importacao) e F7 (Fechamento fiscal) do Dossie 3."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

import pytest

from sistema.web import ajuda, emissor_dossie3, repo_d3, rotulos
from sistema.web.app import create_app


def _contexto_f4_sintetico() -> dict[str, Any]:
    emp = {"id": 1, "chave": "emp:rota_sul_d2", "dossie": "D3", "nome_curto": "Empresa Sintetica"}
    docs = [
        {
            "id": 101,
            "chave": "nrm:df:sint:nfe_imp_01",
            "tipo_documento": "NFe_entrada_importacao",
            "numero": "000101",
            "serie": "1",
            "chave_acesso": "52260200000000000101550010000001011000001011",
            "data_emissao": "2026-02-13",
            "emitente": "Meia Ponte Pneus Sintetica Ltda.",
            "destinatario": "Meia Ponte Pneus Sintetica Ltda.",
            "estab_cnpj": "00.000.000/0001-91",
            "natureza_operacao": "Entrada decorrente de importacao sintetica",
            "valor_total_centavos": 25_000_000,
            "moeda": "BRL",
            "doc_ref": "G022_SINT_NFe_01.pdf",
        },
        {
            "id": 102,
            "chave": "nrm:df:sint:nfe_imp_02",
            "tipo_documento": "NFe_entrada_importacao",
            "numero": "000102",
            "serie": "1",
            "chave_acesso": "52260400000000000102550010000001021000001022",
            "data_emissao": "2026-04-10",
            "emitente": "Meia Ponte Pneus Sintetica Ltda.",
            "destinatario": "Meia Ponte Pneus Sintetica Ltda.",
            "estab_cnpj": "00.000.000/0001-91",
            "natureza_operacao": "Entrada decorrente de importacao sintetica 2",
            "valor_total_centavos": 18_000_000,
            "moeda": "BRL",
            "doc_ref": "G099_SINT_NFe_02.pdf",
        },
        {
            "id": 103,
            "chave": "nrm:df:sint:nfe_imp_03",
            "tipo_documento": "NFe_entrada_importacao",
            "numero": "000103",
            "serie": "1",
            "chave_acesso": None,
            "data_emissao": "2026-06-15",
            "emitente": "Meia Ponte Pneus Sintetica Ltda.",
            "destinatario": "Meia Ponte Pneus Sintetica Ltda.",
            "estab_cnpj": "00.000.000/0001-91",
            "natureza_operacao": "Entrada decorrente de importacao sintetica 3",
            "valor_total_centavos": 19_000_000,
            "moeda": "BRL",
            "doc_ref": "G150_SINT_NFe_03.pdf",
        },
        {
            "id": 104,
            "chave": "nrm:df:sint:nfe_imp_04",
            "tipo_documento": "NFe_entrada_importacao",
            "numero": "000104",
            "serie": "1",
            "chave_acesso": None,
            "data_emissao": "2026-08-20",
            "emitente": "Meia Ponte Pneus Sintetica Ltda.",
            "destinatario": "Meia Ponte Pneus Sintetica Ltda.",
            "estab_cnpj": "00.000.000/0001-91",
            "natureza_operacao": "Entrada decorrente de importacao sintetica 4",
            "valor_total_centavos": 21_000_000,
            "moeda": "BRL",
            "doc_ref": "G210_SINT_NFe_04.pdf",
        },
    ]
    itens = [
        {
            "id": 501,
            "documento_fiscal_id": 101,
            "n_item": 1,
            "codigo_item_documento": "ITEM-SINT-01",
            "descricao": "Mercadoria importada sintetica sem CFOP",
            "ncm_hs": "99990001",
            "cfop": None,
            "cst_csosn": None,
            "unidade": "UN",
            "quantidade_micro": 100_000_000,
            "valor_total_centavos": 15_000_000,
        },
        {
            "id": 502,
            "documento_fiscal_id": 101,
            "n_item": 2,
            "codigo_item_documento": "ITEM-SINT-02",
            "descricao": "Mercadoria importada sintetica com CFOP",
            "ncm_hs": "99990002",
            "cfop": "3999",
            "cst_csosn": None,
            "unidade": "UN",
            "quantidade_micro": 50_500_000,
            "valor_total_centavos": 10_000_000,
        },
    ]
    tributos = [
        {
            "id": 601,
            "item_id": 501,
            "documento_fiscal_id": 101,
            "tributo": "II",
            "base_centavos": 15_000_000,
            "aliquota_micro": None,
            "aliquota_texto": "10%",
            "valor_centavos": 1_500_000,
        },
        {
            "id": 602,
            "item_id": 501,
            "documento_fiscal_id": 101,
            "tributo": "IPI",
            "base_centavos": 16_500_000,
            "aliquota_micro": None,
            "aliquota_texto": "5%",
            "valor_centavos": 825_000,
        },
        {
            "id": 603,
            "item_id": 502,
            "documento_fiscal_id": 101,
            "tributo": "II",
            "base_centavos": 10_000_000,
            "aliquota_micro": 100_000,
            "aliquota_texto": None,
            "valor_centavos": 1_000_000,
        },
    ]
    anotacoes = [
        {
            "id": 701,
            "chave": "anot:d3:sintetica001",
            "alvo_tabela": "documento_fiscal",
            "alvo_chave": "nrm:df:sint:nfe_imp_01#cfop",
            "autor": "Contadora Sintetica",
            "dossie": "D3",
            "conteudo": "Item 1 sem CFOP extraido no banco; conferir no PDF original.",
            "criado_em": "2026-12-01",
        }
    ]
    return repo_d3._montar_nfes_importacao(emp, docs, itens, tributos, anotacoes)


def _contexto_f7_sintetico(com_das_pago: bool = True) -> dict[str, Any]:
    emp = {"id": 1, "chave": "emp:rota_sul_d2", "dossie": "D3", "nome_curto": "Empresa Sintetica"}
    apuracoes = [
        {
            "id": 1,
            "competencia": "02/2026",
            "receita_bruta_centavos": 20_000_000,
            "tributo_apurado_centavos": 1_700_000,
        }
    ]
    guias: list[dict[str, Any]] = [
        {
            "id": 11,
            "tipo_guia": "DARE_GO_ICMS_IMP",
            "competencia": None,
            "data_vencimento": "2026-02-20",
            "valor_total_centavos": 5_000_000,
        },
        {
            "id": 12,
            "tipo_guia": "DARE_GO_ST",
            "competencia": "02/2026",
            "data_vencimento": "2026-03-10",
            "valor_total_centavos": 300_000,
        },
        {
            "id": 13,
            "tipo_guia": "GNRE_DF",
            "competencia": "02/2026",
            "data_vencimento": "2026-03-10",
            "valor_total_centavos": 120_000,
        },
    ]
    if com_das_pago:
        guias.append(
            {
                "id": 10,
                "tipo_guia": "DAS",
                "competencia": "02/2026",
                "data_vencimento": "2026-03-20",
                "valor_total_centavos": 1_650_000,
            }
        )
    etapas = [
        {
            "id": 800 + passo,
            "chave": f"fech:d3:022026:p{passo}",
            "competencia": "02/2026",
            "passo": passo,
            "titulo": f"Passo sintetico {passo}",
            "descricao_roteiro": f"Conferencia sintetica do passo {passo}.",
            "situacao": "com_divergencia" if passo == 5 else ("concluida" if passo == 1 else "pendente"),
            "divergencia_texto": "Contabilidade sem dados para Meia Ponte." if passo == 5 else "",
            "causa": "Ausencia de livro diario da Meia Ponte." if passo == 5 else "",
            "impacto": "Impede conciliacao contabil integral." if passo == 5 else "",
            "responsavel": "Contadora RT",
            "prazo_texto": "Antes da entrega",
            "evidencia_ref": f"EV-SINT-0{passo}",
            "status_validacao": "homologado_contadora" if passo == 1 else "pendente_revisao",
            "justificativa_contadora": "Validado." if passo == 1 else None,
        }
        for passo in range(1, 8)
    ]
    return repo_d3._montar_fechamento_fiscal(emp, "02/2026", ["02/2026", "03/2026"], etapas, apuracoes, guias)


def test_repo_f4_montagem_cfop_tributos_e_validacoes() -> None:
    ctx = _contexto_f4_sintetico()
    assert len(ctx["documentos"]) == 4
    assert ctx["documento"]["id"] == 101
    assert ctx["tem_cfop_ausente"] is True
    assert ctx["itens"][0]["cfop_exibicao"] == "não extraído — ver PDF"
    assert ctx["itens"][0]["cfop_ausente"] is True
    assert ctx["itens"][0]["qtd_exibicao"] == "100"
    assert len(ctx["itens"][0]["tributos"]) == 2
    assert ctx["itens"][1]["cfop_exibicao"] == "3999"
    assert ctx["itens"][1]["cfop_ausente"] is False
    assert ctx["itens"][1]["qtd_exibicao"] == "50,50"
    assert len(ctx["itens"][1]["tributos"]) == 1
    assert ctx["anotacoes"][0]["campo"] == "cfop"

    # Selecao explicita de outra nota
    ctx_doc2 = repo_d3._montar_nfes_importacao(
        ctx["empresa"], ctx["documentos"], [], [], [], doc_id=102
    )
    assert ctx_doc2["documento"]["id"] == 102

    # Validacoes puras antes de conectar ao banco
    with pytest.raises(ValueError, match="Campo comentado inválido"):
        repo_d3.salvar_anotacao_documento(101, "campo_inexistente", "Autor", "Texto")
    with pytest.raises(ValueError, match="autor"):
        repo_d3.salvar_anotacao_documento(101, "cfop", "  ", "Texto")
    with pytest.raises(ValueError, match="conteúdo"):
        repo_d3.salvar_anotacao_documento(101, "cfop", "Autor", "   ")
    with pytest.raises(ValueError, match="inválido"):
        repo_d3.excluir_anotacao_documento(0)


def test_render_f4_fiscal_documentos_cfop_ausente_consulta_e_ajuda() -> None:
    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}
    app.jinja_env.globals["dossie_ativo"] = lambda: "D3"
    ctx = _contexto_f4_sintetico()

    with app.test_request_context("/fiscal/documentos"):
        html = app.jinja_env.get_template("fiscal_documentos.html").render(**ctx)

    assert "Estação F4 · Dossiê 3" in html
    assert "NF-e de importação" in html
    assert "não extraído — ver PDF" in html
    assert "ITEM-SINT-01" in html
    assert "ITEM-SINT-02" in html
    assert "3999" in html
    assert "Item 1 sem CFOP extraido no banco; conferir no PDF original." in html
    assert (
        "Operação de Goiânia conduzida pela Meia Ponte (Carta dos Sócios, item 1–3); "
        "a questão societária e de regime é tratada no D4."
    ) in html
    for opt_label in (
        "Cabeçalho",
        "Natureza",
        "CFOP",
        "Itens",
        "Tributos",
        "Totais",
        "Informações complementares",
    ):
        assert opt_label in html

    assert 'data-modo="consulta"' in html
    assert "data-help-missing" not in html

    fieldsets = re.findall(r'<fieldset\b[^>]*class="[^"]*crud-fs[^"]*"[^>]*>', html)
    assert len(fieldsets) >= 2
    for fs in fieldsets:
        assert "disabled" in fs

    labels = re.findall(r"<label\b.*?</label>", html, flags=re.S)
    assert labels
    sem_tip = [lb[:120] for lb in labels if 'class="tip"' not in lb]
    assert not sem_tip, f"Labels sem tip na F4: {sem_tip[:3]}"


def test_repo_f7_pilares_diferencas_e_validacoes() -> None:
    ctx = _contexto_f7_sintetico(com_das_pago=True)
    pil = ctx["pilares"]
    assert pil["faturamento"] == {
        "titulo": "Faturamento (PGDAS-D)",
        "fonte": "PGDAS-D da competência",
        "valor_centavos": 20_000_000,
        "disponivel": True,
    }
    assert pil["das_declarado"]["valor_centavos"] == 1_700_000
    assert pil["das_declarado"]["disponivel"] is True
    assert pil["das_pago"]["valor_centavos"] == 1_650_000
    assert pil["das_pago"]["disponivel"] is True
    assert pil["icms_importacao"]["valor_centavos"] == 5_000_000
    assert pil["icms_importacao"]["disponivel"] is True
    assert pil["icms_st"]["valor_centavos"] == 420_000
    assert pil["icms_st"]["disponivel"] is True
    assert pil["contabilidade"]["disponivel"] is False
    assert pil["contabilidade"]["valor_centavos"] is None

    dif = ctx["diferencas"]["das_declarado_x_pago"]
    assert dif["disponivel"] is True
    assert dif["valor_centavos"] == 50_000

    # Sem guia DAS -> diferenca indisponivel
    ctx_sem_guia = _contexto_f7_sintetico(com_das_pago=False)
    assert ctx_sem_guia["pilares"]["das_pago"]["disponivel"] is False
    assert ctx_sem_guia["diferencas"]["das_declarado_x_pago"]["disponivel"] is False
    assert ctx_sem_guia["diferencas"]["das_declarado_x_pago"]["valor_centavos"] is None

    # Validacoes puras de salvar_etapa_fechamento
    with pytest.raises(ValueError, match="Situação da etapa inválida"):
        repo_d3.salvar_etapa_fechamento(1, {"situacao": "invalida", "status_validacao": "pendente_revisao"})
    with pytest.raises(ValueError, match="quarentena inválida"):
        repo_d3.salvar_etapa_fechamento(1, {"situacao": "pendente", "status_validacao": "outra"})
    with pytest.raises(ValueError, match="justificativa técnica"):
        repo_d3.salvar_etapa_fechamento(
            1, {"situacao": "concluida", "status_validacao": "homologado_contadora", "justificativa_contadora": ""}
        )


def test_render_f7_fiscal_fechamento_sem_dados_7_passos_e_ajuda() -> None:
    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}
    app.jinja_env.globals["dossie_ativo"] = lambda: "D3"
    ctx = _contexto_f7_sintetico(com_das_pago=True)

    with app.test_request_context("/fiscal/fechamento"):
        html = app.jinja_env.get_template("fiscal_fechamento.html").render(**ctx)

    assert "Estação F7 · Dossiê 3" in html
    assert "Fechamento fiscal" in html
    assert "sem dados" in html
    assert (
        "Operação de Goiânia conduzida pela Meia Ponte (Carta dos Sócios, item 1–3); "
        "a questão societária e de regime é tratada no D4."
    ) in html
    assert 'data-modo="consulta"' in html
    assert "data-help-missing" not in html

    passos_details = re.findall(r'<details class="item" id="etapa-fech-\d+"', html)
    assert len(passos_details) == 7
    for passo in range(1, 8):
        assert f"Passo {passo}" in html
        assert f"Passo sintetico {passo}" in html

    fieldsets = re.findall(r'<fieldset\b[^>]*class="[^"]*crud-fs[^"]*"[^>]*>', html)
    assert len(fieldsets) == 7
    for fs in fieldsets:
        assert "disabled" in fs

    labels = re.findall(r"<label\b.*?</label>", html, flags=re.S)
    assert labels
    sem_tip = [lb[:120] for lb in labels if 'class="tip"' not in lb]
    assert not sem_tip, f"Labels sem tip na F7: {sem_tip[:3]}"


def test_rotas_rotulos_ajuda_e_docs_04_e_07() -> None:
    app = create_app()
    for ep in (
        "fiscal_documentos",
        "post_fiscal_documento_anotacao_salvar",
        "post_fiscal_documento_anotacao_excluir",
        "fiscal_fechamento",
        "post_fiscal_fechamento_etapa_salvar",
    ):
        assert ep in app.view_functions

    assert set(rotulos.ROTULOS["situacao_fechamento"].keys()) == {
        "pendente",
        "em_andamento",
        "concluida",
        "com_divergencia",
    }
    assert set(ajuda.ESTACOES["fiscal_documentos"].keys()) == {"titulo", "pratica", "desenviesar", "dossie"}
    assert set(ajuda.ESTACOES["fiscal_fechamento"].keys()) == {"titulo", "pratica", "desenviesar", "dossie"}

    doc04_info = emissor_dossie3.DOCUMENTOS["d3_04_nfe_importacao"]
    assert doc04_info["arquivo"] == "04_Leitura_NFe_Importacao.pdf"
    assert doc04_info["nn"] == "04"
    assert doc04_info["curto"] == "NF-e de importação"
    assert doc04_info["titulo"] == "Leitura comentada da NF-e de entrada de importação"

    doc07_info = emissor_dossie3.DOCUMENTOS["d3_07_fechamento"]
    assert doc07_info["arquivo"] == "07_Fechamento_Fiscal.pdf"
    assert doc07_info["nn"] == "07"
    assert doc07_info["curto"] == "Fechamento fiscal"
    assert doc07_info["titulo"] == "Fechamento fiscal da competência"

    dados_base = {
        "emitido_em": datetime(2026, 12, 5, 16, 30, 0),
        "empresa": {
            "id": 1,
            "chave": "emp:rota_sul_d2",
            "nome_curto": "Empresa Sintetica",
            "razao_social": "Empresa Sintetica Ltda.",
        },
        "estabelecimentos": [],
        "rt": {"nome": "Contadora Sintetica", "crc": "CRC-ZZ 000.000/O-0"},
        "secoes": {
            "d3_04_nfe_importacao": [
                {
                    "titulo": "Análise narrativa da NF-e de importação",
                    "conteudo_md": "Narrativa sintética da leitura comentada da NF-e.",
                    "status_validacao": "pendente_revisao",
                }
            ],
            "d3_07_fechamento": [
                {
                    "titulo": "Síntese narrativa do fechamento fiscal",
                    "conteudo_md": "Narrativa sintética do fechamento fiscal da competência.",
                    "status_validacao": "pendente_revisao",
                }
            ],
        },
        "quarentena": [],
        "pendencias_total": 1,
        "nfe_importacao": _contexto_f4_sintetico(),
        "fechamento": _contexto_f7_sintetico(com_das_pago=True),
    }

    html_04 = emissor_dossie3.html_documento("d3_04_nfe_importacao", para_web=True, dados=dados_base)
    assert "Leitura comentada da NF-e de entrada de importação" in html_04
    assert "000101" in html_04
    assert "ITEM-SINT-01" in html_04
    assert "não extraído — ver PDF" in html_04
    assert "Item 1 sem CFOP extraido no banco; conferir no PDF original." in html_04
    assert "Narrativa sintética da leitura comentada da NF-e." in html_04
    assert "Operação de Goiânia conduzida pela Meia Ponte" in html_04

    html_07 = emissor_dossie3.html_documento("d3_07_fechamento", para_web=True, dados=dados_base)
    assert "Fechamento fiscal da competência" in html_07
    assert "02/2026" in html_07
    assert "sem dados" in html_07
    for passo in range(1, 8):
        assert f"Passo sintetico {passo}" in html_07
    assert "Contabilidade sem dados para Meia Ponte." in html_07
    assert "Narrativa sintética do fechamento fiscal da competência." in html_07
    assert "Operação de Goiânia conduzida pela Meia Ponte" in html_07


def test_conciliar_fechamento_usa_resultados_de_f5_e_f6() -> None:
    from datetime import date
    importacao = {"dis": [
        {"di": {"data_registro": date(2026, 2, 13)},
         "resultado": {"totais": {"recalculado": {"ii": 100, "ipi": 50, "pis": 30, "cofins": 70},
                                  "declarado": {"ii": 100, "ipi": 50, "pis": 20, "cofins": 60}},
                       "icms": {"icms_centavos": 900, "guia_centavos": 800}}},
        {"di": {"data_registro": date(2026, 4, 1)},  # outra competência: fica fora
         "resultado": {"totais": {"recalculado": {}, "declarado": {}}, "icms": {"icms_centavos": 1, "guia_centavos": 1}}},
    ]}
    vendas = {
        "competencias": [{"competencia": "02/2026", "das_recalculado_centavos": 1_000, "das_segregado_centavos": 1_100,
                          "das_declarado_centavos": 1_000, "das_guia_centavos": 1_000}],
        "matriz_guias": {"linhas": [
            {"tipo_guia": "DARE_GO_ST", "celulas": {"02/2026": {"qtd": 1, "valor_total_centavos": 300}}},
            {"tipo_guia": "GNRE_DF", "celulas": {"02/2026": {"qtd": 2, "valor_total_centavos": 500}}},
            {"tipo_guia": "DARF_IPI", "celulas": {"02/2026": {"qtd": 1, "valor_total_centavos": 40}}},
        ]},
        "st": {"totais": {}, "linhas": [{"competencia": "02/2026", "devido_centavos": 700, "destacado_centavos": 800},
                                        {"competencia": "03/2026", "devido_centavos": 5, "destacado_centavos": 5}]},
    }
    linhas = {l["tributo"]: l for l in repo_d3._conciliar_fechamento("02/2026", importacao, vendas)}
    fed = linhas["II, IPI, PIS e Cofins na importação"]
    assert (fed["devido_centavos"], fed["pago_centavos"], fed["dif_devido_pago_centavos"]) == (250, 230, 20)
    assert linhas["ICMS-importação (DARE-GO)"]["dif_devido_pago_centavos"] == 100
    das = linhas["DAS (Simples Nacional)"]
    assert (das["devido_centavos"], das["dif_devido_pago_centavos"]) == (1_100, 100)
    st = linhas["ICMS-ST (DARE-GO e GNRE)"]
    assert (st["devido_centavos"], st["declarado_centavos"], st["pago_centavos"], st["dif_devido_pago_centavos"]) == (700, 800, 800, -100)
    assert linhas["IPI por DARF (fora do DAS)"]["dif_devido_pago_centavos"] == -40

    sem_st = repo_d3._conciliar_fechamento("02/2026", None, {**vendas, "st": None})
    st2 = next(l for l in sem_st if l["tributo"].startswith("ICMS-ST"))
    assert st2["devido_centavos"] is None and st2["pago_centavos"] == 800
    assert repo_d3._conciliar_fechamento("02/2026", None, None) == []

    ctx = _contexto_f7_sintetico(com_das_pago=True)
    ctx["conciliacao"] = list(linhas.values())
    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}
    app.jinja_env.globals["dossie_ativo"] = lambda: "D3"
    with app.test_request_context("/fiscal/fechamento"):
        html = app.jinja_env.get_template("fiscal_fechamento.html").render(**ctx)
    assert "tabela-conciliacao-f7" in html and "ICMS-importação (DARE-GO)" in html
    dados = {"emitido_em": datetime(2026, 12, 5, 16, 0, 0),
             "empresa": {"id": 1, "chave": "emp:rota_sul_d2", "nome_curto": "X", "razao_social": "X Ltda."},
             "estabelecimentos": [], "rt": {"nome": "RT", "crc": "CRC"}, "secoes": {}, "quarentena": [],
             "pendencias_total": 0, "fechamento": ctx}
    pdf = emissor_dossie3.html_documento("d3_07_fechamento", para_web=True, dados=dados)
    assert "Tabela 2 — Conciliação por tributo" in pdf
