-- PB-T04-1: tabela de premissas mensais apuradas do Dossie 4 para revisao e homologacao pela RT.
-- Tipo: esquema. Somente aditiva; nao toca em objetos ou dados do D1, D2 ou D3.
BEGIN;

DO $$
BEGIN
  IF to_regclass('erp.d4_premissas_apuradas') IS NOT NULL THEN
    RAISE EXCEPTION 'PB-T04-1 já aplicado (tabela erp.d4_premissas_apuradas já existe). Não rode de novo.';
  END IF;
END $$;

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

DO $$
BEGIN
  IF to_regclass('erp.d4_premissas_apuradas') IS NULL THEN
    RAISE EXCEPTION 'Falha na criacao de erp.d4_premissas_apuradas; nada foi gravado.';
  END IF;
END $$;

COMMIT;
