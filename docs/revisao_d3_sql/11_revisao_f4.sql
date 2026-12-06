-- D3 · Revisão da F4 (P5 — leitura comentada das NF-e de entrada de importação; Aula 17, slide 36). Tudo ou nada.
-- As 4 NF-e de 2026 (Meia Ponte, operação de Goiânia — Carta dos Sócios) foram conferidas, número a número, contra
-- 5 documentos de cada importação em D4/Goiania_PDFs_individuais: NF-e, extrato da DI, comprovante de débito da DI,
-- guia e comprovante do AFRMM, guia e comprovante do DARE de ICMS-importação.
-- Conferem: itens × totais da NF-e × DI; adições da DI recalculadas (II, IPI, PIS, Cofins); débito Siscomex;
-- AFRMM (25% do frete); DARE × NF-e × valor pago; total da nota.
-- Achados: (1) base do ICMS sem PIS/Cofins-importação nas 4 notas (LC 87/1996, art. 13, V, "e");
-- (2) alíquota de 17% na nota de junho (GO: 19% desde 01/04/2024, Lei estadual 22.460/2023);
-- (3) crédito de IPI previsto para optante do Simples (LC 123/2006, art. 23).
-- Anotações em auditoria.anotacao (alvo_chave = '<chave do documento>#<campo>'); conclusão no Doc 04. Idempotente.
BEGIN;

WITH nf(dt, mes, di, va, ii, ipi, pis, cof, iof, desp, aliq, base_nf, icms_nf, base_ok, icms_ok, dif, total) AS (VALUES
  (DATE '2026-02-13', '02', '26/0001505-3', '263.929,27', '38.527,27', '43.383,69', '5.278,58', '25.073,28', '1.001,82', '9.198,32', '19,00', '439.556,01', '83.515,64', '477.027,44', '90.635,21', '7.119,57', '469.907,87'),
  (DATE '2026-04-22', '04', '26/0001562-4', '246.238,49', '35.879,94', '40.713,07', '4.924,77', '23.392,66', '929,16', '9.259,37', '19,00', '411.135,84', '78.115,81', '446.095,63', '84.758,17', '6.642,36', '439.453,27'),
  (DATE '2026-06-23', '06', '26/0001585-5', '221.576,57', '32.325,63', '36.492,02', '4.431,53', '21.049,78', '833,92', '9.239,57', '17,00', '362.009,29', '61.541,58', '402.406,20', '76.457,18', '14.915,60', '387.490,60'),
  (DATE '2026-08-19', '08', '26/0001619-6', '371.372,27', '53.930,00', '62.073,42', '7.427,45', '35.280,37', '1.395,97', '9.300,62', '19,00', '614.904,05', '116.831,77', '667.629,75', '126.849,65', '10.017,88', '657.611,87')
)
INSERT INTO auditoria.anotacao (chave, alvo_tabela, alvo_chave, autor, dossie, conteudo)
SELECT 'anot:d3:nfe' || nf.mes || ':' || c.campo, 'documento_fiscal', df.chave || '#' || c.campo, 'Grupo G07 (PRISMA JRNA)', 'D3',
       CASE c.campo
       WHEN 'cabecalho' THEN 'Tipo 0 – Entrada, de emissão própria: na importação, o próprio importador emite a NF-e de entrada, porque o exportador estrangeiro não emite NF-e brasileira; ela acoberta o transporte do porto (Santos) até o estoque. Emitente e destinatário: Meia Ponte (Goiânia-GO). Remetente: Deccan Coast Rubber Industries Pvt Ltd (Índia). DI ' || nf.di || '. Chave de acesso fictícia ("NÃO válida") e número da NF-e ausente no DANFE didático: o campo "número" do sistema guarda o número da DI.'
       WHEN 'natureza' THEN 'Natureza "Importação de mercadoria para revenda": coerente com a atividade (comércio de pneus) e com o CFOP 3.102.'
       WHEN 'cfop' THEN 'CFOP 3.102 – compra para comercialização vinda do exterior. Coincide com a regra de operação IMP homologada na F3. O DANFE didático não traz CST/CSOSN por item; pela F3, o optante do Simples usaria CSOSN 900.'
       WHEN 'itens' THEN '6 itens: 4 pneus (NCM 4011.40.00) e 2 câmaras (NCM 4013.90.00), coerentes com a F3. Valores rateados da DI por mercadoria; a soma dos itens bate com os totais da nota e com as 2 adições da DI (valor aduaneiro R$ ' || nf.va || '). Diferenças de R$ 0,01 em alguns itens vêm do arredondamento do rateio (imaterial). Achados de cadastro: o pneu PN-8018 não tem ficha de produto, e o cadastro diz origem "Singapura/China", mas o exportador é da Índia (confirmado pela Carta dos Sócios).'
       WHEN 'tributos' THEN 'Federais conferidos (DI): II R$ ' || nf.ii || ', IPI R$ ' || nf.ipi || ', PIS R$ ' || nf.pis || ', Cofins R$ ' || nf.cof || ' — adições recalculadas (II 14,40%/16,00%, IPI 15,00%/9,75% sobre VA + II, PIS 2,00%, Cofins 9,50%); débito Siscomex confere. AFRMM = 25% do frete, confere. ICMS-importação: a nota e o DARE usam base R$ ' || nf.base_nf || ' a ' || nf.aliq || '% = R$ ' || nf.icms_nf || ' (valor pago). ACHADO: a base foi montada SEM PIS e Cofins-importação, que integram a base (LC 87/1996, art. 13, V, "e")'
            || CASE WHEN nf.aliq = '17,00' THEN '; e a alíquota usada foi 17%, mas a alíquota geral de GO é 19% desde 01/04/2024 (Lei estadual nº 22.460/2023)' ELSE '' END
            || '. Correto: base R$ ' || nf.base_ok || ', ICMS R$ ' || nf.icms_ok || ' — diferença de R$ ' || nf.dif || ' a menor.'
       WHEN 'totais' THEN 'Total da nota R$ ' || nf.total || ' = valor aduaneiro + II + IPI + PIS + Cofins + ICMS + IOF (R$ ' || nf.iof || ') + Siscomex/AFRMM (R$ ' || nf.desp || '): a soma confere. Com o ICMS corrigido, o total sobe R$ ' || nf.dif || '.'
       WHEN 'informacoes_complementares' THEN 'A nota diz que o IPI da importação gera crédito na apuração do importador ("premissa didática"). ACHADO: o optante do Simples Nacional não se credita de IPI nem de ICMS (LC 123/2006, art. 23); para ele, todos os tributos da importação são custo da mercadoria. A própria nota já trata ICMS, II, PIS e Cofins como custo, o que reforça a inconsistência no IPI.'
       END
  FROM nf
  JOIN erp.documento_fiscal df ON df.tipo_documento = 'NFe_entrada_importacao' AND df.data_emissao = nf.dt
 CROSS JOIN (VALUES ('cabecalho'), ('natureza'), ('cfop'), ('itens'), ('tributos'), ('totais'), ('informacoes_complementares')) AS c(campo)
ON CONFLICT (chave) DO NOTHING;

INSERT INTO erp.documento_secao
    (chave, empresa_id, documento, ordem, codigo_secao, titulo, conteudo_md, origem_registro, status_validacao, justificativa_contadora, dossie)
SELECT 'sec:d3:04:leitura', e.id, 'd3_04_nfe_importacao', 1, 'leitura', 'Conclusão da leitura comentada',
$md$As 4 NF-e de entrada de importação de 2026 foram conferidas, número a número, contra os 5 documentos de cada importação: NF-e, extrato da DI, comprovante de débito da DI, guia do AFRMM e guia do DARE de ICMS (com os comprovantes de pagamento).

**O que confere nas 4 notas:** tipo de nota (entrada de emissão própria), natureza, CFOP 3.102 (igual à F3), NCMs, soma dos itens = totais da nota = adições da DI, II/IPI/PIS/Cofins recalculados, débito Siscomex, AFRMM (25% do frete), DARE = nota = valor pago, total da nota.

**ICMS-importação recolhido a menor**

| DI | Data | Alíquota usada | ICMS pago | ICMS devido | Diferença |
|---|---|---|---|---|---|
| 26/0001505-3 | 13/02/2026 | 19% | 83.515,64 | 90.635,21 | 7.119,57 |
| 26/0001562-4 | 22/04/2026 | 19% | 78.115,81 | 84.758,17 | 6.642,36 |
| 26/0001585-5 | 23/06/2026 | **17%** | 61.541,58 | 76.457,18 | 14.915,60 |
| 26/0001619-6 | 19/08/2026 | 19% | 116.831,77 | 126.849,65 | 10.017,88 |
| **Total** | | | **340.004,80** | **378.700,21** | **38.695,41** |

**Achados**

| Nº | Achado | Impacto | Fundamento |
|---|---|---|---|
| NF-01 | Base do ICMS-importação sem PIS e Cofins-importação (nas 4 notas; a própria guia diz "premissa a confirmar") | R$ 29.756,91 nas 4 notas | LC 87/1996, art. 13, V, "e" |
| NF-02 | Alíquota de 17% na importação de junho | R$ 8.938,50 da diferença de junho | Lei estadual nº 22.460/2023 (GO: 19% desde 01/04/2024) |
| NF-03 | Nota prevê crédito de IPI para o importador | Optante do Simples não se credita; o IPI é custo | LC 123/2006, art. 23 |
| NF-04 | Cadastro diz origem "Singapura/China"; exportador é da Índia | Cadastro de produto desatualizado | DI e Carta dos Sócios |
| NF-05 | Pneu PN-8018 sem ficha de produto | Item sem vínculo com o cadastro | Cadastro × documento |
| NF-06 | Diferenças de R$ 0,01 no rateio por item | Imaterial | — |

**Providências:** recolher R$ 38.695,41 de ICMS-importação por DARE complementar, com multa e juros de mora (cálculo detalhado na F5); retirar o crédito de IPI da escrituração; atualizar o cadastro de produtos. As notas foram emitidas pela Meia Ponte: a questão de quem deveria ser o importador é tratada no D4.$md$,
       'usuario', 'homologado_contadora',
       'Leitura conferida com os PDFs das 4 NF-e, DIs, AFRMM e DAREs; tributos recalculados; alíquota de GO confirmada na Lei 22.460/2023.', 'D3'
  FROM erp.empresa e WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

SELECT left(split_part(a.chave, ':', 3), 5) AS nota, count(*) AS anotacoes
  FROM auditoria.anotacao a WHERE a.chave LIKE 'anot:d3:nfe%' GROUP BY 1 ORDER BY 1;
SELECT documento, codigo_secao, status_validacao FROM erp.documento_secao WHERE chave = 'sec:d3:04:leitura';

COMMIT;
