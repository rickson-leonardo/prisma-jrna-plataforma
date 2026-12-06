# Log do Orquestrador — Dossiê 4 (Parte Técnica)

- **Data/hora início:** 2026-12-06 13:35 (-03:00)
- **Ramo:** `d4-tecnico` (commit base `d2591c3`)
- **Caixa de areia (`lab_d4_caixa`):** verificada via `sistema.d4.conexao.conectar_caixa()` (`erp.lancamento` = 1877 registros).
- **Dump de segurança (§9.5):** `%TEMP%\d4_caixa_inicial.dump` gerado antes da execução do lote.
- **Arquivos sujos pré-existentes ignorados (§7.1):** `banco/trabalho.db`, `sistema/video/*`, `.mcp.json`, `docs/revisao_d3_sql/validacao/*`.

## Eventos e Decisões

- Pré-voo concluído; iniciando execução do lote `docs/planos_d4/batch_d4.json` com `dispatch-queue.cmd`.
- Lote `T01`–`T09` concluído com sucesso na 1ª tentativa (todos validados e commitados no ramo `d4-tecnico`).
- `T10` escalou após 3 tentativas apenas no gate 2 (`python -m pytest -q sistema/testes -k d4`): os 100 testes D4 passaram, mas `-k d4` capturou o teste legado `sistema/testes/test_fase2_pdfs.py::test_todos_51_modelos_extraidos_e_zero_linhas_sem_destino_d4`, que tenta reconstruir `banco/laboratorio.db` dentro da worktree isolada onde `ACERVO_DIR` não contém `D4/`.
- Executando `dispatch-queue.cmd retry docs\planos_d4\batch_d4.json T10` (tentativa única) com `ACERVO_DIR` e `LABORATORIO_DB` exportados para o caminho real.
