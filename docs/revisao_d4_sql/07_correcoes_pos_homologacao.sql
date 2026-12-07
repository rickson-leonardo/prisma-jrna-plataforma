-- D4 · SQL 07: duas correções de texto encontradas na revisão final do pacote (07/12/2026).
-- 1. Doc 08 (parecer_grupo_economico): a vedação aplicável entre duas empresas do Simples é o inciso III do art. 3º, § 4º,
--    da LC 123/2006, não o inciso IV (que trata de participação em empresa NÃO beneficiada pela lei).
-- 2. Doc 09 (conclusão): a frase "permanece em situação pendente de revisão" ficou desatualizada depois do SQL 06.
-- As seções continuam homologadas; a justificativa da contadora registra a correção.
-- Rodar UMA vez, depois do SQL 06. Se rodar de novo, a trava para com "já aplicado".
BEGIN;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM erp.documento_secao WHERE dossie = 'D4' AND status_validacao = 'pendente_revisao') THEN
    RAISE EXCEPTION 'Rode antes o SQL 06.';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM erp.documento_secao WHERE chave = 'sec:d4:08:parecer_grupo_economico' AND conteudo_md LIKE '%(art. 3º, § 4º, IV e V)%') THEN
    RAISE EXCEPTION 'SQL 07 já aplicado (Doc 08 já cita o inciso III). Não rode de novo.';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM erp.documento_secao WHERE chave = 'sec:d4:09:conclusao' AND conteudo_md LIKE '%Cada registro permanece em situação pendente de revisão para conferência e homologação formal pela contadora responsável técnica.%') THEN
    RAISE EXCEPTION 'Texto do Doc 09 diferente do conferido. Nada foi gravado.';
  END IF;
END $$;

UPDATE erp.documento_secao SET
  conteudo_md = replace(conteudo_md,
    'A LC nº 123/2006 veda o regime à empresa cujo sócio participe de outra empresa ou seja administrador ou equiparado de outra pessoa jurídica com fins lucrativos, quando a receita bruta global ultrapassa o limite (art. 3º, § 4º, IV e V). A atuação de sócio da Rota Sul como gestor de fato da Meia Ponte, inclusive por procuração, aproxima o caso do inciso V.',
    'A LC nº 123/2006 veda o regime quando a pessoa física sócia de uma empresa do Simples Nacional também é sócia de outra empresa beneficiada pela lei, ou quando o sócio é administrador ou equiparado de outra pessoa jurídica com fins lucrativos, desde que a receita bruta global ultrapasse o limite (art. 3º, § 4º, III e V). Como a Meia Ponte está em nome de terceira pessoa, o inciso III depende de reconhecer a sociedade de fato. Já a atuação de sócio da Rota Sul como gestor de fato da Meia Ponte, inclusive por procuração, aproxima o caso do inciso V.'),
  justificativa_contadora = justificativa_contadora || ' Correção de 07/12/2026: vedação do art. 3º, § 4º, citada pelos incisos III e V.',
  atualizado_em = now()
 WHERE chave = 'sec:d4:08:parecer_grupo_economico';

UPDATE erp.documento_secao SET
  conteudo_md = replace(conteudo_md,
    'Cada registro permanece em situação pendente de revisão para conferência e homologação formal pela contadora responsável técnica.',
    'Os registros da matriz foram conferidos e homologados pela contadora responsável técnica.'),
  justificativa_contadora = justificativa_contadora || ' Correção de 07/12/2026: situação da matriz atualizada após a homologação.',
  atualizado_em = now()
 WHERE chave = 'sec:d4:09:conclusao';

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM erp.documento_secao WHERE dossie = 'D4'
              AND (conteudo_md LIKE '%§ 4º, IV e V)%' OR conteudo_md LIKE '%permanece em situação pendente%')) THEN
    RAISE EXCEPTION 'A troca de texto não ocorreu; nada foi gravado.';
  END IF;
  IF EXISTS (SELECT 1 FROM erp.documento_secao WHERE dossie = 'D4' AND status_validacao <> 'homologado_contadora') THEN
    RAISE EXCEPTION 'Alguma seção do D4 saiu da homologação; nada foi gravado.';
  END IF;
END $$;

SELECT chave, status_validacao, right(justificativa_contadora, 90) AS justificativa
  FROM erp.documento_secao
 WHERE chave IN ('sec:d4:08:parecer_grupo_economico', 'sec:d4:09:conclusao');

COMMIT;
