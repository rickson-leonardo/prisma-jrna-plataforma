-- D3 · F6 (vendas): parâmetros do ICMS-ST. Rodar DEPOIS da migração 013_nfe_destino.sql. Tudo ou nada.
-- Categorias: MVA em 'icms_st_mva'; alíquotas em 'icms' (lista fixa da coluna categoria).
-- Só dados de entrada (MVA e alíquotas). O ST devido, a diferença e os totais são calculados pelo motor
-- (motor_fiscal.calcular_st_item / conferir_st_vendas), nunca gravados aqui.
-- Ponto de partida: os valores impressos nas próprias NF-e do caso (material didático).
-- Ficam 'pendente_revisao': a contadora confere cada um na fonte e homologa com justificativa.
-- Redigido com apoio de IA (Claude). Idempotente.
BEGIN;

INSERT INTO erp.parametro_legal
    (chave, empresa_id, vigencia, categoria, ordem, codigo, descricao, aliquota_micro,
     norma_citada, link_oficial, data_consulta, regra_texto, origem_registro, status_validacao, apontamento_auditoria)
VALUES
 ('par:d3:st:mva:40114000', NULL, '2026', 'icms_st_mva', 1, 'MVA:4011.40.00', 'MVA original — pneus novos para motocicletas', 320000,
  'Convênio ICMS 142/2018, cl. 11ª, § 1º (remetente do Simples Nacional aplica a MVA original) e Anexo de pneumáticos', NULL, DATE '2026-12-05',
  'BC-ST = (valor do item + IPI) × (1 + MVA). Optante do Simples não usa MVA ajustada.', 'usuario', 'pendente_revisao',
  'MVA lida nas vendas internas (GO) das NF-e do caso. Conferir no anexo de pneumáticos do Convênio 142/2018 ou no protocolo aplicável.'),
 ('par:d3:st:mva:40139000', NULL, '2026', 'icms_st_mva', 2, 'MVA:4013.90.00', 'MVA original — câmaras de ar', 450000,
  'Convênio ICMS 142/2018, cl. 11ª, § 1º (remetente do Simples Nacional aplica a MVA original) e Anexo de pneumáticos', NULL, DATE '2026-12-05',
  'BC-ST = (valor do item + IPI) × (1 + MVA). Optante do Simples não usa MVA ajustada.', 'usuario', 'pendente_revisao',
  'MVA lida nas vendas internas (GO) das NF-e do caso. Conferir na fonte.'),
 ('par:d3:st:aliq_int:go', NULL, '2026', 'icms', 3, 'ALIQ_INTERNA:GO', 'Alíquota interna — Goiás', 190000,
  'Lei estadual (GO) nº 22.460/2023: alíquota interna geral de 19% desde 01/04/2024', NULL, DATE '2026-12-05',
  'ST = BC-ST × alíquota interna do destino − ICMS próprio.', 'usuario', 'pendente_revisao', NULL),
 ('par:d3:st:aliq_int:df', NULL, '2026', 'icms', 4, 'ALIQ_INTERNA:DF', 'Alíquota interna — Distrito Federal', 200000,
  'RICMS-DF (alíquota interna geral)', NULL, DATE '2026-12-05',
  'ST = BC-ST × alíquota interna do destino − ICMS próprio.', 'usuario', 'pendente_revisao',
  'Alíquota impressa nas NF-e para o DF. Conferir a lei distrital vigente em 2026.'),
 ('par:d3:st:aliq_int:es', NULL, '2026', 'icms', 5, 'ALIQ_INTERNA:ES', 'Alíquota interna — Espírito Santo', 170000,
  'RICMS-ES (alíquota interna geral)', NULL, DATE '2026-12-05',
  'ST = BC-ST × alíquota interna do destino − ICMS próprio.', 'usuario', 'pendente_revisao',
  'Alíquota impressa nas NF-e para o ES. Conferir no RICMS-ES vigente em 2026.'),
 ('par:d3:st:aliq_int:mg', NULL, '2026', 'icms', 6, 'ALIQ_INTERNA:MG', 'Alíquota interna — Minas Gerais', 180000,
  'RICMS-MG (alíquota interna geral)', NULL, DATE '2026-12-05',
  'ST = BC-ST × alíquota interna do destino − ICMS próprio.', 'usuario', 'pendente_revisao',
  'Alíquota impressa nas NF-e para MG. Conferir no RICMS-MG vigente em 2026.'),
 ('par:d3:st:aliq_inter:importado', NULL, '2026', 'icms', 7, 'ALIQ_INTERESTADUAL:IMPORTADO', 'Alíquota interestadual — mercadoria importada', 40000,
  'Resolução do Senado Federal nº 13/2012; Convênio ICMS 142/2018, cl. 13ª, § 1º (dedução do ICMS próprio)', NULL, DATE '2026-12-05',
  'Na venda interestadual de importado, o ICMS próprio deduzido do ST usa 4%. Na venda interna (GO), usa a alíquota interna.', 'usuario', 'pendente_revisao', NULL)
ON CONFLICT (chave) DO NOTHING;

SELECT codigo, aliquota_micro / 10000.0 AS pct, status_validacao
  FROM erp.parametro_legal WHERE empresa_id IS NULL AND codigo ~ '^(MVA|ALIQ_INTERNA|ALIQ_INTERESTADUAL):' ORDER BY ordem;

COMMIT;
