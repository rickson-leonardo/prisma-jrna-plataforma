# Plano de Implantação — F2: Fluxo do Setor Fiscal e Obrigações

- **Estação:** F2 — Fluxo e obrigações do Simples Nacional (versão enxuta)
- **Fase (`PLANO_D3_FISCAL.md` §5 & `00_REVISAO_CLAUDE.md` A6):** Fase 5 (**Deploy #5 junto com F4**; ver [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md))
- **Produtos (`PLANO_D3_FISCAL.md` §1):** P1 (Fluxo do setor fiscal do Simples Nacional) e P2 (Tabela de obrigações)
- **Documento gerado:** Doc 01 (`d3_01_fluxo_obrigacoes` — *Fluxo do setor fiscal e tabela de obrigações do Simples Nacional*)
- **Fontes originais:** `D3/Aula_17_a_19_Setor_Fiscal.pdf` (slides 13–17, 24–27, 36), `D3/Aula_22_Fechamento_Fiscal.pdf` (estação 2)
- **Modo:** `ponytail: full` (YAGNI, mínimo viável que funciona, zero abstrações desnecessárias, tetos explícitos)

---

## Goal Description

Implantar a estação **F2 (`/fiscal/obrigacoes`)** em versão enxuta para manter o **inventário de obrigações do Simples Nacional** (`erp.obrigacao_fiscal`) e gerar o **fluxograma SVG vetorial do setor fiscal** (Aula 17, slide 25) reaproveitando `bpmn.py`, alimentando o **Doc 01 (`d3_01_fluxo_obrigacoes`)**.

As etapas do fluxograma correspondem aos **7 passos da Aula 17 (slide 25) fixos no código**, e cada obrigação cadastrada aponta para a etapa correspondente via `etapa_fluxo` (`1..7`). As duas situações de risco e as três dúvidas para validação coletiva vão para `erp.consulta_normativa` (`dossie = 'D3'`, P10), e não para `erp.obrigacao_fiscal`.

---

## Decisões Ponytail (YAGNI & Tetos)

| Decisão | O que é reaproveitado / não criado | Marcação `ponytail:` (teto e caminho de upgrade) |
|---|---|---|
| Reaproveitar `bpmn.py` preservando SVG idêntico do D1 | Adiciona apenas parâmetros opcionais (`raias`, `gateway_label`, `titulo_aria`) em `gerar_svg_bpmn()` mantendo defaults do D1 intactos. | `ponytail: bpmn.py continua com 3 raias verticais fixas (W=690); o teste compara byte a byte a string SVG gerada para o D1 antes/depois.` |
| Etapas do fluxo fixas (7 passos da Aula 17, slide 25) | Não cria tabela de etapas de fluxo nem colunas `classificacao_risco` ou `status_cumprimento`: `aplica_rota_sul` + `justificativa_aplicabilidade` já cobrem a aplicabilidade, e `etapa_fluxo (1..7)` vincula cada obrigação ao passo do diagrama. | `ponytail: 7 macroetapas fixas no código Python baseadas na Aula 17 slide 25; se o processo fiscal mudar de passos, tornar configurável em tabela.` |
| Riscos e dúvidas fora de `obrigacao_fiscal` | Não coloca situações de risco em `obrigacao_fiscal`; concentra em `erp.consulta_normativa` (`dossie = 'D3'`, Estação 5 / P10). | `ponytail: separação limpa entre inventário de obrigações (F2/P2) e sustentação de riscos/dúvidas (Estação 5/P10).` |

---

## User Review Required

> [!IMPORTANT]
> **Preservação integral do BPMN do D1 (`legalizacao.html` e Doc 05 do D1):** O teste automatizado deve provar que `gerar_svg_bpmn(etapas_d1)` sem os novos argumentos opcionais produz **exatamente a mesma string SVG** que antes da alteração.

> [!NOTE]
> **Cortes aplicados conforme `00_REVISAO_CLAUDE.md` B-F2:** Removidas as colunas `classificacao_risco` (valor `'alto_na'` sem significado) e `status_cumprimento` de `erp.obrigacao_fiscal`; etapas do fluxograma fixas nos 7 passos da Aula 17 (slide 25).

---

## Open Questions

1. Confirmar os 7 passos canônicos da Aula 17 (slide 25) mapeados às 3 raias fiscais (`operacao`, `fiscal`, `fisco`) para exibição no SVG da F2 e do Doc 01.

---

## Proposed Changes

### 1. Banco de Dados (`011_d3_setor_fiscal.sql` — definido na Fase 1)

- DDL consolidada em [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md):
  ```sql
  CREATE TABLE IF NOT EXISTS erp.obrigacao_fiscal (
      id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
      chave TEXT NOT NULL UNIQUE,
      empresa_id BIGINT NOT NULL REFERENCES erp.empresa(id),
      ordem INTEGER NOT NULL DEFAULT 1 CHECK (ordem >= 1),
      codigo TEXT NOT NULL,
      nome TEXT NOT NULL,
      orgao TEXT NOT NULL,
      esfera TEXT NOT NULL CHECK (esfera IN ('federal', 'estadual', 'municipal', 'aduaneira')),
      periodicidade TEXT NOT NULL CHECK (periodicidade IN ('por_operacao', 'mensal', 'anual', 'eventual')),
      prazo_texto TEXT NOT NULL DEFAULT '',
      condicao_obrigatoriedade TEXT NOT NULL DEFAULT '',
      aplica_rota_sul BOOLEAN NOT NULL DEFAULT true,
      justificativa_aplicabilidade TEXT NOT NULL DEFAULT '',
      raia_fluxo TEXT NOT NULL DEFAULT 'fiscal' CHECK (raia_fluxo IN ('operacao', 'fiscal', 'fisco')),
      etapa_fluxo INTEGER NOT NULL DEFAULT 1 CHECK (etapa_fluxo BETWEEN 1 AND 7),
      fonte_normativa TEXT NOT NULL DEFAULT '',
      link_oficial TEXT,
      data_consulta DATE,
      origem_registro TEXT NOT NULL DEFAULT 'usuario'
          CHECK (origem_registro IN ('acervo_sigaa','importado_v1','importado_rascunho_v2','usuario','motor_calculo')),
      status_validacao TEXT NOT NULL DEFAULT 'pendente_revisao'
          CHECK (status_validacao IN ('pendente_revisao','alerta_inconsistencia','homologado_contadora')),
      referencia_v1_original TEXT,
      apontamento_auditoria TEXT,
      justificativa_contadora TEXT,
      criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
      atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now()
  );
  ```

---

### 2. Gerador SVG Vetorial (`bpmn.py`) & Repositório (`repo_d3.py`)

#### [MODIFY] [bpmn.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/bpmn.py)
- Adicionar `RAIAS_FISCAL` e parâmetros opcionais em `gerar_svg_bpmn(etapas, *, raias=None, gateway_label="Risco RLE?", titulo_aria=None)`. Quando omitidos, o algoritmo e cada caractere emitido permanecem idênticos ao comportamento atual do D1.

#### [MODIFY] [repo_d3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/repo_d3.py)
- Definir `ETAPAS_FLUXO_FISCAL` com os 7 passos da Aula 17 (slide 25), cruzando com `erp.obrigacao_fiscal` via `etapa_fluxo` para exibir quantas obrigações pertencem a cada passo e gerar `bpmn_svg = gerar_svg_bpmn(ETAPAS_FLUXO_FISCAL, raias=RAIAS_FISCAL, gateway_label="ST / Imp.?")`.
- CRUD (`carregar_obrigacoes_fiscais`, `incluir_obrigacao_fiscal`, `salvar_obrigacao_fiscal`, `excluir_obrigacao_fiscal`) respeitando `origem_registro` imutável em `UPDATE`.

---

### 3. Rotas, Rótulos, Ajuda, Template UI e PDF

#### [MODIFY] [app.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/app.py), [base.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/base.html), [rotulos.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/rotulos.py), [ajuda.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/ajuda.py)
- `app.py`: `GET /fiscal/obrigacoes` (`fiscal_obrigacoes`), `POST /fiscal/obrigacoes/nova`, `POST /fiscal/obrigacoes/<int:ob_id>/salvar`, `POST /fiscal/obrigacoes/<int:ob_id>/excluir`.
- `base.html`: incluir `'fiscal_obrigacoes'` em `_editavel` e link `F2` no menu D3.
- `rotulos.py` / `ajuda.py`: grupos `"esfera_fiscal"`, `"periodicidade_fiscal"`, `"raia_fiscal"`, `ESTACOES["fiscal_obrigacoes"]` e chaves `AJUDA` (`f2.*`).

#### [NEW] [fiscal_obrigacoes.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/fiscal_obrigacoes.html)
- `{{ m.guia('fiscal_obrigacoes') }}`.
- **Bloco 1 — Fluxograma SVG do Setor Fiscal (P1):** `{{ bpmn_svg|safe }}` (7 passos da Aula 17, slide 25).
- **Bloco 2 — Tabela de Obrigações (P2):** `{{ m.filtros(...) }}` + `<details data-crud-bloco>` por obrigação com `m.crud_ctrl()`, `<fieldset class="crud-fs" disabled>`, `m.tip(...)` em cada `<label>` e `m.acoes()`.

#### [MODIFY] [emissor_dossie3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/emissor_dossie3.py) & [d3_doc.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/pdf/d3_doc.html)
- Registrar `d3_01_fluxo_obrigacoes` em `DOCUMENTOS`, embutir `Markup(bpmn_svg)` em `<section class="figura">`, tabela de obrigações (órgão, periodicidade, prazo, condição, aplica-se?, fonte, data) e seções narrativas.

---

### 4. SQL de Dados (fora da migração)

- Arquivo `plataforma/docs/revisao_d3_sql/04_f2_obrigacoes.sql` (Deploy #5): carga enxuta das obrigações essenciais do Simples Nacional + importação/autopeças (`PGDAS-D`, `DAS`, `DEFIS`, `NF-e`, `DARE`, `GNRE`, `DTE`) com `etapa_fluxo` (1..7), fonte, link oficial e `data_consulta` em `status_validacao = 'pendente_revisao'`.

---

## Verification Plan

### Automated Tests
Executar a partir de `plataforma/` (100% **testes puros**, sem DB):
```powershell
python -m pytest sistema/testes/test_d3_f2_obrigacoes.py -q
```
Cobertura obrigatória:
1. **Teste de igualdade exata do D1:** comparar string SVG de `bpmn.gerar_svg_bpmn(etapas_d1)` contra snapshot exato pré-alteração (0 bytes de diferença no D1).
2. `bpmn.gerar_svg_bpmn(ETAPAS_FLUXO_FISCAL, raias=RAIAS_FISCAL, gateway_label="ST / Imp.?")` gera `<svg` com os 7 passos e 3 raias.
3. Renderização pura de `fiscal_obrigacoes.html` (`data-modo="consulta"`, `<fieldset class="crud-fs" disabled>`, `.tip` em todo `<label>`, zero `data-help-missing`).
4. `emissor_dossie3.html_documento("d3_01_fluxo_obrigacoes", para_web=True, dados=_fixture_dados_d3())` inclui `<svg` e a tabela de obrigações.

### Manual Verification
1. Prévia na Vercel após Deploy #5: comparar visualmente `/legalizacao?dossie=D1` (intacto) e `/fiscal/obrigacoes`.
2. Após rodar o SQL de dados, conferir prazo, órgão, link e `data_consulta` de cada obrigação, homologar e emitir **Doc 01**.
