"""Repositorio PostgreSQL da Estacao F8 do Dossie 3 (Auditoria da NFS-e)."""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from sistema.erp import motor_fiscal
from sistema.pg.db import conectar_pg
from sistema.web import repo

EMPRESA_HORIZONTE_CHAVE = "emp:horizonte"
DOC_NFSE_CHAVE = "nrm:df:d3:nfse_2026_000184"
TIPOS_AUDITORIA_NFSE = ("papel_trabalho_nfse", "achado_nfse")
SITUACOES_AUDITORIA_NFSE = ("aberto_cliente", "conforme")
_STATUS_VALIDACAO = ("pendente_revisao", "alerta_inconsistencia", "homologado_contadora")
_TRIBUTOS_FEDERAIS = ("IRRF", "CSLL", "PIS", "COFINS")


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
