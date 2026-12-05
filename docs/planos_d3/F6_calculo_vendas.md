# Plano de Implantação — F6: Vendas — Cálculo de Tributos (Simples Nacional + ICMS-ST)

- **Estação:** F6 — Vendas: cálculo de tributos (Carta dos Sócios + Simples Nacional Anexo I + ICMS-ST)
- **Fase (`PLANO_D3_FISCAL.md` §5 & `00_REVISAO_CLAUDE.md` A5/A6):** **Deploy #4** — Depende da **Fase 1** e das decisões **§6 #1 e #2** de `PLANO_D3_FISCAL.md`. **Não** depende de F3.
- **Produto (`PLANO_D3_FISCAL.md` §1):** P7 — Tributos nas vendas, a partir das transações da Carta dos Sócios (Goiânia)
- **Documento gerado:** Doc 06 (`d3_06_vendas` — *Tributos nas vendas (Simples Nacional e ICMS-ST — Carta dos Sócios)*) + aba `Vendas_e_Simples` no `.xlsx`
- **Fontes originais:** `D3/Aula_17_a_19_Setor_Fiscal.pdf` (slide 36 + Aula 18 ICMS/IPI), `D3/Anlise_Tributria_Modelo.xlsx`, `D4/Carta_dos_socios_ao_contador_Goiania.pdf`
- **Modo:** `ponytail: full` (YAGNI, mínimo viável que funciona, zero abstrações desnecessárias, tetos explícitos)

---

## Goal Description

Implantar a estação **F6 (`/fiscal/vendas`)** no contexto **D3 · Fiscal** estritamente aderente ao enquadramento tributário real e homologado da Rota Sul: **Simples Nacional, Anexo I** (`erp.enquadramento_historico`).

No Simples Nacional, ICMS próprio, PIS/COFINS e IPI **não** são calculados "por fora" — estão unificados dentro do **DAS**. O que sai do DAS é o **ICMS-ST retido como substituto tributário** (e eventuais hipóteses legais específicas tratadas como premissa). Portanto, `motor_fiscal` no D3 calcula exclusivamente sobre as **operações descritas na Carta dos Sócios** (registradas como premissas citando a página da carta):
1. **Alíquota efetiva e DAS (Anexo I — LC 123/2006)** reaproveitando `motor_contabil.aliquota_efetiva_simples()` (estendida com `FAIXAS_ANEXO_I` no mesmo padrão de `Anexo_III`/`Anexo_V`), com **segregação** no PGDAS-D das receitas com **ICMS-ST** e de **tributação monofásica (PIS/COFINS)**;
2. **ICMS-ST** (base com MVA parametrizada em `erp.parametro_legal` com `empresa_id = NULL`, deduzindo o ICMS da operação própria conforme regra do Simples Nacional).

O RBT12 da Rota Sul (`R$ 2.878.147,98`, resposta G-05) entra como **dado de entrada com fonte** em `erp.parametro_legal` / `erp.consulta_normativa` da empresa 1 (hoje existe apenas como texto na justificativa do enquadramento) — **sem ler `erp.apuracao`**, pois os PGDAS-D do banco pertencem à Meia Ponte (`empresa_id = 3`).

---

## Decisões Ponytail (YAGNI & Tetos)

| Decisão | O que é reaproveitado / não criado | Marcação `ponytail:` (teto e caminho de upgrade) |
|---|---|---|
| **Reaproveitar `motor_contabil.aliquota_efetiva_simples()`** | Não cria função paralela nem cadastra 6 faixas do Anexo I na UI; acrescenta `FAIXAS_ANEXO_I` em `motor_contabil.py` no mesmo padrão já homologado no D1 (`Anexo_III`, `Anexo_V`) e chama essa função no `motor_fiscal.py`. | `ponytail: tabela progressiva LC 123/2006 Anexo I no mesmo padrão de motor_contabil.py (que tem vigência 2018+); se a LC 123 atualizar faixas/alíquotas por ano, parametrizar por vigencia.` |
| **Sem simulador livre (A4)** | Remove formulário com inputs livres de simulação; o motor calcula somente sobre as operações da Carta dos Sócios cadastradas como premissas com citação da página. | `ponytail: cenários limitados às operações descritas na Carta dos Sócios; simulações ad-hoc do usuário ficam fora.` |
| **Cálculo exclusivamente no Simples Nacional (salvo §6 #1)** | Não calcula ICMS próprio, IPI ou PIS/COFINS "por fora" (regime normal) nem codifica IPI do importador no Simples antes de existir premissa com fonte oficial (LC 123/2006 + Res. CGSN 140/2018). | `ponytail: se a usuária decidir manter o comparativo Simples × Presumido × Real dentro do D3 (§6 #1), adicionar função auxiliar somente após essa decisão.` |

---

## User Review Required

> [!CAUTION]
> **Rota Sul é Simples Nacional (Anexo I) — não calcular como Regime Normal:** Diferente da primeira versão deste plano, é **incorreto** calcular ICMS próprio, IPI e PIS/COFINS "por fora" para a operação principal da Rota Sul no Simples Nacional. O motor calcula o **DAS (Anexo I)** com segregação de ST/monofásico e o **ICMS-ST** devido por fora.

> [!IMPORTANT]
> **Não ler `erp.apuracao` para a Rota Sul:** Todos os 8 PGDAS-D em `erp.apuracao` pertencem à **Meia Ponte (`empresa_id = 3`)**. O RBT12 da Rota Sul (`R$ 2.878.147,98`, resposta G-05) entra como dado de entrada com fonte explícita para `empresa_id = 1`.

> [!WARNING]
> **Parâmetros pendentes de fonte oficial (A3):**
> - **MVA de 60%:** aparece na planilha modelo da aula (`Anlise_Tributria_Modelo.xlsx`), mas precisa de **fonte oficial na legislação de GO** (Anexo VIII do RCTE-GO / Convênio ICMS 142/2018) antes de ser homologada em `erp.parametro_legal`.
> - **IPI do importador optante pelo Simples Nacional:** entra primeiro como **premissa a pesquisar e registrar** em `erp.consulta_normativa` (`dossie = 'D3'`, analisando LC 123/2006 e Res. CGSN 140/2018); **não codificar** cobrança de IPI por fora antes de existir a fonte homologada.

---

## Open Questions (Bloqueiam implementação da F6 — §6 #1 e #2)

1. **Decisão §6 #1 (`PLANO_D3_FISCAL.md`):** O **parecer comparativo de regimes (Simples × Presumido × Real) e Reforma Tributária (CBS/IBS 2026–2027)** vai para o **D4** (*recomendado pela revisão*, dada a atividade específica `Atividade_Dossie4_Doc1_SN_Reforma_Tributaria_ALUNOS.docx`) ou permanece no D3?
2. **Decisão §6 #2 (`PLANO_D3_FISCAL.md`):** A **Meia Ponte Pneus** (e o impacto de faturamento conjunto > R$ 4,8M na Carta dos Sócios) entra na F6 apenas como **achado e risco** ou como **cenário de cálculo** adicional?

---

## Proposed Changes

### 1. Banco de Dados (`011_d3_setor_fiscal.sql` — definido na Fase 1)

- Categorias `'icms'`, `'icms_st_mva'`, `'pis_cofins_monofasico'`, `'simples_anexo_i'`, documento `'d3_06_vendas'` e matriz `'d3_p7'` já consolidadas na migração `011` ([01_FASE1_ESQUELETO_011.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/01_FASE1_ESQUELETO_011.md)).

---

### 2. Reaproveitamento em `motor_contabil.py` + Motor Fiscal Puro (`motor_fiscal.py`)

#### [MODIFY] [motor_contabil.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/erp/motor_contabil.py)
- Adicionar `FAIXAS_ANEXO_I` (6 faixas da LC 123/2006 Anexo I — Comércio, inclusive percentuais de repartição de ICMS, PIS e COFINS por faixa para suportar segregação no PGDAS-D) e aceitar `anexo == "Anexo_I"` em `aliquota_efetiva_simples(rbt12_centavos, anexo)`. *(Mantém `Anexo_III` e `Anexo_V` intactos, zero impacto no D1.)*

#### [MODIFY] [motor_fiscal.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/erp/motor_fiscal.py)
- `calcular_venda_simples(valor_venda_centavos: int, rbt12_centavos: int, *, aliq_icms_proprio_micro: int, aliq_icms_destino_micro: int, mva_micro: int, sujeito_st: bool, monofasico_pis_cofins: bool, partilha_anexo_i: Mapping[str, int] | None = None) -> dict[str, Any]`:
  - Chama `motor_contabil.aliquota_efetiva_simples(rbt12_centavos, "Anexo_I")` para obter a alíquota efetiva total do DAS.
  - Aplica a **segregação no PGDAS-D** (abatendo as frações percentuais de ICMS quando `sujeito_st` e de PIS+COFINS quando `monofasico_pis_cofins`, conforme repartição da faixa da LC 123/2006) e calcula o **DAS devido** em centavos inteiros (`ROUND_HALF_UP`).
  - Se `sujeito_st`: calcula `base_st = round_cent(valor_venda * (1 + mva))` e `icms_st = max(0, round_cent(base_st * aliq_icms_destino) - round_cent(valor_venda * aliq_icms_proprio))` (deduzindo o ICMS da operação própria conforme regra do Simples Nacional).
  - Retorna memória de cálculo detalhada (fórmula, base, alíquota efetiva, parcelas segregadas, DAS, ICMS-ST, total tributário).

---

### 3. Repositório, Rotas, Rótulos, Ajuda, Template UI, PDF e Planilha

#### [MODIFY] [repo_d3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/repo_d3.py)
- `carregar_vendas_fiscal() -> dict[str, Any]`:
  - Lê `erp.parametro_legal WHERE empresa_id IS NULL AND categoria IN ('icms','icms_st_mva','simples_anexo_i','pis_cofins_monofasico')`.
  - Lê as **operações da Carta dos Sócios**, o **RBT12 da Rota Sul (`R$ 2.878.147,98`, resposta G-05)** e a premissa do **IPI do importador no Simples** a partir de `erp.consulta_normativa WHERE dossie = 'D3'` (com citação de página/fonte/data).
  - Calcula cada operação da Carta dos Sócios via `motor_fiscal.calcular_venda_simples()`.
- `salvar_parametro_fiscal_global(...)`: atualiza parâmetros (`empresa_id IS NULL`) com quarentena e `justificativa_contadora`.

#### [MODIFY] [app.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/app.py), [base.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/base.html), [rotulos.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/rotulos.py), [ajuda.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/ajuda.py)
- `app.py`: `GET /fiscal/vendas` (`fiscal_vendas`), reutilizando endpoint de gravação/homologação de parâmetros fiscais globais (`empresa_id IS NULL`).
- `base.html`: adicionar `'fiscal_vendas'` em `_editavel` e link `F6` no menu D3.
- `rotulos.py` / `ajuda.py`: `ESTACOES["fiscal_vendas"]` e chaves `AJUDA` (`f6.*`).

#### [NEW] [fiscal_vendas.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/fiscal_vendas.html)
- `{{ m.guia('fiscal_vendas') }}`.
- **Bloco 1 — Parâmetros de Vendas, MVA e RBT12 com Fonte (`erp.parametro_legal` + premissa G-05):** edição/homologação com `m.crud_ctrl()`, `<fieldset class="crud-fs" disabled>`, `m.badge(...)`, `m.acoes()`.
- **Bloco 2 — Operações da Carta dos Sócios (Memória de Cálculo no Simples Nacional Anexo I):** tabela das operações descritas na carta (citando página), mostrando RBT12, alíquota efetiva do Anexo I, parcelas segregadas (ST/monofásico), DAS, ICMS-ST por fora e total. *(Sem simulador livre.)*
- **Bloco 3 — Premissa de IPI do Importador no Simples & Risco do Teto R$ 4,8M:** exibição somente leitura das premissas registradas em `erp.consulta_normativa` (`dossie = 'D3'`).

#### [MODIFY] [emissor_dossie3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/emissor_dossie3.py), [d3_doc.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/pdf/d3_doc.html), [planilha_dossie3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/planilha_dossie3.py)
- **Doc 06 (`d3_06_vendas`):** memória de cálculo do DAS (Anexo I + segregação) e ICMS-ST para as operações da Carta dos Sócios, premissa do RBT12, premissa do IPI do importador no Simples e seções narrativas.
- **Aba `Vendas_e_Simples` em `planilha_dossie3.py`:** fórmulas Excel vivas (`=(RBT12*AliqNom-PD)/RBT12`, segregação e ICMS-ST) referenciando `Parametros_Fiscais`.

---

### 4. SQL de Dados (fora da migração)

- Arquivo `plataforma/docs/revisao_d3_sql/07_f6_parametros_vendas.sql` (Deploy #4): insere em `erp.parametro_legal` (`empresa_id = NULL`, alíquotas ICMS e MVA marcada em quarentena até conferência da legislação GO) e em `erp.consulta_normativa` (`dossie = 'D3'`, RBT12 G-05, operações da Carta dos Sócios com página e premissa a pesquisar sobre IPI do importador no Simples).

---

## Verification Plan

### Automated Tests
Executar a partir de `plataforma/` (100% **testes puros**, sem DB):
```powershell
python -m pytest sistema/testes/test_d3_f6_vendas.py -q
python -m pytest sistema/testes/test_erp_dossie1_motor.py -q
```
Cobertura obrigatória:
1. `motor_contabil.aliquota_efetiva_simples(rbt12, "Anexo_I")` calculada corretamente nas faixas do Anexo I sem regressão em `Anexo_III`/`Anexo_V` (`test_erp_dossie1_motor.py`).
2. `motor_fiscal.calcular_venda_simples()` com **fixtures declaradas** valida segregação de ICMS-ST e PIS/COFINS monofásico no DAS e cálculo de ICMS-ST por fora (sem calcular IPI/ICMS próprio como regime normal).
3. Renderização pura de `fiscal_vendas.html` (`data-modo="consulta"`, `<fieldset class="crud-fs" disabled>`, `.tip` em todo `<label>`, zero `data-help-missing`).
4. `_montar_workbook_d3(dados)` verifica fórmulas Excel vivas na aba `Vendas_e_Simples`.

### Manual Verification
1. Confirmar decisões **§6 #1 e #2** com a usuária antes de iniciar o código da F6.
2. Prévia na Vercel após Deploy #4: conferir cálculos das operações da Carta dos Sócios e verificar se nenhum dado de `erp.apuracao` (Meia Ponte) foi misturado com o RBT12 da Rota Sul.
3. Após rodar o SQL de dados, validar legislação de MVA (GO) e IPI do importador no Simples, preencher `justificativa_contadora`, homologar e emitir **Doc 06** + `.xlsx`.
