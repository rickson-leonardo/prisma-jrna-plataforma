-- D3 · F2 (inventário de obrigações) e F7 (roteiro de fechamento): dados de partida. Tudo ou nada.
-- Operação analisada: a de Goiânia (importação e revenda de pneus a GO, DF, MG e ES), conduzida pela Meia Ponte
-- segundo a Carta dos Sócios; os registros ficam sob a empresa do D3 (cliente Rota Sul).
-- Tudo 'pendente_revisao': propostas redigidas com apoio de IA (Claude) a partir das aulas 17 (slides 25–27) e 22
-- (slides 5, 16 e 22). Prazos e aplicabilidade a confirmar nas fontes oficiais (aula 17, slide 37). Idempotente.
BEGIN;

-- F2) Obrigações do Simples Nacional + importação + ICMS-ST interestadual. etapa_fluxo = fase da aula 17, slide 26.
INSERT INTO erp.obrigacao_fiscal
    (chave, empresa_id, ordem, codigo, nome, orgao, esfera, periodicidade, prazo_texto, condicao_obrigatoriedade,
     aplica_rota_sul, justificativa_aplicabilidade, raia_fluxo, etapa_fluxo, fonte_normativa, link_oficial,
     origem_registro, status_validacao)
SELECT 'ob:d3:' || lower(v.cod), e.id, v.ordem, v.cod, v.nome, v.orgao, v.esfera, v.per, v.prazo, v.cond, v.aplica, v.just,
       v.raia, v.etapa, v.fonte, v.link, 'usuario', 'pendente_revisao'
  FROM erp.empresa e
 CROSS JOIN (VALUES
  (1, 'DI-SISCOMEX', 'Registro da DI/DUIMP no Siscomex', 'Receita Federal (aduana)', 'aduaneira', 'por_operacao',
   'No despacho de importação', 'Importação direta', true, 'Importações de pneus e câmaras da Índia (4 DIs em 2026).',
   'operacao', 1, 'Decreto nº 6.759/2009 (Regulamento Aduaneiro)', 'https://www.planalto.gov.br/ccivil_03/_ato2007-2010/2009/decreto/d6759.htm'),
  (2, 'NFE-ENTRADA-IMP', 'NF-e de entrada de importação (emissão própria)', 'SEFAZ-GO', 'estadual', 'por_operacao',
   'Na entrada da mercadoria importada', 'Importação direta', true, 'Exigida para trânsito e escrituração da mercadoria importada.',
   'fiscal', 2, 'Ajuste SINIEF 07/2005; RCTE-GO', NULL),
  (3, 'DARE-ICMS-IMP', 'ICMS-importação (DARE-GO)', 'SEFAZ-GO', 'estadual', 'por_operacao',
   'No desembaraço aduaneiro', 'Importação direta', true, 'ICMS-importação fora do DAS (LC 123/2006, art. 13, §1º, XIII, e).',
   'fisco', 6, 'LC nº 123/2006, art. 13, §1º, XIII; RCTE-GO', 'https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm'),
  (4, 'NFE-SAIDA', 'NF-e de saída (modelo 55)', 'SEFAZ-GO', 'estadual', 'por_operacao',
   'Antes da saída da mercadoria', 'Vendas a contribuintes', true, 'Revenda a oficinas, borracharias e lojas em GO, DF, MG e ES.',
   'operacao', 1, 'Ajuste SINIEF 07/2005', NULL),
  (5, 'ICMS-ST-GO', 'ICMS-ST nas vendas internas (DARE-GO)', 'SEFAZ-GO', 'estadual', 'mensal',
   'Conforme calendário da SEFAZ-GO', 'Mercadoria sujeita a ST (pneus) com o importador como substituto', true,
   'Guias DARE-GO ST pagas de 12/2025 a 07/2026.', 'fisco', 5, 'Convênio ICMS 142/2018; RCTE-GO', NULL),
  (6, 'GNRE-ST', 'ICMS-ST nas vendas interestaduais (GNRE para DF, MG e ES)', 'SEFAZ das UFs de destino', 'estadual', 'por_operacao',
   'Antes da saída, salvo inscrição de substituto na UF de destino', 'Venda interestadual de mercadoria sujeita a ST', true,
   'GNREs pagas para DF, MG e ES; a Carta dos Sócios diz não saber se há inscrição nesses estados.', 'fisco', 6,
   'Convênio ICMS 142/2018; Convênio ICMS 85/1993 (pneus)', NULL),
  (7, 'DIFAL', 'Diferencial de alíquota em vendas a consumidor final de outra UF', 'SEFAZ das UFs de destino', 'estadual', 'por_operacao',
   'Antes da saída (GNRE), salvo inscrição na UF de destino', 'Venda interestadual a não contribuinte', true,
   'A carta cita vendas eventuais a consumidor final; confirmar se houve fora de GO.', 'fisco', 5,
   'LC nº 190/2022; Convênio ICMS 236/2021', NULL),
  (8, 'PGDAS-D', 'PGDAS-D (apuração do Simples)', 'Receita Federal / CGSN', 'federal', 'mensal',
   'Até o dia 20 do mês seguinte', 'Optante do Simples Nacional', true, 'Receita segregada por atividade, mercado, UF e tratamento (ST, monofásico).',
   'fiscal', 5, 'LC nº 123/2006, art. 25; Resolução CGSN nº 140/2018, art. 38', 'https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm'),
  (9, 'DAS', 'DAS (pagamento unificado)', 'Receita Federal / CGSN', 'federal', 'mensal',
   'Dia 20 do mês seguinte', 'Optante do Simples Nacional', true, 'Guias DAS de 12/2025 a 07/2026 no acervo.',
   'fisco', 6, 'LC nº 123/2006, art. 21', 'https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm'),
  (10, 'DESTDA', 'DeSTDA (ST, DIFAL e antecipação do optante)', 'SEFAZ-GO', 'estadual', 'mensal',
   'Até o dia 28 do mês seguinte', 'Optante do Simples com ST, DIFAL ou antecipação', true, 'Rota de Goiânia recolhe ICMS-ST e GNRE.',
   'fiscal', 6, 'Ajuste SINIEF 12/2015', NULL),
  (11, 'DEFIS', 'DEFIS (declaração anual do Simples)', 'Receita Federal / CGSN', 'federal', 'anual',
   'Até 31 de março do ano seguinte', 'Optante do Simples Nacional', true, 'Declaração anual de todo optante.',
   'fiscal', 6, 'Resolução CGSN nº 140/2018, art. 72', NULL),
  (12, 'EFD-ICMS-IPI', 'EFD ICMS/IPI', 'SEFAZ-GO / RFB', 'estadual', 'mensal',
   'Regra da UF', 'Contribuintes do regime normal', false, 'Optante do Simples, em regra, dispensado: confirmar na legislação de GO.',
   'fiscal', 4, 'Ajuste SINIEF 02/2009', NULL),
  (13, 'DARF-IPI', 'IPI do importador (DARF) — tratamento a confirmar', 'Receita Federal', 'federal', 'mensal',
   'A confirmar', 'Importador equiparado a industrial', true, 'Há DARF de IPI pago fora do DAS em 7 meses: conferir se é devido ao optante.',
   'fisco', 7, 'LC nº 123/2006, art. 13; RIPI (Decreto nº 7.212/2010)', NULL),
  (14, 'INVENTARIO', 'Livro Registro de Inventário', 'SEFAZ-GO', 'estadual', 'anual',
   'Em 31/12 de cada ano', 'Optante do Simples (livros obrigatórios)', true, 'Estoque de pneus e câmaras importados em 31/12.',
   'fiscal', 4, 'LC nº 123/2006, art. 26, §4º; Resolução CGSN nº 140/2018, art. 63', NULL)
 ) AS v(ordem, cod, nome, orgao, esfera, per, prazo, cond, aplica, just, raia, etapa, fonte, link)
 WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

-- F7) Roteiro de fechamento (aula 22, slide 22) para 02/2026: mês da DI 26/0001505-3, com PGDAS-D, DAS, ICMS-importação e ST.
INSERT INTO erp.fechamento_fiscal_etapa
    (chave, empresa_id, competencia, passo, titulo, descricao_roteiro, situacao, origem_registro, status_validacao)
SELECT 'fech:d3:02-2026:' || v.passo, e.id, '02/2026', v.passo, v.titulo, v.descr, 'pendente', 'usuario', 'pendente_revisao'
  FROM erp.empresa e
 CROSS JOIN (VALUES
  (1, 'Confirmar cadastro', 'Regime e CRT, CNAE, inscrições estadual e municipal, estabelecimentos e UF, produtos (NCM, CEST, origem, CSOSN) — F1 e F3.'),
  (2, 'Reunir documentos', 'NF-e de saída e entrada, DI e NF-e de importação, CT-e, guias, extratos e apurações do mês — F4.'),
  (3, 'Conciliar faturamento', 'Faturamento das notas × receita do PGDAS-D × extrato bancário; registrar diferença com causa e impacto.'),
  (4, 'Apurar tributos', 'DAS pelo Anexo I com segregação (F6); ICMS-importação (F5); ICMS-ST GO e interestadual.'),
  (5, 'Transmitir declarações', 'PGDAS-D do mês; DeSTDA; demais obrigações do inventário (F2).'),
  (6, 'Conferir guias', 'DAS, DARE-GO (importação e ST), GNRE, DARF de IPI: valor, vencimento e pagamento.'),
  (7, 'Arquivar evidências', 'Memórias de cálculo, recibos, guias e comprovantes ligados a cada obrigação; pendências com responsável e prazo.')
 ) AS v(passo, titulo, descr)
 WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

SELECT modulo, status_validacao, count(*) FROM auditoria.vw_pendencias_quarentena
 WHERE dossie = 'D3' GROUP BY 1, 2 ORDER BY 1, 2;

COMMIT;
