# Dossiê 4: plano da parte técnica (números, scripts, planilha)

> **Executor:** Antigravity com o orquestrador Gemini (`gemini-pro-orchestrator-argon`) como `self`, seguindo a skill `agent-routing`.
> **Autor do plano:** Claude (06/12/2026). Claude não executa; só revisa o resultado final.
> **Prazo do D4:** 14/12/2026, 23h59. A parte técnica deve terminar até **10/12/2026**, para sobrar tempo para os textos.

## 1. Objetivo

Gerar, **só por script**, todos os números de que o D4 precisa:
- Parte II do Doc 1 (21 perguntas sobre os documentos);
- simulação dos Modelos A e B (seção 5 da atividade);
- matriz de evidências;
- conciliação bancária e conferência contábil;
- planilha `.xlsx` com fórmulas.

**Fora do escopo deste plano** (Claude faz depois): Parte I (legislação), parecer, resposta à carta dos sócios, ética e textos dos PDFs.

## 2. Fontes de verdade

1. **Banco de produção (Supabase).** É a fonte primária. O `localhost` está desatualizado e **não deve ser usado**.
2. **Arquivos em `../D4/`.** Só para conferência e para nomear evidências: extratos `.xlsx`, balancetes `.xlsx`, ficha de estoque `.xlsx` e nomes dos PDFs.
3. **Enunciado:** `../D4/Atividade_Dossie4_Doc1_SN_Reforma_Tributaria_ALUNOS.docx`, seções 4, 5, 7 e 8.
4. **Carta dos sócios:** `../D4/Carta_dos_socios_ao_contador_Goiania.pdf`.
5. **Proibido:** `Arquivado_antigo`, rascunhos, contas feitas na conversa.

## 3. Mapa dos dados (conferido por Claude no Supabase em 06/12/2026)

| Empresa | `empresa_id` | Estabelecimentos (`id`) | O que existe no banco |
|---|---|---|---|
| Rota Sul Importadora Ltda (D4, SC) | **2** | 3 matriz Joinville/SC; 4 filial Itajaí/SC | 1.873 lançamentos (2025: 1.134; 2026: 739), 37 contas, contas bancárias 1 (553 mov.) e 2 (141 mov.), CT-e, NFS-e, faturas. **Nenhuma NF-e de saída** |
| Meia Ponte Pneus (D4, GO) | **3** | 5 único Goiânia/GO | NF-e de saída 2026: 183; NF-e de compra 8; NF-e de importação 4; CT-e 12; NFS-e 16; conta bancária 3 (428 mov., jan–ago/2026); 8 PGDAS em `erp.apuracao`. **Nenhum lançamento contábil** |
| Rota Sul do D2/D3 (GO) | 1 | 1, 2 | **Congelada. Não ler para o D4, não alterar** |
| Horizonte, CFDT, PRISMA | 4, 5, 6 | — | Fora do D4 |

Tabelas úteis (esquema `erp`):
- `lancamento`, `partida` (`lancamento_id`, `conta_id`, `dc`, `valor_centavos`), `conta_contabil`, `saldo`;
- `conta_bancaria`, `movimento_bancario` (`tipo_dc`, `valor_centavos`, `saldo_apos_centavos`, `historico`, `doc_ref`);
- `documento_fiscal` (`tipo_documento`, `uf_destino`, `ind_ie_destinatario`, `destinatario_pessoa_id`, `valor_total_centavos`, `doc_ref`), `item_tributo`, `pessoa`;
- `guia`, `apuracao`, `estoque_movimento`;
- view `vw_d4_faturamento_grupo_economico` (`ano_mes`, `empresa_chave`, `qtd_nfes`, `faturamento_centavos`).

Os nomes da tabela de itens da NF-e e da tabela de arquivos **não** foram conferidos: o T01 deve descobri-los no `information_schema`.

**Fato que muda o método.** A Rota Sul (empresa 2) não tem NF-e de saída no banco. O enunciado diz que a receita B2C dela vem de "depósitos de numerário e créditos de cartão nos extratos". Por isso a receita da Rota Sul é medida por **duas fontes**: as contas de receita da contabilidade e a classificação do extrato. As duas são comparadas, e as diferenças são registradas. Nenhuma das duas é ajustada para "bater".

## 4. Regras invioláveis (valem para todo worker)

1. **D1, D2 e D3 congelados.** Não alterar nenhum arquivo fora de `sistema/d4/`, `sistema/testes/test_d4_*.py` e `docs/planos_d4/`. Em especial, não tocar em `sistema/web/*`, `emissor_*`, `planilha_dossie*`, `repo_d2.py`, `repo_d3.py`, `banco/`, `sistema/video/`.
2. **Nada de escrita no banco.** Só `SELECT`. Se algum dado precisar de correção, gerar um arquivo `docs/revisao_d4_sql/NN_titulo.sql` que **começa com trava** ("já aplicado, não rode de novo"), no modelo de `docs/revisao_d3_sql/26_homologa_textos.sql`. A usuária roda no Supabase.
3. **Testes nunca usam o banco.** Testes usam fixtures pequenas em memória. Valores de fixture não são "o gabarito do caso".
4. **Nenhum número digitado.** Todo número de saída vem de função. As premissas do enunciado (seção 4) entram **uma vez**, num dicionário `PREMISSAS_ENUNCIADO`, com a fonte "Atividade D4 Doc 1, seção 4". Assim as médias recalculadas podem ser comparadas com elas.
5. **Dinheiro em centavos inteiros** (`int`). Percentuais com `Decimal`. Arredondamento só na apresentação (`ROUND_HALF_UP`, 2 casas).
6. **Divergência não se corrige: se registra.** Toda diferença entre fontes vai para a lista `divergencias` (fonte A, fonte B, valor A, valor B, diferença, evidência).
7. **Sem credenciais em arquivo.** `DATABASE_URL` só na variável de ambiente da sessão da usuária.
8. **Sem dados pessoais reais.** O acervo é fictício. Mesmo assim, não enviar nada para serviços externos.
9. Código enxuto (ponytail): funções puras `montar_*` testáveis e uma função `carregar_*` fina que lê o snapshot.

## 5. Arquitetura

```
Supabase ──(T01 extrator, rodado UMA vez pela usuária)──► docs/planos_d4/dados/base_d4.json
../D4/*.xlsx ─────────────────────────────────────────────┘
                     │
   T02 diagnóstico · T03 banco · T04 indicadores · T05 motor A/B · T06 contábil · T07 conciliação · T08 evidências
                     │  (funções puras em sistema/d4/, leem o snapshot)
                     ▼
   T09 planilha D4_Memoria_Calculo.xlsx  ·  T10 rodar_tudo → docs/planos_d4/saida/*.md + RELATORIO_TECNICO.md
```

**Por que snapshot:** os workers rodam em worktrees isolados, sem credencial. O snapshot é um JSON versionado (dados fictícios), e todos os scripts ficam reprodutíveis e testáveis.

## 6. Tarefas e roteamento

| ID | Tarefa | Arquivos novos | Depende de | Executor | Validador |
|---|---|---|---|---|---|
| T01 | Extrator do snapshot | `sistema/d4/__init__.py`, `sistema/d4/extrair_base.py`, `test_d4_extrair.py` | — | `gemini-4-neon-high` | `gemini-4-carbon-medium` |
| T05 | Motor Modelos A e B | `sistema/d4/motor_reforma.py`, `test_d4_motor_reforma.py` | — | `gemini-4-neon-high` | `gemini-4-carbon-high` |
| **M1** | **Passo manual:** rodar T01 no Supabase e commitar o snapshot | `docs/planos_d4/dados/base_d4.json` | T01 | usuária + orquestrador | orquestrador confere contagens (§3) |
| T02 | Diagnóstico de cobertura | `sistema/d4/diagnostico.py`, teste | M1 | `gemini-4-hydrogen-high` | null (gate basta) |
| T03 | Classificador do extrato | `sistema/d4/classificar_banco.py`, teste | M1 | `gemini-4-neon-high` | `gemini-4-carbon-high` |
| T06 | Conferência contábil | `sistema/d4/conferencia_contabil.py`, teste | M1 | `gemini-4-neon-high` | `gemini-4-carbon-medium` |
| T04 | Indicadores da Parte II | `sistema/d4/indicadores.py`, teste | T03 | `gemini-4-neon-high` | `gemini-4-carbon-high` |
| T07 | Conciliação e sinais de grupo econômico | `sistema/d4/conciliacao.py`, teste | T03 | `gemini-4-neon-high` | `gemini-4-carbon-high` |
| T08 | Matriz de evidências | `sistema/d4/evidencias.py`, teste | T04 | `gemini-4-neon-medium` | `gemini-4-carbon-medium` |
| T09 | Planilha com fórmulas | `sistema/d4/planilha_d4.py`, teste | T04, T05, T06, T07, T08 | `gemini-4-neon-high` | `gemini-4-carbon-medium` |
| T10 | Rodar tudo e relatório | `sistema/d4/rodar_tudo.py`, `docs/planos_d4/saida/` | T09 | `gemini-4-hydrogen-high` | null |

- Fallback de cota em todos: `-f gemini-4-neon-medium`. **Nunca** `claude-*` como fallback: a cota do Claude está em 76%.
- Os IDs seguem a lista do `agy models` de 05/12/2026. Se algum ID não existir, o orquestrador troca pelo mais próximo e anota em `docs/planos_d4/saida/LOG_ORQUESTRADOR.md`.
- Specs: `docs/planos_d4/specs/T01.md` … `T10.md`.
- Lotes:
  - `batch_d4_a.json`: T01 e T05, em paralelo;
  - passo M1;
  - `batch_d4_b.json`: T02 a T10.

## 7. Sequência para o orquestrador

1. `cd plataforma`, `git status`. Os arquivos sujos que já existem (`banco/trabalho.db`, `sistema/video/*`, `.mcp.json`, `docs/revisao_d3_sql/validacao/*`) **não são do D4**: não adicionar, não apagar, não commitar.
2. Conferir que está no ramo `d4-tecnico` (Claude já criou, com este plano commitado). **Não fazer merge nem push em `master`** (é o deploy de produção no Vercel). A usuária decide.
3. Rodar `batch_d4_a.json` (PowerShell):
   ```powershell
   $env:DISPATCH_HOST="antigravity"; & "C:\Users\Asa Branca\Github\agent-dispatch\dispatch-queue.cmd" run docs\planos_d4\batch_d4_a.json
   ```
4. **M1.** Pedir à usuária que, na sessão PowerShell dela, defina `DATABASE_URL` para o Supabase (de preferência um usuário só de leitura) e rode:
   ```powershell
   python -m sistema.d4.extrair_base --saida docs/planos_d4/dados/base_d4.json
   ```
   Conferir no JSON as contagens do §3: lançamentos da empresa 2 = 1.873; movimentos das contas 1, 2 e 3 = 553, 141 e 428; NF-e de saída da Meia Ponte em 2026 = 183. Se não baterem, **parar** e registrar no LOG. Commitar o snapshot.
5. Rodar `batch_d4_b.json`.
6. Pós-lote (skill agent-routing, "After a batch"):
   - `git show --stat` de cada commit;
   - rodar `python -m sistema.d4.rodar_tudo`;
   - ler `docs/planos_d4/saida/RELATORIO_TECNICO.md`;
   - rodar a regressão do D3: `python -m pytest -q sistema/testes -k d3 --deselect sistema/testes/test_web_dossie1_ux_pdf.py` (deve seguir com 69 testes passando, sem falha nova).
7. Revisão ponytail do diff combinado com um worker barato e só leitura (`agy-run -r -m gemini-4-hydrogen-medium`).
8. Entregar à usuária o resumo do §8. Escalada: se uma tarefa escalar duas vezes com o mesmo feedback, parar e registrar no LOG para Claude revisar. Não insistir com o mesmo modelo.

## 8. Critérios de aceite (o que Claude vai conferir)

- [ ] `RELATORIO_TECNICO.md` responde, com número e fonte, às perguntas 1–7, 10, 13–18 e 20 da Parte II (as demais são julgamento e ficam com Claude).
- [ ] Tabela "premissa do enunciado × valor recalculado" para cada linha da seção 4, com diferença em R$ e %.
- [ ] Simulação A e B para Rota Sul, Meia Ponte e conjunto, em dois cenários: (a) premissas do enunciado; (b) valores apurados (sensibilidade).
- [ ] Faturamento em 12 meses e em 2026 por empresa e do conjunto, comparado com o teto de R$ 4,8 mi e com os valores da carta (R$ 2,4 mi; R$ 250–330 mil por mês).
- [ ] Lista de divergências entre carta e documentos, com evidência.
- [ ] Matriz de evidências com 12 documentos ou mais, sendo 4 ou mais por empresa, e todo arquivo citado existente em `../D4/`.
- [ ] Planilha abre no Excel, com fórmulas (não só valores) nas abas de simulação.
- [ ] Nenhum arquivo fora do escopo do §4.1 alterado (`git diff --stat master...d4-tecnico`).
- [ ] Todos os testes `test_d4_*` passam, e a regressão do D3 não piora.
