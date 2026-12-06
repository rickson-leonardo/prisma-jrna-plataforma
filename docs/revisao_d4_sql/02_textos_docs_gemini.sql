-- D4 · SQL 02: textos dos Docs 02, 03, 04, 06, 09, 10 e 11 (abertura antes das tabelas; análise e conclusão depois).
-- Padrão de posição: abertura com ordem < 50; leitura, análise e conclusão (analise_*, conclusao) com ordem >= 50.
-- Textos sem números monetários ou percentuais calculados digitados: remetem às tabelas produzidas automaticamente.
-- Nenhuma conclusão jurídica ou ética definitiva nos temas reservados aos Docs 07 e 08.
-- Status pendente_revisao: a RT revisa e homologa na tela, seção por seção.
-- Rodar UMA vez, após a migração 015_d4_documentos.sql. Se rodar de novo, a trava interrompe.
BEGIN;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM erp.documento_secao WHERE chave LIKE 'sec:d4:02:%') THEN
    RAISE EXCEPTION '02_textos_docs_gemini já aplicado (seções de sec:d4:02:* já existem). Não rode de novo.';
  END IF;
END $$;

INSERT INTO erp.documento_secao
  (chave, empresa_id, documento, ordem, codigo_secao, titulo, conteudo_md, origem_registro, status_validacao, dossie)
SELECT v.chave, e.id, v.documento, v.ordem, v.codigo, v.titulo, v.md, 'usuario', 'pendente_revisao', 'D4'
  FROM erp.empresa e,
  (VALUES
-- ===================== Doc 02 — Levantamento documental e enquadramento no Simples =====================
  ('sec:d4:02:objetivo', 'd4_02_enquadramento', 1, 'objetivo', 'Objetivo e escopo',
$md$Este documento apresenta o levantamento documental e a verificação quantitativa do enquadramento no Simples Nacional da **Rota Sul Importadora Ltda.** (matriz em Joinville/SC e filial em Itajaí/SC) e da **Meia Ponte Pneus e Acessórios Ltda. – ME** (Goiânia/GO), respondendo aos itens 3 e 4 da seção 10 e às perguntas **II-1 a II-3** do enunciado.

O recorte abrange o acervo recebido para o período de janeiro de 2025 a agosto de 2026, com destaque para a janela móvel de doze meses (setembro de 2025 a agosto de 2026) e para o exercício parcial de 2026 (janeiro a agosto). A análise aqui registrada é estritamente descritiva e factual; o exame jurídico sobre eventual grupo econômico e seus efeitos societários e éticos fica reservado ao **Doc 08**, e a recomendação preliminar para 2027 ao **Doc 07**.$md$),

  ('sec:d4:02:metodo', 'd4_02_enquadramento', 2, 'metodo', 'Método de levantamento e como ler as tabelas',
$md$Para evitar distorções entre regime de competência e regime de caixa, a apuração do faturamento confronta todas as fontes disponíveis no acervo sem alterar nem estimar registros ausentes:

- **Rota Sul:** adota-se como fonte principal a escrituração contábil (contas de receita de vendas B2B por NF-e e de receita de vendas no varejo), confrontada com os extratos bancários classificados e com a base de vendas do enunciado (soma das NF-e B2B com os depósitos de numerário e recebimentos de cartão na matriz).
- **Meia Ponte:** na ausência de escrituração contábil na base, adota-se como fonte principal o total das notas fiscais eletrônicas (NF-e) de saída emitidas em 2026, confrontado com as apurações do PGDAS-D disponíveis e com os recebimentos de clientes no extrato bancário.
- **Teto legal e projeção anual:** o faturamento acumulado em doze meses e a projeção linear do exercício de 2026 (média mensal multiplicada por doze) são comparados ao teto legal do Simples Nacional previsto na LC 123/2006, art. 3º, II, tanto para cada empresa isoladamente quanto para o conjunto.

**Como ler.** A **Tabela 1** consolida a cobertura documental e o faturamento por empresa, escopo e fonte; a **Tabela 2** apresenta a comparação frente ao teto legal do Simples Nacional e aos números citados na carta dos sócios; e a **Tabela 3** detalha a distribuição de movimentações entre a matriz de Joinville e a filial de Itajaí na Rota Sul.$md$),

  ('sec:d4:02:analise_faturamento', 'd4_02_enquadramento', 50, 'analise_faturamento', 'Faturamento acumulado em doze meses e em 2026 (II-1)',
$md$**Pergunta II-1 — Qual é o faturamento acumulado nos últimos doze meses e em janeiro a agosto de 2026?**

Conforme os valores consolidados na **Tabela 1**, ambas as empresas apresentam volume expressivo de receita no recorte analisado, com diferenças relevantes conforme a fonte documental observada:

- **Rota Sul:** a contabilidade registra faturamento contínuo ao longo de todo o período de doze meses e nos oito meses de 2026, com valores muito próximos aos obtidos pela base de vendas do enunciado em 2026 e inferiores ao total bruto de ingressos classificados nos extratos bancários (diferença explicada pelo descompasso entre competência e caixa e por picos pontuais de recebimento detalhados no **Doc 06**).
- **Meia Ponte:** a atividade documentada na base concentra-se em janeiro a agosto de 2026. O faturamento apurado pelas NF-e de saída supera de forma consistente tanto os valores declarados nas apurações do PGDAS-D (que não incluem agosto de 2026) quanto o total de recebimentos de clientes no extrato bancário (em razão de vendas a prazo emitidas no fim do período ainda não liquidadas).
- **Conjunto das duas empresas:** somadas as fontes principais (contabilidade da Rota Sul e NF-e de saída da Meia Ponte), o conjunto apresenta faturamento elevado tanto nos doze meses quanto no acumulado de janeiro a agosto de 2026, acompanhado de resultado próximo pela métrica alternativa da base de vendas do enunciado.

As peças primárias que respaldam esses números (balancete mensal, extrato bancário, guia DAS e NF-e de saída) constam catalogadas na matriz de evidências do **Doc 09**.$md$),

  ('sec:d4:02:analise_teto', 'd4_02_enquadramento', 51, 'analise_teto', 'Enquadramento frente ao limite legal do Simples Nacional (II-2)',
$md$**Pergunta II-2 — As empresas atendem ao limite legal do Simples Nacional isoladamente e em conjunto?**

Conforme demonstrado na **Tabela 2**, o resultado frente ao teto legal da LC 123/2006 (art. 3º, II) muda integralmente conforme o escopo considerado:

- **Análise isolada:** considerada individualmente, a Rota Sul permanece confortavelmente abaixo do teto legal tanto no acumulado de doze meses quanto na projeção anual de 2026. A Meia Ponte também permanece abaixo do limite nos dois critérios, porém sua projeção anual de 2026 aproxima-se muito do teto legal, deixando margem operacional extremamente reduzida para o restante do exercício.
- **Análise conjunta:** quando somadas as receitas das duas empresas, o limite legal do Simples Nacional é superado tanto no acumulado dos últimos doze meses quanto na projeção anual de 2026.
- **Confronto factual com a carta dos sócios:** a carta enviada ao escritório em setembro de 2026 indicou para a Rota Sul valor aproximado de doze meses inferior ao apurado na contabilidade e informou para a Meia Ponte uma faixa mensal que é superada pelas NF-e de saída em todos os meses de janeiro a agosto de 2026, conforme a **Tabela 2** e o detalhamento do **Doc 06**.

Este documento limita-se a registrar o fato numérico de que há ultrapassagem do limite legal apenas na soma conjunta. O juízo jurídico sobre a caracterização de grupo econômico, a obrigatoriedade de soma de receitas (LC 123/2006, art. 3º, § 4º) e os desdobramentos éticos frente à carta dos sócios é matéria reservada ao **Doc 08**.$md$),

  ('sec:d4:02:analise_estabelecimentos', 'd4_02_enquadramento', 52, 'analise_estabelecimentos', 'Participação entre matriz e filial da Rota Sul (II-3)',
$md$**Pergunta II-3 — Qual é a participação da matriz e da filial da Rota Sul no faturamento e nas operações?**

A escrituração contábil da Rota Sul não segrega as contas de receita por estabelecimento, impossibilitando a apuração direta dessa divisão apenas pelo balancete ou razão contábil. Recorrendo-se aos extratos bancários individualizados de cada conta, conforme apresentado na **Tabela 3**, observa-se separação operacional nítida:

- **Matriz (Joinville/SC):** concentra a integralidade das entradas operacionais de receita (recebimentos de clientes B2B, depósitos de numerário e liquidações de cartão) e a parcela amplamente majoritária das saídas operacionais sem transferências internas.
- **Filial (Itajaí/SC):** não apresenta ingressos operacionais de receita no período analisado, registrando parcela minoritária das saídas operacionais e atuando como base portuária e logística de apoio, abastecida por transferências financeiras oriundas da matriz (tema detalhado na pergunta II-16, **Doc 04**).$md$),

  ('sec:d4:02:conclusao', 'd4_02_enquadramento', 90, 'conclusao', 'Conclusão descritiva',
$md$O levantamento documental evidencia três fatos centrais para a sequência da nota técnica: (i) o faturamento apurado nas fontes primárias diverge em grau relevante da carta dos sócios e do PGDAS-D da Meia Ponte (**II-1**); (ii) o teto legal da LC 123/2006 é respeitado isoladamente por ambas as empresas — com a Meia Ponte muito próxima do limite na projeção anual de 2026 —, mas é ultrapassado quando somadas as receitas do conjunto (**II-2**); e (iii) na Rota Sul, a matriz concentra integralmente as entradas de receita identificadas nos extratos, enquanto a filial de Itajaí opera como unidade de suporte sem faturamento próprio registrado em conta (**II-3**).

Os desdobramentos jurídicos e éticos acerca da soma de receitas e da carta dos sócios seguem para o **Doc 08**, e a consolidação das providências estratégicas para 2027 integra o **Doc 07**.$md$),

-- ===================== Doc 03 — Perfil de clientes e de vendas =====================
  ('sec:d4:03:objetivo', 'd4_03_clientes', 1, 'objetivo', 'Objetivo e escopo',
$md$Este documento descreve o perfil comercial, geográfico e de concentração da carteira de clientes da **Rota Sul** e da **Meia Ponte** no período de janeiro a agosto de 2026, respondendo ao item 5 da seção 10 e às perguntas **II-4 a II-9** do enunciado.

A caracterização do perfil de vendas é peça-chave para compreender a sensibilidade da receita ao aproveitamento de créditos de IBS e CBS pelos adquirentes, servindo de insumo direto para a simulação do **Doc 05** e para a recomendação preliminar do **Doc 07**.$md$),

  ('sec:d4:03:metodo', 'd4_03_clientes', 2, 'metodo', 'Método de classificação comercial e como ler as tabelas',
$md$As vendas de janeiro a agosto de 2026 foram classificadas exclusivamente a partir dos documentos fiscais e financeiros da base:

- **Internas × interestaduais (II-4):** na Meia Ponte, a segregação utiliza a unidade da federação de destino registrada nas NF-e de saída; na Rota Sul, como o campo de UF de destino não está preenchido nos registros das NF-e, utiliza-se o CFOP dos itens emitidos para distinguir operações internas e interestaduais.
- **B2B × B2C (II-5 e II-6):** consideram-se B2B as vendas documentadas por NF-e a destinatários pessoas jurídicas (CNPJ). Consideram-se B2C, na Meia Ponte, as NF-e emitidas para destinatários pessoas físicas (CPF) e, na Rota Sul, os depósitos de numerário e recebimentos de cartão na conta da matriz (conforme critério do enunciado, confrontado com a conta contábil de varejo no **Doc 06**).
- **Concentração (II-7):** apurada pelo ranking dos dez maiores clientes por empresa, pela participação acumulada dos cinco maiores compradores e pelo índice Herfindahl-Hirschman (HHI).

**Como ler.** A **Tabela 1** traz a repartição entre vendas internas e interestaduais e a distribuição por unidade da federação; a **Tabela 2** apresenta a participação B2B e B2C por empresa e no conjunto; e a **Tabela 3** lista os principais clientes e os indicadores de concentração.$md$),

  ('sec:d4:03:analise_geografia_canais', 'd4_03_clientes', 50, 'analise_geografia_canais', 'Vendas internas, interestaduais, B2B e B2C (II-4 a II-6)',
$md$**Pergunta II-4 — Qual é a proporção de vendas internas e interestaduais?**

Conforme a **Tabela 1**, as duas empresas apresentam alcances geográficos distintos em janeiro a agosto de 2026:

- **Rota Sul:** opera integralmente em vendas internas dentro de Santa Catarina segundo o CFOP dos itens das NF-e de saída, não registrando operações interestaduais no período (permanecendo a ressalva cadastral de ausência de preenchimento do campo de UF de destino nas notas da base, apontada no **Doc 06**).
- **Meia Ponte:** apresenta predominância de vendas interestaduais, destinadas ao Distrito Federal, ao Espírito Santo e a Minas Gerais, complementadas por parcela significativa de vendas internas em Goiás. As evidências de NF-e interestadual e de guia interestadual constam no **Doc 09**.

**Pergunta II-5 — Qual é a proporção de vendas para pessoas jurídicas (B2B)?**

Conforme a **Tabela 2**, o conjunto possui perfil fortemente empresarial (B2B). A Meia Ponte direciona praticamente a totalidade de suas vendas a pessoas jurídicas, enquanto a Rota Sul concentra parcela amplamente majoritária de sua receita nesse segmento, respaldada por NF-e de saída emitidas a oficinas, borracharias, distribuidoras e revendedoras de motopeças.

**Pergunta II-6 — Qual é a proporção de vendas para consumidores finais (B2C)?**

Conforme a **Tabela 2**, o canal B2C representa parcela minoritária do faturamento consolidado. Na Rota Sul, o varejo de balcão possui participação relevante, apurada pelos ingressos de numerário e cartão na matriz (com pequena divergência frente à conta contábil de receita de varejo, registrada no **Doc 06**). Na Meia Ponte, as vendas a pessoas físicas limitam-se a parcela residual, documentada por poucas NF-e emitidas para CPF (evidência catalogada no **Doc 09**).$md$),

  ('sec:d4:03:analise_concentracao_credito', 'd4_03_clientes', 51, 'analise_concentracao_credito', 'Principais clientes, regime tributário e aproveitamento de crédito (II-7 a II-9)',
$md$**Pergunta II-7 — Quem são os principais clientes e qual é o grau de concentração das vendas?**

A **Tabela 3** relaciona os dez maiores clientes de cada empresa em janeiro a agosto de 2026 e os respectivos índices de concentração:

- **Rota Sul:** opera com carteira B2B reduzida e concentração moderada, na qual os cinco maiores compradores respondem pela maior parte das vendas documentadas por NF-e, produzindo índice HHI mais elevado.
- **Meia Ponte:** possui base de clientes substancialmente mais ampla e pulverizada, com baixa participação relativa dos cinco maiores compradores e índice HHI reduzido, distribuindo o risco comercial entre dezenas de revendedores regionais.

**Pergunta II-8 — É possível identificar o regime tributário dos clientes a partir dos documentos?**

Não de forma completa. O acervo disponível não informa o regime tributário de cada cliente pessoa jurídica (Simples Nacional integral, Simples híbrido, Lucro Presumido ou Lucro Real):

- **O que consta nos documentos:** na Meia Ponte, as NF-e trazem CNPJ ou CPF, razão social, unidade da federação de destino e indicador de contribuinte ou não contribuinte do ICMS; na Rota Sul, constam razão social e CNPJ nas NF-e, mas não constam UF de destino nem indicador de inscrição estadual preenchidos na base.
- **O que falta solicitar:** é necessário obter junto aos sócios e à equipe comercial um levantamento cadastral do regime tributário dos principais clientes B2B (especialmente os listados na **Tabela 3**), bem como verificar se pretendem adotar o modelo híbrido na reforma tributária, providência consolidada na lista de documentos adicionais do **Doc 06**.

**Pergunta II-9 — Quais clientes aproveitam crédito de IBS e CBS e qual é o impacto do Simples integral?**

Na sistemática da não cumulatividade plena da reforma tributária do consumo (LC 214/2025), aproveitam crédito integral de IBS e CBS sobre as compras apenas os clientes pessoas jurídicas sujeitos ao regime regular desses tributos (e eventuais optantes do Simples que recolham IBS e CBS por fora). Consumidores finais pessoas físicas (canal B2C) e adquirentes que permaneçam no Simples integral não utilizam créditos amplos sobre aquisições.

Para os clientes B2B enquadrados no regime regular, a permanência do fornecedor no Simples integral restringe o crédito transferível ao montante efetivamente recolhido no DAS, gerando crédito substancialmente inferior ao transferido no Simples híbrido — efeito quantificado nas simulações do **Doc 05**. Embora o perfil predominantemente B2B do conjunto amplie a relevância comercial desse fator, a avaliação definitiva sobre competitividade, repasse de preços e conveniência de opção cabe aos **Docs 05 e 07**.$md$),

  ('sec:d4:03:conclusao', 'd4_03_clientes', 90, 'conclusao', 'Conclusão descritiva',
$md$O diagnóstico comercial confirma um perfil fortemente voltado ao segmento B2B no conjunto das operações, com duas assimetrias importantes: a Meia Ponte combina atuação predominantemente interestadual, foco quase exclusivo em pessoas jurídicas e carteira pulverizada, enquanto a Rota Sul concentra vendas internas em Santa Catarina, mantém parcela relevante de varejo B2C e possui carteira B2B mais concentrada.

A principal lacuna comercial identificada é a ausência de informação sobre o regime tributário dos clientes B2B (**II-8**), dado indispensável para calibrar o impacto prático da restrição de crédito no Simples integral (**II-9**). Os efeitos financeiros comparados constam do **Doc 05**, e a recomendação estratégica integra o **Doc 07**.$md$),

-- ===================== Doc 04 — Fornecedores, compras e importações =====================
  ('sec:d4:04:objetivo', 'd4_04_aquisicoes', 1, 'objetivo', 'Objetivo e escopo',
$md$Este documento consolida o levantamento de fornecedores, aquisições nacionais, importações diretas, tributos aduaneiros, despesas operacionais, transferências internas e controles de estoque da **Rota Sul** e da **Meia Ponte**, respondendo aos itens 6 e 7 da seção 10 e às perguntas **II-10 a II-17** do enunciado.

O objetivo é mapear com precisão documental a estrutura de entradas e despesas potencialmente geradoras de crédito sob o modelo híbrido, registrando todas as lacunas sem suprir nem estimar documentos faltantes.$md$),

  ('sec:d4:04:metodo', 'd4_04_aquisicoes', 2, 'metodo', 'Método de apuração das entradas e como ler as tabelas',
$md$As informações foram consolidadas a partir dos contratos de câmbio, NF-e de entrada de importação, NF-e de compra nacional, conhecimentos de transporte (CT-e), notas fiscais de serviços (NFS-e), faturas de utilidades, recibos e boletos de aluguel, guias de tributos, extratos bancários classificados, fichas de estoque e balancetes contábeis.

Cada categoria de saída financeira e de documento de entrada foi classificada em potencialmente creditável, sujeita a verificação documental/tributária ou não creditável, exclusivamente para alimentar a modelagem comparativa do **Doc 05**.

**Como ler.** A **Tabela 1** apresenta o volume de aquisições por origem e os principais produtos adquiridos; a **Tabela 2** detalha as importações diretas e as guias de tributos localizadas; a **Tabela 3** consolida fretes, armazenagem, serviços aduaneiros e outras despesas operacionais; e a **Tabela 4** resume as transferências entre matriz e filial e a situação dos controles de estoque.$md$),

  ('sec:d4:04:analise_origem_fornecedores', 'd4_04_aquisicoes', 50, 'analise_origem_fornecedores', 'Aquisições, regime dos fornecedores e créditos potenciais (II-10 a II-12)',
$md$**Pergunta II-10 — Qual é o volume de aquisições por origem e por tipo de produto?**

Conforme a **Tabela 1**, o suprimento de mercadorias das duas empresas depende majoritariamente de importações diretas de pneus e câmaras de ar para motocicletas:

- **Importações:** representam o principal volume de compras tanto na Rota Sul (evidenciado pelos contratos de câmbio no extrato) quanto na Meia Ponte (evidenciado pelos contratos de câmbio e pelas NF-e de entrada de importação, com itens discriminados por NCM e quantidade na **Tabela 1**).
- **Compras nacionais para revenda:** ocorrem exclusivamente na Meia Ponte, correspondendo à aquisição de capacetes abertos e fechados para motociclistas junto a fornecedor distribuidor nacional (evidência de NF-e de compra catalogada no **Doc 09**).
- **Material de consumo e escritório:** localizado apenas na Rota Sul, em notas fiscais de compra de suprimentos sem destinação à revenda.

**Pergunta II-11 — Qual é o regime tributário dos fornecedores nacionais e do exterior?**

- **Fornecedores do exterior:** são exportadores não residentes (dois exportadores distintos atendendo a Rota Sul e um exportador na Índia atendendo a Meia Ponte, sem fornecedor estrangeiro em comum entre as duas empresas). Nessas operações, não se aplica enquadramento tributário doméstico do exportador, incidindo os tributos brasileiros sobre a operação de importação.
- **Fornecedores nacionais:** incluem distribuidora de capacetes, transportadoras rodoviárias (emissoras de CT-e), terminais portuários e despachantes aduaneiros (emissores de NFS-e), concessionárias de energia elétrica, água e telecomunicações, prestador de manutenção predial/refrigeração, papelaria, escritório contábil, locadores comerciais e prestadores autônomos. Contudo, os documentos do acervo não informam o regime tributário dos fornecedores nacionais (Simples Nacional, Lucro Presumido ou Lucro Real), nem esclarecem se os locadores de imóveis são pessoas físicas ou jurídicas contribuintes regulares — lacuna cadastral incluída na solicitação de documentos do **Doc 06**.

**Pergunta II-12 — Quais aquisições e despesas são potencialmente creditáveis no modelo híbrido?**

Com base na natureza operacional documentada e nos critérios didáticos adotados na simulação (**Doc 05**), classificam-se como potencialmente creditáveis na **Tabela 3**: (a) importações de mercadorias para revenda; (b) compras nacionais de mercadorias para revenda; (c) fretes rodoviários vinculados à importação, transferência e distribuição de vendas amparados por CT-e; (d) serviços portuários de armazenagem e despacho aduaneiro amparados por NFS-e; e (e) utilidades operacionais (energia elétrica, telecomunicações e água).

Por outro lado, despesas de aluguel comercial, manutenção/material de escritório e desembolsos de honorários e autônomos permanecem sinalizadas para verificação prévia do suporte documental e do regime tributário do prestador ou locador. A conclusão normativa sobre o direito ao crédito em cada rubrica específica cabe aos **Docs 01, 05 e 07**.$md$),

  ('sec:d4:04:analise_importacoes_despesas', 'd4_04_aquisicoes', 51, 'analise_importacoes_despesas', 'Importações diretas, tributos aduaneiros e despesas operacionais (II-13 a II-15)',
$md$**Pergunta II-13 — Quais empresas realizam importação direta e quais documentos foram localizados?**

Ambas as empresas realizam importação direta, porém com níveis distintos de cobertura documental na base, conforme a **Tabela 2**:

- **Rota Sul:** foram localizados contratos de câmbio vinculados a pagamentos a fornecedores estrangeiros em 2025 e em 2026 (evidência de contrato de câmbio no **Doc 09**), além de despesas portuárias e aduaneiras, mas não consta nenhuma NF-e de entrada de importação nem declaração de importação completa na base.
- **Meia Ponte:** foram localizados contratos de câmbio em 2026 conciliados com as respectivas NF-e de entrada de importação, além de guias estaduais e comprovantes bancários (evidências de câmbio, NF-e de importação e DARE de ICMS-importação no **Doc 09**).

**Pergunta II-14 — Quais valores e tributos constam nos documentos de importação?**

Conforme a **Tabela 2**, na Meia Ponte o valor total das NF-e de entrada de importação supera o montante dos contratos de câmbio correspondentes por incorporar tributos aduaneiros e encargos de nacionalização. Constam na base guias específicas de ICMS-importação, AFRMM, IPI e ICMS-ST (estadual e interestadual), além de pagamentos de tributos federais aduaneiros debitados via Siscomex no extrato bancário sem guia individual associada na base (divergência registrada no **Doc 06**). Na Rota Sul, há registro de guias estaduais e de DAS, mas a ausência das NF-e de importação e das declarações aduaneiras impede a recomposição completa da carga tributária por embarque.

**Pergunta II-15 — Há fretes, armazenagem, serviços aduaneiros e outras despesas operacionais relevantes?**

Sim. Conforme a **Tabela 3**, ambas as empresas incorrem em volume recorrente de despesas operacionais vinculadas à cadeia logística e à manutenção dos estabelecimentos:

- **Fretes:** amparados por CT-e em ambas as empresas, abrangendo fretes de importação e transferência na Rota Sul e na Meia Ponte, além de fretes sobre vendas exclusivamente na Meia Ponte (evidência de CT-e no **Doc 09**).
- **Armazenagem e despacho aduaneiro:** serviços portuários e aduaneiros recorrentes em ambas as empresas, amparados por NFS-e e débitos bancários.
- **Outras despesas operacionais:** aluguel comercial, energia elétrica, telecomunicações, água e manutenção (evidências de fatura de energia e boleto de aluguel no **Doc 09**), além de pagamentos de honorários e autônomos na Meia Ponte que demandam conferência documental antes de qualquer consideração de crédito.$md$),

  ('sec:d4:04:analise_transferencias_estoque', 'd4_04_aquisicoes', 52, 'analise_transferencias_estoque', 'Transferências entre estabelecimentos e controle de estoques (II-16 e II-17)',
$md$**Pergunta II-16 — Como ocorrem as transferências entre matriz e filial da Rota Sul?**

Conforme registrado na **Tabela 4**, não foi localizada nenhuma NF-e de transferência de mercadorias (CFOP 5.152 ou CFOP 6.152) no acervo da Rota Sul. Em contrapartida, a base comprova circulação física e financeira contínua entre os estabelecimentos por meio de dois conjuntos de documentos:

- **Fretes rodoviários (CT-e):** conhecimentos de transporte vinculados ao deslocamento de cargas entre a filial de Itajaí e a matriz de Joinville tanto em 2025 quanto em 2026.
- **Transferências financeiras entre contas:** remessas recorrentes da conta bancária da matriz para a conta bancária da filial, devidamente refletidas em lançamentos contábeis.

A ausência das NF-e de transferência é registrada como lacuna e divergência operacional no **Doc 06**, ficando a avaliação do risco fiscal correspondente reservada aos **Docs 07 e 08**.

**Pergunta II-17 — Há controle de estoque e de custo das mercadorias nas duas empresas?**

Conforme a **Tabela 4**, a situação dos estoques é assimétrica entre as empresas:

- **Rota Sul:** dispõe de controle de estoque com ficha de abertura em janeiro de 2025, movimentações registradas e saldo contábil de estoques de mercadorias em agosto de 2026. Entretanto, o valor final apurado na planilha de coerência de estoques diverge do saldo contábil da conta de estoques, diferença documentada no **Doc 06**.
- **Meia Ponte:** não foi localizado nenhum registro de movimentação de estoque, inventário ou ficha de abertura na base, impossibilitando a verificação direta do custo das mercadorias vendidas e do saldo físico e financeiro em estoque.$md$),

  ('sec:d4:04:conclusao', 'd4_04_aquisicoes', 90, 'conclusao', 'Conclusão descritiva',
$md$A estrutura de entradas das duas empresas caracteriza-se por elevada dependência de importação direta de pneus e câmaras de ar, associada a custos expressivos de frete rodoviário, armazenagem portuária, despacho aduaneiro e utilidades operacionais (**II-10 a II-15**). Essa composição gera base relevante de aquisições potencialmente creditáveis para o exercício comparativo do **Doc 05**, mas sua efetivação prática depende de saneamento documental prévio.

Destacam-se quatro limitações objetivas apuradas: ausência de informação sobre o regime tributário dos fornecedores nacionais e locadores (**II-11** e **II-12**), falta de NF-e de importação da Rota Sul e de guias Siscomex individuais da Meia Ponte (**II-13** e **II-14**), ausência de NF-e de transferência matriz × filial na Rota Sul (**II-16**) e inexistência de controle de estoque na Meia Ponte somada à diferença de estoque na Rota Sul (**II-17**). Os impactos desses achados seguem consolidados nos **Docs 05, 06 e 07**.$md$),

-- ===================== Doc 06 — Divergências, lacunas e documentos adicionais =====================
  ('sec:d4:06:objetivo', 'd4_06_divergencias', 1, 'objetivo', 'Objetivo e escopo',
$md$Este documento reúne a avaliação da suficiência dos controles internos, o inventário de divergências entre fontes documentais, o levantamento de informações não localizadas e a lista de documentos adicionais a solicitar aos sócios, respondendo aos itens 12, 13 e 14 da seção 10 e às perguntas **II-18 a II-21** do enunciado.

Todos os apontamentos aqui listados restringem-se a fatos objetivos verificados no acervo. O parecer jurídico e ético sobre a carta dos sócios, sobre a divergência do PGDAS-D e sobre eventual grupo econômico consta exclusivamente do **Doc 08**, e o plano de providências integra o **Doc 07**.$md$),

  ('sec:d4:06:metodo', 'd4_06_divergencias', 2, 'metodo', 'Método de conciliação e registro de divergências',
$md$O trabalho seguiu a regra de registrar toda diferença observada entre fontes sem corrigir artificialmente os dados originais nem estimar registros inexistentes:

- **Conferência contábil:** verificação de integridade de partidas dobradas (débitos iguais a créditos por lançamento) e comparação entre razão contábil e saldos de balancete.
- **Conciliação bancária:** pareamento entre lançamentos de extrato bancário, contabilidade (na Rota Sul), NF-e de saída, contratos de câmbio, NF-e de importação e guias de tributos (na Meia Ponte), respeitando janelas temporais definidas.
- **Cruzamento fonte × fonte:** comparação sistemática entre carta dos sócios, contabilidade, NF-e, PGDAS-D, extratos bancários, contratos de câmbio e registros de estoque.

**Como ler.** A **Tabela 1** expõe as divergências entre a carta dos sócios e os documentos apurados; a **Tabela 2** detalha as divergências fonte × fonte e de conciliação bancária; a **Tabela 3** resume a cobertura documental, as lacunas e os sinais financeiros observados; e a **Tabela 4** consolida a relação de documentos adicionais a solicitar aos sócios.$md$),

  ('sec:d4:06:analise_controles', 'd4_06_divergencias', 50, 'analise_controles', 'Suficiência dos controles para débitos e créditos (II-18)',
$md$**Pergunta II-18 — Os controles contábeis e fiscais atuais são suficientes para controlar débitos e créditos?**

Não integralmente. A análise por empresa revela estágios muito distintos de maturidade documental e contábil, conforme a **Tabela 3**:

- **Rota Sul:** apresenta escrituração contábil fechada e consistente (sem lançamentos desbalanceados e sem divergência entre razão e balancete), com ampla conciliação entre movimentação bancária e contas contábeis. Contudo, seus controles fiscais ainda apresentam lacunas relevantes para a apuração de créditos e débitos: ausência de NF-e de importação na base, ausência de NF-e de transferência matriz × filial, inexistência de documentos fiscais itemizados para as vendas de varejo no balcão (NFC-e), ausência de preenchimento de UF de destino nas NF-e B2B e diferença entre a planilha de estoque e o saldo contábil.
- **Meia Ponte:** apresenta achado crítico por não possuir escrituração contábil nem controle de estoque na base. Embora disponha de NF-e de saída, NF-e de importação, CT-e, NFS-e e extratos bancários de 2026, a ausência de contabilidade formal, a falta de inventário e a presença de desembolsos de honorários, autônomos e aluguéis pendentes de comprovação documental impedem o controle seguro de débitos, créditos e resultados.$md$),

  ('sec:d4:06:analise_divergencias', 'd4_06_divergencias', 51, 'analise_divergencias', 'Divergências entre carta dos sócios, declarações e documentos (II-19)',
$md$**Pergunta II-19 — Quais divergências foram identificadas entre a carta dos sócios e os documentos e entre as próprias fontes?**

As **Tabelas 1 e 2** consolidam as divergências objetivas apuradas, todas vinculadas às respectivas fontes e respaldadas pelas evidências do **Doc 09**:

- **Carta dos sócios × documentos (Tabela 1):** na Rota Sul, o faturamento de doze meses citado na carta diverge para menor do total apurado na contabilidade; na Meia Ponte, a faixa mensal informada na carta é superada pelas NF-e de saída em todos os meses de janeiro a agosto de 2026.
- **PGDAS-D × NF-e na Meia Ponte (Tabela 2):** em todos os meses declarados de janeiro a julho de 2026, a receita informada no PGDAS-D fica abaixo da soma das NF-e de saída emitidas (havendo ainda receita declarada em dezembro de 2025 sem NF-e correspondente na base e ausência completa de PGDAS-D em agosto de 2026 apesar das NF-e emitidas).
- **Contabilidade × extrato bancário na Rota Sul (Tabela 2):** há diferenças mensais entre receita contábil (competência) e ingressos bancários classificados como vendas/recebimentos (caixa), com desvios acentuados em meses específicos, além de diferença entre o varejo apurado no extrato da matriz e a conta contábil de receita de varejo, e dois lançamentos de transferência bancária sem partida contábil pareada na janela de conciliação.
- **NF-e × extrato, câmbio × importação e tributos na Meia Ponte (Tabela 2):** há diferença entre recebimentos bancários e NF-e emitidas em 2026 (incluindo notas fiscais emitidas no final de agosto sem recebimento liquidado no extrato), diferença esperada entre o valor total das NF-e de importação e os contratos de câmbio (incorporação de tributos e encargos de nacionalização) e débitos Siscomex de tributos aduaneiros federais no extrato sem guia individual correspondente na base.
- **Estoque, cadastro fiscal e citações do enunciado (Tabela 2):** na Rota Sul, o saldo final da planilha de coerência de estoques diverge do saldo contábil da conta de estoques; todas as NF-e de saída estão sem UF de destino preenchida; as NF-e de compra nacional referem-se a material de consumo sem correspondência na categoria bancária de compra de mercadorias; e a quantidade total de contratos de câmbio na base supera a citada no enunciado porque o enunciado refere-se apenas aos contratos de 2026, enquanto a base inclui também os de 2025.

Adicionalmente, a **Tabela 3** registra fatos financeiros objetivos observados nos extratos — aportes e retiradas dos mesmos sócios em ambas as empresas, contrapartes compartilhadas e pagamentos mensais de pró-labore — sem emissão de juízo jurídico ou ético, matéria integralmente remetida ao **Doc 08**.$md$),

  ('sec:d4:06:analise_lacunas_solicitacoes', 'd4_06_divergencias', 52, 'analise_lacunas_solicitacoes', 'Informações não localizadas e documentos adicionais a solicitar (II-20 e II-21)',
$md$**Pergunta II-20 — Quais informações relevantes não foram localizadas no acervo?**

Conforme detalhado na **Tabela 3**, permanecem não localizados no acervo recebido:

- **Na Meia Ponte:** escrituração contábil completa (plano de contas, diário, razão e balancetes de todo o período), controle e ficha de abertura de estoques, extratos bancários de janeiro a dezembro de 2025, declaração PGDAS-D e guia DAS de agosto de 2026, e guias individuais dos débitos Siscomex de tributos federais aduaneiros.
- **Na Rota Sul:** NF-e de entrada de importação e declarações aduaneiras completas correspondentes aos contratos de câmbio, NF-e de transferência de mercadorias entre filial e matriz (CFOP 5.152 ou CFOP 6.152), documentos fiscais itemizados das vendas de varejo no balcão (NFC-e) e preenchimento da UF de destino nas NF-e B2B.
- **Em ambas as empresas:** saldo inicial explícito nos extratos das contas bancárias e identificação do regime tributário dos clientes B2B, fornecedores nacionais e locadores de imóveis.

**Pergunta II-21 — Quais documentos adicionais devem ser solicitados formalmente aos sócios?**

Para sanar as lacunas acima e fundamentar decisões definitivas, a **Tabela 4** organiza os documentos a requisitar aos sócios:

1. **Contabilidade, estoque e declarações da Meia Ponte:** livros diário e razão (ou confirmação formal de inexistência), inventário físico e valorado de estoques, extratos bancários de 2025 e PGDAS-D/DAS de agosto de 2026.
2. **Esclarecimento das divergências de receita e estoque:** memória de apuração que explique as diferenças mensais entre PGDAS-D e NF-e emitidas na Meia Ponte, além da reconciliação entre a planilha de estoque e o saldo contábil de estoques na Rota Sul.
3. **Documentação aduaneira e de circulação interna:** declarações de importação (DI/DUIMP), comprovantes individuais Siscomex e NF-e de entrada de importação da Rota Sul, bem como esclarecimento fiscal sobre os fretes matriz × filial sem NF-e e sobre o varejo de balcão (NFC-e).
4. **Documentação societária, financeira e contratual:** contratos sociais e alterações atualizadas, suporte contábil e societário dos aportes, retiradas e pró-labore dos sócios, contratos de locação comercial e notas fiscais ou recibos dos honorários e serviços autônomos.
5. **Cadastro tributário da cadeia comercial:** relação atualizada do regime tributário dos principais clientes B2B e dos fornecedores nacionais relevantes.$md$),

  ('sec:d4:06:conclusao', 'd4_06_divergencias', 90, 'conclusao', 'Conclusão descritiva',
$md$Os controles disponíveis não permitem sustentar, de imediato, uma operação de apuração não cumulativa plena sem correção prévia das lacunas contábeis e fiscais — especialmente na Meia Ponte (**II-18** e **II-20**). Todas as divergências entre a carta dos sócios e os documentos e entre as fontes primárias foram isoladas, documentadas e vinculadas às evidências correspondentes sem qualquer alteração artificial da base (**II-19**).

A entrega dos documentos listados em **II-21** é condição necessária para o saneamento cadastral e contábil. O exame jurídico e ético das divergências apuradas consta do **Doc 08**, e a consolidação das recomendações e providências para 2027 integra o **Doc 07**.$md$),

-- ===================== Doc 09 — Matriz de evidências documentais =====================
  ('sec:d4:09:objetivo', 'd4_09_evidencias', 1, 'objetivo', 'Objetivo da matriz de evidências',
$md$Este documento apresenta a **matriz de evidências documentais** do Dossiê 4, atendendo ao item 18 da seção 10 e à seção 8 do enunciado. Sua finalidade é garantir rastreabilidade direta entre cada afirmação quantitativa, indicador e achado dos **Docs 02 a 06** e os documentos originais que compõem o acervo recebido das empresas **Rota Sul** e **Meia Ponte**.$md$),

  ('sec:d4:09:criterio', 'd4_09_evidencias', 2, 'criterio', 'Critério de seleção e como ler a matriz',
$md$A seleção das evidências obedeceu estritamente aos requisitos mínimos fixados na seção 8 do enunciado e a critérios objetivos de representatividade documental:

- **Piso quantitativo e equilíbrio entre empresas:** seleção de no mínimo doze documentos distintos no conjunto, assegurando pelo menos quatro documentos autênticos por empresa.
- **Cobertura de categorias operacionais:** inclusão de exemplares de todas as categorias presentes no acervo — NF-e de saída B2B, NF-e de saída a pessoa física, NF-e de entrada de importação, NF-e de compra nacional, CT-e de frete, contratos de câmbio de ambas as empresas, guia de ICMS, DAS/PGDAS-D, extrato bancário, fatura de utilidade, comprovante de aluguel e balancete contábil.
- **Verificação física dos arquivos:** cada evidência selecionada teve a existência de seu arquivo original verificada diretamente no repositório do acervo recebido, com registro do caminho de arquivo, competência e informação extraída.

**Como ler.** A **Tabela 1** lista todas as evidências selecionadas com empresa, categoria, identificação do documento, arquivo de origem, competência, síntese da informação extraída, perguntas da Parte II suportadas e situação de homologação.$md$),

  ('sec:d4:09:analise_matriz', 'd4_09_evidencias', 50, 'analise_matriz', 'Leitura da matriz de evidências',
$md$A **Tabela 1** demonstra o cumprimento integral dos pisos quantitativos e qualitativos exigidos pela seção 8 do enunciado, sem ausência de nenhuma categoria obrigatória disponível no acervo e com verificação positiva da existência de todos os arquivos originais citados.

A distribuição das evidências sustenta diretamente cada bloco técnico da nota:

- **Faturamento, enquadramento e contabilidade (Doc 02):** comprovados por balancete mensal, extrato bancário completo da Rota Sul, guia DAS e NF-e de saída.
- **Perfil de vendas e clientes (Doc 03):** comprovados por NF-e de saída B2B interestadual, NF-e de saída para pessoa física e guia estadual associada.
- **Compras, importações e despesas operacionais (Doc 04):** comprovados por contratos de câmbio de ambas as empresas, NF-e de entrada de importação, NF-e de compra nacional de capacetes, guia DARE de ICMS-importação, CT-e de frete, fatura de energia elétrica e boleto de aluguel.
- **Divergências e lacunas (Doc 06):** a inexistência na matriz de balancete ou ficha de estoque da Meia Ponte, bem como de NF-e de importação ou de transferência da Rota Sul, reflete fielmente a ausência desses documentos no acervo original, e não omissão de seleção.$md$),

  ('sec:d4:09:conclusao', 'd4_09_evidencias', 90, 'conclusao', 'Conclusão descritiva',
$md$A matriz de evidências atende integralmente às exigências da seção 8 do enunciado, assegurando trilha auditável entre o acervo original e todos os indicadores calculados no dossiê. Cada registro permanece em situação pendente de revisão para conferência e homologação formal pela contadora responsável técnica.$md$),

-- ===================== Doc 10 — Premissas, riscos, dúvidas e fontes oficiais =====================
  ('sec:d4:10:objetivo', 'd4_10_premissas', 1, 'objetivo', 'Objetivo e escopo',
$md$Este documento consolida as **premissas apuradas em confronto com o enunciado**, os **riscos identificados**, as **dúvidas técnicas pendentes** e as **fontes oficiais** que sustentam o Dossiê 4, atendendo ao item 17 da seção 10 do enunciado.

Reunir esses quatro elementos em documento próprio torna transparentes os limites do estudo e indica exatamente o que pode alterar os resultados caso novas informações ou regulamentações sejam incorporadas.$md$),

  ('sec:d4:10:criterio', 'd4_10_premissas', 2, 'criterio', 'Premissa, risco e dúvida: distinção e como ler as tabelas',
$md$Para evitar ambiguidade entre dados comprovados, hipóteses didáticas e pontos pendentes de decisão, adotam-se três categorias distintas:

- **Premissa:** parâmetro adotado pelo enunciado ou apurado a partir dos documentos com fonte declarada, necessário para executar os cálculos comparativos.
- **Risco:** situação factual já identificada nos documentos com potencial impacto tributário, financeiro, cadastral ou operacional caso não seja tratada.
- **Dúvida:** ponto que depende de confirmação cadastral, de entrega de documento faltante ou de regulamentação/validação normativa antes de decisão definitiva.

**Como ler.** A **Tabela 1** confronta cada premissa da seção 4 do enunciado com o valor apurado diretamente nos documentos (média mensal de janeiro a agosto de 2026); a **Tabela 2** registra os parâmetros didáticos da simulação dos Modelos A e B; a **Tabela 3** sintetiza os riscos e dúvidas em aberto; e a **Tabela 4** relaciona as fontes oficiais utilizadas.$md$),

  ('sec:d4:10:analise_premissas', 'd4_10_premissas', 50, 'analise_premissas', 'Leitura das premissas apuradas frente ao enunciado',
$md$A comparação apresentada na **Tabela 1** confirma plena aderência entre as médias mensais apuradas diretamente sobre os documentos de janeiro a agosto de 2026 e as premissas de referência da seção 4 do enunciado para a Rota Sul, para a Meia Ponte e para o conjunto, abrangendo receita bruta, vendas B2B e B2C, importações por câmbio, compras nacionais, serviços logísticos e aduaneiros, fretes sobre vendas, outras despesas potencialmente creditáveis e participação interestadual.

Na **Tabela 2**, destaca-se que as alíquotas utilizadas na simulação do **Doc 05** possuem caráter exclusivamente didático e hipotético, conforme definido no enunciado, não constituindo alíquotas oficiais definitivas do IBS e da CBS. A projeção anual adota extrapolação linear da média mensal de janeiro a agosto de 2026, o que não captura eventual sazonalidade do último quadrimestre.$md$),

  ('sec:d4:10:analise_riscos_duvidas', 'd4_10_premissas', 51, 'analise_riscos_duvidas', 'Riscos identificados, dúvidas pendentes e fontes oficiais',
$md$Os principais riscos objetivos e dúvidas pendentes consolidados na **Tabela 3** agrupam-se em cinco frentes:

- **Risco de enquadramento e limite do Simples Nacional:** soma conjunta de receitas acima do teto legal da LC 123/2006 diante dos vínculos societários e financeiros observados, tema cujo exame jurídico está reservado ao **Doc 08**.
- **Risco fiscal e ético nas declarações da Meia Ponte:** diferenças mensais entre PGDAS-D e NF-e emitidas, ausência do PGDAS-D de agosto de 2026 e discrepância frente à carta dos sócios, matéria também remetida ao **Doc 08**.
- **Risco de governança e controle de créditos:** ausência de contabilidade formal e de controle de estoques na Meia Ponte, além da diferença de estoque e da falta de NF-e de importação e de transferência matriz × filial na Rota Sul (**Docs 04 e 06**).
- **Dúvidas cadastrais sobre créditos e competitividade:** ausência de informação sobre o regime tributário dos clientes B2B, dos fornecedores nacionais, dos locadores de imóveis e dos prestadores de honorários/autônomos, condicionando o aproveitamento efetivo de créditos (**Docs 03, 04 e 06**).
- **Dúvidas normativas e regulamentares:** pontos dependentes da regulamentação operacional do Simples híbrido e da transição do IBS/CBS, tratados com base nas fontes oficiais da **Tabela 4** (LC 214/2025, LC 123/2006, normas do Comitê Gestor do Simples Nacional, Receita Federal do Brasil e Comitê Gestor do IBS) e aprofundados no **Doc 01**.$md$),

  ('sec:d4:10:conclusao', 'd4_10_premissas', 90, 'conclusao', 'Conclusão descritiva',
$md$Todas as premissas numéricas adotadas no Dossiê 4 estão documentadas, conciliadas com o enunciado e reproduzíveis por recálculo automatizado. Caso os sócios forneçam os documentos faltantes ou sobrevenham alterações nos parâmetros normativos, todas as tabelas dos **Docs 02 a 06** e a planilha de memória de cálculo podem ser reprocessadas integralmente sem digitação manual. As conclusões jurídicas, éticas e estratégicas permanecem consolidadas nos **Docs 01, 07 e 08**.$md$),

-- ===================== Doc 11 — Declaração de uso de inteligência artificial =====================
  ('sec:d4:11:declaracao', 'd4_11_ia', 1, 'declaracao', 'Declaração transparente de uso de inteligência artificial',
$md$Em conformidade com as diretrizes de integridade acadêmica do Plano de Ensino, declaramos que ferramentas de inteligência artificial generativa foram empregadas como **apoio técnico** no desenvolvimento das rotinas de apuração, na estruturação dos documentos, na organização de referências normativas e na redação preliminar de seções descritivas do Dossiê 4.

**A responsabilidade técnica, a verificação em fontes oficiais, a validação dos documentos primários e todas as decisões profissionais pertencem integralmente ao grupo e à contadora responsável técnica (RT)**, que revisa e homologa cada registro antes da emissão final.$md$),

  ('sec:d4:11:metodo', 'd4_11_ia', 2, 'metodo', 'Separação entre cálculo por script, redação e revisão humana',
$md$O fluxo de produção do Dossiê 4 adotou separação estrita de funções para impedir alucinações, números inventados ou conclusões não verificadas:

- **Cálculo determinístico por script:** todos os valores monetários, percentuais, médias, projeções, conciliações, índices de concentração e resultados de simulação são produzidos exclusivamente por rotinas automatizadas auditáveis e reproduzidos com fórmulas abertas na planilha de memória de cálculo. Nenhum valor calculado é digitado manualmente no corpo dos textos.
- **Redação descritiva desacoplada de juízo jurídico:** os textos gerados como apoio para os documentos técnicos limitam-se a descrever o método e a interpretar qualitativamente as tabelas, remetendo sempre aos quadros numéricos e às evidências originais, sem antecipar pareceres jurídicos, éticos ou recomendações definitivas.
- **Quarentena e revisão humana pela RT:** todas as classificações bancárias, premissas apuradas, evidências selecionadas e seções de texto ingressam na plataforma em situação pendente de revisão e somente adquirem validade definitiva após conferência e homologação individual pela contadora responsável técnica.$md$),

  ('sec:d4:11:analise_verificacao', 'd4_11_ia', 50, 'analise_verificacao', 'Controles de verificação e integridade dos dados',
$md$A **Tabela 1** registra o diário de uso de inteligência artificial por etapa e entregável do Dossiê 4, indicando a finalidade de cada uso e a revisão humana executada.

Durante toda a execução, o grupo aplicou quatro travas de integridade: (i) **nenhum número inventado** — toda cifra apresentada nos documentos origina-se do acervo carregado ou das premissas declaradas do enunciado; (ii) **nenhuma lacuna preenchida por suposição** — a ausência de contabilidade e estoque na Meia Ponte e de notas fiscais de importação e transferência na Rota Sul foi registrada explicitamente como lacuna crítica; (iii) **verificação automatizada e independente** — rotinas de teste conferem fórmulas, partidas dobradas, existência física dos arquivos da matriz de evidências e coerência das tabelas; e (iv) **conferência em fonte oficial** — toda referência legal citada na fundamentação normativa é verificada diretamente nos textos oficiais vigentes.$md$),

  ('sec:d4:11:conclusao', 'd4_11_ia', 90, 'conclusao', 'Transparência, responsabilidade técnica e proteção de dados',
$md$Todo o acervo analisado no Dossiê 4 é estritamente didático e fictício, não havendo exposição de dados pessoais reais de contribuintes a serviços externos de inteligência artificial, em observância aos princípios da Lei Geral de Proteção de Dados (LGPD).

O registro completo das ferramentas utilizadas, das verificações executadas e das revisões conduzidas pela equipe permanece auditável na **Tabela 1** deste documento e no registro de revisão do dossiê.$md$)
  ) AS v(chave, documento, ordem, codigo, titulo, md)
 WHERE e.chave = 'emp:rota_sul_d4';

DO $$
DECLARE
  v_qtd integer;
BEGIN
  SELECT count(*) INTO v_qtd
    FROM erp.documento_secao
   WHERE dossie = 'D4'
     AND documento IN (
       'd4_02_enquadramento',
       'd4_03_clientes',
       'd4_04_aquisicoes',
       'd4_06_divergencias',
       'd4_09_evidencias',
       'd4_10_premissas',
       'd4_11_ia'
     );
  IF v_qtd <> 36 THEN
    RAISE EXCEPTION 'Esperadas 36 seções em 02_textos_docs_gemini (encontradas %); nada foi gravado.', v_qtd;
  END IF;
END $$;

SELECT documento, ordem, codigo_secao, titulo, length(conteudo_md) AS caracteres
  FROM erp.documento_secao
 WHERE dossie = 'D4'
   AND documento IN (
     'd4_02_enquadramento',
     'd4_03_clientes',
     'd4_04_aquisicoes',
     'd4_06_divergencias',
     'd4_09_evidencias',
     'd4_10_premissas',
     'd4_11_ia'
   )
 ORDER BY documento, ordem;

COMMIT;
