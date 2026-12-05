# Plano de Implantação — F7: Fechamento Fiscal do Período (Versão Mínima)

- **Estação:** F7 — Fechamento fiscal do período (versão mínima)
- **Fase (`PLANO_D3_FISCAL.md` §5 & `00_REVISAO_CLAUDE.md` A6/B-F7):** **Deploy #6 (última estação; primeira candidata ao corte do §5)** — ver [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md)
- **Produto (`PLANO_D3_FISCAL.md` §1):** P8 — Fechamento fiscal do período (roteiro de 7 passos; divergência com causa, impacto, responsável e prazo)
- **Documento gerado:** Doc 07 (`d3_07_fechamento` — *Fechamento fiscal do período: roteiro, conciliações e divergências*)
- **Fontes originais:** `D3/Aula_22_Fechamento_Fiscal.pdf` (slides 3–16 e roteiro de 7 passos p. 22)
- **Modo:** `ponytail: full` (YAGNI, mínimo viável que funciona, zero abstrações desnecessárias, tetos explícitos)

---

## Goal Description

Implantar a estação **F7 (`/fiscal/fechamento`)** em **versão mínima** no contexto **D3 · Fiscal** para registrar os **7 passos do fechamento fiscal** (`erp.fechamento_fiscal_etapa`) na competência definida pela usuária, exibindo os pilares de conciliação **realmente existentes para a empresa/competência selecionada** — sem motor genérico de 4 pilares.

Verificação real no banco (`00_REVISAO_CLAUDE.md` B-F7 #1): **não existe um mês com os 4 pilares para a mesma empresa**:
- **Rota Sul (`empresa_id = 1`):** não possui documentos fiscais no acervo e tem apenas 4 lançamentos contábeis (folha do D2 em `09/2026`).
- **Meia Ponte (`empresa_id = 3`):** possui NF-e/PGDAS-D/guias (`01–08/2026`), mas **zero lançamentos contábeis**.
- **"Rota Sul" do D4 (`empresa_id = 2`):** possui `1.873` lançamentos contábeis.

Por isso, a conciliação automática da F7 consulta **somente os pilares disponíveis** para o recorte escolhido (ex.: se for Meia Ponte, compara Faturamento × PGDAS-D × DAS e marca Contabilidade como `"sem dados"` — o que já constitui uma divergência documentada nos 7 passos), alimentando o **Doc 07 (`d3_07_fechamento`)**.

---

## Decisões Ponytail (YAGNI & Tetos)

| Decisão | O que é reaproveitado / não criado | Marcação `ponytail:` (teto e caminho de upgrade) |
|---|---|---|
| **Sem motor genérico de conciliação** | Não cria módulo genérico nem `conciliar_fechamento_dados()` para forçar 4 pilares inexistentes; `repo_d3` executa agregação direta apenas dos pilares presentes para o recorte escolhido, sinalizando explicitamente pilares sem dados. | `ponytail: conciliação simples em SQL por empresa/competência escolhida; quando todas as fontes estiverem no mesmo CNPJ (D4), incluir leitura contábil no mesmo quadro.` |
| Uma única tabela `erp.fechamento_fiscal_etapa` | Sem tabela de cabeçalho nem tabela filha de divergências: os 7 passos + divergência/causa/impacto/responsável/prazo moram em `erp.fechamento_fiscal_etapa`. | `ponytail: 1 divergência estruturada por passo em (empresa_id, competencia, passo); se houver múltiplas divergências independentes no mesmo passo, extrair tabela filha.` |

---

## User Review Required

> [!IMPORTANT]
> **Não alterar dados do D2 nem do D4:** Todas as consultas a `erp.documento_fiscal`, `erp.apuracao`, `erp.guia` e `erp.lancamento` são estritamente somente leitura.

> [!NOTE]
> **Primeira candidata ao corte (`00_REVISAO_CLAUDE.md` B-F7 #3):** F7 é a última estação na ordem de publicação; caso falte prazo até 14/12, pode entrar com os 7 passos preenchidos + resumo simples dos pilares encontrados.

---

## Open Questions (Bloqueia dados iniciais da F7 — §6 #3)

1. **Decisão §6 #3 de `PLANO_D3_FISCAL.md` (Competência do fechamento F7):**
   - `2026-09` (Rota Sul `empresa_id = 1`, continuidade com folha D2, sem documentos fiscais no acervo — divergência registrada nos passos); ou
   - Um mês de `2026-01..08` (Meia Ponte `empresa_id = 3`, com Faturamento × PGDAS-D × DAS no banco e Contabilidade marcada como `"sem dados"`).

---

## Proposed Changes

### 1. Banco de Dados (`011_d3_setor_fiscal.sql` — definido na Fase 1)

- DDL consolidada em [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md):
  ```sql
  CREATE TABLE IF NOT EXISTS erp.fechamento_fiscal_etapa (
      id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
      chave TEXT NOT NULL UNIQUE,
      empresa_id BIGINT NOT NULL REFERENCES erp.empresa(id),
      competencia TEXT NOT NULL,
      passo INTEGER NOT NULL CHECK (passo BETWEEN 1 AND 7),
      titulo TEXT NOT NULL,
      descricao_roteiro TEXT NOT NULL DEFAULT '',
      situacao TEXT NOT NULL DEFAULT 'pendente'
          CHECK (situacao IN ('pendente', 'em_andamento', 'concluida', 'com_divergencia')),
      divergencia_texto TEXT NOT NULL DEFAULT '',
      causa TEXT NOT NULL DEFAULT '',
      impacto TEXT NOT NULL DEFAULT '',
      responsavel TEXT,
      prazo_texto TEXT,
      evidencia_ref TEXT,
      origem_registro TEXT NOT NULL DEFAULT 'usuario'
          CHECK (origem_registro IN ('acervo_sigaa','importado_v1','importado_rascunho_v2','usuario','motor_calculo')),
      status_validacao TEXT NOT NULL DEFAULT 'pendente_revisao'
          CHECK (status_validacao IN ('pendente_revisao','alerta_inconsistencia','homologado_contadora')),
      referencia_v1_original TEXT,
      apontamento_auditoria TEXT,
      justificativa_contadora TEXT,
      criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
      atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
      UNIQUE (empresa_id, competencia, passo)
  );
  ```

---

### 2. Repositório (`repo_d3.py`)

#### [MODIFY] [repo_d3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/repo_d3.py)
- `carregar_fechamento_fiscal(competencia: str = "2026-09", escopo_acervo: str = "rota_sul") -> dict[str, Any]`:
  - Lê `erp.fechamento_fiscal_etapa WHERE empresa_id = 1 AND competencia = %s ORDER BY passo`.
  - Lê apenas os totais realmente disponíveis para a empresa/competência selecionada (Rota Sul `emp 1` ou Meia Ponte `emp 3`), retornando para cada pilar (`faturamento`, `pgdas`, `guias`, `contabil`) o valor em centavos **ou** `disponivel=False` (`"sem dados"` no banco) e diferença calculada somente entre pilares com dados.
- `salvar_etapa_fechamento(etapa_id: int, form, gov)`: atualiza `situacao`, `divergencia_texto`, `causa`, `impacto`, `responsavel`, `prazo_texto`, `evidencia_ref` + governança (**sem** tocar em `origem_registro`).

---

### 3. Rotas, Rótulos, Ajuda, Template UI e PDF

#### [MODIFY] [app.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/app.py), [base.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/base.html), [rotulos.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/rotulos.py), [ajuda.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/ajuda.py)
- `app.py`: `GET /fiscal/fechamento` (`fiscal_fechamento`), `POST /fiscal/fechamento/etapa/<int:etapa_id>/salvar`.
- `base.html`: adicionar `'fiscal_fechamento'` em `_editavel` e link `F7` no menu D3.
- `rotulos.py` / `ajuda.py`: grupo `"situacao_fechamento"`, `ESTACOES["fiscal_fechamento"]` e chaves `AJUDA` (`f7.*`).

#### [NEW] [fiscal_fechamento.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/fiscal_fechamento.html)
- `{{ m.guia('fiscal_fechamento') }}`.
- **Bloco 1 — Resumo dos Pilares Disponíveis (leitura):** exibe somente os pilares existentes para o recorte escolhido, marcando explicitamente `"sem dados"` nos pilares ausentes no banco (sem tentar fechar 4 pilares artificialmente).
- **Bloco 2 — Roteiro de 7 Passos (`erp.fechamento_fiscal_etapa`):** um `<details data-crud-bloco>` por passo (`1..7`) com `m.crud_ctrl()`, `<fieldset class="crud-fs" disabled>`, `m.badge(...)`, `m.tip(...)` em todo `<label>` e `m.acoes()`.

#### [MODIFY] [emissor_dossie3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/emissor_dossie3.py) & [d3_doc.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/pdf/d3_doc.html)
- Registrar `d3_07_fechamento` em `DOCUMENTOS` exibindo os pilares disponíveis (com nota explícita sobre ausência de dados nos demais), tabela dos 7 passos e seções narrativas.

---

### 4. SQL de Dados (fora da migração)

- Arquivo `plataforma/docs/revisao_d3_sql/08_f7_fechamento.sql` (Deploy #6): insere os 7 passos da Aula 22 (p. 22) em `erp.fechamento_fiscal_etapa` para a competência definida na §6 #3 (`status_validacao = 'pendente_revisao'`).

---

## Verification Plan

### Automated Tests
Executar a partir de `plataforma/` (100% **testes puros**, sem DB):
```powershell
python -m pytest sistema/testes/test_d3_f7_fechamento.py -q
```
Cobertura obrigatória:
1. Renderização pura de `fiscal_fechamento.html` (`data-modo="consulta"`, `<fieldset class="crud-fs" disabled>`, `.tip` em todo `<label>`, zero `data-help-missing`), confirmando exibição correta de `"sem dados"` quando um pilar não existe para a empresa/competência.
2. `emissor_dossie3.html_documento("d3_07_fechamento", para_web=True, dados=_fixture_dados_d3())` exibe os 7 passos e a situação real dos pilares.

### Manual Verification
1. Prévia na Vercel após Deploy #6: conferir comportamento com a competência definida em §6 #3.
2. Após rodar o SQL de dados, revisar os 7 passos (divergência, causa, impacto, responsável, prazo), homologar na tela e emitir **Doc 07**.
