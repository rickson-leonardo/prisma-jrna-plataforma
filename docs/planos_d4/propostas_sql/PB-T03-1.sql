-- PB-T03-1: tabela de classificacao bancaria do Dossie 4 para revisao e homologacao pela RT.
-- Tipo: esquema. Somente aditiva; nao toca em objetos ou dados do D1, D2 ou D3.
BEGIN;

DO $$
BEGIN
  IF to_regclass('erp.d4_classificacao_bancaria') IS NOT NULL THEN
    RAISE EXCEPTION 'PB-T03-1 já aplicado (tabela erp.d4_classificacao_bancaria já existe). Não rode de novo.';
  END IF;
END $$;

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

DO $$
BEGIN
  IF to_regclass('erp.d4_classificacao_bancaria') IS NULL THEN
    RAISE EXCEPTION 'Falha na criacao de erp.d4_classificacao_bancaria; nada foi gravado.';
  END IF;
END $$;

COMMIT;
