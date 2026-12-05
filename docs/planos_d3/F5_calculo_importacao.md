# Plano de Implantação — F5: Importação — Cálculo de Tributos e Conferência da DI

- **Estação:** F5 — Importação: cálculo de tributos
- **Fase (`PLANO_D3_FISCAL.md` §5 & `00_REVISAO_CLAUDE.md` A5/A6):** **Deploy #3** — Depende da **Fase 1** ([01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md)) e da **Fase 0 da F5 (correção do extrator de DIs)**. **Não** depende de F3.
- **Produto (`PLANO_D3_FISCAL.md` §1):** P6 — Tributos na importação direta (II, IPI, PIS/COFINS-Importação, ICMS "por dentro", taxas aduaneiras), com memória de cálculo
- **Documento gerado:** Doc 05 (`d3_05_importacao` — *Tributos na importação direta: memória de cálculo e conferência com a DI*) + aba `Importacao` no `.xlsx`
- **Fontes originais:** `D3/Aula_17_a_19_Setor_Fiscal.pdf` (slide 36), `D3/Anlise_Tributria_Modelo.xlsx`, `D4/Goiania_PDFs_individuais/2026-02..08/Movimentacao/*_Extrato-DI.pdf` e `*_Guia-DARE-GO-ICMS-importacao.pdf`
- **Modo:** `ponytail: full` (YAGNI, mínimo viável que funciona, zero abstrações desnecessárias, tetos explícitos)

---

## Goal Description

Corrigir primeiro o **bloqueador de dados (Fase 0 da F5)** no extrator de Declaração de Importação (`sistema/extracao/modelos/importacao.py` — hoje as 4 DIs no banco possuem apenas **1 adição cada com VA, II, IPI, PIS e COFINS zerados**, enquanto o PDF da `DI 26/0001505-3` / `DI423697` possui **2 adições reais** com valores e Taxa Siscomex), reprocessando apenas `erp.di` e `erp.di_adicao` das 4 DIs com SQL revisado pela usuária.

Em seguida, implantar a estação **F5 (`/fiscal/importacao`)** para calcular em `motor_fiscal.calcular_importacao()` e `motor_fiscal.conferir_di()` os tributos sobre as **DIs reais do caso** (sem simulador livre): **Valor Aduaneiro → II → IPI → PIS-Imp / COFINS-Imp → Base e ICMS "por dentro"** (com Taxa Siscomex / AFRMM como premissa registrada), lendo parâmetros oficiais de `erp.parametro_legal` (`empresa_id = NULL`, invisíveis ao D2) e alimentando o **Doc 05 (`d3_05_importacao`)** e a aba `Importacao` de `planilha_dossie3.py`.

---

## Decisões Ponytail (YAGNI & Tetos)

| Decisão | O que é reaproveitado / não criado | Marcação `ponytail:` (teto e caminho de upgrade) |
|---|---|---|
| **ZERO alterações no D2** (`empresa_id = NULL` em `erp.parametro_legal`) | Não altera `repo_d2.py`, `emissor_dossie2.py`, `motor_folha.py` nem os blocos D2 da view. Parâmetros fiscais com `empresa_id = NULL` são invisíveis para todo o D2. | `ponytail: legislação fiscal global fica em erp.parametro_legal com empresa_id = NULL; view D3 lê WHERE empresa_id IS NULL.` |
| **Sem simulador livre (A4)** | Remove o formulário de "simulação rápida" com inputs arbitrários; o motor calcula exclusivamente sobre as 4 DIs e adições reais do banco. | `ponytail: memória de cálculo produzida diretamente para cada adição das DIs reais (e item modelo da planilha); se o usuário precisar testar cenários hipotéticos no futuro, adicionar form GET opcional.` |
| **ZERO tabelas novas de cálculo** | Usa `erp.parametro_legal` (`empresa_id = NULL`), `erp.di`, `erp.di_adicao` e `erp.guia` já existentes. | `ponytail: cálculo determinístico on-the-fly sem persistência de snapshot; se exigir histórico de versões calculadas, criar erp.simulacao_fiscal.` |

---

## User Review Required

> [!CAUTION]
> **Bloqueador obrigatório (Fase 0 da F5):** As 4 DIs no Supabase estão com **1 adição e valores zerados** (`valor_aduaneiro_centavos = 0`, `ii_centavos = 0`, `ipi_centavos = 0`, `pis_imp_centavos = 0`, `cofins_imp_centavos = 0`). Sem corrigir o extrator de DI e reprocessar `erp.di` e `erp.di_adicao` (via SQL revisado pela usuária), a conferência "motor × DI" compara contra zero. Essa correção beneficia também o acervo do D4.

> [!IMPORTANT]
> **Zero mudanças no D2:** Nenhuma linha de `repo_d2.py`, `emissor_dossie2.py` ou `motor_folha.py` será alterada.

> [!WARNING]
> **Divergência modelo da aula × documento do caso (`D3/Anlise_Tributria_Modelo.xlsx` vs `Extrato-DI.pdf`):**
> A DI é documento primário do caso e já declara as alíquotas reais das adições (ex. DI `26/0001505-3`: Adição 001 NCM `4011.40.00` VA `R$ 231.338,22`, II `14,40%`, IPI `15,00%`, PIS `2,00%`, COFINS `9,50%`; Adição 002 NCM `4013.90.00` VA `R$ 32.591,05`, II `16,00%`, IPI `9,75%`; mais Taxa Siscomex `R$ 291,62`). O motor lê alíquotas de `erp.parametro_legal` (com fonte oficial TEC/TIPI/Lei 10.865) e confere contra a DI; as taxas `2,68%` / `12,35%` da planilha da aula entram apenas como **divergência registrada** (modelo didático × documento do caso), sem explicações não conferidas (não citar adicional de 1% sem fonte).

---

## Open Questions

1. **Siscomex e AFRMM na base do ICMS-Importação:** Registrar em `erp.consulta_normativa` (`dossie = 'D3'`) a premissa com fonte (LC 87/1996, art. 13, V, "e" e legislação de GO), confrontando diretamente com a guia `DARE_GO_ICMS_IMP` já no banco.

---

## Proposed Changes

### 1. Fase 0 da F5 (Bloqueador) — Correção do Extrator de DI & Reprocessamento

#### [MODIFY] [importacao.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/extracao/modelos/importacao.py)
- Corrigir o parser de `Extrato-DI.pdf` para capturar:
  - Todas as adições da DI (ex.: Adição `001` NCM `4011.40.00` e Adição `002` NCM `4013.90.00`), em vez de parar na primeira ou gravar zeros;
  - `valor_aduaneiro_centavos`, `ii_centavos`, `ipi_centavos`, `pis_imp_centavos`, `cofins_imp_centavos` por adição;
  - `taxa_siscomex_centavos` / total debitado (se mapeado ou em `doc_ref`/observação, conforme schema de `erp.di`).
- Gerar script de verificação e **SQL de atualização revisado pela usuária** (`plataforma/docs/revisao_d3_sql/05a_f5_reprocessar_dis.sql`) atualizando **exclusivamente `erp.di` e `erp.di_adicao`** das 4 DIs.

---

### 2. Banco de Dados (`011_d3_setor_fiscal.sql` — definido na Fase 1)

- Categorias `'ii'`, `'ipi'`, `'pis_cofins_imp'`, `'icms'`, documento `'d3_05_importacao'` e matriz `'d3_p6'` já estão na migração única da Fase 1 ([01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md)).

---

### 3. Motor Fiscal Puro (`motor_fiscal.py`)

#### [MODIFY] [motor_fiscal.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/erp/motor_fiscal.py)
- `calcular_importacao(valor_aduaneiro_centavos: int, despesas_aduaneiras_centavos: int, parametros_ncm: Mapping[str, int], *, incluir_despesas_icms: bool = True) -> dict[str, Any]`:
  - Lê alíquotas exclusivamente de `parametros_ncm` (oriundo de `erp.parametro_legal`, `empresa_id = NULL`, indexado por NCM/categoria). Se faltar alíquota, retorna `parametros_ausentes` sem fabricar defaults.
  - Calcula em `Decimal` (`ROUND_HALF_UP`, centavos inteiros):
    - `ii = round_cent(VA * aliq_ii / 1_000_000)`
    - `ipi = round_cent((VA + ii) * aliq_ipi / 1_000_000)`
    - `pis_imp = round_cent(VA * aliq_pis_imp / 1_000_000)`
    - `cofins_imp = round_cent(VA * aliq_cofins_imp / 1_000_000)`
    - `subtotal_icms = VA + ii + ipi + pis_imp + cofins_imp + (despesas_aduaneiras_centavos if incluir_despesas_icms else 0)`
    - `base_icms = round_cent(subtotal_icms / (1 - aliq_icms / 1_000_000))`; `icms = round_cent(base_icms * aliq_icms / 1_000_000)`.
  - Devolve `memoria` passo a passo (`tributo`, `base_centavos`, `aliquota_micro`, `valor_centavos`, `formula_texto`, `fonte_normativa`).
- `conferir_di(di: Mapping[str, Any], adicoes: list[Mapping[str, Any]], guia_icms: Mapping[str, Any] | None, parametros_por_ncm: Mapping[str, Mapping[str, int]], *, despesas_aduaneiras_centavos: int = 0, incluir_despesas_icms: bool = True) -> dict[str, Any]`:
  - Recalcula cada adição da DI por NCM (`4011.40.00`, `4013.90.00`), soma os tributos e compara contra `adicao` (`ii_centavos`, `ipi_centavos`, `pis_imp_centavos`, `cofins_imp_centavos`) e contra `guia_icms["valor_principal_centavos"]` (`DARE_GO_ICMS_IMP`), retornando diferenças em centavos.

---

### 4. Repositório, Rotas, Rótulos, Ajuda, Template UI, PDF e Planilha

#### [MODIFY] [repo_d3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/repo_d3.py)
- `carregar_importacao_fiscal() -> dict[str, Any]`:
  - Lê `erp.parametro_legal WHERE empresa_id IS NULL AND categoria IN ('ii','ipi','pis_cofins_imp','icms') ORDER BY categoria, ordem, id`.
  - Lê premissas de Siscomex/AFRMM e divergência da planilha modelo em `erp.consulta_normativa WHERE dossie = 'D3'`.
  - Lê `erp.di`, `erp.di_adicao` e `erp.guia` (`DARE_GO_ICMS_IMP`, `AFRMM`) em modo leitura e executa `motor_fiscal.conferir_di(...)` sobre as 4 DIs reais do caso.
- `salvar_parametro_fiscal_global(par_id: int, form, gov)`: salva/homologa parâmetros com `empresa_id IS NULL`.

#### [MODIFY] [app.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/app.py), [base.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/base.html), [rotulos.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/rotulos.py), [ajuda.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/ajuda.py)
- `app.py`: `GET /fiscal/importacao` (`fiscal_importacao`), `POST /fiscal/importacao/parametro/novo`, `POST /fiscal/importacao/parametro/<int:par_id>/salvar`.
- `base.html`: adicionar `'fiscal_importacao'` em `_editavel` e link `F5` no menu D3.
- `rotulos.py` / `ajuda.py`: rótulos das categorias fiscais, `ESTACOES["fiscal_importacao"]` e `AJUDA` (`f5.*`).

#### [NEW] [fiscal_importacao.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/fiscal_importacao.html)
- `{{ m.guia('fiscal_importacao') }}`.
- **Bloco 1 — Parâmetros Legais da Importação (`erp.parametro_legal`, `empresa_id IS NULL`):** II, IPI, PIS-Imp, COFINS-Imp, ICMS GO com fonte oficial e quarentena (`m.crud_ctrl()`, `<fieldset class="crud-fs" disabled>`, `m.acoes()`).
- **Bloco 2 — Memória de Cálculo e Conferência das 4 DIs Reais (`erp.di` + `erp.di_adicao` × `erp.guia`):** quadro por DI e por adição (`001` NCM `4011.40.00`, `002` NCM `4013.90.00`) comparando *Extraído da DI/DARE × Recalculado pelo Motor × Diferença*, mais nota da divergência registrada com a planilha modelo da aula (`2,68%`/`12,35%`). *(Sem formulário de simulador livre.)*

#### [MODIFY] [emissor_dossie3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/emissor_dossie3.py), [d3_doc.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/pdf/d3_doc.html), [planilha_dossie3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/planilha_dossie3.py)
- **Doc 05 (`d3_05_importacao`):** parâmetros com fonte oficial, memória passo a passo sobre as DIs reais (incluindo ICMS "por dentro" e premissa de Siscomex), tabela de conferência contra `erp.di_adicao` / `DARE_GO_ICMS_IMP` e registro da divergência com o modelo didático.
- **Aba `Importacao` em `planilha_dossie3.py`:** fórmulas Excel vivas (`=ROUND(...)`, `=.../(1-Parametros_Fiscais!...)`) para cada adição das DIs reais (sem erro da célula `B18`).

---

## Verification Plan

### Automated Tests
Executar a partir de `plataforma/` (100% **testes puros**, sem DB):
```powershell
python -m pytest sistema/testes/test_d3_f5_importacao.py -q
python -m pytest sistema/testes/test_d2_revisao.py -q
```
Cobertura obrigatória:
1. Extrator `sistema/extracao/modelos/importacao.py` parseando texto fixture de DI com 2 adições (`001` e `002`) extrai VA, II, IPI, PIS, COFINS não zerados e Taxa Siscomex.
2. `motor_fiscal.calcular_importacao()` e `conferir_di()` com **fixtures declaradas** (não gabaritos fixos) validam cálculo em cascata em centavos `ROUND_HALF_UP`, ICMS "por dentro", e detecção de `parametros_ausentes`.
3. Renderização pura de `fiscal_importacao.html` (`data-modo="consulta"`, `<fieldset class="crud-fs" disabled>`, `.tip` em todo `<label>`, zero `data-help-missing`).
4. `_montar_workbook_d3(dados)` verifica fórmulas Excel vivas na aba `Importacao`.
5. `test_d2_revisao.py` passa sem alterações no D2.

### Manual Verification
1. **Fase 0:** rodar o extrator corrigido em modo preview sobre os PDFs de DI, revisar `05a_f5_reprocessar_dis.sql` e executar no Supabase conferindo que `erp.di_adicao` agora traz as 2 adições com valores reais.
2. Prévia na Vercel após Deploy #3: conferir `/fiscal/importacao` e confirmar `/dp?dossie=D2` inalterado.
3. Após rodar o SQL de parâmetros, conferir fontes oficiais (TEC/TIPI/Lei 10.865/RICMS-GO), homologar na tela e emitir **Doc 05** + `.xlsx`.
