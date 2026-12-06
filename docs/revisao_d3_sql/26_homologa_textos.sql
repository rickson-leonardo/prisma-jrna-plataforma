-- D3 · SQL 26: homologação dos textos dos SQL 21 a 25 (43 seções) e do critério F-04 da régua.
-- Decisão da RT (06/12/2026): homologar os textos como redigidos e conferidos contra os registros já homologados.
-- O texto não muda; só o status e a justificativa da contadora.
-- Rodar UMA vez, depois do SQL 25. Se rodar de novo, a trava para com "já aplicado".
BEGIN;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM erp.documento_secao WHERE chave = 'sec:d3:03:analise_correcoes' AND conteudo_md LIKE 'A primeira proposta%') THEN
    RAISE EXCEPTION 'Rode antes o SQL 25.';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM erp.documento_secao WHERE dossie = 'D3' AND status_validacao = 'pendente_revisao') THEN
    RAISE EXCEPTION 'SQL 26 já aplicado (nenhuma seção do D3 pendente). Não rode de novo.';
  END IF;
  IF (SELECT count(*) FROM erp.documento_secao WHERE dossie = 'D3' AND status_validacao = 'pendente_revisao') <> 43 THEN
    RAISE EXCEPTION 'Esperadas 43 seções pendentes no D3; o banco mudou desde a conferência. Nada foi gravado.';
  END IF;
END $$;

UPDATE erp.documento_secao SET
  status_validacao = 'homologado_contadora',
  justificativa_contadora = CASE documento
    WHEN 'd3_00_indice'           THEN 'Apresentação, escopo e síntese conferidos com as conclusões homologadas dos Docs 04 a 08; sem valores digitados.'
    WHEN 'd3_01_fluxo_obrigacoes' THEN 'Fluxo e aplicabilidade conferidos com o inventário de obrigações homologado (F2), inclusive DARF de IPI, DIFAL e EFD.'
    WHEN 'd3_02_parametrizacao'   THEN 'Enquadramento conferido na LC 123/2006 (arts. 3º, 17 e 29) e no checklist homologado; premissas PR-D3-01 e PR-D3-02 citadas.'
    WHEN 'd3_03_produtos_ti'      THEN 'Resposta ao TI conferida com as regras de operação e a ficha do produto homologadas (F3); correções conferidas com os SQL 02 e 10.'
    WHEN 'd3_04_nfe_importacao'   THEN 'Objetivo e método conferidos com a leitura comentada homologada (F4).'
    WHEN 'd3_05_importacao'       THEN 'Estrutura tributária conferida na legislação citada e com os parâmetros homologados; análise coerente com IMP-01 a IMP-04.'
    WHEN 'd3_06_vendas'           THEN 'Regras conferidas na LC 123/2006, no RIPI e no Convênio 142/2018; método coerente com as tabelas e com V-01 a V-05.'
    WHEN 'd3_07_fechamento'       THEN 'Plano de regularização conferido com os 7 passos homologados de 02/2026 (responsáveis e prazos).'
    WHEN 'd3_08_auditoria_nfse'   THEN 'Respostas ao roteiro conferidas com o enunciado, as consultas Q1 a Q3 e a conclusão homologada.'
    WHEN 'd3_09_premissas'        THEN 'Riscos, dúvidas e premissas conferidos com as consultas normativas homologadas.'
    WHEN 'd3_10_ia'               THEN 'Declaração conferida com o diário de IA homologado; correções humanas conferidas com os SQL de revisão.'
  END,
  atualizado_em = now()
 WHERE dossie = 'D3' AND status_validacao = 'pendente_revisao';

UPDATE auditoria.avaliacao_conformidade SET status_validacao = 'homologado_contadora', atualizado_em = now()
 WHERE dossie = 'D3' AND status_validacao = 'pendente_revisao' AND nota IS NOT NULL;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM erp.documento_secao WHERE dossie = 'D3'
              AND (status_validacao <> 'homologado_contadora' OR coalesce(justificativa_contadora, '') = '')) THEN
    RAISE EXCEPTION 'Sobrou seção do D3 sem homologação ou sem justificativa; nada foi gravado.';
  END IF;
  IF EXISTS (SELECT 1 FROM auditoria.vw_pendencias_quarentena
              WHERE dossie = 'D3' AND status_validacao IN ('pendente_revisao', 'alerta_inconsistencia')) THEN
    RAISE EXCEPTION 'Ainda há pendências do D3 na quarentena; nada foi gravado.';
  END IF;
END $$;

SELECT documento, count(*) AS secoes,
       count(*) FILTER (WHERE status_validacao = 'homologado_contadora') AS homologadas
  FROM erp.documento_secao WHERE dossie = 'D3'
 GROUP BY documento ORDER BY documento;

COMMIT;
