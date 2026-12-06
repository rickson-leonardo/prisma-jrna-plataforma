-- D3 · Sustentação P10 (Doc 09 e Doc 10): riscos, dúvidas e premissas atualizados com a revisão F1–F8,
-- e o diário de IA com o validador em segundo plano. Tudo ou nada. Idempotente. Sem valores calculados.
-- Pode rodar antes do 15 (correção dos dados importados).
-- Redigido com apoio de IA (Claude).
BEGIN;

-- 1) Riscos.
UPDATE erp.consulta_normativa SET
  responsavel_decisao = 'Sócios, com parecer da contadora RT',
  prazo_decisao = 'Dossiê 4 (até 14/12/2026)',
  status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Risco mantido: a questão societária e de regime é tratada no D4.'
WHERE chave = 'cons:d3:p10:q04';

UPDATE erp.consulta_normativa SET
  resposta_autoral = 'Sem inscrição em DF, MG e ES, o ICMS-ST tem de ser pago por GNRE antes de cada saída. GNRE paga a menor ou depois da saída gera autuação na UF de destino e retenção de mercadoria em barreira fiscal. '
    || 'A revisão da F6 mostrou o risco na prática: ST calculada com MVA ajustada, que o optante não usa (pago a maior), e notas para o ES sem ST retida (pago a menor). Achados V-01 e V-02 do Doc 06.',
  norma_citada = 'Convênio ICMS 142/2018, cláusulas 9ª, 11ª (§ 1º), 13ª (§ 1º) e 14ª',
  responsavel_decisao = 'Contadora RT e setor fiscal',
  prazo_decisao = 'Antes da próxima saída interestadual',
  status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Risco confirmado pelo recálculo do motor na F6.'
WHERE chave = 'cons:d3:p10:q05';

-- 2) Dúvidas: posição do grupo após a revisão; a dúvida continua aberta para validação do professor.
UPDATE erp.consulta_normativa SET
  resposta_autoral = 'Posição do grupo: não. O IPI da importação é pago no registro da DI (LC 123/2006, art. 13, § 1º, XII). Na revenda, o importador optante é equiparado a industrial e o IPI fica dentro do DAS, com a receita no Anexo II; o optante não tem crédito de IPI (art. 23). '
    || 'Os DARFs de IPI do acervo são indevidos (Doc 06, V-03; obrigação DARF-IPI marcada como não aplicável na F2). Validar com o professor se a segregação no Anexo II é a leitura esperada.',
  norma_citada = 'LC nº 123/2006, arts. 13, § 1º, XII, 18, § 4º, II, e 23; Resolução CGSN nº 140/2018, art. 25, § 1º, II; RIPI, art. 9º, I',
  responsavel_decisao = 'Contadora RT (validação com o professor)',
  prazo_decisao = 'Entrega do D3',
  status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Posição fundamentada e aplicada no motor (DAS segregado). Mantida como dúvida para validação.'
WHERE chave = 'cons:d3:p10:q06';

UPDATE erp.consulta_normativa SET
  resposta_autoral = 'Hipótese a validar: como substituta, a Meia Ponte informa a receita com ST de ICMS sem tirar o ICMS do DAS (quem tira é o substituído). '
    || 'O motor não tira PIS/Cofins do DAS, porque não está claro se o regime monofásico da Lei 10.485/2002 alcança o importador optante. Se alcançar, o DAS segregado do Doc 06 cai.',
  responsavel_decisao = 'Contadora RT (validação com o professor)',
  prazo_decisao = 'Entrega do D3'
WHERE chave = 'cons:d3:p10:q07';

UPDATE erp.consulta_normativa SET
  resposta_autoral = 'Posição do grupo (F3): a transferência GO → SC não tem ICMS (ADC 49; LC 204/2023) nem ST (Conv. ICMS 142/2018, cláusula nona, II). A ST é retida na venda posterior pela filial de SC. '
    || 'Falta confirmar se o pneu pode ir para a filial sem ST e se a filial vira substituta em SC.',
  responsavel_decisao = 'Contadora RT (validação com o professor)',
  prazo_decisao = 'Entrega do D3'
WHERE chave = 'cons:d3:p10:q08';

-- 3) Premissas novas (dados tirados do próprio caso e decisão de método).
INSERT INTO erp.consulta_normativa
    (chave, empresa_id, dossie, numero_questao, enunciado, resposta_autoral, norma_citada, link_oficial, data_acesso,
     decisao_impactada, origem_registro, status_validacao, justificativa_contadora, responsavel_decisao, impacto_se_alterada)
SELECT v.chave, e.id, 'D3', v.n, v.enun, v.resp, v.norma, v.link, DATE '2026-12-05', v.dec, 'usuario', 'homologado_contadora',
       v.just, 'Contadora RT', v.impacto
  FROM erp.empresa e
 CROSS JOIN (VALUES
  ('cons:d3:f5:q11', 11, 'F5',
   'Premissa PR-D3-03 — PIS/Cofins-importação de pneus e câmaras recalculados pela lei vigente (cenário B).',
   'As DIs usaram 2,00% e 9,50%. A lei vigente para pneus (40.11) e câmaras (40.13) é 2,68% e 12,35%. O grupo recalculou pela lei vigente e trata a diferença como achado (IMP-01 do Doc 05).',
   'Lei nº 10.865/2004, art. 8º, § 5º (redação da Lei nº 13.137/2015)',
   'https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l10.865.htm',
   'Decisão do grupo na revisão da F5.',
   'Se valerem as alíquotas da DI, desaparecem o achado IMP-01 e parte do ICMS-importação a recolher.'),
  ('cons:d3:f6:q12', 12, 'F6',
   'Premissa PR-D3-04 — MVA e alíquotas internas do ICMS-ST lidas nas NF-e do caso.',
   'O caso não traz tabela de MVA. MVA original (pneu 32%, câmara 45%) e alíquotas internas (GO 19%, DF 20%, ES 17%, MG 18%) foram lidas nas próprias NF-e de venda e cadastradas como parâmetros. A interestadual de importado é 4%.',
   'Convênio ICMS 142/2018, cl. 11ª, § 1º; Resolução do Senado Federal nº 13/2012',
   'https://www.confaz.fazenda.gov.br/legislacao/convenios/2018/CV142_18',
   'Valores do material didático; conferir na legislação real se o caso for usado fora da disciplina.',
   'Com outra MVA ou alíquota, mudam o ST devido e os achados V-01 e V-02 (Doc 06).')
 ) AS v(chave, n, dec, enun, resp, norma, link, just, impacto)
 WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

-- 4) Diário de IA: o validador em segundo plano (Doc 10).
INSERT INTO auditoria.diario_ia
    (chave, dossie, empresa_id, finalidade, prompt_resumo, fonte_oficial, revisao_humana, autor, entregavel, ferramenta,
     origem_registro, status_validacao)
SELECT 'ia:d3:validador-pdf-banco', 'D3', e.id,
       'Conferir cada PDF do acervo D4 com o registro que a importação antiga gravou no banco, para achar dados importados errados (empresa, partes, valores, itens, tributos).',
       'Instruções em ASD-STE100: só ler o PDF e a exportação do banco em CSV; não alterar nada; relatar cada divergência com o valor no banco e o valor no PDF; lotes de 25 PDFs.',
       'Os próprios documentos do acervo (PDF)',
       'Cada tipo de achado é conferido por amostragem no banco antes de virar correção. As correções saem num SQL rodado pelo grupo; nada do D2 é alterado.',
       'Grupo G07', 'Correção dos dados importados (SQL 15) e registro de revisão do D3',
       'Gemini 4 Neon (Antigravity CLI), em segundo plano; scripts Python de conferência', 'usuario', 'homologado_contadora'
  FROM erp.empresa e WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

UPDATE auditoria.diario_ia SET
  revisao_humana = 'Todo registro proposto pela IA entra como pendente de revisão; a contadora confere na fonte oficial e homologa ou corrige. '
    || 'Nenhum valor calculado é digitado: os números saem do motor da plataforma ou de scripts de conferência.',
  status_validacao = 'homologado_contadora'
WHERE chave = 'ia:d3:plataforma-2026-12';

SELECT chave, left(enunciado, 60) AS enunciado, status_validacao FROM erp.consulta_normativa WHERE dossie = 'D3' ORDER BY numero_questao;
SELECT chave, ferramenta, status_validacao FROM auditoria.diario_ia WHERE dossie = 'D3' ORDER BY chave;

COMMIT;
