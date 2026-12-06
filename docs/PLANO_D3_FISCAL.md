# Plano — Dossiê 3: setor fiscal na plataforma (Rota Sul + auditoria de NFS-e)

> **Status:** 🟡 RASCUNHO PARA DECISÃO DA USUÁRIA (05/12/2026). Nada foi alterado no código ou no banco.
> **Autor:** Claude (Claude Code) · **Repositório:** `plataforma/` (Flask + Supabase `qyuocganeujiitakpgqp` + Vercel)
> **Prazo:** 14/12/2026, com as correções finais e o D4 (plano de ensino CCA0174). O D3 vencia em 18/11; esta é a reentrega corrigida.

## 0. Princípio: a plataforma tem duas personas

| Persona | O que significa no D3 |
|---|---|
| **ERP contábil autêntico** | O escritório PRISMA JRNA passa a operar o **setor fiscal** da Rota Sul: cadastro fiscal da empresa, cadastro fiscal dos produtos, regras por operação, leitura de documentos fiscais, cálculo de tributos, fechamento do período e auditoria de documentos. Telas e motores com cara de sistema real, não de trabalho escolar. |
| **Laboratório da disciplina** | Tudo o que a tela produz vira **evidência** do dossiê: premissas com fonte oficial, régua de avaliação, diário de IA, quarentena (pendente → homologado pela contadora) e **documentos PDF gerados do banco**. |

Regras que valem do D2 (ver [`PLANO_D2_DOCUMENTOS_VIVOS.md`](PLANO_D2_DOCUMENTOS_VIVOS.md) §0 e [`REVISAO_D2_ROTA_SUL.md`](REVISAO_D2_ROTA_SUL.md)):
- **Número só vale se sair de motor** com memória de cálculo na tela e planilha com fórmulas vivas, e depois de homologado pela contadora. Nada digitado em texto, nada calculado no chat.
- **Original × legado:** os materiais dos professores (aulas, enunciado, NFS-e, Carta dos Sócios, NF-e e DIs do acervo) são a fonte. A 1ª versão do D3 feita com o Gemini (`Arquivado_antigo/_referencia/Dossie_3_e_Fiscal`) é **legado**: só se aproveita o que o original confirmar.
- Testes que gravam no banco nunca rodam contra o Supabase; testes novos são puros. Mudanças em branch, a prévia da Vercel só para leitura, merge em `master` com o ok da usuária. SQL de dados revisado e rodado pela usuária no SQL Editor, "tudo ou nada".
- Não quebrar o D1 nem o D2: o D2 está homologado e emitido (não recalcular a folha).

## 1. O que o D3 pede (régua tirada do material original)

Não existe devolutiva do D3 (nem em `Resultado/` nem em `erp.devolutiva`). A régua sai do material dos professores:

| Cód. | Produto | Fonte original |
|---|---|---|
| **P1** | Fluxo do setor fiscal do Simples Nacional (fluxograma da informação, da operação à obrigação) | Aula 17, slides 24–26 e 36 |
| **P2** | Tabela de obrigações (nome, órgão, periodicidade, prazo, condição de obrigatoriedade, fonte e data da consulta) | Aula 17, slides 13–17 e 27; Aula 22, estação 2 |
| **P3** | Checklist / parametrização fiscal da empresa (CNPJ, IE, IM, CNAE, CRT, regime, estabelecimentos, operações, controles de alteração) | Aula 17, slide 20; Aula 22, slide 13 |
| **P4** | Ficha de produto e resposta ao "chamado do TI": pneu 90/90-18 57P, NCM 4011.40.00, com **quatro operações** (importação direta, venda interna GO, venda interestadual GO→SC, transferência entre estabelecimentos); dados fixos × dados que mudam × o que ainda exige pesquisa | Aula 17, slides 29–35 |
| **P5** | Leitura comentada da NF-e de entrada (importação) | Aula 17, slide 36 |
| **P6** | Tributos na importação direta (II, IPI, PIS/COFINS-Importação, ICMS "por dentro", taxas aduaneiras), com memória de cálculo | Aula 17, slide 36; planilha modelo `Anlise_Tributria_Modelo.xlsx` |
| **P7** | Tributos nas vendas, a partir das transações da **Carta dos Sócios (Goiânia)** (ICMS próprio, ICMS-ST com MVA, IPI do importador equiparado, PIS/COFINS monofásico; DAS no Simples) | Aula 17, slide 36; Aula 18 (ICMS/IPI); planilha modelo |
| **P8** | Fechamento fiscal do período (roteiro de 7 passos; divergência com causa, impacto, responsável e prazo) | Aula 22, slides 3–16 |
| **P9** | Auditoria da NFS-e da Horizonte (papel de trabalho com as 6 linhas do enunciado e conclusão "validado / com ressalva / não validado", valor líquido correto, 3 inconsistências) | `02_Enunciado_Auditoria_NFSe_Ente_Federal.pdf` + `01_NFSe_Ficticia...pdf` |
| **P10** | Sustentação: duas situações de risco, três dúvidas para validação coletiva, fontes consultadas, premissas e declaração de IA | Aula 17, slides 26 e 37 ("resposta de IA sem validação permanece como hipótese"); Plano de Ensino |

Cada produto vira critérios em `auditoria.criterio_conformidade` (`dossie='D3'`, matrizes `d3_p1` … `d3_p10`), no mesmo formato da régua do D2. Ver Fase 0.

## 2. O que a plataforma já tem para o D3

| Item | Situação no banco (05/12/2026) |
|---|---|
| Dossiê D3 em `erp.dossie` | Existe (id 3), **sem `empresa_id`** e sem competência |
| Materiais e requisitos | 4 materiais (enunciado, NFS-e, aulas 17–19 e 22) e 2 requisitos (`D3-REQ-01` auditoria NFS-e, `D3-REQ-02` diagnóstico de importação/ICMS-ST) |
| NFS-e da Horizonte | **Já extraída**: `nrm:df:d3:nfse_2026_000184`, R$ 9.520,00, com ISS, IRRF, CSLL, PIS e COFINS **informados na nota** (`erp.vw_auditoria_retencoes_d3`); empresas 4 (Horizonte) e 5 (tomador) |
| Produtos | 10 em `erp.produto` (pneus 90/90-18, 140/70-17, 110/90-17, câmaras aro 17/18 etc.), só com NCM/CEST/origem. A câmara aparece com **CEST 16.008.00**, e a 1ª versão usou 16.006.00: a fonte (Convênio ICMS 142/2018, Anexo XVI) precisa ser conferida |
| Documentos fiscais | 551 (NF-e, NFS-e, CT-e, faturas) com 2.331 itens e 1.668 tributos, todos do acervo do **D4** |
| Importação | 4 DIs e 4 NF-e de entrada de importação (fev–ago/2026), **todas do estabelecimento 5 = Meia Ponte Pneus**; nenhuma da Rota Sul |
| Apurações e guias | 8 PGDAS-D (Meia Ponte, 12/2025–07/2026) e 173 guias (DAS, DARE, GNRE, DARF IPI, AFRMM) |
| Estabelecimentos | Rota Sul do D2 (empresa 1: Goiânia 11.222.333/0001-81 e Itajaí /0002-62) **e** "Rota Sul" do D4 (empresa 2: Joinville 12.345.678/0001-90 e Itajaí /0002-77; o cadastro antigo dizia /0002-71, que não aparece em nenhum documento — erro E-07). A divergência é do próprio caso (a NF-e 1.243 sai com o CNPJ de Joinville) e precisa ser tratada como achado, não "corrigida" no cadastro |
| Parâmetros legais | `erp.parametro_legal` aceita só categorias trabalhistas (`inss`, `irrf`, `fgts`…): **não há como cadastrar alíquota fiscal** hoje |
| Código | Não há nada de D3: `DOSSIES_VALIDOS = ("D1", "D2")`, sem telas fiscais, sem motor fiscal e sem emissor do D3. Reaproveitáveis: `bpmn.py` (fluxo do D1), `emissor_dossie2.py` + `d2_doc.html`, `planilha_dossie2.py`, a tela de sustentação (premissas, régua, IA) e o padrão de quarentena |

## 3. Proposta: módulo fiscal em estações (menu do contexto "D3 · Fiscal")

O seletor de contexto ganha **D3 · Fiscal**. O menu segue a ordem do trabalho real do setor fiscal. Cada estação tem uma **tela** (persona ERP), um **dado ou motor** e o **documento** que alimenta (persona laboratório).

| Est. | Tela | Dado / motor | Produto |
|---|---|---|---|
| **F1** | **Parametrização fiscal da empresa** (Rota Sul: matriz GO e filial SC) | Colunas novas em `erp.estabelecimento` (IE, IM, CRT, regime, CNAE fiscal, vigência, responsável/aprovador da alteração) + `enquadramento_historico` (EPP desde 01/01/2026, já homologado no D2). Checklist da aula 22, slide 13, com situação por item | P3 |
| **F2** | **Fluxo e obrigações** | Tabela nova `erp.obrigacao_fiscal` (obrigação, órgão, periodicidade, prazo, condição, aplica-se à Rota Sul?, fonte, link, data da consulta, status). Fluxograma gerado por `bpmn.py` a partir das etapas (como o Fluxo de Abertura do D1) | P1, P2 |
| **F3** | **Cadastro fiscal de produtos + chamado do TI** | `erp.produto` ganha descrição técnica, unidade, GTIN, código de origem (0–8), fonte, vigência, responsável e aprovador. Tabela nova `erp.regra_operacao` (produto × operação: CFOP, CST/CSOSN, CST PIS/COFINS, IPI, ICMS, ST, MVA, alíquota, fonte, "fixo / depende da operação / em pesquisa"). Preencher as 4 operações do pneu 90/90-18 | P4 |
| **F4** | **Documentos fiscais** (consulta e leitura comentada) | Lista e ficha de `erp.documento_fiscal` com itens e tributos (já existem 551). Comentário por campo em `auditoria.anotacao` (já existe: alvo, autor, conteúdo). Escolher **uma NF-e de entrada de importação** e comentar campo a campo | P5 |
| **F5** | **Importação: cálculo de tributos** | `motor_fiscal.calcular_importacao()`: valor aduaneiro → II → IPI → PIS/COFINS-Imp → ICMS "por dentro" (Siscomex/AFRMM como **premissa com fonte**). Alíquotas em `erp.parametro_legal` com categorias fiscais novas. **Conferência** do cálculo contra os valores da DI e da guia já extraídos (`di_adicao`, `guia`). Planilha com fórmulas vivas no formato do modelo da aula | P6 |
| **F6** | **Vendas: cálculo de tributos** | `motor_fiscal.calcular_venda()`: ICMS próprio, ICMS-ST (MVA), IPI na saída do importador, PIS/COFINS monofásico; e o DAS no Simples com a **alíquota efetiva calculada** (Anexo I da LC 123/2006 em `parametro_legal` + RBT12). As operações vêm da Carta dos Sócios e das NF-e de saída do acervo | P7 |
| **F7** | **Fechamento fiscal do período** | Tabela nova `erp.fechamento_fiscal_etapa` (competência, passo 1–7, situação, divergência, causa, impacto, responsável, prazo, evidência). Conciliação "faturamento = escrituração = PGDAS-D = contábil" lendo `documento_fiscal`, `apuracao` e `guia` | P8 |
| **F8** | **Auditoria de NFS-e** (Horizonte) | `motor_fiscal.auditar_retencoes()`: confronta o informado na nota (já no banco) com o recálculo pela IN RFB nº 1.234/2012, Anexo I (alíquotas em `parametro_legal`) e pela LC 116/2003 (item da lista, local do ISS). Papel de trabalho em `erp.auditoria_folha`, reaproveitada com um `tipo_registro` novo (ou tabela irmã, se o executor preferir). Conclusão com o valor líquido calculado pelo motor | P9 |
| **5** | **Conformidade, premissas e IA** (tela existente) | `consulta_normativa`, `diario_ia` e `criterio_conformidade` com `dossie='D3'`: riscos, 3 dúvidas para validação, fontes | P10 |
| **6** | **Emissão Dossiê 3** (tela existente) | `emissor_dossie3.py` (cópia enxuta do D2), documentos abaixo | todos |

### Documentos do D3 (gerados do banco)

| Nº | Documento | Fonte principal |
|---|---|---|
| 00 | Índice geral e matriz de produtos (P1–P10) | todos |
| 01 | Fluxo do setor fiscal e tabela de obrigações do Simples Nacional | F2 |
| 02 | Parametrização fiscal da empresa (checklist) | F1 |
| 03 | Ficha do produto e resposta ao chamado do TI (4 operações) | F3 |
| 04 | Leitura comentada da NF-e de entrada de importação | F4 |
| 05 | Tributos na importação direta: memória de cálculo e conferência com a DI | F5 |
| 06 | Tributos nas vendas e comparativo de regimes (Carta dos Sócios) | F6 |
| 07 | Fechamento fiscal do período: roteiro, conciliações e divergências | F7 |
| 08 | Auditoria da NFS-e (Horizonte): papel de trabalho e conclusão | F8 |
| 09 | Premissas, riscos, dúvidas para validação e fontes oficiais | 5 |
| 10 | Declaração de uso de IA | 5 |
| — | Planilha `.xlsx` com fórmulas vivas (importação, vendas, retenções) | F5, F6, F8 |

## 4. Mudanças no banco (migração `011_d3_setor_fiscal.sql`, idempotente)

- `DOSSIES_VALIDOS` passa a incluir `D3` (código); `erp.dossie` D3 ganha `empresa_id = 1` (Rota Sul) e competência a decidir (§6).
- `erp.parametro_legal.categoria`: novas categorias fiscais (`ii`, `ipi`, `pis_cofins_imp`, `icms`, `icms_st_mva`, `pis_cofins_monofasico`, `simples_anexo_i`, `retencao_federal_in1234`, `iss`).
- `erp.documento_secao.documento`: valores `d3_00_indice` … `d3_10_ia`.
- `auditoria.criterio_conformidade.matriz`: valores `d3_p1` … `d3_p10`.
- Colunas novas (nullable) em `erp.estabelecimento` e `erp.produto` (F1, F3).
- Tabelas novas, só onde não há equivalente: `erp.obrigacao_fiscal`, `erp.regra_operacao`, `erp.fechamento_fiscal_etapa`. Todas com o padrão de quarentena (`origem_registro`, `status_validacao`, `justificativa_contadora`).
- Sem dados na migração: o conteúdo entra por tela ou por SQL revisado pela usuária.

## 5. Fases (ordem de execução)

| Fase | Entrega | Depende de |
|---|---|---|
| **0. Régua e escopo** | Critérios D3 (P1–P10) a partir da §1, por SQL revisado; decisões da §6 registradas | decisões da usuária |
| **1. Esqueleto** | Contexto D3 no menu, migração 011, emissor D3 vazio com índice | Fase 0 |
| **2. Auditoria da NFS-e (F8)** | Motor de retenções + tela + Doc 08. **Primeiro porque é o único produto 100% novo e autocontido**, e os dados já estão no banco | Fase 1 |
| **3. Cadastro (F1, F3)** | Parametrização da empresa e ficha do produto com as 4 operações + Docs 02 e 03 | Fase 1 |
| **4. Cálculos (F5, F6)** | Motor fiscal de importação e vendas, planilha viva, conferência com as DIs + Docs 05 e 06 | F5: extração das DIs corrigida; F6: decisões §6 #1 e #2 (ver `planos_d3/00_REVISAO_CLAUDE.md`) |
| **5. Documentos e fluxo (F2, F4)** | Obrigações, fluxograma e leitura comentada da NF-e + Docs 01 e 04 | Fase 3 |
| **6. Fechamento (F7)** | Roteiro de 7 passos e conciliação + Doc 07 | Fases 4 e 5 |
| **7. Sustentação e emissão** | Premissas, riscos, dúvidas, IA, notas V2 da régua, Docs 00, 09 e 10; emissão | todas |

Cada fase segue o ciclo do D2: código em branch → prévia na Vercel (só leitura) → merge com ok → SQL de dados revisado e rodado pela usuária → conferência na tela → homologação → registro no arquivo de revisão do D3.

**Prazo:** 14/12 para o D3 e o D4 juntos. Se não houver tempo para tudo, o corte proposto é: Fases 0–4 e 7 completas (P3, P4, P6, P7, P9, P10); P1, P2, P5 e P8 entram com tela e documento mais simples.

## 6. Decisões da usuária (antes da Fase 0)

1. **Parecer de regime tributário e reforma (Simples × Presumido × Real, CBS/IBS 2026–2027):** fica no D3 (dentro do P7) ou vai para o D4 (a atividade `Atividade_Dossie4_Doc1_SN_Reforma_Tributaria` trata do tema)?
2. **Meia Ponte Pneus:** a Carta dos Sócios revela a operação paralela e as DIs do acervo são da Meia Ponte. No D3 ela entra só como **achado e risco**, com o tratamento ético e societário ficando para o D4, ou já como cenário de cálculo?
3. **Competência do fechamento (F7):** 09/2026 (continuidade com a folha do D2, mas sem documentos fiscais da Rota Sul no acervo) ou um mês com documentos no banco (jan–ago/2026, Meia Ponte/D4)?
4. **Produto da ficha (F3):** o pneu 90/90-18 do chamado do TI (o que a aula pede), com a câmara de ar como segundo produto opcional? A 1ª versão usou só a câmara.
5. **Executor:** a Claude implementa direto, ou o plano vai para o Gemini (Antigravity) executar com revisão da Claude, como no D2?

## 7. Riscos

- **Tempo:** o D3 e o D4 até 14/12. A Fase 2 (NFS-e) e o corte da §5 protegem o essencial.
- **Alíquotas e códigos (TEC, TIPI, CEST, MVA de GO, IN 1.234):** cada valor entra como parâmetro com fonte oficial e data de consulta. Sem fonte, fica como premissa pendente e não como número homologado.
- **Dados do D4 no D3:** os documentos fiscais do acervo pertencem ao D4. O D3 os **consulta**, sem alterar, para não criar retrabalho no D4.
- **Duas "Rota Sul" no cadastro (empresas 1 e 2):** manter as duas e tratar a divergência como achado do caso.
