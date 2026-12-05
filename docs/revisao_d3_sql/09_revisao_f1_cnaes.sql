-- D3 · F1: fecha o item "CNAEs compatíveis com o Simples". Rodar DEPOIS do 08. Tudo ou nada. Idempotente.
-- O D2 recomendou (R-01, prazo 20/10/2026) a 3ª Alteração Contratual excluindo 4541-2/01, 4541-2/03 e 4511-1/02.
-- Premissa PR-D3-02 (FICTÍCIA): a alteração foi arquivada na JUCEG em 16/10/2026, antes do período do D3 (dez/2026).
-- O D2 está congelado: não mexe em erp.enquadramento_historico; a mudança fica registrada só no D3.
BEGIN;

UPDATE erp.estabelecimento_fiscal ef
   SET checklist_fiscal_json = (
         SELECT jsonb_agg(
                  CASE WHEN x->>'item' LIKE 'CNAEs compatíveis%' THEN
                    jsonb_build_object('item', x->>'item', 'situacao', 'ok',
                      'obs', '3ª Alteração Contratual arquivada na JUCEG em 16/10/2026 (dado fictício — premissa PR-D3-02), cumprindo a recomendação R-01 do D2: '
                             || 'excluídos 4541-2/01 e 4541-2/03 (motocicletas) e 4511-1/02 (automóveis usados). '
                             || CASE es.tipo WHEN 'matriz' THEN 'Matriz passa a 15 CNAEs. ' ELSE 'Filial passa a 14 CNAEs. ' END
                             || 'Período anterior (jan–out/2026): as importações do caso foram só de pneus e câmaras (NCM 4011 e 4013), então a atividade vedada (LC 123/2006, art. 17, VIII) não foi exercida; risco residual baixo.')
                  ELSE x END
                  ORDER BY ord)
           FROM jsonb_array_elements(ef.checklist_fiscal_json) WITH ORDINALITY AS t(x, ord)),
       justificativa_contadora = 'Cadastro fiscal conferido com o enquadramento homologado no D2: Simples Nacional, EPP desde 01/01/2026, CRT 1, CNAE principal 4530-7/02. IE, IM, NF-e, certificado e Radar são dados fictícios (PR-D3-01). CNAEs regularizados pela 3ª Alteração Contratual de 16/10/2026 (PR-D3-02, fictícia), que cumpre a R-01 do D2.',
       atualizado_em = now()
  FROM erp.estabelecimento es
  JOIN erp.empresa e ON e.id = es.empresa_id
 WHERE ef.estabelecimento_id = es.id AND e.chave = 'emp:rota_sul_d2';

INSERT INTO erp.consulta_normativa
    (chave, empresa_id, dossie, numero_questao, enunciado, resposta_autoral, norma_citada, link_oficial, data_acesso,
     decisao_impactada, impacto_se_alterada, origem_registro, status_validacao, justificativa_contadora)
SELECT 'cons:d3:f1:q10', e.id, 'D3', 10,
       'Premissa PR-D3-02 — 3ª Alteração Contratual arquivada (saneamento dos CNAEs vedados no Simples).',
       'O D2 apontou que os CNAEs 4541-2/01 e 4541-2/03 (motocicletas) e 4511-1/02 (automóveis usados), listados sob "Importação e Exportação", expõem a Rota Sul à vedação do Simples para quem importa automóveis e motocicletas (LC 123/2006, art. 17, VIII), e recomendou excluí-los na 3ª Alteração Contratual até 20/10/2026 (R-01). Premissa do D3 (fictícia): a alteração foi arquivada na JUCEG em 16/10/2026 e os CNAEs foram excluídos. Para o período anterior, a vedação depende de exercer a atividade: as 4 DIs de 2026 trazem só pneus e câmaras de ar, então não houve importação de motocicletas.',
       'LC nº 123/2006, art. 17, VIII, e arts. 29 e 30', 'https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm', DATE '2026-12-05',
       'F1', 'Sem a alteração, o risco de exclusão do Simples continuaria crítico e todo o cálculo do D3 (DAS, ST) mudaria de regime.',
       'usuario', 'homologado_contadora',
       'Premissa fictícia coerente com o prazo da R-01 do D2; declarada para fechar o item de CNAEs da F1.'
  FROM erp.empresa e WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

SELECT es.tipo, ef.status_validacao,
       (SELECT count(*) FROM jsonb_array_elements(ef.checklist_fiscal_json) x WHERE x->>'situacao' = 'pendente') AS itens_pendentes
  FROM erp.estabelecimento_fiscal ef JOIN erp.estabelecimento es ON es.id = ef.estabelecimento_id ORDER BY es.tipo;

COMMIT;
