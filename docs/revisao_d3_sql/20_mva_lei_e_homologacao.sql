-- D3 · SQL 20: MVA do pneu de moto pela lei (32% → 60%), textos que dependiam dela, conclusão do Doc 06 e homologação.
-- Por quê: as NF-e do caso partem de MVA de 32%, que na tabela legal é a de pneus de caminhão e ônibus (CEST 16.002.00).
-- Para pneus de motocicleta (CEST 16.003.00) a lei dá 60%: RCTE-GO, Anexo VIII, Apêndice II, item 3.0 (Decreto 10.799/2025)
-- e RICMS-MG/2023, Anexo VII, Parte 2, item 16.003.00. Decisão do grupo (06/12/2026): o caso tem erros propositais;
-- a plataforma segue a lei. O motor recalcula o ST sozinho com o novo parâmetro (F6.4 e F7.3); nenhum valor é digitado.
-- Também: DIFAL com a fonte certa (ADI 5469 / Tema 1093), passos 4 e 6 da F7 corrigidos, dúvidas 2 e 3, régua.
-- Homologa os 36 itens pendentes do D3 (7 parâmetros, 1 obrigação, 2 consultas, 7 passos, 19 notas) com justificativa.
-- Rodar UMA vez. Se rodar de novo, a trava para com "já aplicado" e nada é gravado.
-- Redigido com apoio de IA (Claude).
BEGIN;

DO $$
BEGIN
  IF (SELECT aliquota_micro FROM erp.parametro_legal WHERE chave = 'par:d3:st:mva:40114000') <> 320000 THEN
    RAISE EXCEPTION 'SQL 20 já aplicado (a MVA do pneu já não é 32%%). Não rode de novo.';
  END IF;
  IF (SELECT count(*) FROM auditoria.vw_pendencias_quarentena WHERE dossie = 'D3' AND status_validacao = 'pendente_revisao') <> 36 THEN
    RAISE EXCEPTION 'Esperados 36 itens pendentes no D3.';
  END IF;
END $$;

-- 1) Parâmetros de ICMS-ST (7)
UPDATE erp.parametro_legal SET
  aliquota_micro = 600000,
  norma_citada = 'RCTE-GO, Anexo VIII, Apêndice II, item 3.0 (redação do Decreto 10.799/2025) e RICMS-MG/2023, Anexo VII, Parte 2, item 16.003.00: MVA original de 60% para pneus novos de motocicleta. Optante do Simples usa a MVA original (Conv. ICMS 142/2018, cl. 11ª, § 1º).',
  link_oficial = 'https://appasp.economia.go.gov.br/Legislacao/arquivos/Decretos/D_10799.htm',
  data_consulta = DATE '2026-12-06',
  apontamento_auditoria = 'As NF-e do caso usam 32%, que é a MVA de pneus de caminhão e ônibus (16.002.00): erro do caso, corrigido pela lei. GO e MG conferidos nas tabelas oficiais; DF e ES seguem o mesmo convênio (102/2017) e não foram conferidos na legislação local.',
  status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Conferido em 06/12/2026 nas tabelas de GO e MG (60%). Substitui os 32% lidos nas notas (PR-D3-04 revista).',
  atualizado_em = now()
 WHERE chave = 'par:d3:st:mva:40114000';

UPDATE erp.parametro_legal SET
  norma_citada = 'RICMS-MG/2023, Anexo VII, Parte 2, item 16.008.00: MVA original de 45% para câmaras de ar. Optante do Simples usa a MVA original (Conv. ICMS 142/2018, cl. 11ª, § 1º).',
  link_oficial = 'https://www.fazenda.mg.gov.br/empresas/legislacao_tributaria/ricms2023/anexovii2023.pdf',
  data_consulta = DATE '2026-12-06',
  apontamento_auditoria = 'Igual ao valor das NF-e do caso.',
  status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Conferido em 06/12/2026 na tabela oficial de MG (45%).',
  atualizado_em = now()
 WHERE chave = 'par:d3:st:mva:40139000';

UPDATE erp.parametro_legal p SET
  status_validacao = 'homologado_contadora', data_consulta = DATE '2026-12-06', atualizado_em = now(),
  norma_citada = v.norma, justificativa_contadora = v.just
  FROM (VALUES
  ('par:d3:st:aliq_int:go', 'Lei estadual (GO) nº 22.460/2023: alíquota interna geral de 19% desde 01/04/2024', 'Mesma alíquota homologada na F5 (ICMS-importação).'),
  ('par:d3:st:aliq_int:df', 'Legislação do DF: alíquota interna geral de 20% (antes 18%)', 'Conferido em 06/12/2026 em fonte secundária; igual ao das NF-e.'),
  ('par:d3:st:aliq_int:es', 'RICMS-ES: alíquota interna geral de 17%', 'Conferido em 06/12/2026 em fonte secundária; igual ao das NF-e.'),
  ('par:d3:st:aliq_int:mg', 'RICMS-MG/2023: alíquota interna geral de 18%', 'Conferido em 06/12/2026; igual ao das NF-e.'),
  ('par:d3:st:aliq_inter:importado', 'Resolução do Senado Federal nº 13/2012 (4% para importado); Convênio ICMS 142/2018, cl. 13ª, § 1º (dedução do ICMS próprio)', 'Regra nacional; igual à das NF-e.')
  ) AS v(chave, norma, just)
 WHERE p.chave = v.chave;

-- 2) DIFAL: fonte certa e risco declarado
UPDATE erp.obrigacao_fiscal SET
  justificativa_aplicabilidade = 'O STF afastou a cobrança do DIFAL do optante do Simples como remetente em venda a não contribuinte: a liminar da ADI 5464 (2016) suspendeu a cláusula nona do Conv. ICMS 93/2015, e o julgamento de 2021 (ADI 5469 e RE 1.287.019, Tema 1093) declarou a cláusula inconstitucional com efeito desde 2016. A LC 190/2022 e o Conv. ICMS 236/2021 não trataram do Simples. Risco: há relatos de estados que cobram. A empresa pagou DIFAL nessas vendas: valor a pedir de volta (Doc 06, V-04).',
  fonte_normativa = 'STF, ADI 5469 e RE 1.287.019 (Tema 1093), julgados em 24/02/2021; ADI 5464 (liminar de 2016); LC nº 190/2022; Convênio ICMS 236/2021',
  link_oficial = 'https://noticias.stf.jus.br/?p=52608',
  data_consulta = DATE '2026-12-06',
  apontamento_auditoria = 'Tese dominante a favor do optante; risco de cobrança estadual registrado.',
  status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Conferido em 06/12/2026 nas notícias oficiais do STF e na LC 190/2022. Mantido "não se aplica", com risco declarado.',
  atualizado_em = now()
 WHERE chave = 'ob:d3:difal';

-- GNRE-ST: o achado V-01 mudou de sentido
UPDATE erp.obrigacao_fiscal SET
  justificativa_aplicabilidade = 'GNREs pagas para DF, MG e ES; a Carta dos Sócios diz não saber se há inscrição de substituto nesses estados. A F6 achou o ST calculado a partir da MVA de pneu de caminhão (32%) em vez da de moto (60%) e, nas interestaduais, com MVA ajustada, que o optante não usa (Conv. ICMS 142/2018, cl. 11ª, § 1º): ST retido a menor (Doc 06, V-01). Notas para o ES sem ST retida (V-02).',
  atualizado_em = now()
 WHERE chave = 'ob:d3:gnre-st';

-- 3) Consultas: PR-D3-04 revista, Risco 2 corrigido, Dúvidas 2 e 3 homologadas como perguntas
UPDATE erp.consulta_normativa SET
  enunciado = 'Premissa PR-D3-04 — MVA e alíquotas do ICMS-ST pela lei, não pelas NF-e do caso.',
  resposta_autoral = 'O caso não traz tabela de MVA, e as NF-e partem de 32% para o pneu de moto, que é a MVA de pneus de caminhão e ônibus. Pela lei, a MVA original é 60% para pneu de moto e 45% para câmara (RCTE-GO e RICMS-MG). Alíquotas internas: GO 19%, DF 20%, ES 17%, MG 18%; interestadual de importado 4%. Os valores da lei são os parâmetros do motor; os das notas viram achado (V-01).',
  norma_citada = 'RCTE-GO, Anexo VIII, Ap. II (Decreto 10.799/2025); RICMS-MG/2023, Anexo VII, Parte 2, itens 16.003.00 e 16.008.00; Convênio ICMS 142/2018, cl. 11ª, § 1º; Resolução do Senado Federal nº 13/2012',
  link_oficial = 'https://www.fazenda.mg.gov.br/empresas/legislacao_tributaria/ricms2023/anexovii2023.pdf',
  data_acesso = DATE '2026-12-06',
  impacto_se_alterada = 'Com outra MVA ou alíquota, mudam o ST devido e os achados V-01 e V-02 (Doc 06) e a conciliação da F7.',
  justificativa_contadora = 'Revista em 06/12/2026: a MVA passa a vir da lei (60%), não da nota (32%).',
  atualizado_em = now()
 WHERE chave = 'cons:d3:f6:q12';

UPDATE erp.consulta_normativa SET
  resposta_autoral = 'Sem inscrição em DF, MG e ES, o ICMS-ST tem de ser pago por GNRE antes de cada saída. GNRE paga a menor ou depois da saída gera autuação na UF de destino e retenção de mercadoria em barreira fiscal. A revisão da F6 mostrou o risco na prática: ST calculado a partir da MVA de pneu de caminhão e, nas interestaduais, com MVA ajustada (retido a menor no total), e notas para o ES sem ST retida. Achados V-01 e V-02 do Doc 06.',
  atualizado_em = now()
 WHERE chave = 'cons:d3:p10:q05';

UPDATE erp.consulta_normativa SET status_validacao = 'homologado_contadora', atualizado_em = now(),
  justificativa_contadora = 'Pergunta registrada para validação coletiva com o professor; a resposta continua como hipótese (Aula 17, slide 37).'
 WHERE chave IN ('cons:d3:p10:q07', 'cons:d3:p10:q08');

-- 4) F7: passos 4 e 6 corrigidos; os 7 passos homologados
UPDATE erp.fechamento_fiscal_etapa SET
  divergencia_texto = 'Quatro diferenças entre o devido (motor) e o pago: (a) II, IPI, PIS e Cofins da DI 26/0001505-3 a menor: PIS/Cofins-importação com alíquota antiga (IMP-01); (b) ICMS-importação da mesma DI a menor: base sem PIS/Cofins-importação (NF-01) e com o PIS/Cofins errado (IMP-02); (c) DAS só pelo Anexo I: a revenda de importados vai para o Anexo II (V-03); (d) ICMS-ST a menor: as notas partem da MVA de pneu de caminhão (32%) em vez da de moto (60%) e, nas interestaduais, aplicam MVA ajustada, que o optante não usa (V-01).',
  causa = '(a) e (b) Lei 10.865/2004 sem a redação da Lei 13.137/2015 e premissa da guia "a confirmar"; (c) importador tratado como comerciante, não como equiparado a industrial; (d) linha errada da tabela de MVA e regra de contribuinte normal aplicada ao optante.',
  impacto = 'Tributo a menor em (a) a (d): risco de autuação com multa de ofício. Valores na conciliação da página F7 (Tabela F7.3).',
  atualizado_em = now()
 WHERE chave = 'fech:d3:02-2026:4';

UPDATE erp.fechamento_fiscal_etapa SET
  divergencia_texto = 'Todas as guias do mês têm comprovante: débito da DI no Siscomex, DARE de ICMS-importação (13/02), DAS (vence 20/03), DARE de ST (10/03), GNRE DF e ES. O pago fica abaixo do devido pelo motor nos tributos federais da DI, no ICMS-importação, no DAS e no ST (passo 4). Não há DARF de IPI de 02/2026 porque a empresa usou como crédito o IPI pago na DI, que cobriu o IPI destacado nas vendas do mês (Tabela F6.5).',
  causa = 'As do passo 4. O optante não tem crédito de IPI (LC 123/2006, art. 23); pela posição do grupo, o IPI da revenda entra no DAS, Anexo II (V-03).',
  impacto = 'Guias complementares (DARF/Siscomex, DARE, DAS e ST) com juros e multa de mora (denúncia espontânea, CTN art. 138). DARF de IPI dos outros meses: pedido de restituição.',
  atualizado_em = now()
 WHERE chave = 'fech:d3:02-2026:6';

UPDATE erp.fechamento_fiscal_etapa f SET status_validacao = 'homologado_contadora', atualizado_em = now(),
  justificativa_contadora = v.just
  FROM (VALUES
  (1, 'Divergências de cadastro conferidas com F1, F3 e F4 (NF-04, NF-05, V-05).'),
  (2, 'Documentos do mês conferidos no acervo de 02 e 03/2026, cada guia com comprovante.'),
  (3, 'Receita das NF-e igual à do PGDAS-D (F6, Tabela F6.3); banco fica para o D4.'),
  (4, 'Quatro diferenças conferidas com a Tabela F7.3 e as estações F4 a F6 (MVA pela lei, SQL 20).'),
  (5, 'PGDAS-D sem Anexo II e DeSTDA sem recibo no acervo: regularização registrada.'),
  (6, 'Guias e comprovantes conferidos; ausência do DARF de IPI explicada pela Tabela F6.5.'),
  (7, 'Pendências com responsável e prazo; encerramento junto com o D4.')
  ) AS v(passo, just)
 WHERE f.chave = 'fech:d3:02-2026:' || v.passo;

-- 5) Conclusão do Doc 06 (sem valores digitados: os números estão nas Tabelas F6.1 a F6.5)
INSERT INTO erp.documento_secao
    (chave, empresa_id, documento, ordem, codigo_secao, titulo, conteudo_md, origem_registro, status_validacao, justificativa_contadora, dossie)
SELECT 'sec:d3:06:conclusao', e.id, 'd3_06_vendas', 1, 'conclusao', 'Conclusão da conferência das vendas',
$md$O motor da plataforma recalculou as vendas de Goiânia a partir das 183 NF-e do acervo, do PGDAS-D e das guias pagas, com parâmetros conferidos na lei. Os valores devidos e as diferenças estão nas Tabelas F6.1 a F6.5.

| Nº | Achado | Fundamento |
|---|---|---|
| V-01 | ICMS-ST retido a menor. As notas partem da MVA de pneu de caminhão e ônibus (32%); para pneu de moto a lei dá 60%. Nas vendas para DF, ES e MG, várias notas ainda aplicam a MVA ajustada, que o optante não usa. | RCTE-GO, Anexo VIII, Ap. II; RICMS-MG/2023, Anexo VII, item 16.003.00; Conv. ICMS 142/2018, cl. 11ª, § 1º |
| V-02 | Duas notas para contribuinte do ES sem ST retida (NF 3273 e 3278). | Conv. ICMS 142/2018; Conv. ICMS 102/2017 |
| V-03 | IPI recolhido por DARF, com crédito do IPI da DI, e DAS só pelo Anexo I. O optante não tem crédito de IPI; a revenda de importados (importador equiparado a industrial) vai para o Anexo II. | LC 123/2006, arts. 18 e 23; RIPI, art. 9º, I |
| V-04 | DIFAL pago em vendas a não contribuinte de outra UF: indevido para o optante remetente, com risco de cobrança estadual. | STF, ADI 5469 e Tema 1093 (2021); ADI 5464 |
| V-05 | Falhas formais: CFOP 6.404 em notas de MG de junho, CST 04 e "ME" na razão social com receita de EPP. | Convênio SINIEF s/nº de 1970 (CFOP); Ajuste SINIEF 07/2005 (NF-e); LC 123/2006, art. 72 |

**Encaminhamento:** retificar o PGDAS-D com a segregação do Anexo II, recolher o ST e o DAS complementares, pedir a restituição do DARF de IPI e do DIFAL e corrigir a MVA no cadastro de produtos. A dúvida sobre o PIS/Cofins monofásico do importador optante segue aberta (Doc 09, Dúvida 2).$md$,
'usuario', 'homologado_contadora', 'Conclusão conferida com as Tabelas F6.1 a F6.5 e a revisão de 06/12/2026 (MVA pela lei).', 'D3'
  FROM erp.empresa e WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

-- 6) Régua: F-13 e F-15 com o texto novo; as 19 notas homologadas
UPDATE auditoria.avaliacao_conformidade av SET justificativa_sustentacao = v.just, atualizado_em = now()
  FROM auditoria.criterio_conformidade c, (VALUES
  ('F-13', 'ICMS-ST por item com a MVA da lei (60% para pneu de moto, não os 32% das notas), GNRE interestadual (V-01, V-02) e IPI do importador equiparado (V-03). Lacuna: o monofásico de PIS/Cofins fica como hipótese a validar, não como cálculo.'),
  ('F-15', 'Cada divergência com causa, impacto, responsável, prazo e evidência; achados novos do acervo registrados (uso do crédito de IPI da DI em 02/2026 e falta de recibo da DeSTDA).')
  ) AS v(cod, just)
 WHERE av.criterio_id = c.id AND c.codigo = v.cod AND c.dossie = 'D3' AND av.dossie = 'D3';

UPDATE auditoria.avaliacao_conformidade SET status_validacao = 'homologado_contadora', atualizado_em = now()
 WHERE dossie = 'D3' AND status_validacao = 'pendente_revisao' AND nota IS NOT NULL;

-- Conferência: nada pendente no D3 e a conclusão do Doc 06 gravada.
DO $$
BEGIN
  IF (SELECT count(*) FROM auditoria.vw_pendencias_quarentena WHERE dossie = 'D3' AND status_validacao <> 'homologado_contadora') <> 0 THEN
    RAISE EXCEPTION 'Ainda há itens do D3 sem homologação; nada foi gravado.';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM erp.documento_secao WHERE chave = 'sec:d3:06:conclusao') THEN
    RAISE EXCEPTION 'Conclusão do Doc 06 não gravada; nada foi gravado.';
  END IF;
END $$;

SELECT modulo, status_validacao, count(*) FROM auditoria.vw_pendencias_quarentena
 WHERE dossie = 'D3' GROUP BY 1, 2 ORDER BY 1, 2;

COMMIT;
