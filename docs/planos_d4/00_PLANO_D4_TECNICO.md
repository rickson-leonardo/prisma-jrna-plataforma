# Dossiê 4: plano da parte técnica (números, scripts, planilha)

> **Executor:** Antigravity, com o orquestrador Gemini (`gemini-pro-orchestrator-argon`) como `self`, seguindo a skill `agent-routing`.
> **Autor do plano:** Claude (06/12/2026). Claude não executa; revisa o resultado final.
> **Modo de execução: de 0 a 100, sem paradas.** A usuária quer o trabalho completo e depois corrige. O orquestrador não pede confirmação no meio. Dúvida ou bloqueio vira registro em `docs/planos_d4/saida/LOG_ORQUESTRADOR.md`, e ele segue com o que for possível.
> **Prazo do D4:** 14/12/2026, 23h59. A parte técnica deve terminar até **10/12/2026**.

## 1. Objetivo

Gerar, por script, todos os números de que o D4 precisa:
- Parte II do Doc 1 (perguntas respondíveis por número);
- simulação dos Modelos A e B (seção 5 da atividade);
- matriz de evidências;
- conciliação bancária e conferência contábil;
- planilha `.xlsx` com fórmulas;
- as mudanças de banco que a plataforma precisa para guardar e homologar esses resultados.

**Fora do escopo** (Claude faz depois): Parte I (legislação), parecer, resposta à carta dos sócios, ética e textos dos PDFs.

## 2. Referências: leia antes de começar

| O quê | Onde | Para quê |
|---|---|---|
| Enunciado do D4, Doc 1 | `../D4/Atividade_Dossie4_Doc1_SN_Reforma_Tributaria_ALUNOS.docx` (seções 4, 5, 7, 8) | Premissas, fórmulas, perguntas |
| Carta dos sócios | `../D4/Carta_dos_socios_ao_contador_Goiania.pdf` | Fatos alegados (R$ 2,4 mi; R$ 250–330 mil/mês; teto; PIX dos sócios) |
| Acervo do D4 | `../D4/` (livros, balancetes, extratos, ~2.200 PDFs M##/F##/Goiania) | Nomes de arquivo para as evidências |
| Material dos dossiês anteriores | `../D1/`, `../D2/`, `../D3/` | Como o professor pede as coisas; aulas citadas |
| Devolutivas e resultados | `../Resultado/` | O que o professor já corrigiu (não repetir erros) |
| Como o D3 foi feito | `docs/PLANO_D3_FISCAL.md`, `docs/planos_d3/00_REVISAO_CLAUDE.md`, `docs/D3_REGISTRO_REVISAO.md` | Regras de isolamento, padrão de SQL, lições |
| Padrões de código | `sistema/web/repo_d3.py` (funções `_montar_*` puras + `carregar_*`), `sistema/web/planilha_dossie3.py` (estilo da planilha), `sistema/pg/migrations/011–013` (padrão de migração) | Copiar o estilo; **não alterar** |
| SQL com trava | `docs/revisao_d3_sql/26_homologa_textos.sql` | Modelo de SQL de dado |
| Dicionário e modelo de dados | `docs/dicionario.md`, `docs/er.md`, `docs/decisoes.md` | Significado das tabelas |

## 3. O banco: caixa de areia

- **Supabase** é a produção e a fonte de verdade. **Ninguém do D4 conecta nele.**
- **Caixa de areia:** `lab_d4_caixa`, no Postgres local. É uma cópia completa dos esquemas `erp`, `auditoria` e `acervo` do Supabase, criada por `docs/planos_d4/caixa_areia/criar_caixa.ps1`. A data e as impressões digitais da cópia ficam em `caixa_areia/ultima_criacao.txt`.
- **Toda conexão passa por `sistema/d4/conexao.py` (`conectar_caixa()`).** Ela recusa qualquer banco que não seja `localhost/lab_d4_caixa` (testado em `test_d4_conexao.py`). Não use `sistema/pg/db.py` no D4: o `lab_contabil` local está desatualizado.
- Na caixa, o Gemini **pode** ler, criar tabela, criar coluna e gravar resultado, mas **só aplicando arquivos SQL** (§9). Nada de comando solto: o que não está em arquivo não chega à produção.

### Mapa dos dados (conferido no Supabase em 06/12/2026)

| Empresa | `empresa_id` | Estabelecimentos (`id`) | O que existe |
|---|---|---|---|
| Rota Sul Importadora Ltda (D4, SC) | **2** | 3 matriz Joinville/SC; 4 filial Itajaí/SC | 1.873 lançamentos (2025: 1.134; 2026: 739), 37 contas, contas bancárias 1 (553 mov.) e 2 (141 mov.), CT-e, NFS-e, faturas. **Nenhuma NF-e de saída** |
| Meia Ponte Pneus (D4, GO) | **3** | 5 Goiânia/GO | NF-e de saída 2026: 183; compra: 8; importação: 4; CT-e 12; NFS-e 16; conta bancária 3 (428 mov., jan–ago/2026); 8 PGDAS em `erp.apuracao`. **Nenhum lançamento contábil** |
| Rota Sul do D2/D3 (GO) | 1 | 1, 2 | **Congelada: não ler para o D4, não alterar** |
| Horizonte, CFDT, PRISMA | 4, 5, 6 | — | Fora do D4 |

Tabelas úteis (`erp`):
- `lancamento`, `partida` (`lancamento_id`, `conta_id`, `dc`, `valor_centavos`), `conta_contabil`, `saldo`;
- `conta_bancaria`, `movimento_bancario` (`tipo_dc`, `valor_centavos`, `saldo_apos_centavos`, `historico`, `doc_ref`);
- `documento_fiscal` (`tipo_documento`, `uf_destino`, `ind_ie_destinatario`, `destinatario_pessoa_id`, `valor_total_centavos`, `doc_ref`), `documento_fiscal_item`, `item_tributo`;
- `pessoa`, `pessoa_identificador`;
- `guia`, `guia_composicao`, `apuracao`, `estoque_movimento`, `cambio`, `comprovante`, `recibo`, `liquidacao_cartao`, `fechamento_caixa`, `contrato_credito`, `parcela`;
- view `vw_d4_faturamento_grupo_economico`.

O esquema `acervo` traz o que foi extraído dos arquivos: `ext_extrato_linha` (1.122), `ext_balancete_linha` (1.310), `ext_diario_lancamento`, `ext_razao_linha`, `ext_estoque_linha` (ficha de abertura), `ext_documento` e `bru_arquivo` (nomes dos arquivos). **Use esses dados antes de abrir os `.xlsx`.**

**Fato que muda o método.** A Rota Sul (empresa 2) não tem NF-e de saída no banco. O enunciado diz que a receita B2C dela vem dos "depósitos de numerário e créditos de cartão nos extratos". Por isso a receita da Rota Sul é medida por duas fontes, as contas de receita da contabilidade e o extrato classificado, e as duas são comparadas.

## 4. Regras invioláveis (valem para todo worker)

1. **D1, D2 e D3 congelados.** Não alterar arquivo fora de `sistema/d4/`, `sistema/testes/test_d4_*.py`, `docs/planos_d4/` e `sistema/pg/migrations/014_d4_*.sql`. Em especial, não tocar em `sistema/web/*`, `emissor_*`, `planilha_dossie*`, `repo_d2.py`, `repo_d3.py`, `sistema/pg/db.py`, `sistema/d4/conexao.py`, `banco/`, `sistema/video/`.
2. **Produção intocável.** Só `conectar_caixa()`. A produção recebe SQL **apenas** pelas mãos da usuária, no fim (§9.4).
3. **Testes nunca usam banco.** Fixtures pequenas em memória. Valor de fixture não é "gabarito do caso".
4. **Nenhum número digitado.** Todo número de saída vem de função. As premissas do enunciado entram uma vez em `PREMISSAS_ENUNCIADO` (T05), com a fonte.
5. **Dinheiro em centavos inteiros** (`int`). Percentuais com `Decimal`. Arredondamento `ROUND_HALF_UP` só na apresentação.
6. **Divergência se registra, não se corrige.** Diferença entre fontes vai para `divergencias` (fonte A, fonte B, valor A, valor B, diferença, evidência).
7. **Sem credenciais em arquivo versionado.** `.env.d4` é ignorado pelo git; não copie o conteúdo dele para lugar nenhum.
8. **Sem envio de dados para serviços externos.**
9. Código enxuto (ponytail): funções puras `montar_*` e uma `carregar_*` fina.

## 5. Arquitetura

```
Supabase ──(criar_caixa.ps1, só leitura)──► lab_d4_caixa (local)
                                               │ conectar_caixa()
                       T01 sistema/d4/base.py: carregar_base(conn) → dict
                                               │
   T02 diagnóstico · T03 banco · T04 indicadores · T05 motor A/B · T06 contábil · T07 conciliação · T08 evidências
                         (funções puras sobre o dict; testes com fixture)
                                               ▼
   T09 planilha  ·  T10 rodar_tudo → docs/planos_d4/saida/*  ·  §9 propostas SQL aplicadas na caixa → teste de fogo
```

## 6. Tarefas e roteamento (um lote só: `batch_d4.json`)

| ID | Tarefa | Depende de | Executor | Validador |
|---|---|---|---|---|
| T01 | Camada de leitura `base.py` | — | `gemini-4-neon-high` | `gemini-4-carbon-medium` |
| T05 | Motor dos Modelos A e B | — | `gemini-4-neon-high` | `gemini-4-carbon-high` |
| T02 | Diagnóstico de cobertura | T01 | `gemini-4-hydrogen-high` | — (gate) |
| T03 | Classificador do extrato | T01 | `gemini-4-neon-high` | `gemini-4-carbon-high` |
| T06 | Conferência contábil | T01 | `gemini-4-neon-high` | `gemini-4-carbon-medium` |
| T04 | Indicadores da Parte II | T03, T05 | `gemini-4-neon-high` | `gemini-4-carbon-high` |
| T07 | Conciliação e sinais de grupo econômico | T03 | `gemini-4-neon-high` | `gemini-4-carbon-high` |
| T08 | Matriz de evidências | T04 | `gemini-4-neon-medium` | `gemini-4-carbon-medium` |
| T09 | Planilha com fórmulas | T04, T05, T06, T07, T08 | `gemini-4-neon-high` | `gemini-4-carbon-medium` |
| T10 | Rodar tudo e relatório | T02, T09 | `gemini-4-hydrogen-high` | — (gate) |

- Specs: `docs/planos_d4/specs/T01.md` … `T10.md`.
- Fallback de cota: `-f gemini-4-neon-medium`. **Nunca** `claude-*` (cota do Claude em 76%).
- IDs conforme o `agy models` de 05/12/2026. Se um ID não existir, troque pelo mais próximo e anote no LOG.

## 7. Sequência do orquestrador (sem paradas)

0. Leia este plano inteiro, o §9 e as referências do §2.
1. `cd plataforma`, `git status`, confira o ramo `d4-tecnico`.
   - Os arquivos sujos que já existem (`banco/trabalho.db`, `sistema/video/*`, `.mcp.json`, `docs/revisao_d3_sql/validacao/*`) não são do D4: não adicionar, não apagar, não commitar.
   - **Não fazer merge nem push** (`master` é deploy de produção).
2. Confira a caixa e faça o dump de segurança (§9.5):
   ```powershell
   python -c "from sistema.d4.conexao import conectar_caixa; c=conectar_caixa(); cur=c.cursor(); cur.execute('select count(*) n from erp.lancamento'); print(cur.fetchone())"
   ```
   O resultado deve ser 1877. Se a caixa não existir, registre no LOG e **siga** com o que não depende dela (T05). No relatório final, deixe claro que falta rodar `criar_caixa.ps1`.
3. Exporte a URL da caixa para os workers (eles rodam em worktrees) e rode o lote:
   ```powershell
   $env:D4_CAIXA_URL = ((Get-Content .env.d4) -replace '^D4_CAIXA_URL=','')
   $env:DISPATCH_HOST="antigravity"; & "C:\Users\Asa Branca\Github\agent-dispatch\dispatch-queue.cmd" run docs\planos_d4\batch_d4.json
   ```
4. Ao fim do lote:
   - `git show --stat` de cada commit;
   - tarefa escalada: leia `lastFeedback`, corrija a spec e faça `retry` **uma** vez;
   - se escalar de novo, faça você mesmo (`self`) ou registre no LOG e siga.
5. **Rodada de banco na caixa (§9.4)**, inclusive o teste de fogo.
6. `python -m sistema.d4.rodar_tudo`. Leia `docs/planos_d4/saida/RELATORIO_TECNICO.md` e confira os critérios do §8 você mesmo.
7. Regressão: `python -m pytest -q sistema/testes -k "d3 or d4" --deselect sistema/testes/test_web_dossie1_ux_pdf.py`, sem falha nova no D3.
8. Revisão ponytail do diff combinado (`agy-run -r -m gemini-4-hydrogen-medium`) e correção do que ela apontar.
9. Commit final no ramo e mensagem à usuária com:
   - o §8 marcado;
   - a lista de SQL para a produção (§9.4);
   - as pendências do LOG.

## 8. Critérios de aceite (o que Claude vai conferir)

- [ ] `RELATORIO_TECNICO.md` responde, com número e fonte, às perguntas 1–7, 10, 13–18 e 20 da Parte II.
- [ ] Tabela "premissa do enunciado × apurado" para cada linha da seção 4, com diferença em R$ e %.
- [ ] Simulação A e B para Rota Sul, Meia Ponte e conjunto, nos cenários (a) premissas do enunciado e (b) valores apurados.
- [ ] Faturamento em 12 meses e em 2026 por empresa e do conjunto, comparado com o teto de R$ 4,8 mi e com a carta (R$ 2,4 mi; R$ 250–330 mil/mês).
- [ ] Divergências entre carta e documentos, com evidência.
- [ ] Matriz de evidências com 12 documentos ou mais, sendo 4 ou mais por empresa, e todo arquivo citado existente em `../D4/`.
- [ ] Planilha abre no Excel, com fórmulas nas abas de simulação.
- [ ] Nada alterado fora do §4.1 (`git diff --stat master...d4-tecnico`).
- [ ] Testes `test_d4_*` passam; regressão do D3 sem falha nova.
- [ ] Teste de fogo passou: caixa recriada + só os arquivos SQL = mesmos números.
- [ ] `PROPOSTAS_BANCO.md` completo, com os SQL para a produção na ordem de execução.

## 9. Mudanças no banco: propor, aplicar na caixa, levar à produção

O Gemini constrói os cálculos e é quem melhor vê o que falta no banco. Na caixa ele aplica e testa. A produção só recebe os mesmos arquivos, pelas mãos da usuária.

### 9.1 Quando mudar o banco
- Falta tabela ou coluna para um **dado de entrada** do acervo (categoria do movimento bancário, CFOP do item, regime do cliente).
- Um **resultado precisa ficar na plataforma** para a emissão e a homologação pela RT (classificação do extrato, premissas apuradas, matriz de evidências).
- Um dado está errado ou faltando quando comparado ao documento original (correção de dado).

Não crie tabela para o que se recalcula a cada execução (somas, médias, simulação).

### 9.2 Como propor (qualquer worker)
1. Crie dois arquivos. O ID com a tarefa evita colisão entre workers em paralelo:
   - `docs/planos_d4/propostas_sql/PB-<tarefa>-<n>.md`: ficha com tipo (`esquema` ou `dado`), o que muda, por quê, quem usa e impacto no D1/D2/D3;
   - `docs/planos_d4/propostas_sql/PB-<tarefa>-<n>.sql`: o SQL.
2. Não edite `PROPOSTAS_BANCO.md` nem `sistema/pg/migrations/`: isso é do orquestrador (§9.4).
3. Regras do SQL:
   - Começa com `BEGIN;` e uma **trava** que para com "já aplicado, não rode de novo". Modelos: `sistema/pg/migrations/013_nfe_destino.sql` e `docs/revisao_d3_sql/26_homologa_textos.sql`.
   - **Só acrescenta:** `CREATE TABLE`, `ADD COLUMN` que aceita nulo, `CREATE VIEW` nova, `INSERT`.
   - **Proibido:**
     - `DROP`, `ALTER COLUMN`, `RENAME`;
     - mudar `CHECK` existente;
     - `UPDATE` ou `DELETE` em linhas de `empresa_id` 1, 4, 5 ou 6;
     - mudar views do D2/D3 (`auditoria.vw_pendencias_quarentena` só ganha bloco `UNION ALL` com `dossie = 'D4'`).
   - Objeto novo leva `d4` no nome ou filtra `empresa_id IN (2, 3)`.
   - Termina com conferência (`DO $$ … RAISE EXCEPTION …`) e `COMMIT;`.
   - Dado gravado pelo motor: `origem_registro = 'motor_d4'`, `status_validacao = 'pendente_revisao'`.
4. **O worker pode aplicar a própria proposta na caixa** (`psql` ou `conectar_caixa()`) para testar o código que depende dela.
5. O código que depende da proposta lê o objeto novo se ele existir. Se não existir, calcula pelo caminho antigo e marca `provisorio_ate: "PB-T03-1"`. Nunca trave.

### 9.3 Reprodutibilidade
Todo `sistema/d4/*` que lê um objeto novo deve funcionar numa caixa recém-criada **depois** de aplicados os arquivos do §9.4. É isso que o teste de fogo prova.

### 9.4 Rodada de banco e teste de fogo (orquestrador, depois do lote)
1. Leia as fichas de `propostas_sql/`, elimine duplicatas e registre cada uma em `PROPOSTAS_BANCO.md`.
2. Junte as de `esquema` numa **única** migração `sistema/pg/migrations/014_d4_<tema>.sql`, no padrão das 011–013. As de `dado` viram `docs/revisao_d4_sql/01_….sql`, `02_….sql`… na ordem de execução.
3. Revisão só leitura por outro modelo (`agy-run -r -m gemini-4-carbon-high`). Pergunta: "alguma linha deste SQL altera dado ou objeto usado pelo D1, D2 ou D3?". Marque cada proposta como `aprovada` ou `recusada`.
4. **Teste de fogo:**
   1. Grave a saída atual do `rodar_tudo` em `saida/antes_teste_fogo/`.
   2. Recrie a caixa a partir do dump de segurança (§9.5): `dropdb`, `createdb lab_d4_caixa`, `pg_restore`.
   3. Aplique a 014 e os `revisao_d4_sql` na ordem.
   4. Rode o `rodar_tudo` de novo e compare as saídas (JSON idênticos). Diferença = algum passo ficou fora de arquivo: corrija e repita.
5. Na mensagem final, entregue a lista para a produção, na ordem, com uma frase simples por arquivo: o que faz e o que conferir. A usuária roda no SQL Editor do Supabase.

### 9.5 Dump de segurança da caixa
No passo 2 do §7, **antes** do lote, rode `pg_dump -Fc -f %TEMP%\d4_caixa_inicial.dump lab_d4_caixa`. Os binários estão em `C:\Program Files\PostgreSQL\17\bin` e as credenciais locais em `.env.d4`. Esse dump recria a caixa limpa no teste de fogo sem depender da usuária.
