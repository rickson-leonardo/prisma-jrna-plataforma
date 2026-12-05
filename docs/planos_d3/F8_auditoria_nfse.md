# Plano de Implantação — F8: Auditoria de NFS-e (Horizonte)

- **Estação:** F8 — Auditoria de NFS-e (Horizonte Projetos × Ente Federal)
- **Fase (`PLANO_D3_FISCAL.md` §5):** Fase 2 (**Deploy #1 junto com Fase 1**; ver [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md))
- **Produto (`PLANO_D3_FISCAL.md` §1):** P9 — Auditoria da NFS-e da Horizonte (papel de trabalho de 6 linhas, conclusão `validado` / `validado com ressalva` / `não validado`, valor líquido correto, 3 inconsistências e análise de riscos do item 8)
- **Documento gerado:** Doc 08 (`d3_08_auditoria_nfse` — *Auditoria da NFS-e (Horizonte): papel de trabalho e conclusão*) + aba `Auditoria_NFSe` no `.xlsx`
- **Fontes originais:** `D3/01_NFSe_Ficticia_Auditoria_Ente_Federal.pdf`, `D3/02_Enunciado_Auditoria_NFSe_Ente_Federal.pdf`
- **Modo:** `ponytail: full` (YAGNI, mínimo viável que funciona, zero abstrações desnecessárias, tetos explícitos)

---

## Goal Description

Implantar a estação **F8 (`/fiscal/nfse`)** no primeiro deploy funcional do D3, aproveitando os insumos já extraídos no banco (`erp.vw_auditoria_retencoes_d3` sobre a DANFSe nº `2026/000184`, `nrm:df:d3:nfse_2026_000184`: valor bruto **R$ 9.520,00**, prestador **Horizonte Projetos e Consultoria Ltda** — `empresa_id = 4`, tomador **Conselho Federal de Desenvolvimento Técnico** — `empresa_id = 5`, código informado **07.02.01**, local **Brasília/DF**, IRRF **1,5%**, total retido **R$ 1.061,48**, líquido informado **R$ 8.458,52**).

Na persona **ERP contábil autêntico**, `motor_fiscal.auditar_retencoes()` confronta os dados informados na NFS-e com os **parâmetros legais cadastrados em `erp.parametro_legal` (`empresa_id = NULL`)** e as **premissas normativas registradas em `erp.consulta_normativa` (`dossie = 'D3'`)**, gerando o papel de trabalho de **6 linhas** exatamente como o enunciado pede (*Código do serviço, Município do ISS, IRRF, CSLL/PIS/Cofins, ISSQN, Total/líquido*, com colunas *Informado / Correto / Fundamento / Providência*) e os achados incluindo riscos fiscal, financeiro e contábil e a providência antes do pagamento (item 8 do roteiro do enunciado).

Na persona **laboratório da disciplina**, nenhum parâmetro legal ou resposta normativa é hardcoded em rota, motor ou teste: tudo entra como registro em `erp.parametro_legal` (`empresa_id = NULL`) ou `erp.consulta_normativa` (`dossie = 'D3'`) com norma, link oficial e data de consulta para conferência e homologação pela contadora.

---

## Decisões Ponytail (YAGNI & Tetos)

| Decisão | O que é reaproveitado / não criado | Marcação `ponytail:` (teto e caminho de upgrade) |
|---|---|---|
| **ZERO alterações no D2** (`empresa_id = 4` e `empresa_id = NULL`) | Grava PTs e achados da NFS-e em `erp.auditoria_folha` com `empresa_id = 4` (Horizonte, empresa auditada) e parâmetros da IN RFB 1.234/2012 em `erp.parametro_legal` com `empresa_id = NULL`. O D2 só lê `empresa_id = 1` e `empresa_id IS NOT NULL` na view, portanto **não muda uma linha do D2**. | `ponytail: erp.auditoria_folha com empresa_id = 4 isola D3 de D2 sem mexer em repo_d2.py/emissor_dossie2.py; se houver múltiplas NFS-e auditadas de empresas diversas, usar tipo_registro + filtro por documento_fiscal_id.` |
| **Sem categoria `iss` em `erp.parametro_legal`** | Não cria parâmetros municipais de ISS na tabela de alíquotas: o líquido da retenção na fonte não depende da alíquota do ISS de Goiânia, pois o tomador simplesmente não retém. Entra como premissa em `erp.consulta_normativa` (`dossie = 'D3'`). | `ponytail: incidência no domicílio do prestador sem retenção pelo ente tomador registrada como premissa normativa; cálculo de ISS próprio da Horizonte fica fora do escopo desta auditoria.` |
| **Papel de trabalho em 6 linhas fiéis ao enunciado** | Mantém `CSLL / PIS / Cofins` agrupados em uma linha conforme `02_Enunciado_Auditoria_NFSe_Ente_Federal.pdf`, sem criar 3 linhas extras artificiais. | `ponytail: 6 linhas fixas no papel de trabalho (Código, Município, IRRF, CSLL/PIS/Cofins, ISSQN, Total/Líquido); desdobramento tributo a tributo aparece no detalhamento da planilha/memória.` |

---

## User Review Required

> [!IMPORTANT]
> **Zero mudanças no código do D2:** Diferente da versão inicial deste plano, `repo_d2.py`, `emissor_dossie2.py` e o bloco `auditoria_trabalhista` de `auditoria.vw_pendencias_quarentena` **não serão tocados**. Todo o isolamento ocorre via `empresa_id = 4` em `erp.auditoria_folha` e `empresa_id = NULL` em `erp.parametro_legal` (DDL consolidada em [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md)).

> [!WARNING]
> **Parâmetros e respostas jurídicas são hipóteses até homologação:** Valores como código `6190` / IRRF `4,80%` (IN RFB nº 1.234/2012, Anexo I), item `07.03` (LC nº 116/2003) e município competente **não** entram hardcoded no código Python ou nos asserts como gabarito. Entram via `erp.parametro_legal` (`empresa_id = NULL`) e `erp.consulta_normativa` (`dossie = 'D3'`), com norma, link oficial e `data_consulta` validados pela contadora.

---

## Open Questions

1. Confirmar com a contadora as premissas iniciais carregadas no SQL de dados da F8 antes da homologação: enquadramento da prestação como serviço técnico intelectual sem obra (LC 116/2003), competência tributária pelo domicílio do prestador (LC 116/2003, art. 3º *caput*) e incidência das alíquotas da IN RFB nº 1.234/2012 sobre pagamento efetuado por autarquia federal.

---

## Proposed Changes

### 1. Banco de Dados (`011_d3_setor_fiscal.sql`)

- Toda a DDL já está consolidada em [01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md):
  - `auditoria_folha_tipo_registro_check` inclui `'papel_trabalho_nfse'` e `'achado_nfse'`.
  - `parametro_legal_categoria_check` inclui `'retencao_federal_in1234'` (sem `'iss'`).
  - `auditoria.vw_pendencias_quarentena` ganha o bloco novo `'fiscal_auditoria_nfse'` (`'D3'::text AS dossie` literal, **sem join com `erp.dossie`**; `WHERE af.tipo_registro IN ('papel_trabalho_nfse', 'achado_nfse')`) e `'fiscal_parametros'` (`WHERE pl.empresa_id IS NULL`).
  - `situacao_achado` mantém apenas os valores existentes (`'saneado_v2'`, `'aberto_cliente'`, `'conforme'`), utilizando `'aberto_cliente'` (nota a corrigir pelo prestador) e `'conforme'`.

---

### 2. Motor Fiscal Puro (`motor_fiscal.py`)

#### [NEW] [motor_fiscal.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/erp/motor_fiscal.py)
- `auditar_retencoes(nfse_linhas: list[Mapping[str, Any]], parametros: list[Mapping[str, Any]], premissas_nfse: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]`:
  - Lê valor bruto (`valor_total_centavos`) e retenções informadas (`ISS`, `IRRF`, `CSLL`, `PIS`, `COFINS`) de `nfse_linhas` (`erp.vw_auditoria_retencoes_d3`).
  - Lê alíquotas federais de `parametros` (`categoria = 'retencao_federal_in1234'`, identificando `IRRF`, `CSLL`, `PIS`, `COFINS` por `codigo`); se alguma faltar, registra em `parametros_ausentes` sem fabricar valor.
  - Lê as conclusões normativas (código de serviço correto + fundamento, município competente + fundamento e se há retenção de ISS na fonte pelo tomador) a partir de `premissas_nfse` (oriundas de `erp.consulta_normativa` com `dossie = 'D3'`).
  - Calcula em `Decimal` (`ROUND_HALF_UP`, centavos inteiros) o valor recalculado de cada retenção federal e do total/líquido (`bruto - total_retencoes_recalculado`).
  - Monta o **papel de trabalho com exatamente 6 linhas** do enunciado:
    1. `Código do serviço` (*Informado / Correto / Fundamento / Providência*)
    2. `Município do ISS`
    3. `IRRF`
    4. `CSLL / PIS / Cofins`
    5. `ISSQN`
    6. `Total / Líquido`
  - Identifica as inconsistências entre o informado e o esperado pelas premissas/parâmetros e retorna a classificação (`validado` / `validado com ressalva` / `não validado`).

---

### 3. Repositório, Rotas, Rótulos e Ajuda

#### [NEW] [repo_d3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/repo_d3.py)
- Constante `EMPRESA_HORIZONTE_CHAVE = "emp:horizonte"` (chave real em produção; resolver o `id` por ela, sem fixar `4` no código).
- `carregar_auditoria_nfse() -> dict[str, Any]`:
  - Consulta `SELECT * FROM erp.vw_auditoria_retencoes_d3` (somente leitura).
  - Consulta `SELECT * FROM erp.parametro_legal WHERE empresa_id IS NULL AND categoria = 'retencao_federal_in1234' ORDER BY ordem, id`.
  - Consulta `SELECT * FROM erp.consulta_normativa WHERE empresa_id = %s AND dossie = 'D3' ORDER BY numero_questao` com **`empresa_id` da Rota Sul (empresa do dossiê D3)**, não da Horizonte: assim as premissas aparecem no Doc 09 e na tela genérica de consultas do contexto D3. Para separar as premissas da NFS-e das demais, usar `decisao_impactada = 'F8'` (coluna existente).
  - Consulta `SELECT * FROM erp.auditoria_folha WHERE empresa_id = %s AND tipo_registro IN ('papel_trabalho_nfse', 'achado_nfse') ORDER BY ordem, id` (com `empresa_id = 4`).
  - Executa `motor_fiscal.auditar_retencoes(...)` passando **apenas** dados do banco (zero literais na rota/repositório).
- `salvar_auditoria_nfse(item_id: int | None, form, gov)`: inclui/atualiza em `erp.auditoria_folha` com `empresa_id = 4`, `tipo_registro IN ('papel_trabalho_nfse', 'achado_nfse')` e `situacao_achado IN ('aberto_cliente', 'conforme')` (**sem** alterar `origem_registro` no `UPDATE`).
- `salvar_parametro_fiscal_global(par_id: int, form, gov)`: atualiza parâmetro em `erp.parametro_legal WHERE id = %s AND empresa_id IS NULL`.

#### [MODIFY] [app.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/app.py), [base.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/base.html), [rotulos.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/rotulos.py), [ajuda.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/ajuda.py)
- `app.py`: `GET /fiscal/nfse` (`fiscal_nfse`), `POST /fiscal/nfse/registro/novo`, `POST /fiscal/nfse/registro/<int:item_id>/salvar`, `POST /fiscal/nfse/parametro/<int:par_id>/salvar`.
- `base.html`: incluir `'fiscal_nfse'` em `_editavel` e `{{ navlink('fiscal_nfse', 'F8', 'Auditoria de NFS-e') }}` no menu D3.
- `rotulos.py`: adicionar `'papel_trabalho_nfse'` e `'achado_nfse'` em `"tipo_auditoria"`, `'retencao_federal_in1234'` em `"categoria_parametro"`, `"d3_08_auditoria_nfse"` em `"documento"`/`"documento_d3"`, `"d3_p9"` em `"matriz"`/`"matriz_d3"`, e `"fiscal_auditoria_nfse": "fiscal_nfse"`, `"fiscal_parametros": "fiscal_nfse"` em `MODULO_ESTACAO`.
- `ajuda.py`: `ESTACOES["fiscal_nfse"]` e chaves `AJUDA` (`f8.codigo`, `f8.titulo`, `f8.norma`, `f8.evidencia`, `f8.risco`, `f8.valor_informado`, `f8.valor_recalculado`, `f8.conclusao`, `f8.situacao`, `f8.aliquota`, `f8.link`, `f8.data_consulta`).

---

### 4. Template UI, Emissão PDF e Planilha Viva

#### [NEW] [fiscal_nfse.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/fiscal_nfse.html)
- `{{ m.guia('fiscal_nfse') }}`.
- **Bloco 1 — Espelho da DANFSe nº 2026/000184 (`erp.vw_auditoria_retencoes_d3`, leitura).**
- **Bloco 2 — Papel de Trabalho (6 linhas do enunciado) via `motor_fiscal.auditar_retencoes()`:** tabela *Item / Informado / Correto / Fundamento / Providência*, conclusão e aviso se faltar premissa/parâmetro não homologado.
- **Bloco 3 — Parâmetros (`erp.parametro_legal`, `empresa_id IS NULL`), Papel de Trabalho editável e Achados + Riscos (item 8 do enunciado):** `m.filtros(...)`, `<details data-crud-bloco>` com `m.crud_ctrl()`, `<fieldset class="crud-fs" disabled>`, `m.tip(...)` em todo `<label>` e `m.acoes()`.

#### [MODIFY] [emissor_dossie3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/emissor_dossie3.py), [d3_doc.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/pdf/d3_doc.html), [planilha_dossie3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/planilha_dossie3.py)
- **PDF Doc 08 (`d3_08_auditoria_nfse`):** identificação da NFS-e, tabela de **6 linhas** do papel de trabalho, os 3 achados + análise de riscos fiscal/financeiro/contábil e providência antes do pagamento (item 8), quadro de **links e dispositivos legais utilizados** (lido de `parametro_legal` + `consulta_normativa`), conclusão e seções narrativas.
- **Planilha (`planilha_dossie3.py`):** aba `Auditoria_NFSe` alimentada pelas alíquotas de `Parametros_Fiscais` e valor bruto da nota, com fórmulas Excel vivas (`=ROUND(...)`, `=SUM(...)`, `=Recalculado-Informado`).

---

### 5. SQL de Dados (fora da migração)

- Arquivo `plataforma/docs/revisao_d3_sql/01_f8_nfse_horizonte.sql` (Deploy #1): insere em `erp.parametro_legal` (`empresa_id = NULL`, `categoria = 'retencao_federal_in1234'`), em `erp.consulta_normativa` (`dossie = 'D3'`, premissas de código de serviço, município do ISS e retenção pelo ente federal com fonte/link/data) e em `erp.auditoria_folha` (`empresa_id = 4`, 6 linhas do papel de trabalho + achados e riscos do item 8, `situacao_achado IN ('aberto_cliente', 'conforme')`), tudo com `status_validacao = 'pendente_revisao'`.

---

## Verification Plan

### Automated Tests
Executar a partir de `plataforma/` (100% **testes puros**, sem DB, usando fixtures explicitamente declaradas — nunca tratando valores do caso como gabarito fixo):
```powershell
python -m pytest sistema/testes/test_d3_f8_nfse.py -q
python -m pytest sistema/testes/test_d2_revisao.py -q
```
Cobertura obrigatória:
1. `motor_fiscal.auditar_retencoes()` com **fixture sintética declarada** valida: retorno com exatamente **6 linhas** no papel de trabalho (*Código do serviço, Município do ISS, IRRF, CSLL/PIS/Cofins, ISSQN, Total/líquido*), recálculo em centavos `ROUND_HALF_UP`, detecção de ausências quando faltar parâmetro/premissa (sem fabricar defaults) e classificação correta (`validado` / `validado com ressalva` / `não validado`).
2. Renderização pura de `fiscal_nfse.html` (`data-modo="consulta"`, `<fieldset class="crud-fs" disabled>`, `.tip` em todo `<label>`, zero `data-help-missing`).
3. `emissor_dossie3.html_documento("d3_08_auditoria_nfse", para_web=True, dados=_fixture_dados_d3())` exibe o papel de trabalho de 6 linhas, achados/riscos do item 8 e tabela de fontes/links.
4. `_montar_workbook_d3(dados)` verifica fórmulas Excel vivas na aba `Auditoria_NFSe`.
5. `test_d2_revisao.py` passa integralmente sem qualquer alteração em arquivos do D2.

### Manual Verification
1. Prévia na Vercel (somente leitura) após Deploy #1: abrir `/fiscal/nfse` e confirmar leitura de `vw_auditoria_retencoes_d3`, e abrir `/folha?dossie=D2` para confirmar D2 intacto.
2. Após merge e execução de `011_d3_setor_fiscal.sql` + `01_f8_nfse_horizonte.sql` pela usuária no SQL Editor, conferir os links oficiais (LC 116/2003, IN RFB 1.234/2012), preencher `justificativa_contadora` e homologar premissas, parâmetros e papel de trabalho.
3. Emitir e revisar o **Doc 08 (`d3_08_auditoria_nfse`)** e a aba `Auditoria_NFSe` da planilha `.xlsx` em `/emissao`.
