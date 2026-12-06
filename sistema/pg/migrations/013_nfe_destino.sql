-- Migracao 013: destino da NF-e (D3, Estacao F6).
-- UF do destinatario e indicador de IE (indIEDest da NF-e: 1 contribuinte, 2 isento, 9 nao contribuinte).
-- O motor de ICMS-ST usa os dois: a UF da a aliquota interna; contribuinte define se ha ST na venda.
-- Guarda so o que esta impresso na nota (dado de entrada). Idempotente.
BEGIN;

ALTER TABLE erp.documento_fiscal ADD COLUMN IF NOT EXISTS uf_destino char(2);
ALTER TABLE erp.documento_fiscal ADD COLUMN IF NOT EXISTS ind_ie_destinatario smallint
    CHECK (ind_ie_destinatario IS NULL OR ind_ie_destinatario IN (1, 2, 9));

COMMENT ON COLUMN erp.documento_fiscal.uf_destino IS 'UF do destinatario impressa na NF-e';
COMMENT ON COLUMN erp.documento_fiscal.ind_ie_destinatario IS 'indIEDest da NF-e: 1 contribuinte, 2 isento, 9 nao contribuinte';

COMMIT;
