-- D3 · F5 — Reprocessamento de erp.di_adicao a partir dos PDFs de Extrato-DI.
-- Gerado por: python -m sistema.erp.extrair_di
-- Arquivos-fonte: G021_2026-02-13_DI423697_01_Extrato-DI.pdf, G039_2026-04-22_DI898380_01_Extrato-DI.pdf, G043_2026-06-23_DI957961_01_Extrato-DI.pdf, G032_2026-08-19_DI557533_01_Extrato-DI.pdf
-- Alíquotas (II, IPI, PIS-Imp., COFINS-Imp.) e taxa Siscomex registradas apenas em comentários.
BEGIN;

-- DI 26/0001505-3 (G021_2026-02-13_DI423697_01_Extrato-DI.pdf) | PIS-Imp. 2,00% | COFINS-Imp. 9,50% | Siscomex R$ 291,62
DELETE FROM erp.di_adicao WHERE di_id = (SELECT id FROM erp.di WHERE numero_di = '26/0001505-3');
-- Adição 001 | NCM 4011.40.00 (pneus novos de borracha para motocicletas) | II 14,40% | IPI 15,00%
INSERT INTO erp.di_adicao (chave, di_id, numero_adicao, ncm, valor_aduaneiro_centavos, ii_centavos, ipi_centavos, pis_imp_centavos, cofins_imp_centavos)
SELECT 'nrm:di_ad:pdf:26/0001505-3:001', id, '001', '4011.40.00', 23133822, 3331270, 3969764, 462676, 2197713
  FROM erp.di
 WHERE numero_di = '26/0001505-3';
-- Adição 002 | NCM 4013.90.00 (câmaras de ar de borracha (motocicletas)) | II 16,00% | IPI 9,75%
INSERT INTO erp.di_adicao (chave, di_id, numero_adicao, ncm, valor_aduaneiro_centavos, ii_centavos, ipi_centavos, pis_imp_centavos, cofins_imp_centavos)
SELECT 'nrm:di_ad:pdf:26/0001505-3:002', id, '002', '4013.90.00', 3259105, 521457, 368605, 65182, 309615
  FROM erp.di
 WHERE numero_di = '26/0001505-3';

-- DI 26/0001562-4 (G039_2026-04-22_DI898380_01_Extrato-DI.pdf) | PIS-Imp. 2,00% | COFINS-Imp. 9,50% | Siscomex R$ 291,62
DELETE FROM erp.di_adicao WHERE di_id = (SELECT id FROM erp.di WHERE numero_di = '26/0001562-4');
-- Adição 001 | NCM 4011.40.00 (pneus novos de borracha para motocicletas) | II 14,40% | IPI 15,00%
INSERT INTO erp.di_adicao (chave, di_id, numero_adicao, ncm, valor_aduaneiro_centavos, ii_centavos, ipi_centavos, pis_imp_centavos, cofins_imp_centavos)
SELECT 'nrm:di_ad:pdf:26/0001562-4:001', id, '001', '4011.40.00', 21988882, 3166399, 3773292, 439778, 2088944
  FROM erp.di
 WHERE numero_di = '26/0001562-4';
-- Adição 002 | NCM 4013.90.00 (câmaras de ar de borracha (motocicletas)) | II 16,00% | IPI 9,75%
INSERT INTO erp.di_adicao (chave, di_id, numero_adicao, ncm, valor_aduaneiro_centavos, ii_centavos, ipi_centavos, pis_imp_centavos, cofins_imp_centavos)
SELECT 'nrm:di_ad:pdf:26/0001562-4:002', id, '002', '4013.90.00', 2634967, 421595, 298015, 52699, 250322
  FROM erp.di
 WHERE numero_di = '26/0001562-4';

-- DI 26/0001585-5 (G043_2026-06-23_DI957961_01_Extrato-DI.pdf) | PIS-Imp. 2,00% | COFINS-Imp. 9,50% | Siscomex R$ 291,62
DELETE FROM erp.di_adicao WHERE di_id = (SELECT id FROM erp.di WHERE numero_di = '26/0001585-5');
-- Adição 001 | NCM 4011.40.00 (pneus novos de borracha para motocicletas) | II 14,40% | IPI 15,00%
INSERT INTO erp.di_adicao (chave, di_id, numero_adicao, ncm, valor_aduaneiro_centavos, ii_centavos, ipi_centavos, pis_imp_centavos, cofins_imp_centavos)
SELECT 'nrm:di_ad:pdf:26/0001585-5:001', id, '001', '4011.40.00', 19541387, 2813960, 3353302, 390828, 1856432
  FROM erp.di
 WHERE numero_di = '26/0001585-5';
-- Adição 002 | NCM 4013.90.00 (câmaras de ar de borracha (motocicletas)) | II 16,00% | IPI 9,75%
INSERT INTO erp.di_adicao (chave, di_id, numero_adicao, ncm, valor_aduaneiro_centavos, ii_centavos, ipi_centavos, pis_imp_centavos, cofins_imp_centavos)
SELECT 'nrm:di_ad:pdf:26/0001585-5:002', id, '002', '4013.90.00', 2616270, 418603, 295900, 52325, 248546
  FROM erp.di
 WHERE numero_di = '26/0001585-5';

-- DI 26/0001619-6 (G032_2026-08-19_DI557533_01_Extrato-DI.pdf) | PIS-Imp. 2,00% | COFINS-Imp. 9,50% | Siscomex R$ 291,62
DELETE FROM erp.di_adicao WHERE di_id = (SELECT id FROM erp.di WHERE numero_di = '26/0001619-6');
-- Adição 001 | NCM 4011.40.00 (pneus novos de borracha para motocicletas) | II 14,40% | IPI 15,00%
INSERT INTO erp.di_adicao (chave, di_id, numero_adicao, ncm, valor_aduaneiro_centavos, ii_centavos, ipi_centavos, pis_imp_centavos, cofins_imp_centavos)
SELECT 'nrm:di_ad:pdf:26/0001619-6:001', id, '001', '4011.40.00', 34309778, 4940608, 5887558, 686196, 3259429
  FROM erp.di
 WHERE numero_di = '26/0001619-6';
-- Adição 002 | NCM 4013.90.00 (câmaras de ar de borracha (motocicletas)) | II 16,00% | IPI 9,75%
INSERT INTO erp.di_adicao (chave, di_id, numero_adicao, ncm, valor_aduaneiro_centavos, ii_centavos, ipi_centavos, pis_imp_centavos, cofins_imp_centavos)
SELECT 'nrm:di_ad:pdf:26/0001619-6:002', id, '002', '4013.90.00', 2827449, 452392, 319784, 56549, 268608
  FROM erp.di
 WHERE numero_di = '26/0001619-6';

-- Conferência para revisão:
SELECT d.numero_di,
       a.numero_adicao,
       a.ncm,
       a.valor_aduaneiro_centavos,
       a.ii_centavos,
       a.ipi_centavos,
       a.pis_imp_centavos,
       a.cofins_imp_centavos
  FROM erp.di_adicao a
  JOIN erp.di d ON d.id = a.di_id
 ORDER BY d.numero_di, a.numero_adicao;

COMMIT;
