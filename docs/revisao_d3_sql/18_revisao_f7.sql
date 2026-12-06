-- D3 · SQL 18: revisão do roteiro de fechamento de 02/2026 (F7, P8, Doc 07).
-- Preenche situação, divergência, causa, impacto, responsável, prazo e evidência dos 7 passos.
-- Sem valores digitados: os números (devido × declarado × pago) saem do motor na página F7 e no Doc 07.
-- Fonte das afirmações: estações F1–F6 (D3_REGISTRO_REVISAO.md) e o acervo de PDFs de 02 e 03/2026 (conferido por listagem).
-- Rodar UMA vez. Se rodar de novo, a trava para com "já aplicado" e nada é gravado.
-- O status fica pendente_revisao: a homologação é feita na tela, pela RT.
-- Redigido com apoio de IA (Claude).
BEGIN;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM erp.fechamento_fiscal_etapa
              WHERE chave LIKE 'fech:d3:02-2026:%' AND (situacao <> 'pendente' OR coalesce(divergencia_texto, '') <> '')) THEN
    RAISE EXCEPTION 'SQL 18 já aplicado (os passos de 02/2026 já foram revistos). Não rode de novo.';
  END IF;
  IF (SELECT count(*) FROM erp.fechamento_fiscal_etapa WHERE chave LIKE 'fech:d3:02-2026:%') <> 7 THEN
    RAISE EXCEPTION 'Esperados 7 passos de 02/2026.';
  END IF;
END $$;

UPDATE erp.fechamento_fiscal_etapa f
   SET situacao = v.situacao, divergencia_texto = v.diverg, causa = v.causa, impacto = v.impacto,
       responsavel = v.resp, prazo_texto = v.prazo, evidencia_ref = v.evid, atualizado_em = now()
  FROM (VALUES
  (1, 'com_divergencia',
   'Regime, CRT 1, CNAE e estabelecimentos conferem (F1 homologada). No cadastro de produtos, a origem dos pneus diz "Singapura/China", mas o exportador das DIs é da Índia (NF-04); o pneu PN-8018 não tem ficha (NF-05); a razão social ainda tem "ME" com receita de 12 meses de EPP (V-05).',
   'Cadastro de produtos não atualizado depois da troca de fornecedor; nome empresarial não alterado na mudança de porte.',
   'Origem errada pode levar a erro de antidumping e de CST/origem na NF-e; o "ME" é falha formal (não muda tributo).',
   'Grupo G07 (cadastro); aprovação da RT',
   'Corrigir origem e ficha do produto antes da próxima NF-e; nome empresarial na próxima alteração contratual.',
   'F1 (Doc 01); F3 (Doc 03); achados NF-04, NF-05 (F4) e V-05 (F6)'),
  (2, 'concluida',
   'Sem divergência. Documentos do mês no acervo: NF-e de saída, DI 26/0001505-3 com extrato, débito e NF-e de entrada, DARE de ICMS-importação, PGDAS-D e DAS, DARE de ST, GNRE DF e ES, cada guia com comprovante de pagamento.',
   'Os erros da importação antiga de dados (empresa, partes, datas) foram corrigidos pelos SQL 15 e 15b.',
   'Nenhum para o mês. Limitação: a NF-e de entrada não tem CFOP/CST por item no banco; a F5 calcula pela DI.',
   'Grupo G07',
   'Concluído.',
   'Acervo 2026-02 e 2026-03 (Movimentação e NFe_emitidas); SQL 15 e 15b; F4 (Doc 04)'),
  (3, 'concluida',
   'Sem divergência no faturamento: a receita das NF-e de saída é igual à receita declarada no PGDAS-D (conferido de janeiro a julho). A conciliação com o extrato bancário não entra no fiscal: o pilar Contabilidade não tem dados no D3.',
   'Não se aplica.',
   'Nenhum no fiscal. A conciliação bancária fica para o D4 (contábil).',
   'Grupo G07',
   'Conciliação bancária: entrega do D4 (14/12/2026).',
   'F6 (Doc 06, Tabela F6.3); página F7, pilar Faturamento'),
  (4, 'com_divergencia',
   'Três diferenças entre o devido (motor) e o pago: (a) ICMS-importação da DI 26/0001505-3 a menor: base sem PIS/Cofins-importação (NF-01) e PIS/Cofins com alíquota antiga (IMP-01); (b) DAS só pelo Anexo I: a revenda de importados vai para o Anexo II (V-03); (c) ICMS-ST interestadual retido pela MVA ajustada, quando o optante usa a MVA original (V-01).',
   '(a) premissa da guia "a confirmar" e Lei 10.865/2004 sem a redação da Lei 13.137/2015; (b) importador tratado como comerciante, não como equiparado a industrial; (c) parâmetro de MVA de contribuinte normal.',
   '(a) e (b) tributo a menor: risco de autuação com multa de ofício; (c) ST cobrada a maior do cliente: direito a restituição e risco comercial. Valores na conciliação da página F7.',
   'Contadora RT (validação com o professor)',
   'Recalcular no motor antes de retificar (passo 5) e pagar a diferença (passo 6).',
   'F4 (NF-01), F5 (IMP-01, IMP-02; Doc 05), F6 (V-01, V-03; Doc 06); Doc 10 (dúvidas IPI e monofásico)'),
  (5, 'com_divergencia',
   'O PGDAS-D de 02/2026 foi transmitido (recibo no acervo), mas sem segregar a revenda de importados no Anexo II. A DeSTDA consta como obrigatória no inventário (F2), mas o acervo não traz recibo de DeSTDA de nenhum mês.',
   'Segregação de receitas não aplicada (V-03); DeSTDA sem evidência de entrega.',
   'PGDAS-D a retificar; DeSTDA não comprovada sujeita a multa por atraso.',
   'Contadora RT',
   'PGDAS-D retificadora e DeSTDA (prazo legal: dia 20 do mês seguinte; Ajuste SINIEF 12/2015): regularizar até a entrega do D4 (14/12/2026).',
   'F2 (inventário: PGDAS-D, DeSTDA); acervo 2026-03 (PGDAS-D DAS246447); V-03 (Doc 06)'),
  (6, 'com_divergencia',
   'Todas as guias do mês têm comprovante: DAS (vence 20/03), DARE de ICMS-importação (13/02), DARE de ST (10/03), GNRE DF e ES. Os valores pagos de DAS e ICMS-importação ficam abaixo do devido pelo motor; o ST pago nas GNRE fica acima (passo 4). Não há DARF de IPI de 02/2026, embora haja nos outros meses de 12/2025 a 07/2026.',
   'As do passo 4. O DARF de IPI é indevido para o optante (o IPI entra no DAS, Anexo II); a falta em fevereiro só quebra o padrão do caso.',
   'DAS e DARE complementares com juros e multa de mora (denúncia espontânea, CTN art. 138). DARF de IPI dos outros meses: pedido de restituição.',
   'Contadora RT; pagamento pelos sócios',
   'Guias complementares junto com a retificação do passo 5 (até 14/12/2026).',
   'Página F7 (conciliação por tributo); guias DAS246447, DARE187550, DARE770216, GNRE DF/ES de 02/2026; V-03 (Doc 06)'),
  (7, 'em_andamento',
   'Memórias de cálculo, guias e comprovantes estão ligados às obrigações nas estações F4–F6. Falta arquivar as retificações e as guias complementares dos passos 5 e 6.',
   'Regularizações ainda não feitas.',
   'Sem elas, o fechamento de 02/2026 não pode ser dado como encerrado.',
   'Grupo G07',
   'Encerrar com a entrega do D4 (14/12/2026).',
   'Docs 04 a 07; auditoria.vw_pendencias_quarentena (D3)')
  ) AS v(passo, situacao, diverg, causa, impacto, resp, prazo, evid)
 WHERE f.chave = 'fech:d3:02-2026:' || v.passo;

DO $$
BEGIN
  IF (SELECT count(*) FROM erp.fechamento_fiscal_etapa
       WHERE chave LIKE 'fech:d3:02-2026:%' AND coalesce(divergencia_texto, '') <> '' AND status_validacao = 'pendente_revisao') <> 7 THEN
    RAISE EXCEPTION 'Esperados 7 passos revistos; nada foi gravado.';
  END IF;
END $$;

SELECT passo, titulo, situacao, responsavel FROM erp.fechamento_fiscal_etapa
 WHERE chave LIKE 'fech:d3:02-2026:%' ORDER BY passo;

COMMIT;
