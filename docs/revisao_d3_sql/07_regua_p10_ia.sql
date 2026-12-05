-- D3 · Régua P1–P10 (critérios + avaliação em branco), sustentação P10 (2 riscos e 3 dúvidas) e diário de IA.
-- Não há devolutiva do D3: a régua sai do material dos professores (PLANO_D3_FISCAL.md, §1).
-- Notas ficam vazias: quem avalia é a contadora, na tela de sustentação. Tudo 'pendente_revisao'.
-- Redigido com apoio de IA (Claude). Tudo ou nada. Idempotente.
BEGIN;

-- 1) Critérios (matrizes d3_p1 … d3_p10, peso 100 cada, como no D2).
INSERT INTO auditoria.criterio_conformidade
    (chave, matriz, bloco, bloco_titulo, bloco_peso, codigo, descricao, referencia_fonte, dossie)
VALUES
 ('crit:d3:F-01', 'd3_p1', 'P1', '1. Fluxo do setor fiscal do Simples Nacional', 100, 'F-01',
  'Fluxo da informação da operação à obrigação, nas 7 fases (captura, conferência, classificação, escrituração, apuração, obrigação, pós-entrega), com raias operação/fiscal/fisco.',
  'Aula 17, slides 24–26 e 36', 'D3'),
 ('crit:d3:F-02', 'd3_p1', 'P1', '1. Fluxo do setor fiscal do Simples Nacional', 100, 'F-02',
  'Pontos de controle do fluxo (completude, duplicidade, validação, plano de correção) ligados a cada obrigação.',
  'Aula 17, slide 26', 'D3'),
 ('crit:d3:F-03', 'd3_p2', 'P2', '2. Tabela de obrigações', 100, 'F-03',
  'Obrigações com nome, órgão, periodicidade, prazo, condição de obrigatoriedade, fonte oficial e data da consulta.',
  'Aula 17, slides 13–17 e 27; Aula 22, estação 2', 'D3'),
 ('crit:d3:F-04', 'd3_p2', 'P2', '2. Tabela de obrigações', 100, 'F-04',
  'Aplicabilidade justificada ao caso (Simples, importação, ICMS-ST interestadual), incluindo as que não se aplicam.',
  'Aula 17, slide 27', 'D3'),
 ('crit:d3:F-05', 'd3_p3', 'P3', '3. Parametrização fiscal da empresa', 100, 'F-05',
  'Checklist por estabelecimento: CNPJ, IE, IM, CNAE, CRT, regime, operações; dados ausentes registrados como pendência (não inventados).',
  'Aula 17, slide 20; Aula 22, slide 13', 'D3'),
 ('crit:d3:F-06', 'd3_p3', 'P3', '3. Parametrização fiscal da empresa', 100, 'F-06',
  'Controle de alteração do cadastro fiscal: vigência, responsável e aprovador.',
  'Aula 22, slide 13', 'D3'),
 ('crit:d3:F-07', 'd3_p4', 'P4', '4. Ficha do produto e chamado do TI', 100, 'F-07',
  'Ficha do pneu 90/90-18 57P: NCM 4011.40.00, CEST, origem, unidade, GTIN; dados fixos × dados que mudam × o que ainda exige pesquisa.',
  'Aula 17, slides 29–35', 'D3'),
 ('crit:d3:F-08', 'd3_p4', 'P4', '4. Ficha do produto e chamado do TI', 100, 'F-08',
  'Resposta ao TI com as 4 operações (importação direta, venda interna GO, venda interestadual GO→SC, transferência): CFOP, CSOSN, CST, ST.',
  'Aula 17, slides 33–35', 'D3'),
 ('crit:d3:F-09', 'd3_p5', 'P5', '5. Leitura comentada da NF-e de entrada', 100, 'F-09',
  'NF-e de entrada de importação lida campo a campo (CFOP, DI vinculada, bases e tributos), com divergências apontadas.',
  'Aula 17, slide 36', 'D3'),
 ('crit:d3:F-10', 'd3_p6', 'P6', '6. Tributos na importação direta', 100, 'F-10',
  'Memória de cálculo de II, IPI, PIS/Cofins-Importação, taxa Siscomex e ICMS "por dentro", conferida com a DI e a NF-e.',
  'Aula 17, slide 36; planilha modelo Anlise_Tributria_Modelo.xlsx', 'D3'),
 ('crit:d3:F-11', 'd3_p6', 'P6', '6. Tributos na importação direta', 100, 'F-11',
  'Alíquotas conferidas nas fontes oficiais (TEC, TIPI, Lei 10.865/2004, RCTE-GO) e diferenças registradas como achado.',
  'Aula 17, slide 37', 'D3'),
 ('crit:d3:F-12', 'd3_p7', 'P7', '7. Tributos nas vendas (Carta dos Sócios)', 100, 'F-12',
  'DAS pelo Anexo I com RBT12, faixa e alíquota efetiva; segregação de receitas com ST e monofásico.',
  'Aula 17, slide 36; LC 123/2006, art. 18', 'D3'),
 ('crit:d3:F-13', 'd3_p7', 'P7', '7. Tributos nas vendas (Carta dos Sócios)', 100, 'F-13',
  'ICMS-ST com MVA nas vendas internas e interestaduais (GNRE), IPI do importador equiparado e PIS/Cofins monofásico.',
  'Aula 18 (ICMS/IPI); Carta dos Sócios (Goiânia)', 'D3'),
 ('crit:d3:F-14', 'd3_p8', 'P8', '8. Fechamento fiscal do período', 100, 'F-14',
  'Roteiro de 7 passos executado para a competência, com conciliação faturamento × PGDAS-D × banco.',
  'Aula 22, slides 3–16 e 22', 'D3'),
 ('crit:d3:F-15', 'd3_p8', 'P8', '8. Fechamento fiscal do período', 100, 'F-15',
  'Cada divergência com causa, impacto, responsável e prazo; evidências arquivadas.',
  'Aula 22, slide 22', 'D3'),
 ('crit:d3:F-16', 'd3_p9', 'P9', '9. Auditoria da NFS-e (Horizonte)', 100, 'F-16',
  'Papel de trabalho com as 6 linhas do enunciado e retenções recalculadas pela IN RFB 1.234/2012.',
  '02_Enunciado_Auditoria_NFSe_Ente_Federal.pdf', 'D3'),
 ('crit:d3:F-17', 'd3_p9', 'P9', '9. Auditoria da NFS-e (Horizonte)', 100, 'F-17',
  'As 3 inconsistências identificadas, valor líquido correto e conclusão (validado / com ressalva / não validado).',
  '02_Enunciado_Auditoria_NFSe_Ente_Federal.pdf; 01_NFSe_Ficticia (Horizonte)', 'D3'),
 ('crit:d3:F-18', 'd3_p10', 'P10', '10. Sustentação', 100, 'F-18',
  'Duas situações de risco e três dúvidas para validação coletiva, com fonte consultada.',
  'Aula 17, slides 26 e 37', 'D3'),
 ('crit:d3:F-19', 'd3_p10', 'P10', '10. Sustentação', 100, 'F-19',
  'Premissas, fontes oficiais com data de consulta e declaração de uso de IA (resposta de IA sem validação permanece hipótese).',
  'Aula 17, slide 37; Plano de Ensino CCA0174', 'D3')
ON CONFLICT (chave) DO NOTHING;

-- 2) Avaliação em branco (uma por critério), para a régua aparecer na tela de sustentação.
INSERT INTO auditoria.avaliacao_conformidade
    (chave, empresa_id, criterio_id, nota_v1, nota, nao_aplicavel, origem_registro, status_validacao, autor, dossie)
SELECT 'av:d3:' || c.codigo, e.id, c.id, NULL, NULL, false, 'usuario', 'pendente_revisao', 'Grupo G07', 'D3'
  FROM auditoria.criterio_conformidade c
  JOIN erp.empresa e ON e.chave = 'emp:rota_sul_d2'
 WHERE c.dossie = 'D3'
ON CONFLICT (chave) DO NOTHING;

-- 3) P10: 2 riscos e 3 dúvidas (questões 4–8; as 1–3 são da F8). Links a conferir pela contadora.
INSERT INTO erp.consulta_normativa
    (chave, empresa_id, dossie, numero_questao, enunciado, resposta_autoral, norma_citada, link_oficial, data_acesso,
     decisao_impactada, impacto_se_alterada, origem_registro, status_validacao, apontamento_auditoria)
SELECT 'cons:d3:p10:q' || lpad(v.n::text, 2, '0'), e.id, 'D3', v.n, v.enun, v.resp, v.norma, v.link, DATE '2026-12-05',
       'P10', v.impacto, 'usuario', 'pendente_revisao', v.apont
  FROM erp.empresa e
 CROSS JOIN (VALUES
  (4, 'Risco 1 — Operação de Goiânia conduzida pela Meia Ponte com os mesmos sócios da Rota Sul.',
   'A Carta dos Sócios descreve a Meia Ponte como forma de manter as duas empresas no Simples. Se o fisco somar as receitas (mesmos sócios, mesma atividade), a receita bruta global pode passar do limite e levar à exclusão do Simples com efeitos retroativos e cobrança pelo regime normal.',
   'LC nº 123/2006, art. 3º, §4º, IV e V, e art. 29', 'https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm',
   'Toda a apuração do D3 (DAS, ST, importação) mudaria de regime; tema aprofundado no D4.',
   'Risco societário e ético: tratado no parecer do D4.'),
  (5, 'Risco 2 — ICMS-ST nas vendas interestaduais sem inscrição de substituto nas UFs de destino.',
   'Sem inscrição em DF, MG e ES, o ICMS-ST tem de ser pago por GNRE antes de cada saída. GNRE paga a menor ou depois da saída gera autuação na UF de destino e retenção de mercadoria em barreira fiscal.',
   'Convênio ICMS 142/2018, cláusulas 9ª e 14ª', 'https://www.confaz.fazenda.gov.br/legislacao/convenios/2018/CV142_18',
   'Valores de GNRE da F6/F7 e da obrigação GNRE-ST (F2).', NULL),
  (6, 'Dúvida 1 — O importador optante do Simples paga IPI fora do DAS na revenda?',
   'O acervo tem DARF de IPI em 7 meses. Hipótese a validar: o IPI devido na importação é pago no desembaraço; na revenda, o importador equiparado a industrial recolhe o IPI dentro do DAS (LC 123/2006, art. 13, §1º, XII, só exclui o IPI da importação).',
   'LC nº 123/2006, art. 13, II e §1º, XII; RIPI (Decreto nº 7.212/2010), art. 9º, I', 'https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm',
   'Se o DARF de IPI for indevido, há pagamento em duplicidade a recuperar.', NULL),
  (7, 'Dúvida 2 — Como segregar no PGDAS-D a receita de pneus com PIS/Cofins monofásico e ICMS-ST?',
   'Hipótese a validar: a receita de revenda de pneus é informada com ST de ICMS e com tributação concentrada de PIS/Cofins, o que retira essas parcelas do DAS. Confirmar se o monofásico alcança o importador optante (Lei 10.485/2002).',
   'Resolução CGSN nº 140/2018, art. 25; Lei nº 10.485/2002, art. 5º', 'https://www.planalto.gov.br/ccivil_03/leis/2002/l10485.htm',
   'Valor do DAS de 02/2026 (F6) e possível pagamento a maior.', NULL),
  (8, 'Dúvida 3 — Como fica o ICMS-ST na transferência de pneus da matriz (GO) para a filial (SC)?',
   'Após a ADC 49 e a LC 204/2023 não há ICMS na transferência. Falta definir quem retém a ST na venda posterior em SC e se cabe ressarcimento ou transferência de crédito.',
   'LC nº 87/1996, art. 12, §4º (LC nº 204/2023); Convênio ICMS 142/2018', 'https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp204.htm',
   'Regra de operação TRANSF (F3) e chamado de TI.', NULL)
 ) AS v(n, enun, resp, norma, link, impacto, apont)
 WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

-- 4) Diário de IA do D3.
INSERT INTO auditoria.diario_ia
    (chave, dossie, empresa_id, autor, entregavel, ferramenta, finalidade, prompt_resumo, fonte_oficial, revisao_humana,
     origem_registro, status_validacao)
SELECT 'ia:d3:plataforma-2026-12', 'D3', e.id, 'Grupo G07', 'Dossiê 3 na plataforma (estações F1–F8, Docs 00–10, produtos P1–P10)',
       'Claude (Claude Code no VS Code) e Gemini (Antigravity)',
       'Montar as estações fiscais da plataforma, propor os dados de partida (obrigações, parâmetros, regras de operação, roteiro de fechamento) e calcular retenções e tributos da importação.',
       'Ler o material do D3 (aulas 17 e 22, enunciado e NFS-e da Horizonte, DIs e NF-e de Goiânia, Carta dos Sócios); propor cada registro como pendente; citar a fonte oficial de cada regra.',
       'LC 123/2006; Resolução CGSN 140/2018; IN RFB 1.234/2012; Lei 10.865/2004; Convênio ICMS 142/2018; RCTE-GO; Ajuste SINIEF 07/2005',
       'Todo registro proposto pela IA entra como pendente de revisão; a contadora confere na fonte oficial e homologa ou corrige.',
       'usuario', 'pendente_revisao'
  FROM erp.empresa e WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

SELECT c.matriz, count(*) AS criterios, count(av.id) AS avaliacoes
  FROM auditoria.criterio_conformidade c
  LEFT JOIN auditoria.avaliacao_conformidade av ON av.criterio_id = c.id
 WHERE c.dossie = 'D3' GROUP BY 1 ORDER BY 1;

COMMIT;
