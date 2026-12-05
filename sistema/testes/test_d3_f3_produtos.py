"""Testes puros (sem banco) da Estacao F3 — Produtos e chamado de TI (repo_d3, rotas, UI e Doc 03)."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

import pytest

from sistema.web import ajuda, emissor_dossie3, repo_d3, rotulos
from sistema.web.app import create_app


def _contexto_f3_sintetico() -> dict[str, Any]:
    produtos = [
        {
            "id": 10,
            "chave": "prod:sintetico_rev",
            "codigo_interno": "PROD-REV-01",
            "descricao": "Produto sintetico em revisao",
            "descricao_tecnica": "Especificacao tecnica sintetica A1",
            "ncm": "9999.00.01",
            "cest": "99.001.00",
            "unidade": "UN",
            "gtin": "SEM GTIN",
            "origem_mercadoria": "1",
            "fonte_normativa": "Norma sintetica NCM/CEST",
            "vigente_de": "2026-10-01",
            "responsavel_cadastro": "Analista Fiscal",
            "aprovador_cadastro": "Contadora RT",
            "status_validacao": "pendente_revisao",
            "referencia_v1_original": None,
            "apontamento_auditoria": "Conferir classificacao em fonte oficial.",
            "justificativa_contadora": None,
        },
        {
            "id": 11,
            "chave": "prod:sintetico_acervo",
            "codigo_interno": "PROD-ACERVO-99",
            "descricao": "Produto sintetico de acervo de referencia",
            "descricao_tecnica": None,
            "ncm": "8888.00.02",
            "cest": "88.002.00",
            "unidade": None,
            "gtin": None,
            "origem_mercadoria": None,
            "fonte_normativa": None,
            "vigente_de": None,
            "responsavel_cadastro": None,
            "aprovador_cadastro": None,
            "status_validacao": "acervo_referencia",
            "referencia_v1_original": None,
            "apontamento_auditoria": None,
            "justificativa_contadora": None,
        },
    ]
    regras = [
        {
            "id": 101,
            "chave": "regra:d3:p10:op_a",
            "empresa_id": 1,
            "produto_id": 10,
            "codigo_interno": "PROD-REV-01",
            "ordem": 1,
            "codigo_operacao": "OP-A",
            "nome_operacao": "Operacao sintetica alfa",
            "uf_origem": "EX",
            "uf_destino": "ZZ",
            "cfop": "9101",
            "csosn": "900",
            "cst_pis_cofins": "99",
            "cst_ipi": "99",
            "sujeito_st": False,
            "cbenef": "ZZ000001",
            "observacao_ti": "Parametrizar entrada sintetica em pesquisa.",
            "fonte_normativa": "Norma sintetica operacao A",
            "link_oficial": "https://exemplo.gov.br/op-a",
            "data_consulta": "2026-11-15",
            "status_validacao": "pendente_revisao",
            "referencia_v1_original": None,
            "apontamento_auditoria": None,
            "justificativa_contadora": None,
        },
        {
            "id": 102,
            "chave": "regra:d3:p10:op_b",
            "empresa_id": 1,
            "produto_id": 10,
            "codigo_interno": "PROD-REV-01",
            "ordem": 2,
            "codigo_operacao": "OP-B",
            "nome_operacao": "Operacao sintetica beta",
            "uf_origem": "ZZ",
            "uf_destino": "YY",
            "cfop": "9202",
            "csosn": "901",
            "cst_pis_cofins": "98",
            "cst_ipi": None,
            "sujeito_st": True,
            "cbenef": None,
            "observacao_ti": "Aplicar trava de ST na saida sintetica.",
            "fonte_normativa": "Norma sintetica operacao B",
            "link_oficial": None,
            "data_consulta": "2026-11-16",
            "status_validacao": "homologado_contadora",
            "referencia_v1_original": None,
            "apontamento_auditoria": None,
            "justificativa_contadora": "Validado com base na norma sintetica.",
        },
    ]
    return {
        "empresa": {"id": 1, "dossie": "D3", "nome_curto": "Empresa Sintetica"},
        "produtos": produtos,
        "regras": regras,
    }


def test_render_fiscal_produtos_ui_acervo_somente_leitura_e_ajuda() -> None:
    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}
    app.jinja_env.globals["dossie_ativo"] = lambda: "D3"
    ctx = _contexto_f3_sintetico()

    with app.test_request_context("/fiscal/produtos"):
        html = app.jinja_env.get_template("fiscal_produtos.html").render(**ctx)

    assert "Estação F3 · Dossiê 3" in html
    assert "Produtos e chamado de TI" in html
    assert "Dados fixos do produto" in html
    assert "Chamado de TI — códigos por operação" in html
    assert "Fixo = ficha do produto · Varia por operação = esta tabela · Em pesquisa = pendente de revisão" in html
    assert 'data-modo="consulta"' in html
    assert "data-help-missing" not in html

    # Produto em revisao e ambas as regras aparecem renderizados
    assert "PROD-REV-01" in html
    assert "Especificacao tecnica sintetica A1" in html
    assert "9101" in html
    assert "9202" in html
    assert "OP-A" in html
    assert "OP-B" in html

    # Sem cst_icms nem aliquotas duplicadas na F3 (aliquotas ficam em parametro_legal)
    assert 'name="cst_icms"' not in html
    assert 'name="aliquota_' not in html
    assert 'name="mva_' not in html

    # Acervo de referencia deve ser somente leitura e colapsado, sem formularios/inputs
    sec_rev = html[html.index('id="lista-produtos-f3"'):html.index('id="acervo-referencia"')]
    sec_acervo = html[html.index('id="acervo-referencia"'):html.index('id="chamado-ti"')]
    assert "PROD-REV-01" in sec_rev
    assert "PROD-ACERVO-99" not in sec_rev
    assert "PROD-ACERVO-99" in sec_acervo
    assert "<form" not in sec_acervo
    assert "<input" not in sec_acervo
    assert "<fieldset" not in sec_acervo
    assert "<details class=\"item\" open" not in sec_acervo

    # Todos os fieldsets crud-fs iniciam desabilitados (modo consulta)
    fieldsets = re.findall(r'<fieldset\b[^>]*class="[^"]*crud-fs[^"]*"[^>]*>', html)
    assert len(fieldsets) >= 4
    for fs in fieldsets:
        assert "disabled" in fs

    # 100% dos <label> tem icone de ajuda m.tip(...)
    labels = re.findall(r"<label\b.*?</label>", html, flags=re.S)
    assert labels
    sem_tip = [lb[:120] for lb in labels if 'class="tip"' not in lb]
    assert not sem_tip, f"Labels sem tip: {sem_tip[:3]}"


def test_rotas_rotulos_e_ajuda_f3() -> None:
    app = create_app()
    for ep in (
        "fiscal_produtos",
        "post_fiscal_produto_salvar",
        "post_fiscal_regra_nova",
        "post_fiscal_regra_salvar",
        "post_fiscal_regra_excluir",
    ):
        assert ep in app.view_functions

    assert set(rotulos.ROTULOS["origem_mercadoria"].keys()) == {str(i) for i in range(9)}
    assert "Nacional" in rotulos.rotulo("0", "origem_mercadoria")
    assert "CAMEX" in rotulos.rotulo("6", "origem_mercadoria")
    assert set(ajuda.ESTACOES["fiscal_produtos"].keys()) == {"titulo", "pratica", "desenviesar", "dossie"}


def test_repo_d3_f3_validacoes_puras() -> None:
    # Produto: origem_mercadoria deve ser '0'..'8' ou vazio
    with pytest.raises(ValueError, match="Origem da mercadoria inválida"):
        repo_d3.salvar_produto_fiscal(10, {"origem_mercadoria": "9", "status_validacao": "pendente_revisao"})
    with pytest.raises(ValueError, match="Origem da mercadoria inválida"):
        repo_d3.salvar_produto_fiscal(10, {"origem_mercadoria": "X", "status_validacao": "pendente_revisao"})
    with pytest.raises(ValueError, match="Situação na quarentena inválida"):
        repo_d3.salvar_produto_fiscal(10, {"origem_mercadoria": "1", "status_validacao": "invalido"})
    with pytest.raises(ValueError, match="justificativa técnica"):
        repo_d3.salvar_produto_fiscal(
            10,
            {"origem_mercadoria": "", "status_validacao": "homologado_contadora", "justificativa_contadora": "   "},
        )

    # Regra de operacao: campos obrigatorios, ordem >= 1 e justificativa na homologacao
    base_regra = {
        "produto_id": "10",
        "ordem": "1",
        "codigo_operacao": "OP-1",
        "nome_operacao": "Operacao teste",
        "uf_origem": "ZZ",
        "uf_destino": "YY",
        "cfop": "9101",
        "status_validacao": "pendente_revisao",
    }
    with pytest.raises(ValueError, match="produto"):
        repo_d3.salvar_regra_operacao(None, {**base_regra, "produto_id": ""})
    with pytest.raises(ValueError, match="código da operação"):
        repo_d3.salvar_regra_operacao(None, {**base_regra, "codigo_operacao": " "})
    with pytest.raises(ValueError, match="nome da operação"):
        repo_d3.salvar_regra_operacao(None, {**base_regra, "nome_operacao": ""})
    with pytest.raises(ValueError, match="UF de origem"):
        repo_d3.salvar_regra_operacao(None, {**base_regra, "uf_origem": ""})
    with pytest.raises(ValueError, match="UF de destino"):
        repo_d3.salvar_regra_operacao(None, {**base_regra, "uf_destino": ""})
    with pytest.raises(ValueError, match="CFOP"):
        repo_d3.salvar_regra_operacao(None, {**base_regra, "cfop": ""})
    with pytest.raises(ValueError, match="ordem"):
        repo_d3.salvar_regra_operacao(None, {**base_regra, "ordem": "0"})
    with pytest.raises(ValueError, match="justificativa técnica"):
        repo_d3.salvar_regra_operacao(
            None,
            {**base_regra, "status_validacao": "homologado_contadora", "justificativa_contadora": ""},
        )


def test_doc03_html_contem_ficha_cfops_e_secoes_narrativas() -> None:
    ctx = _contexto_f3_sintetico()
    dados = {
        "emitido_em": datetime(2026, 12, 5, 15, 0, 0),
        "empresa": {
            "id": 1,
            "chave": "emp:rota_sul_d2",
            "nome_curto": "Empresa Sintetica",
            "razao_social": "Empresa Sintetica Ltda.",
            "status_validacao": "pendente_revisao",
        },
        "estabelecimentos": [
            {
                "id": 1,
                "tipo": "matriz",
                "cnpj": "00.000.000/0001-00",
                "uf": "ZZ",
                "municipio": "Cidade Alfa",
                "endereco": "Rua Sintetica, 10",
            }
        ],
        "rt": {"nome": "Contadora Sintetica", "crc": "CRC-ZZ 000.000/O-0"},
        "secoes": {
            "d3_03_produtos_ti": [
                {
                    "titulo": "Nota de parametrizacao do TI",
                    "conteudo_md": "Texto narrativo sintetico para orientacao ao TI.",
                    "status_validacao": "pendente_revisao",
                }
            ]
        },
        "quarentena": [],
        "pendencias_total": 2,
        "produtos_ti": ctx,
    }

    info = emissor_dossie3.DOCUMENTOS["d3_03_produtos_ti"]
    assert info["arquivo"] == "03_Ficha_Produto_Chamado_TI.pdf"
    assert info["nn"] == "03"
    assert info["curto"] == "Produtos e chamado de TI"

    html = emissor_dossie3.html_documento("d3_03_produtos_ti", para_web=True, dados=dados)
    assert "Ficha do produto e resposta ao chamado de TI" in html
    assert "PROD-REV-01" in html
    assert "Especificacao tecnica sintetica A1" in html
    assert "PROD-ACERVO-99" not in html
    assert "9101" in html
    assert "9202" in html
    assert "Texto narrativo sintetico para orientacao ao TI." in html
    assert "—" in html
