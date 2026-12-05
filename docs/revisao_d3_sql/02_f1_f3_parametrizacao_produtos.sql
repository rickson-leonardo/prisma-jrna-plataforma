-- D3 · F1 (parametrização fiscal) e F3 (ficha do produto e chamado de TI): dados de partida.
-- Rodar no SQL Editor, tudo ou nada. Tudo entra como 'pendente_revisao' (ou 'alerta_inconsistencia'):
-- são PROPOSTAS redigidas com apoio de IA (Claude) a partir das aulas 17 e 22 e do cadastro do D2.
-- IE e IM ficam vazias: o caso não as informa (nunca inventar). Códigos (CFOP/CSOSN/CST) são hipóteses
-- a conferir no Ajuste SINIEF 07/2005 (tabela CFOP), no Manual da NF-e e na legislação de GO/SC.
-- Idempotente.
BEGIN;

-- F1) Ficha fiscal 1:1 dos dois estabelecimentos da Rota Sul (não toca erp.estabelecimento).
INSERT INTO erp.estabelecimento_fiscal
    (chave, estabelecimento_id, inscricao_estadual, inscricao_municipal, crt, regime_tributario, cnae_fiscal,
     vigente_de, checklist_fiscal_json, origem_registro, status_validacao, apontamento_auditoria)
SELECT 'ef:' || es.chave, es.id, NULL, NULL, '1', 'Simples Nacional — Anexo I (EPP)', '4530-7/02', DATE '2026-01-01',
       jsonb_build_array(
         jsonb_build_object('item', 'CRT 1 coerente com o enquadramento EPP no Simples (RBT12 abaixo do sublimite)', 'situacao', 'pendente', 'obs', 'Conferir sublimite estadual (LC 123/2006, art. 19) com o RBT12 da F6.'),
         jsonb_build_object('item', 'Inscrição estadual ativa (' || es.uf || ')', 'situacao', 'pendente', 'obs', 'Não informada pelo cliente: solicitar comprovante/consulta SINTEGRA.'),
         jsonb_build_object('item', 'Inscrição municipal (' || es.municipio || ')', 'situacao', 'pendente', 'obs', 'Não informada pelo cliente.'),
         jsonb_build_object('item', 'Credenciamento para emissão de NF-e (modelo 55) na UF', 'situacao', 'pendente', 'obs', NULL),
         jsonb_build_object('item', 'Certificado digital e-CNPJ válido', 'situacao', 'pendente', 'obs', NULL),
         jsonb_build_object('item', 'Habilitação no Siscomex/Radar (importador)', 'situacao', CASE WHEN es.tipo = 'matriz' THEN 'pendente' ELSE 'nao_aplicavel' END, 'obs', NULL),
         jsonb_build_object('item', 'CNAEs compatíveis com o Simples (LC 123/2006, art. 17)', 'situacao', 'pendente', 'obs', 'Achado do D2: matriz com 18 CNAEs e filial com 17; conferir vedações.')
       ),
       'usuario', 'pendente_revisao',
       'Divergência do caso: existe outra "Rota Sul" (Joinville 12.345.678/0001-90) no material do D4.'
  FROM erp.estabelecimento es
  JOIN erp.empresa e ON e.id = es.empresa_id
 WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (estabelecimento_id) DO NOTHING;

-- F3) Produto-modelo da ficha: pneu PN-9018 (aula 17, slide 30) sai do acervo e entra em revisão.
UPDATE erp.produto
   SET descricao_tecnica = 'Pneu novo de borracha para motocicleta, medida 90/90-18, sem câmara (TL), índice de carga/velocidade 57P',
       unidade = 'UN',
       origem_mercadoria = '1',
       fonte_normativa = 'NCM 4011.40.00 (TIPI/TEC); CEST 16.003.00 (Convênio ICMS 142/2018, Anexo XVI); origem 1 = estrangeira, importação direta (Manual NF-e, tabela de origem)',
       vigente_de = DATE '2026-01-01',
       status_validacao = 'pendente_revisao',
       apontamento_auditoria = 'Conferir CEST no Anexo XVI do Convênio 142/2018 e GTIN do fabricante (não informado no caso).'
 WHERE codigo_interno = 'PN-9018' AND status_validacao = 'acervo_referencia';

-- Câmara de ar CA-18: segundo item, em alerta pela divergência de CEST (banco 16.008.00 × versão 1 16.006.00).
UPDATE erp.produto
   SET unidade = 'UN',
       origem_mercadoria = '1',
       fonte_normativa = 'NCM 4013.90.00 (TIPI/TEC); CEST a confirmar no Convênio ICMS 142/2018, Anexo XVI',
       status_validacao = 'alerta_inconsistencia',
       apontamento_auditoria = 'CEST divergente: 16.008.00 no cadastro × 16.006.00 na versão 1. Confirmar no Anexo XVI antes de homologar.'
 WHERE codigo_interno = 'CA-18' AND status_validacao = 'acervo_referencia';

-- F3) Resposta ao chamado de TI: códigos por operação do PN-9018 (sem alíquotas: elas ficam em parametro_legal).
INSERT INTO erp.regra_operacao
    (chave, empresa_id, produto_id, ordem, codigo_operacao, nome_operacao, uf_origem, uf_destino, cfop, csosn,
     cst_pis_cofins, cst_ipi, sujeito_st, cbenef, observacao_ti, fonte_normativa, origem_registro, status_validacao)
SELECT 'ro:d3:pn-9018:' || lower(v.cod), e.id, p.id, v.ordem, v.cod, v.nome, v.uf_o, v.uf_d, v.cfop, v.csosn,
       v.cst_pc, v.cst_ipi, v.st, NULL, v.obs, v.fonte, 'usuario', 'pendente_revisao'
  FROM erp.empresa e
  JOIN erp.produto p ON p.codigo_interno = 'PN-9018'
 CROSS JOIN (VALUES
  (1, 'IMP',    'Importação direta (NF-e de entrada de emissão própria)', 'EX', 'GO', '3102', '900', NULL, NULL, false,
   'Entrada com DI vinculada; CSOSN 900 na NF-e de entrada; CST PIS/Cofins e IPI de entrada a pesquisar (optante do Simples não se credita).',
   'Ajuste SINIEF 07/2005 (CFOP 3.102); Manual da NF-e (CSOSN)'),
  (2, 'VEN_GO', 'Venda interna para revenda/consumidor em GO', 'GO', 'GO', '5403', '201', '99', NULL, true,
   'Importador como substituto tributário do ICMS-ST de pneus: CFOP 5.403 e CSOSN 201 (com cobrança por ST). PIS/Cofins monofásico do importador de pneus: CST a confirmar.',
   'Ajuste SINIEF 07/2005 (CFOP 5.403); Convênio ICMS 142/2018; RCTE-GO (ST pneus)'),
  (3, 'VEN_SC', 'Venda interestadual GO → SC', 'GO', 'SC', '6403', '201', '99', NULL, true,
   'Conferir acordo de ST entre GO e SC para pneus (Convênio ICMS 85/1993) e MVA ajustada; DIFAL quando destinatário não contribuinte.',
   'Ajuste SINIEF 07/2005 (CFOP 6.403); Convênio ICMS 85/1993'),
  (4, 'TRANSF', 'Transferência matriz GO → filial SC', 'GO', 'SC', '6409', '900', '49', NULL, true,
   'Transferência entre estabelecimentos do mesmo titular: sem incidência de ICMS (STF, ADC 49; LC 204/2023), com opção de transferência de crédito. Conferir tratamento da ST na transferência.',
   'Ajuste SINIEF 07/2005 (CFOP 6.409); LC 87/1996, art. 12, §4º (LC 204/2023)')
 ) AS v(ordem, cod, nome, uf_o, uf_d, cfop, csosn, cst_pc, cst_ipi, st, obs, fonte)
 WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

SELECT modulo, status_validacao, count(*) FROM auditoria.vw_pendencias_quarentena
 WHERE dossie = 'D3' GROUP BY 1, 2 ORDER BY 1, 2;

COMMIT;
