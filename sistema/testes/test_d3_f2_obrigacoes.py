"""Testes puros (sem banco) da Estacao F2 — Fluxo e obrigacoes (fluxo_fiscal, repo_d3, rotas, UI e Doc 01)."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any

import pytest

from sistema.web import ajuda, emissor_dossie3, fluxo_fiscal, repo_d3, rotulos
from sistema.web.app import create_app

_SVG_NS = "{http://www.w3.org/2000/svg}"


def _contexto_f2_sintetico() -> dict[str, Any]:
    emp = {
        "id": 1,
        "chave": "emp:rota_sul_d2",
        "dossie": "D3",
        "nome_curto": "Empresa Sintetica",
        "razao_social": "Empresa Sintetica Ltda.",
    }
    obrigacoes = [
        {
            "id": 10,
            "chave": "obr:d3:ob_sint_01",
            "empresa_id": 1,
            "ordem": 1,
            "codigo": "OB-SINT-01",
            "nome": "Declaracao sintetica mensal",
            "orgao": "Orgao Federal Sintetico",
            "esfera": "federal",
            "periodicidade": "mensal",
            "prazo_texto": "Dia 20 do mes seguinte",
            "condicao_obrigatoriedade": "Operacoes registradas na competencia.",
            "aplica_rota_sul": True,
            "justificativa_aplicabilidade": "Aplicavel ao regime sintetico em revisao.",
            "raia_fluxo": "fiscal",
            "etapa_fluxo": 6,
            "fonte_normativa": "Norma sintetica obrigacao 01",
            "link_oficial": "https://exemplo.gov.br/ob-sint-01",
            "data_consulta": "2026-11-20",
            "origem_registro": "usuario",
            "status_validacao": "pendente_revisao",
            "referencia_v1_original": None,
            "apontamento_auditoria": "Conferir prazo em fonte oficial.",
            "justificativa_contadora": None,
        },
        {
            "id": 11,
            "chave": "obr:d3:ob_sint_02",
            "empresa_id": 1,
            "ordem": 2,
            "codigo": "OB-SINT-02",
            "nome": "Conferencia sintetica de entrada",
            "orgao": "Orgao Estadual Sintetico",
            "esfera": "estadual",
            "periodicidade": "por_operacao",
            "prazo_texto": "",
            "condicao_obrigatoriedade": "",
            "aplica_rota_sul": False,
            "justificativa_aplicabilidade": "Dispensada no cenario sintetico.",
            "raia_fluxo": "operacao",
            "etapa_fluxo": 1,
            "fonte_normativa": "",
            "link_oficial": None,
            "data_consulta": None,
            "origem_registro": "usuario",
            "status_validacao": "homologado_contadora",
            "referencia_v1_original": None,
            "apontamento_auditoria": None,
            "justificativa_contadora": "Validado conforme fonte oficial sintetica.",
        },
        {
            "id": 12,
            "chave": "obr:d3:ob_sint_03",
            "empresa_id": 1,
            "ordem": 3,
            "codigo": "OB-SINT-03",
            "nome": "Arquivo sintetico aduaneiro",
            "orgao": "Orgao Aduaneiro Sintetico",
            "esfera": "aduaneira",
            "periodicidade": "eventual",
            "prazo_texto": "Antes do desembaraco",
            "condicao_obrigatoriedade": "Operacao de importacao.",
            "aplica_rota_sul": True,
            "justificativa_aplicabilidade": "Operacao eventual.",
            "raia_fluxo": "fisco",
            "etapa_fluxo": 6,
            "fonte_normativa": "Norma sintetica aduaneira",
            "link_oficial": None,
            "data_consulta": "2026-11-21",
            "origem_registro": "usuario",
            "status_validacao": "pendente_revisao",
            "referencia_v1_original": None,
            "apontamento_auditoria": None,
            "justificativa_contadora": None,
        },
    ]
    return repo_d3._montar_obrigacoes_fiscais(emp, obrigacoes)


def test_fluxo_fiscal_svg_valido_sete_caixas_controles_e_titulo() -> None:
    ctx = _contexto_f2_sintetico()
    svg = ctx["svg"]

    root = ET.fromstring(svg)
    assert root.tag == f"{_SVG_NS}svg"
    assert root.attrib.get("role") == "img"
    assert int(root.attrib["width"]) <= 760

    title = root.find(f"{_SVG_NS}title")
    assert title is not None
    assert title.text == "Fluxo do documento à obrigação — Aula 17, slide 26"

    rects = root.findall(f".//{_SVG_NS}rect")
    assert len(rects) == 7
    for idx, rect in enumerate(rects, start=1):
        assert float(rect.attrib.get("rx", "0")) > 0
        assert rect.attrib.get("data-etapa") == str(idx)

    # 6 setas conectando as 7 caixas consecutivas
    setas = [p for p in root.findall(f".//{_SVG_NS}path") if "marker-end" in p.attrib]
    assert len(setas) == 6

    # Sem CSS externo
    assert "<link" not in svg
    assert "@import" not in svg

    # Cada etapa exibe "N. titulo", o controle e a contagem correta
    esperadas = [
        (1, "Captura", "Completude e duplicidade", "1 obrigação"),
        (2, "Conferência", "Lista de divergências", "0 obrigações"),
        (3, "Classificação", "Fonte, vigência e responsável", "0 obrigações"),
        (4, "Escrituração", "Totais e cadastros conciliados", "0 obrigações"),
        (5, "Apuração", "Memória reproduzível", "0 obrigações"),
        (6, "Obrigação", "Recibo e arquivo transmitido", "2 obrigações"),
        (7, "Pós-entrega", "Plano de correção e prevenção", "0 obrigações"),
    ]
    assert len(fluxo_fiscal.ETAPAS_FLUXO_FISCAL) == 7
    for num, titulo, controle, contagem_txt in esperadas:
        assert f"{num}. {titulo}" in svg
        assert controle in svg
        assert contagem_txt in svg

    assert ctx["contagem_por_etapa"] == {1: 1, 2: 0, 3: 0, 4: 0, 5: 0, 6: 2, 7: 0}


def test_render_fiscal_obrigacoes_ui_svg_tabela_crud_e_ajuda() -> None:
    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}
    app.jinja_env.globals["dossie_ativo"] = lambda: "D3"
    ctx = _contexto_f2_sintetico()

    with app.test_request_context("/fiscal/obrigacoes"):
        html = app.jinja_env.get_template("fiscal_obrigacoes.html").render(**ctx)

    assert "Estação F2 · Dossiê 3" in html
    assert "Fluxo do setor fiscal e obrigações" in html
    assert "Fluxo do documento à obrigação — Aula 17, slide 26" in html
    assert 'role="img"' in html
    assert 'data-modo="consulta"' in html
    assert "data-help-missing" not in html

    # Obrigacoes sinteticas na tabela e nos cards CRUD
    assert "OB-SINT-01" in html
    assert "Declaracao sintetica mensal" in html
    assert "Orgao Federal Sintetico" in html
    assert "Federal" in html
    assert "Mensal" in html
    assert "Dia 20 do mes seguinte" in html
    assert "OB-SINT-02" in html
    assert "Estadual" in html
    assert "Por operação" in html
    assert "OB-SINT-03" in html
    assert "Aduaneira" in html
    assert "Eventual" in html

    # Todos os fieldsets crud-fs iniciam desabilitados (modo consulta)
    fieldsets = re.findall(r'<fieldset\b[^>]*class="[^"]*crud-fs[^"]*"[^>]*>', html)
    assert len(fieldsets) >= 4
    for fs in fieldsets:
        assert "disabled" in fs

    # 100% dos <label> possuem icone de ajuda m.tip(...)
    labels = re.findall(r"<label\b.*?</label>", html, flags=re.S)
    assert labels
    sem_tip = [lb[:120] for lb in labels if 'class="tip"' not in lb]
    assert not sem_tip, f"Labels sem tip: {sem_tip[:3]}"


def test_rotas_rotulos_e_ajuda_f2() -> None:
    app = create_app()
    for ep in (
        "fiscal_obrigacoes",
        "post_fiscal_obrigacao_nova",
        "post_fiscal_obrigacao_salvar",
        "post_fiscal_obrigacao_excluir",
    ):
        assert ep in app.view_functions

    assert set(rotulos.ROTULOS["esfera_fiscal"].keys()) == {"federal", "estadual", "municipal", "aduaneira"}
    assert set(rotulos.ROTULOS["periodicidade_fiscal"].keys()) == {"por_operacao", "mensal", "anual", "eventual"}
    assert set(rotulos.ROTULOS["raia_fiscal"].keys()) == {"operacao", "fiscal", "fisco"}
    assert rotulos.rotulo("por_operacao", "periodicidade_fiscal") == "Por operação"
    assert rotulos.rotulo("aduaneira", "esfera_fiscal") == "Aduaneira"
    assert rotulos.rotulo("fiscal", "raia_fiscal") == "Setor fiscal"
    assert set(ajuda.ESTACOES["fiscal_obrigacoes"].keys()) == {"titulo", "pratica", "desenviesar", "dossie"}


def test_repo_d3_f2_validacoes_puras() -> None:
    base = {
        "codigo": "OB-1",
        "nome": "Obrigacao sintetica",
        "orgao": "RFB",
        "esfera": "federal",
        "periodicidade": "mensal",
        "raia_fluxo": "fiscal",
        "etapa_fluxo": "6",
        "ordem": "1",
        "status_validacao": "pendente_revisao",
    }
    with pytest.raises(ValueError, match="código"):
        repo_d3.incluir_obrigacao_fiscal({**base, "codigo": "  "})
    with pytest.raises(ValueError, match="nome"):
        repo_d3.incluir_obrigacao_fiscal({**base, "nome": ""})
    with pytest.raises(ValueError, match="órgão"):
        repo_d3.incluir_obrigacao_fiscal({**base, "orgao": ""})
    with pytest.raises(ValueError, match="Esfera inválida"):
        repo_d3.incluir_obrigacao_fiscal({**base, "esfera": "distrital"})
    with pytest.raises(ValueError, match="Periodicidade inválida"):
        repo_d3.incluir_obrigacao_fiscal({**base, "periodicidade": "trimestral"})
    with pytest.raises(ValueError, match="Raia do fluxo inválida"):
        repo_d3.incluir_obrigacao_fiscal({**base, "raia_fluxo": "socias"})
    with pytest.raises(ValueError, match="Etapa do fluxo inválida"):
        repo_d3.incluir_obrigacao_fiscal({**base, "etapa_fluxo": "0"})
    with pytest.raises(ValueError, match="Etapa do fluxo inválida"):
        repo_d3.incluir_obrigacao_fiscal({**base, "etapa_fluxo": "8"})
    with pytest.raises(ValueError, match="Etapa do fluxo inválida"):
        repo_d3.incluir_obrigacao_fiscal({**base, "etapa_fluxo": "abc"})
    with pytest.raises(ValueError, match="ordem"):
        repo_d3.salvar_obrigacao_fiscal(10, {**base, "ordem": "0"})
    with pytest.raises(ValueError, match="Situação na quarentena inválida"):
        repo_d3.salvar_obrigacao_fiscal(10, {**base, "status_validacao": "invalido"})
    with pytest.raises(ValueError, match="justificativa técnica"):
        repo_d3.salvar_obrigacao_fiscal(
            10,
            {**base, "status_validacao": "homologado_contadora", "justificativa_contadora": "  "},
        )


def test_doc01_html_contem_svg_obrigacao_fixture_e_narrativa() -> None:
    ctx = _contexto_f2_sintetico()
    dados = {
        "emitido_em": datetime(2026, 12, 5, 15, 30, 0),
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
            "d3_01_fluxo_obrigacoes": [
                {
                    "titulo": "Nota metodologica do fluxo fiscal",
                    "conteudo_md": "Texto narrativo sintetico sobre o fluxo de obrigacoes.",
                    "status_validacao": "pendente_revisao",
                }
            ]
        },
        "quarentena": [],
        "pendencias_total": 2,
        "obrigacoes_fiscais": ctx,
    }

    info = emissor_dossie3.DOCUMENTOS["d3_01_fluxo_obrigacoes"]
    assert info["arquivo"] == "01_Fluxo_Obrigacoes_Fiscais.pdf"
    assert info["nn"] == "01"
    assert info["curto"] == "Fluxo e obrigações"
    assert info["titulo"] == "Fluxo do setor fiscal e inventário de obrigações"

    html = emissor_dossie3.html_documento("d3_01_fluxo_obrigacoes", para_web=True, dados=dados)
    assert "Fluxo do setor fiscal e inventário de obrigações" in html
    assert "<svg " in html
    assert "Fluxo do documento à obrigação — Aula 17, slide 26" in html
    assert "OB-SINT-01" in html
    assert "Declaracao sintetica mensal" in html
    assert "Orgao Federal Sintetico" in html
    assert "Dia 20 do mes seguinte" in html
    assert "https://exemplo.gov.br/ob-sint-01" in html
    assert "OB-SINT-02" in html
    assert "Texto narrativo sintetico sobre o fluxo de obrigacoes." in html
    assert "—" in html
