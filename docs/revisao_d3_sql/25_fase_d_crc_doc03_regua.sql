-- D3 · SQL 25 (Fase D): CRC da aprovadora nos cadastros do D3, texto das correções do Doc 03
-- e justificativa do critério F-04 da régua.
-- Por quê: 4 registros do D3 dão à Nathalia o CRC-DF 004.821/O-2, que é o registro da empresa
-- (Prisma JRNA, pid:g07:pj:crc). O CRC dela é 025.431/O-7 (pid:g07:nath:crc).
-- Muda só o número do CRC no campo do aprovador: produtos PN-9018 e CA-18 e os 2 estabelecimentos (matriz e Itajaí).
-- O conteúdo aprovado não muda, por isso a homologação fica como está.
-- D1 e D2 não são tocados: lá o 004.821/O-2 aparece como registro da empresa, que está certo.
-- Rodar UMA vez. Se rodar de novo, a trava para com "já aplicado".
BEGIN;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM erp.produto WHERE aprovador_cadastro LIKE 'Nathalia Peres Araujo — CRC-DF 004.821/O-2%')
     AND NOT EXISTS (SELECT 1 FROM erp.estabelecimento_fiscal WHERE aprovador_alteracao LIKE 'Nathalia Peres Araujo — CRC-DF 004.821/O-2%') THEN
    RAISE EXCEPTION 'SQL 25 já aplicado (nenhum aprovador com o CRC da empresa). Não rode de novo.';
  END IF;
END $$;

UPDATE erp.produto
   SET aprovador_cadastro = replace(aprovador_cadastro, 'CRC-DF 004.821/O-2', 'CRC-DF 025.431/O-7')
 WHERE aprovador_cadastro LIKE 'Nathalia Peres Araujo — CRC-DF 004.821/O-2%'
   AND chave IN ('prod:PN-9018', 'prod:CA-18');

UPDATE erp.estabelecimento_fiscal
   SET aprovador_alteracao = replace(aprovador_alteracao, 'CRC-DF 004.821/O-2', 'CRC-DF 025.431/O-7')
 WHERE aprovador_alteracao LIKE 'Nathalia Peres Araujo — CRC-DF 004.821/O-2%'
   AND chave IN ('ef:est:rota_sul_d2:matriz', 'ef:est:rota_sul_d2:filial_itajai');

DO $$
BEGIN
  IF (SELECT count(*) FROM erp.produto WHERE chave IN ('prod:PN-9018', 'prod:CA-18')
        AND aprovador_cadastro = 'Nathalia Peres Araujo — CRC-DF 025.431/O-7') <> 2
     OR (SELECT count(*) FROM erp.estabelecimento_fiscal
          WHERE chave IN ('ef:est:rota_sul_d2:matriz', 'ef:est:rota_sul_d2:filial_itajai')
            AND aprovador_alteracao = 'Nathalia Peres Araujo — CRC-DF 025.431/O-7 (RT desde 01/09/2026)') <> 2 THEN
    RAISE EXCEPTION 'Esperados 2 produtos e 2 estabelecimentos corrigidos; nada foi gravado.';
  END IF;
END $$;

-- Doc 03, seção "Correções em relação à proposta inicial" (SQL 21): o texto citava só 2 correções.
-- A proposta do SQL 02 tinha CSOSN 201 nas vendas, CSOSN 900 e ST na transferência e CSTs em branco;
-- o SQL 10 corrigiu os quatro pontos. O texto volta a listar todos. A seção segue pendente para a RT.
UPDATE erp.documento_secao
   SET conteudo_md = $md$A primeira proposta de configuração (registrada antes da revisão) tinha quatro pontos errados, corrigidos na revisão da estação F3:

- **Transferência com ST.** A proposta marcava ST na transferência da matriz para a filial. A cláusula nona, II, do Convênio 142/2018 afasta a ST na transferência interestadual quando o destino não é varejista; a ST cabe na venda seguinte, feita pela filial.
- **CSOSN da transferência.** Era 900 (outros); o correto é **400**, operação não tributada pelo ICMS.
- **CSOSN das vendas.** Era 201; o correto é **202**, porque o comprador revende sob ST e não aproveita crédito.
- **CSTs de PIS/Cofins e de IPI.** Estavam em branco ou "a pesquisar"; agora estão preenchidos (98 e 49 na entrada; 99 nas vendas; 49 e 99 na transferência).

Além disso, o CEST da câmara de ar estava como 16.006.00, que no Anexo XVI do Convênio 142/2018 é o de pneus recauchutados. O correto é 16.008.00.

**Por que o CFOP fica na operação e não no produto:** o mesmo pneu recebe quatro CFOPs diferentes conforme a operação. Se o código ficasse fixo no cadastro do produto, a nota de transferência sairia com o CFOP de venda.$md$,
       status_validacao = 'pendente_revisao'
 WHERE chave = 'sec:d3:03:analise_correcoes' AND conteudo_md LIKE 'A revisão corrigiu dois pontos%';

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM erp.documento_secao
       WHERE chave = 'sec:d3:03:analise_correcoes' AND conteudo_md LIKE 'A primeira proposta de configuração%') THEN
    RAISE EXCEPTION 'O texto do Doc 03 (correções da proposta inicial) não foi atualizado; nada foi gravado.';
  END IF;
END $$;

-- Régua, critério F-04: a justificativa ainda dizia "DIFAL segue pendente (ADI 5464)".
-- O SQL 20 homologou o DIFAL como não aplicável ao optante (ADI 5469 e Tema 1093). A nota 4 não muda;
-- o texto mudou, então volta para a RT homologar.
UPDATE auditoria.avaliacao_conformidade av
   SET justificativa_sustentacao = 'Aplicabilidade justificada, inclusive das que não se aplicam (DARF de IPI, DIFAL do optante remetente, EFD ICMS/IPI), com os achados da F6. DIFAL: não se aplica ao optante (STF, ADI 5469 e Tema 1093), com o risco de cobrança estadual registrado (V-04).',
       status_validacao = 'pendente_revisao'
  FROM auditoria.criterio_conformidade c
 WHERE c.id = av.criterio_id AND c.dossie = 'D3' AND c.codigo = 'F-04'
   AND av.justificativa_sustentacao LIKE '%DIFAL segue pendente%';

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM auditoria.avaliacao_conformidade av JOIN auditoria.criterio_conformidade c ON c.id = av.criterio_id
              WHERE c.dossie = 'D3' AND c.codigo = 'F-04' AND av.justificativa_sustentacao LIKE '%DIFAL segue pendente%') THEN
    RAISE EXCEPTION 'A justificativa do F-04 não foi atualizada; nada foi gravado.';
  END IF;
END $$;

SELECT 'produto' AS tabela, chave, aprovador_cadastro AS aprovador, status_validacao FROM erp.produto
 WHERE chave IN ('prod:PN-9018', 'prod:CA-18')
UNION ALL
SELECT 'estabelecimento_fiscal', chave, aprovador_alteracao, status_validacao FROM erp.estabelecimento_fiscal
 WHERE chave IN ('ef:est:rota_sul_d2:matriz', 'ef:est:rota_sul_d2:filial_itajai');

COMMIT;
