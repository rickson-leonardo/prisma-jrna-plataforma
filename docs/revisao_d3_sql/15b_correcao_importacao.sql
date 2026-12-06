-- D3 · SQL 15b: correções que o SQL 15 não cobriu (gerado por docs/revisao_d3_sql/gerar_sql15b.py; não editar à mão).
-- Fonte: os próprios PDFs do acervo D4. Rodar uma vez só, depois do SQL 15.
-- Tudo ou nada: cada seção confere a contagem; se não bater, nada é gravado. Nada do D2 é alterado.
-- Redigido com apoio de IA (Claude).
BEGIN;

-- ===== G13: data de emissão das 14 NF-e de compra =====
-- As da Rota Sul foram gravadas com a data do pagamento (nome do arquivo); o PDF traz a emissão 1 a 3 dias antes.
-- As de Goiânia já estão certas e não mudam (o UPDATE só toca a data diferente).
CREATE TEMP TABLE g13_data (chave text PRIMARY KEY, data date) ON COMMIT DROP;
INSERT INTO g13_data VALUES
  ('nrm:df:extdoc:D4/Goiania_PDFs_individuais/2026-01/Movimentacao/G001_2026-01-02_PIX657942_01_NFe-compra-41237.pdf:1', DATE '2026-01-02'),
  ('nrm:df:extdoc:D4/Goiania_PDFs_individuais/2026-02/Movimentacao/G001_2026-02-02_PIX524874_01_NFe-compra-41244.pdf:1', DATE '2026-01-30'),
  ('nrm:df:extdoc:D4/Goiania_PDFs_individuais/2026-03/Movimentacao/G001_2026-03-02_PIX279096_01_NFe-compra-41251.pdf:1', DATE '2026-02-27'),
  ('nrm:df:extdoc:D4/Goiania_PDFs_individuais/2026-04/Movimentacao/G002_2026-04-01_PIX997215_01_NFe-compra-41258.pdf:1', DATE '2026-03-31'),
  ('nrm:df:extdoc:D4/Goiania_PDFs_individuais/2026-05/Movimentacao/G004_2026-05-04_PIX211611_01_NFe-compra-41265.pdf:1', DATE '2026-04-30'),
  ('nrm:df:extdoc:D4/Goiania_PDFs_individuais/2026-06/Movimentacao/G003_2026-06-01_PIX795294_01_NFe-compra-41272.pdf:1', DATE '2026-05-29'),
  ('nrm:df:extdoc:D4/Goiania_PDFs_individuais/2026-07/Movimentacao/G002_2026-07-01_PIX428945_01_NFe-compra-41279.pdf:1', DATE '2026-06-30'),
  ('nrm:df:extdoc:D4/Goiania_PDFs_individuais/2026-08/Movimentacao/G003_2026-08-03_PIX931806_01_NFe-compra-41286.pdf:1', DATE '2026-07-31'),
  ('nrm:df:extdoc:D4/Individuais_parte1_2025-02_a_2025-05/2025-02/Matriz/M28_2025-02-28_DEB297080_01_NFe-compra-001830.pdf:1', DATE '2025-02-27'),
  ('nrm:df:extdoc:D4/Individuais_parte3_2025-10_a_2026-01_1/2026-01/Matriz/M23_2026-01-25_DEB681881_01_NFe-compra-001838.pdf:1', DATE '2026-01-23'),
  ('nrm:df:extdoc:D4/Individuais_parte4_2026-02_a_2026-05/2026-02/Matriz/M15_2026-02-16_DEB407871_01_NFe-compra-001861.pdf:1', DATE '2026-02-13'),
  ('nrm:df:extdoc:D4/Individuais_parte4_2026-02_a_2026-05/2026-04/Matriz/M19_2026-04-19_DEB509784_01_NFe-compra-001862.pdf:1', DATE '2026-04-17'),
  ('nrm:df:extdoc:D4/Individuais_parte5_2026-06_a_2026-08_2/2026-07/Matriz/M11_2026-07-12_DEB229755_01_NFe-compra-001872.pdf:1', DATE '2026-07-10'),
  ('nrm:df:extdoc:D4/Individuais_parte5_2026-06_a_2026-08_2/2026-08/Matriz/M28_2026-08-28_DEB468332_01_NFe-compra-001875.pdf:1', DATE '2026-08-27');

DO $$ DECLARE n int; BEGIN
  SELECT count(*) INTO n FROM (SELECT 1 FROM erp.documento_fiscal d JOIN g13_data g ON g.chave = d.chave WHERE d.tipo_documento = 'NFe_compra' AND d.estabelecimento_id IN ((SELECT id FROM erp.estabelecimento WHERE chave IN ('est:rota_sul_d4:matriz', 'est:rota_sul_d4:filial_itajai', 'est:meia_ponte:matriz')))) x;
  IF n <> 14 THEN RAISE EXCEPTION 'G13 NF-e de compra achadas: esperado 14, achado %', n; END IF;
END $$;
UPDATE erp.documento_fiscal d SET data_emissao = g.data FROM g13_data g WHERE g.chave = d.chave AND d.data_emissao <> g.data;
DO $$ DECLARE n int; BEGIN
  SELECT count(*) INTO n FROM (SELECT 1 FROM erp.documento_fiscal d JOIN g13_data g ON g.chave = d.chave WHERE d.data_emissao = g.data) x;
  IF n <> 14 THEN RAISE EXCEPTION 'G13 NF-e de compra com a data do PDF: esperado 14, achado %', n; END IF;
END $$;

-- ===== CCB CCB-2025-2221: liberação de crédito e contrato =====
-- A CCB é dívida pessoal da sócia Helena Duarte Lima (emitente/devedora); o crédito entrou na conta da Rota Sul
-- "por ordem expressa da EMITENTE". Para a empresa, a outra parte do comprovante é a sócia, não a própria empresa.
UPDATE erp.comprovante SET contraparte_pessoa_id = (SELECT id FROM erp.pessoa WHERE chave = 'pes:pf:helena_duarte_lima')
 WHERE chave = 'nrm:comp:extdoc:D4/M25_2025-04-18_EMP2221_03_Comprovante-liberacao-credito.pdf:1' AND contraparte_pessoa_id IN ((SELECT id FROM erp.pessoa WHERE chave IN ('pes:pj:12345678000190', 'pes:pj:12345678000277', 'pes:pj:41234567000101')));
DO $$ DECLARE n int; BEGIN
  SELECT count(*) INTO n FROM (SELECT 1 FROM erp.comprovante c JOIN erp.pessoa p ON p.id = c.contraparte_pessoa_id WHERE c.chave = 'nrm:comp:extdoc:D4/M25_2025-04-18_EMP2221_03_Comprovante-liberacao-credito.pdf:1' AND p.chave = 'pes:pf:helena_duarte_lima') x;
  IF n <> 1 THEN RAISE EXCEPTION 'CCB liberação com a sócia como outra parte: esperado 1, achado %', n; END IF;
END $$;
-- O número do contrato tinha o texto da conta pessoal; a data era a da liberação (a CCB foi emitida antes).
UPDATE erp.contrato_credito SET numero_contrato = 'CCB-2025-2221', data_contratacao = DATE '2025-04-16' WHERE chave = 'nrm:ccred:extdoc:D4/M25_2025-04-18_EMP2221_01_CCB.pdf:1';
DO $$ DECLARE n int; BEGIN
  SELECT count(*) INTO n FROM (SELECT 1 FROM erp.contrato_credito WHERE chave = 'nrm:ccred:extdoc:D4/M25_2025-04-18_EMP2221_01_CCB.pdf:1' AND numero_contrato = 'CCB-2025-2221' AND data_contratacao = DATE '2025-04-16') x;
  IF n <> 1 THEN RAISE EXCEPTION 'CCB número e data do contrato: esperado 1, achado %', n; END IF;
END $$;

COMMIT;
