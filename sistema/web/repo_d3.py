"""Repositorio PostgreSQL das Estacoes do Dossie 3 (Setor Fiscal — Rota Sul / Horizonte)."""

from __future__ import annotations

import json
import uuid
from typing import Any, Mapping, Sequence

from sistema.erp import motor_fiscal
from sistema.pg.db import conectar_pg
from sistema.web import fluxo_fiscal, repo, texto

EMPRESA_HORIZONTE_CHAVE = "emp:horizonte"
EMPRESA_ROTA_SUL_D4_CHAVE = "emp:rota_sul_d4"
EMPRESA_MEIA_PONTE_CHAVE = "emp:meia_ponte"
DOC_NFSE_CHAVE = "nrm:df:d3:nfse_2026_000184"
TIPOS_AUDITORIA_NFSE = ("papel_trabalho_nfse", "achado_nfse")
SITUACOES_AUDITORIA_NFSE = ("aberto_cliente", "conforme")
_STATUS_VALIDACAO = ("pendente_revisao", "alerta_inconsistencia", "homologado_contadora")
_STATUS_VALIDACAO_PRODUTO = ("acervo_referencia", *_STATUS_VALIDACAO)
ORIGENS_MERCADORIA = ("0", "1", "2", "3", "4", "5", "6", "7", "8")
CRTS_VALIDOS = ("", "1", "2", "3", "4")
SITUACOES_CHECKLIST_FISCAL = ("ok", "pendente", "nao_aplicavel")
ESFERAS_FISCAIS = ("federal", "estadual", "municipal", "aduaneira")
PERIODICIDADES_FISCAIS = ("por_operacao", "mensal", "anual", "eventual")
RAIAS_FISCAIS = ("operacao", "fiscal", "fisco")
_TRIBUTOS_FEDERAIS = ("IRRF", "CSLL", "PIS", "COFINS")


def _validar_homologacao(status_validacao: str, justificativa: str | None) -> None:
    if status_validacao == "homologado_contadora" and not (justificativa or "").strip():
        raise ValueError("Para homologar, registre a justificativa técnica da contadora (campo obrigatório).")


def _horizonte_id(cur: Any) -> int:
    cur.execute("SELECT id FROM erp.empresa WHERE chave = %s", (EMPRESA_HORIZONTE_CHAVE,))
    row = cur.fetchone()
    if not row:
        raise RuntimeError(f"Empresa {EMPRESA_HORIZONTE_CHAVE} não encontrada.")
    return int(row["id"])


def _montar_resultado_nfse(
    nfse: Mapping[str, Any],
    parametros: Sequence[Mapping[str, Any]],
    papel_trabalho: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Monta entradas do motor fiscal exclusivamente a partir dos registros do banco."""
    aliquotas_micro: dict[str, int | None] = {}
    for par in parametros:
        cod = str(par.get("codigo") or "").strip().upper()
        if cod in _TRIBUTOS_FEDERAIS:
            raw = par.get("aliquota_micro")
            aliquotas_micro[cod] = int(raw) if raw is not None else None

    pt_por_cod = {str(r.get("codigo") or "").strip().upper(): r for r in papel_trabalho}

    achados_qualitativos: list[dict[str, Any]] = []
    for cod, item_key in (("NFSE-L1", "codigo_servico"), ("NFSE-L2", "municipio_iss")):
        row = pt_por_cod.get(cod)
        if row is not None:
            achados_qualitativos.append({
                "item": item_key,
                "informado": str(row.get("objetivo_ou_evidencia") or ""),
                "correto": str(row.get("conclusao_ou_correcao") or ""),
                "fundamento": str(row.get("norma_referencia") or ""),
                "providencia": str(row.get("procedimento_ou_risco") or ""),
                "divergente": row.get("situacao_achado") == "aberto_cliente",
            })

    iss_retido_pelo_tomador: bool | None = None
    l5 = pt_por_cod.get("NFSE-L5")
    if l5 is not None and l5.get("valor_recalculado_centavos") is not None:
        iss_retido_pelo_tomador = int(l5["valor_recalculado_centavos"]) > 0

    resultado = motor_fiscal.auditar_retencoes(
        nfse=nfse,
        aliquotas_micro=aliquotas_micro,
        iss_retido_pelo_tomador=iss_retido_pelo_tomador,
        achados_qualitativos=achados_qualitativos,
    )

    for idx, cod in ((2, "NFSE-L3"), (3, "NFSE-L4"), (4, "NFSE-L5"), (5, "NFSE-L6")):
        row = pt_por_cod.get(cod)
        if row is not None:
            if not resultado["linhas"][idx]["fundamento"]:
                resultado["linhas"][idx]["fundamento"] = str(row.get("norma_referencia") or "")
            if not resultado["linhas"][idx]["providencia"]:
                resultado["linhas"][idx]["providencia"] = str(row.get("procedimento_ou_risco") or "")

    return resultado


def carregar_auditoria_nfse() -> dict[str, Any]:
    """Carrega dados da Estacao F8 (espelho da NFS-e, parametros, PTs, achados, premissas e motor)."""
    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        emp_d3_id = int(emp_d3["id"])
        with conn.cursor() as cur:
            horizonte_id = _horizonte_id(cur)

            cur.execute("SELECT * FROM erp.vw_auditoria_retencoes_d3")
            ret_rows = cur.fetchall()

            cur.execute(
                "SELECT natureza_operacao, chave_acesso FROM erp.documento_fiscal WHERE chave = %s",
                (DOC_NFSE_CHAVE,),
            )
            doc_row = cur.fetchone()

            cur.execute(
                """
                SELECT * FROM erp.parametro_legal
                WHERE empresa_id IS NULL AND categoria = 'retencao_federal_in1234'
                ORDER BY ordem, id
                """
            )
            parametros = cur.fetchall()

            cur.execute(
                """
                SELECT * FROM erp.auditoria_folha
                WHERE empresa_id = %s AND tipo_registro = 'papel_trabalho_nfse'
                ORDER BY ordem, id
                """,
                (horizonte_id,),
            )
            papel_trabalho = cur.fetchall()

            cur.execute(
                """
                SELECT * FROM erp.auditoria_folha
                WHERE empresa_id = %s AND tipo_registro = 'achado_nfse'
                ORDER BY ordem, id
                """,
                (horizonte_id,),
            )
            achados = cur.fetchall()

            cur.execute(
                """
                SELECT * FROM erp.consulta_normativa
                WHERE empresa_id = %s AND dossie = 'D3' AND decisao_impactada = 'F8'
                ORDER BY numero_questao
                """,
                (emp_d3_id,),
            )
            premissas = cur.fetchall()

    primeira = ret_rows[0] if ret_rows else {}
    tributos = [
        {
            "tributo": str(r["tributo"]),
            "base_centavos": int(r["base_centavos"] or 0),
            "aliquota_texto": str(r.get("aliquota_texto") or ""),
            "valor_centavos": int(r["valor_centavos"] or 0),
        }
        for r in ret_rows
    ]
    retencoes_informadas = {t["tributo"].upper(): t["valor_centavos"] for t in tributos}
    bruto = int(primeira.get("valor_total_centavos") or 0)
    nfse = {
        "documento_chave": primeira.get("documento_chave") or DOC_NFSE_CHAVE,
        "numero": primeira.get("numero") or "—",
        "data_emissao": primeira.get("data_emissao"),
        "prestador": primeira.get("prestador") or "—",
        "tomador": primeira.get("tomador") or "—",
        "natureza_operacao": (doc_row or {}).get("natureza_operacao") or "—",
        "chave_acesso": (doc_row or {}).get("chave_acesso") or "",
        "valor_total_centavos": bruto,
        "valor_bruto_centavos": bruto,
        "tributos": tributos,
        "retencoes_informadas": retencoes_informadas,
    }

    resultado = _montar_resultado_nfse(nfse, parametros, papel_trabalho)
    parametros_pendentes = sum(
        1 for p in parametros if p.get("status_validacao") != "homologado_contadora"
    )

    return {
        "empresa": emp_d3,
        "nfse": nfse,
        "parametros": parametros,
        "papel_trabalho": papel_trabalho,
        "achados": achados,
        "premissas": premissas,
        "resultado": resultado,
        "parametros_pendentes": parametros_pendentes,
    }


def salvar_registro_nfse(item_id: int | None, form: Mapping[str, Any]) -> None:
    """Inclui ou atualiza registro de auditoria da NFS-e em erp.auditoria_folha (empresa Horizonte)."""
    titulo = (form.get("titulo") or "").strip()
    if not titulo:
        raise ValueError("Informe o título do registro de auditoria.")

    situacao = (form.get("situacao_achado") or "").strip()
    if situacao not in SITUACOES_AUDITORIA_NFSE:
        raise ValueError(
            "Situação do achado inválida para auditoria de NFS-e (permitido: aberto_cliente ou conforme)."
        )

    status_validacao = (form.get("status_validacao") or "pendente_revisao").strip()
    if status_validacao not in _STATUS_VALIDACAO:
        raise ValueError("Situação na quarentena inválida.")

    tipo = (form.get("tipo_registro") or "").strip()
    codigo = (form.get("codigo") or "").strip().upper()
    if item_id is None:
        if tipo not in TIPOS_AUDITORIA_NFSE:
            raise ValueError(
                "Tipo de registro inválido para auditoria de NFS-e (permitido: papel_trabalho_nfse ou achado_nfse)."
            )
        if not codigo:
            raise ValueError("Informe o código do registro de auditoria.")
    elif tipo and tipo not in TIPOS_AUDITORIA_NFSE:
        raise ValueError(
            "Tipo de registro inválido para auditoria de NFS-e (permitido: papel_trabalho_nfse ou achado_nfse)."
        )

    v1_raw = (form.get("valor_v1_reais") or "").strip()
    v1_val = repo.parse_reais_centavos(v1_raw, 0) if v1_raw else None
    rec_raw = (form.get("valor_recalculado_reais") or "").strip()
    rec_val = repo.parse_reais_centavos(rec_raw, 0) if rec_raw else None

    norma = (form.get("norma_referencia") or "").strip()
    evidencia = (form.get("objetivo_ou_evidencia") or "").strip()
    risco = (form.get("procedimento_ou_risco") or "").strip()
    conclusao = (form.get("conclusao_ou_correcao") or "").strip()
    responsavel = (form.get("responsavel") or "").strip() or None
    prazo = (form.get("prazo_texto") or "").strip() or None
    justificativa = (form.get("justificativa_contadora") or "").strip() or None

    with conectar_pg() as conn:
        with conn.cursor() as cur:
            horizonte_id = _horizonte_id(cur)
            if item_id is None:
                cur.execute(
                    "SELECT COALESCE(MAX(ordem), 0) + 1 AS prox FROM erp.auditoria_folha WHERE empresa_id = %s",
                    (horizonte_id,),
                )
                ord_ = repo.parse_int_br(form.get("ordem"), int(cur.fetchone()["prox"]))
                chave = f"aud:nfse:{repo._slug(codigo)}"
                cur.execute(
                    """
                    INSERT INTO erp.auditoria_folha
                        (chave, empresa_id, tipo_registro, codigo, ordem, titulo, norma_referencia,
                         objetivo_ou_evidencia, procedimento_ou_risco, valor_v1_centavos, valor_recalculado_centavos,
                         conclusao_ou_correcao, responsavel, prazo_texto, situacao_achado,
                         origem_registro, status_validacao, justificativa_contadora)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'usuario', %s, %s)
                    """,
                    (
                        chave, horizonte_id, tipo, codigo, ord_, titulo, norma,
                        evidencia, risco, v1_val, rec_val,
                        conclusao, responsavel, prazo, situacao,
                        status_validacao, justificativa,
                    ),
                )
            else:
                cur.execute(
                    """
                    UPDATE erp.auditoria_folha
                    SET titulo = %s, norma_referencia = %s, objetivo_ou_evidencia = %s,
                        procedimento_ou_risco = %s, valor_v1_centavos = %s, valor_recalculado_centavos = %s,
                        conclusao_ou_correcao = %s, responsavel = %s, prazo_texto = %s, situacao_achado = %s,
                        status_validacao = %s, justificativa_contadora = %s
                    WHERE id = %s AND empresa_id = %s AND tipo_registro IN ('papel_trabalho_nfse', 'achado_nfse')
                    """,
                    (
                        titulo, norma, evidencia,
                        risco, v1_val, rec_val,
                        conclusao, responsavel, prazo, situacao,
                        status_validacao, justificativa,
                        item_id, horizonte_id,
                    ),
                )
                if cur.rowcount == 0:
                    raise ValueError("Registro de auditoria de NFS-e não encontrado.")
        conn.commit()


def salvar_parametro_fiscal(par_id: int, form: Mapping[str, Any]) -> None:
    """Atualiza parametro fiscal global (empresa_id IS NULL) em erp.parametro_legal."""
    aliq_raw = (form.get("aliquota_pct") or "").strip()
    aliq_val = repo.parse_pct_micro(aliq_raw) if aliq_raw else None

    status_validacao = (form.get("status_validacao") or "pendente_revisao").strip()
    if status_validacao not in _STATUS_VALIDACAO:
        raise ValueError("Situação na quarentena inválida.")

    norma = (form.get("norma_citada") or "").strip()
    link = (form.get("link_oficial") or "").strip() or None
    dt_cons = (form.get("data_consulta") or "").strip() or None
    justificativa = (form.get("justificativa_contadora") or "").strip() or None

    with conectar_pg() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE erp.parametro_legal
                SET aliquota_micro = %s, norma_citada = %s, link_oficial = %s,
                    data_consulta = %s, status_validacao = %s, justificativa_contadora = %s
                WHERE id = %s AND empresa_id IS NULL
                """,
                (aliq_val, norma, link, dt_cons, status_validacao, justificativa, par_id),
            )
            if cur.rowcount == 0:
                raise ValueError("Parâmetro fiscal global não encontrado.")
        conn.commit()


# -------------------------------------------------------------------------
# ESTACAO F3: PRODUTOS (DADOS FIXOS) E CHAMADO DE TI (REGRAS POR OPERACAO)
# -------------------------------------------------------------------------
def carregar_produtos_fiscal() -> dict[str, Any]:
    """Carrega produtos (em revisao primeiro) e regras de operacao da empresa D3."""
    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        emp_d3_id = int(emp_d3["id"])
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT * FROM erp.produto
                ORDER BY (status_validacao = 'acervo_referencia'), id
                """
            )
            produtos = cur.fetchall()

            cur.execute(
                """
                SELECT ro.*, p.codigo_interno
                FROM erp.regra_operacao ro
                JOIN erp.produto p ON p.id = ro.produto_id
                WHERE ro.empresa_id = %s
                ORDER BY ro.produto_id, ro.ordem, ro.id
                """,
                (emp_d3_id,),
            )
            regras = cur.fetchall()

    return {
        "empresa": emp_d3,
        "produtos": produtos,
        "regras": regras,
    }


def salvar_produto_fiscal(produto_id: int, form: Mapping[str, Any]) -> None:
    """Atualiza dados fiscais fixos e governanca em erp.produto (sem alterar origem_registro/chave)."""
    orig_raw = (form.get("origem_mercadoria") or "").strip()
    origem_mercadoria = orig_raw or None
    if origem_mercadoria is not None and origem_mercadoria not in ORIGENS_MERCADORIA:
        raise ValueError("Origem da mercadoria inválida (informe um código de 0 a 8 ou deixe vazio).")

    status_validacao = (form.get("status_validacao") or "pendente_revisao").strip()
    if status_validacao not in _STATUS_VALIDACAO_PRODUTO:
        raise ValueError("Situação na quarentena inválida.")

    justificativa = (form.get("justificativa_contadora") or "").strip() or None
    _validar_homologacao(status_validacao, justificativa)

    descricao_tecnica = (form.get("descricao_tecnica") or "").strip() or None
    ncm = (form.get("ncm") or "").strip() or None
    cest = (form.get("cest") or "").strip() or None
    unidade = (form.get("unidade") or "").strip() or None
    gtin = (form.get("gtin") or "").strip() or None
    fonte_normativa = (form.get("fonte_normativa") or "").strip() or None
    vigente_de = (form.get("vigente_de") or "").strip() or None
    responsavel = (form.get("responsavel_cadastro") or "").strip() or None
    aprovador = (form.get("aprovador_cadastro") or "").strip() or None

    with conectar_pg() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE erp.produto
                SET descricao_tecnica = %s, ncm = %s, cest = %s, unidade = %s, gtin = %s,
                    origem_mercadoria = %s, fonte_normativa = %s, vigente_de = %s,
                    responsavel_cadastro = %s, aprovador_cadastro = %s,
                    status_validacao = %s, justificativa_contadora = %s
                WHERE id = %s
                """,
                (
                    descricao_tecnica, ncm, cest, unidade, gtin,
                    origem_mercadoria, fonte_normativa, vigente_de,
                    responsavel, aprovador,
                    status_validacao, justificativa,
                    produto_id,
                ),
            )
            if cur.rowcount == 0:
                raise ValueError("Produto não encontrado.")
        conn.commit()


def salvar_regra_operacao(regra_id: int | None, form: Mapping[str, Any]) -> int:
    """Inclui ou atualiza regra fiscal de operacao (apenas codigos; aliquotas ficam em erp.parametro_legal)."""
    # ponytail: regra_operacao liga produto x operacao aos codigos (CFOP/CSOSN/CST/cBenef/sujeito_st); percentuais vem sempre de erp.parametro_legal.
    # ponytail: modelo exclusivo para Simples Nacional (CSOSN); se a empresa migrar para Lucro Presumido/Real no D4, adicionar coluna cst_icms nullable.
    produto_id = repo.parse_int_br(form.get("produto_id"), 0)
    if produto_id <= 0:
        raise ValueError("Selecione o produto da regra de operação.")

    codigo_operacao = (form.get("codigo_operacao") or "").strip().upper()
    if not codigo_operacao:
        raise ValueError("Informe o código da operação.")

    nome_operacao = (form.get("nome_operacao") or "").strip()
    if not nome_operacao:
        raise ValueError("Informe o nome da operação.")

    uf_origem = (form.get("uf_origem") or "").strip().upper()
    if not uf_origem:
        raise ValueError("Informe a UF de origem.")

    uf_destino = (form.get("uf_destino") or "").strip().upper()
    if not uf_destino:
        raise ValueError("Informe a UF de destino.")

    cfop = (form.get("cfop") or "").strip()
    if not cfop:
        raise ValueError("Informe o CFOP da operação.")

    ordem_raw = (form.get("ordem") or "").strip()
    ordem_val: int | None = None
    if ordem_raw:
        ordem_val = repo.parse_int_br(ordem_raw, 0)
        if ordem_val < 1:
            raise ValueError("A ordem da regra deve ser maior ou igual a 1.")

    status_validacao = (form.get("status_validacao") or "pendente_revisao").strip()
    if status_validacao not in _STATUS_VALIDACAO:
        raise ValueError("Situação na quarentena inválida.")

    justificativa = (form.get("justificativa_contadora") or "").strip() or None
    _validar_homologacao(status_validacao, justificativa)

    csosn = (form.get("csosn") or "").strip() or None
    cst_pis_cofins = (form.get("cst_pis_cofins") or "").strip() or None
    cst_ipi = (form.get("cst_ipi") or "").strip() or None
    raw_st = form.get("sujeito_st")
    sujeito_st = raw_st is True or str(raw_st or "").strip().lower() in ("on", "1", "true", "sim")
    cbenef = (form.get("cbenef") or "").strip() or None
    observacao_ti = (form.get("observacao_ti") or "").strip()
    fonte_normativa = (form.get("fonte_normativa") or "").strip()
    link_oficial = (form.get("link_oficial") or "").strip() or None
    data_consulta = (form.get("data_consulta") or "").strip() or None

    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        emp_d3_id = int(emp_d3["id"])
        with conn.cursor() as cur:
            if regra_id is None:
                if ordem_val is None:
                    cur.execute(
                        """
                        SELECT COALESCE(MAX(ordem), 0) + 1 AS prox
                        FROM erp.regra_operacao
                        WHERE empresa_id = %s AND produto_id = %s
                        """,
                        (emp_d3_id, produto_id),
                    )
                    ordem_val = int(cur.fetchone()["prox"])
                chave = f"regra:d3:p{produto_id}:{repo._slug(codigo_operacao)}"
                cur.execute(
                    """
                    INSERT INTO erp.regra_operacao
                        (chave, empresa_id, produto_id, ordem, codigo_operacao, nome_operacao,
                         uf_origem, uf_destino, cfop, csosn, cst_pis_cofins, cst_ipi,
                         sujeito_st, cbenef, observacao_ti, fonte_normativa, link_oficial, data_consulta,
                         origem_registro, status_validacao, justificativa_contadora)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'usuario', %s, %s)
                    RETURNING id
                    """,
                    (
                        chave, emp_d3_id, produto_id, ordem_val, codigo_operacao, nome_operacao,
                        uf_origem, uf_destino, cfop, csosn, cst_pis_cofins, cst_ipi,
                        sujeito_st, cbenef, observacao_ti, fonte_normativa, link_oficial, data_consulta,
                        status_validacao, justificativa,
                    ),
                )
                novo_id = int(cur.fetchone()["id"])
            else:
                if ordem_val is None:
                    ordem_val = 1
                cur.execute(
                    """
                    UPDATE erp.regra_operacao
                    SET produto_id = %s, ordem = %s, codigo_operacao = %s, nome_operacao = %s,
                        uf_origem = %s, uf_destino = %s, cfop = %s, csosn = %s,
                        cst_pis_cofins = %s, cst_ipi = %s, sujeito_st = %s, cbenef = %s,
                        observacao_ti = %s, fonte_normativa = %s, link_oficial = %s, data_consulta = %s,
                        status_validacao = %s, justificativa_contadora = %s
                    WHERE id = %s AND empresa_id = %s
                    """,
                    (
                        produto_id, ordem_val, codigo_operacao, nome_operacao,
                        uf_origem, uf_destino, cfop, csosn,
                        cst_pis_cofins, cst_ipi, sujeito_st, cbenef,
                        observacao_ti, fonte_normativa, link_oficial, data_consulta,
                        status_validacao, justificativa,
                        regra_id, emp_d3_id,
                    ),
                )
                if cur.rowcount == 0:
                    raise ValueError("Regra de operação não encontrada.")
                novo_id = regra_id
        conn.commit()
    return novo_id


def excluir_regra_operacao(regra_id: int) -> None:
    """Remove regra de operacao pertencente a empresa D3."""
    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        emp_d3_id = int(emp_d3["id"])
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM erp.regra_operacao WHERE id = %s AND empresa_id = %s",
                (regra_id, emp_d3_id),
            )
            if cur.rowcount == 0:
                raise ValueError("Regra de operação não encontrada.")
        conn.commit()


# -------------------------------------------------------------------------
# ESTACAO F1: PARAMETRIZACAO FISCAL DOS ESTABELECIMENTOS (1:1 SATELITE)
# -------------------------------------------------------------------------
def _lista_campo_form(form: Mapping[str, Any], chave: str) -> list[Any]:
    if hasattr(form, "getlist"):
        return list(form.getlist(chave))
    val = form.get(chave)
    if val is None:
        return []
    if isinstance(val, (list, tuple)):
        return list(val)
    return [val]


def _checklist_do_form(form: Mapping[str, Any]) -> list[dict[str, str]]:
    """Converte listas paralelas chk_item[], chk_situacao[] e chk_obs[] em lista JSON do checklist."""
    # ponytail: checklist salvo em bloco JSONB por estabelecimento; se exigir homologacao individual item a item, normalizar em tabela filha.
    itens = _lista_campo_form(form, "chk_item[]")
    situacoes = _lista_campo_form(form, "chk_situacao[]")
    obs_lista = _lista_campo_form(form, "chk_obs[]")
    resultado: list[dict[str, str]] = []
    for idx, raw_item in enumerate(itens):
        item = str(raw_item or "").strip()
        if not item:
            continue
        raw_sit = str(situacoes[idx] if idx < len(situacoes) else "pendente").strip()
        situacao = raw_sit or "pendente"
        if situacao not in SITUACOES_CHECKLIST_FISCAL:
            raise ValueError(
                "Situação do item do checklist inválida (permitido: ok, pendente ou nao_aplicavel)."
            )
        obs = str(obs_lista[idx] if idx < len(obs_lista) else "").strip()
        resultado.append({"item": item, "situacao": situacao, "obs": obs})
    return resultado


def carregar_parametrizacao_fiscal() -> dict[str, Any]:
    """Carrega estabelecimentos + satelite fiscal, ultimo enquadramento e divergencia (emp:rota_sul_d4)."""
    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        emp_d3_id = int(emp_d3["id"])
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT es.*, ef.id AS ef_id, ef.inscricao_estadual, ef.inscricao_municipal,
                       ef.crt, ef.regime_tributario, ef.cnae_fiscal, ef.vigente_de,
                       ef.responsavel_alteracao, ef.aprovador_alteracao, ef.checklist_fiscal_json,
                       ef.status_validacao AS ef_status, ef.justificativa_contadora AS ef_justificativa,
                       ef.apontamento_auditoria AS ef_apontamento
                FROM erp.estabelecimento es
                LEFT JOIN erp.estabelecimento_fiscal ef ON ef.estabelecimento_id = es.id
                WHERE es.empresa_id = %s
                ORDER BY es.tipo, es.id
                """,
                (emp_d3_id,),
            )
            estabelecimentos = []
            for row in cur.fetchall():
                item = dict(row)
                chk = item.get("checklist_fiscal_json")
                if isinstance(chk, str):
                    chk = json.loads(chk)
                item["checklist_fiscal_json"] = list(chk) if isinstance(chk, list) else []
                estabelecimentos.append(item)

            cur.execute(
                """
                SELECT enq.*, p.nome_canonico AS rt_nome
                FROM erp.enquadramento_historico enq
                LEFT JOIN erp.pessoa p ON p.id = enq.responsavel_tecnico_pessoa_id
                WHERE enq.empresa_id = %s
                ORDER BY enq.vigente_de DESC, enq.id DESC
                LIMIT 1
                """,
                (emp_d3_id,),
            )
            enquadramento = cur.fetchone()

            cur.execute(
                """
                SELECT es.*, e.chave AS empresa_chave, e.nome_curto AS empresa_nome
                FROM erp.estabelecimento es
                JOIN erp.empresa e ON e.id = es.empresa_id
                WHERE e.chave = %s
                ORDER BY es.tipo, es.id
                """,
                (EMPRESA_ROTA_SUL_D4_CHAVE,),
            )
            divergencia = cur.fetchall()

    return {
        "empresa": emp_d3,
        "estabelecimentos": estabelecimentos,
        "enquadramento": enquadramento,
        "divergencia": divergencia,
    }


def salvar_estabelecimento_fiscal(estab_id: int, form: Mapping[str, Any]) -> None:
    """Grava atributos fiscais e checklist exclusivamente em erp.estabelecimento_fiscal (sem tocar em erp.estabelecimento)."""
    # ponytail: 1 registro por estabelecimento_id (UNIQUE); se exigir historico temporal de CRT/regime por vigencia, trocar UNIQUE(estabelecimento_id) por UNIQUE(estabelecimento_id, vigente_de).
    crt_raw = (form.get("crt") or "").strip()
    if crt_raw not in CRTS_VALIDOS:
        raise ValueError("CRT inválido (permitido: 1, 2, 3, 4 ou vazio).")
    crt = crt_raw or None

    status_validacao = (form.get("status_validacao") or "pendente_revisao").strip()
    if status_validacao not in _STATUS_VALIDACAO:
        raise ValueError("Situação na quarentena inválida.")

    justificativa = (form.get("justificativa_contadora") or "").strip() or None
    _validar_homologacao(status_validacao, justificativa)

    checklist = _checklist_do_form(form)
    inscricao_estadual = (form.get("inscricao_estadual") or "").strip() or None
    inscricao_municipal = (form.get("inscricao_municipal") or "").strip() or None
    regime_tributario = (form.get("regime_tributario") or "").strip() or None
    cnae_fiscal = (form.get("cnae_fiscal") or "").strip() or None
    vigente_de = (form.get("vigente_de") or "").strip() or None
    responsavel_alteracao = (form.get("responsavel_alteracao") or "").strip() or None
    aprovador_alteracao = (form.get("aprovador_alteracao") or "").strip() or None

    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        emp_d3_id = int(emp_d3["id"])
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, chave FROM erp.estabelecimento WHERE id = %s AND empresa_id = %s",
                (estab_id, emp_d3_id),
            )
            estab = cur.fetchone()
            if not estab:
                raise ValueError("Estabelecimento não pertence à empresa do Dossiê 3.")

            chave = f"ef:{estab['chave']}"
            cur.execute(
                """
                INSERT INTO erp.estabelecimento_fiscal
                    (chave, estabelecimento_id, inscricao_estadual, inscricao_municipal, crt,
                     regime_tributario, cnae_fiscal, vigente_de, responsavel_alteracao, aprovador_alteracao,
                     checklist_fiscal_json, origem_registro, status_validacao, justificativa_contadora)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, 'usuario', %s, %s)
                ON CONFLICT (estabelecimento_id) DO UPDATE
                SET inscricao_estadual = EXCLUDED.inscricao_estadual,
                    inscricao_municipal = EXCLUDED.inscricao_municipal,
                    crt = EXCLUDED.crt,
                    regime_tributario = EXCLUDED.regime_tributario,
                    cnae_fiscal = EXCLUDED.cnae_fiscal,
                    vigente_de = EXCLUDED.vigente_de,
                    responsavel_alteracao = EXCLUDED.responsavel_alteracao,
                    aprovador_alteracao = EXCLUDED.aprovador_alteracao,
                    checklist_fiscal_json = EXCLUDED.checklist_fiscal_json,
                    status_validacao = EXCLUDED.status_validacao,
                    justificativa_contadora = EXCLUDED.justificativa_contadora
                """,
                (
                    chave, estab_id, inscricao_estadual, inscricao_municipal, crt,
                    regime_tributario, cnae_fiscal, vigente_de, responsavel_alteracao, aprovador_alteracao,
                    json.dumps(checklist, ensure_ascii=False), status_validacao, justificativa,
                ),
            )
        conn.commit()


# -------------------------------------------------------------------------
# ESTACAO F5: CALCULO DOS TRIBUTOS NA IMPORTACAO (DI + ADICOES + DARE GO)
# -------------------------------------------------------------------------
_CATEGORIAS_IMPORTACAO = ("ii", "ipi", "pis_cofins_imp", "icms")
NOTA_DESPESAS_IMPORTACAO = "IOF, Siscomex e AFRMM de cada DI entram na base do ICMS (LC 87/1996, art. 13, V, e)"
COLUNAS_DESPESAS_DI: tuple[str, ...] = ("iof_centavos", "siscomex_centavos", "afrmm_centavos")


def _ym_de_data(valor: Any) -> str | None:
    if valor is None:
        return None
    if hasattr(valor, "year") and hasattr(valor, "month"):
        return f"{valor.year:04d}-{valor.month:02d}"
    txt = str(valor).strip()
    if len(txt) >= 7 and txt[4] == "-" and txt[:4].isdigit() and txt[5:7].isdigit():
        return txt[:7]
    if len(txt) == 7 and txt[2] == "/" and txt[:2].isdigit() and txt[3:7].isdigit():
        return f"{txt[3:7]}-{txt[:2]}"
    if len(txt) == 10 and txt[2] == "/" and txt[5] == "/" and txt[6:10].isdigit():
        return f"{txt[6:10]}-{txt[3:5]}"
    return None


def _montar_aliquotas_importacao(
    parametros: Sequence[Mapping[str, Any]],
) -> tuple[dict[str, dict[str, int | None]], int | None]:
    """Indexa aliquotas globais de importacao por NCM e a aliquota de ICMS GO_IMPORTACAO."""
    por_ncm: dict[str, dict[str, int | None]] = {}
    aliq_icms_micro: int | None = None

    for par in parametros or []:
        cat = str(par.get("categoria") or "").strip().lower()
        cod = str(par.get("codigo") or "").strip()
        cod_up = cod.upper()
        raw = par.get("aliquota_micro")
        val = int(raw) if raw is not None else None

        if cat in ("ii", "ipi") and cod:
            por_ncm.setdefault(cod, {})[cat] = val
        elif cat == "pis_cofins_imp" and ":" in cod:
            pref, ncm = cod.split(":", 1)
            pref_low = pref.strip().lower()
            ncm_clean = ncm.strip()
            if pref_low in ("pis", "cofins") and ncm_clean:
                por_ncm.setdefault(ncm_clean, {})[pref_low] = val
        elif cat == "icms" and cod_up == "GO_IMPORTACAO":
            aliq_icms_micro = val

    return por_ncm, aliq_icms_micro


def _casar_guia_icms(
    di: Mapping[str, Any],
    guias: Sequence[Mapping[str, Any]],
    usadas_ids: set[Any],
) -> dict[str, Any] | None:
    """Casa uma DI com a guia DARE_GO_ICMS_IMP por doc_ref ou pelo mes de vencimento/competencia."""
    di_ref = str(di.get("doc_ref") or "").strip()
    if di_ref:
        for idx, g in enumerate(guias):
            gid = g.get("id", f"idx:{idx}")
            if gid not in usadas_ids and str(g.get("doc_ref") or "").strip() == di_ref:
                usadas_ids.add(gid)
                return dict(g)

    di_ym = _ym_de_data(di.get("data_registro"))
    if not di_ym:
        return None

    for idx, g in enumerate(guias):
        gid = g.get("id", f"idx:{idx}")
        if gid in usadas_ids:
            continue
        g_ym_venc = _ym_de_data(g.get("data_vencimento"))
        g_ym_comp = _ym_de_data(g.get("competencia"))
        if di_ym in (g_ym_venc, g_ym_comp):
            usadas_ids.add(gid)
            return dict(g)
    return None


def _montar_importacao(
    emp_d3: Mapping[str, Any],
    dis_rows: Sequence[Mapping[str, Any]],
    adicoes_rows: Sequence[Mapping[str, Any]],
    parametros: Sequence[Mapping[str, Any]],
    guias: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Monta a estrutura da Estacao F5 a partir das linhas do banco usando o motor fiscal puro."""
    adicoes_por_di: dict[Any, list[dict[str, Any]]] = {}
    for ad in adicoes_rows or []:
        adicoes_por_di.setdefault(ad.get("di_id"), []).append(dict(ad))

    aliquotas_por_ncm, aliq_icms_micro = _montar_aliquotas_importacao(parametros)
    usadas_ids: set[Any] = set()
    dis_calculadas: list[dict[str, Any]] = []

    for di in dis_rows or []:
        di_dict = dict(di)
        ads = adicoes_por_di.get(di_dict.get("id"), [])
        guia = _casar_guia_icms(di_dict, guias or [], usadas_ids)
        icms_guia_c: int | None = None
        if guia is not None:
            raw_v = guia.get("valor_total_centavos")
            if raw_v is None:
                raw_v = guia.get("valor_principal_centavos")
            if raw_v is not None:
                icms_guia_c = int(raw_v)

        # Despesas aduaneiras por DI (migracao 012): entram na base do ICMS (LC 87/1996, art. 13, V, "e").
        despesas = [int(di_dict[c]) for c in COLUNAS_DESPESAS_DI if di_dict.get(c) is not None]
        resultado = motor_fiscal.conferir_di(
            adicoes=ads,
            aliquotas_por_ncm=aliquotas_por_ncm,
            despesas_centavos=despesas,
            aliq_icms_micro=aliq_icms_micro,
            icms_guia_centavos=icms_guia_c,
        )
        dis_calculadas.append({
            "di": di_dict,
            "adicoes": ads,
            "guia_icms": guia,
            "resultado": resultado,
        })

    parametros_list = [dict(p) for p in (parametros or [])]
    parametros_pendentes = sum(
        1 for p in parametros_list if p.get("status_validacao") != "homologado_contadora"
    )
    return {
        "empresa": dict(emp_d3),
        "dis": dis_calculadas,
        "parametros": parametros_list,
        "parametros_pendentes": parametros_pendentes,
        "aliq_icms_micro": aliq_icms_micro,
        "nota_despesas": NOTA_DESPESAS_IMPORTACAO,
    }


def carregar_importacao() -> dict[str, Any]:
    """Carrega DIs, adicoes, parametros globais de importacao e guias DARE GO ICMS."""
    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT d.*, p.nome_canonico AS importador_nome, es.cnpj AS importador_cnpj
                FROM erp.di d
                LEFT JOIN erp.estabelecimento es ON es.id = d.estabelecimento_id
                LEFT JOIN erp.empresa em ON em.id = es.empresa_id
                LEFT JOIN erp.pessoa p ON p.id = em.pessoa_id
                ORDER BY d.data_registro, d.id
                """
            )
            dis_rows = cur.fetchall()

            cur.execute("SELECT * FROM erp.di_adicao ORDER BY di_id, numero_adicao, id")
            adicoes_rows = cur.fetchall()

            cur.execute(
                """
                SELECT * FROM erp.parametro_legal
                WHERE empresa_id IS NULL
                  AND categoria IN ('ii', 'ipi', 'pis_cofins_imp', 'icms')
                ORDER BY categoria, ordem, id
                """
            )
            parametros = cur.fetchall()

            cur.execute(
                """
                SELECT * FROM erp.guia
                WHERE tipo_guia = 'DARE_GO_ICMS_IMP'
                ORDER BY data_vencimento, id
                """
            )
            guias = cur.fetchall()

    return _montar_importacao(emp_d3, dis_rows, adicoes_rows, parametros, guias)


# -------------------------------------------------------------------------
# ESTACAO F6: VENDAS — SIMPLES NACIONAL (ANEXO I) E ICMS-ST (MEIA PONTE)
# -------------------------------------------------------------------------
TIPOS_GUIA_VENDAS: tuple[str, ...] = (
    "DARE_GO_ST",
    "GNRE_DF",
    "GNRE_MG",
    "GNRE_ES",
    "DARF_IPI",
)
NOTA_MEIA_PONTE = (
    "Operação de Goiânia conduzida pela Meia Ponte (Carta dos Sócios, item 1–3); "
    "a questão societária e de regime é tratada no D4."
)
ACHADO_IPI_ST_VENDAS = (
    "DARF de IPI: indevido para o optante, que não tem crédito; o IPI da revenda de importados vai para o DAS, "
    "Anexo II (V-03). ICMS-ST: retido a menor pela MVA de pneu de caminhão e, nas vendas para outras UFs, "
    "pela MVA ajustada (V-01); notas para o ES sem ST (V-02). Ver a conclusão do Doc 06."
)


def _meia_ponte_id(cur: Any) -> int:
    cur.execute("SELECT id FROM erp.empresa WHERE chave = %s", (EMPRESA_MEIA_PONTE_CHAVE,))
    row = cur.fetchone()
    if not row:
        raise RuntimeError(f"Empresa {EMPRESA_MEIA_PONTE_CHAVE} não encontrada.")
    return int(row["id"])


def _chave_competencia(comp: Any) -> tuple[int, int, str]:
    txt = str(comp or "").strip()
    if len(txt) == 7 and txt[2] == "/" and txt[:2].isdigit() and txt[3:7].isdigit():
        return (int(txt[3:7]), int(txt[:2]), txt)
    if len(txt) == 7 and txt[4] == "-" and txt[:4].isdigit() and txt[5:7].isdigit():
        return (int(txt[:4]), int(txt[5:7]), txt)
    return (9999, 99, txt)


UF_ORIGEM_MEIA_PONTE = "GO"


def _comp_mm_aaaa(data: Any) -> str:
    ym = _ym_de_data(data)
    return f"{ym[5:7]}/{ym[:4]}" if ym else ""


def _ncm(txt: Any) -> str:
    return str(txt or "").replace(".", "").strip()


def _montar_parametros_st(parametros: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Indexa os parametros de ST (icms_st_mva e icms): MVA por NCM, aliquota interna por UF e interestadual de importado."""
    mva: dict[str, int] = {}
    aliq_uf: dict[str, int] = {}
    inter: int | None = None
    for par in parametros or []:
        if str(par.get("categoria") or "").lower() not in ("icms_st_mva", "icms") or par.get("aliquota_micro") is None:
            continue
        cod = str(par.get("codigo") or "").strip().upper()
        val = int(par["aliquota_micro"])
        if cod.startswith("MVA:"):
            mva[_ncm(cod[4:])] = val
        elif cod.startswith("ALIQ_INTERNA:"):
            aliq_uf[cod.split(":", 1)[1]] = val
        elif cod == "ALIQ_INTERESTADUAL:IMPORTADO":
            inter = val
    return {"mva": mva, "aliq_uf": aliq_uf, "inter": inter}


def _montar_vendas(
    emp_d3: Mapping[str, Any],
    apuracoes_rows: Sequence[Mapping[str, Any]],
    guias_das_rows: Sequence[Mapping[str, Any]],
    guias_outras_rows: Sequence[Mapping[str, Any]],
    itens_rows: Sequence[Mapping[str, Any]] = (),
    parametros_st: Sequence[Mapping[str, Any]] = (),
    adicoes_rows: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Monta a Estacao F6 (conferencia PGDAS-D x DAS + matriz ICMS-ST/IPI) sem acesso ao banco.

    itens_rows: itens das NF-e de venda (data_emissao, uf_destino, ind_ie_destinatario, ncm_hs,
    valor_total_centavos, ipi_centavos, st_centavos). adicoes_rows: adicoes das DIs (data_registro, ncm, ipi_centavos).
    Sem itens, a pagina mostra so PGDAS x DAS e a matriz de guias (como antes).
    """
    # Importado pela propria empresa = NCM que aparece nas suas DIs (importador equiparado a industrial).
    ncms_importados = {_ncm(a.get("ncm")) for a in adicoes_rows or [] if a.get("ncm")}
    receita_imp: dict[str, int] = {}
    ipi_dest: dict[str, int] = {}
    itens_st: list[dict[str, Any]] = []
    for it in itens_rows or []:
        comp = _comp_mm_aaaa(it.get("data_emissao"))
        ncm = _ncm(it.get("ncm_hs"))
        valor = int(it.get("valor_total_centavos") or 0)
        if ncm in ncms_importados:
            receita_imp[comp] = receita_imp.get(comp, 0) + valor
        ipi_dest[comp] = ipi_dest.get(comp, 0) + int(it.get("ipi_centavos") or 0)
        itens_st.append({
            "competencia": comp,
            "uf_destino": str(it.get("uf_destino") or "").strip().upper(),
            "contribuinte": it.get("ind_ie_destinatario") == 1,
            "tipo_produto": ncm,
            "valor_centavos": valor,
            "ipi_centavos": int(it.get("ipi_centavos") or 0),
            "st_centavos": int(it.get("st_centavos") or 0),
        })
    das_por_comp: dict[str, int] = {}
    for g in guias_das_rows or []:
        comp = str(g.get("competencia") or "").strip()
        if not comp:
            continue
        raw_v = g.get("valor_total_centavos")
        if raw_v is None:
            raw_v = g.get("valor_principal_centavos")
        if raw_v is not None:
            das_por_comp[comp] = das_por_comp.get(comp, 0) + int(raw_v)

    apuracoes_ord = sorted(
        (dict(r) for r in (apuracoes_rows or [])),
        key=lambda r: _chave_competencia(r.get("competencia")),
    )
    entradas_das: list[dict[str, Any]] = []
    for ap in apuracoes_ord:
        comp = str(ap.get("competencia") or "").strip()
        entradas_das.append({
            "competencia": comp,
            "receita_centavos": int(ap.get("receita_bruta_centavos") or 0),
            "rbt12_centavos": int(ap.get("rbt12_centavos") or 0),
            "das_declarado_centavos": (
                int(ap["tributo_apurado_centavos"])
                if ap.get("tributo_apurado_centavos") is not None
                else None
            ),
            "das_guia_centavos": das_por_comp.get(comp),
            "doc_ref": ap.get("doc_ref") or "",
        })
        if itens_st:
            entradas_das[-1]["receita_importados_centavos"] = receita_imp.get(comp, 0)

    competencias = motor_fiscal.conferir_das(entradas_das)
    com_decl = [c for c in competencias if c["das_declarado_centavos"] is not None]
    com_guia = [c for c in competencias if c["das_guia_centavos"] is not None]
    totais_simples = {
        "receita_centavos": sum(c["receita_centavos"] for c in competencias),
        "das_recalculado_centavos": sum(c["das_recalculado_centavos"] for c in competencias),
        "das_declarado_centavos": sum(int(c["das_declarado_centavos"]) for c in com_decl) if com_decl else None,
        "dif_declarado": sum(int(c["dif_declarado"]) for c in com_decl) if com_decl else None,
        "das_guia_centavos": sum(int(c["das_guia_centavos"]) for c in com_guia) if com_guia else None,
        "dif_guia": sum(int(c["dif_guia"]) for c in com_guia) if com_guia else None,
    }

    agreg: dict[tuple[str, str], dict[str, int]] = {}
    comps_set: set[str] = {c["competencia"] for c in competencias if c["competencia"]}
    for g in guias_outras_rows or []:
        tipo = str(g.get("tipo_guia") or "").strip()
        comp = str(g.get("competencia") or "").strip()
        if tipo not in TIPOS_GUIA_VENDAS or not comp:
            continue
        comps_set.add(comp)
        qtd = int(g.get("qtd") if g.get("qtd") is not None else 1)
        val = int(g.get("valor_total_centavos") or 0)
        slot = agreg.setdefault((tipo, comp), {"qtd": 0, "valor_total_centavos": 0})
        slot["qtd"] += qtd
        slot["valor_total_centavos"] += val

    comps_matriz = sorted(comps_set, key=_chave_competencia)
    linhas_matriz: list[dict[str, Any]] = []
    totais_por_comp: dict[str, dict[str, int]] = {
        comp: {"qtd": 0, "valor_total_centavos": 0} for comp in comps_matriz
    }
    total_geral_qtd = 0
    total_geral_centavos = 0

    for tipo in TIPOS_GUIA_VENDAS:
        celulas: dict[str, dict[str, int] | None] = {}
        row_qtd = 0
        row_val = 0
        for comp in comps_matriz:
            slot = agreg.get((tipo, comp))
            if slot and slot["qtd"] > 0:
                celulas[comp] = {"qtd": slot["qtd"], "valor_total_centavos": slot["valor_total_centavos"]}
                row_qtd += slot["qtd"]
                row_val += slot["valor_total_centavos"]
                totais_por_comp[comp]["qtd"] += slot["qtd"]
                totais_por_comp[comp]["valor_total_centavos"] += slot["valor_total_centavos"]
            else:
                celulas[comp] = None
        total_geral_qtd += row_qtd
        total_geral_centavos += row_val
        linhas_matriz.append({
            "tipo_guia": tipo,
            "celulas": celulas,
            "total_qtd": row_qtd,
            "total_centavos": row_val,
        })

    st = ipi = das_segregado = None
    if itens_st:
        par = _montar_parametros_st(parametros_st)
        if par["mva"] and par["inter"] is not None:
            st = motor_fiscal.conferir_st_vendas(itens_st, par["mva"], par["aliq_uf"], par["inter"], UF_ORIGEM_MEIA_PONTE)
        else:
            st = {"linhas": [], "totais": None, "ausentes": ["parâmetros icms_st (MVA e alíquota interestadual)"]}
        ipi_di: dict[str, int] = {}
        for a in adicoes_rows or []:
            c = _comp_mm_aaaa(a.get("data_registro"))
            ipi_di[c] = ipi_di.get(c, 0) + int(a.get("ipi_centavos") or 0)
        darf = {comp: slot["valor_total_centavos"] for (tipo, comp), slot in agreg.items() if tipo == "DARF_IPI"}
        comps_ipi = sorted(set(ipi_dest) | set(ipi_di) | set(darf), key=_chave_competencia)
        ipi = motor_fiscal.conferir_ipi_vendas([
            {"competencia": c, "ipi_destacado_centavos": ipi_dest.get(c, 0),
             "ipi_di_centavos": ipi_di.get(c, 0), "darf_centavos": darf.get(c, 0)} for c in comps_ipi])
        das_segregado = {
            "das_segregado_centavos": sum(int(c.get("das_segregado_centavos") or 0) for c in competencias),
            "dif_segregado": sum(int(c.get("dif_segregado") or 0) for c in competencias if c.get("dif_segregado") is not None),
        }

    return {
        "empresa": dict(emp_d3),
        "competencias": competencias,
        "totais_simples": totais_simples,
        "matriz_guias": {
            "competencias": comps_matriz,
            "linhas": linhas_matriz,
            "totais_por_comp": totais_por_comp,
            "total_geral_qtd": total_geral_qtd,
            "total_geral_centavos": total_geral_centavos,
        },
        "nota_meia_ponte": NOTA_MEIA_PONTE,
        "achado_ipi_st": ACHADO_IPI_ST_VENDAS,
        "st": st,
        "ipi": ipi,
        "das_segregado": das_segregado,
        # Itens das NF-e de venda para a aba ICMS_ST da planilha (fórmulas item a item, mesma regra do motor).
        "itens_st": itens_st,
        "uf_origem_st": UF_ORIGEM_MEIA_PONTE,
    }


def carregar_vendas() -> dict[str, Any]:
    """Carrega apuracoes PGDAS-D, guias DAS e guias ST/IPI da Meia Ponte para a Estacao F6."""
    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        with conn.cursor() as cur:
            meia_ponte_id = _meia_ponte_id(cur)

            cur.execute(
                """
                SELECT id, chave, competencia, receita_bruta_centavos, rbt12_centavos,
                       tributo_apurado_centavos, doc_ref
                FROM erp.apuracao
                WHERE empresa_id = %s AND tipo_apuracao = 'PGDAS_D'
                ORDER BY id
                """,
                (meia_ponte_id,),
            )
            apuracoes_rows = cur.fetchall()

            cur.execute(
                """
                SELECT g.id, g.chave, g.tipo_guia, g.competencia, g.data_vencimento,
                       g.valor_principal_centavos, g.valor_total_centavos, g.uf, g.doc_ref
                FROM erp.guia g
                JOIN erp.estabelecimento es ON es.id = g.estabelecimento_id
                WHERE es.empresa_id = %s AND g.tipo_guia = 'DAS'
                ORDER BY g.data_vencimento, g.id
                """,
                (meia_ponte_id,),
            )
            guias_das_rows = cur.fetchall()

            cur.execute(
                """
                SELECT g.tipo_guia, g.competencia,
                       COUNT(*) AS qtd,
                       COALESCE(SUM(g.valor_total_centavos), 0) AS valor_total_centavos
                FROM erp.guia g
                JOIN erp.estabelecimento es ON es.id = g.estabelecimento_id
                WHERE es.empresa_id = %s
                  AND g.tipo_guia IN ('DARE_GO_ST', 'GNRE_DF', 'GNRE_MG', 'GNRE_ES', 'DARF_IPI')
                GROUP BY g.tipo_guia, g.competencia
                ORDER BY g.tipo_guia, g.competencia
                """,
                (meia_ponte_id,),
            )
            guias_outras_rows = cur.fetchall()

            # Itens das NF-e de venda emitidas pela Meia Ponte, com IPI e ICMS-ST destacados por item.
            cur.execute(
                """
                SELECT d.data_emissao, d.uf_destino, d.ind_ie_destinatario, i.ncm_hs, i.valor_total_centavos,
                       COALESCE(SUM(t.valor_centavos) FILTER (WHERE t.tributo = 'IPI'), 0) AS ipi_centavos,
                       COALESCE(SUM(t.valor_centavos) FILTER (WHERE t.tributo = 'ICMS_ST'), 0) AS st_centavos
                FROM erp.documento_fiscal d
                JOIN erp.estabelecimento es ON es.id = d.estabelecimento_id
                JOIN erp.documento_fiscal_item i ON i.documento_fiscal_id = d.id
                LEFT JOIN erp.item_tributo t ON t.item_id = i.id
                WHERE es.empresa_id = %s AND d.tipo_documento = 'NFe'
                GROUP BY d.id, i.id
                ORDER BY d.data_emissao, d.id, i.n_item
                """,
                (meia_ponte_id,),
            )
            itens_rows = cur.fetchall()

            cur.execute(
                "SELECT * FROM erp.parametro_legal WHERE empresa_id IS NULL AND categoria IN ('icms_st_mva', 'icms') ORDER BY ordem, id"
            )
            parametros_st = cur.fetchall()

            cur.execute(
                """
                SELECT d.data_registro, a.ncm, a.ipi_centavos
                FROM erp.di_adicao a
                JOIN erp.di d ON d.id = a.di_id
                JOIN erp.estabelecimento es ON es.id = d.estabelecimento_id
                WHERE es.empresa_id = %s
                """,
                (meia_ponte_id,),
            )
            adicoes_rows = cur.fetchall()

    return _montar_vendas(emp_d3, apuracoes_rows, guias_das_rows, guias_outras_rows,
                          itens_rows, parametros_st, adicoes_rows)


PRODUTO_SIMULACAO = "PN-9018"


def carregar_simulacao_produto(codigo: str = PRODUTO_SIMULACAO) -> dict[str, Any]:
    """Dados de uma unidade para a aba Simulacao_Produto da planilha (modelo do professor, aba "Produto A").

    Entrada: o item na NF-e de entrada da primeira DI de 2026 (o total do item é o valor aduaneiro).
    Venda: a primeira NF-e de venda em GO a contribuinte (CFOP 5.403) depois do registro dessa DI.
    """
    with conectar_pg() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT d.numero_di, d.data_registro, i.quantidade_micro, i.valor_total_centavos,
                   (SELECT SUM(a.valor_aduaneiro_centavos) FROM erp.di_adicao a WHERE a.di_id = d.id) AS va_di_centavos,
                   COALESCE(d.iof_centavos, 0) + COALESCE(d.siscomex_centavos, 0) + COALESCE(d.afrmm_centavos, 0)
                       AS despesas_di_centavos
            FROM erp.di d
            JOIN erp.documento_fiscal df ON df.numero = d.numero_di AND df.tipo_documento = 'NFe_entrada_importacao'
            JOIN erp.documento_fiscal_item i ON i.documento_fiscal_id = df.id AND i.codigo_item_documento = %s
            ORDER BY d.data_registro, d.id
            LIMIT 1
            """,
            (codigo,),
        )
        entrada = cur.fetchone()
        if not entrada:
            return {}
        cur.execute(
            """
            SELECT d.numero, d.data_emissao, i.quantidade_micro, i.valor_total_centavos,
                   COALESCE(SUM(t.valor_centavos) FILTER (WHERE t.tributo = 'IPI'), 0) AS ipi_centavos,
                   COALESCE(SUM(t.valor_centavos) FILTER (WHERE t.tributo = 'ICMS_ST'), 0) AS st_centavos
            FROM erp.documento_fiscal d
            JOIN erp.documento_fiscal_item i ON i.documento_fiscal_id = d.id
            LEFT JOIN erp.item_tributo t ON t.item_id = i.id
            WHERE d.tipo_documento = 'NFe' AND i.codigo_item_documento = %s AND i.cfop = '5.403'
              AND d.uf_destino = 'GO' AND d.ind_ie_destinatario = 1 AND d.data_emissao >= %s
            GROUP BY d.id, i.id
            ORDER BY d.data_emissao, d.id
            LIMIT 1
            """,
            (codigo, entrada["data_registro"]),
        )
        venda = cur.fetchone()
    return {"codigo": codigo, "entrada": dict(entrada), "venda": dict(venda) if venda else None}


# -------------------------------------------------------------------------
# ESTACAO F2: FLUXO DO SETOR FISCAL (7 ETAPAS) E INVENTARIO DE OBRIGACOES
# -------------------------------------------------------------------------
def _montar_obrigacoes_fiscais(
    emp_d3: Mapping[str, Any],
    obrigacoes_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Monta etapas com contagem e SVG vetorial do fluxo fiscal sem acesso ao banco."""
    obrigacoes = [dict(r) for r in (obrigacoes_rows or [])]
    contagem: dict[int, int] = {int(e["etapa"]): 0 for e in fluxo_fiscal.ETAPAS_FLUXO_FISCAL}
    for ob in obrigacoes:
        et = ob.get("etapa_fluxo")
        if et is not None and int(et) in contagem:
            contagem[int(et)] += 1

    etapas = [
        {**e, "qtd": contagem[int(e["etapa"])]}
        for e in fluxo_fiscal.ETAPAS_FLUXO_FISCAL
    ]
    svg = fluxo_fiscal.fluxo_fiscal_svg(etapas)
    return {
        "empresa": dict(emp_d3),
        "obrigacoes": obrigacoes,
        "etapas": etapas,
        "contagem_por_etapa": contagem,
        "svg": svg,
    }


def carregar_obrigacoes_fiscais() -> dict[str, Any]:
    """Carrega obrigacoes fiscais da empresa D3, contagem por etapa e diagrama SVG."""
    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        emp_d3_id = int(emp_d3["id"])
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT * FROM erp.obrigacao_fiscal
                WHERE empresa_id = %s
                ORDER BY etapa_fluxo, ordem, id
                """,
                (emp_d3_id,),
            )
            rows = cur.fetchall()
    return _montar_obrigacoes_fiscais(emp_d3, rows)


def _validar_obrigacao_fiscal(form: Mapping[str, Any]) -> dict[str, Any]:
    codigo = (form.get("codigo") or "").strip().upper()
    if not codigo:
        raise ValueError("Informe o código da obrigação fiscal.")

    nome = (form.get("nome") or "").strip()
    if not nome:
        raise ValueError("Informe o nome da obrigação fiscal.")

    orgao = (form.get("orgao") or "").strip()
    if not orgao:
        raise ValueError("Informe o órgão da obrigação fiscal.")

    esfera = (form.get("esfera") or "").strip()
    if esfera not in ESFERAS_FISCAIS:
        raise ValueError(
            "Esfera inválida (permitido: federal, estadual, municipal ou aduaneira)."
        )

    periodicidade = (form.get("periodicidade") or "").strip()
    if periodicidade not in PERIODICIDADES_FISCAIS:
        raise ValueError(
            "Periodicidade inválida (permitido: por_operacao, mensal, anual ou eventual)."
        )

    raia_fluxo = (form.get("raia_fluxo") or "fiscal").strip()
    if raia_fluxo not in RAIAS_FISCAIS:
        raise ValueError(
            "Raia do fluxo inválida (permitido: operacao, fiscal ou fisco)."
        )

    etapa_raw = str(form.get("etapa_fluxo") if form.get("etapa_fluxo") is not None else "").strip()
    try:
        etapa_fluxo = int(etapa_raw)
    except ValueError as exc:
        raise ValueError("Etapa do fluxo inválida (informe um número de 1 a 7).") from exc
    if not (1 <= etapa_fluxo <= 7):
        raise ValueError("Etapa do fluxo inválida (informe um número de 1 a 7).")

    ordem_raw = (form.get("ordem") or "").strip()
    ordem_val: int | None = None
    if ordem_raw:
        ordem_val = repo.parse_int_br(ordem_raw, 0)
        if ordem_val < 1:
            raise ValueError("A ordem da obrigação deve ser maior ou igual a 1.")

    status_validacao = (form.get("status_validacao") or "pendente_revisao").strip()
    if status_validacao not in _STATUS_VALIDACAO:
        raise ValueError("Situação na quarentena inválida.")

    justificativa = (form.get("justificativa_contadora") or "").strip() or None
    _validar_homologacao(status_validacao, justificativa)

    raw_aplica = form.get("aplica_rota_sul")
    aplica_rota_sul = raw_aplica is True or str(raw_aplica or "").strip().lower() in (
        "on",
        "1",
        "true",
        "sim",
    )

    return {
        "ordem": ordem_val,
        "codigo": codigo,
        "nome": nome,
        "orgao": orgao,
        "esfera": esfera,
        "periodicidade": periodicidade,
        "prazo_texto": (form.get("prazo_texto") or "").strip(),
        "condicao_obrigatoriedade": (form.get("condicao_obrigatoriedade") or "").strip(),
        "aplica_rota_sul": aplica_rota_sul,
        "justificativa_aplicabilidade": (form.get("justificativa_aplicabilidade") or "").strip(),
        "raia_fluxo": raia_fluxo,
        "etapa_fluxo": etapa_fluxo,
        "fonte_normativa": (form.get("fonte_normativa") or "").strip(),
        "link_oficial": (form.get("link_oficial") or "").strip() or None,
        "data_consulta": (form.get("data_consulta") or "").strip() or None,
        "status_validacao": status_validacao,
        "justificativa_contadora": justificativa,
    }


def incluir_obrigacao_fiscal(form: Mapping[str, Any]) -> int:
    """Inclui nova obrigacao fiscal (origem_registro='usuario') para a empresa D3."""
    d = _validar_obrigacao_fiscal(form)
    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        emp_d3_id = int(emp_d3["id"])
        with conn.cursor() as cur:
            ordem_val = d["ordem"]
            if ordem_val is None:
                cur.execute(
                    """
                    SELECT COALESCE(MAX(ordem), 0) + 1 AS prox
                    FROM erp.obrigacao_fiscal
                    WHERE empresa_id = %s AND etapa_fluxo = %s
                    """,
                    (emp_d3_id, d["etapa_fluxo"]),
                )
                ordem_val = int(cur.fetchone()["prox"])
            chave = f"obr:d3:{repo._slug(d['codigo'])}"
            cur.execute(
                """
                INSERT INTO erp.obrigacao_fiscal
                    (chave, empresa_id, ordem, codigo, nome, orgao, esfera, periodicidade,
                     prazo_texto, condicao_obrigatoriedade, aplica_rota_sul,
                     justificativa_aplicabilidade, raia_fluxo, etapa_fluxo,
                     fonte_normativa, link_oficial, data_consulta,
                     origem_registro, status_validacao, justificativa_contadora)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'usuario', %s, %s)
                RETURNING id
                """,
                (
                    chave, emp_d3_id, ordem_val, d["codigo"], d["nome"], d["orgao"],
                    d["esfera"], d["periodicidade"], d["prazo_texto"],
                    d["condicao_obrigatoriedade"], d["aplica_rota_sul"],
                    d["justificativa_aplicabilidade"], d["raia_fluxo"], d["etapa_fluxo"],
                    d["fonte_normativa"], d["link_oficial"], d["data_consulta"],
                    d["status_validacao"], d["justificativa_contadora"],
                ),
            )
            novo_id = int(cur.fetchone()["id"])
        conn.commit()
    return novo_id


def salvar_obrigacao_fiscal(ob_id: int, form: Mapping[str, Any]) -> None:
    """Atualiza obrigacao fiscal da empresa D3 sem alterar origem_registro, chave ou empresa_id."""
    d = _validar_obrigacao_fiscal(form)
    ordem_val = d["ordem"] if d["ordem"] is not None else 1
    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        emp_d3_id = int(emp_d3["id"])
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE erp.obrigacao_fiscal
                SET ordem = %s, codigo = %s, nome = %s, orgao = %s, esfera = %s,
                    periodicidade = %s, prazo_texto = %s, condicao_obrigatoriedade = %s,
                    aplica_rota_sul = %s, justificativa_aplicabilidade = %s,
                    raia_fluxo = %s, etapa_fluxo = %s, fonte_normativa = %s,
                    link_oficial = %s, data_consulta = %s,
                    status_validacao = %s, justificativa_contadora = %s
                WHERE id = %s AND empresa_id = %s
                """,
                (
                    ordem_val, d["codigo"], d["nome"], d["orgao"], d["esfera"],
                    d["periodicidade"], d["prazo_texto"], d["condicao_obrigatoriedade"],
                    d["aplica_rota_sul"], d["justificativa_aplicabilidade"],
                    d["raia_fluxo"], d["etapa_fluxo"], d["fonte_normativa"],
                    d["link_oficial"], d["data_consulta"],
                    d["status_validacao"], d["justificativa_contadora"],
                    ob_id, emp_d3_id,
                ),
            )
            if cur.rowcount == 0:
                raise ValueError("Obrigação fiscal não encontrada.")
        conn.commit()


def excluir_obrigacao_fiscal(ob_id: int) -> None:
    """Remove obrigacao fiscal pertencente a empresa D3."""
    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        emp_d3_id = int(emp_d3["id"])
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM erp.obrigacao_fiscal WHERE id = %s AND empresa_id = %s",
                (ob_id, emp_d3_id),
            )
            if cur.rowcount == 0:
                raise ValueError("Obrigação fiscal não encontrada.")
        conn.commit()


# -------------------------------------------------------------------------
# ESTACAO F4: NF-E DE ENTRADA DE IMPORTACAO (MEIA PONTE — LEITURA + ANOTACOES)
# -------------------------------------------------------------------------
CFOP_NAO_EXTRAIDO = "não extraído — ver PDF"
CAMPOS_ANOTACAO_NFE: tuple[str, ...] = (
    "cabecalho",
    "natureza",
    "cfop",
    "itens",
    "tributos",
    "totais",
    "informacoes_complementares",
)
_ALIAS_CAMPO_ANOTACAO: dict[str, str] = {
    "cabecalho": "cabecalho",
    "cabeçalho": "cabecalho",
    "natureza": "natureza",
    "cfop": "cfop",
    "itens": "itens",
    "tributos": "tributos",
    "totais": "totais",
    "informacoes_complementares": "informacoes_complementares",
    "informações complementares": "informacoes_complementares",
}
SITUACOES_FECHAMENTO: tuple[str, ...] = ("pendente", "em_andamento", "concluida", "com_divergencia")
COMPETENCIA_FECHAMENTO_PADRAO = "02/2026"


def _formatar_quantidade_micro(qtd_micro: int | None) -> str:
    if qtd_micro is None:
        return "—"
    val = int(qtd_micro)
    if val % 1_000_000 == 0:
        return texto.num_br(val // 1_000_000, 0)
    return texto.num_br(val / 1_000_000.0, 2)


def _montar_nfes_importacao(
    emp_d3: Mapping[str, Any],
    docs_rows: Sequence[Mapping[str, Any]],
    itens_rows: Sequence[Mapping[str, Any]],
    tributos_rows: Sequence[Mapping[str, Any]],
    anotacoes_rows: Sequence[Mapping[str, Any]],
    doc_id: int | None = None,
) -> dict[str, Any]:
    """Monta o contexto da Estacao F4 sem acesso ao banco (agrupa tributos por item e trata CFOP vazio)."""
    # ponytail: split('#', 1) no repo_d3 identifica o campo comentado em auditoria.anotacao.alvo_chave.
    documentos = [dict(d) for d in (docs_rows or [])]
    documento: dict[str, Any] | None = None
    if documentos:
        if doc_id is not None:
            for d in documentos:
                if d.get("id") is not None and int(d["id"]) == int(doc_id):
                    documento = d
                    break
        if documento is None:
            documento = documentos[0]

    tributos_por_item: dict[Any, list[dict[str, Any]]] = {}
    for tr in tributos_rows or []:
        tributos_por_item.setdefault(tr.get("item_id"), []).append(dict(tr))

    itens: list[dict[str, Any]] = []
    for raw_it in itens_rows or []:
        it = dict(raw_it)
        cfop_txt = str(it.get("cfop") or "").strip()
        it["cfop_ausente"] = not bool(cfop_txt)
        it["cfop_exibicao"] = cfop_txt if cfop_txt else CFOP_NAO_EXTRAIDO
        it["qtd_exibicao"] = _formatar_quantidade_micro(it.get("quantidade_micro"))
        it["tributos"] = tributos_por_item.get(it.get("id"), [])
        itens.append(it)

    anotacoes: list[dict[str, Any]] = []
    for raw_an in anotacoes_rows or []:
        an = dict(raw_an)
        alvo = str(an.get("alvo_chave") or "")
        campo = alvo.split("#", 1)[1].strip() if "#" in alvo else "cabecalho"
        an["campo"] = campo or "cabecalho"
        anotacoes.append(an)

    return {
        "empresa": dict(emp_d3),
        "documentos": documentos,
        "documento": documento,
        "itens": itens,
        "tributos_por_item": tributos_por_item,
        "tributos_documento": tributos_por_item.get(None, []),
        "anotacoes": anotacoes,
        "tem_cfop_ausente": any(i["cfop_ausente"] for i in itens),
        "nota_meia_ponte": NOTA_MEIA_PONTE,
    }


def carregar_nfes_importacao(doc_id: int | None = None) -> dict[str, Any]:
    """Carrega as 4 NF-e de entrada de importacao (Meia Ponte), itens, tributos e anotacoes D3."""
    # ponytail: query unica WHERE tipo_documento = 'NFe_entrada_importacao' (4 linhas); se o D4 precisar de navegador completo das 551 notas, implementar na tela do D4.
    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        with conn.cursor() as cur:
            meia_ponte_id = _meia_ponte_id(cur)
            cur.execute(
                """
                SELECT df.*, es.cnpj AS estab_cnpj,
                       pe.nome_canonico AS emitente,
                       pd.nome_canonico AS destinatario
                FROM erp.documento_fiscal df
                JOIN erp.estabelecimento es ON es.id = df.estabelecimento_id
                LEFT JOIN erp.pessoa pe ON pe.id = df.emitente_pessoa_id
                LEFT JOIN erp.pessoa pd ON pd.id = df.destinatario_pessoa_id
                WHERE es.empresa_id = %s
                  AND df.tipo_documento = 'NFe_entrada_importacao'
                ORDER BY df.data_emissao, df.id
                """,
                (meia_ponte_id,),
            )
            docs_rows = cur.fetchall()

            sel: Mapping[str, Any] | None = None
            if docs_rows:
                if doc_id is not None:
                    for d in docs_rows:
                        if int(d["id"]) == int(doc_id):
                            sel = d
                            break
                if sel is None:
                    sel = docs_rows[0]

            itens_rows: list[Any] = []
            tributos_rows: list[Any] = []
            anotacoes_rows: list[Any] = []
            if sel is not None:
                sel_id = int(sel["id"])
                cur.execute(
                    """
                    SELECT * FROM erp.documento_fiscal_item
                    WHERE documento_fiscal_id = %s
                    ORDER BY n_item, id
                    """,
                    (sel_id,),
                )
                itens_rows = cur.fetchall()

                cur.execute(
                    """
                    SELECT * FROM erp.item_tributo
                    WHERE documento_fiscal_id = %s
                    ORDER BY item_id NULLS LAST, id
                    """,
                    (sel_id,),
                )
                tributos_rows = cur.fetchall()

                cur.execute(
                    """
                    SELECT * FROM auditoria.anotacao
                    WHERE alvo_tabela = 'documento_fiscal'
                      AND dossie = 'D3'
                      AND alvo_chave LIKE %s
                    ORDER BY id
                    """,
                    (f"{sel['chave']}%",),
                )
                anotacoes_rows = cur.fetchall()

    return _montar_nfes_importacao(emp_d3, docs_rows, itens_rows, tributos_rows, anotacoes_rows, doc_id=doc_id)


def salvar_anotacao_documento(doc_id: int, campo: str, autor: str, conteudo: str) -> int:
    """Registra comentario tecnico campo a campo para uma NF-e de importacao em auditoria.anotacao (D3)."""
    # ponytail: auditoria.anotacao nao tem status_validacao proprio; homologacao formal do P5 ocorre na secao narrativa do Doc 04.
    if int(doc_id) <= 0:
        raise ValueError("Documento fiscal inválido.")
    campo_norm = _ALIAS_CAMPO_ANOTACAO.get((campo or "").strip().lower())
    if not campo_norm:
        raise ValueError("Campo comentado inválido para leitura da NF-e.")
    autor_clean = (autor or "").strip()
    if not autor_clean:
        raise ValueError("Informe o autor da anotação.")
    conteudo_clean = (conteudo or "").strip()
    if not conteudo_clean:
        raise ValueError("Informe o conteúdo da anotação técnica.")

    with conectar_pg() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT chave FROM erp.documento_fiscal
                WHERE id = %s AND tipo_documento = 'NFe_entrada_importacao'
                """,
                (int(doc_id),),
            )
            doc = cur.fetchone()
            if not doc:
                raise ValueError("NF-e de entrada de importação não encontrada.")

            chave = f"anot:d3:{uuid.uuid4().hex[:12]}"
            alvo_chave = f"{doc['chave']}#{campo_norm}"
            cur.execute(
                """
                INSERT INTO auditoria.anotacao (chave, alvo_tabela, alvo_chave, autor, dossie, conteudo)
                VALUES (%s, 'documento_fiscal', %s, %s, 'D3', %s)
                RETURNING id
                """,
                (chave, alvo_chave, autor_clean, conteudo_clean),
            )
            anot_id = int(cur.fetchone()["id"])
        conn.commit()
    return anot_id


def excluir_anotacao_documento(anot_id: int) -> None:
    """Remove anotacao de documento fiscal pertencente exclusivamente ao Dossie 3."""
    if int(anot_id) <= 0:
        raise ValueError("Identificador de anotação inválido.")
    with conectar_pg() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                DELETE FROM auditoria.anotacao
                WHERE id = %s AND alvo_tabela = 'documento_fiscal' AND dossie = 'D3'
                """,
                (int(anot_id),),
            )
            if cur.rowcount == 0:
                raise ValueError("Anotação não encontrada no Dossiê 3.")
        conn.commit()


# -------------------------------------------------------------------------
# ESTACAO F7: FECHAMENTO FISCAL DA COMPETENCIA (PILARES MEIA PONTE + 7 PASSOS)
# -------------------------------------------------------------------------
def _normalizar_comp_mm_yyyy(comp: Any) -> str:
    txt = str(comp or "").strip()
    if len(txt) == 7 and txt[4] == "-" and txt[:4].isdigit() and txt[5:7].isdigit():
        return f"{txt[5:7]}/{txt[:4]}"
    return txt


def _conciliar_fechamento(
    comp_mm_aaaa: str,
    importacao: Mapping[str, Any] | None,
    vendas: Mapping[str, Any] | None,
) -> list[dict[str, Any]]:
    """Concilia, por tributo e na competencia, o devido pelo motor (F5/F6) com o declarado e o pago.

    Usa os resultados ja calculados de carregar_importacao e carregar_vendas; nao recalcula nada.
    """
    linhas: list[dict[str, Any]] = []

    def _linha(tributo: str, fonte: str, devido: int | None, declarado: int | None, pago: int | None) -> None:
        linhas.append({
            "tributo": tributo, "fonte": fonte, "devido_centavos": devido,
            "declarado_centavos": declarado, "pago_centavos": pago,
            "dif_devido_pago_centavos": (devido - pago) if devido is not None and pago is not None else None,
        })

    dis_mes = [d for d in (importacao or {}).get("dis") or []
               if _comp_mm_aaaa((d.get("di") or {}).get("data_registro")) == comp_mm_aaaa]
    if dis_mes:
        dev_fed = 0
        dec_fed = 0
        for d in dis_mes:
            tot = (d.get("resultado") or {}).get("totais") or {}
            rec = tot.get("recalculado") or {}
            dec = tot.get("declarado") or {}
            vals = [rec.get(t) for t in ("ii", "ipi", "pis", "cofins")]
            dev_fed = None if dev_fed is None or any(v is None for v in vals) else dev_fed + sum(vals)
            dec_fed += sum(int(dec.get(t) or 0) for t in ("ii", "ipi", "pis", "cofins"))
        # Tributos federais da DI sao debitados no registro: o declarado na DI e o pago.
        _linha("II, IPI, PIS e Cofins na importação", "Doc 05 · recálculo por DI", dev_fed, dec_fed, dec_fed)
        icms = [(d.get("resultado") or {}).get("icms") or {} for d in dis_mes]
        dev_icms = None if any(i.get("icms_centavos") is None for i in icms) else sum(int(i["icms_centavos"]) for i in icms)
        pagos = [i.get("guia_centavos") for i in icms if i.get("guia_centavos") is not None]
        _linha("ICMS-importação (DARE-GO)", "Doc 05 · recálculo por DI", dev_icms, None, sum(pagos) if pagos else None)

    vendas = vendas or {}
    comp_das = next((c for c in vendas.get("competencias") or [] if c.get("competencia") == comp_mm_aaaa), None)
    if comp_das:
        seg = comp_das.get("das_segregado_centavos")
        dev = seg if seg is not None else comp_das.get("das_recalculado_centavos")
        fonte = "Doc 06 · DAS com o Anexo II" if seg is not None else "Doc 06 · DAS pelo Anexo I"
        _linha("DAS (Simples Nacional)", fonte, dev, comp_das.get("das_declarado_centavos"), comp_das.get("das_guia_centavos"))

    mat = vendas.get("matriz_guias") or {}
    pago_st = 0
    tem_guia_st = False
    darf_ipi = None
    for ln in mat.get("linhas") or []:
        cel = (ln.get("celulas") or {}).get(comp_mm_aaaa)
        if not cel:
            continue
        if ln.get("tipo_guia") == "DARF_IPI":
            darf_ipi = int(cel["valor_total_centavos"])
        else:
            pago_st += int(cel["valor_total_centavos"])
            tem_guia_st = True
    st = vendas.get("st")
    if st and st.get("totais") is not None:
        lst = [l for l in st.get("linhas") or [] if l.get("competencia") == comp_mm_aaaa]
        _linha("ICMS-ST (DARE-GO e GNRE)", "Doc 06 · ST item a item",
               sum(l["devido_centavos"] for l in lst), sum(l["destacado_centavos"] for l in lst),
               pago_st if tem_guia_st else None)
    elif tem_guia_st:
        _linha("ICMS-ST (DARE-GO e GNRE)", "Guias pagas (sem NF-e para recalcular)", None, None, pago_st)
    if darf_ipi is not None:
        # Optante: IPI da revenda esta no DAS; nada e devido por DARF (LC 123/2006, art. 13).
        _linha("IPI por DARF (fora do DAS)", "Doc 06 · IPI do optante", 0, None, darf_ipi)
    return linhas


def _montar_fechamento_fiscal(
    emp_d3: Mapping[str, Any],
    competencia: str,
    competencias_disponiveis: Sequence[str],
    etapas_rows: Sequence[Mapping[str, Any]],
    apuracoes_rows: Sequence[Mapping[str, Any]],
    guias_rows: Sequence[Mapping[str, Any]],
    importacao: Mapping[str, Any] | None = None,
    vendas: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Monta pilares fiscais da Meia Ponte, a conciliacao por tributo e as 7 etapas do fechamento sem acesso ao banco."""
    # ponytail: conciliacao simples por competencia da Meia Ponte; quando houver lancamentos contabeis na mesma empresa (D4), incluir leitura contabil no pilar contabilidade.
    target_ym = _ym_de_data(competencia)

    fat_vals: list[int] = []
    das_decl_vals: list[int] = []
    for ap in apuracoes_rows or []:
        ap_ym = _ym_de_data(ap.get("competencia"))
        if target_ym and ap_ym and ap_ym != target_ym:
            continue
        if ap.get("receita_bruta_centavos") is not None:
            fat_vals.append(int(ap["receita_bruta_centavos"]))
        if ap.get("tributo_apurado_centavos") is not None:
            das_decl_vals.append(int(ap["tributo_apurado_centavos"]))

    das_pago_vals: list[int] = []
    icms_imp_vals: list[int] = []
    icms_st_vals: list[int] = []
    for g in guias_rows or []:
        g_ym = _ym_de_data(g.get("competencia") or g.get("data_vencimento"))
        if target_ym and g_ym and g_ym != target_ym:
            continue
        tipo = str(g.get("tipo_guia") or "").strip()
        raw_v = g.get("valor_total_centavos")
        if raw_v is None:
            raw_v = g.get("valor_principal_centavos")
        if raw_v is None:
            continue
        val = int(raw_v)
        if tipo == "DAS":
            das_pago_vals.append(val)
        elif tipo == "DARE_GO_ICMS_IMP":
            icms_imp_vals.append(val)
        elif tipo == "DARE_GO_ST" or tipo.startswith("GNRE_"):
            icms_st_vals.append(val)

    def _pilar(titulo: str, fonte: str, vals: list[int]) -> dict[str, Any]:
        if vals:
            return {"titulo": titulo, "fonte": fonte, "valor_centavos": sum(vals), "disponivel": True}
        return {"titulo": titulo, "fonte": fonte, "valor_centavos": None, "disponivel": False}

    pilares: dict[str, dict[str, Any]] = {
        "faturamento": _pilar("Faturamento (PGDAS-D)", "PGDAS-D da competência", fat_vals),
        "das_declarado": _pilar("DAS declarado (PGDAS-D)", "PGDAS-D da competência", das_decl_vals),
        "das_pago": _pilar("DAS pago (Guia DAS)", "Guia DAS e comprovante", das_pago_vals),
        "icms_importacao": _pilar("ICMS-Importação (DARE-GO)", "DARE-GO de ICMS-importação", icms_imp_vals),
        "icms_st": _pilar("ICMS-ST (DARE-GO + GNRE)", "DARE-GO de ST e GNRE", icms_st_vals),
        "contabilidade": {
            "titulo": "Contabilidade (Razão / Diário)",
            "fonte": "Escrituração contábil (sem dados no D3; fica para o D4)",
            "valor_centavos": None,
            "disponivel": False,
        },
    }

    dif_das_ok = pilares["das_declarado"]["disponivel"] and pilares["das_pago"]["disponivel"]
    diferencas: dict[str, dict[str, Any]] = {
        "das_declarado_x_pago": {
            "titulo": "DAS declarado × DAS pago",
            "valor_centavos": (
                int(pilares["das_declarado"]["valor_centavos"]) - int(pilares["das_pago"]["valor_centavos"])
                if dif_das_ok
                else None
            ),
            "disponivel": dif_das_ok,
        }
    }

    comps_ord = sorted({str(c) for c in (competencias_disponiveis or []) if str(c).strip()}, key=_chave_competencia)
    return {
        "empresa": dict(emp_d3),
        "competencia": competencia,
        "competencias_disponiveis": comps_ord,
        "pilares": pilares,
        "pilares_lista": [{"chave": k, **v} for k, v in pilares.items()],
        "diferencas": diferencas,
        "etapas": [dict(e) for e in (etapas_rows or [])],
        "conciliacao": _conciliar_fechamento(_normalizar_comp_mm_yyyy(competencia), importacao, vendas),
        "nota_meia_ponte": NOTA_MEIA_PONTE,
    }


def carregar_fechamento_fiscal(competencia: str | None = None) -> dict[str, Any]:
    """Carrega pilares da Meia Ponte e as 7 etapas do fechamento fiscal da empresa D3."""
    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        emp_d3_id = int(emp_d3["id"])
        with conn.cursor() as cur:
            meia_ponte_id = _meia_ponte_id(cur)

            cur.execute(
                """
                SELECT DISTINCT competencia
                FROM erp.fechamento_fiscal_etapa
                WHERE empresa_id = %s
                """,
                (emp_d3_id,),
            )
            comps_disp = sorted(
                (str(r["competencia"]).strip() for r in cur.fetchall() if r.get("competencia")),
                key=_chave_competencia,
            )

            comp_req = (competencia or "").strip()
            comp_sel = comp_req or (comps_disp[0] if comps_disp else COMPETENCIA_FECHAMENTO_PADRAO)

            cur.execute(
                """
                SELECT * FROM erp.fechamento_fiscal_etapa
                WHERE empresa_id = %s AND competencia = %s
                ORDER BY passo, id
                """,
                (emp_d3_id, comp_sel),
            )
            etapas_rows = cur.fetchall()

            comp_mm_yyyy = _normalizar_comp_mm_yyyy(comp_sel)
            cur.execute(
                """
                SELECT id, competencia, receita_bruta_centavos, tributo_apurado_centavos
                FROM erp.apuracao
                WHERE empresa_id = %s AND tipo_apuracao = 'PGDAS_D' AND competencia = %s
                ORDER BY id
                """,
                (meia_ponte_id, comp_mm_yyyy),
            )
            apuracoes_rows = cur.fetchall()

            cur.execute(
                """
                SELECT g.id, g.tipo_guia, g.competencia, g.data_vencimento,
                       g.valor_principal_centavos, g.valor_total_centavos
                FROM erp.guia g
                JOIN erp.estabelecimento es ON es.id = g.estabelecimento_id
                WHERE es.empresa_id = %s
                  AND (g.tipo_guia IN ('DAS', 'DARE_GO_ICMS_IMP', 'DARE_GO_ST') OR g.tipo_guia LIKE 'GNRE_%%')
                  AND (g.competencia = %s OR (g.competencia IS NULL AND to_char(g.data_vencimento, 'MM/YYYY') = %s))
                ORDER BY g.id
                """,
                (meia_ponte_id, comp_mm_yyyy, comp_mm_yyyy),
            )
            guias_rows = cur.fetchall()

    return _montar_fechamento_fiscal(emp_d3, comp_sel, comps_disp, etapas_rows, apuracoes_rows, guias_rows,
                                     carregar_importacao(), carregar_vendas())


def salvar_etapa_fechamento(etapa_id: int, form: Mapping[str, Any]) -> None:
    """Atualiza passo do fechamento fiscal em erp.fechamento_fiscal_etapa (sem alterar origem_registro/chave/empresa_id)."""
    # ponytail: 1 divergencia estruturada por passo em (empresa_id, competencia, passo); se houver multiplas divergencias independentes no mesmo passo, extrair tabela filha.
    situacao = (form.get("situacao") or "").strip()
    if situacao not in SITUACOES_FECHAMENTO:
        raise ValueError(
            "Situação da etapa inválida (permitido: pendente, em_andamento, concluida ou com_divergencia)."
        )

    status_validacao = (form.get("status_validacao") or "pendente_revisao").strip()
    if status_validacao not in _STATUS_VALIDACAO:
        raise ValueError("Situação na quarentena inválida.")

    justificativa = (form.get("justificativa_contadora") or "").strip() or None
    _validar_homologacao(status_validacao, justificativa)

    divergencia_texto = (form.get("divergencia_texto") or "").strip()
    causa = (form.get("causa") or "").strip()
    impacto = (form.get("impacto") or "").strip()
    responsavel = (form.get("responsavel") or "").strip() or None
    prazo_texto = (form.get("prazo_texto") or "").strip() or None
    evidencia_ref = (form.get("evidencia_ref") or "").strip() or None

    with conectar_pg() as conn:
        emp_d3 = repo.empresa_em_foco(conn, "D3")
        emp_d3_id = int(emp_d3["id"])
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE erp.fechamento_fiscal_etapa
                SET situacao = %s, divergencia_texto = %s, causa = %s, impacto = %s,
                    responsavel = %s, prazo_texto = %s, evidencia_ref = %s,
                    status_validacao = %s, justificativa_contadora = %s
                WHERE id = %s AND empresa_id = %s
                """,
                (
                    situacao, divergencia_texto, causa, impacto,
                    responsavel, prazo_texto, evidencia_ref,
                    status_validacao, justificativa,
                    int(etapa_id), emp_d3_id,
                ),
            )
            if cur.rowcount == 0:
                raise ValueError("Etapa de fechamento fiscal não encontrada.")
        conn.commit()
