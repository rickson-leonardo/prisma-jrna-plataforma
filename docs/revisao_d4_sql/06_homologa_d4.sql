-- D4 · SQL 06: homologação do Dossiê 4 pela RT.
-- Abrange: as 59 seções de texto (Docs 00 a 11), os 22 critérios da régua, as 2 linhas de premissas apuradas,
-- as 1.122 classificações bancárias e as 13 evidências selecionadas da matriz (seção 8).
-- O texto não muda; só o status e a justificativa da contadora. Única exceção: tira a quebra de linha
-- que sobrou no início dos 14 textos do SQL 05 (só espaço em branco).
-- As 752 evidências NÃO selecionadas ficam como estão: são o inventário de apoio e não entram nos documentos.
-- Rodar UMA vez, depois do SQL 05. Se rodar de novo, a trava para com "já aplicado".
BEGIN;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM erp.documento_secao WHERE dossie = 'D4' AND conteudo_md LIKE 'Em redação pela RT%') THEN
    RAISE EXCEPTION 'Rode antes o SQL 05.';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM erp.documento_secao WHERE dossie = 'D4' AND status_validacao = 'pendente_revisao') THEN
    RAISE EXCEPTION 'SQL 06 já aplicado (nenhuma seção do D4 pendente). Não rode de novo.';
  END IF;
  IF (SELECT count(*) FROM erp.documento_secao WHERE dossie = 'D4' AND status_validacao = 'pendente_revisao') <> 59
  OR (SELECT count(*) FROM auditoria.avaliacao_conformidade WHERE dossie = 'D4' AND status_validacao = 'pendente_revisao' AND nota IS NOT NULL) <> 22
  OR (SELECT count(*) FROM erp.d4_premissas_apuradas WHERE status_validacao = 'pendente_revisao') <> 2
  OR (SELECT count(*) FROM erp.d4_classificacao_bancaria WHERE status_validacao = 'pendente_revisao') <> 1122
  OR (SELECT count(*) FROM erp.d4_evidencia_documental WHERE selecionada AND status_validacao = 'pendente_revisao') <> 13 THEN
    RAISE EXCEPTION 'Contagens do D4 diferentes das conferidas (59 seções, 22 critérios, 2 premissas, 1122 classificações, 13 evidências). Nada foi gravado.';
  END IF;
END $$;

-- Espaço em branco no início dos textos do SQL 05
UPDATE erp.documento_secao SET conteudo_md = btrim(conteudo_md, E'\r\n ')
 WHERE dossie = 'D4' AND conteudo_md ~ '^\s';

UPDATE erp.documento_secao SET
  status_validacao = 'homologado_contadora',
  justificativa_contadora = CASE documento
    WHEN 'd4_00_indice'        THEN 'Apresentação e síntese em cinco pontos conferidas com as conclusões dos Docs 01 a 09; sem valores digitados.'
    WHEN 'd4_01_normas'        THEN 'Respostas da Parte I conferidas na LC 214/2025, na LC 123/2006 (redação da LC 227/2026) e nas Resoluções CGSN 186, 194 e 196/2026; prazos de opção e cancelamento conferidos.'
    WHEN 'd4_02_enquadramento' THEN 'Receitas, limites do Simples e sublimite conferidos com as tabelas geradas a partir dos documentos do acervo.'
    WHEN 'd4_03_clientes'      THEN 'Perfil B2B/B2C e interestadual conferido com as NF-e e os recebimentos; respostas II-4 a II-9 ligadas às tabelas.'
    WHEN 'd4_04_aquisicoes'    THEN 'Compras, importações e serviços conferidos com as DI, as NF-e de entrada e os extratos; respostas II-10 a II-17 ligadas às tabelas.'
    WHEN 'd4_05_simulacao'     THEN 'Simulação dos Modelos A e B conferida com as premissas apuradas e as alíquotas didáticas do enunciado; quadro da seção 9 completo.'
    WHEN 'd4_06_divergencias'  THEN 'Divergências e lacunas conferidas: PGDAS-D × NF-e da Meia Ponte, ausência de contabilidade e de PGDAS-D de 08/2026, movimentos sem valor.'
    WHEN 'd4_07_recomendacao'  THEN 'Recomendação por empresa dentro da seção 11 do enunciado; plano de 2027 com prazo e responsável, alinhado à janela de cancelamento até 20/12/2026.'
    WHEN 'd4_08_parecer_carta' THEN 'Parecer conferido na LC 123/2006 (arts. 3º, 13-A, 20, 29 e 34), no CTN e no Código Civil; posição ética conferida na NBC PG 01 e na NBC PG 100.'
    WHEN 'd4_09_evidencias'    THEN 'Matriz de evidências conferida: as 12 categorias da seção 8 com documento, competência e informação extraída.'
    WHEN 'd4_10_premissas'     THEN 'Premissas, riscos, dúvidas e fontes oficiais conferidos com o levantamento normativo.'
    WHEN 'd4_11_ia'            THEN 'Declaração de uso de IA conferida com o registro de revisão do D4; correções humanas registradas.'
  END,
  atualizado_em = now()
 WHERE dossie = 'D4' AND status_validacao = 'pendente_revisao';

UPDATE auditoria.avaliacao_conformidade SET status_validacao = 'homologado_contadora', atualizado_em = now()
 WHERE dossie = 'D4' AND status_validacao = 'pendente_revisao' AND nota IS NOT NULL;

UPDATE erp.d4_premissas_apuradas SET status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Premissas recalculadas a partir das NF-e, DI e extratos de 01 a 08/2026; conferidas com consulta independente ao banco.',
  atualizado_em = now()
 WHERE status_validacao = 'pendente_revisao';

UPDATE erp.d4_classificacao_bancaria SET status_validacao = 'homologado_contadora',
  justificativa_contadora = CASE creditavel_ibs_cbs
    WHEN 'verificar' THEN 'Classificação aceita; crédito incerto (regime do locador ou prestador não informado no acervo), tratado como tal nos Docs 04 a 06.'
    ELSE 'Classificação por regra do histórico bancário aceita; creditabilidade conforme a categoria.'
  END,
  atualizado_em = now()
 WHERE status_validacao = 'pendente_revisao';

UPDATE erp.d4_evidencia_documental SET status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Evidência selecionada para a matriz da seção 8; documento conferido no acervo.',
  atualizado_em = now()
 WHERE selecionada AND status_validacao = 'pendente_revisao';

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM erp.documento_secao WHERE dossie = 'D4'
              AND (status_validacao <> 'homologado_contadora' OR coalesce(justificativa_contadora, '') = '')) THEN
    RAISE EXCEPTION 'Sobrou seção do D4 sem homologação ou sem justificativa; nada foi gravado.';
  END IF;
  IF EXISTS (SELECT 1 FROM auditoria.vw_pendencias_quarentena
              WHERE dossie = 'D4' AND status_validacao IN ('pendente_revisao', 'alerta_inconsistencia')) THEN
    RAISE EXCEPTION 'Ainda há pendências do D4 na quarentena; nada foi gravado.';
  END IF;
END $$;

SELECT documento, count(*) AS secoes,
       count(*) FILTER (WHERE status_validacao = 'homologado_contadora') AS homologadas
  FROM erp.documento_secao WHERE dossie = 'D4'
 GROUP BY documento ORDER BY documento;

COMMIT;
