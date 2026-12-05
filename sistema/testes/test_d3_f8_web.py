"""Testes puros (sem banco) da Estacao F8 — Auditoria da NFS-e (repo_d3, rotas e template)."""

from __future__ import annotations

import re
from typing import Any

import pytest

from sistema.web import ajuda, repo_d3, rotulos
from sistema.web.app import create_app


def _contexto_sintetico() -> dict[str, Any]:
    nfse = {
        "documento_chave": "nrm:df:d3:sintetica",
        "numero": "2026/999001",
        "data_emissao": "2026-10-15",
        "prestador": "Prestadora Sintetica Ltda.",
        "tomador": "Ente Federal Sintetico",
        "natureza_operacao": "Prestacao de servicos sinteticos",
        "chave_acesso": "NFSE-CHAVE-SINTETICA",
        "valor_total_centavos": 100_000,
        "valor_bruto_centavos": 100_000,
        "tributos": [
            {"tributo": "ISS", "base_centavos": 100_000, "aliquota_texto": "2%", "valor_centavos": 2_000},
            {"tributo": "IRRF", "base_centavos": 100_000, "aliquota_texto": "1%", "valor_centavos": 1_000},
            {"tributo": "CSLL", "base_centavos": 100_000, "aliquota_texto": "1%", "valor_centavos": 1_000},
            {"tributo": "PIS", "base_centavos": 100_000, "aliquota_texto": "0,5%", "valor_centavos": 500},
            {"tributo": "COFINS", "base_centavos": 100_000, "aliquota_texto": "2%", "valor_centavos": 2_000},
        ],
        "retencoes_informadas": {"ISS": 2_000, "IRRF": 1_000, "CSLL": 1_000, "PIS": 500, "COFINS": 2_000},
    }
    parametros = [
        {
            "id": 101,
            "categoria": "retencao_federal_in1234",
            "codigo": "IRRF",
            "descricao": "Aliquota sintetica IRRF",
            "aliquota_micro": 20_000,
            "norma_citada": "Norma sintetica IRRF",
            "link_oficial": "https://exemplo.gov.br/norma-irrf",
            "data_consulta": "2026-11-01",
            "status_validacao": "pendente_revisao",
            "justificativa_contadora": None,
        },
        {
            "id": 102,
            "categoria": "retencao_federal_in1234",
            "codigo": "CSLL",
            "descricao": "Aliquota sintetica CSLL",
            "aliquota_micro": 10_000,
            "norma_citada": "Norma sintetica CSLL",
            "link_oficial": "https://exemplo.gov.br/norma-csll",
            "data_consulta": "2026-11-01",
            "status_validacao": "homologado_contadora",
            "justificativa_contadora": "Conferido em fonte oficial.",
        },
        {
            "id": 103,
            "categoria": "retencao_federal_in1234",
            "codigo": "PIS",
            "descricao": "Aliquota sintetica PIS",
            "aliquota_micro": 5_000,
            "norma_citada": "Norma sintetica PIS",
            "link_oficial": "https://exemplo.gov.br/norma-pis",
            "data_consulta": "2026-11-01",
            "status_validacao": "homologado_contadora",
            "justificativa_contadora": "Conferido em fonte oficial.",
        },
        {
            "id": 104,
            "categoria": "retencao_federal_in1234",
            "codigo": "COFINS",
            "descricao": "Aliquota sintetica COFINS",
            "aliquota_micro": 20_000,
            "norma_citada": "Norma sintetica COFINS",
            "link_oficial": "https://exemplo.gov.br/norma-cofins",
            "data_consulta": "2026-11-01",
            "status_validacao": "homologado_contadora",
            "justificativa_contadora": "Conferido em fonte oficial.",
        },
    ]
    papel_trabalho = [
        {
            "id": 201,
            "tipo_registro": "papel_trabalho_nfse",
            "codigo": "NFSE-L1",
            "titulo": "Codigo do servico",
            "norma_referencia": "Norma sintetica A",
            "objetivo_ou_evidencia": "99.01",
            "procedimento_ou_risco": "Solicitar correcao cadastral",
            "valor_v1_centavos": None,
            "valor_recalculado_centavos": None,
            "conclusao_ou_correcao": "99.02",
            "responsavel": "Prestador",
            "prazo_texto": "Antes do pagamento",
            "situacao_achado": "aberto_cliente",
            "status_validacao": "pendente_revisao",
            "justificativa_contadora": None,
        },
        {
            "id": 202,
            "tipo_registro": "papel_trabalho_nfse",
            "codigo": "NFSE-L2",
            "titulo": "Municipio do ISS",
            "norma_referencia": "Norma sintetica B",
            "objetivo_ou_evidencia": "Cidade Alfa/XX",
            "procedimento_ou_risco": "Nenhuma acao adicional",
            "valor_v1_centavos": None,
            "valor_recalculado_centavos": None,
            "conclusao_ou_correcao": "Cidade Alfa/XX",
            "responsavel": "Tomador",
            "prazo_texto": "Imediato",
            "situacao_achado": "conforme",
            "status_validacao": "homologado_contadora",
            "justificativa_contadora": "Validado.",
        },
        {
            "id": 205,
            "tipo_registro": "papel_trabalho_nfse",
            "codigo": "NFSE-L5",
            "titulo": "ISSQN retido",
            "norma_referencia": "Norma sintetica ISS",
            "objetivo_ou_evidencia": "Retencao informada",
            "procedimento_ou_risco": "Ajustar retencao de ISS",
            "valor_v1_centavos": 2_000,
            "valor_recalculado_centavos": 0,
            "conclusao_ou_correcao": "Sem retencao pelo tomador",
            "responsavel": "Prestador",
            "prazo_texto": "Antes do pagamento",
            "situacao_achado": "aberto_cliente",
            "status_validacao": "pendente_revisao",
            "justificativa_contadora": None,
        },
    ]
    achados = [
        {
            "id": 301,
            "tipo_registro": "achado_nfse",
            "codigo": "AUD-NFSE-01",
            "titulo": "Divergencia sintetica de retencao",
            "norma_referencia": "Norma sintetica",
            "objetivo_ou_evidencia": "Confronto da nota sintetica",
            "procedimento_ou_risco": "Risco fiscal e financeiro antes da liquidacao",
            "valor_v1_centavos": 1_000,
            "valor_recalculado_centavos": 2_000,
            "conclusao_ou_correcao": "Reter pagamento ate substituicao da nota",
            "responsavel": "Setor financeiro",
            "prazo_texto": "Antes do pagamento",
            "situacao_achado": "aberto_cliente",
            "status_validacao": "pendente_revisao",
            "justificativa_contadora": None,
        }
    ]
    premissas = [
        {
            "id": 401,
            "numero_questao": 1,
            "enunciado": "Premissa sintetica sobre incidencia tributaria.",
            "norma_citada": "Norma sintetica X",
            "link_oficial": "https://exemplo.gov.br/premissa",
            "status_validacao": "pendente_revisao",
        }
    ]
    resultado = repo_d3._montar_resultado_nfse(nfse, parametros, papel_trabalho)
    parametros_pendentes = sum(1 for p in parametros if p["status_validacao"] != "homologado_contadora")
    return {
        "empresa": {"id": 1, "dossie": "D3", "nome_curto": "Empresa Sintetica"},
        "nfse": nfse,
        "parametros": parametros,
        "papel_trabalho": papel_trabalho,
        "achados": achados,
        "premissas": premissas,
        "resultado": resultado,
        "parametros_pendentes": parametros_pendentes,
    }


def test_render_fiscal_nfse_6_linhas_consulta_fieldsets_e_ajuda() -> None:
    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}
    app.jinja_env.globals["dossie_ativo"] = lambda: "D3"
    ctx = _contexto_sintetico()

    with app.test_request_context("/fiscal/nfse"):
        html = app.jinja_env.get_template("fiscal_nfse.html").render(**ctx)

    assert "Estação F8 · Dossiê 3" in html
    assert "Auditoria da NFS-e (Horizonte × ente federal)" in html
    assert 'data-modo="consulta"' in html
    assert "data-help-missing" not in html

    # Tabela do papel de trabalho deve ter exatamente 6 linhas no tbody
    m_tab = re.search(r'<table id="tabela-papel-trabalho">.*?<tbody>(.*?)</tbody>', html, flags=re.S)
    assert m_tab is not None
    linhas_tr = re.findall(r"<tr\b", m_tab.group(1))
    assert len(linhas_tr) == 6

    # Todos os fieldsets crud-fs devem iniciar desabilitados (modo consulta)
    fieldsets = re.findall(r'<fieldset\b[^>]*class="[^"]*crud-fs[^"]*"[^>]*>', html)
    assert len(fieldsets) >= 5
    for fs in fieldsets:
        assert "disabled" in fs

    # 100% dos <label> devem ter icone de ajuda m.tip(...)
    labels = re.findall(r"<label\b.*?</label>", html, flags=re.S)
    assert labels
    sem_tip = [lb[:120] for lb in labels if 'class="tip"' not in lb]
    assert not sem_tip, f"Labels sem tip: {sem_tip[:3]}"

    # Aviso de pendencias exibido quando ha parametro nao homologado
    assert 'id="aviso-pendencias-f8"' in html
    assert "1 parâmetro(s) legal(is) ainda não homologado(s)" in html
    assert "não validado" in html


def test_rotas_rotulos_e_ajuda_f8() -> None:
    app = create_app()
    for ep in (
        "fiscal_nfse",
        "post_fiscal_nfse_registro_novo",
        "post_fiscal_nfse_registro_salvar",
        "post_fiscal_nfse_parametro_salvar",
    ):
        assert ep in app.view_functions

    assert "papel_trabalho_nfse" in rotulos.ROTULOS["tipo_auditoria"]
    assert "achado_nfse" in rotulos.ROTULOS["tipo_auditoria"]
    assert "retencao_federal_in1234" in rotulos.ROTULOS["categoria_parametro"]
    assert set(ajuda.ESTACOES["fiscal_nfse"].keys()) == {"titulo", "pratica", "desenviesar", "dossie"}


def test_repo_d3_mapeamento_iss_e_validacoes_puras() -> None:
    ctx = _contexto_sintetico()
    # NFSE-L5 com valor_recalculado_centavos = 0 -> ISS retido False -> correto = 0
    assert ctx["resultado"]["linhas"][4]["correto"] == 0

    # NFSE-L5 com valor_recalculado_centavos = None -> iss_retido_pelo_tomador = None -> ausente
    pt_none = [dict(r, valor_recalculado_centavos=None) if r["codigo"] == "NFSE-L5" else r for r in ctx["papel_trabalho"]]
    res_none = repo_d3._montar_resultado_nfse(ctx["nfse"], ctx["parametros"], pt_none)
    assert "premissa retencao ISS" in res_none["ausentes"]
    assert res_none["linhas"][4]["correto"] is None

    # NFSE-L5 com valor_recalculado_centavos > 0 -> iss_retido_pelo_tomador = True -> correto = informado
    pt_pos = [dict(r, valor_recalculado_centavos=2_000) if r["codigo"] == "NFSE-L5" else r for r in ctx["papel_trabalho"]]
    res_pos = repo_d3._montar_resultado_nfse(ctx["nfse"], ctx["parametros"], pt_pos)
    assert res_pos["linhas"][4]["correto"] == 2_000

    # Validacoes em portugues antes de abrir conexao
    with pytest.raises(ValueError, match="Tipo de registro inválido"):
        repo_d3.salvar_registro_nfse(None, {"titulo": "X", "codigo": "C1", "tipo_registro": "achado", "situacao_achado": "conforme"})
    with pytest.raises(ValueError, match="Situação do achado inválida"):
        repo_d3.salvar_registro_nfse(None, {"titulo": "X", "codigo": "C1", "tipo_registro": "achado_nfse", "situacao_achado": "saneado_v2"})
    with pytest.raises(ValueError, match="título"):
        repo_d3.salvar_registro_nfse(1, {"titulo": " ", "situacao_achado": "conforme"})
    with pytest.raises(ValueError, match="código"):
        repo_d3.salvar_registro_nfse(None, {"titulo": "X", "codigo": "", "tipo_registro": "achado_nfse", "situacao_achado": "conforme"})
