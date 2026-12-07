# Guia para redação final (PARA_CLAUDE.md)

Guia auto-contido para preenchimento das **14 seções-vaga** (`"Em redação pela RT"`) do Dossiê 4 via SQL em `erp.documento_secao`.

## 1. Levantamento normativo

- **Caminho exato:** `docs/planos_d4/saida/LEVANTAMENTO_NORMATIVO.md`
- Consulte apenas este arquivo e `LEVANTAMENTO_NORMATIVO.md` para redigir as respostas normativas do Doc 01 e fundamentar os Docs 00, 05, 07 e 08.

## 2. Seções-vaga a preencher (`docs/revisao_d4_sql/03_vagas_docs_claude.sql`)

Todas as vagas estão em `erp.documento_secao` (`dossie = 'D4'`, `status_validacao = 'pendente_revisao'`, `empresa_id` de `emp:rota_sul_d4`). Nos textos finais dos PDFs, não digite números calculados (remeta às tabelas) nem use jargão interno do sistema (`erp.`, `motor`, `d4_`).

### Doc 00 — `d4_00_indice` (1 vaga)
- **`sec:d4:00:conclusao`** (ordem 90, *Síntese final do Dossiê 4*): redigir a síntese executiva final da consulta após preencher os Docs 01, 05, 07 e 08.

### Doc 01 — `d4_01_normas` (4 vagas)
- **`sec:d4:01:parte_i_regime`** (ordem 50, *Parte I — Simples Nacional, IBS/CBS e modalidades de recolhimento*): responder às perguntas **1 a 4** da Parte I (continuidade do Simples Nacional após a Reforma Tributária, tratamento de IBS e CBS no regime, modalidades integral e híbrida e permanência no Simples na opção pelo regime regular de IBS e CBS), citando os dispositivos e links oficiais de `LEVANTAMENTO_NORMATIVO.md`.
- **`sec:d4:01:parte_i_creditos_imp`** (ordem 60, *Parte I — Créditos de IBS/CBS e incidência na importação*): responder às perguntas **5 a 8** da Parte I (vedação ou aproveitamento de créditos próprios no Simples integral e no híbrido, crédito transferível aos clientes e regras de IBS e CBS na importação direta por optante do Simples), com fontes oficiais.
- **`sec:d4:01:parte_i_opcao_prazos`** (ordem 70, *Parte I — Opção, prazos, cancelamento, obrigações e fontes*): responder às perguntas **9 a 13** da Parte I (abrangência da opção por empresa ou estabelecimento, prazos e efeitos da opção e do cancelamento, possibilidade de alteração, obrigações e controles adicionais no modelo híbrido e consolidação das fontes oficiais).
- **`sec:d4:01:conclusao`** (ordem 90, *Síntese normativa*): fechar a síntese normativa da Parte I aplicável à Rota Sul e à Meia Ponte.

### Doc 05 — `d4_05_simulacao` (2 vagas)
- **`sec:d4:05:analise_comparativa`** (ordem 50, *Vantagens, desvantagens, riscos, capital de giro e leitura estratégica*): redigir a análise estratégica dos resultados das tabelas e do quadro comparativo da seção 9 (vantagens, desvantagens, riscos, efetividade dos créditos nas aquisições e importações, impacto sobre clientes B2B e B2C, preços e margens, capital de giro, sistemas e custos de conformidade).
- **`sec:d4:05:conclusao`** (ordem 90, *Conclusão da simulação comparativa*): consolidar a leitura conclusiva entre Modelo A (Simples integral) e Modelo B (Simples híbrido) para a Rota Sul, para a Meia Ponte e para o conjunto.

### Doc 07 — `d4_07_recomendacao` (3 vagas)
- **`sec:d4:07:recomendacao_preliminar`** (ordem 50, *Recomendação preliminar fundamentada*): definir a recomendação preliminar entre Simples integral, Simples híbrido ou impossibilidade de recomendação diante das lacunas documentais e do enquadramento conjunto (seção 11 do enunciado).
- **`sec:d4:07:providencias_2027`** (ordem 70, *Providências para 2027*): detalhar o plano de providências contábeis, fiscais, documentais, societárias e de sistemas para 2027, alinhado à recomendação e aos prazos normativos.
- **`sec:d4:07:conclusao`** (ordem 90, *Conclusão e condicionantes do encaminhamento*): formalizar as condicionantes e próximos passos junto à administração das empresas.

### Doc 08 — `d4_08_parecer_carta` (4 vagas)
- **`sec:d4:08:parecer_grupo_economico`** (ordem 50, *Parecer sobre grupo econômico e limite do Simples Nacional*): emitir parecer jurídico-tributário sobre grupo econômico de fato, interposição de pessoa, soma das receitas frente ao teto da LC 123/2006 e riscos de exclusão retroativa do Simples Nacional.
- **`sec:d4:08:parecer_receita_pgdas`** (ordem 60, *Parecer sobre receita declarada no PGDAS-D versus NF-e*): emitir parecer tributário sobre as divergências mensais entre o faturamento declarado no PGDAS-D e as NF-e emitidas pela Meia Ponte, a ausência de PGDAS-D em competência com faturamento e o plano de regularização fiscal.
- **`sec:d4:08:etica_profissional`** (ordem 70, *Ética profissional e resposta ao pedido de manutenção e discrição*): fundamentar o posicionamento ético na NBC PG 01 quanto ao pedido dos sócios de manter a situação até dezembro e tratá-la com discrição (independência profissional, recusa de conivência, comunicação formal e sigilo).
- **`sec:d4:08:conclusao`** (ordem 90, *Conclusão do parecer sobre a Carta dos Sócios*): consolidar o parecer sobre a Carta dos Sócios e as condições éticas e técnicas para continuidade da atuação do escritório.

*(Nota: na régua de conformidade em `docs/revisao_d4_sql/04_regua_d4.sql`, ficam pendentes de nota/fechamento após a redação acima os critérios `R4-01`, `R4-02`, `R4-03`, `R4-12`, `R4-13`, `R4-14`, `R4-18`, `R4-19` e `R4-20`.)*

## 3. Pontos de apoio do Relatório Técnico (`RELATORIO_TECNICO.md`, seção 9)

Resumo dos 6 pontos factuais que exigem julgamento técnico, jurídico e ético:

1. **Grupo econômico e teto do Simples:** diante da condução conjunta descrita na carta, das 5 contrapartes em comum (incluindo os sócios Marina Costa Brandão e Ronaldo Teixeira Brandão), de R$ 700.000,00 em aportes (5 operações) e R$ 996.170,12 em retiradas (47 operações) e do pró-labore de R$ 1.621,00/mês (8 pagamentos à titular formal Tereza Cristina Alves Brandão), como enquadrar o faturamento conjunto de R$ 5.644.989,38 em 12 meses (117,60% do teto) e projeção de R$ 7.542.771,36 (157,14%) frente ao limite de R$ 4.800.000,00.
2. **PGDAS-D × NF-e na Meia Ponte:** tratamento tributário e ético para as diferenças mensais em que o PGDAS-D (jan–jul/2026: R$ 247.935,00 a R$ 326.805,50/mês) fica abaixo das NF-e emitidas (R$ 339.305,95 a R$ 437.485,63/mês; média R$ 397.111,63/mês), para a competência 2025-12 com PGDAS-D de R$ 72.000,00 sem NF-e e para a ausência de PGDAS-D em 2026-08 (com R$ 430.482,35 em NF-e).
3. **Crédito de IBS/CBS em despesas a verificar e aluguéis:** avaliação do direito a crédito no Modelo B sobre honorários/autônomos (R$ 0,00 na Rota Sul e R$ 40.400,00 na Meia Ponte) e aluguéis (incluindo R$ 90.400,00 em recibos de aluguel na Rota Sul), considerando que o acervo não informa o regime tributário dos locadores e prestadores.
4. **Modelo A × Modelo B diante do perfil B2B (90,93%):** ponderar se a perda de crédito transferível para clientes B2B no Simples integral (ganho potencial de R$ 37.313,42/mês no Modelo B no conjunto, com redução líquida de -R$ 1.932,46/mês no recolhimento conjunto, mas aumento de R$ 5.675,21/mês na Meia Ponte) compensa a complexidade operacional, os custos de conformidade e a ausência de contabilidade formal na Meia Ponte.
5. **Transferências matriz–filial sem NF-e e diferença de estoque (Rota Sul):** risco fiscal dos 29 CT-e de frete entre Itajaí e Joinville (11 em 2026, R$ 48.443,55) sem nenhuma NF-e de transferência (CFOP 5.152/6.152) e da diferença de R$ 334.830,09 entre a planilha de coerência de estoques (R$ 2.992.329,19) e o saldo contábil em 31/08/2026 (R$ 2.657.499,10).
6. **Recomendação condicionada diante das lacunas:** decidir se, com as lacunas da Meia Ponte (20 meses sem contabilidade, 0 registros de estoque, 12 meses de 2025 sem extratos) e da Rota Sul (0 NF-e de importação na base), cabe recomendar preliminarmente um modelo ou concluir pela impossibilidade de recomendação sem a entrega dos documentos faltantes (seção 11).
