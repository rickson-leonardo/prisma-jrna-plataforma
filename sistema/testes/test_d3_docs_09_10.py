"""Testes puros (sem banco) dos Docs 00 (matriz P1–P10), 09 (premissas/riscos/dúvidas/fontes) e 10 (IA) do Dossiê 3."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sistema.web import emissor_dossie3


def _dados_sinteticos_d3() -> dict[str, Any]:
    return {
        "emitido_em": datetime(2026, 12, 5, 16, 0, 0),
        "empresa": {
            "id": 1,
            "chave": "emp:rota_sul_d2",
            "nome_curto": "Rota Sul",
            "razao_social": "Rota Sul Importadora, Exportadora, Comércio e Distribuidora Ltda.",
            "status_validacao": "pendente_revisao",
        },
        "estabelecimentos": [
            {
                "id": 1,
                "tipo": "matriz",
                "cnpj": "11.222.333/0001-81",
                "uf": "GO",
                "municipio": "Goiânia",
                "endereco": "Rua das Mangueiras, nº 215",
                "status_validacao": "pendente_revisao",
            }
        ],
        "rt": {"nome": "Contadora Teste", "crc": "CRC-DF 000.000/O-0"},
        "secoes": {},
        "quarentena": [
            {
                "modulo": "fiscal_parametros",
                "total": 2,
                "homologados": 1,
                "inconsistencias": 0,
                "pendentes": 1,
            }
        ],
        "pendencias_total": 1,
        "regua": [
            {
                "matriz": "d3_p1",
                "bloco": "P1",
                "bloco_titulo": "Fluxo e obrigações fiscais",
                "codigo": "C-01",
                "descricao": "Critério sintético 1",
                "referencia_fonte": "Doc. 01",
                "nota": 4,
                "nao_aplicavel": False,
                "status_validacao": "homologado_contadora",
            },
            {
                "matriz": "d3_p1",
                "bloco": "P1",
                "bloco_titulo": "Fluxo e obrigações fiscais",
                "codigo": "C-02",
                "descricao": "Critério sintético 2",
                "referencia_fonte": "Doc. 01",
                "nota": 3,
                "nao_aplicavel": False,
                "status_validacao": "pendente_revisao",
            },
            {
                "matriz": "d3_p2",
                "bloco": "P2",
                "bloco_titulo": "Parametrização fiscal",
                "codigo": "C-03",
                "descricao": "Critério sintético sem nota",
                "referencia_fonte": "Doc. 02",
                "nota": None,
                "nao_aplicavel": False,
                "status_validacao": "pendente_revisao",
            },
            {
                "matriz": "d3_p10",
                "bloco": "P10",
                "bloco_titulo": "Declaração de uso de IA",
                "codigo": "C-10",
                "descricao": "Critério sintético P10",
                "referencia_fonte": "Doc. 10",
                "nota": 4,
                "nao_aplicavel": False,
                "status_validacao": "homologado_contadora",
            },
        ],
        "consultas_d3": [
            {
                "numero_questao": 1,
                "enunciado": "Risco de segregação indevida de receitas na operação interestadual",
                "resposta_autoral": "Manter memória de conferência segregada até revisão final.",
                "norma_citada": "Norma sintética risco",
                "link_oficial": "https://exemplo.gov.br/risco-01",
                "data_acesso": "2026-12-01",
                "impacto_se_alterada": "Recálculo integral da apuração mensal.",
                "status_validacao": "alerta_inconsistencia",
            },
            {
                "numero_questao": 2,
                "enunciado": "Dúvida sobre tratamento de despesa aduaneira na base estadual",
                "resposta_autoral": "Levar o ponto para validação coletiva com a contadora.",
                "norma_citada": "Norma sintética dúvida",
                "link_oficial": "https://exemplo.gov.br/duvida-02",
                "data_acesso": "2026-12-02",
                "impacto_se_alterada": "Ajuste na base de cálculo da importação.",
                "status_validacao": "pendente_revisao",
            },
            {
                "numero_questao": 3,
                "enunciado": "Premissa de vigência cadastral do estabelecimento matriz",
                "resposta_autoral": "Adotar data de referência registrada no cadastro fiscal.",
                "norma_citada": "Norma sintética premissa",
                "link_oficial": "https://exemplo.gov.br/premissa-03",
                "data_acesso": "2026-12-03",
                "impacto_se_alterada": "Revisão da ficha do estabelecimento.",
                "status_validacao": "homologado_contadora",
            },
        ],
        "fontes_d3": [
            {
                "categoria": "simples_anexo_i",
                "codigo": "SN-FAIXA-TESTE",
                "descricao": "Faixa sintética de referência",
                "norma_citada": "Norma sintética Simples",
                "link_oficial": "https://exemplo.gov.br/simples-anexo-i",
                "data_consulta": "2026-12-04",
                "status_validacao": "pendente_revisao",
            }
        ],
        "diario_ia_d3": [
            {
                "ferramenta": "Assistente IA Sintético",
                "entregavel": "Doc. 09 — Premissas e Fontes",
                "finalidade": "Organização inicial do quadro de consultas",
                "prompt_resumo": "Agrupar consultas por tipo preservando fontes oficiais.",
                "fonte_oficial": "https://exemplo.gov.br/fonte-oficial-ia",
                "revisao_humana": "Texto conferido manualmente contra a legislação.",
                "status_validacao": "pendente_revisao",
            }
        ],
    }


def test_documentos_ordem_por_nn_inclui_09_e_10() -> None:
    nns = [v["nn"] for v in emissor_dossie3.DOCUMENTOS.values()]
    assert nns == sorted(nns)
    assert nns[0] == "00" and nns[-2:] == ["09", "10"]
    assert emissor_dossie3.DOCUMENTOS["d3_09_premissas"]["arquivo"] == "09_Premissas_Riscos_Duvidas_Fontes.pdf"
    assert emissor_dossie3.DOCUMENTOS["d3_10_ia"]["arquivo"] == "10_Declaracao_Uso_IA.pdf"


def test_doc00_renderiza_matriz_produtos_e_traco_sem_nota() -> None:
    html = emissor_dossie3.html_documento("d3_00_indice", para_web=True, dados=_dados_sinteticos_d3())

    assert "Matriz de produtos P1–P10" in html
    assert "Fluxo e obrigações fiscais" in html
    assert "Parametrização fiscal" in html
    assert "Declaração de uso de IA" in html

    idx_p1 = html.index("<strong>P1</strong>")
    idx_p2 = html.index("<strong>P2</strong>")
    idx_p10 = html.index("<strong>P10</strong>")
    assert idx_p1 < idx_p2 < idx_p10

    linha_p1 = html[idx_p1:idx_p2]
    assert ">3,5<" in linha_p1

    linha_p2 = html[idx_p2:idx_p10]
    assert '<td class="num">—</td>' in linha_p2


def test_doc09_renderiza_risco_duvida_premissa_e_fonte_nas_secoes() -> None:
    html = emissor_dossie3.html_documento("d3_09_premissas", para_web=True, dados=_dados_sinteticos_d3())

    s_risco = html.index("Situações de risco")
    s_duvida = html.index("Dúvidas para validação coletiva")
    s_premissa = html.index("Premissas e consultas")
    s_fontes = html.index("Fontes oficiais dos parâmetros")

    assert s_risco < s_duvida < s_premissa < s_fontes

    bloco_risco = html[s_risco:s_duvida]
    bloco_duvida = html[s_duvida:s_premissa]
    bloco_premissa = html[s_premissa:s_fontes]
    bloco_fontes = html[s_fontes:]

    assert "Risco de segregação indevida de receitas na operação interestadual" in bloco_risco
    assert "Manter memória de conferência segregada até revisão final." in bloco_risco
    assert "Norma sintética risco" in bloco_risco
    assert "https://exemplo.gov.br/risco-01" in bloco_risco
    assert "01/12/2026" in bloco_risco
    assert "Recálculo integral da apuração mensal." in bloco_risco
    assert "Inconsistência apontada" in bloco_risco
    assert "Dúvida sobre tratamento" not in bloco_risco

    assert "Dúvida sobre tratamento de despesa aduaneira na base estadual" in bloco_duvida
    assert "Levar o ponto para validação coletiva com a contadora." in bloco_duvida
    assert "Norma sintética dúvida" in bloco_duvida
    assert "https://exemplo.gov.br/duvida-02" in bloco_duvida
    assert "02/12/2026" in bloco_duvida
    assert "Ajuste na base de cálculo da importação." in bloco_duvida
    assert "Pendente de revisão" in bloco_duvida
    assert "Premissa de vigência cadastral" not in bloco_duvida

    assert "Premissa de vigência cadastral do estabelecimento matriz" in bloco_premissa
    assert "Adotar data de referência registrada no cadastro fiscal." in bloco_premissa
    assert "Norma sintética premissa" in bloco_premissa
    assert "https://exemplo.gov.br/premissa-03" in bloco_premissa
    assert "03/12/2026" in bloco_premissa
    assert "Revisão da ficha do estabelecimento." in bloco_premissa
    assert "Homologado pela contadora" in bloco_premissa

    assert "SN-FAIXA-TESTE" in bloco_fontes
    assert "Simples Nacional — Anexo I" in bloco_fontes
    assert "Norma sintética Simples" in bloco_fontes
    assert "https://exemplo.gov.br/simples-anexo-i" in bloco_fontes
    assert "04/12/2026" in bloco_fontes
    assert "Pendente de revisão" in bloco_fontes

    # Contagem de pendências do Doc 09: 2 consultas não homologadas + 1 fonte pendente = 3
    assert "<strong>3</strong> registro(s) deste documento" in html


def test_doc10_renderiza_diario_ia_e_frase_fixa() -> None:
    html = emissor_dossie3.html_documento("d3_10_ia", para_web=True, dados=_dados_sinteticos_d3())

    frase_fixa = (
        "Resposta de IA sem validação permanece como hipótese (Aula 17, slide 37): "
        "todo registro proposto com apoio de IA entrou como pendente de revisão e só vale após homologação da contadora."
    )
    assert frase_fixa in html
    assert "Assistente IA Sintético" in html
    assert "Doc. 09 — Premissas e Fontes" in html
    assert "Organização inicial do quadro de consultas" in html
    assert "Agrupar consultas por tipo preservando fontes oficiais." in html
    assert "https://exemplo.gov.br/fonte-oficial-ia" in html
    assert "Texto conferido manualmente contra a legislação." in html
    assert "Pendente de revisão" in html
    # Contagem de pendências do Doc 10: 1 linha pendente em diario_ia_d3
    assert "<strong>1</strong> registro(s) deste documento" in html
