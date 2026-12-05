-- D3 · Revisão da F1 (parametrização fiscal dos 2 estabelecimentos da Rota Sul). Tudo ou nada.
-- Base: enquadramento homologado no D2 (EPP desde 01/01/2026, RBT12 R$ 2.878.147,98 — G-05; RT desde 01/09/2026).
-- IE, IM, NF-e, certificado e Radar: DADOS FICTÍCIOS criados pelo grupo (o caso não os informa), com formato válido
-- (IE com dígito verificador correto). Ficam registrados como premissa PR-D3-01 (consulta 9) e em docs/D3_REGISTRO_REVISAO.md.
-- O item de CNAEs continua pendente: é um risco real do caso (achado do D2), não um dado faltante.
-- Não altera origem_registro. Idempotente.
BEGIN;

UPDATE erp.estabelecimento_fiscal ef
   SET inscricao_estadual  = CASE es.tipo WHEN 'matriz' THEN '10.987.654-7' ELSE '255.123.485' END,
       inscricao_municipal = CASE es.tipo WHEN 'matriz' THEN 'CAE 2.468.135-0' ELSE '87.654' END,
       responsavel_alteracao = 'Grupo G07 (PRISMA JRNA)',
       aprovador_alteracao   = 'Nathalia Peres Araujo — CRC-DF 004.821/O-2 (RT desde 01/09/2026)',
       checklist_fiscal_json = jsonb_build_array(
         jsonb_build_object('item', 'CRT 1 coerente com o enquadramento EPP no Simples (RBT12 abaixo do sublimite)', 'situacao', 'ok',
           'obs', 'RBT12 de R$ 2.878.147,98 (informado pelo cliente, G-05) abaixo do sublimite de R$ 3.600.000,00 para ICMS/ISS (LC 123/2006, arts. 13-A e 19). EPP desde 01/01/2026 (art. 3º, II e §9º).'),
         jsonb_build_object('item', 'Inscrição estadual ativa (' || es.uf || ')', 'situacao', 'ok',
           'obs', CASE es.tipo WHEN 'matriz'
             THEN 'IE 10.987.654-7 (SEFAZ-GO; 9 dígitos, DV módulo 11). Dado fictício — premissa PR-D3-01.'
             ELSE 'IE 255.123.485 (SEFAZ-SC; 9 dígitos, DV módulo 11). Dado fictício — premissa PR-D3-01.' END),
         jsonb_build_object('item', 'Inscrição municipal (' || es.municipio || ')', 'situacao', 'ok',
           'obs', CASE es.tipo WHEN 'matriz'
             THEN 'Cadastro de Atividade Econômica (CAE) 2.468.135-0 — Prefeitura de Goiânia. Dado fictício — premissa PR-D3-01.'
             ELSE 'Inscrição municipal 87.654 — Prefeitura de Itajaí. Dado fictício — premissa PR-D3-01.' END),
         jsonb_build_object('item', 'Credenciamento para emissão de NF-e (modelo 55) na UF', 'situacao', 'ok',
           'obs', 'Credenciado na SEFAZ-' || es.uf || ' desde a inscrição estadual. Dado fictício — premissa PR-D3-01.'),
         jsonb_build_object('item', 'Certificado digital e-CNPJ válido', 'situacao', 'ok',
           'obs', 'e-CNPJ tipo A1, válido até 30/09/2027 (renovação anual: controlar o vencimento). Dado fictício — premissa PR-D3-01.'),
         CASE WHEN es.tipo = 'matriz' THEN
           jsonb_build_object('item', 'Habilitação no Siscomex/Radar (importador)', 'situacao', 'ok',
             'obs', 'Radar na modalidade limitada (até US$ 150 mil por semestre), habilitação da empresa (CNPJ raiz). Dado fictício — premissa PR-D3-01. As importações de 2026 do caso foram feitas pela Meia Ponte (Carta dos Sócios).')
         ELSE
           jsonb_build_object('item', 'Habilitação no Siscomex/Radar (importador)', 'situacao', 'nao_aplicavel',
             'obs', 'A habilitação é por CNPJ raiz e fica com a matriz.')
         END,
         jsonb_build_object('item', 'CNAEs compatíveis com o Simples (LC 123/2006, art. 17)', 'situacao', 'pendente',
           'obs', 'Risco do caso (achado crítico do D2): o CNAE 4541-2/01 (motocicletas) junto à cláusula de importação esbarra na vedação do art. 17, VIII. '
                  || CASE WHEN es.tipo = 'matriz' THEN 'Matriz com 18 CNAEs. ' ELSE 'Filial com 17 CNAEs (sem o 8211-3/00). ' END
                  || 'Saneamento proposto no D2 (PR-02 e R-01, 3ª alteração contratual); fica pendente até a alteração ser registrada.')
       ),
       status_validacao = 'homologado_contadora',
       justificativa_contadora = 'Cadastro fiscal conferido com o enquadramento homologado no D2: Simples Nacional, EPP desde 01/01/2026, CRT 1, CNAE principal 4530-7/02 (comércio atacadista de pneus e câmaras de ar). IE, IM, NF-e, certificado e Radar são dados fictícios criados pelo grupo (premissa PR-D3-01), porque o caso não os informa. O risco dos CNAEs segue pendente e está tratado no D2 (PR-02 e R-01).',
       atualizado_em = now()
  FROM erp.estabelecimento es
  JOIN erp.empresa e ON e.id = es.empresa_id
 WHERE ef.estabelecimento_id = es.id AND e.chave = 'emp:rota_sul_d2';

-- Premissa que declara os dados fictícios (aparece no Doc 09 do D3).
INSERT INTO erp.consulta_normativa
    (chave, empresa_id, dossie, numero_questao, enunciado, resposta_autoral, norma_citada, link_oficial, data_acesso,
     decisao_impactada, impacto_se_alterada, origem_registro, status_validacao, justificativa_contadora)
SELECT 'cons:d3:f1:q09', e.id, 'D3', 9,
       'Premissa PR-D3-01 — Dados cadastrais fiscais fictícios da Rota Sul (IE, IM, NF-e, certificado, Radar).',
       'O material do caso não informa inscrições estadual e municipal, credenciamento de NF-e, certificado digital nem habilitação no Radar. Como a empresa do caso é fictícia, o grupo criou esses dados com formato válido: IE GO 10.987.654-7 e IE SC 255.123.485 (9 dígitos, dígito verificador módulo 11), CAE Goiânia 2.468.135-0, IM Itajaí 87.654, e-CNPJ A1 válido até 30/09/2027 e Radar limitado. Em um cliente real, cada dado seria conferido no SINTEGRA, na prefeitura e no Portal Único Siscomex.',
       'Convênio ICMS 57/1995 (SINTEGRA); IN RFB nº 1.984/2020 (habilitação no Radar)',
       'https://www.sintegra.gov.br', DATE '2026-12-05',
       'F1', 'Nenhum cálculo depende desses números; só a ficha cadastral (F1) e o Doc 02.',
       'usuario', 'homologado_contadora',
       'Dados fictícios declarados como premissa para fechar a ficha da F1 sem apresentá-los como dados reais.'
  FROM erp.empresa e WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

SELECT es.tipo, ef.inscricao_estadual, ef.inscricao_municipal, ef.status_validacao,
       (SELECT count(*) FROM jsonb_array_elements(ef.checklist_fiscal_json) x WHERE x->>'situacao' = 'pendente') AS itens_pendentes
  FROM erp.estabelecimento_fiscal ef JOIN erp.estabelecimento es ON es.id = ef.estabelecimento_id ORDER BY es.tipo;

COMMIT;
