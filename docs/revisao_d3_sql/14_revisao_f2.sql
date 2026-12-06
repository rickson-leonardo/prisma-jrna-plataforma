-- D3 · Revisão da F2 (inventário de obrigações), com os achados da F6. Tudo ou nada. Idempotente.
-- Muda texto e aplicabilidade das obrigações; não grava nenhum valor calculado.
-- DIFAL fica 'pendente_revisao': a contadora confirma no STF a situação da ADI 5464.
-- Redigido com apoio de IA (Claude).
BEGIN;

-- 1) GNRE-ST: o que a F6 achou (MVA ajustada indevida; ST não retida em notas para o ES).
UPDATE erp.obrigacao_fiscal SET
  justificativa_aplicabilidade = 'GNREs pagas para DF, MG e ES; a Carta dos Sócios diz não saber se há inscrição de substituto nesses estados. '
    || 'A F6 achou ST calculada com MVA ajustada (optante usa a MVA original, Conv. ICMS 142/2018, cl. 11ª, § 1º) e notas para o ES sem ST retida (Doc 06, V-01 e V-02).',
  data_consulta = DATE '2026-12-05', status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Obrigação aplicável: vendas interestaduais de pneus e câmaras sujeitas a ST. Achados V-01 e V-02 no Doc 06.'
WHERE chave = 'ob:d3:gnre-st';

-- 2) DIFAL: optante remetente não recolhe DIFAL na venda a não contribuinte de outra UF.
UPDATE erp.obrigacao_fiscal SET
  nome = 'DIFAL em vendas a consumidor final de outra UF (optante remetente)',
  aplica_rota_sul = false,
  condicao_obrigatoriedade = 'Venda interestadual a não contribuinte por remetente do regime normal',
  justificativa_aplicabilidade = 'O STF afastou a cobrança do DIFAL do optante do Simples na venda a não contribuinte (ADI 5464, cláusula nona do Conv. ICMS 93/2015). '
    || 'A empresa pagou DIFAL nessas vendas: valor a pedir de volta (Doc 06, V-04).',
  fonte_normativa = 'STF, ADI 5464; LC nº 190/2022; Convênio ICMS 236/2021; Resposta à Consulta SEFAZ-SP nº 34088/2026',
  link_oficial = 'https://legislacao.fazenda.sp.gov.br/Paginas/RC34088_2026.aspx',
  data_consulta = DATE '2026-12-05', status_validacao = 'pendente_revisao',
  apontamento_auditoria = 'Confirmar no portal do STF o julgamento de mérito da ADI 5464 e se a regra vale para GO como UF de origem.'
WHERE chave = 'ob:d3:difal';

-- 3) PGDAS-D: segregar a revenda de importados no Anexo II.
UPDATE erp.obrigacao_fiscal SET
  justificativa_aplicabilidade = 'Receita segregada por atividade, mercado, UF e tratamento (ST, monofásico). '
    || 'A revenda de mercadoria importada pela própria empresa vai para o Anexo II (importador equiparado a industrial); as declarações usaram só o Anexo I (Doc 06, V-03).',
  fonte_normativa = 'LC nº 123/2006, arts. 18, § 4º, II, e 25; Resolução CGSN nº 140/2018, arts. 25, § 1º, II, e 38',
  data_consulta = DATE '2026-12-05', status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Obrigação mensal do optante. A segregação no Anexo II pede retificação do PGDAS-D (achado V-03).'
WHERE chave = 'ob:d3:pgdas-d';

-- 4) DARF de IPI: não é obrigação do optante. IPI da importação é pago no desembaraço; IPI da revenda está no DAS.
UPDATE erp.obrigacao_fiscal SET
  nome = 'IPI da revenda por DARF (não se aplica ao optante)',
  aplica_rota_sul = false,
  prazo_texto = 'Não se aplica',
  condicao_obrigatoriedade = 'Importador equiparado a industrial no regime normal',
  justificativa_aplicabilidade = 'No Simples, o IPI da revenda está dentro do DAS (Anexo II) e o optante não tem crédito de IPI. '
    || 'O IPI da importação é pago no registro da DI. Os DARFs de IPI pagos fora do DAS são indevidos (Doc 06, V-03).',
  fonte_normativa = 'LC nº 123/2006, arts. 13, I e IV, e § 1º, XII, e 23; RIPI (Decreto nº 7.212/2010), art. 9º, I',
  data_consulta = DATE '2026-12-05', status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Não aplicável ao optante. Os DARFs pagos entram como indébito no achado V-03 do Doc 06.'
WHERE chave = 'ob:d3:darf-ipi';

-- 5) EFD ICMS/IPI: dispensa do optante, salvo se passar do sublimite estadual.
UPDATE erp.obrigacao_fiscal SET
  justificativa_aplicabilidade = 'Optante do Simples é dispensado. A exceção é a empresa que passa do sublimite estadual e recolhe ICMS fora do DAS; o RBT12 de 2026 está abaixo dele.',
  fonte_normativa = 'Ajuste SINIEF 02/2009; LC nº 123/2006, art. 19; RCTE-GO',
  data_consulta = DATE '2026-12-05', status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Não aplicável enquanto a receita ficar abaixo do sublimite.'
WHERE chave = 'ob:d3:efd-icms-ipi';

-- 6) Demais: aplicáveis como estão.
UPDATE erp.obrigacao_fiscal SET
  data_consulta = DATE '2026-12-05', status_validacao = 'homologado_contadora',
  justificativa_contadora = 'Revisada na F2 em 05/12/2026: aplicável à operação de Goiânia, prazo e fonte conferidos.'
WHERE chave IN ('ob:d3:di-siscomex', 'ob:d3:nfe-entrada-imp', 'ob:d3:dare-icms-imp', 'ob:d3:nfe-saida', 'ob:d3:icms-st-go',
                'ob:d3:das', 'ob:d3:destda', 'ob:d3:defis', 'ob:d3:inventario')
  AND status_validacao <> 'homologado_contadora';

-- 7) Obrigação que faltava: Livro Registro de Entradas do optante contribuinte do ICMS.
INSERT INTO erp.obrigacao_fiscal
    (chave, empresa_id, ordem, codigo, nome, orgao, esfera, periodicidade, prazo_texto, condicao_obrigatoriedade,
     aplica_rota_sul, justificativa_aplicabilidade, raia_fluxo, etapa_fluxo, fonte_normativa, link_oficial, data_consulta,
     origem_registro, status_validacao, justificativa_contadora)
SELECT 'ob:d3:reg-entradas', e.id, 15, 'REG-ENTRADAS', 'Livro Registro de Entradas (modelo 1 ou 1-A)', 'SEFAZ-GO', 'estadual', 'mensal',
       'Escrituração das entradas do mês', 'Optante do Simples contribuinte do ICMS', true,
       'Entradas de pneus e câmaras importados (NF-e de entrada de importação) e compras no mercado interno.',
       'fiscal', 4, 'Resolução CGSN nº 140/2018, art. 63, III', NULL, DATE '2026-12-05',
       'usuario', 'homologado_contadora', 'Livro obrigatório do optante contribuinte do ICMS.'
  FROM erp.empresa e WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

SELECT ordem, codigo, aplica_rota_sul, status_validacao FROM erp.obrigacao_fiscal ORDER BY ordem;

COMMIT;
