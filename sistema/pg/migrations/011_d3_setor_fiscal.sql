-- Migracao 011: Dossie 3 (setor fiscal, Rota Sul) — schema completo do D3 numa unica migracao.
-- Compativel com o codigo atual (D1/D2): nada do que o D2 le muda de conteudo.
-- Rodar ANTES do merge do branch d3-fase1, no SQL Editor, dentro de BEGIN; ... COMMIT;.
-- Idempotente: pode rodar de novo sem duplicar nada.

-- =============================================================================
-- Parte A — vinculo do D3 e unicidade por dossie (D2 e D3 dividem a empresa 1)
-- =============================================================================
UPDATE erp.dossie
   SET empresa_id = (SELECT id FROM erp.empresa WHERE chave = 'emp:rota_sul_d2')
 WHERE codigo = 'D3' AND empresa_id IS NULL;

ALTER TABLE erp.consulta_normativa DROP CONSTRAINT IF EXISTS consulta_normativa_empresa_id_numero_questao_key;
ALTER TABLE erp.consulta_normativa DROP CONSTRAINT IF EXISTS consulta_normativa_emp_dos_num_key;
ALTER TABLE erp.consulta_normativa ADD CONSTRAINT consulta_normativa_emp_dos_num_key
    UNIQUE (empresa_id, dossie, numero_questao);

ALTER TABLE erp.empresa_decisao_preliminar DROP CONSTRAINT IF EXISTS empresa_decisao_preliminar_empresa_id_ordem_key;
ALTER TABLE erp.empresa_decisao_preliminar DROP CONSTRAINT IF EXISTS empresa_decisao_preliminar_emp_dos_ord_key;
ALTER TABLE erp.empresa_decisao_preliminar ADD CONSTRAINT empresa_decisao_preliminar_emp_dos_ord_key
    UNIQUE (empresa_id, dossie, ordem);

-- =============================================================================
-- Parte B — CHECKs ampliados (listas atuais + valores do D3)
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
        'd3_08_auditoria_nfse', 'd3_09_premissas', 'd3_10_ia'
    )
);

ALTER TABLE auditoria.criterio_conformidade DROP CONSTRAINT IF EXISTS d1_matriz_criterio_matriz_check;
ALTER TABLE auditoria.criterio_conformidade DROP CONSTRAINT IF EXISTS criterio_conformidade_matriz_check;
ALTER TABLE auditoria.criterio_conformidade ADD CONSTRAINT d1_matriz_criterio_matriz_check CHECK (
    matriz IN (
        'plano_negocios', 'contrato_social', 'memorando', 'fluxo_abertura',
        'd2_p1', 'd2_p2', 'd2_p3', 'd2_p4', 'd2_p5', 'd2_p6', 'd2_p7', 'd2_p8', 'd2_p9',
        'd3_p1', 'd3_p2', 'd3_p3', 'd3_p4', 'd3_p5', 'd3_p6', 'd3_p7', 'd3_p8', 'd3_p9', 'd3_p10'
    )
);

ALTER TABLE erp.parametro_legal DROP CONSTRAINT IF EXISTS parametro_legal_categoria_check;
ALTER TABLE erp.parametro_legal ADD CONSTRAINT parametro_legal_categoria_check CHECK (
    categoria IN (
        'inss', 'irrf', 'reducao_irrf_2026', 'salario_familia', 'fgts', 'cct_clausula',
        'ii', 'ipi', 'pis_cofins_imp', 'icms', 'icms_st_mva', 'pis_cofins_monofasico',
        'simples_anexo_i', 'retencao_federal_in1234'
    )
);

ALTER TABLE erp.auditoria_folha DROP CONSTRAINT IF EXISTS auditoria_folha_tipo_registro_check;
ALTER TABLE erp.auditoria_folha ADD CONSTRAINT auditoria_folha_tipo_registro_check CHECK (
    tipo_registro IN ('papel_trabalho', 'achado', 'papel_trabalho_nfse', 'achado_nfse')
);

-- =============================================================================
-- Parte C — tabelas e colunas do D3
-- =============================================================================

-- F1: dados fiscais do estabelecimento (1:1), sem tocar em erp.estabelecimento.
CREATE TABLE IF NOT EXISTS erp.estabelecimento_fiscal (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    chave TEXT NOT NULL UNIQUE,
    estabelecimento_id BIGINT NOT NULL UNIQUE REFERENCES erp.estabelecimento(id) ON DELETE CASCADE,
    inscricao_estadual TEXT,
    inscricao_municipal TEXT,
    crt TEXT CHECK (crt IS NULL OR crt IN ('1', '2', '3', '4')),
    regime_tributario TEXT,
    cnae_fiscal TEXT,
    vigente_de DATE,
    responsavel_alteracao TEXT,
    aprovador_alteracao TEXT,
    checklist_fiscal_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    origem_registro TEXT NOT NULL DEFAULT 'usuario'
        CHECK (origem_registro IN ('acervo_sigaa','importado_v1','importado_rascunho_v2','usuario','motor_calculo')),
    status_validacao TEXT NOT NULL DEFAULT 'pendente_revisao'
        CHECK (status_validacao IN ('pendente_revisao','alerta_inconsistencia','homologado_contadora')),
    referencia_v1_original TEXT,
    apontamento_auditoria TEXT,
    justificativa_contadora TEXT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- F2: obrigacoes acessorias e fluxo de 7 etapas.
CREATE TABLE IF NOT EXISTS erp.obrigacao_fiscal (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    chave TEXT NOT NULL UNIQUE,
    empresa_id BIGINT NOT NULL REFERENCES erp.empresa(id),
    ordem INTEGER NOT NULL DEFAULT 1 CHECK (ordem >= 1),
    codigo TEXT NOT NULL,
    nome TEXT NOT NULL,
    orgao TEXT NOT NULL,
    esfera TEXT NOT NULL CHECK (esfera IN ('federal', 'estadual', 'municipal', 'aduaneira')),
    periodicidade TEXT NOT NULL CHECK (periodicidade IN ('por_operacao', 'mensal', 'anual', 'eventual')),
    prazo_texto TEXT NOT NULL DEFAULT '',
    condicao_obrigatoriedade TEXT NOT NULL DEFAULT '',
    aplica_rota_sul BOOLEAN NOT NULL DEFAULT true,
    justificativa_aplicabilidade TEXT NOT NULL DEFAULT '',
    raia_fluxo TEXT NOT NULL DEFAULT 'fiscal' CHECK (raia_fluxo IN ('operacao', 'fiscal', 'fisco')),
    etapa_fluxo INTEGER NOT NULL DEFAULT 1 CHECK (etapa_fluxo BETWEEN 1 AND 7),
    fonte_normativa TEXT NOT NULL DEFAULT '',
    link_oficial TEXT,
    data_consulta DATE,
    origem_registro TEXT NOT NULL DEFAULT 'usuario'
        CHECK (origem_registro IN ('acervo_sigaa','importado_v1','importado_rascunho_v2','usuario','motor_calculo')),
    status_validacao TEXT NOT NULL DEFAULT 'pendente_revisao'
        CHECK (status_validacao IN ('pendente_revisao','alerta_inconsistencia','homologado_contadora')),
    referencia_v1_original TEXT,
    apontamento_auditoria TEXT,
    justificativa_contadora TEXT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_erp_obrigacao_fiscal_empresa ON erp.obrigacao_fiscal(empresa_id);

-- F3: produto ganha dados fiscais e quarentena. Os 10 produtos atuais viram acervo de referencia.
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS descricao_tecnica TEXT;
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS unidade TEXT;
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS gtin TEXT;
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS origem_mercadoria TEXT;
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS fonte_normativa TEXT;
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS vigente_de DATE;
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS responsavel_cadastro TEXT;
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS aprovador_cadastro TEXT;
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS status_validacao TEXT NOT NULL DEFAULT 'acervo_referencia';
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS referencia_v1_original TEXT;
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS apontamento_auditoria TEXT;
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS justificativa_contadora TEXT;
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS criado_em TIMESTAMPTZ NOT NULL DEFAULT now();
ALTER TABLE erp.produto ADD COLUMN IF NOT EXISTS atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now();
ALTER TABLE erp.produto DROP CONSTRAINT IF EXISTS produto_origem_mercadoria_check;
ALTER TABLE erp.produto ADD CONSTRAINT produto_origem_mercadoria_check
    CHECK (origem_mercadoria IS NULL OR origem_mercadoria IN ('0','1','2','3','4','5','6','7','8'));
ALTER TABLE erp.produto DROP CONSTRAINT IF EXISTS produto_status_validacao_check;
ALTER TABLE erp.produto ADD CONSTRAINT produto_status_validacao_check
    CHECK (status_validacao IN ('acervo_referencia','pendente_revisao','alerta_inconsistencia','homologado_contadora'));

-- F3: regra de operacao por produto (so codigos; aliquotas ficam em parametro_legal).
CREATE TABLE IF NOT EXISTS erp.regra_operacao (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    chave TEXT NOT NULL UNIQUE,
    empresa_id BIGINT NOT NULL REFERENCES erp.empresa(id),
    produto_id BIGINT NOT NULL REFERENCES erp.produto(id) ON DELETE CASCADE,
    ordem INTEGER NOT NULL DEFAULT 1 CHECK (ordem >= 1),
    codigo_operacao TEXT NOT NULL,
    nome_operacao TEXT NOT NULL,
    uf_origem TEXT NOT NULL DEFAULT 'GO',
    uf_destino TEXT NOT NULL DEFAULT 'GO',
    cfop TEXT NOT NULL,
    csosn TEXT,
    cst_pis_cofins TEXT,
    cst_ipi TEXT,
    sujeito_st BOOLEAN NOT NULL DEFAULT false,
    cbenef TEXT,
    observacao_ti TEXT NOT NULL DEFAULT '',
    fonte_normativa TEXT NOT NULL DEFAULT '',
    link_oficial TEXT,
    data_consulta DATE,
    origem_registro TEXT NOT NULL DEFAULT 'usuario'
        CHECK (origem_registro IN ('acervo_sigaa','importado_v1','importado_rascunho_v2','usuario','motor_calculo')),
    status_validacao TEXT NOT NULL DEFAULT 'pendente_revisao'
        CHECK (status_validacao IN ('pendente_revisao','alerta_inconsistencia','homologado_contadora')),
    referencia_v1_original TEXT,
    apontamento_auditoria TEXT,
    justificativa_contadora TEXT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (empresa_id, produto_id, codigo_operacao)
);
CREATE INDEX IF NOT EXISTS idx_erp_regra_operacao_produto ON erp.regra_operacao(produto_id);

-- F7: fechamento fiscal em 7 passos por competencia.
CREATE TABLE IF NOT EXISTS erp.fechamento_fiscal_etapa (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    chave TEXT NOT NULL UNIQUE,
    empresa_id BIGINT NOT NULL REFERENCES erp.empresa(id),
    competencia TEXT NOT NULL,
    passo INTEGER NOT NULL CHECK (passo BETWEEN 1 AND 7),
    titulo TEXT NOT NULL,
    descricao_roteiro TEXT NOT NULL DEFAULT '',
    situacao TEXT NOT NULL DEFAULT 'pendente'
        CHECK (situacao IN ('pendente', 'em_andamento', 'concluida', 'com_divergencia')),
    divergencia_texto TEXT NOT NULL DEFAULT '',
    causa TEXT NOT NULL DEFAULT '',
    impacto TEXT NOT NULL DEFAULT '',
    responsavel TEXT,
    prazo_texto TEXT,
    evidencia_ref TEXT,
    origem_registro TEXT NOT NULL DEFAULT 'usuario'
        CHECK (origem_registro IN ('acervo_sigaa','importado_v1','importado_rascunho_v2','usuario','motor_calculo')),
    status_validacao TEXT NOT NULL DEFAULT 'pendente_revisao'
        CHECK (status_validacao IN ('pendente_revisao','alerta_inconsistencia','homologado_contadora')),
    referencia_v1_original TEXT,
    apontamento_auditoria TEXT,
    justificativa_contadora TEXT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (empresa_id, competencia, passo)
);

-- Triggers de atualizado_em (mesma funcao das demais tabelas).
DROP TRIGGER IF EXISTS trg_erp_estabelecimento_fiscal_upd ON erp.estabelecimento_fiscal;
CREATE TRIGGER trg_erp_estabelecimento_fiscal_upd BEFORE UPDATE ON erp.estabelecimento_fiscal
    FOR EACH ROW EXECUTE FUNCTION auditoria.fn_set_atualizado_em();
DROP TRIGGER IF EXISTS trg_erp_obrigacao_fiscal_upd ON erp.obrigacao_fiscal;
CREATE TRIGGER trg_erp_obrigacao_fiscal_upd BEFORE UPDATE ON erp.obrigacao_fiscal
    FOR EACH ROW EXECUTE FUNCTION auditoria.fn_set_atualizado_em();
DROP TRIGGER IF EXISTS trg_erp_produto_upd ON erp.produto;
CREATE TRIGGER trg_erp_produto_upd BEFORE UPDATE ON erp.produto
    FOR EACH ROW EXECUTE FUNCTION auditoria.fn_set_atualizado_em();
DROP TRIGGER IF EXISTS trg_erp_regra_operacao_upd ON erp.regra_operacao;
CREATE TRIGGER trg_erp_regra_operacao_upd BEFORE UPDATE ON erp.regra_operacao
    FOR EACH ROW EXECUTE FUNCTION auditoria.fn_set_atualizado_em();
DROP TRIGGER IF EXISTS trg_erp_fechamento_fiscal_etapa_upd ON erp.fechamento_fiscal_etapa;
CREATE TRIGGER trg_erp_fechamento_fiscal_etapa_upd BEFORE UPDATE ON erp.fechamento_fiscal_etapa
    FOR EACH ROW EXECUTE FUNCTION auditoria.fn_set_atualizado_em();

-- =============================================================================
-- Parte D — views. Partem da definicao VIVA (pg_get_viewdef), nao dos arquivos 002/006,
-- para nao perder blocos acrescentados depois (ex.: orcamento_tributario da 007).
-- Os blocos D1/D2 ficam como estao; os blocos D3 emitem 'D3' literal, sem join com erp.dossie.
-- =============================================================================
DO $mig011$
DECLARE
    v_def text;
BEGIN
    v_def := pg_get_viewdef('auditoria.vw_pendencias_quarentena'::regclass);
    IF position('fiscal_parametrizacao' IN v_def) = 0 THEN
        v_def := rtrim(rtrim(v_def), ';');
        EXECUTE 'CREATE OR REPLACE VIEW auditoria.vw_pendencias_quarentena AS ' || v_def || $blocos$
UNION ALL
 SELECT 'fiscal_parametrizacao'::text AS modulo, ef.chave,
        (es.cnpj || ' - '::text) || COALESCE(es.municipio, ''::text) AS titulo,
        ef.origem_registro, ef.status_validacao, ef.apontamento_auditoria,
        'D3'::text AS dossie, es.empresa_id
   FROM erp.estabelecimento_fiscal ef
   JOIN erp.estabelecimento es ON es.id = ef.estabelecimento_id
UNION ALL
 SELECT 'fiscal_obrigacoes'::text, ob.chave, (ob.codigo || ' - '::text) || ob.nome,
        ob.origem_registro, ob.status_validacao, ob.apontamento_auditoria,
        'D3'::text, ob.empresa_id
   FROM erp.obrigacao_fiscal ob
UNION ALL
 SELECT 'fiscal_produtos'::text, pr.chave, (pr.codigo_interno || ' - '::text) || pr.descricao,
        pr.origem_registro, pr.status_validacao, pr.apontamento_auditoria,
        'D3'::text, NULL::bigint
   FROM erp.produto pr
  WHERE pr.status_validacao <> 'acervo_referencia'::text
UNION ALL
 SELECT 'fiscal_regras_operacao'::text, ro.chave, (ro.codigo_operacao || ' - CFOP '::text) || ro.cfop,
        ro.origem_registro, ro.status_validacao, ro.apontamento_auditoria,
        'D3'::text, ro.empresa_id
   FROM erp.regra_operacao ro
UNION ALL
 SELECT 'fiscal_parametros'::text, pl.chave, (pl.categoria || ' - '::text) || pl.codigo,
        pl.origem_registro, pl.status_validacao, pl.apontamento_auditoria,
        'D3'::text, pl.empresa_id
   FROM erp.parametro_legal pl
  WHERE pl.empresa_id IS NULL
UNION ALL
 SELECT 'fiscal_fechamento'::text, fe.chave, ((('Passo '::text || fe.passo) || ' ('::text) || fe.competencia) || ') - '::text || fe.titulo,
        fe.origem_registro, fe.status_validacao, fe.apontamento_auditoria,
        'D3'::text, fe.empresa_id
   FROM erp.fechamento_fiscal_etapa fe
UNION ALL
 SELECT 'fiscal_auditoria_nfse'::text, af.chave, (af.codigo || ' - '::text) || af.titulo,
        af.origem_registro, af.status_validacao, af.apontamento_auditoria,
        'D3'::text, af.empresa_id
   FROM erp.auditoria_folha af
  WHERE af.tipo_registro = ANY (ARRAY['papel_trabalho_nfse'::text, 'achado_nfse'::text])
UNION ALL
 SELECT 'diario_ia'::text, ia.chave, COALESCE(ia.entregavel, ia.finalidade),
        ia.origem_registro, ia.status_validacao, ia.revisao_humana,
        ia.dossie, ia.empresa_id
   FROM auditoria.diario_ia ia
  WHERE ia.dossie = 'D3'::text
$blocos$;
    END IF;

    v_def := pg_get_viewdef('auditoria.vw_placar_conformidade'::regclass);
    IF position('''D3''::text' IN v_def) = 0 THEN
        v_def := replace(rtrim(rtrim(v_def), ';'),
                         'ARRAY[''D1''::text, ''D2''::text]',
                         'ARRAY[''D1''::text, ''D2''::text, ''D3''::text]');
        EXECUTE 'CREATE OR REPLACE VIEW auditoria.vw_placar_conformidade AS ' || v_def;
    END IF;
END
$mig011$;

-- =============================================================================
-- Parte E — registro
-- =============================================================================
INSERT INTO auditoria.schema_migration (versao, descricao)
VALUES ('011_d3_setor_fiscal', 'D3 setor fiscal: vinculo, CHECKs, tabelas F1/F2/F3/F7, blocos D3 nas views')
ON CONFLICT DO NOTHING;
