-- D3 · F5 (importação): alíquotas por NCM. Rodar DEPOIS do 04_f5_reprocessar_dis.sql. Tudo ou nada.
-- Ponto de partida: as alíquotas DECLARADAS na DI 26/0001505-3 e na NF-e de entrada (material didático do caso).
-- Ficam 'pendente_revisao': a contadora confere cada uma na fonte oficial (TEC para II, TIPI para IPI,
-- Lei 10.865/2004 para PIS/Cofins-Importação, RCTE-GO para o ICMS) e registra divergência se houver.
-- Redigido com apoio de IA (Claude). Idempotente.
BEGIN;

INSERT INTO erp.parametro_legal
    (chave, empresa_id, vigencia, categoria, ordem, codigo, descricao, aliquota_micro,
     norma_citada, link_oficial, data_consulta, regra_texto, origem_registro, status_validacao, apontamento_auditoria)
VALUES
 ('par:d3:imp:ii:40114000', NULL, '2026', 'ii', 1, '4011.40.00', 'II — pneus novos para motocicletas', 144000,
  'TEC (Resolução Gecex vigente); alíquota declarada na DI 26/0001505-3', NULL, NULL,
  'II = valor aduaneiro × alíquota.', 'usuario', 'pendente_revisao',
  'Alíquota tirada da DI do caso (14,40%). Conferir na TEC vigente e registrar a fonte.'),
 ('par:d3:imp:ii:40139000', NULL, '2026', 'ii', 2, '4013.90.00', 'II — câmaras de ar de borracha', 160000,
  'TEC (Resolução Gecex vigente); alíquota declarada na DI 26/0001505-3', NULL, NULL,
  'II = valor aduaneiro × alíquota.', 'usuario', 'pendente_revisao', 'Alíquota tirada da DI do caso. Conferir na TEC.'),
 ('par:d3:imp:ipi:40114000', NULL, '2026', 'ipi', 3, '4011.40.00', 'IPI-importação — pneus para motocicletas', 150000,
  'TIPI (Decreto nº 11.158/2022 e alterações); alíquota declarada na DI', NULL, NULL,
  'IPI = (valor aduaneiro + II) × alíquota.', 'usuario', 'pendente_revisao', 'Conferir na TIPI vigente.'),
 ('par:d3:imp:ipi:40139000', NULL, '2026', 'ipi', 4, '4013.90.00', 'IPI-importação — câmaras de ar', 97500,
  'TIPI (Decreto nº 11.158/2022 e alterações); alíquota declarada na DI', NULL, NULL,
  'IPI = (valor aduaneiro + II) × alíquota.', 'usuario', 'pendente_revisao', 'Conferir na TIPI vigente.'),
 ('par:d3:imp:pis:40114000', NULL, '2026', 'pis_cofins_imp', 5, 'PIS:4011.40.00', 'PIS/Pasep-Importação — pneus', 20000,
  'Lei nº 10.865/2004, art. 8º; alíquota declarada na DI (2,00%)', 'https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l10.865.htm', NULL,
  'PIS-Importação = valor aduaneiro × alíquota.', 'usuario', 'pendente_revisao',
  'A DI didática usa 2,00%. Conferir a regra geral e a alíquota específica de pneus (art. 8º, §9º).'),
 ('par:d3:imp:cofins:40114000', NULL, '2026', 'pis_cofins_imp', 6, 'COFINS:4011.40.00', 'Cofins-Importação — pneus', 95000,
  'Lei nº 10.865/2004, art. 8º; alíquota declarada na DI (9,50%)', 'https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l10.865.htm', NULL,
  'Cofins-Importação = valor aduaneiro × alíquota.', 'usuario', 'pendente_revisao',
  'A DI didática usa 9,50%. Conferir a regra geral e a alíquota específica de pneus (art. 8º, §9º).'),
 ('par:d3:imp:pis:40139000', NULL, '2026', 'pis_cofins_imp', 7, 'PIS:4013.90.00', 'PIS/Pasep-Importação — câmaras', 20000,
  'Lei nº 10.865/2004, art. 8º; alíquota declarada na DI (2,00%)', 'https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l10.865.htm', NULL,
  'PIS-Importação = valor aduaneiro × alíquota.', 'usuario', 'pendente_revisao', 'Conferir.'),
 ('par:d3:imp:cofins:40139000', NULL, '2026', 'pis_cofins_imp', 8, 'COFINS:4013.90.00', 'Cofins-Importação — câmaras', 95000,
  'Lei nº 10.865/2004, art. 8º; alíquota declarada na DI (9,50%)', 'https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l10.865.htm', NULL,
  'Cofins-Importação = valor aduaneiro × alíquota.', 'usuario', 'pendente_revisao', 'Conferir.'),
 ('par:d3:imp:icms:go', NULL, '2026', 'icms', 9, 'GO_IMPORTACAO', 'ICMS-importação em GO (cálculo "por dentro")', 190000,
  'RCTE-GO (Decreto nº 4.852/1997), alíquota interna; alíquota usada na NF-e de entrada do caso (19,00%)', NULL, NULL,
  'Base = (VA + II + IPI + PIS + Cofins + despesas aduaneiras) ÷ (1 − alíquota); ICMS = base × alíquota.', 'usuario', 'pendente_revisao',
  'A NF-e do caso informa base R$ 439.556,01 e ICMS R$ 83.515,64: o motor recalcula e mostra a diferença.')
ON CONFLICT (chave) DO NOTHING;

SELECT categoria, codigo, aliquota_micro / 10000.0 AS aliquota_pct, status_validacao
  FROM erp.parametro_legal WHERE empresa_id IS NULL AND categoria IN ('ii','ipi','pis_cofins_imp','icms') ORDER BY ordem;

COMMIT;
