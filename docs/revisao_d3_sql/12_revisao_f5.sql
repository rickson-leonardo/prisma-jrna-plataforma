-- D3 · Revisão da F5 (P6 — tributos na importação; Doc 05). Tudo ou nada. Idempotente.
-- Rodar DEPOIS da migração sistema/pg/migrations/012_di_despesas_aduaneiras.sql.
-- Regra: aqui entram só DADOS DE ENTRADA (valores dos documentos e alíquotas da lei).
-- Base, tributos devidos e diferenças são calculados pelo motor (motor_fiscal.conferir_di) na página e no PDF.
-- Decisão do grupo (05/12/2026): cenário B — PIS/Cofins-importação pelas alíquotas vigentes para pneus e câmaras
-- (Lei 10.865/2004, art. 8º, § 5º, redação da Lei 13.137/2015: 2,68% e 12,35%). As DIs usaram 2,00% e 9,50%.
BEGIN;

-- 1) Despesas aduaneiras de cada DI (valores lidos dos PDFs por conferir_importacoes.py).
UPDATE erp.di d
   SET iof_centavos = v.iof, siscomex_centavos = v.sisc, afrmm_centavos = v.afrmm
  FROM (VALUES
    ('26/0001505-3', 100182, 29162, 890670),
    ('26/0001562-4',  92916, 29162, 896775),
    ('26/0001585-5',  83392, 29162, 894795),
    ('26/0001619-6', 139597, 29162, 900900)
  ) AS v(di, iof, sisc, afrmm)
 WHERE d.numero_di = v.di;

-- 2) II e IPI: conferem com a DI e com a TEC/TIPI. Homologar.
UPDATE erp.parametro_legal
   SET norma_citada = CASE categoria
         WHEN 'ii'  THEN 'TEC Mercosul (16%) com redução nacional da Lista de Exceções/Gecex; alíquota aplicada conferida na DI e em consulta NCM em 05/12/2026'
         ELSE 'TIPI (Decreto nº 11.158/2022 e alterações); alíquota conferida na DI e em consulta NCM em 05/12/2026' END,
       link_oficial = CASE categoria
         WHEN 'ii' THEN 'https://www.gov.br/mdic/pt-br/assuntos/camex/estrategia-comercial/tarifa-externa-comum'
         ELSE 'https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/legislacao/documentos-e-arquivos/tipi' END,
       data_consulta = DATE '2026-12-05',
       apontamento_auditoria = NULL,
       status_validacao = 'homologado_contadora',
       justificativa_contadora = 'Alíquota da DI confere com a TEC/TIPI consultada; o motor recalcula cada adição sem diferença.',
       atualizado_em = now()
 WHERE chave IN ('par:d3:imp:ii:40114000', 'par:d3:imp:ii:40139000',
                 'par:d3:imp:ipi:40114000', 'par:d3:imp:ipi:40139000');

-- 3) PIS/Cofins-importação: alíquota vigente para pneus (40.11) e câmaras (40.13).
UPDATE erp.parametro_legal p
   SET aliquota_micro = v.aliq,
       norma_citada = 'Lei nº 10.865/2004, art. 8º, § 5º (pneus novos de borracha, posição 40.11, e câmaras de ar, posição 40.13), redação da Lei nº 13.137/2015',
       data_consulta = DATE '2026-12-05',
       regra_texto = 'Alíquota específica de pneus e câmaras (regime monofásico): ' || v.txt || ' sobre o valor aduaneiro. A regra geral (2,10% / 9,65%) não se aplica.',
       apontamento_auditoria = 'ACHADO IMP-01: a DI usou ' || v.di_txt || ', alíquota original de 2004, já alterada pela Lei 13.137/2015. O motor mostra a diferença por adição e o reflexo na base do ICMS.',
       status_validacao = 'homologado_contadora',
       justificativa_contadora = 'Texto compilado da Lei 10.865/2004 lido no Planalto em 05/12/2026: § 5º do art. 8º, redação vigente da Lei 13.137/2015.',
       atualizado_em = now()
  FROM (VALUES
    ('par:d3:imp:pis:40114000',     26800, 'PIS 2,68%',     '2,00%'),
    ('par:d3:imp:pis:40139000',     26800, 'PIS 2,68%',     '2,00%'),
    ('par:d3:imp:cofins:40114000', 123500, 'Cofins 12,35%', '9,50%'),
    ('par:d3:imp:cofins:40139000', 123500, 'Cofins 12,35%', '9,50%')
  ) AS v(chave, aliq, txt, di_txt)
 WHERE p.chave = v.chave;

-- 4) ICMS-importação GO: 19% (vale também para junho, quando a nota usou 17%).
UPDATE erp.parametro_legal
   SET norma_citada = 'Lei estadual (GO) nº 22.460/2023: alíquota interna geral de 19% desde 01/04/2024; RCTE-GO (Decreto nº 4.852/1997). Base "por dentro" com PIS, Cofins e despesas aduaneiras (LC 87/1996, art. 13, V, e, e § 1º, I)',
       data_consulta = DATE '2026-12-05',
       apontamento_auditoria = 'As notas montaram a base sem PIS/Cofins (NF-01) e a de junho usou 17% (NF-02). O motor recalcula com 19% e com todos os componentes.',
       status_validacao = 'homologado_contadora',
       justificativa_contadora = 'Alíquota de GO confirmada na Lei 22.460/2023 (SEFAZ-GO, Malha 118); composição da base conferida na LC 87/1996.',
       atualizado_em = now()
 WHERE chave = 'par:d3:imp:icms:go';

-- 5) Conclusão do Doc 05 (texto sem valores calculados: os números vêm das tabelas do motor).
INSERT INTO erp.documento_secao
    (chave, empresa_id, documento, ordem, codigo_secao, titulo, conteudo_md, origem_registro, status_validacao, justificativa_contadora, dossie)
SELECT 'sec:d3:05:conclusao', e.id, 'd3_05_importacao', 1, 'conclusao', 'Conclusão do recálculo',
$md$O motor da plataforma recalculou as 4 DIs de 2026 a partir de dados de entrada conferidos: valor aduaneiro de cada adição, alíquotas homologadas (tabela de parâmetros) e despesas aduaneiras de cada DI (IOF, Siscomex e AFRMM, lidas dos documentos). Os valores devidos e as diferenças estão nas tabelas A e B de cada DI.

**Duas camadas de achados**

1. **Leitura da nota (F4, Doc 04):** dentro das premissas da própria nota, a base do ICMS ficou sem PIS/Cofins (NF-01) e a nota de junho usou 17% em vez de 19% (NF-02).
2. **Recálculo pela lei vigente (F5, este documento):**

| Nº | Achado | Fundamento |
|---|---|---|
| IMP-01 | PIS/Cofins-importação de pneus e câmaras recolhidos a 2,00% e 9,50%; a alíquota vigente é 2,68% e 12,35% | Lei 10.865/2004, art. 8º, § 5º (Lei 13.137/2015) |
| IMP-02 | Com PIS/Cofins corretos, a base do ICMS-importação sobe; o ICMS devido é maior que o da leitura da nota | LC 87/1996, art. 13, V, "e" |
| IMP-03 | II e IPI conferem com a TEC/TIPI | — |
| IMP-04 | Optante do Simples: II, IPI, PIS/Cofins e ICMS da importação são custo da mercadoria, sem crédito | LC 123/2006, art. 23 |

**Providências:** recolher a diferença de PIS/Cofins-importação por DARF (retificação da DI no Siscomex) e a diferença de ICMS-importação por DARE complementar de GO, as duas com multa e juros de mora; atualizar o custo das mercadorias no estoque. As DIs são da Meia Ponte (Carta dos Sócios): quem responde pelo recolhimento é tratado no D4.$md$,
       'usuario', 'homologado_contadora',
       'Recálculo feito pelo motor com parâmetros homologados nesta revisão; despesas conferidas com os PDFs.', 'D3'
  FROM erp.empresa e WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

SELECT numero_di, iof_centavos, siscomex_centavos, afrmm_centavos FROM erp.di ORDER BY data_registro;
SELECT chave, aliquota_micro, status_validacao FROM erp.parametro_legal WHERE chave LIKE 'par:d3:imp:%' ORDER BY ordem;
SELECT documento, codigo_secao, status_validacao FROM erp.documento_secao WHERE chave = 'sec:d3:05:conclusao';

COMMIT;
