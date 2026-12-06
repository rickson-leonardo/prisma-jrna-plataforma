# Propostas de mudança no banco: D4

Canal de ida e volta descrito no §9 de `00_PLANO_D4_TECNICO.md`. Status: `proposta` → `aprovada`/`recusada` → `aplicada` (com data).

| ID | Tarefa | Tipo | O que muda | Por quê | Impacto D1/D2/D3 | Arquivo SQL | Status |
|---|---|---|---|---|---|---|---|
| PB-T03-1 | T03 | esquema | Cria `erp.d4_classificacao_bancaria` (1:1 com `erp.movimento_bancario`) | Persistir categoria, regra, creditabilidade e contraparte do extrato para homologação pela RT | Nenhum (tabela nova `d4_*`) | `docs/planos_d4/propostas_sql/PB-T03-1.sql` → `sistema/pg/migrations/014_d4_homologacao.sql` | aprovada; aplicada na caixa (2026-12-06) |
| PB-T04-1 | T04 | esquema | Cria `erp.d4_premissas_apuradas` (`empresa_id IN (2, 3)`) | Persistir médias apuradas jan–ago/2026 por empresa para homologação pela RT | Nenhum (tabela nova `d4_*` restrita a empresas 2 e 3) | `docs/planos_d4/propostas_sql/PB-T04-1.sql` → `sistema/pg/migrations/014_d4_homologacao.sql` | aprovada; aplicada na caixa (2026-12-06) |
| PB-T08-1 | T08 | esquema | Cria `erp.d4_evidencia_documental` (`empresa_id IN (2, 3)`) | Persistir matriz de evidências selecionadas e candidatas para homologação pela RT | Nenhum (tabela nova `d4_*` restrita a empresas 2 e 3) | `docs/planos_d4/propostas_sql/PB-T08-1.sql` → `sistema/pg/migrations/014_d4_homologacao.sql` | aprovada; aplicada na caixa (2026-12-06) |

## Ordem de aplicação em produção (SQL Editor do Supabase)

1. `sistema/pg/migrations/014_d4_homologacao.sql` — cria as 3 tabelas de homologação do D4 (`erp.d4_classificacao_bancaria`, `erp.d4_premissas_apuradas`, `erp.d4_evidencia_documental`) com trava contra reexecução e registro em `auditoria.schema_migration`.
   - **O que conferir:** após executar, confirmar que a saída não teve erro e que `SELECT versao FROM auditoria.schema_migration WHERE versao = '014_d4_homologacao'` retorna 1 linha (e `SELECT count(*) FROM erp.empresa WHERE id IN (1, 4, 5, 6)` permanece inalterado).
