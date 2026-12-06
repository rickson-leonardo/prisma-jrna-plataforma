-- D3 · SQL 22: textos dos Docs 04 a 06 (NF-e de entrada, importação e vendas).
-- Mesmo padrão do SQL 21: abertura antes das tabelas; "analise_*" e "conclusao" depois.
-- As 3 seções já homologadas (leitura do 04 e conclusões do 05 e 06) só mudam de ordem (vão para 90),
-- para ficar depois da análise nova. Texto e homologação delas não mudam.
-- Textos sem valores calculados: remetem às tabelas, cujos números saem do motor.
-- Status pendente_revisao: a RT revisa e homologa na tela.
-- Rodar UMA vez, depois do SQL 21. Se rodar de novo, a trava para com "já aplicado".
-- Redigido com apoio de IA (Claude).
BEGIN;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM erp.documento_secao WHERE chave = 'sec:d3:00:apresentacao') THEN
    RAISE EXCEPTION 'Rode antes o SQL 21.';
  END IF;
  IF EXISTS (SELECT 1 FROM erp.documento_secao WHERE chave IN ('sec:d3:04:objetivo','sec:d3:05:objetivo','sec:d3:06:objetivo')) THEN
    RAISE EXCEPTION 'SQL 22 já aplicado (os Docs 04 a 06 já têm texto novo). Não rode de novo.';
  END IF;
END $$;

UPDATE erp.documento_secao SET ordem = 90
 WHERE dossie = 'D3' AND chave IN ('sec:d3:04:leitura','sec:d3:05:conclusao','sec:d3:06:conclusao');

INSERT INTO erp.documento_secao
  (chave, empresa_id, documento, ordem, codigo_secao, titulo, conteudo_md, origem_registro, status_validacao, dossie)
SELECT v.chave, e.id, v.documento, v.ordem, v.codigo, v.titulo, v.md, 'usuario', 'pendente_revisao', 'D3'
  FROM erp.empresa e,
  (VALUES
-- ===================== Doc 04 — NF-e de entrada de importação =====================
  ('sec:d3:04:objetivo', 'd3_04_nfe_importacao', 1, 'objetivo', 'Objetivo',
$md$Na importação direta, quem emite a nota fiscal de entrada é o próprio importador: a mercadoria chega do exterior sem nota brasileira e a NF-e de entrada é o documento que leva a importação para a escrituração e para o estoque. Este documento faz a **leitura comentada** das NF-e de entrada de 2026, campo a campo, e responde ao produto P5.

As notas e as DIs são da Meia Ponte, que conduziu a operação de Goiânia em 2026 (Carta dos Sócios). A leitura confere se cada nota repete corretamente o que a DI e as guias registram.$md$),
  ('sec:d3:04:metodo', 'd3_04_nfe_importacao', 2, 'metodo', 'Método da leitura',
$md$Cada NF-e foi conferida contra os cinco documentos da mesma importação: o extrato da DI, o comprovante de débito dos tributos federais, a guia do AFRMM, a guia DARE do ICMS e os comprovantes de pagamento. A leitura segue a ordem dos campos da nota:

1. **Identificação** — tipo de nota (entrada de emissão própria), natureza da operação, CFOP e número da DI informada.
2. **Itens** — NCM, quantidade e valor de cada item contra as adições da DI.
3. **Tributos** — II, IPI, PIS e Cofins-importação contra os valores pagos no débito da DI; ICMS contra o DARE.
4. **Despesas aduaneiras** — taxa do Siscomex e AFRMM, que entram na base do ICMS.
5. **Totais** — soma dos itens contra o total da nota e contra o total da DI.

A Tabela 1 mostra os itens com os tributos de cada um; a Tabela 2, os tributos no total da nota; e o quadro de comentários registra a observação técnica de cada campo. A conclusão, no fim, reúne o que confere e os achados NF-01 a NF-06.$md$),
-- ===================== Doc 05 — Tributos na importação =====================
  ('sec:d3:05:objetivo', 'd3_05_importacao', 1, 'objetivo', 'Objetivo',
$md$Este documento **recalcula os tributos de cada importação de 2026** e compara o valor devido com o que foi declarado e pago. Responde ao produto P6 (tributos na importação direta) e segue a estrutura da planilha-modelo do professor (aba "Estrutura Tributária").

O optante do Simples paga os tributos da importação **fora do DAS**, no desembaraço, e não tem crédito deles: tudo entra no custo da mercadoria (LC 123/2006, art. 13, § 1º, II, XII e XIII, "e", e art. 23).$md$),
  ('sec:d3:05:estrutura', 'd3_05_importacao', 2, 'estrutura', 'Estrutura tributária da importação',
$md$| Tributo | Fato gerador | Base de cálculo | Alíquota | Base legal |
|---|---|---|---|---|
| Imposto de Importação (II) | Entrada da mercadoria estrangeira no país (registro da DI) | Valor aduaneiro (mercadoria + frete + seguro) | TEC, pela NCM | Decreto-Lei 37/1966, arts. 1º e 23; Regulamento Aduaneiro |
| IPI na importação | Desembaraço aduaneiro | Valor aduaneiro + II | TIPI, pela NCM | RIPI (Decreto 7.212/2010), arts. 35, I, e 190, I |
| PIS e Cofins-importação | Entrada da mercadoria estrangeira (registro da DI) | Valor aduaneiro | Alíquotas específicas de pneus e câmaras | Lei 10.865/2004, arts. 3º, 4º, 7º e 8º, § 5º |
| ICMS-importação | Desembaraço aduaneiro | Valor aduaneiro + II + IPI + PIS + Cofins + despesas aduaneiras, com o próprio ICMS dentro da base ("por dentro") | Alíquota interna de Goiás | LC 87/1996, arts. 12, IX, e 13, V e § 1º, I |
| AFRMM | Frete marítimo de longo curso | Valor do frete | Percentual da lei | Lei 10.893/2004 |
| Taxa do Siscomex | Registro da DI | Valor fixo por DI e por adição | Tabela da Receita Federal | Lei 9.716/1998 |

As alíquotas usadas no recálculo estão na tabela de parâmetros legais deste documento, com a norma e a data de consulta de cada uma.$md$),
  ('sec:d3:05:metodo', 'd3_05_importacao', 3, 'metodo', 'Método do recálculo',
$md$Para cada DI, o recálculo parte de dados conferidos nos documentos: o valor aduaneiro de cada adição, as despesas aduaneiras lidas das guias (taxa do Siscomex, AFRMM e IOF do câmbio) e as alíquotas da tabela de parâmetros. A ordem do cálculo é a da lei, porque cada tributo entra na base do seguinte:

1. II sobre o valor aduaneiro;
2. IPI sobre o valor aduaneiro mais o II;
3. PIS e Cofins-importação sobre o valor aduaneiro;
4. ICMS "por dentro": soma-se tudo e divide-se por (1 − alíquota do ICMS), para que o próprio imposto faça parte da base.

**Como ler as tabelas.** Cada DI tem duas tabelas. A tabela A mostra os tributos federais por adição, com três colunas: o que a DI declarou, o que o recálculo encontrou e a diferença. A tabela B mostra a base do ICMS montada passo a passo e confronta o ICMS devido com a guia DARE paga. As mesmas contas estão abertas, com fórmulas, na planilha de memória de cálculo (arquivo 11, abas de importação).$md$),
  ('sec:d3:05:analise', 'd3_05_importacao', 50, 'analise', 'Análise dos resultados',
$md$O recálculo confirma o **II e o IPI** em todas as DIs: as alíquotas declaradas são as da TEC e da TIPI (IMP-03).

As diferenças estão em dois pontos, que se somam:

- **PIS e Cofins-importação (IMP-01).** As DIs usaram alíquotas menores que as previstas para pneus e câmaras, que têm alíquotas próprias na Lei 10.865/2004 desde a redação da Lei 13.137/2015 (premissa PR-D3-03). A diferença aparece na coluna "Diferença" das tabelas A.
- **Base do ICMS (NF-01 e IMP-02).** As notas montaram a base do ICMS sem o PIS e a Cofins-importação. Corrigido isso, e com o PIS e a Cofins pela alíquota certa, a base sobe e o ICMS devido fica acima do pago. Na DI de junho, a nota ainda usou uma alíquota de ICMS menor que a vigente em Goiás (NF-02). As diferenças estão nas tabelas B.

O optante não recupera nenhum desses tributos (IMP-04): a diferença paga a mais no acerto aumenta o custo das mercadorias em estoque. Por isso o recálculo também muda o custo usado nas vendas do Doc 06.$md$),
-- ===================== Doc 06 — Tributos nas vendas =====================
  ('sec:d3:06:objetivo', 'd3_06_vendas', 1, 'objetivo', 'Objetivo',
$md$Este documento confere **os tributos das vendas de Goiânia em 2026**: o DAS do Simples, o ICMS-ST retido nas notas, o IPI e o DIFAL. Responde ao produto P7. As vendas foram feitas pela Meia Ponte, conforme a Carta dos Sócios.

A pergunta é se a empresa pagou o que devia, nem mais nem menos. Para isso, a plataforma recalcula cada tributo a partir das notas de venda e compara com o que foi declarado no PGDAS-D e pago nas guias.$md$),
  ('sec:d3:06:regras', 'd3_06_vendas', 2, 'regras', 'Regras aplicadas',
$md$**DAS e segregação de receitas.** O optante paga o DAS sobre a receita do mês, pela tabela do anexo da sua atividade. A revenda de mercadoria comprada no Brasil vai para o Anexo I (comércio). A revenda de mercadoria que a própria empresa importou é diferente: o importador é equiparado a industrial para o IPI (RIPI, art. 9º, I) e essa receita vai para o **Anexo II**, que inclui o IPI no DAS (LC 123/2006, art. 18, § 4º, II; Resolução CGSN 140/2018, art. 25, § 1º, II).

**IPI.** Com o IPI dentro do DAS, o optante não recolhe IPI por DARF e não tem crédito do IPI pago na DI (LC 123/2006, art. 23).

**ICMS-ST.** Pneus e câmaras estão no regime de substituição tributária (Convênio ICMS 142/2018, Anexo XVI). Como importadora, a empresa retém na nota o ICMS que seria devido nas etapas seguintes. O cálculo é: (valor da operação + IPI) × (1 + margem de valor agregado) × alíquota interna do destino, menos o ICMS próprio da operação. O optante usa a **margem original**; a margem ajustada é para contribuintes do regime normal (Convênio 142/2018, cláusula 11ª, § 1º). As margens e alíquotas vêm da lei de cada estado (premissa PR-D3-04).

**DIFAL.** Em venda a consumidor final não contribuinte de outro estado, o optante remetente não paga o diferencial de alíquota (STF, ADI 5469 e Tema 1093).

**PIS e Cofins monofásicos.** Para empresas fora do Simples, pneus têm PIS e Cofins concentrados no importador (Lei 10.485/2002, art. 5º). Como isso fica no PGDAS-D do optante é a Dúvida 2 do Doc 09, ainda em aberto.$md$),
  ('sec:d3:06:metodo', 'd3_06_vendas', 3, 'metodo', 'Método e como ler as tabelas',
$md$A conferência usa as 183 NF-e de venda do acervo, item a item, o PGDAS-D de cada mês e as guias pagas (DAS, DARE-GO, GNRE e DARF).

- **Tabela 1** — DAS declarado no PGDAS-D × DAS pago, mês a mês, pelo Anexo I, como a empresa apurou.
- **Tabela 2** — quais guias de ICMS-ST (DARE-GO e GNRE para DF, MG e ES) e de DARF de IPI existem no acervo em cada mês.
- **Tabela 3** — DAS refeito com a revenda de importados no Anexo II, comparado com o DAS pago.
- **Tabela 4** — ICMS-ST destacado nas notas × ICMS-ST devido pela margem original, por mês e por estado de destino.
- **Tabela 5** — IPI destacado nas vendas, IPI pago na DI e DARF de IPI, para mostrar o valor pago sem ser devido.

As abas "Vendas_Simples" e "ICMS_ST" da planilha (arquivo 11) refazem as Tabelas 3 e 4 com fórmulas abertas, nota a nota.$md$)
  ) AS v(chave, documento, ordem, codigo, titulo, md)
 WHERE e.chave = 'emp:rota_sul_d2';

DO $$
BEGIN
  IF (SELECT count(*) FROM erp.documento_secao
       WHERE dossie = 'D3' AND documento IN ('d3_04_nfe_importacao','d3_05_importacao','d3_06_vendas')) <> 12 THEN
    RAISE EXCEPTION 'Esperadas 12 seções nos Docs 04 a 06 (9 novas + 3 já existentes); nada foi gravado.';
  END IF;
  IF (SELECT count(*) FROM erp.documento_secao
       WHERE chave IN ('sec:d3:04:leitura','sec:d3:05:conclusao','sec:d3:06:conclusao')
         AND ordem = 90 AND status_validacao = 'homologado_contadora') <> 3 THEN
    RAISE EXCEPTION 'As 3 seções homologadas não ficaram com ordem 90; nada foi gravado.';
  END IF;
END $$;

SELECT documento, ordem, titulo, status_validacao, length(conteudo_md) AS caracteres FROM erp.documento_secao
 WHERE dossie = 'D3' AND documento IN ('d3_04_nfe_importacao','d3_05_importacao','d3_06_vendas')
 ORDER BY documento, ordem;

COMMIT;
