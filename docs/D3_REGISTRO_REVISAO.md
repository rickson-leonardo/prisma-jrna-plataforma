# Dossiê 3 — Registro de revisão

Diário das correções, melhorias e decisões da revisão do D3, estação por estação.
Cada linha diz o que mudou, por quê e qual SQL aplicou a mudança (`docs/revisao_d3_sql/`).

## Como ler

- **Fictício**: dado que o caso não informa e que o grupo criou. Todo dado fictício também vira premissa no banco (Doc 09).
- **Pendente**: fica aberto de propósito. É um risco ou uma informação a pedir ao cliente.
- **Homologado**: conferido e aprovado pela RT (Nathalia Peres Araujo, CRC-DF 025.431/O-7). O CRC-DF 004.821/O-2 é o registro da empresa, a PRISMA JRNA.

## Linha do tempo

| Data | Etapa | O que foi feito | SQL / commit |
|---|---|---|---|
| 05/12/2026 | Deploy #1 | Migração 011 (tabelas fiscais do D3) e F8 (auditoria da NFS-e da Horizonte) | `011_d3_setor_fiscal.sql`, `01_f8_nfse_horizonte.sql`; merge `659c181` |
| 05/12/2026 | Deploys #2–#7 | Estações F1–F7, Docs 00–10, planilha, régua P1–P10 | `02` a `07`; merge `f4de736` |
| 05/12/2026 | Revisão F1 | Ficha fiscal da matriz e da filial fechada (ver abaixo) | `08_revisao_f1.sql` |
| 05/12/2026 | Revisão F1 | Item de CNAEs fechado pela 3ª Alteração Contratual (fictícia) | `09_revisao_f1_cnaes.sql` (rodar depois do `08`) |
| 05/12/2026 | Revisão F3 | Ficha do pneu, câmara de ar e 4 operações do chamado do TI | `10_revisao_f3.sql` |
| 05/12/2026 | Revisão F4 | Leitura comentada das 4 NF-e de importação (28 anotações + conclusão do Doc 04) | `11_revisao_f4.sql` |
| 05/12/2026 | Sustentação P10 | Riscos, dúvidas, premissas PR-D3-03/04 e diário de IA atualizados | `17_sustentacao_p10.sql` |
| 05/12/2026 | Revisão F7 | Conciliação por tributo (motor × declarado × pago) na página e no Doc 07 | código; roteiro depois do SQL 15 |
| 05/12/2026 | Revisão F8 | Auditoria da NFS-e revisada e homologada; conclusão do Doc 08 | `16_revisao_f8.sql` |
| 05/12/2026 | Revisão F2 | Inventário de obrigações revisto com os achados da F6 (IPI, DIFAL, PGDAS-D, GNRE-ST) | `14_revisao_f2.sql` |
| 05/12/2026 | Revisão F6 | Motor de vendas (Anexo II, ST por item, IPI), página F6.3–F6.5 | migração `013_nfe_destino.sql` + `13_parametros_f6.sql` |
| 05/12/2026 | Revisão F5 | Despesas aduaneiras por DI no motor; alíquotas homologadas; PIS/Cofins de pneus pela lei vigente (cenário B) | migração `012_di_despesas_aduaneiras.sql` + `12_revisao_f5.sql` |
| 05/12/2026 | Revisão F7 e régua | Roteiro de 02/2026 e autoavaliação P1–P10 | `18_revisao_f7.sql`, `19_regua_p1_p10.sql` |
| 06/12/2026 | MVA pela lei | MVA do pneu de moto 60%; 36 itens homologados (D3 todo homologado) | `20_mva_lei_e_homologacao.sql` |
| 06/12/2026 | Planilha | Planilha alinhada aos Docs 05 e 06: despesas aduaneiras no ICMS, Anexo II e aba ICMS_ST | código; commit `e660bf7` |
| 06/12/2026 | PDFs (Fase A) | Texto de abertura antes das tabelas e conclusão depois; fontes em linguagem de documento | código; commit `73fa006` |
| 06/12/2026 | Textos (Fase B) | 43 seções de objetivo, método, análise e conclusão nos Docs 00 a 10 | `21` a `24`; commit `711a3c1` |
| 06/12/2026 | Planilha (Fase C) | Abas Estrutura_Tributaria e Simulacao_Produto no formato do modelo do professor | código; commit `4081f8e` |
| 06/12/2026 | Correções (Fase D) | CRC da aprovadora nos cadastros do D3; correções do chamado do TI no Doc 03; justificativa do F-04 | `25_fase_d_crc_doc03_regua.sql` |
| 06/12/2026 | Homologação | 43 seções de texto e o F-04 homologados pela RT; D3 sem pendências (47 seções homologadas) | `26_homologa_textos.sql` |
| 06/12/2026 | Emissão | Docs 00 a 10 e planilha emitidos de novo e numerados na pasta de entrega | — |

## Ordem de trabalho (por dependência, não pela numeração)

1. F1 Parametrização (P3, Doc 02) ✅
2. F3 Produto e chamado do TI (P4, Doc 03) ✅
3. F4 NF-e de importação (P5, Doc 04) ✅
4. F5 Tributos na importação (P6, Doc 05) ✅
5. F6 Vendas e Simples (P7, Doc 06) ✅
6. F2 Obrigações e fluxo (P1 + P2, Doc 01): depende de saber quais operações geram tributo ✅
7. F7 Fechamento de 02/2026 (P8, Doc 07): consolida F4–F6 ✅
8. F8 Auditoria da NFS-e (P9, Doc 08): independente ✅
9. Sustentação (P10, Docs 09, 10 e 00) ✅
10. Régua P1–P10 e emissão do pacote ✅

## Dados fictícios criados

| Dado | Matriz (Goiânia-GO) | Filial (Itajaí-SC) | Regra de formato |
|---|---|---|---|
| Inscrição estadual | 10.987.654-7 | 255.123.485 | 9 dígitos, dígito verificador módulo 11 (GO começa com 10, 11 ou 20–29) |
| Inscrição municipal | CAE 2.468.135-0 | 87.654 | Formato livre de cada prefeitura |
| Credenciamento NF-e | Credenciada na SEFAZ-GO | Credenciada na SEFAZ-SC | — |
| Certificado digital | e-CNPJ A1, válido até 30/09/2027 | (o mesmo, CNPJ raiz) | A1 vale 1 ano |
| Radar (Siscomex) | Limitada (até US$ 150 mil por semestre) | Não se aplica (habilitação é do CNPJ raiz) | IN RFB 1.984/2020 |
| 3ª Alteração Contratual | Arquivada na JUCEG em 16/10/2026; exclui 4541-2/01, 4541-2/03 e 4511-1/02 (matriz fica com 15 CNAEs) | Filial fica com 14 CNAEs | Cumpre a R-01 do D2 (prazo 20/10/2026) |

Premissas no banco: **PR-D3-01** (`cons:d3:f1:q09`, cadastro) e **PR-D3-02** (`cons:d3:f1:q10`, 3ª Alteração).

## Estações

### F1 — Parametrização fiscal (`08_revisao_f1.sql`)

- **Confirmado (vem do D2, já homologado):** Simples Nacional, porte EPP desde 01/01/2026, CRT 1, CNAE principal 4530-7/02.
- **CRT 1 conferido:** a receita de 12 meses (R$ 2.878.147,98) está abaixo do sublimite de R$ 3,6 milhões (LC 123/2006, arts. 13-A e 19).
- **Criado (fictício):** IE, IM, NF-e, certificado e Radar (tabela acima).
- **Controle de alteração:** responsável Grupo G07; aprovadora a RT. Vigência desde 01/01/2026.
- **CNAEs × Simples (resolvido com o `09`):** o D2 achou CNAEs de motocicletas e automóveis sob "importação", o que a LC 123/2006 (art. 17, VIII) proíbe no Simples, e recomendou excluí-los na 3ª Alteração até 20/10/2026 (R-01). No D3 assumimos que a alteração foi feita em 16/10/2026 (PR-D3-02). Para jan–out/2026 o risco é baixo: a proibição vale para quem *exerce* a importação de motos, e as 4 DIs do caso só trazem pneus e câmaras. O D2 não foi alterado (está congelado).
- **Status:** matriz e filial homologadas, sem itens pendentes.

### F2 — Obrigações (`14_revisao_f2.sql`)

Revisão do inventário com o que a F6 mostrou. Só texto e aplicabilidade; nenhum valor calculado.

- **DARF de IPI:** passa a "não se aplica". No Simples, o IPI da revenda está no DAS (Anexo II), e o IPI da importação é pago na DI. Os DARFs pagos são indevidos (V-03).
- **DIFAL:** passa a "não se aplica" ao optante remetente. O valor pago é indébito (V-04). _Fonte corrigida em 06/12 (SQL 20): a liminar da ADI 5464 (2016) foi absorvida pelo julgamento de 2021 (ADI 5469 e Tema 1093), que declarou a cláusula nona do Conv. 93/2015 inconstitucional desde 2016; a LC 190/2022 não tratou do Simples. Risco: há estados que cobram._
- **PGDAS-D:** acrescenta a segregação da revenda de importados no Anexo II (V-03).
- **GNRE-ST:** acrescenta os achados V-01 (MVA errada e MVA ajustada) e V-02 (ST não retida para o ES).
- **EFD ICMS/IPI:** dispensada enquanto a receita ficar abaixo do sublimite.
- **Nova:** Livro Registro de Entradas (Res. CGSN 140/2018, art. 63, III).
- **DeSTDA:** continua em vigor em 2026 (conferido).
- As outras 9 obrigações são homologadas como estão.

### F3 — Produto e chamado do TI (`10_revisao_f3.sql`)

Fonte conferida em 05/12/2026: Convênio ICMS 142/2018 (CONFAZ), Anexo XVI e cláusula nona.

- **Pneu PN-9018:** NCM 4011.40.00 (pneu novo de borracha para moto), CEST 16.003.00, origem 1 (importação direta), unidade UN, GTIN "SEM GTIN" (valor aceito pela NF-e quando o produto não tem código de barras; não é dado fictício). Homologado.
- **Câmara CA-18:** a divergência de CEST foi resolvida. O correto é 16.008.00 (câmaras de ar); o 16.006.00 da versão 1 é "pneus recauchutados". Homologada.
- **Operações (resposta ao TI):**

| Operação | CFOP | CSOSN | ST? | Por quê |
|---|---|---|---|---|
| Importação direta | 3.102 | 900 | Não | Compra no exterior para revenda; tributos pagos no desembaraço |
| Venda em GO | 5.403 | 202 | Sim | Importador é o substituto do ICMS-ST de pneus |
| Venda GO → SC | 6.403 | 202 | Sim | Depende de acordo GO–SC (Conv. 85/1993); DIFAL se o comprador não for contribuinte |
| Transferência GO → SC | 6.409 | 400 | **Não** | Sem ICMS (ADC 49, LC 204/2023) e sem ST (Conv. 142/2018, cláusula nona, II) |

- **Correções em relação à proposta inicial:** a transferência estava marcada com ST (errado, a filial não é varejista); CSOSN da transferência 900 → 400; CSOSN das vendas 201 → 202 (o comprador revende sob ST e não usa crédito); CSTs de PIS/Cofins e IPI preenchidos (98/49 na entrada, 99 nas saídas).
- **Fixo × muda × pesquisar:** fixo = descrição, NCM, CEST, origem, unidade; muda por operação = CFOP, CSOSN, ST, UF de destino; ainda exige pesquisa = acordo de ST GO–SC e MVA (F6).

### F4 — NF-e de importação (`11_revisao_f4.sql`)

As 4 NF-e de entrada de importação (Meia Ponte, 2026) foram conferidas por script contra 5 documentos de cada importação: NF-e, extrato da DI, débito da DI, AFRMM e DARE de ICMS (com comprovantes). Script de conferência: `docs/revisao_d3_sql/conferir_importacoes.py` (só leitura dos PDFs).

- **Conferem nas 4:** itens × totais × DI; II, IPI, PIS e Cofins recalculados por adição; débito Siscomex; AFRMM (25% do frete); DARE = nota = valor pago; total da nota.
- **NF-01:** base do ICMS-importação sem PIS/Cofins-importação nas 4 notas (LC 87/1996, art. 13, V, "e"). A própria guia avisa: "premissa a confirmar". Impacto: R$ 29.756,91.
- **NF-02:** nota de junho com alíquota de 17%; Goiás usa 19% desde 01/04/2024 (Lei estadual 22.460/2023; a SEFAZ-GO fiscaliza isso na "Malha 118"). Impacto: R$ 8.938,50.
- **Total de ICMS-importação a menor: R$ 38.695,41** (pago 340.004,80 × devido 378.700,21).

| DI | Data | Alíquota | Pago | Devido | Diferença |
|---|---|---|---|---|---|
| 26/0001505-3 | 13/02 | 19% | 83.515,64 | 90.635,21 | 7.119,57 |
| 26/0001562-4 | 22/04 | 19% | 78.115,81 | 84.758,17 | 6.642,36 |
| 26/0001585-5 | 23/06 | 17% | 61.541,58 | 76.457,18 | 14.915,60 |
| 26/0001619-6 | 19/08 | 19% | 116.831,77 | 126.849,65 | 10.017,88 |

- **NF-03:** a nota prevê crédito de IPI; optante do Simples não se credita (LC 123/2006, art. 23). O DARF de IPI também diz "premissa a confirmar (ver gabarito)" — tema da F6/P10.
- **NF-04:** cadastro diz origem "Singapura/China"; o exportador das 4 DIs é da Índia (e a Carta dos Sócios confirma).
- **NF-05:** pneu PN-8018 sem ficha de produto. **NF-06:** R$ 0,01 de rateio por item (imaterial).
- **Limitação dos dados extraídos:** o campo "número" guarda o número da DI e os itens não têm CFOP/CST no banco. Não alteramos os dados; está explicado nas anotações.
- **Para a F5:** o motor da F5 deve chegar nos mesmos valores devidos; conferir lá.

### F5 — Tributos na importação (migração `012` + `12_revisao_f5.sql`)

Regra adotada: o banco guarda só **dados de entrada** (valores dos documentos e alíquotas da lei). Base, tributos devidos e diferenças saem do motor (`motor_fiscal.conferir_di`) na página e no PDF. Nenhum valor calculado é digitado.

- **Lacuna corrigida no sistema:** a tela passava uma lista vazia de despesas ao motor. Agora `erp.di` guarda IOF, Siscomex e AFRMM de cada DI (migração 012), e `repo_d3.py` os envia ao motor (LC 87/1996, art. 13, V, "e").
- **Conferência do motor:** com as alíquotas da DI, o motor chega nos mesmos valores da F4 (script `docs/revisao_d3_sql/simular_f5.py`).
- **II e IPI:** 14,40%/16,00% e 15,00%/9,75% conferem com a TEC/TIPI. Homologados.
- **IMP-01 (novo):** pneus (40.11) e câmaras (40.13) têm PIS/Cofins-importação de **2,68% e 12,35%** (Lei 10.865/2004, art. 8º, § 5º, redação da Lei 13.137/2015). As DIs usaram 2,00% e 9,50% (texto original de 2004). Decisão do grupo: **cenário B**, recalcular pela lei vigente. Parâmetros atualizados e homologados.
- **IMP-02:** com PIS/Cofins corretos, a base e o ICMS-importação devido sobem além do que a F4 apontou. A F4 continua válida como leitura da nota; a F5 é o recálculo pela lei.
- **ICMS GO:** 19% (Lei 22.460/2023), também para junho.
- **Observação:** há antidumping sobre pneus de moto da China, Tailândia e Vietnã; as DIs são de origem Índia, mas o cadastro diz "Singapura/China" (reforça o NF-04).
- **Doc 05:** conclusão `sec:d3:05:conclusao`, sem números digitados.

### F6 — Vendas e Simples (migração `013` + `13_parametros_f6.sql`)

Fonte dos números abaixo: scripts `conferir_vendas.py` e `analisar_f6.py`, que leem as 183 NF-e de venda em PDF. Na plataforma, os mesmos valores saem do motor (`conferir_das`, `conferir_st_vendas`, `conferir_ipi_vendas`).

- **Receita:** a receita das NF-e é igual à do PGDAS-D de jan. a jul. O DAS pelo Anexo I é igual ao declarado (R$ 186.359,07).
- **V-01 (revisto em 06/12, SQL 20):** ICMS-ST retido **a menor**, R$ 75.502,11 (devido pela lei − destacado nas notas com ST). Dois erros do caso:
  - as notas partem da MVA de 32%, que na tabela legal é a de pneus de caminhão e ônibus (CEST 16.002.00); para pneu de moto (16.003.00) a lei dá **60%** (RCTE-GO, Anexo VIII, Ap. II, item 3.0, Decreto 10.799/2025; RICMS-MG/2023, Anexo VII, Parte 2). Câmara de ar: 45%, igual às notas;
  - 65 NF-e interestaduais aplicaram MVA ajustada (DF 58,4%, ES 52,67%, MG 54,54%, todas a partir de 32%); o optante usa a MVA original (Conv. ICMS 142/2018, cl. 11ª, § 1º).
  - A primeira versão (32% como premissa, "ST a maior R$ 46.170,64") foi descartada: o grupo decidiu seguir a lei porque o caso tem erros propositais. DF e ES não foram conferidos na legislação local (mesmo convênio 102/2017).
- **V-02:** ST não retida nas NF 3273 e 3278 (ES), R$ 5.664,40 com a MVA da lei (era R$ 4.671,42 com 32%).
- **V-03:** IPI recolhido por DARF com crédito da DI (R$ 169.136,88 de jan. a jul.). Um optante não tem crédito (LC 123/2006, art. 23). Com a revenda de importados no Anexo II (importador equiparado a industrial), o DAS fica R$ 10.007,91 maior.
- **V-04:** DIFAL de R$ 912,75 pago para não contribuinte: indevido para o optante (STF, ADI 5469 e Tema 1093), com risco de cobrança estadual.
- **V-05:** problemas formais: CFOP 6.404 nas NF-e de MG de junho, CST 04 e razão social com "ME" com RBT12 acima de R$ 360 mil.
- **Decisão:** V-01 a V-05 entram no Doc 06 como achados oficiais.
- **Sistema:** Anexo II no motor; DAS segregado; ST por item; IPI destacado × DI × DARF. A página F6 tem as Tabelas F6.3 a F6.5. A migração 013 grava a UF e o indicador de IE do destino. Os parâmetros `icms_st` (MVA por NCM, alíquota interna por UF, 4% interestadual) foram homologados no SQL 20.
- **Bloqueio resolvido:** as 183 NF-e de venda estavam gravadas na empresa errada (erro de importação E-01). O SQL 15 (abaixo) corrigiu, e as Tabelas F6.3 a F6.5 passaram a aparecer.

### Correção da importação de dados (validação em segundo plano)

Uma conferência por script achou erros da importação antiga (feita com extração por modelo). O Gemini compara cada PDF do acervo com o banco, lote por lote (`docs/revisao_d3_sql/validacao/`), e escreve só relatórios. As correções saem juntas num SQL 15, depois dos relatórios. Nada do D2 é alterado (D2 finalizado): só o que o D3 e o D4 usam.

- **E-01:** 183 NF-e de venda de Goiânia (e 183 transações) gravadas na Rota Sul; o certo é a Meia Ponte. Causa: `sistema/normalizacao/operacoes.py` só reconhece o prefixo "G".
- **E-02:** 8 NF-e de compra de Goiânia com a Meia Ponte como emitente.
- **E-03/E-04:** 123 PIX/TED recebidos e 32 enviados com a própria empresa como contraparte.
- **E-05/E-06:** 40 recibos de aluguel e 8 de autônomo com o pagador no lugar do beneficiário.
- **E-07:** CNPJ da filial no cadastro é 0002-71; os documentos dizem 0002-77 (`sistema/normalizacao/entidades.py`).
- **E-08:** nomes de pessoa com CNPJ, endereço ou "(fictitious)".
- **Correção na raiz (código):** `sistema/extracao/motor.py` passa a ler o prefixo "NF" como "G" (as 183 NF-e estão todas na pasta de Goiânia), e `entidades.py` usa o CNPJ 0002-77 (nenhum PDF do D3 ou do D4 tem 0002-71). As trocas de partes (E-02 a E-06) dependem do layout de cada modelo e ficam só no SQL 15: a plataforma é a fonte de verdade e não há reimportação prevista.
- **Achados do validador (lote raiz):** desconto comercial gravado como item positivo nas NF-e; tributos informativos da fatura de energia gravados como itens; NFS-e sem valor e sem itens; invoice em USD no campo em centavos de R$; banco no lugar do exportador no câmbio.
- **SQL 15 (`15_correcao_importacao.sql`, gerado por `gerar_sql15.py`):** lê os PDFs (`contraparte_pdf.py`, `conferir_vendas.py`) e não digita valor. Cada regra vale para o acervo inteiro, não só para o PDF que o validador apontou. Cada seção confere a contagem antes e depois; se não bater, nada é gravado. Seções:
  - G01: 183 NF-e de venda e suas transações para a Meia Ponte, com UF e indicador de IE do destino.
  - E-07/G03: CNPJ da filial 0002-77; nome da pessoa da filial; 48 TED entre matriz e filial com a contraparte.
  - G04: contraparte de comprovantes (686 PDFs lidos; só muda o que apontava para a própria empresa) e beneficiário de recibos (83).
  - G03: emitente e destinatário de 71 faturas e NF-e de compra/entrada de importação.
  - G06: 174 descontos comerciais viram a linha "(–) Desconto comercial", negativa, como no PDF.
  - G07: saem os 111 itens que eram tributos informativos de 37 faturas.
  - G11: 29 NFS-e do despachante ganham a linha de reembolso e o total do PDF; 8 boletos de aluguel de Goiânia ganham o valor.
  - G05: exportador dos 33 contratos de câmbio (era o banco no exterior).
  - G08: nomes de locadoras e exportadores sem CNPJ e endereço.
  - G10: número da fatura de telefone (vazio, como o PDF) e da NF-e de entrada (número da DI sem espaço).
- **Decisões do SQL 15:**
  - Pessoas que os PDFs mostram e o cadastro não tinha (Secretarias da Fazenda, Receita, Banco Meridional, Meridional Pagamentos, Sistema Mercante, um cliente e um autônomo) entram como `acervo_sigaa`.
  - Ficam como estão: 14 comprovantes de DAS (o PDF não traz órgão); depósitos em espécie (a própria empresa deposita); número da fatura de energia (a UC é a única identificação que a fatura traz).
  - Falsos positivos do validador: contrato de crédito, tributos da DI (`di_adicao`), apuração por empresa, invoice em USD (a coluna `moeda` diz USD), taxa de câmbio em texto (o número fica em `taxa_micro`), número de recibo/memorando/invoice (o campo é a referência do extrato).
  - Fica como informação: a NF-e de entrada de importação não tem ICMS-importação e IOF por item (G12); a F5 calcula pela DI.
- **SQL 15 aplicado em 05/12/2026.** Conferido pelo banco: todas as seções gravadas. (Uma segunda execução no editor deu "relation g01_nfe does not exist" e não gravou nada; o SQL 15 não pode ser rodado de novo.)
- **SQL 15b (`15b_correcao_importacao.sql`, gerado por `gerar_sql15b.py`):** o que o SQL 15 não cobriu. Mesmo padrão (valores lidos dos PDFs, contagens conferidas).
  - G13: data de emissão das 6 NF-e de compra da Rota Sul (estavam com a data do pagamento; o PDF traz a emissão 1 a 3 dias antes). As 8 de Goiânia já batem e não mudam.
  - CCB-2025-2221: o comprovante de liberação passa a ter como outra parte a sócia Helena Duarte Lima (emitente da CCB; o crédito entrou na conta da empresa por ordem dela). O contrato ganha o número da CCB (tinha o texto da conta pessoal) e a data de emissão 16/04/2025 (tinha a da liberação).
  - O CPF fictício da Helena na CCB é o mesmo da Tereza (Goiânia); por isso a pessoa é ligada pela chave do nome.
  - Falso positivo novo (G93): `erp.di` não tem coluna de exportador; o exportador fica na NF-e de entrada e no câmbio.
  - Ponto contábil para o D4 (não é correção de dado): a CCB é dívida pessoal da sócia, mas `erp.contrato_credito` está na empresa Rota Sul. A forma de contabilizar o ingresso (mútuo da sócia × empréstimo bancário da empresa) fica para a análise do D4.
- **SQL 15b aplicado em 05/12/2026.** Conferido pelo banco: as 14 datas batem com os PDFs, a liberação aponta para a Helena e o contrato tem número e data da CCB. De novo, uma segunda execução no editor deu "relation ... does not exist" sem gravar nada.
- **Próximo (SQL 15c), se o validador achar tipo novo de erro nos lotes da Rota Sul:** começa com uma trava que para com "já aplicado" se for rodado outra vez.

### F7 — Fechamento de 02/2026 (`18_revisao_f7.sql`)

- **Sistema:** a página e o Doc 07 ganharam a conciliação por tributo da competência: devido pelo motor (F5 e F6) × declarado ou destacado × pago (guia). A tabela não recalcula nada: lê os resultados das estações.
- **Roteiro de 02/2026 (textos sem números; os valores saem do motor):**

| Passo | Situação | Principal |
|---|---|---|
| 1 Cadastro | com divergência | NF-04 (origem Índia × "Singapura/China"), NF-05, V-05 ("ME") |
| 2 Documentos | concluída | todos os documentos e comprovantes do mês no acervo |
| 3 Faturamento | concluída | NF-e = PGDAS-D; conciliação bancária fica para o D4 |
| 4 Apuração | com divergência | Tributos federais e ICMS da DI a menor (IMP-01, NF-01, IMP-02); DAS sem Anexo II (V-03); ST a menor pela MVA errada (V-01) |
| 5 Declarações | com divergência | PGDAS-D a retificar; DeSTDA sem recibo no acervo |
| 6 Guias | com divergência | todas pagas e abaixo do devido; sem DARF de IPI em 02/2026 porque usou o crédito do IPI da DI |
| 7 Evidências | em andamento | faltam retificações e guias complementares |

- **Achados novos da revisão do acervo:** (a) não há DARF de IPI de 02/2026 porque a empresa usou como crédito o IPI pago na DI de 13/02, que cobriu o IPI destacado nas vendas do mês; a sobra do crédito foi usada em março (Tabela F6.5). O optante não tem esse crédito (LC 123/2006, art. 23), e pela posição do grupo o IPI da revenda vai para o DAS (V-03). _Correção em 05/12: a primeira versão do SQL 18 dizia só "quebra de padrão"; o texto dos passos 4 e 6 é corrigido no SQL 20._ (b) não há recibo de DeSTDA em nenhum mês, mas o inventário (F2) diz que ela é obrigatória.
- V-02 (NF 3273/3278, maio) e V-05 CFOP (junho) não são de fevereiro e não entram no roteiro.
- Os 7 passos foram homologados pela RT no SQL 20.

### F8 — Auditoria da NFS-e (`16_revisao_f8.sql`)

- **Fontes:** enunciado e DANFSe (pasta `D3/`), LC 116/2003, IN RFB 1.234/2012 (Anexo I, redação da IN 1.540/2015) e tabela de códigos nacionais da NFS-e.
- **As três inconsistências do caso:** código 07.02.01 (obra) em vez de 07.03.02 (projetos de engenharia); ISS atribuído a Brasília e retido pelo tomador, quando é devido em Goiânia, pela regra geral; IRRF de 1,5% em vez da alíquota do Anexo I (código 6190, total de 9,45%).
- **Motor:** recalcula as retenções e o líquido; a conclusão é "não validado". CSLL, Cofins e PIS/Pasep da nota estão certos.
- **Ajuste:** o subitem nacional, antes "a confirmar", passa a 07.03.02 (o 07.03.01 é de planos diretores e estudos).
- Parâmetros, premissas, papel de trabalho e achados homologados. Conclusão do Doc 08 (`sec:d3:08:conclusao`) sem valores digitados.

### Sustentação P10 — Docs 09 e 10 (`17_sustentacao_p10.sql`)

- **Riscos:** o Risco 1 (Meia Ponte e mesmos sócios) fica para o D4. O Risco 2 (ST interestadual sem inscrição) foi confirmado na F6 (V-01 e V-02).
- **Dúvidas, com a posição do grupo e abertas para o professor:**
  - IPI: dentro do DAS, no Anexo II; o DARF é indevido.
  - Monofásico do importador optante: o motor ainda não tira PIS/Cofins do DAS.
  - Transferência GO → SC: sem ICMS e sem ST.
- **Premissas novas:** PR-D3-03 (cenário B do PIS/Cofins-importação) e PR-D3-04 (MVA e alíquotas lidas nas NF-e do caso).
- **Diário de IA:** registrado o validador Gemini (PDF × banco), com a regra de revisão humana e a de "nenhum valor digitado".

### Régua P1–P10

Autoavaliação dos 19 critérios (`19_regua_p1_p10.sql`), na escala 0–4 do D2. Não há devolutiva do D3: é a nota do grupo sobre os documentos emitidos.

| Produto | Critérios | Nota | Lacuna |
|---|---|---|---|
| P1 Fluxo | F-01, F-02 | 4, 4 | — |
| P2 Obrigações | F-03, F-04 | 4, 4 | — (DIFAL resolvido no SQL 20; justificativa do F-04 atualizada no SQL 25) |
| P3 Parametrização | F-05, F-06 | 4, 4 | — |
| P4 Produto e TI | F-07, F-08 | 4, 4 | — |
| P5 NF-e de entrada | F-09 | 4 | — |
| P6 Importação | F-10, F-11 | 4, 4 | — |
| P7 Vendas | F-12, F-13 | 3, 3 | PIS/Cofins monofásico é dúvida aberta; o motor não o tira do DAS |
| P8 Fechamento | F-14, F-15 | 3, 4 | conciliação com o banco fica para o D4 |
| P9 NFS-e | F-16, F-17 | 4, 4 | — |
| P10 Sustentação | F-18, F-19 | 4, 4 | — |

- As 19 notas foram homologadas pela RT no SQL 20.
- Para virar 4 em P7: fechar a Dúvida 2 (monofásico) e levar a segregação ao motor. Em P8: conciliar o extrato no D4.

### SQL 20 — MVA pela lei e homologação (`20_mva_lei_e_homologacao.sql`)

- MVA do pneu de moto 32% → 60% (ver V-01); o motor recalcula F6.4 e F7.3 sozinho.
- DIFAL com a fonte certa; PR-D3-04 revista (MVA da lei, não da nota); Risco 2 corrigido; passos 4 e 6 da F7 corrigidos.
- Conclusão do Doc 06 (`sec:d3:06:conclusao`) com V-01 a V-05, sem valores digitados.
- Homologa os 36 itens pendentes do D3: 7 parâmetros, 1 obrigação, 2 dúvidas, 7 passos e 19 notas.

### Planilha de memória de cálculo (commit `e660bf7`)

A conferência final do pacote mostrou que a planilha estava atrás dos Docs 05 e 06. Os PDFs não mudaram; só a planilha.

- **ICMS-importação:** a soma não incluía IOF, Siscomex e AFRMM de cada DI. Nova coluna "Despesas aduaneiras" na base (LC 87/1996, art. 13, V, "e"), como no motor e no Doc 05.
- **Vendas_Simples:** só tinha o Anexo I, e a diferença dava zero. Agora tem a tabela do Anexo II e as colunas receita de importados, alíquota do Anexo II, DAS segregado e diferença para o declarado (V-03).
- **Nova aba ICMS_ST:** ST de cada item das NF-e de venda (MVA original da lei, alíquota interna da UF, alíquota própria, base, devido, destacado e diferença), com os subtotais V-01 e V-02 e uma linha que confere o total com o motor.
- As contas da planilha são fórmulas; os valores de entrada vêm do banco, e nenhum resultado é digitado.

### Documentos completos e padrão visual (Fases A a D, 06/12/2026)

A comparação com o D1 e o D2 mostrou que os PDFs do D3 eram só tabelas: 4 seções de texto contra 92 no D2, páginas retrato vazias e jargão de sistema no corpo.

- **Fase A (código, `73fa006`):** o texto de abertura vai antes das tabelas e a análise e a conclusão vão depois, como pede o guia visual DMA-PRISMA. As fontes passam a falar a língua do documento ("Doc 05 · recálculo por DI"), não os nomes de tabelas do banco. Colunas de código e tema foram juntadas nos Docs 01, 07 e 08. O CSS comum do D1/D2 não mudou.
- **Fase B (SQL 21 a 24):** 43 seções novas, como `pendente_revisao`. Respondem pedidos que estavam sem resposta: "a Rota Sul cabe no Simples?" (slide 28, Doc 02), a resposta formal ao TI (Doc 03), a estrutura tributária no formato do modelo (Doc 05), os 8 itens do roteiro da NFS-e (Doc 08) e o plano de regularização de 02/2026 (Doc 07). Nenhum valor calculado foi digitado: os textos remetem às tabelas. As 4 seções já homologadas só mudaram de ordem.
- **Fase C (planilha, `4081f8e`):** abas Estrutura_Tributaria e Simulacao_Produto, como no modelo do professor ("Estrutura Tributária" e "Produto A"). A simulação usa uma unidade do PN-9018 com dados do acervo (DI 26/0001505-3 e NF-e 3.206). Os resultados são fórmulas e as alíquotas vêm de Parametros_Fiscais. A ST por unidade pela lei, comparada com a da nota, mostra o V-01 em um item. O PIS/Cofins monofásico do modelo aparece só como referência do regime normal (Dúvida 2). O modelo do professor tem dois erros, que a planilha não repete: o ICMS deixa o Siscomex fora da base e a base do IPI na venda soma a taxa do Siscomex.
- **Fase D (SQL 25):**
  - O CRC da Nathalia estava com o número da empresa (004.821/O-2) em 2 produtos e 2 estabelecimentos do D3. Foi corrigido para 025.431/O-7. No D1 e no D2 o 004.821/O-2 aparece como registro da empresa, o que está certo, e não foi tocado.
  - O texto das correções do chamado do TI (Doc 03) volta a listar as quatro correções da proposta do SQL 02: ST e CSOSN da transferência, CSOSN das vendas e CSTs.
  - A justificativa do F-04 deixa de dizer que o DIFAL está pendente.
- **Homologação (SQL 26):** a RT homologou os 43 textos (a seção revista do Doc 03 entre eles) e o F-04, cada documento com a justificativa do que foi conferido. O D3 ficou sem pendências na quarentena.
