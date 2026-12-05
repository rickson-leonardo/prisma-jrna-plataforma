# Plano de Implantação — F1: Parametrização Fiscal da Empresa

- **Estação:** F1 — Parametrização fiscal da empresa (Rota Sul: matriz GO e filial SC)
- **Fase (`PLANO_D3_FISCAL.md` §5):** Fase 3 (**Deploy #2 junto com F3**; ver [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md))
- **Produto (`PLANO_D3_FISCAL.md` §1):** P3 — Checklist / parametrização fiscal da empresa
- **Documento gerado:** Doc 02 (`d3_02_parametrizacao` — *Parametrização fiscal da empresa (checklist)*)
- **Fontes originais:** `D3/Aula_17_a_19_Setor_Fiscal.pdf` (slide 20), `D3/Aula_22_Fechamento_Fiscal.pdf` (slide 13)
- **Modo:** `ponytail: full` (YAGNI, mínimo viável que funciona, zero abstrações desnecessárias, tetos explícitos)

---

## Goal Description

Implantar a estação **F1 (`/fiscal/parametrizacao`)** no contexto **D3 · Fiscal** para operar o cadastro fiscal e o checklist de parametrização dos estabelecimentos da **Rota Sul** (`emp:rota_sul_d2`, `empresa_id = 1`: matriz Goiânia/GO `11.222.333/0001-81` e filial Itajaí/SC `/0002-62`), alimentando o **Doc 02 (`d3_02_parametrizacao`)**.

Os estabelecimentos em `erp.estabelecimento` já estão **homologados no D2**. Para evitar reabrir a quarentena do D2 (pois qualquer `UPDATE` grava `status_validacao` e dispara `trg_erp_estabelecimento_upd`), os atributos fiscais e o checklist (Aula 22, slide 13) são armazenados em uma tabela satélite dedicada **1:1 (`erp.estabelecimento_fiscal`)**, com sua própria quarentena.

Na persona **ERP contábil autêntico**, exibe os dados base de `erp.estabelecimento` e `erp.enquadramento_historico` (ambos **somente leitura**) e edita apenas `erp.estabelecimento_fiscal` (`inscricao_estadual`, `inscricao_municipal`, `crt`, `regime_tributario`, `cnae_fiscal`, `vigente_de`, `responsavel_alteracao`, `aprovador_alteracao`, `checklist_fiscal_json`). Na persona **laboratório**, nunca fabrica IE ou IM inexistentes no caso (mantém vazio com item `"pendente — não informado pelo cliente"` no checklist) e exibe em leitura a divergência entre as duas "Rota Sul" (`empresa_id = 1` vs `empresa_id = 2` Joinville `12.345.678/0001-90`).

---

## Decisões Ponytail (YAGNI & Tetos)

| Decisão | O que é reaproveitado / não criado | Marcação `ponytail:` (teto e caminho de upgrade) |
|---|---|---|
| Tabela 1:1 `erp.estabelecimento_fiscal` (em vez de alterar `erp.estabelecimento`) | Não altera `erp.estabelecimento`, protegendo 100% a quarentena já homologada do D2 sem mexer no código do D2. | `ponytail: 1 registro por estabelecimento_id (UNIQUE); se exigir histórico temporal de alterações de CRT/regime por vigência, trocar UNIQUE(estabelecimento_id) por UNIQUE(estabelecimento_id, vigente_de).` |
| Checklist da Aula 22 em `JSONB` | Não cria tabela `erp.checklist_fiscal_item`; armazena `checklist_fiscal_json JSONB` dentro de `erp.estabelecimento_fiscal`. | `ponytail: checklist salvo em bloco JSONB por estabelecimento; se exigir homologação individual item a item, normalizar em tabela filha.` |
| `erp.enquadramento_historico` e empresas 1×2 somente leitura | Reaproveita o enquadramento EPP (`01/01/2026`, já homologado no D2) e a divergência das duas "Rota Sul" em leitura. | `ponytail: RBT12 (R$ 2.878.147,98) hoje existe apenas no texto da justificativa do enquadramento; na F6 entra como dado estruturado com fonte, sem alterar o registro do D2.` |

---

## User Review Required

> [!CAUTION]
> **Proibido alterar ou gravar em `erp.estabelecimento`:** Os dois estabelecimentos da Rota Sul estão homologados no D2. Toda escrita da F1 ocorre exclusivamente em `erp.estabelecimento_fiscal`.

> [!IMPORTANT]
> **Nunca fabricar IE nem IM:** Caso o acervo e as respostas ao cliente não informem a Inscrição Estadual (IE) ou Inscrição Municipal (IM) da matriz GO / filial SC, o campo permanece `NULL`/vazio no banco e o respectivo item do checklist fica marcado como `"pendente — não informado pelo cliente"`.

> [!WARNING]
> **Duas "Rota Sul" no cadastro (`empresa_id = 1` vs `empresa_id = 2`):** Exibir a divergência de CNPJs (Goiânia `11.222.333/0001-81` vs Joinville `12.345.678/0001-90` / NF-e 1.243) apenas como achado em leitura; nunca corrigir nem fundir os cadastros.

---

## Open Questions

1. **Checklist da Aula 22 (slide 13):** Confirmar a lista inicial de itens do checklist por estabelecimento (CRT/regime, CNAE fiscal, IE/IM informadas pelo cliente, certificado digital, credenciamento DTE/NF-e) em bloco único `checklist_fiscal_json` por estabelecimento.

---

## Proposed Changes

### 1. Banco de Dados (`011_d3_setor_fiscal.sql` — definido na Fase 1)

- DDL já consolidada em [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md):
  ```sql
  CREATE TABLE IF NOT EXISTS erp.estabelecimento_fiscal (
      id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
      chave TEXT NOT NULL UNIQUE,
      estabelecimento_id BIGINT NOT NULL UNIQUE REFERENCES erp.estabelecimento(id) ON DELETE CASCADE,
      inscricao_estadual TEXT,
      inscricao_municipal TEXT,
      crt TEXT CHECK (crt IS NULL OR crt IN ('1', '2', '3', '4')),
      regime_tributario TEXT,
      cnae_fiscal TEXT,
      vigente_de DATE,
      responsavel_alteracao TEXT,
      aprovador_alteracao TEXT,
      checklist_fiscal_json JSONB NOT NULL DEFAULT '[]'::jsonb,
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
  CREATE INDEX IF NOT EXISTS idx_erp_estab_fiscal_estab ON erp.estabelecimento_fiscal(estabelecimento_id);
  ```
  - Trigger `trg_erp_estabelecimento_fiscal_upd` e bloco `'fiscal_parametrizacao'` em `auditoria.vw_pendencias_quarentena` (`WHERE ds.codigo = 'D3'`).

---

### 2. Repositório (`repo_d3.py`)

#### [MODIFY] [repo_d3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/repo_d3.py)
- `carregar_parametrizacao_fiscal() -> dict[str, Any]`:
  - Lê `erp.estabelecimento es LEFT JOIN erp.estabelecimento_fiscal ef ON ef.estabelecimento_id = es.id WHERE es.empresa_id = %s ORDER BY es.tipo, es.id` (com `empresa_id = 1`).
  - Lê `erp.enquadramento_historico` (`empresa_id = 1`, `ORDER BY vigente_de DESC LIMIT 1`) em leitura (incluindo nota sobre RBT12 constar apenas em texto na justificativa).
  - Lê `erp.estabelecimento` da empresa 2 (`emp:rota_sul_d4`) como `divergencia_rota_sul` somente leitura.
- `salvar_estabelecimento_fiscal(estab_id: int, form: Mapping[str, str], gov: dict[str, Any]) -> None`:
  - Valida que `estab_id` pertence à `empresa_id = 1`.
  - Faz `INSERT ... ON CONFLICT (estabelecimento_id) DO UPDATE` exclusivamente em `erp.estabelecimento_fiscal` (**sem** tocar em `erp.estabelecimento`, e **sem** sobrescrever `origem_registro` no `DO UPDATE`).
  - Aceita `inscricao_estadual` e `inscricao_municipal` vazias (`NULL`), nunca fabricando valores.

---

### 3. Rotas, Rótulos e Ajuda

#### [MODIFY] [app.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/app.py), [base.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/base.html), [rotulos.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/rotulos.py), [ajuda.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/ajuda.py)
- `app.py`: `GET /fiscal/parametrizacao` (`fiscal_parametrizacao`), `POST /fiscal/parametrizacao/<int:estab_id>/salvar`.
- `base.html`: adicionar `'fiscal_parametrizacao'` em `_editavel` e link `F1` no menu D3.
- `rotulos.py`: adicionar grupo `"crt"` (`1..4`), `"fiscal_parametrizacao": "fiscal_parametrizacao"` em `MODULO_ESTACAO`.
- `ajuda.py`: `ESTACOES["fiscal_parametrizacao"]` e chaves `AJUDA` (`f1.ie`, `f1.im`, `f1.crt`, `f1.regime`, `f1.cnae_fiscal`, `f1.vigente_de`, `f1.responsavel`, `f1.aprovador`, `f1.checklist`).

---

### 4. Template UI & Emissão PDF

#### [NEW] [fiscal_parametrizacao.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/fiscal_parametrizacao.html)
- `{{ m.guia('fiscal_parametrizacao') }}`.
- **Bloco 1 — Enquadramento D2 + Alerta das duas "Rota Sul" (somente leitura):** EPP desde 01/01/2026 e quadro comparativo `empresa_id = 1` vs `empresa_id = 2`.
- **Bloco 2 — Fichas Fiscais por Estabelecimento (`erp.estabelecimento_fiscal`):** um `<details data-crud-bloco>` para Matriz GO e outro para Filial SC, com CNPJ/endereço em leitura, campos fiscais editáveis (`IE`/`IM` com placeholder explícito de "deixar em branco se não informado"), subtabela do checklist da Aula 22 (slide 13), `m.crud_ctrl()`, `<fieldset class="crud-fs" disabled>`, `m.tip(...)` em cada `<label>` e `m.acoes()`.

#### [MODIFY] [emissor_dossie3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/emissor_dossie3.py) & [d3_doc.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/pdf/d3_doc.html)
- Registrar `d3_02_parametrizacao` em `DOCUMENTOS` (usando `estabelecimentos_fiscais` na contagem de quarentena).
- Renderizar no Doc 02: quadro fiscal da Matriz GO e Filial SC (mostrando *"Não informado pelo cliente"* quando `IE`/`IM` estiverem vazias), checklist da Aula 22, nota de achado cadastral (`empresa_id = 1` vs `2`) e seções narrativas.

---

### 5. SQL de Dados (fora da migração)

- Arquivo `plataforma/docs/revisao_d3_sql/02_f1_parametrizacao.sql` (Deploy #2): cria os 2 registros iniciais em `erp.estabelecimento_fiscal` (com `inscricao_estadual = NULL`, `inscricao_municipal = NULL`, CRT e checklist inicial com itens pendentes onde falta insumo) em `status_validacao = 'pendente_revisao'`.

---

## Verification Plan

### Automated Tests
Executar a partir de `plataforma/` (100% **testes puros**, sem DB):
```powershell
python -m pytest sistema/testes/test_d3_f1_parametrizacao.py -q
python -m pytest sistema/testes/test_d2_revisao.py -q
```
Cobertura obrigatória:
1. Renderização pura de `fiscal_parametrizacao.html` valida `data-modo="consulta"`, `<fieldset class="crud-fs" disabled>`, `.tip` em todo `<label>`, zero `data-help-missing`, e ausência de campos de edição de CNPJ/`erp.estabelecimento`.
2. Serialização do `checklist_fiscal_json` aceita IE/IM vazias (`None`) sem erro e rejeita CRT fora de `'1'..'4'`.
3. `emissor_dossie3.html_documento("d3_02_parametrizacao", para_web=True, dados=_fixture_dados_d3())` gera HTML válido com badge de governança.

### Manual Verification
1. Prévia na Vercel: conferir que `/cadastro?dossie=D2` mantém os estabelecimentos da Rota Sul 100% homologados após qualquer edição em `/fiscal/parametrizacao`.
2. Após execução de `02_f1_parametrizacao.sql`, conferir o checklist na tela, preencher `justificativa_contadora` e homologar.
3. Conferir o **Doc 02 (`d3_02_parametrizacao`)** em `/emissao`.
