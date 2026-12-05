# Plano de Implantação — F4: Documentos Fiscais (4 NF-e de Entrada de Importação)

- **Estação:** F4 — Documentos fiscais: leitura comentada das NF-e de entrada de importação
- **Fase (`PLANO_D3_FISCAL.md` §5 & `00_REVISAO_CLAUDE.md` A6):** Fase 5 (**Deploy #5 junto com F2**; ver [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md))
- **Produto (`PLANO_D3_FISCAL.md` §1):** P5 — Leitura comentada da NF-e de entrada (importação)
- **Documento gerado:** Doc 04 (`d3_04_nfe_importacao` — *Leitura comentada da NF-e de entrada de importação*)
- **Fontes originais:** `D3/Aula_17_a_19_Setor_Fiscal.pdf` (slide 36), `D4/Goiania_PDFs_individuais/2026-02..08/Movimentacao/*_NFe-entrada-importacao.pdf`
- **Modo:** `ponytail: full` (YAGNI, mínimo viável que funciona, zero abstrações desnecessárias, tetos explícitos)

---

## Goal Description

Implantar a estação **F4 (`/fiscal/documentos`)** em versão enxuta, **limitada às 4 NF-e de entrada de importação** já existentes no banco (sem listagem geral de 551 documentos, filtros ou paginação), com foco na **NF-e de `13/02/2026` (`DARE187550`, vinculada à `DI 26/0001505-3`)** para alinhamento direto com a F5.

Na persona **ERP contábil autêntico**, exibe em **modo somente leitura** o cabeçalho, os itens e os tributos da NF-e selecionada em `erp.documento_fiscal` / `erp.documento_fiscal_item` / `erp.item_tributo` (com link direto para o PDF original do acervo) e permite gravar comentários técnicos campo a campo em `auditoria.anotacao` (`dossie = 'D3'`). Na persona **laboratório**, registra explicitamente o achado real já verificado no banco: os **6 itens da NF-e `DARE187550` não tiveram o CFOP extraído** (enquanto a soma dos itens bate com o VA da DI `R$ 263.929,27`), e a nota pertence ao estabelecimento 5 (**Meia Ponte Pneus**, dependente da decisão §6 #2).

---

## Decisões Ponytail (YAGNI & Tetos)

| Decisão | O que é reaproveitado / não criado | Marcação `ponytail:` (teto e caminho de upgrade) |
|---|---|---|
| **ZERO tabelas novas e ZERO DDL** | Reaproveita `erp.documento_fiscal`, `erp.documento_fiscal_item`, `erp.item_tributo` (leitura) e `auditoria.anotacao` (escrita restrita a `dossie = 'D3'`). | `ponytail: auditoria.anotacao não tem status_validacao próprio; a homologação formal do P5 acontece na seção narrativa do Doc 04 em erp.documento_secao.` |
| **Escopo restrito às 4 `NFe_entrada_importacao`** | Remove a listagem dos 551 documentos, barra de busca e paginação (não é produto do D3 e evita custo sem retorno). | `ponytail: query única WHERE tipo_documento = 'NFe_entrada_importacao' (4 linhas); se o D4 precisar de navegador completo das 551 notas, implementar na tela do D4.` |
| Chave composta em `alvo_chave` | Usa `alvo_tabela = 'documento_fiscal'` e `alvo_chave = '<df.chave>#<campo>'` sem alterar `auditoria.anotacao`. | `ponytail: split('#', 1) no repo_d3 identifica o campo comentado.` |

---

## User Review Required

> [!CAUTION]
> **Acervo pertence ao D4 (Meia Ponte Pneus — decisão §6 #2):** As 4 `NFe_entrada_importacao` do banco pertencem ao estabelecimento 5 (Meia Ponte). A F4 deve **apenas consultar** `erp.documento_fiscal`, `erp.documento_fiscal_item` e `erp.item_tributo` (zero `INSERT`/`UPDATE`/`DELETE`), e o texto do Doc 04 depende da decisão **§6 #2** sobre como a Meia Ponte é tratada no D3.

> [!WARNING]
> **CFOP não extraído no banco (`00_REVISAO_CLAUDE.md` B-F4 #2):** Nos 6 itens da NF-e `DARE187550` (`13/02/2026`), a coluna `cfop` está vazia no PostgreSQL (a soma dos itens fecha com o VA da DI `R$ 263.929,27`). A tela deve tratar essa lacuna de forma transparente: exibir o CFOP extraído após correção junto com a Fase 0 da F5 **ou** mostrar `"não extraído — ver PDF"` com o caminho/link do documento original (`G022_2026-02-13_DARE187550_03_NFe-entrada-importacao.pdf`), nunca inventando o valor na camada web.

---

## Open Questions

1. **Decisão §6 #2 de `PLANO_D3_FISCAL.md`:** Definir como o texto narrativo do Doc 04 enquadra a NF-e de `13/02/2026` (evidência concreta de importação do acervo ligada à Meia Ponte Pneus / `DI 26/0001505-3`).

---

## Proposed Changes

### 1. Banco de Dados (`011_d3_setor_fiscal.sql` — definido na Fase 1)

- **Zero DDL específica para F4** (apenas `'d3_04_nfe_importacao'` e `'d3_p5'` já incluídos na migração `011` de [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md)).

---

### 2. Repositório (`repo_d3.py`)

#### [MODIFY] [repo_d3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/repo_d3.py)
- `carregar_nfes_importacao(doc_id: int | None = None) -> dict[str, Any]`:
  - Lista exclusivamente `SELECT df.*, es.cnpj AS estab_cnpj, pe.nome_canonico AS emitente, pd.nome_canonico AS destinatario FROM erp.documento_fiscal df ... WHERE df.tipo_documento = 'NFe_entrada_importacao' ORDER BY df.data_emissao, df.id` (4 registros; seleciona por padrão a de `2026-02-13` se `doc_id` não informado).
  - Carrega os itens (`erp.documento_fiscal_item ORDER BY n_item, id`), tributos (`erp.item_tributo`, em 1 query agrupada por `item_id` sem N+1) e comentários (`auditoria.anotacao WHERE alvo_tabela = 'documento_fiscal' AND alvo_chave LIKE %s AND dossie = 'D3' ORDER BY id`).
  - Quando `item["cfop"]` for `NULL`/vazio, sinaliza `cfop_exibicao = "não extraído — ver PDF"` (com `doc_ref`).
- `salvar_anotacao_documento(doc_chave: str, campo: str, autor: str, conteudo: str)` e `excluir_anotacao_documento(anot_id: int)`: restritas a `dossie = 'D3'` e `alvo_tabela = 'documento_fiscal'`.

---

### 3. Rotas, Rótulos, Ajuda, Template UI e PDF

#### [MODIFY] [app.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/app.py), [base.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/base.html), [rotulos.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/rotulos.py), [ajuda.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/ajuda.py)
- `app.py`: `GET /fiscal/documentos` (`fiscal_documentos`, aceita apenas `?doc_id=`), `POST /fiscal/documentos/<int:doc_id>/anotacao/salvar`, `POST /fiscal/documentos/anotacao/<int:anot_id>/excluir`.
- `base.html`: incluir `'fiscal_documentos'` em `_editavel` e link `F4` no menu D3.
- `rotulos.py` / `ajuda.py`: `ESTACOES["fiscal_documentos"]` e chaves `AJUDA` (`f4.campo`, `f4.autor`, `f4.conteudo`).

#### [NEW] [fiscal_documentos.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/fiscal_documentos.html)
- `{{ m.guia('fiscal_documentos') }}`.
- **Bloco 1 — As 4 NF-e de Entrada de Importação do Acervo (seletor direto, sem busca/paginação):** cards/links das 4 notas (`02/2026` a `08/2026`) destacando a de `13/02/2026` (`DARE187550` / `DI 26/0001505-3`) e aviso sobre origem Meia Ponte / D4.
- **Bloco 2 — Ficha da NF-e + Comentários Campo a Campo (`auditoria.anotacao`):** cabeçalho, tabela dos itens (mostrando `"não extraído — ver PDF"` quando `cfop` estiver vazio, + referência ao PDF original) e tributos, seguida dos comentários em `<fieldset class="crud-fs" disabled>` + `m.crud_ctrl()`.

#### [MODIFY] [emissor_dossie3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/emissor_dossie3.py) & [d3_doc.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/pdf/d3_doc.html)
- Registrar `d3_04_nfe_importacao` em `DOCUMENTOS` exibindo a ficha da NF-e de `13/02/2026`, seus itens/tributos, comentários de `auditoria.anotacao` e seções narrativas.

---

### 4. SQL de Dados (fora da migração)

- Arquivo `plataforma/docs/revisao_d3_sql/05_f4_anotacoes_nfe.sql` (Deploy #5): anotações iniciais campo a campo da NF-e de `13/02/2026` em `auditoria.anotacao` (`dossie = 'D3'`) e seção narrativa de `d3_04_nfe_importacao` em `erp.documento_secao` (`status_validacao = 'pendente_revisao'`).

---

## Verification Plan

### Automated Tests
Executar a partir de `plataforma/` (100% **testes puros**, sem DB):
```powershell
python -m pytest sistema/testes/test_d3_f4_documentos.py -q
```
Cobertura obrigatória:
1. Renderização pura de `fiscal_documentos.html` (`data-modo="consulta"`, `<fieldset class="crud-fs" disabled>`, `.tip` em todo `<label>`, zero `data-help-missing`), exibindo `"não extraído — ver PDF"` quando `cfop` vier vazio na fixture.
2. Parse e gravação da chave composta `alvo_chave = "<df.chave>#<campo>"`.
3. `emissor_dossie3.html_documento("d3_04_nfe_importacao", para_web=True, dados=_fixture_dados_d3())` exibe itens, tributos e comentários.

### Manual Verification
1. Prévia na Vercel após Deploy #5: abrir `/fiscal/documentos`, alternar entre as 4 `NFe_entrada_importacao` e validar exibição de itens/tributos da nota de `13/02/2026` sem alterar `erp.documento_fiscal`.
2. Após rodar o SQL de dados, revisar os comentários campo a campo e homologar o **Doc 04** em `/emissao`.
