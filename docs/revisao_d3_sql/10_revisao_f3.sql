-- D3 · Revisão da F3 (ficha do produto e resposta ao chamado do TI — Aula 17, slides 29–35). Tudo ou nada. Idempotente.
-- Fonte conferida em 05/12/2026: Convênio ICMS 142/2018, Anexo XVI (CEST 16.003.00 = pneus novos para motocicletas;
-- 16.008.00 = câmaras de ar de borracha; 16.006.00 = pneus recauchutados) e cláusula nona, II (ST não se aplica à
-- transferência interestadual entre estabelecimentos do remetente, exceto se o destinatário for varejista).
-- Não altera origem_registro. Os demais produtos do acervo ficam como estão (fora do escopo: o slide 35 pede UM produto).
BEGIN;

-- 1) Produto-modelo PN-9018.
UPDATE erp.produto
   SET gtin = 'SEM GTIN',
       responsavel_cadastro = 'Grupo G07 (PRISMA JRNA)',
       aprovador_cadastro = 'Nathalia Peres Araujo — CRC-DF 004.821/O-2',
       fonte_normativa = 'NCM 4011.40.00 (TIPI, Decreto nº 11.158/2022: 4011 pneus novos de borracha; 4011.40 dos tipos utilizados em motocicletas); CEST 16.003.00 (Convênio ICMS 142/2018, Anexo XVI, item 3.0); origem 1 = estrangeira, importação direta (Manual da NF-e, tabela de origem)',
       status_validacao = 'homologado_contadora',
       apontamento_auditoria = NULL,
       justificativa_contadora = 'Descrição técnica sustenta a NCM 4011.40.00 (pneu novo, de borracha, para motocicleta). CEST 16.003.00 conferido no Anexo XVI do Convênio 142/2018: é um código distinto da NCM, que indica que o produto está sujeito a ICMS-ST. Origem 1 porque a Rota Sul importa diretamente (se comprasse de outro importador no Brasil, seria origem 2). GTIN: o fabricante não informou código de barras; a NF-e aceita "SEM GTIN".',
       atualizado_em = now()
 WHERE codigo_interno = 'PN-9018';

-- 2) Câmara de ar CA-18 (segundo item, opcional): CEST confirmado, sai do alerta.
UPDATE erp.produto
   SET descricao_tecnica = 'Câmara de ar de borracha para pneu de motocicleta, aro 18',
       gtin = 'SEM GTIN',
       vigente_de = DATE '2026-01-01',
       responsavel_cadastro = 'Grupo G07 (PRISMA JRNA)',
       aprovador_cadastro = 'Nathalia Peres Araujo — CRC-DF 004.821/O-2',
       fonte_normativa = 'NCM 4013.90.00 (TIPI: câmaras de ar de borracha, outras); CEST 16.008.00 (Convênio ICMS 142/2018, Anexo XVI, item 8.0); origem 1 = estrangeira, importação direta',
       status_validacao = 'homologado_contadora',
       apontamento_auditoria = 'Divergência resolvida: a versão 1 usava CEST 16.006.00, que no Anexo XVI é "pneus recauchutados". O correto para câmara de ar é 16.008.00 (já estava no cadastro).',
       justificativa_contadora = 'CEST 16.008.00 conferido no Anexo XVI do Convênio ICMS 142/2018 em 05/12/2026.',
       atualizado_em = now()
 WHERE codigo_interno = 'CA-18';

-- 3) Resposta ao TI: códigos por operação do PN-9018.
UPDATE erp.regra_operacao ro
   SET csosn = v.csosn, cst_pis_cofins = v.cst_pc, cst_ipi = v.cst_ipi, sujeito_st = v.st,
       observacao_ti = v.obs, fonte_normativa = v.fonte, data_consulta = DATE '2026-12-05',
       status_validacao = 'homologado_contadora', justificativa_contadora = v.just, atualizado_em = now()
  FROM (VALUES
   ('IMP', '900', '98', '49', false,
    'Entrada por importação direta: a própria Rota Sul emite a NF-e de entrada, com a DI vinculada. CFOP 3.102 (compra para comercialização vinda do exterior). CSOSN 900 (outros). PIS/Cofins CST 98 e IPI CST 49 (outras entradas): o optante do Simples não aproveita crédito. Os tributos da importação (II, IPI, PIS/Cofins-Importação e ICMS) são pagos no desembaraço, fora do DAS.',
    'Ajuste SINIEF 07/2005 (CFOP 3.102); Manual da NF-e (CSOSN e CST); LC 123/2006, art. 13, §1º, XII e XIII, e',
    'O CFOP depende da operação, não do produto: aqui o fato é uma compra no exterior para revenda.'),
   ('VEN_GO', '202', '99', '99', true,
    'Venda dentro de GO. Como importadora, a Rota Sul é o substituto tributário: retém e paga o ICMS-ST da cadeia. CFOP 5.403 (venda de mercadoria de terceiros, sujeita a ST, como substituto). CSOSN 202: o comprador revende sob ST e não usa crédito. PIS/Cofins e IPI CST 99: no Simples esses tributos estão dentro do DAS.',
    'Ajuste SINIEF 07/2005 (CFOP 5.403); Convênio ICMS 142/2018; Anexo XVI (CEST 16.003.00); RCTE-GO',
    'Pneu está no Anexo XVI do Convênio 142/2018 (sujeito a ST) e o importador é o substituto.'),
   ('VEN_SC', '202', '99', '99', true,
    'Venda de GO para SC. CFOP 6.403 (venda interestadual como substituto). A ST interestadual depende de acordo entre GO e SC para pneus (Convênio ICMS 85/1993); se houver, o ICMS-ST é recolhido para SC (GNRE, ou direto se a Rota Sul tiver inscrição de substituto em SC). Se o comprador não for contribuinte, há DIFAL em vez de ST.',
    'Ajuste SINIEF 07/2005 (CFOP 6.403); Convênio ICMS 85/1993; Convênio ICMS 142/2018',
    'Mesmo produto, outra operação: muda o CFOP (6 = interestadual) e o estado que recebe o ICMS-ST.'),
   ('TRANSF', '400', '49', '99', false,
    'Transferência da matriz (GO) para a filial atacadista (SC). Sem ICMS: transferência entre estabelecimentos do mesmo dono não é fato gerador (STF, ADC 49; LC 204/2023). CFOP 6.409 (transferência de mercadoria sujeita a ST). CSOSN 400 (não tributada). Sem ST: o Convênio 142/2018, cláusula nona, II, exclui a transferência interestadual, salvo se o destino for varejista. A ST será cobrada na venda da filial.',
    'Ajuste SINIEF 07/2005 (CFOP 6.409); LC 87/1996, art. 12, §4º (LC 204/2023); Convênio ICMS 142/2018, cláusula nona, II',
    'Corrigido: a proposta inicial marcava ST na transferência; a cláusula nona, II, afasta a ST quando o destino não é varejista.')
  ) AS v(cod, csosn, cst_pc, cst_ipi, st, obs, fonte, just)
 WHERE ro.codigo_operacao = v.cod
   AND ro.produto_id = (SELECT id FROM erp.produto WHERE codigo_interno = 'PN-9018');

SELECT p.codigo_interno, p.cest, p.gtin, p.status_validacao FROM erp.produto p WHERE p.codigo_interno IN ('PN-9018', 'CA-18');
SELECT codigo_operacao, cfop, csosn, cst_pis_cofins, cst_ipi, sujeito_st, status_validacao FROM erp.regra_operacao ORDER BY ordem;

COMMIT;
