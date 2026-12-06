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
- `T10` concluída com sucesso (`10/10` tarefas do lote concluídas e validadas no ramo `d4-tecnico`).
- Consolidadas as 3 propostas de esquema (`PB-T03-1`, `PB-T04-1`, `PB-T08-1`) em `sistema/pg/migrations/014_d4_homologacao.sql`.
- Tentativa de revisão só leitura da `014` via `agy-run` (`gemini-4-carbon-high` / fallback `gemini-4-neon-medium`) falhou com `RESOURCE_EXHAUSTED` (429 — saldo de créditos AI esgotado no CLI); revisão de isolamento e revisão ponytail executadas via subagente nativo `research` (`flash`).
- Revisão de isolamento da `014_d4_homologacao.sql` concluída: `PB-T03-1`, `PB-T04-1` e `PB-T08-1` aprovadas com impacto nulo sobre D1/D2/D3.
- `sistema/d4/base.py` e `sistema/testes/test_d4_base.py` atualizados para carregar as 3 tabelas opcionais `d4_*` via `TABELAS_OPCIONAIS_D4` sem falhar caso ainda não existam no banco (§9.2.5).
- Teste de fogo (§9.4.4) aprovado: caixa `lab_d4_caixa` recriada a partir de `%TEMP%\d4_caixa_inicial.dump` (`erp.lancamento = 1877`), aplicada `014_d4_homologacao.sql` (2ª execução bloqueada pela trava como esperado), e todas as saídas (`00_diagnostico.md`, `01`–`05` JSON e `RELATORIO_TECNICO.md`) resultaram 100% idênticas antes e depois.
- Pendência/observação para a próxima etapa (homologação pela RT / emissão): as 3 tabelas criadas pela `014_d4_homologacao.sql` (`erp.d4_classificacao_bancaria`, `erp.d4_premissas_apuradas`, `erp.d4_evidencia_documental`) estão prontas no esquema, mas vazias até que os registros calculados sejam gravados via SQL de dados para revisão/homologação (`provisorio_ate` permanece preenchido nos JSONs enquanto vazias).
- Observação sobre os dados do acervo: os movimentos `537` e `689` (`TED418550`) da Rota Sul possuem `valor_centavos = 0` na tabela `erp.movimento_bancario` do banco original, aparecendo como `R$ 0,00` na seção `rs_so_no_extrato` de divergências.
- Revisão Ponytail (`research`/`flash`) aplicada com segurança nos pontos sem impacto de contrato (`_fechar_entidade` em `motor_reforma.py` e conjuntos de presença em `diagnostico.py`); demais sugestões estruturais maiores preservadas intactas para não alterar contratos testados entre os 10 módulos.
- **Fase 2 iniciada:** baseline de regressão (`pytest -k "d1 or d2 or d3 or d4" --deselect test_web_dossie1_ux_pdf.py --deselect test_fase2_pdfs.py`) registrou `202 passed, 1 failed` pré-existente em `sistema/testes/test_web_dossie2.py::test_planilha_aberta_d2_formulas_e_16_previas` (`d2_16_rastreabilidade` com `nota` nula no `lab_contabil` local desatualizado). Probe em `agy-run` com `gemini-4-hydrogen-low` respondeu `OK`.
