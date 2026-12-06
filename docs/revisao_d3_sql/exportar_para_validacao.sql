-- Exportação para a validação em segundo plano (Gemini). SÓ LEITURA: não altera nada.
-- Rodar no SQL Editor do Supabase e baixar o resultado como CSV ("Export" → "Download CSV").
-- Salvar como: plataforma/docs/revisao_d3_sql/validacao/banco_registros.csv
-- Uma linha por registro que veio de um PDF do acervo D4 (o caminho está na coluna caminho_pdf).
WITH base AS (
  SELECT 'documento_fiscal' AS tabela, d.id, d.chave, d.estabelecimento_id, d.tipo_documento AS tipo, d.numero,
         d.data_emissao::text AS data, NULL::text AS competencia, d.valor_total_centavos AS valor_centavos, NULL::bigint AS valor2_centavos,
         'emitente' AS papel1, pe.nome_canonico AS nome1, 'destinatario' AS papel2, pd.nome_canonico AS nome2,
         concat_ws(' | ', 'natureza=' || d.natureza_operacao,
                   'itens=' || (SELECT count(*) FROM erp.documento_fiscal_item i WHERE i.documento_fiscal_id = d.id),
                   'soma_itens=' || (SELECT sum(i.valor_total_centavos) FROM erp.documento_fiscal_item i WHERE i.documento_fiscal_id = d.id),
                   'tributos=' || (SELECT string_agg(x.tributo || ':' || x.v, ',' ORDER BY x.tributo)
                                     FROM (SELECT t.tributo, sum(t.valor_centavos) v FROM erp.item_tributo t WHERE t.documento_fiscal_id = d.id GROUP BY t.tributo) x)) AS detalhe
    FROM erp.documento_fiscal d
    LEFT JOIN erp.pessoa pe ON pe.id = d.emitente_pessoa_id
    LEFT JOIN erp.pessoa pd ON pd.id = d.destinatario_pessoa_id
  UNION ALL
  SELECT 'guia', g.id, g.chave, g.estabelecimento_id, g.tipo_guia, g.doc_ref, g.data_vencimento::text, g.competencia,
         g.valor_principal_centavos, g.valor_total_centavos, NULL, NULL, NULL, NULL, 'uf=' || g.uf
    FROM erp.guia g
  UNION ALL
  SELECT 'comprovante', c.id, c.chave, c.estabelecimento_id, c.subtipo, c.doc_ref, c.data_operacao::text, NULL,
         c.valor_centavos, NULL, 'contraparte', p.nome_canonico, NULL, NULL, NULL
    FROM erp.comprovante c LEFT JOIN erp.pessoa p ON p.id = c.contraparte_pessoa_id
  UNION ALL
  SELECT 'recibo', r.id, r.chave, r.estabelecimento_id, r.subtipo, r.doc_ref, r.data_recibo::text, r.competencia,
         r.valor_centavos, NULL, 'beneficiario', p.nome_canonico, NULL, NULL, NULL
    FROM erp.recibo r LEFT JOIN erp.pessoa p ON p.id = r.beneficiario_pessoa_id
  UNION ALL
  SELECT 'titulo', t.id, t.chave, t.estabelecimento_id, t.subtipo, t.numero, t.data_vencimento::text, NULL,
         t.valor_centavos, NULL, 'beneficiario', p.nome_canonico, NULL, NULL, 'doc_ref=' || t.doc_ref
    FROM erp.titulo t LEFT JOIN erp.pessoa p ON p.id = t.beneficiario_pessoa_id
  UNION ALL
  SELECT 'memorando', m.id, m.chave, m.estabelecimento_id, NULL, m.doc_ref, m.data_memorando::text, NULL,
         m.valor_centavos, NULL, NULL, NULL, NULL, NULL, 'assunto=' || m.assunto
    FROM erp.memorando m
  UNION ALL
  SELECT 'fechamento_caixa', f.id, f.chave, f.estabelecimento_id, NULL, f.doc_ref, f.data_fechamento::text, NULL,
         f.valor_total_centavos, NULL, NULL, NULL, NULL, NULL,
         'dias=' || (SELECT count(*) FROM erp.fechamento_caixa_dia x WHERE x.fechamento_id = f.id)
    FROM erp.fechamento_caixa f
  UNION ALL
  SELECT 'liquidacao_cartao', l.id, l.chave, l.estabelecimento_id, NULL, l.doc_ref, l.data_liquidacao::text, NULL,
         l.valor_bruto_centavos, l.valor_liquido_centavos, NULL, NULL, NULL, NULL,
         'taxa=' || l.taxa_centavos || ' | vendas=' || (SELECT count(*) FROM erp.liquidacao_cartao_venda v WHERE v.liquidacao_id = l.id)
    FROM erp.liquidacao_cartao l
  UNION ALL
  SELECT 'cambio', c.id, c.chave, c.estabelecimento_id, c.moeda_estrangeira, c.contrato_numero, c.data_contratacao::text, NULL,
         c.principal_brl_centavos, c.valor_total_brl_centavos, 'exportador', p.nome_canonico, NULL, NULL,
         concat_ws(' | ', 'valor_estrangeiro=' || c.valor_estrangeiro_centavos, 'taxa=' || c.taxa_texto, 'iof=' || c.iof_centavos,
                   'tarifa=' || c.tarifa_centavos, 'invoice=' || c.invoice_numero)
    FROM erp.cambio c LEFT JOIN erp.pessoa p ON p.id = c.exportador_pessoa_id
  UNION ALL
  SELECT 'di', d.id, d.chave, d.estabelecimento_id, d.moeda, d.numero_di, d.data_registro::text, NULL,
         d.valor_aduaneiro_brl_centavos, NULL, NULL, NULL, NULL, NULL,
         concat_ws(' | ', 'taxa=' || d.taxa_texto, 'fob_moeda=' || d.valor_fob_moeda_centavos, 'frete_seguro_moeda=' || d.frete_seguro_moeda_centavos)
    FROM erp.di d
  UNION ALL
  SELECT 'apuracao', a.id, a.chave, NULL, a.tipo_apuracao, a.doc_ref, NULL, a.competencia,
         a.receita_bruta_centavos, a.tributo_apurado_centavos, NULL, NULL, NULL, NULL, 'rbt12=' || a.rbt12_centavos
    FROM erp.apuracao a
)
SELECT b.tabela, b.id, b.chave, split_part(b.chave, 'extdoc:', 2) AS caminho_pdf,
       es.chave AS estabelecimento, es.cnpj AS cnpj_estabelecimento,
       b.tipo, b.numero, b.data, b.competencia, b.valor_centavos, b.valor2_centavos,
       b.papel1, b.nome1, b.papel2, b.nome2, b.detalhe
  FROM base b
  LEFT JOIN erp.estabelecimento es ON es.id = b.estabelecimento_id
 WHERE b.chave LIKE '%extdoc:%'
 ORDER BY caminho_pdf, b.tabela, b.id;
