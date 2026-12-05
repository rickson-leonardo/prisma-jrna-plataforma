-- D3 · F8 — Auditoria da NFS-e 2026/000184 (Horizonte × ente federal): dados de partida.
-- Rodar DEPOIS da migração 011, no SQL Editor, tudo ou nada.
-- Tudo entra como 'pendente_revisao': são HIPÓTESES redigidas com apoio de IA (Claude) a partir do enunciado
-- (02_Enunciado_Auditoria_NFSe_Ente_Federal.pdf) e da DANFSe (01_NFSe_Ficticia_...pdf). A contadora confere
-- cada norma e link, corrige a data de consulta e só então homologa.
-- Idempotente: ON CONFLICT (chave) DO NOTHING.
BEGIN;

-- 1) Alíquotas de retenção federal (IN RFB 1.234/2012, Anexo I). empresa_id NULL = parâmetro do D3, invisível ao D2.
INSERT INTO erp.parametro_legal
    (chave, empresa_id, vigencia, categoria, ordem, codigo, descricao, aliquota_micro,
     norma_citada, link_oficial, data_consulta, regra_texto, origem_registro, status_validacao, apontamento_auditoria)
VALUES
 ('par:d3:in1234:6190:irrf',   NULL, '2026', 'retencao_federal_in1234', 1, 'IRRF',
  'IRPJ retido — código 6190 (demais serviços)', 48000,
  'IN RFB nº 1.234/2012, art. 2º e Anexo I (código 6190)', 'http://normas.receita.fazenda.gov.br/sijut2consulta/link.action?idAto=37200', DATE '2026-12-05',
  'Pagamento por autarquia federal: retenção na fonte do IR à alíquota do Anexo I, aplicada sobre o valor bruto da nota.',
  'usuario', 'pendente_revisao', 'Conferir no Anexo I se projetos técnicos de engenharia entram no código 6190 e se o link abre a IN 1.234/2012.'),
 ('par:d3:in1234:6190:csll',   NULL, '2026', 'retencao_federal_in1234', 2, 'CSLL',
  'CSLL retida — código 6190', 10000,
  'IN RFB nº 1.234/2012, art. 2º e Anexo I (código 6190)', 'http://normas.receita.fazenda.gov.br/sijut2consulta/link.action?idAto=37200', DATE '2026-12-05',
  'Retenção da CSLL à alíquota do Anexo I sobre o valor bruto.', 'usuario', 'pendente_revisao', NULL),
 ('par:d3:in1234:6190:cofins', NULL, '2026', 'retencao_federal_in1234', 3, 'COFINS',
  'Cofins retida — código 6190', 30000,
  'IN RFB nº 1.234/2012, art. 2º e Anexo I (código 6190)', 'http://normas.receita.fazenda.gov.br/sijut2consulta/link.action?idAto=37200', DATE '2026-12-05',
  'Retenção da Cofins à alíquota do Anexo I sobre o valor bruto.', 'usuario', 'pendente_revisao', NULL),
 ('par:d3:in1234:6190:pis',    NULL, '2026', 'retencao_federal_in1234', 4, 'PIS',
  'PIS/Pasep retido — código 6190', 6500,
  'IN RFB nº 1.234/2012, art. 2º e Anexo I (código 6190)', 'http://normas.receita.fazenda.gov.br/sijut2consulta/link.action?idAto=37200', DATE '2026-12-05',
  'Retenção do PIS/Pasep à alíquota do Anexo I sobre o valor bruto.', 'usuario', 'pendente_revisao', NULL)
ON CONFLICT (chave) DO NOTHING;

-- 2) Premissas normativas (Doc 09 e quadro de fontes do Doc 08). Empresa do D3 = Rota Sul; decisao_impactada = 'F8'.
INSERT INTO erp.consulta_normativa
    (chave, empresa_id, dossie, numero_questao, enunciado, resposta_autoral, norma_citada, link_oficial, data_acesso,
     decisao_impactada, origem_registro, status_validacao)
SELECT v.chave, e.id, 'D3', v.num, v.enunciado, v.resposta, v.norma, v.link, DATE '2026-12-05', 'F8', 'usuario', 'pendente_revisao'
  FROM erp.empresa e
 CROSS JOIN (VALUES
  ('cons:d3:f8:q01', 1,
   'O serviço da NFS-e 2026/000184 é execução de obra (07.02) ou elaboração de projetos técnicos?',
   'Projetos técnicos. O enunciado descreve só a elaboração e entrega de projeto elétrico e de prevenção e combate a incêndio, sem obra, instalação ou materiais. Enquadramento proposto: item 7.03 da lista anexa à LC 116/2003 (elaboração de projetos para trabalhos de engenharia), não 7.02 (execução de obra). Subitem nacional da NFS-e a confirmar na tabela de códigos nacionais.',
   'LC nº 116/2003, lista anexa, itens 7.02 e 7.03', 'https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp116.htm'),
  ('cons:d3:f8:q02', 2,
   'Qual município é competente para o ISS e o tomador deve reter o imposto?',
   'Goiânia (domicílio do prestador). O item 7.03 não está entre as exceções do art. 3º da LC 116/2003, então vale a regra geral do caput (estabelecimento prestador). Sem exceção, não há responsabilidade do tomador em Brasília pelo art. 6º: o ISS é recolhido pelo prestador em Goiânia e não deve ser descontado do pagamento.',
   'LC nº 116/2003, arts. 3º (caput e incisos) e 6º', 'https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp116.htm'),
  ('cons:d3:f8:q03', 3,
   'Quais retenções federais incidem no pagamento por autarquia federal e a que alíquotas?',
   'A IN RFB 1.234/2012 obriga órgãos, autarquias e fundações federais a reter IR, CSLL, Cofins e PIS/Pasep na fonte, pelas alíquotas do Anexo I conforme a natureza do serviço. A alíquota de IR de 1,5% da nota é a do art. 714 do RIR/2018 (pagamentos entre pessoas jurídicas privadas), não a da IN 1.234. Proposta: código 6190 (IR 4,80%; CSLL 1,00%; Cofins 3,00%; PIS 0,65%) — a confirmar no Anexo I.',
   'IN RFB nº 1.234/2012, arts. 2º e 3º e Anexo I', 'http://normas.receita.fazenda.gov.br/sijut2consulta/link.action?idAto=37200')
 ) AS v(chave, num, enunciado, resposta, norma, link)
 WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

-- 3) Papel de trabalho: linhas qualitativas (L1, L2) e premissa do ISSQN (L5). As linhas de valor (IRRF,
--    CSLL/PIS/Cofins, Total) são recalculadas pelo motor_fiscal a partir dos parâmetros acima.
INSERT INTO erp.auditoria_folha
    (chave, empresa_id, tipo_registro, codigo, ordem, titulo, norma_referencia, objetivo_ou_evidencia,
     procedimento_ou_risco, valor_v1_centavos, valor_recalculado_centavos, conclusao_ou_correcao, situacao_achado,
     origem_registro, status_validacao)
SELECT v.chave, e.id, 'papel_trabalho_nfse', v.codigo, v.ordem, v.titulo, v.norma, v.informado,
       v.providencia, v.v_inf, v.v_rec, v.correto, v.situacao, 'usuario', 'pendente_revisao'
  FROM erp.empresa e
 CROSS JOIN (VALUES
  ('aud:nfse:nfse-l1', 'NFSE-L1', 1, 'Código do serviço', 'LC nº 116/2003, lista anexa, itens 7.02 e 7.03',
   '07.02.01 — Execução de obra por administração',
   'Prestador cancela/substitui a NFS-e com o código de projetos técnicos antes do pagamento.',
   NULL::bigint, NULL::bigint, 'Item 7.03 — elaboração de projetos de engenharia (subitem nacional a confirmar)', 'aberto_cliente'),
  ('aud:nfse:nfse-l2', 'NFSE-L2', 2, 'Município do ISS', 'LC nº 116/2003, art. 3º, caput',
   'Brasília/DF (local da prestação e incidência informado)',
   'Corrigir o local de incidência na NFS-e substituta; ISS recolhido pelo prestador em Goiânia.',
   NULL, NULL, 'Goiânia/GO — domicílio do prestador (regra geral)', 'aberto_cliente'),
  ('aud:nfse:nfse-l5', 'NFSE-L5', 5, 'ISSQN', 'LC nº 116/2003, arts. 3º e 6º',
   'ISS 5% retido pelo tomador: R$ 476,00',
   'Não descontar ISS no pagamento; o prestador recolhe em Goiânia pela alíquota municipal dele.',
   47600, 0, 'Sem retenção de ISS pelo tomador (valor a reter: R$ 0,00)', 'aberto_cliente')
 ) AS v(chave, codigo, ordem, titulo, norma, informado, providencia, v_inf, v_rec, correto, situacao)
 WHERE e.chave = 'emp:horizonte'
ON CONFLICT (chave) DO NOTHING;

-- 4) Achados e riscos (item 8 do roteiro).
INSERT INTO erp.auditoria_folha
    (chave, empresa_id, tipo_registro, codigo, ordem, titulo, norma_referencia, objetivo_ou_evidencia,
     procedimento_ou_risco, conclusao_ou_correcao, responsavel, prazo_texto, situacao_achado,
     origem_registro, status_validacao)
SELECT v.chave, e.id, 'achado_nfse', v.codigo, v.ordem, v.titulo, v.norma, v.evidencia, v.risco, v.correcao,
       v.resp, 'Antes do pagamento', 'aberto_cliente', 'usuario', 'pendente_revisao'
  FROM erp.empresa e
 CROSS JOIN (VALUES
  ('aud:nfse:aud-nfse-01', 'AUD-NFSE-01', 1, 'Código de serviço de obra para serviço de projeto',
   'LC nº 116/2003, lista anexa',
   'NFS-e informa 07.02.01; enunciado e descrição da nota tratam só de projetos elétrico e de incêndio.',
   'Fiscal: enquadramento errado leva a município e retenções errados. Contábil: receita classificada como obra.',
   'Emitir NFS-e substituta com o código de projetos técnicos.', 'Prestador (Horizonte)'),
  ('aud:nfse:aud-nfse-02', 'AUD-NFSE-02', 2, 'ISS atribuído a Brasília e retido pelo tomador',
   'LC nº 116/2003, arts. 3º e 6º',
   'Local de incidência Brasília/DF e ISS retido de R$ 476,00, com serviço produzido e entregue em Goiânia.',
   'Fiscal: risco de bitributação (Brasília e Goiânia). Financeiro: líquido pago a menor ao prestador.',
   'Corrigir o local de incidência; não reter ISS no pagamento.', 'Prestador (Horizonte) e tomador'),
  ('aud:nfse:aud-nfse-03', 'AUD-NFSE-03', 3, 'IRRF a 1,5% em pagamento por autarquia federal',
   'IN RFB nº 1.234/2012, Anexo I',
   'IRRF informado 1,50%; a IN 1.234 prevê a alíquota do Anexo I para o código do serviço.',
   'Fiscal: retenção a menor de IR, com responsabilidade do órgão pagador. Contábil: tributo a recuperar/compensar registrado errado.',
   'Reter pelas alíquotas do Anexo I e informar o código de receita no DARF/EFD-Reinf.', 'Tomador (setor financeiro)'),
  ('aud:nfse:aud-nfse-04', 'AUD-NFSE-04', 4, 'Providência anterior ao pagamento',
   'IN RFB nº 1.234/2012; LC nº 116/2003',
   'Conclusão do papel de trabalho: valores divergentes em ISS e IRRF.',
   'Financeiro: pagar o líquido da nota gera diferença a cobrar ou devolver. Contábil: lançamento da despesa e das retenções a refazer.',
   'Suspender o pagamento até a NFS-e substituta; pagar o líquido recalculado pelo motor (Doc 08).', 'Contadora responsável')
 ) AS v(chave, codigo, ordem, titulo, norma, evidencia, risco, correcao, resp)
 WHERE e.chave = 'emp:horizonte'
ON CONFLICT (chave) DO NOTHING;

-- Conferência (deve mostrar 4 parâmetros, 3 premissas, 3 linhas de PT e 4 achados, todos pendentes):
SELECT modulo, status_validacao, count(*) FROM auditoria.vw_pendencias_quarentena
 WHERE dossie = 'D3' GROUP BY 1, 2 ORDER BY 1;

COMMIT;
