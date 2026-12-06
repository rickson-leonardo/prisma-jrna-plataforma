-- Migracao 015: documentos, regua de conformidade e quarentena do Dossie 4.
-- Amplia os CHECKs de erp.documento_secao e auditoria.criterio_conformidade como superconjunto
-- de D1, D2 e D3, vincula erp.dossie ('D4') a emp:rota_sul_d4 e acrescenta os blocos do D4 em
-- auditoria.vw_pendencias_quarentena e auditoria.vw_placar_conformidade.
-- Rodar UMA vez. Se rodar de novo, a trava interrompe com "ja aplicado".
BEGIN;

-- =============================================================================
-- Trava de reexecucao
-- =============================================================================
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
          FROM auditoria.schema_migration
         WHERE versao = '015_d4_documentos'
    ) THEN
        RAISE EXCEPTION '015_d4_documentos já aplicado em auditoria.schema_migration. Não rode de novo.';
    END IF;
END $$;

-- =============================================================================
-- Parte A — vinculo do D4 com emp:rota_sul_d4 (empresa_id = 2)
-- =============================================================================
UPDATE erp.dossie
   SET empresa_id = (SELECT id FROM erp.empresa WHERE chave = 'emp:rota_sul_d4')
 WHERE codigo = 'D4'
   AND empresa_id IS NULL;

-- =============================================================================
-- Parte B — CHECKs ampliados (superconjunto de D1, D2 e D3 + valores do D4)
-- =============================================================================
ALTER TABLE erp.documento_secao DROP CONSTRAINT IF EXISTS documento_secao_documento_check;
ALTER TABLE erp.documento_secao ADD CONSTRAINT documento_secao_documento_check CHECK (
    documento IN (
        'indice', 'pesquisa', 'plano_negocios', 'contrato_social', 'memorando', 'fluxo_abertura',
        'd2_00_indice', 'd2_01_diagnostico', 'd2_02_proposta', 'd2_03_contrato',
        'd2_04_termo_rt', 'd2_05_onboarding', 'd2_06_prontuario', 'd2_07_ficha_e1',
        'd2_08_exp_e1', 'd2_09_ficha_e2', 'd2_10_exp_e2', 'd2_11_folha',
        'd2_12_resumo_contab', 'd2_13_auditoria', 'd2_14_premissas', 'd2_15_ia',
        'd2_16_rastreabilidade',
        'd3_00_indice', 'd3_01_fluxo_obrigacoes', 'd3_02_parametrizacao', 'd3_03_produtos_ti',
        'd3_04_nfe_importacao', 'd3_05_importacao', 'd3_06_vendas', 'd3_07_fechamento',
        'd3_08_auditoria_nfse', 'd3_09_premissas', 'd3_10_ia',
        'd4_00_indice', 'd4_01_normas', 'd4_02_enquadramento', 'd4_03_clientes',
        'd4_04_aquisicoes', 'd4_05_simulacao', 'd4_06_divergencias', 'd4_07_recomendacao',
        'd4_08_parecer_carta', 'd4_09_evidencias', 'd4_10_premissas', 'd4_11_ia'
    )
);

ALTER TABLE auditoria.criterio_conformidade DROP CONSTRAINT IF EXISTS d1_matriz_criterio_matriz_check;
ALTER TABLE auditoria.criterio_conformidade DROP CONSTRAINT IF EXISTS criterio_conformidade_matriz_check;
ALTER TABLE auditoria.criterio_conformidade ADD CONSTRAINT d1_matriz_criterio_matriz_check CHECK (
    matriz IN (
        'plano_negocios', 'contrato_social', 'memorando', 'fluxo_abertura',
        'd2_p1', 'd2_p2', 'd2_p3', 'd2_p4', 'd2_p5', 'd2_p6', 'd2_p7', 'd2_p8', 'd2_p9',
        'd3_p1', 'd3_p2', 'd3_p3', 'd3_p4', 'd3_p5', 'd3_p6', 'd3_p7', 'd3_p8', 'd3_p9', 'd3_p10',
        'd4_p1', 'd4_p2', 'd4_p3', 'd4_p4', 'd4_p5', 'd4_p6', 'd4_p7', 'd4_p8', 'd4_p9', 'd4_p10'
    )
);

-- =============================================================================
-- Parte C — views a partir da definicao viva (pg_get_viewdef), sem alterar D1/D2/D3
-- =============================================================================
DO $mig015$
DECLARE
    v_def text;
BEGIN
    v_def := pg_get_viewdef('auditoria.vw_pendencias_quarentena'::regclass);
    IF position('''D4''::text' IN v_def) = 0 THEN
        v_def := rtrim(rtrim(v_def), ';');
        EXECUTE 'CREATE OR REPLACE VIEW auditoria.vw_pendencias_quarentena AS ' || v_def || $blocos$
UNION ALL
 SELECT 'd4_classificacao_bancaria'::text AS modulo,
        'd4_cls:'::text || cb.id::text AS chave,
        (cb.categoria || ' - '::text) || COALESCE(cb.regra, ''::text) AS titulo,
        cb.origem_registro,
        cb.status_validacao,
        NULL::text AS apontamento_auditoria,
        'D4'::text AS dossie,
        ct.empresa_id
   FROM erp.d4_classificacao_bancaria cb
   JOIN erp.movimento_bancario mb ON mb.id = cb.movimento_bancario_id
   JOIN erp.conta_bancaria ct ON ct.id = mb.conta_bancaria_id
UNION ALL
 SELECT 'd4_premissas_apuradas'::text AS modulo,
        'd4_prem:'::text || pa.id::text AS chave,
        'Premissas apuradas '::text || pa.periodo_referencia AS titulo,
        pa.origem_registro,
        pa.status_validacao,
        NULL::text AS apontamento_auditoria,
        'D4'::text AS dossie,
        pa.empresa_id
   FROM erp.d4_premissas_apuradas pa
UNION ALL
 SELECT 'd4_evidencia_documental'::text AS modulo,
        'd4_evid:'::text || ev.id::text AS chave,
        (ev.categoria || ' - '::text) || ev.documento AS titulo,
        ev.origem_registro,
        ev.status_validacao,
        NULL::text AS apontamento_auditoria,
        'D4'::text AS dossie,
        ev.empresa_id
   FROM erp.d4_evidencia_documental ev
  WHERE ev.selecionada = true
UNION ALL
 SELECT 'd4_documentos'::text AS modulo,
        sec.chave,
        (sec.documento || ' - '::text) || sec.titulo AS titulo,
        sec.origem_registro,
        sec.status_validacao,
        sec.apontamento_auditoria,
        'D4'::text AS dossie,
        sec.empresa_id
   FROM erp.documento_secao sec
  WHERE sec.dossie = 'D4'::text
UNION ALL
 SELECT 'diario_ia'::text AS modulo,
        ia.chave,
        COALESCE(ia.entregavel, ia.finalidade) AS titulo,
        ia.origem_registro,
        ia.status_validacao,
        ia.revisao_humana AS apontamento_auditoria,
        'D4'::text AS dossie,
        ia.empresa_id
   FROM auditoria.diario_ia ia
  WHERE ia.dossie = 'D4'::text
$blocos$;
    END IF;

    v_def := pg_get_viewdef('auditoria.vw_placar_conformidade'::regclass);
    IF position('''D4''::text' IN v_def) = 0 THEN
        v_def := replace(rtrim(rtrim(v_def), ';'),
                         'ARRAY[''D1''::text, ''D2''::text, ''D3''::text]',
                         'ARRAY[''D1''::text, ''D2''::text, ''D3''::text, ''D4''::text]');
        EXECUTE 'CREATE OR REPLACE VIEW auditoria.vw_placar_conformidade AS ' || v_def;
    END IF;
END
$mig015$;

-- =============================================================================
-- Parte D — registro da migracao
-- =============================================================================
INSERT INTO auditoria.schema_migration (versao, descricao)
VALUES (
    '015_d4_documentos',
    'D4 documentos, regua e quarentena: vinculo D4, CHECKs superconjunto, blocos D4 em vw_pendencias_quarentena e vw_placar_conformidade'
)
ON CONFLICT DO NOTHING;

-- =============================================================================
-- Parte E — conferencia final antes do COMMIT
-- =============================================================================
DO $$
DECLARE
    v_chk_doc text;
    v_chk_mat text;
    v_vw_quar text;
    v_vw_plac text;
    v_emp_d4  bigint;
    v_emp_ref bigint;
    v_item    text;
    v_docs    text[] := ARRAY[
        'indice', 'pesquisa', 'plano_negocios', 'contrato_social', 'memorando', 'fluxo_abertura',
        'd2_00_indice', 'd2_01_diagnostico', 'd2_02_proposta', 'd2_03_contrato',
        'd2_04_termo_rt', 'd2_05_onboarding', 'd2_06_prontuario', 'd2_07_ficha_e1',
        'd2_08_exp_e1', 'd2_09_ficha_e2', 'd2_10_exp_e2', 'd2_11_folha',
        'd2_12_resumo_contab', 'd2_13_auditoria', 'd2_14_premissas', 'd2_15_ia',
        'd2_16_rastreabilidade',
        'd3_00_indice', 'd3_01_fluxo_obrigacoes', 'd3_02_parametrizacao', 'd3_03_produtos_ti',
        'd3_04_nfe_importacao', 'd3_05_importacao', 'd3_06_vendas', 'd3_07_fechamento',
        'd3_08_auditoria_nfse', 'd3_09_premissas', 'd3_10_ia',
        'd4_00_indice', 'd4_01_normas', 'd4_02_enquadramento', 'd4_03_clientes',
        'd4_04_aquisicoes', 'd4_05_simulacao', 'd4_06_divergencias', 'd4_07_recomendacao',
        'd4_08_parecer_carta', 'd4_09_evidencias', 'd4_10_premissas', 'd4_11_ia'
    ];
    v_matrizes text[] := ARRAY[
        'plano_negocios', 'contrato_social', 'memorando', 'fluxo_abertura',
        'd2_p1', 'd2_p2', 'd2_p3', 'd2_p4', 'd2_p5', 'd2_p6', 'd2_p7', 'd2_p8', 'd2_p9',
        'd3_p1', 'd3_p2', 'd3_p3', 'd3_p4', 'd3_p5', 'd3_p6', 'd3_p7', 'd3_p8', 'd3_p9', 'd3_p10',
        'd4_p1', 'd4_p2', 'd4_p3', 'd4_p4', 'd4_p5', 'd4_p6', 'd4_p7', 'd4_p8', 'd4_p9', 'd4_p10'
    ];
BEGIN
    SELECT pg_get_constraintdef(oid) INTO v_chk_doc
      FROM pg_constraint
     WHERE conrelid = 'erp.documento_secao'::regclass
       AND conname = 'documento_secao_documento_check';

    IF v_chk_doc IS NULL THEN
        RAISE EXCEPTION 'Constraint documento_secao_documento_check nao encontrada.';
    END IF;

    FOREACH v_item IN ARRAY v_docs LOOP
        IF position('''' || v_item || '''' IN v_chk_doc) = 0 THEN
            RAISE EXCEPTION 'Valor ausente em documento_secao_documento_check: %', v_item;
        END IF;
    END LOOP;

    SELECT pg_get_constraintdef(oid) INTO v_chk_mat
      FROM pg_constraint
     WHERE conrelid = 'auditoria.criterio_conformidade'::regclass
       AND conname = 'd1_matriz_criterio_matriz_check';

    IF v_chk_mat IS NULL THEN
        RAISE EXCEPTION 'Constraint d1_matriz_criterio_matriz_check nao encontrada.';
    END IF;

    FOREACH v_item IN ARRAY v_matrizes LOOP
        IF position('''' || v_item || '''' IN v_chk_mat) = 0 THEN
            RAISE EXCEPTION 'Valor ausente em d1_matriz_criterio_matriz_check: %', v_item;
        END IF;
    END LOOP;

    SELECT id INTO v_emp_ref FROM erp.empresa WHERE chave = 'emp:rota_sul_d4';
    SELECT empresa_id INTO v_emp_d4 FROM erp.dossie WHERE codigo = 'D4';
    IF v_emp_ref IS NULL OR v_emp_d4 IS DISTINCT FROM v_emp_ref THEN
        RAISE EXCEPTION 'erp.dossie D4 nao vinculado a emp:rota_sul_d4 (atual=%, esperado=%).', v_emp_d4, v_emp_ref;
    END IF;

    v_vw_quar := pg_get_viewdef('auditoria.vw_pendencias_quarentena'::regclass);
    IF position('''D4''::text' IN v_vw_quar) = 0
       OR position('d4_classificacao_bancaria' IN v_vw_quar) = 0
       OR position('d4_premissas_apuradas' IN v_vw_quar) = 0
       OR position('d4_evidencia_documental' IN v_vw_quar) = 0
       OR position('d4_documentos' IN v_vw_quar) = 0 THEN
        RAISE EXCEPTION 'auditoria.vw_pendencias_quarentena nao inclui todos os blocos do D4.';
    END IF;

    v_vw_plac := pg_get_viewdef('auditoria.vw_placar_conformidade'::regclass);
    IF position('''D4''::text' IN v_vw_plac) = 0 THEN
        RAISE EXCEPTION 'auditoria.vw_placar_conformidade nao inclui D4.';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM auditoria.schema_migration WHERE versao = '015_d4_documentos'
    ) THEN
        RAISE EXCEPTION '015_d4_documentos nao registrado em auditoria.schema_migration.';
    END IF;
END $$;

COMMIT;
