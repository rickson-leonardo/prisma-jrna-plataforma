-- D3 · Revisão da F8 (auditoria da NFS-e 2026/000184 da Horizonte). Tudo ou nada. Idempotente.
-- Pode rodar antes do 15 (correção dos dados importados): a F8 não usa esses dados.
-- Fontes conferidas em 05/12/2026: enunciado e DANFSe (pasta D3), LC 116/2003, IN RFB 1.234/2012 (Anexo I,
-- redação da IN RFB 1.540/2015) e tabela de códigos nacionais da NFS-e.
-- Nenhum valor calculado é gravado: retenções corretas, total e líquido saem do motor (motor_fiscal.auditar_retencoes).
-- Redigido com apoio de IA (Claude).
BEGIN;

-- 1) Alíquotas de retenção do código 6190 (demais serviços): total de 9,45%.
UPDATE erp.parametro_legal SET
  norma_citada = 'IN RFB nº 1.234/2012, art. 2º e Anexo I, código 6190 (demais serviços), redação da IN RFB nº 1.540/2015: total de 9,45%',
  data_consulta = DATE '2026-12-05', status_validacao = 'homologado_contadora',
  apontamento_auditoria = NULL,
  justificativa_contadora = 'Projeto de engenharia sem emprego de materiais entra em "demais serviços" (código 6190). Soma das quatro alíquotas = 9,45%, conforme o Anexo I.'
WHERE chave LIKE 'par:d3:in1234:6190:%';

-- 2) Premissas (Doc 09): subitem nacional fixado em 07.03.02.
UPDATE erp.consulta_normativa SET
  resposta_autoral = 'Projetos técnicos. O enunciado descreve só a elaboração e entrega de projeto elétrico e de prevenção e combate a incêndio, sem obra, instalação ou materiais. '
    || 'Enquadramento: item 7.03 da lista anexa à LC 116/2003 (elaboração de projetos para trabalhos de engenharia), não 7.02 (execução de obra). '
    || 'Código de tributação nacional da NFS-e: 07.03.02 (anteprojetos, projetos básicos e projetos executivos para trabalhos de engenharia); o 07.03.01 é o de planos diretores e estudos.',
  link_oficial = 'https://www.gov.br/nfse/pt-br/mei-e-demais-empresas/codigos-de-tributacao-nacional-nbs'
WHERE chave = 'cons:d3:f8:q01';

UPDATE erp.consulta_normativa SET
  resposta_autoral = 'A IN RFB 1.234/2012 obriga órgãos, autarquias e fundações federais a reter IR, CSLL, Cofins e PIS/Pasep na fonte, pelas alíquotas do Anexo I conforme a natureza do serviço. '
    || 'A alíquota de IR de 1,5% da nota é a do art. 714 do RIR/2018 (pagamentos entre pessoas jurídicas privadas), não a da IN 1.234. '
    || 'Código 6190 (demais serviços): IR 4,80%, CSLL 1,00%, Cofins 3,00% e PIS/Pasep 0,65%, total de 9,45%.'
WHERE chave = 'cons:d3:f8:q03';

UPDATE erp.consulta_normativa SET
  data_acesso = DATE '2026-12-05', status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Conferida com o enunciado, a DANFSe e a norma citada.'
WHERE chave IN ('cons:d3:f8:q01', 'cons:d3:f8:q02', 'cons:d3:f8:q03');

-- 3) Papel de trabalho: código correto com o subitem nacional.
UPDATE erp.auditoria_folha SET
  conclusao_ou_correcao = 'Subitem 7.03 da LC 116/2003; código nacional 07.03.02 — anteprojetos, projetos básicos e projetos executivos para trabalhos de engenharia'
WHERE chave = 'aud:nfse:nfse-l1';

UPDATE erp.auditoria_folha SET
  status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Conferido com a DANFSe 2026/000184 e o enunciado; valores recalculados pelo motor da plataforma.'
WHERE chave IN ('aud:nfse:nfse-l1', 'aud:nfse:nfse-l2', 'aud:nfse:nfse-l5',
                'aud:nfse:aud-nfse-01', 'aud:nfse:aud-nfse-02', 'aud:nfse:aud-nfse-03', 'aud:nfse:aud-nfse-04');

-- 4) Conclusão do Doc 08 (sem valores: o líquido correto vem da tabela do motor).
INSERT INTO erp.documento_secao
    (chave, empresa_id, documento, ordem, codigo_secao, titulo, conteudo_md, origem_registro, status_validacao, justificativa_contadora, dossie)
SELECT 'sec:d3:08:conclusao', e.id, 'd3_08_auditoria_nfse', 1, 'conclusao', 'Conclusão técnica',
$md$**Classificação: NÃO VALIDADO para pagamento.**

A NFS-e 2026/000184 tem as três inconsistências que o caso anuncia. Cada uma muda o valor que o tomador deve pagar:

| Nº | Item | Na nota | Correto | Fundamento |
|---|---|---|---|---|
| 1 | Código do serviço | 07.02.01 (execução de obra) | 07.03.02 (projetos de engenharia) | LC 116/2003, lista anexa, itens 7.02 e 7.03 |
| 2 | Município do ISS | Brasília/DF, com ISS retido pelo tomador | Goiânia/GO, recolhido pelo prestador; sem retenção | LC 116/2003, arts. 3º (caput) e 6º |
| 3 | IRRF | 1,5% (regra entre empresas privadas) | Alíquota do Anexo I, código 6190 | IN RFB 1.234/2012, art. 2º e Anexo I |

CSLL, Cofins e PIS/Pasep foram informados nas alíquotas certas.

**Providências antes do pagamento**

1. **Prestador (Horizonte):** cancelar a nota e emitir uma NFS-e substituta com o código 07.03.02, incidência em Goiânia e sem ISS retido.
2. **Tomador (financeiro):** pagar o valor líquido recalculado pelo motor (Tabela do papel de trabalho). Recolher as retenções federais por DARF com o código 6190 e informá-las na EFD-Reinf.
3. **Contabilidade do prestador:** registrar a receita como projeto de engenharia, o ISS a recolher em Goiânia e as retenções federais como tributos a compensar.

**Riscos se a nota for paga como está:**
- **Fiscal:** ISS em duplicidade (Brasília e Goiânia). O órgão pagador responde pela retenção de IR feita a menor.
- **Financeiro:** o prestador recebe menos do que deveria.
- **Contábil:** receita classificada como obra e retenções registradas com valores errados.$md$,
       'usuario', 'homologado_contadora', 'Conclusão conferida com o papel de trabalho recalculado pelo motor e com as fontes citadas.', 'D3'
  FROM erp.empresa e WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

SELECT 'parametro' AS item, chave, status_validacao FROM erp.parametro_legal WHERE chave LIKE 'par:d3:in1234:%'
UNION ALL SELECT 'premissa', chave, status_validacao FROM erp.consulta_normativa WHERE chave LIKE 'cons:d3:f8:%'
UNION ALL SELECT 'papel/achado', chave, status_validacao FROM erp.auditoria_folha WHERE chave LIKE 'aud:nfse:%'
UNION ALL SELECT 'secao', chave, status_validacao FROM erp.documento_secao WHERE chave = 'sec:d3:08:conclusao'
ORDER BY 1, 2;

COMMIT;
