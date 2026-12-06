-- Migracao 012: despesas aduaneiras por DI (D3, Estacao F5).
-- IOF (cambio), taxa Siscomex e AFRMM integram a base do ICMS-importacao (LC 87/1996, art. 13, V, "e").
-- Guarda so o valor de cada documento (dado de entrada); a base e o ICMS sao calculados pelo motor.
-- Idempotente. Rodar no SQL Editor antes do 12_revisao_f5.sql.
BEGIN;

ALTER TABLE erp.di ADD COLUMN IF NOT EXISTS iof_centavos bigint;
ALTER TABLE erp.di ADD COLUMN IF NOT EXISTS siscomex_centavos bigint;
ALTER TABLE erp.di ADD COLUMN IF NOT EXISTS afrmm_centavos bigint;

COMMENT ON COLUMN erp.di.iof_centavos IS 'IOF-cambio da importacao (fonte: NF-e de entrada / contrato de cambio)';
COMMENT ON COLUMN erp.di.siscomex_centavos IS 'Taxa de utilizacao do Siscomex (fonte: comprovante de debito da DI)';
COMMENT ON COLUMN erp.di.afrmm_centavos IS 'AFRMM (fonte: guia e comprovante do AFRMM)';

COMMIT;
