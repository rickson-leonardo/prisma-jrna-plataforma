-- PB-T08-1: tabela da matriz de evidencias documentais do Dossie 4 para revisao e homologacao pela RT.
-- Tipo: esquema. Somente aditiva; nao toca em objetos ou dados do D1, D2 ou D3.
BEGIN;

DO $$
BEGIN
  IF to_regclass('erp.d4_evidencia_documental') IS NOT NULL THEN
    RAISE EXCEPTION 'PB-T08-1 já aplicado (tabela erp.d4_evidencia_documental já existe). Não rode de novo.';
  END IF;
END $$;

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

DO $$
BEGIN
  IF to_regclass('erp.d4_evidencia_documental') IS NULL THEN
    RAISE EXCEPTION 'Falha na criacao de erp.d4_evidencia_documental; nada foi gravado.';
  END IF;
END $$;

COMMIT;
