"""Testes puros (sem banco) do contexto D3 na aplicacao web (menu, troca de contexto e emissor)."""

from __future__ import annotations

from pathlib import Path

from sistema.web import ajuda, emissor_dossie3, repo, rotulos
from sistema.web.app import create_app

TEMPLATES = Path(__file__).resolve().parents[1] / "web" / "templates"


def test_repo_constantes_d3() -> None:
    assert repo.DOSSIES_VALIDOS[:3] == ("D1", "D2", "D3")
    assert repo.EMPRESAS_POR_DOSSIE["D3"] == repo.EMPRESA_CHAVE_D2
    assert repo.MATRIZES_D3 == tuple(f"d3_p{i}" for i in range(1, 11))
    assert len(repo.DOCUMENTOS_SECAO_D3) == 11
    for doc in repo.DOCUMENTOS_SECAO_D3:
        assert doc in repo.DOCUMENTOS_SECAO
        assert doc in rotulos.ROTULOS["documento_d3"]
        assert doc in rotulos.ROTULOS["documento"]
    for mz in repo.MATRIZES_D3:
        assert mz in rotulos.ROTULOS["matriz_d3"]
        assert mz in rotulos.ROTULOS["matriz"]
    assert rotulos.MODULO_ESTACAO["fiscal_parametrizacao"] == "fiscal_parametrizacao"
    assert rotulos.MODULO_ESTACAO["fiscal_obrigacoes"] == "fiscal_obrigacoes"
    assert rotulos.MODULO_ESTACAO["fiscal_produtos"] == "fiscal_produtos"
    assert rotulos.MODULO_ESTACAO["fiscal_regras_operacao"] == "fiscal_produtos"
    assert rotulos.MODULO_ESTACAO["fiscal_parametros"] == "fiscal_nfse"
    assert rotulos.MODULO_ESTACAO["fiscal_fechamento"] == "fiscal_fechamento"
    assert rotulos.MODULO_ESTACAO["fiscal_auditoria_nfse"] == "fiscal_nfse"
    assert "Dossiê 3" in ajuda.AJUDA["ctx.dossie"]


def test_base_html_branch_d3_isolado() -> None:
    src = (TEMPLATES / "base.html").read_text(encoding="utf-8")
    nav_ini = src.index("<nav class=\"nav-links\">")
    nav_fim = src.index("</nav>", nav_ini)
    nav_src = src[nav_ini:nav_fim]
    d3_ini = nav_src.index("{% if _da == 'D3' %}")
    d3_fim = nav_src.index("{% else %}", d3_ini)
    bloco_d3 = nav_src[d3_ini:d3_fim]

    for ep in (
        "fiscal_parametrizacao",
        "fiscal_obrigacoes",
        "fiscal_produtos",
        "fiscal_documentos",
        "fiscal_importacao",
        "fiscal_vendas",
        "fiscal_fechamento",
        "fiscal_nfse",
    ):
        assert f"navlink('{ep}'" in bloco_d3

    for proibido in (
        "navlink('cadastro'",
        "navlink('instrumentos'",
        "navlink('legalizacao'",
        "navlink('planejamento'",
        "navlink('onboarding'",
        "navlink('dp'",
        "navlink('folha'",
    ):
        assert proibido not in bloco_d3

    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}
    app.jinja_env.globals["dossie_ativo"] = lambda: "D3"
    with app.test_request_context("/"):
        rendered = app.jinja_env.get_template("base.html").render()
    assert "D3 · Fiscal" in rendered
    assert "Dossiê 3 (Rota Sul · Fiscal)" in rendered
    assert "Setor fiscal Rota Sul (D3)" in rendered
    assert "Sustentação do Dossiê 3" in rendered
    assert "Emissão Dossiê 3" in rendered
    assert "Escopo: Dossiê 3 (fiscal)" in rendered
    assert "/cadastro" not in rendered
    assert "/dp" not in rendered
    assert "/folha" not in rendered


def test_templates_painel_sustentacao_emissao_d3() -> None:
    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}
    app.jinja_env.globals["dossie_ativo"] = lambda: "D3"
    emp_d3 = {"dossie": "D3", "nome_curto": "Rota Sul"}
    with app.test_request_context("/"):
        p_html = app.jinja_env.get_template("painel.html").render(
            empresa=emp_d3,
            alertas=[],
            placar_matrizes=[],
            quarentena_resumo=[],
            cenario_oficial=None,
            folha_resumo=None,
        )
    assert "Dossiê 3 — Rota Sul (fiscal)" in p_html

    with app.test_request_context("/sustentacao"):
        s_html = app.jinja_env.get_template("sustentacao.html").render(
            empresa=emp_d3,
            placar=[],
            total_criterios=50,
            criterios=[],
            matriz_ativa="d3_p1",
            apenas_pendentes=False,
            matrizes_disponiveis=repo.MATRIZES_D3,
            consultas=[
                {
                    "id": 1,
                    "numero_questao": 1,
                    "enunciado": "Premissa fiscal",
                    "norma_citada": "LC 123/2006",
                    "data_acesso": "2026-12-01",
                    "link_oficial": "https://www.planalto.gov.br",
                    "resposta_autoral": "Resposta",
                    "status_validacao": "pendente_revisao",
                    "origem_registro": "usuario",
                }
            ],
            decisoes=[],
            diario_ia=[],
        )
    assert "Sustentação do Dossiê 3" in s_html
    assert "matrizes P1–P10" in s_html
    assert "Premissas e fontes oficiais (PR-01…)" in s_html
    assert "PR-01" in s_html
    assert 'name="responsavel_decisao"' in s_html

    with app.test_request_context("/emissao"):
        e_html = app.jinja_env.get_template("emissao.html").render(
            empresa=emp_d3,
            quarentena=[],
            pacote=[],
            secoes=[],
            documentos_pdf=emissor_dossie3.DOCUMENTOS,
        )
    assert "Emissão do Dossiê 3" in e_html
    assert "Dossiê 3 — Rota Sul (fiscal)" in e_html
    assert 'value="d3_00_indice" selected' in e_html
    assert 'value="d3_08_auditoria_nfse"' in e_html


def test_app_endpoints_e_troca_contexto_d3() -> None:
    app = create_app()
    for ep in ("painel", "emissao", "sustentacao", "post_contexto_selecionar", "baixar_zip", "previa", "baixar_xlsx_online"):
        assert ep in app.view_functions

    client = app.test_client()
    for rota_proibida in ("/planejamento", "/cadastro", "/instrumentos", "/legalizacao", "/onboarding", "/dp", "/folha"):
        resp = client.post("/contexto/selecionar", data={"dossie": "D3", "next": rota_proibida})
        assert resp.status_code == 302
        assert resp.headers["Location"].endswith("/")

    resp_fiscal_ok = client.post("/contexto/selecionar", data={"dossie": "D3", "next": "/fiscal/nfse"})
    assert resp_fiscal_ok.status_code == 302
    assert resp_fiscal_ok.headers["Location"].endswith("/fiscal/nfse")

    for outro in ("D1", "D2"):
        resp_volta = client.post("/contexto/selecionar", data={"dossie": outro, "next": "/fiscal/nfse"})
        assert resp_volta.status_code == 302
        assert resp_volta.headers["Location"].endswith("/")

    with app.test_request_context("/emissao"):
        from flask import session

        session["dossie_ativo"] = "D3"
        assert repo.dossie_em_foco() == "D3"
