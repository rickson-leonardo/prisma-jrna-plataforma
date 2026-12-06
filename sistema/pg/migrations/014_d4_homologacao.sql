-- Migracao 014: tabelas de homologacao do Dossie 4 (PB-T03-1, PB-T04-1, PB-T08-1).
-- Cria erp.d4_classificacao_bancaria, erp.d4_premissas_apuradas e erp.d4_evidencia_documental.
-- Somente aditiva; nao altera tabelas, colunas, constraints, views ou dados do D1, D2 ou D3.
-- Rodar UMA vez. Se rodar de novo, a trava interrompe com "ja aplicado".
BEGIN;

DO $$
BEGIN
    IF to_regclass('erp.d4_classificacao_bancaria') IS NOT NULL
       OR to_regclass('erp.d4_premissas_apuradas') IS NOT NULL
       OR to_regclass('erp.d4_evidencia_documental') IS NOT NULL THEN
        RAISE EXCEPTION '014_d4_homologacao ja aplicado (ao menos uma tabela d4_* ja existe). Nao rode de novo.';
    END IF;
END $$;

-- PB-T03-1: classificacao dos movimentos bancarios do D4 (contas das empresas 2 e 3)
CREATE TABLE erp.d4_classificacao_bancaria (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    movimento_bancario_id BIGINT NOT NULL UNIQUE
        REFERENCES erp.movimento_bancario(id) ON DELETE CASCADE,
    categoria TEXT NOT NULL,
    regra TEXT,
    creditavel_ibs_cbs TEXT NOT NULL
        CHECK (creditavel_ibs_cbs IN ('sim', 'nao', 'verificar')),
    contraparte TEXT,
    origem_registro TEXT NOT NULL DEFAULT 'motor_d4'
        CHECK (origem_registro IN ('motor_d4', 'usuario')),
    status_validacao TEXT NOT NULL DEFAULT 'pendente_revisao'
        CHECK (status_validacao IN ('pendente_revisao', 'alerta_inconsistencia', 'homologado_contadora')),
    justificativa_contadora TEXT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE erp.d4_classificacao_bancaria IS
    'Classificacao dos movimentos bancarios do Dossie 4 (contas das empresas 2 e 3) para homologacao pela RT.';

-- PB-T04-1: premissas mensais apuradas do D4 (media jan-ago/2026) por empresa
CREATE TABLE erp.d4_premissas_apuradas (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    empresa_id BIGINT NOT NULL
        REFERENCES erp.empresa(id) ON DELETE RESTRICT
        CHECK (empresa_id IN (2, 3)),
    periodo_referencia TEXT NOT NULL,
    receita_bruta_centavos BIGINT NOT NULL CHECK (receita_bruta_centavos >= 0),
    vendas_b2b_centavos BIGINT NOT NULL CHECK (vendas_b2b_centavos >= 0),
    vendas_b2c_centavos BIGINT NOT NULL CHECK (vendas_b2c_centavos >= 0),
    pct_interestadual NUMERIC(7, 4) NOT NULL CHECK (pct_interestadual >= 0 AND pct_interestadual <= 100),
    importados_centavos BIGINT NOT NULL CHECK (importados_centavos >= 0),
    compras_nacionais_centavos BIGINT NOT NULL CHECK (compras_nacionais_centavos >= 0),
    servicos_logisticos_aduaneiros_centavos BIGINT NOT NULL CHECK (servicos_logisticos_aduaneiros_centavos >= 0),
    fretes_sobre_vendas_centavos BIGINT NOT NULL CHECK (fretes_sobre_vendas_centavos >= 0),
    outras_creditaveis_centavos BIGINT NOT NULL CHECK (outras_creditaveis_centavos >= 0),
    total_creditaveis_centavos BIGINT NOT NULL CHECK (total_creditaveis_centavos >= 0),
    fonte TEXT NOT NULL,
    origem_registro TEXT NOT NULL DEFAULT 'motor_d4'
        CHECK (origem_registro IN ('motor_d4', 'usuario')),
    status_validacao TEXT NOT NULL DEFAULT 'pendente_revisao'
        CHECK (status_validacao IN ('pendente_revisao', 'alerta_inconsistencia', 'homologado_contadora')),
    justificativa_contadora TEXT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (empresa_id, periodo_referencia)
);

COMMENT ON TABLE erp.d4_premissas_apuradas IS
    'Premissas mensais apuradas (media jan-ago/2026) das empresas do Dossie 4 (2 e 3) para homologacao pela RT.';

-- PB-T08-1: matriz de evidencias documentais do D4
CREATE TABLE erp.d4_evidencia_documental (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    empresa_id BIGINT NOT NULL
        REFERENCES erp.empresa(id) ON DELETE RESTRICT
        CHECK (empresa_id IN (2, 3)),
    categoria TEXT NOT NULL,
    documento TEXT NOT NULL,
    arquivo TEXT,
    arquivo_existe BOOLEAN NOT NULL DEFAULT FALSE,
    competencia TEXT NOT NULL,
    valor_centavos BIGINT NOT NULL,
    informacao_extraida TEXT NOT NULL,
    pergunta_parte_ii TEXT NOT NULL,
    indicador TEXT NOT NULL,
    doc_ref TEXT,
    selecionada BOOLEAN NOT NULL DEFAULT FALSE,
    origem_registro TEXT NOT NULL DEFAULT 'motor_d4'
        CHECK (origem_registro IN ('motor_d4', 'usuario')),
    status_validacao TEXT NOT NULL DEFAULT 'pendente_revisao'
        CHECK (status_validacao IN ('pendente_revisao', 'alerta_inconsistencia', 'homologado_contadora')),
    justificativa_contadora TEXT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (empresa_id, categoria, documento, competencia)
);

COMMENT ON TABLE erp.d4_evidencia_documental IS
    'Matriz de evidencias documentais do Dossie 4 (empresas 2 e 3) para revisao e homologacao pela RT.';

INSERT INTO auditoria.schema_migration (versao, descricao)
VALUES (
    '014_d4_homologacao',
    'D4 homologacao: tabelas erp.d4_classificacao_bancaria, erp.d4_premissas_apuradas e erp.d4_evidencia_documental'
)
ON CONFLICT DO NOTHING;

DO $$
BEGIN
    IF to_regclass('erp.d4_classificacao_bancaria') IS NULL
       OR to_regclass('erp.d4_premissas_apuradas') IS NULL
       OR to_regclass('erp.d4_evidencia_documental') IS NULL THEN
        RAISE EXCEPTION 'Falha na criacao das tabelas do D4 na migracao 014; nada foi gravado.';
    END IF;
END $$;

COMMIT;
