-- Rodar ANTES e DEPOIS da migração 011 e comparar: o resultado do D1 e do D2 tem de ser idêntico.
-- (Se algo mudar, não seguir com o merge: me mande os dois resultados.)
SELECT 'quarentena' AS fonte, dossie, modulo AS item, status_validacao AS detalhe, count(*)::text AS valor
  FROM auditoria.vw_pendencias_quarentena WHERE dossie IN ('D1', 'D2') GROUP BY 1, 2, 3, 4
UNION ALL
SELECT 'placar', dossie, matriz, empresa_chave, iabp_total::text
  FROM auditoria.vw_placar_conformidade WHERE dossie IN ('D1', 'D2')
ORDER BY 1, 2, 3, 4;
