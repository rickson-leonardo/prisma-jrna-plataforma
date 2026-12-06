-- D3 · SQL 19: autoavaliação da régua P1–P10 (19 critérios F-01 a F-19), mesmo formato da nota V2 do D2.
-- Não há devolutiva do D3: a nota é a autoavaliação do grupo sobre os documentos que a plataforma emite (escala 0–4, como no D2).
-- Nota 3 onde há lacuna conhecida e declarada: F-12/F-13 (PIS/Cofins monofásico ainda é dúvida aberta e o motor não o tira do DAS)
-- e F-14 (a conciliação com o banco fica para o D4: o pilar Contabilidade não tem dados no D3).
-- Textos sem valores calculados. Status fica pendente_revisao: a RT homologa na tela de sustentação.
-- Rodar UMA vez. Se rodar de novo, a trava para com "já aplicado" e nada é gravado.
-- Redigido com apoio de IA (Claude).
BEGIN;

DO $$
DECLARE n int;
BEGIN
  SELECT count(*) INTO n FROM auditoria.avaliacao_conformidade WHERE dossie = 'D3' AND nota IS NOT NULL;
  IF n > 0 THEN RAISE EXCEPTION 'SQL 19 já aplicado (% critérios do D3 já têm nota). Não rode de novo.', n; END IF;
  SELECT count(*) INTO n FROM auditoria.avaliacao_conformidade WHERE dossie = 'D3';
  IF n <> 19 THEN RAISE EXCEPTION 'Esperadas 19 avaliações do D3 (achadas %).', n; END IF;
END $$;

UPDATE auditoria.avaliacao_conformidade av
   SET nota = v.nota, referencia_localizacao = v.ref, justificativa_sustentacao = v.just, atualizado_em = now()
  FROM auditoria.criterio_conformidade c, (VALUES
  ('F-01', 4, 'Doc 01 (fluxograma); página F2',
   'Fluxo em 7 etapas (captura a pós-entrega) com raias operação, fiscal e fisco; cada obrigação ligada à sua etapa e raia.'),
  ('F-02', 4, 'Doc 01 (legenda e quadro por etapa)',
   'Controle principal de cada etapa (Aula 17, slide 26) com a contagem das obrigações vinculadas; roteiro de correção no fechamento (Doc 07).'),
  ('F-03', 4, 'Doc 01 (tabela de obrigações); F2',
   'Obrigações com órgão, esfera, periodicidade, prazo, condição, fonte normativa, link oficial e data da consulta.'),
  ('F-04', 4, 'Doc 01; F2 (14_revisao_f2.sql)',
   'Aplicabilidade justificada, inclusive das que não se aplicam (DARF de IPI, DIFAL, EFD ICMS/IPI), com os achados da F6. DIFAL segue pendente até a RT confirmar o mérito (ADI 5464).'),
  ('F-05', 4, 'Doc 02 (checklist da matriz e da filial)',
   'CNPJ, IE, IM, CNAE, CRT, regime e operações por estabelecimento; dados que o caso não traz criados como fictícios e declarados como premissa (PR-D3-01, PR-D3-02).'),
  ('F-06', 4, 'Doc 02 (controle de alteração)',
   'Vigência desde 01/01/2026, responsável Grupo G07 e aprovação da RT; 3ª Alteração Contratual tratada como premissa.'),
  ('F-07', 4, 'Doc 03 (ficha do produto)',
   'Pneu com NCM 4011.40.00, CEST 16.003.00, origem, unidade e GTIN; câmara com CEST corrigido; separação entre dados fixos, que mudam por operação e que exigem pesquisa.'),
  ('F-08', 4, 'Doc 03 (resposta ao chamado do TI)',
   'As 4 operações com CFOP, CSOSN, CST de PIS/Cofins e IPI e indicação de ST, com as correções da proposta inicial (transferência sem ST, CSOSN 202 e 400).'),
  ('F-09', 4, 'Doc 04 (leitura comentada das 4 NF-e)',
   'Leitura por campo (cabeçalho, natureza, CFOP, itens, tributos, totais, informações complementares) e divergências NF-01 a NF-06; limitação dos dados extraídos declarada.'),
  ('F-10', 4, 'Doc 05 (memória de cálculo por DI); planilha',
   'II, IPI, PIS/Cofins-importação, Siscomex, AFRMM e ICMS por dentro calculados pelo motor com as despesas aduaneiras de cada DI e conferidos com a DI, a NF-e e o DARE.'),
  ('F-11', 4, 'Doc 05; Doc 09 (PR-D3-03)',
   'Alíquotas conferidas na TEC/TIPI, Lei 10.865/2004 (redação da Lei 13.137/2015) e Lei estadual 22.460/2023; diferenças registradas como achados (IMP-01, IMP-02, NF-01, NF-02).'),
  ('F-12', 3, 'Doc 06 (Tabela F6.3 e DAS segregado)',
   'DAS com RBT12, faixa e alíquota efetiva e segregação da revenda de importados no Anexo II (V-03). Lacuna: a parcela de PIS/Cofins monofásico ainda não é tirada do DAS; está aberta como dúvida (Doc 09, Dúvida 2).'),
  ('F-13', 3, 'Doc 06 (Tabelas F6.4 e F6.5); Doc 09',
   'ICMS-ST por item com MVA, GNRE interestadual (V-01, V-02) e IPI do importador equiparado (V-03). Lacuna: o monofásico de PIS/Cofins fica como hipótese a validar, não como cálculo.'),
  ('F-14', 3, 'Doc 07 (roteiro e conciliação por tributo)',
   'Roteiro de 7 passos de 02/2026 executado; faturamento das NF-e igual ao PGDAS-D; conciliação devido × declarado × pago por tributo. Lacuna: a conciliação com o extrato bancário fica para o D4.'),
  ('F-15', 4, 'Doc 07 (passos 1 a 7)',
   'Cada divergência com causa, impacto, responsável, prazo e evidência; achados novos do acervo registrados (falta de DARF de IPI em 02/2026 e de recibo da DeSTDA).'),
  ('F-16', 4, 'Doc 08 (papel de trabalho)',
   'As 6 linhas do enunciado e retenções recalculadas pelo motor conforme a IN RFB 1.234/2012 (Anexo I).'),
  ('F-17', 4, 'Doc 08 (conclusão)',
   'As 3 inconsistências (código do serviço, local do ISS, alíquota do IRRF), líquido recalculado e conclusão "não validado".'),
  ('F-18', 4, 'Doc 09 (riscos e dúvidas)',
   'Dois riscos (Meia Ponte com os mesmos sócios; ST interestadual sem inscrição) e três dúvidas (IPI, monofásico, transferência GO → SC) com a posição do grupo e a fonte.'),
  ('F-19', 4, 'Doc 09 (premissas e fontes); Doc 10 (IA)',
   'Premissas PR-D3-01 a PR-D3-04, fontes oficiais com data de consulta e diário de IA com a regra de revisão humana e de nenhum valor digitado.')
  ) AS v(cod, nota, ref, just)
 WHERE av.criterio_id = c.id AND c.codigo = v.cod AND c.dossie = 'D3' AND av.dossie = 'D3';

DO $$
BEGIN
  IF (SELECT count(*) FROM auditoria.avaliacao_conformidade
       WHERE dossie = 'D3' AND nota IS NOT NULL AND status_validacao = 'pendente_revisao') <> 19 THEN
    RAISE EXCEPTION 'Esperadas 19 notas gravadas; nada foi gravado.';
  END IF;
END $$;

SELECT c.bloco, c.codigo, av.nota FROM auditoria.avaliacao_conformidade av
  JOIN auditoria.criterio_conformidade c ON c.id = av.criterio_id
 WHERE av.dossie = 'D3' ORDER BY c.codigo;

COMMIT;
