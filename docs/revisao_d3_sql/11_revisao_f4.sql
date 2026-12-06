-- D3 · Revisão da F4 (P5 — leitura comentada da NF-e de entrada de importação; Aula 17, slide 36). Tudo ou nada.
-- Nota analisada: NF-e de entrada de 13/02/2026 (DI 26/0001505-3), emitida pela Meia Ponte (operação de Goiânia, Carta dos Sócios).
-- Conferido contra o PDF D4/Goiania_PDFs_individuais/2026-02/Movimentacao/G022_..._NFe-entrada-importacao.pdf.
-- Anotações campo a campo em auditoria.anotacao (formato da tela F4: alvo_chave = '<chave do documento>#<campo>')
-- e a leitura narrativa homologada em erp.documento_secao (Doc 04). Não altera os dados extraídos. Idempotente.
BEGIN;

INSERT INTO auditoria.anotacao (chave, alvo_tabela, alvo_chave, autor, dossie, conteudo)
SELECT 'anot:d3:nfe02:' || v.campo, 'documento_fiscal', df.chave || '#' || v.campo, 'Grupo G07 (PRISMA JRNA)', 'D3', v.txt
  FROM erp.documento_fiscal df
 CROSS JOIN (VALUES
  ('cabecalho', 'Tipo 0 – Entrada, de emissão própria: na importação, o próprio importador emite a NF-e de entrada, porque o exportador estrangeiro não emite NF-e brasileira; ela acoberta o transporte do porto até o estoque. Emitente e destinatário: Meia Ponte (Goiânia-GO). Remetente: Deccan Coast Rubber Industries Pvt Ltd (Índia). Chave de acesso fictícia ("NÃO válida") e número da NF-e ausente no DANFE didático: o campo "número" do sistema guarda o número da DI.'),
  ('natureza', 'Natureza "Importação de mercadoria para revenda": coerente com a atividade (comércio de pneus) e com o CFOP 3.102.'),
  ('cfop', 'CFOP 3.102 – compra para comercialização vinda do exterior. Coincide com a regra de operação IMP homologada na F3. O DANFE didático não traz CST/CSOSN por item; pela F3, o optante do Simples usaria CSOSN 900.'),
  ('itens', '6 itens, NCM 4011.40.00 (4 pneus) e 4013.90.00 (2 câmaras), coerentes com a ficha da F3. Valores rateados da DI por mercadoria; o valor aduaneiro total (R$ 263.929,27) bate com a soma das 2 adições da DI (231.338,22 + 32.591,05). Achados: (a) o pneu PN-8018 não está cadastrado na tabela de produtos; (b) o cadastro dos produtos diz origem "Singapura/China", mas o exportador desta nota é da Índia.'),
  ('tributos', 'Recalculados por item: II 14,40% (pneus) e 16,00% (câmaras) sobre o valor aduaneiro; IPI 15,00% (pneus) e 9,75% (câmaras) sobre valor aduaneiro + II; PIS 2,00% e Cofins 9,50% sobre o valor aduaneiro. Todos conferem, com diferença de R$ 0,01 em câmaras (arredondamento do rateio; imaterial). ACHADO: a base do ICMS-importação (R$ 439.556,01) foi montada SEM o PIS e a Cofins-importação. Pela LC 87/1996, art. 13, V, "e", eles entram na base. Base correta R$ 477.027,44; ICMS correto R$ 90.635,21 contra R$ 83.515,64 da nota: R$ 7.119,57 a menor.'),
  ('totais', 'Total da nota R$ 469.907,87 = valor aduaneiro + II + IPI + PIS + Cofins + ICMS + IOF (R$ 1.001,82) + Siscomex/AFRMM (R$ 9.198,32): a soma confere. Com a base corrigida, o ICMS e o total mudam (ver F5).'),
  ('informacoes_complementares', 'A nota diz que o IPI da importação gera crédito na apuração do importador ("premissa didática"). ACHADO: o optante do Simples Nacional não se credita de IPI nem de ICMS (LC 123/2006, art. 23); para ele, todos os tributos da importação são custo da mercadoria. A própria nota já trata ICMS, II, PIS e Cofins como custo, o que reforça a inconsistência no IPI.')
 ) AS v(campo, txt)
 WHERE df.tipo_documento = 'NFe_entrada_importacao' AND df.data_emissao = DATE '2026-02-13'
ON CONFLICT (chave) DO NOTHING;

INSERT INTO erp.documento_secao
    (chave, empresa_id, documento, ordem, codigo_secao, titulo, conteudo_md, origem_registro, status_validacao, justificativa_contadora, dossie)
SELECT 'sec:d3:04:leitura', e.id, 'd3_04_nfe_importacao', 1, 'leitura', 'Conclusão da leitura comentada',
$md$A NF-e de entrada de 13/02/2026 (DI 26/0001505-3) foi conferida campo a campo contra o PDF. Cabeçalho, natureza, CFOP 3.102, NCMs e os tributos federais (II, IPI, PIS e Cofins-importação) estão corretos.

**Achados**

| Nº | Achado | Impacto | Fundamento |
|---|---|---|---|
| NF-01 | Base do ICMS-importação sem PIS e Cofins-importação | ICMS a menor de R$ 7.119,57 (R$ 83.515,64 pago × R$ 90.635,21 devido) | LC 87/1996, art. 13, V, "e" |
| NF-02 | Nota prevê crédito de IPI para o importador | Optante do Simples não se credita; o IPI é custo | LC 123/2006, art. 23 |
| NF-03 | Origem "Singapura/China" no cadastro × exportador da Índia | Cadastro de produto desatualizado | Cadastro × documento |
| NF-04 | Produto PN-8018 sem cadastro | Item sem vínculo com a ficha de produto | Cadastro × documento |
| NF-05 | Diferença de R$ 0,01 no II das câmaras | Imaterial (arredondamento do rateio) | — |

**Providências:** recolher a diferença de ICMS-importação por DARE complementar, com acréscimos (o cálculo está na F5); retirar o crédito de IPI da escrituração; corrigir o cadastro de produtos. A nota foi emitida pela Meia Ponte: a questão de quem deveria ser o importador é tratada no D4.$md$,
       'usuario', 'homologado_contadora',
       'Leitura conferida com o PDF da NF-e e com a DI; tributos recalculados item a item.', 'D3'
  FROM erp.empresa e WHERE e.chave = 'emp:rota_sul_d2'
ON CONFLICT (chave) DO NOTHING;

SELECT split_part(alvo_chave, '#', 2) AS campo, left(conteudo, 60) FROM auditoria.anotacao WHERE chave LIKE 'anot:d3:nfe02:%' ORDER BY id;
SELECT documento, codigo_secao, status_validacao FROM erp.documento_secao WHERE chave = 'sec:d3:04:leitura';

COMMIT;
