# Plano de Implantação — F3: Cadastro Fiscal de Produtos + Chamado do TI

- **Estação:** F3 — Cadastro fiscal de produtos + chamado do TI
- **Fase (`PLANO_D3_FISCAL.md` §5):** Fase 3 (**Deploy #2 junto com F1**; ver [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md))
- **Produto (`PLANO_D3_FISCAL.md` §1):** P4 — Ficha de produto e resposta ao "chamado do TI" (pneu `90/90-18 57P`, NCM `4011.40.00`, 4 operações; fixo × variável × em pesquisa)
- **Documento gerado:** Doc 03 (`d3_03_produtos_ti` — *Ficha do produto e resposta ao chamado do TI (4 operações)*)
- **Fontes originais:** `D3/Aula_17_a_19_Setor_Fiscal.pdf` (slides 29–35)
- **Modo:** `ponytail: full` (YAGNI, mínimo viável que funciona, zero abstrações desnecessárias, tetos explícitos)

---

## Goal Description

Implantar a estação **F3 (`/fiscal/produtos`)** no contexto **D3 · Fiscal** para completar o cadastro fiscal de `erp.produto` (10 itens já existentes — destacando o pneu `PN-9018`, hoje descrito no banco como `"Pneu moto 90/90-18 TL"`, acrescentando `"57P"` em `descricao_tecnica`) e registrar a matriz simplificada de **códigos fiscais por produto × operação** (`erp.regra_operacao`) respondendo ao **chamado do departamento de TI** (Aula 17, slides 29–35) nas 4 operações:
1. Importação direta;
2. Venda interna pela matriz (GO → GO);
3. Venda interestadual (GO → SC);
4. Transferência entre estabelecimentos (GO ↔ SC).

Na persona **ERP contábil autêntico**, a própria estrutura separa o que é **dado fixo** (`erp.produto`: NCM, CEST, GTIN, unidade, origem da mercadoria 0–8), o que **depende da operação** (`erp.regra_operacao`: CFOP, CSOSN, CST PIS/COFINS, CST IPI, `sujeito_st`, `cbenef` — sem duplicar alíquotas, que moram só em `erp.parametro_legal`) e o que está **em pesquisa** (`status_validacao = 'pendente_revisao'` + `observacao_ti`). Na persona **laboratório**, o CEST divergente da câmara de ar (`16.008.00` no banco × `16.006.00` na v1) é marcado como `'alerta_inconsistencia'` até conferência oficial no Convênio ICMS 142/2018.

---

## Decisões Ponytail (YAGNI & Tetos)

| Decisão | O que é reaproveitado / não criado | Marcação `ponytail:` (teto e caminho de upgrade) |
|---|---|---|
| `erp.regra_operacao` guarda **apenas códigos**, sem alíquotas | Remove `aliq_*_micro` e `mva_micro` de `regra_operacao`: alíquotas moram exclusivamente em `erp.parametro_legal` (fonte única da verdade). | `ponytail: regra_operacao liga produto × operação aos códigos (CFOP/CSOSN/CST/cBenef/sujeito_st); percentuais vêm sempre de erp.parametro_legal.` |
| Sem `campos_json`, sem `classificacao_resumo` e sem `cst_icms` | A separação "fixo × depende da operação" já é a própria estrutura (`erp.produto` vs `erp.regra_operacao`); "em pesquisa" é `status_validacao = 'pendente_revisao'` + `observacao_ti`. Como a Rota Sul é do Simples (CRT 1), usa apenas `csosn` (sem `cst_icms`). | `ponytail: modelo exclusivo para Simples Nacional (CSOSN); se a empresa migrar para Lucro Presumido/Real no D4, adicionar coluna cst_icms nullable.` |
| Padrão de quarentena `'acervo_referencia'` nos 10 produtos antigos | Mantém os 10 itens existentes em `acervo_referencia` e coloca em quarentena (`pendente_revisao`) apenas `PN-9018` (e `CA-18` se a usuária incluir na ficha). | `ponytail: evita poluir o placar de quarentena com produtos fora do chamado do TI; para auditar todo o catálogo no D4, alterar status dos demais itens.` |

---

## User Review Required

> [!IMPORTANT]
> **Alíquotas fora de `erp.regra_operacao`:** Conforme revisão, `erp.regra_operacao` **não** duplica alíquotas (`II`, `IPI`, `PIS`, `COFINS`, `ICMS`, `MVA`), que permanecem centralizadas em `erp.parametro_legal` (F5/F6). A F3 cuida exclusivamente dos atributos do produto e dos códigos de enquadramento da operação.

> [!WARNING]
> **Divergência de CEST da câmara de ar (`16.008.00` no banco × `16.006.00` na v1):** Manter em `'alerta_inconsistencia'` até validação pela contadora no Convênio ICMS 142/2018 (Anexo XVI). Nenhum código fiscal/NCM/CEST é tratado como gabarito fixo sem fonte oficial e data de consulta.

---

## Open Questions

1. **Decisão §6 #4 de `PLANO_D3_FISCAL.md`:** Manter a ficha principal no pneu `PN-9018` (NCM `4011.40.00`, Aula 17 slide 30) e colocar também a câmara `CA-18` como segundo produto opcional para registrar a conferência do CEST?

---

## Proposed Changes

### 1. Banco de Dados (`011_d3_setor_fiscal.sql` — definido na Fase 1)

- DDL consolidada em [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md):
  - Colunas novas em `erp.produto`: `descricao_tecnica`, `unidade`, `gtin`, `origem_mercadoria CHECK IN ('0'..'8')`, `fonte_normativa`, `vigente_de`, `responsavel_cadastro`, `aprovador_cadastro` + 5 colunas de quarentena (`status_validacao DEFAULT 'acervo_referencia'`) + timestamps + trigger `trg_erp_produto_upd`.
  - Tabela `erp.regra_operacao`:
    ```sql
    CREATE TABLE IF NOT EXISTS erp.regra_operacao (
        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        chave TEXT NOT NULL UNIQUE,
        empresa_id BIGINT NOT NULL REFERENCES erp.empresa(id),
        produto_id BIGINT NOT NULL REFERENCES erp.produto(id) ON DELETE CASCADE,
        ordem INTEGER NOT NULL DEFAULT 1 CHECK (ordem >= 1),
        codigo_operacao TEXT NOT NULL,
        nome_operacao TEXT NOT NULL,
        uf_origem TEXT NOT NULL DEFAULT 'GO',
        uf_destino TEXT NOT NULL DEFAULT 'GO',
        cfop TEXT NOT NULL,
        csosn TEXT,
        cst_pis_cofins TEXT,
        cst_ipi TEXT,
        sujeito_st BOOLEAN NOT NULL DEFAULT false,
        cbenef TEXT,
        observacao_ti TEXT NOT NULL DEFAULT '',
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
        atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
        UNIQUE (empresa_id, produto_id, codigo_operacao)
    );
    ```
  - Blocos `'fiscal_produtos'` (`WHERE status_validacao <> 'acervo_referencia'`) e `'fiscal_regras_operacao'` (`WHERE ds.codigo = 'D3'`) em `auditoria.vw_pendencias_quarentena`.

---

### 2. Repositório (`repo_d3.py`)

#### [MODIFY] [repo_d3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/repo_d3.py)
- `carregar_produtos_fiscal() -> dict[str, Any]`: lê `erp.produto ORDER BY id` e `erp.regra_operacao WHERE empresa_id = %s ORDER BY produto_id, ordem, id`.
- `salvar_produto_fiscal(produto_id: int, form, gov)`: atualiza `descricao_tecnica`, `ncm`, `cest`, `unidade`, `gtin`, `origem_mercadoria`, `fonte_normativa`, `vigente_de`, `responsavel_cadastro`, `aprovador_cadastro` + governança (**sem** alterar `origem_registro`).
- `salvar_regra_operacao(regra_id: int | None, form, gov)` e `excluir_regra_operacao(regra_id: int)`: grava apenas códigos (`cfop`, `csosn`, `cst_pis_cofins`, `cst_ipi`, `sujeito_st`, `cbenef`, `observacao_ti`, fonte/link/data + quarentena).

---

### 3. Rotas, Rótulos, Ajuda, Template UI e PDF

#### [MODIFY] [app.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/app.py), [base.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/base.html), [rotulos.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/rotulos.py), [ajuda.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/ajuda.py)
- `app.py`: `GET /fiscal/produtos` (`fiscal_produtos`), `POST /fiscal/produtos/<int:produto_id>/salvar`, `POST /fiscal/produtos/regra/nova`, `POST /fiscal/produtos/regra/<int:regra_id>/salvar`, `POST /fiscal/produtos/regra/<int:regra_id>/excluir`.
- `base.html`: adicionar `'fiscal_produtos'` em `_editavel` e link `F3` no menu D3.
- `rotulos.py`: grupo `"origem_mercadoria"` (`0..8`), mapeamento `MODULO_ESTACAO` para `fiscal_produtos`.
- `ajuda.py`: `ESTACOES["fiscal_produtos"]` e chaves `AJUDA` (`f3.descricao_tecnica`, `f3.ncm`, `f3.cest`, `f3.unidade`, `f3.gtin`, `f3.origem_mercadoria`, `f3.vigente_de`, `f3.responsavel`, `f3.aprovador`, `f3.operacao`, `f3.uf_origem`, `f3.uf_destino`, `f3.cfop`, `f3.csosn`, `f3.cst_pis_cofins`, `f3.cst_ipi`, `f3.sujeito_st`, `f3.cbenef`, `f3.observacao_ti`, `f3.fonte`, `f3.link`, `f3.data_consulta`).

#### [NEW] [fiscal_produtos.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/fiscal_produtos.html)
- `{{ m.guia('fiscal_produtos') }}` + `{{ m.filtros(...) }}`.
- **Bloco 1 — Dados fixos do produto (`erp.produto`):** fichas de `PN-9018` (exibindo `descricao = "Pneu moto 90/90-18 TL"` + `descricao_tecnica = "57P..."`) e demais itens, com `m.crud_ctrl()`, `<fieldset class="crud-fs" disabled>`, `m.governanca(p)` e `m.acoes()`.
- **Bloco 2 — Chamado do TI: 4 operações (`erp.regra_operacao`):** cartões para Importação Direta, Venda Interna GO, Venda Interestadual GO→SC e Transferência GO↔SC, evidenciando o que é fixo (bloco 1), o que varia por operação (bloco 2) e o que está em pesquisa (`pendente_revisao` + `observacao_ti`).

#### [MODIFY] [emissor_dossie3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/emissor_dossie3.py) & [d3_doc.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/pdf/d3_doc.html)
- Registrar `d3_03_produtos_ti` em `DOCUMENTOS` e renderizar ficha fixa do produto, quadro das 4 operações (códigos + observação ao TI + fonte/data), nota do CEST divergente da câmara e seções narrativas.

---

### 4. SQL de Dados (fora da migração)

- Arquivo `plataforma/docs/revisao_d3_sql/03_f3_produtos_chamado_ti.sql` (Deploy #2): atualiza `PN-9018` para `'pendente_revisao'` (com `descricao_tecnica` `"90/90-18 57P"`), marca opcionalmente a câmara `CA-18` com `'alerta_inconsistencia'` no CEST (`16.008.00` × `16.006.00`), e insere as 4 operações em `erp.regra_operacao` com `status_validacao = 'pendente_revisao'` e fonte oficial.

---

## Verification Plan

### Automated Tests
Executar a partir de `plataforma/` (100% **testes puros**, sem DB):
```powershell
python -m pytest sistema/testes/test_d3_f3_produtos.py -q
```
Cobertura obrigatória:
1. Renderização pura de `fiscal_produtos.html` (`data-modo="consulta"`, `<fieldset class="crud-fs" disabled>`, `.tip` em todo `<label>`, zero `data-help-missing`, ausência de campos `cst_icms` ou alíquotas duplicadas).
2. Validação de `origem_mercadoria` (`0..8`) em `repo_d3`.
3. `emissor_dossie3.html_documento("d3_03_produtos_ti", para_web=True, dados=_fixture_dados_d3())` exibe dados fixos do produto, as 4 operações e itens em pesquisa.

### Manual Verification
1. Prévia na Vercel após Deploy #2: conferir separação clara entre dados fixos (`erp.produto`) e variáveis por operação (`erp.regra_operacao`).
2. Após rodar o SQL de dados, conferir cada operação e o CEST do Convênio ICMS 142/2018, preencher `justificativa_contadora` e homologar.
3. Conferir o **Doc 03 (`d3_03_produtos_ti`)** em `/emissao`.
