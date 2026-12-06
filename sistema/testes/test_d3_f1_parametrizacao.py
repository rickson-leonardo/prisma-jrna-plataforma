"""Testes puros (sem banco) da Estacao F1 — Parametrizacao fiscal (repo_d3, rotas, UI e Doc 02)."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

import pytest
from werkzeug.datastructures import MultiDict

from sistema.web import ajuda, emissor_dossie3, repo_d3, rotulos
from sistema.web.app import create_app


def _contexto_f1_sintetico() -> dict[str, Any]:
    estabelecimentos = [
        {
            "id": 101,
            "chave": "estab:sintetico_matriz",
            "empresa_id": 1,
            "tipo": "matriz",
            "cnpj": "00.000.000/0001-01",
            "uf": "ZZ",
            "municipio": "Cidade Alfa",
            "endereco": "Rua Sintetica, 100",
            "status_validacao": "homologado_contadora",
            "ef_id": 201,
            "inscricao_estadual": None,
            "inscricao_municipal": None,
            "crt": "1",
            "regime_tributario": "Simples Nacional",
            "cnae_fiscal": "0000-0/01",
            "vigente_de": "2026-01-01",
            "responsavel_alteracao": "Analista Fiscal",
            "aprovador_alteracao": "Contadora RT",
            "checklist_fiscal_json": [
                {
                    "item": "Conferir certificado digital A1 da matriz sintetica",
                    "situacao": "ok",
                    "obs": "Valido ate 2027.",
                },
                {
                    "item": "Confirmar inscricao estadual junto ao cliente",
                    "situacao": "pendente",
                    "obs": "Aguardando retorno formal.",
                },
            ],
            "ef_status": "pendente_revisao",
            "ef_justificativa": None,
            "ef_apontamento": "IE e IM ainda nao informadas pelo cliente.",
        },
        {
            "id": 102,
            "chave": "estab:sintetico_filial",
            "empresa_id": 1,
            "tipo": "filial",
            "cnpj": "00.000.000/0002-02",
            "uf": "YY",
            "municipio": "Cidade Beta",
            "endereco": "Av. Sintetica, 200",
            "status_validacao": "homologado_contadora",
            "ef_id": None,
            "inscricao_estadual": "999888777",
            "inscricao_municipal": None,
            "crt": None,
            "regime_tributario": None,
            "cnae_fiscal": None,
            "vigente_de": None,
            "responsavel_alteracao": None,
            "aprovador_alteracao": None,
            "checklist_fiscal_json": [],
            "ef_status": None,
            "ef_justificativa": None,
            "ef_apontamento": None,
        },
    ]
    enquadramento = {
        "id": 1,
        "porte": "EPP",
        "regime_tributario": "Simples_Anexo_I",
        "cnae_principal": "0000-0/01",
        "cnaes_secundarios": ["0000-0/02"],
        "vigente_de": "2026-01-01",
        "vigente_ate": None,
        "status_validacao": "homologado_contadora",
        "justificativa_contadora": "Enquadramento sintetico homologado no D2.",
    }
    divergencia = [
        {
            "id": 301,
            "chave": "estab:d4_sintetico",
            "empresa_id": 2,
            "empresa_chave": "emp:rota_sul_d4",
            "empresa_nome": "Rota Sul D4 Sintetica",
            "tipo": "matriz",
            "cnpj": "99.999.999/0001-99",
            "uf": "XX",
            "municipio": "Cidade Gama",
            "endereco": "Rua Divergente, 50",
        }
    ]
    return {
        "empresa": {"id": 1, "chave": "emp:rota_sul_d2", "dossie": "D3", "nome_curto": "Empresa Sintetica"},
        "estabelecimentos": estabelecimentos,
        "enquadramento": enquadramento,
        "divergencia": divergencia,
    }


def test_render_fiscal_parametrizacao_estabelecimentos_ie_vazia_e_ajuda() -> None:
    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}
    app.jinja_env.globals["dossie_ativo"] = lambda: "D3"
    ctx = _contexto_f1_sintetico()

    with app.test_request_context("/fiscal/parametrizacao"):
        html = app.jinja_env.get_template("fiscal_parametrizacao.html").render(**ctx)

    assert "Estação F1 · Dossiê 3" in html
    assert "Parametrização fiscal dos estabelecimentos" in html
    assert "Divergência cadastral do caso: duas &#39;Rota Sul&#39;" in html or "Divergência cadastral do caso: duas 'Rota Sul'" in html
    assert 'data-modo="consulta"' in html
    assert "data-help-missing" not in html

    # Ambos os estabelecimentos sinteticos e o divergente aparecem
    assert "00.000.000/0001-01" in html
    assert "00.000.000/0002-02" in html
    assert "99.999.999/0001-99" in html
    assert "Cidade Alfa" in html
    assert "Cidade Beta" in html
    assert "Cidade Gama" in html

    # IE/IM vazia exibe badge "não informado pelo cliente" e placeholder orientado
    assert "não informado pelo cliente" in html
    assert 'placeholder="deixe em branco se o cliente não informou"' in html

    # Checklist existente + 3 linhas vazias por estabelecimento (2 + 3 = 5 no 1o, 0 + 3 = 3 no 2o -> 8 total)
    assert "Conferir certificado digital A1 da matriz sintetica" in html
    assert len(re.findall(r'name="chk_item\[\]"', html)) == 8
    assert len(re.findall(r'name="chk_situacao\[\]"', html)) == 8
    assert len(re.findall(r'name="chk_obs\[\]"', html)) == 8

    # Bloco 1 (enquadramento e divergencia) e 100% somente leitura
    bloco1 = html[html.index('id="enquadramento-atual"'):html.index('id="progresso-f1"')]
    assert "<form" not in bloco1
    assert "<input" not in bloco1
    assert "<fieldset" not in bloco1

    # Nenhum campo editavel de erp.estabelecimento (CNPJ, municipio, uf, endereco, tipo)
    for proibido in ('name="cnpj"', 'name="municipio"', 'name="uf"', 'name="endereco"', 'name="tipo"'):
        assert proibido not in html

    # Todos os fieldsets crud-fs iniciam desabilitados (modo consulta)
    fieldsets = re.findall(r'<fieldset\b[^>]*class="[^"]*crud-fs[^"]*"[^>]*>', html)
    assert len(fieldsets) == 2
    for fs in fieldsets:
        assert "disabled" in fs

    # 100% dos <label> possuem icone de ajuda m.tip(...)
    labels = re.findall(r"<label\b.*?</label>", html, flags=re.S)
    assert labels
    sem_tip = [lb[:120] for lb in labels if 'class="tip"' not in lb]
    assert not sem_tip, f"Labels sem tip: {sem_tip[:3]}"


def test_rotas_rotulos_e_ajuda_f1() -> None:
    app = create_app()
    for ep in ("fiscal_parametrizacao", "post_fiscal_parametrizacao_salvar"):
        assert ep in app.view_functions

    assert rotulos.ROTULOS["crt"] == {
        "1": "Simples Nacional",
        "2": "Simples Nacional — excesso de sublimite",
        "3": "Regime normal",
        "4": "Simples Nacional — MEI",
    }
    assert rotulos.ROTULOS["situacao_checklist"] == {
        "ok": "Conferido",
        "pendente": "Pendente",
        "nao_aplicavel": "Não se aplica",
    }
    assert set(ajuda.ESTACOES["fiscal_parametrizacao"].keys()) == {"titulo", "pratica", "desenviesar", "dossie"}


def test_checklist_do_form_puro_ignora_vazios_e_valida_situacao() -> None:
    # Dict com listas paralelas: ignora linhas com item vazio/espacos
    form_dict = {
        "chk_item[]": ["  Certificado digital  ", "", "   ", "Credenciamento DTE", "IE informada"],
        "chk_situacao[]": ["ok", "pendente", "invalido_mas_ignorado", "nao_aplicavel", "pendente"],
        "chk_obs[]": [" Ativo ", "ignorar", "ignorar", "", "Nao informado pelo cliente"],
    }
    parsed = repo_d3._checklist_do_form(form_dict)
    assert parsed == [
        {"item": "Certificado digital", "situacao": "ok", "obs": "Ativo"},
        {"item": "Credenciamento DTE", "situacao": "nao_aplicavel", "obs": ""},
        {"item": "IE informada", "situacao": "pendente", "obs": "Nao informado pelo cliente"},
    ]

    # MultiDict (como request.form do Flask)
    form_multi = MultiDict([
        ("chk_item[]", "Item A"),
        ("chk_item[]", ""),
        ("chk_item[]", "Item B"),
        ("chk_situacao[]", "ok"),
        ("chk_situacao[]", "pendente"),
        ("chk_situacao[]", "pendente"),
        ("chk_obs[]", "Obs A"),
        ("chk_obs[]", ""),
        ("chk_obs[]", "Obs B"),
    ])
    assert repo_d3._checklist_do_form(form_multi) == [
        {"item": "Item A", "situacao": "ok", "obs": "Obs A"},
        {"item": "Item B", "situacao": "pendente", "obs": "Obs B"},
    ]

    # Situacao invalida em item nao vazio gera ValueError
    with pytest.raises(ValueError, match="Situação do item do checklist inválida"):
        repo_d3._checklist_do_form({
            "chk_item[]": ["Item invalido"],
            "chk_situacao[]": ["concluido"],
            "chk_obs[]": [""],
        })


def test_salvar_estabelecimento_fiscal_validacoes_puras() -> None:
    with pytest.raises(ValueError, match="CRT inválido"):
        repo_d3.salvar_estabelecimento_fiscal(101, {"crt": "5", "status_validacao": "pendente_revisao"})
    with pytest.raises(ValueError, match="CRT inválido"):
        repo_d3.salvar_estabelecimento_fiscal(101, {"crt": "0", "status_validacao": "pendente_revisao"})
    with pytest.raises(ValueError, match="Situação na quarentena inválida"):
        repo_d3.salvar_estabelecimento_fiscal(101, {"crt": "1", "status_validacao": "invalido"})
    with pytest.raises(ValueError, match="justificativa técnica"):
        repo_d3.salvar_estabelecimento_fiscal(
            101,
            {"crt": "", "status_validacao": "homologado_contadora", "justificativa_contadora": "  "},
        )
    with pytest.raises(ValueError, match="Situação do item do checklist inválida"):
        repo_d3.salvar_estabelecimento_fiscal(
            101,
            {
                "crt": "1",
                "status_validacao": "pendente_revisao",
                "chk_item[]": ["Item X"],
                "chk_situacao[]": ["errado"],
                "chk_obs[]": [""],
            },
        )


def test_doc02_html_contem_estabelecimentos_checklist_divergencia_e_secoes() -> None:
    ctx = _contexto_f1_sintetico()
    dados = {
        "emitido_em": datetime(2026, 12, 5, 15, 0, 0),
        "empresa": {
            "id": 1,
            "chave": "emp:rota_sul_d2",
            "nome_curto": "Empresa Sintetica",
            "razao_social": "Empresa Sintetica Ltda.",
            "status_validacao": "pendente_revisao",
        },
        "estabelecimentos": ctx["estabelecimentos"],
        "rt": {"nome": "Contadora Sintetica", "crc": "CRC-ZZ 000.000/O-0"},
        "secoes": {
            "d3_02_parametrizacao": [
                {
                    "titulo": "Nota tecnica de parametrizacao fiscal",
                    "conteudo_md": "Texto narrativo sintetico da estacao F1.",
                    "status_validacao": "pendente_revisao",
                }
            ]
        },
        "quarentena": [],
        "pendencias_total": 2,
        "parametrizacao": ctx,
    }

    info = emissor_dossie3.DOCUMENTOS["d3_02_parametrizacao"]
    assert info["arquivo"] == "02_Parametrizacao_Fiscal.pdf"
    assert info["nn"] == "02"
    assert info["curto"] == "Parametrização fiscal"
    assert info["titulo"] == "Parametrização fiscal dos estabelecimentos"

    html = emissor_dossie3.html_documento("d3_02_parametrizacao", para_web=True, dados=dados)
    assert "Parametrização fiscal dos estabelecimentos" in html
    assert "00.000.000/0001-01" in html
    assert "00.000.000/0002-02" in html
    assert "Conferir certificado digital A1 da matriz sintetica" in html
    assert "Confirmar inscricao estadual junto ao cliente" in html
    assert "Não informado pelo cliente" in html
    assert "99.999.999/0001-99" in html
    assert "(Dossiê 4)" in html and "emp:rota_sul_d4" not in html
    assert "Texto narrativo sintetico da estacao F1." in html
    assert "—" in html
