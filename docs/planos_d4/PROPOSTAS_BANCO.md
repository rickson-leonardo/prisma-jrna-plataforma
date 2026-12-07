# Propostas de mudança no banco: D4

Canal de ida e volta descrito no §9 de `00_PLANO_D4_TECNICO.md` e no §3/§5 de `01_PLANO_D4_FASE2_DOCUMENTOS.md`. Status: `proposta` → `aprovada`/`recusada` → `aplicada` (com data).

| ID | Tarefa | Tipo | O que muda | Por quê | Impacto D1/D2/D3 | Arquivo SQL | Status |
|---|---|---|---|---|---|---|---|
| PB-T03-1 | T03 | esquema | Cria `erp.d4_classificacao_bancaria` (1:1 com `erp.movimento_bancario`) | Persistir categoria, regra, creditabilidade e contraparte do extrato para homologação pela RT | Nenhum (tabela nova `d4_*`) | `docs/planos_d4/propostas_sql/PB-T03-1.sql` → `sistema/pg/migrations/014_d4_homologacao.sql` | aprovada; aplicada na caixa (2026-12-06) |
| PB-T04-1 | T04 | esquema | Cria `erp.d4_premissas_apuradas` (`empresa_id IN (2, 3)`) | Persistir médias apuradas jan–ago/2026 por empresa para homologação pela RT | Nenhum (tabela nova `d4_*` restrita a empresas 2 e 3) | `docs/planos_d4/propostas_sql/PB-T04-1.sql` → `sistema/pg/migrations/014_d4_homologacao.sql` | aprovada; aplicada na caixa (2026-12-06) |
| PB-T08-1 | T08 | esquema | Cria `erp.d4_evidencia_documental` (`empresa_id IN (2, 3)`) | Persistir matriz de evidências selecionadas e candidatas para homologação pela RT | Nenhum (tabela nova `d4_*` restrita a empresas 2 e 3) | `docs/planos_d4/propostas_sql/PB-T08-1.sql` → `sistema/pg/migrations/014_d4_homologacao.sql` | aprovada; aplicada na caixa (2026-12-06) |
| F2-02 | F2-02 | esquema | Vincula `erp.dossie` (`D4`) a `emp:rota_sul_d4`; amplia `CHECK`s (superconjunto) e adiciona blocos D4 em `vw_pendencias_quarentena` e `vw_placar_conformidade` | Habilitar textos (`d4_00_indice`..`d4_11_ia`), matrizes (`d4_p1`..`d4_p10`) e quarentena/placar do D4 | Nenhum (mantém 100% dos valores e blocos D1/D2/D3) | `sistema/pg/migrations/015_d4_documentos.sql` | aprovada; aplicada na caixa (2026-12-06) |
| F2-01 | F2-01 | dado | Carga inicial de `d4_classificacao_bancaria` (1.122), `d4_premissas_apuradas` (2) e `d4_evidencia_documental` (765; 13 selecionadas) | Persistir resultados do motor na plataforma com `origem_registro='motor_d4'` e `pendente_revisao` | Nenhum (empresas 2 e 3 apenas) | `docs/revisao_d4_sql/01_popular_tabelas_d4.sql` | aprovada; aplicada na caixa (2026-12-06) |
| F2-05 | F2-05 | dado | Insere 36 seções narrativas dos Docs 02, 03, 04, 06, 09, 10 e 11 em `erp.documento_secao` | Redigir objetivo, método, leitura das tabelas e conclusão descritiva sem números digitados | Nenhum (`dossie='D4'`, `emp:rota_sul_d4`) | `docs/revisao_d4_sql/02_textos_docs_gemini.sql` | aprovada; aplicada na caixa (2026-12-06) |
| F2-06 | F2-06 | dado | Insere 23 seções dos Docs 00, 01, 05, 07 e 08 (estrutura + 14 vagas `"Em redação pela RT"`) | Preparar estrutura e reservas de parecer/normas/recomendação para redação de Claude/RT | Nenhum (`dossie='D4'`, `emp:rota_sul_d4`) | `docs/revisao_d4_sql/03_vagas_docs_claude.sql` | aprovada; aplicada na caixa (2026-12-06) |
| F2-07 | F2-07 | dado | Insere 22 critérios (`R4-01`..`R4-22`, matrizes `d4_p1`..`d4_p10`) e 22 avaliações iniciais | Cobrir os 18 itens da seção 10 e exigências das seções 6–9 na régua do D4 | Nenhum (`dossie='D4'`, `emp:rota_sul_d4`) | `docs/revisao_d4_sql/04_regua_d4.sql` | aprovada; aplicada na caixa (2026-12-06) |

## Ordem de aplicação em produção (SQL Editor do Supabase)

Execute um arquivo por vez, exatamente nesta ordem (todos têm trava contra reexecução e conferência final antes do `COMMIT`):

1. `sistema/pg/migrations/014_d4_homologacao.sql` — cria as 3 tabelas de homologação do D4 (`erp.d4_classificacao_bancaria`, `erp.d4_premissas_apuradas`, `erp.d4_evidencia_documental`) e registra a migração em `auditoria.schema_migration`.
   - **O que conferir:** `SELECT versao FROM auditoria.schema_migration WHERE versao = '014_d4_homologacao'` retorna 1 linha (e nenhuma tabela/linha de `empresa_id IN (1, 4, 5, 6)` foi alterada).
2. `sistema/pg/migrations/015_d4_documentos.sql` — vincula o dossiê `D4` a `emp:rota_sul_d4`, amplia os `CHECK`s de documentos/matrizes como superconjunto e inclui os blocos `D4` em `vw_pendencias_quarentena` e `vw_placar_conformidade`.
   - **O que conferir:** `SELECT versao FROM auditoria.schema_migration WHERE versao = '015_d4_documentos'` retorna 1 linha e as contagens de `vw_pendencias_quarentena` para `dossie IN ('D1', 'D2', 'D3')` permanecem iguais às anteriores.
3. `docs/revisao_d4_sql/01_popular_tabelas_d4.sql` — grava os resultados calculados pelo motor do D4 nas 3 tabelas criadas pela migração `014` com status `pendente_revisao`.
   - **O que conferir:** `SELECT count(*) FROM erp.d4_classificacao_bancaria` = `1122`, `erp.d4_premissas_apuradas` = `2` e `erp.d4_evidencia_documental` = `765` (`13` com `selecionada = true`).
4. `docs/revisao_d4_sql/02_textos_docs_gemini.sql` — insere as 36 seções descritivas dos Docs 02, 03, 04, 06, 09, 10 e 11 em `erp.documento_secao` (`dossie = 'D4'`, `pendente_revisao`).
   - **O que conferir:** o `SELECT` final do script lista 36 seções distribuídas pelos 7 documentos, todas com `status_validacao = 'pendente_revisao'`.
5. `docs/revisao_d4_sql/03_vagas_docs_claude.sql` — insere as 23 seções de estrutura e as 14 seções-vaga (`"Em redação pela RT"`) dos Docs 00, 01, 05, 07 e 08 em `erp.documento_secao`.
   - **O que conferir:** `SELECT count(*) FROM erp.documento_secao WHERE dossie = 'D4'` totaliza `59` seções (`36 + 23`), sendo `14` vagas aguardando redação.
6. `docs/revisao_d4_sql/04_regua_d4.sql` — insere os 22 critérios (`R4-01` a `R4-22` em `d4_p1`..`d4_p10`) e suas 22 avaliações iniciais para `emp:rota_sul_d4`.
   - **O que conferir:** `SELECT count(*) FROM auditoria.avaliacao_conformidade WHERE dossie = 'D4'` retorna `22` (`12` com nota `4` e `10` com nota `NULL` aguardando conclusão dos textos e homologação pela RT).
