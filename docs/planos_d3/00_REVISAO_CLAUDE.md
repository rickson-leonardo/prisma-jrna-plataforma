# Revisão dos planos F1–F8 do D3 (Claude, 05/12/2026)

> Para o executor: aplique os ajustes **antes** de começar a implementar. Onde esta revisão contradiz um plano F#, vale esta revisão.
> Cada afirmação marcada com 🔎 foi conferida no banco de produção (Supabase) ou no código nesta data.

## Veredito

| Plano | Veredito | Motivo principal |
|---|---|---|
| F8 NFS-e | 🟢 Aprovado com ajustes | Pode começar já. Trocar `empresa_id` para 4 elimina toda mudança no D2 |
| F1 Parametrização | 🟡 Refazer a parte de banco | Editar `erp.estabelecimento` reabre a quarentena do D2 |
| F3 Produtos/TI | 🟡 Simplificar | `regra_operacao` duplica alíquotas e classifica campos à toa |
| F5 Importação | 🔴 Bloqueado por dado | As DIs no banco estão quebradas: corrigir a extração antes |
| F6 Vendas | 🔴 Erro de conceito | Calcula como regime normal; a Rota Sul é do Simples |
| F2 Fluxo/obrigações | 🟢 Aprovado com cortes | — |
| F4 Documentos | 🟢 Aprovado com cortes | Limitar às 4 NF-e de importação; CFOP não foi extraído |
| F7 Fechamento | 🟡 Último, versão mínima | Não há um mês com os 4 pilares de dados para a mesma empresa |

---

## A. Ajustes transversais (valem para todos)

### A1. Isolar o D3 sem tocar em uma linha do D2 🔎
Os planos F5 e F8 propõem filtrar `categoria` e `tipo_registro` em `repo_d2.py`, `emissor_dossie2.py` e `motor_folha.py`. **Não fazer.** O D2 está homologado e emitido; qualquer mudança no seu código exige nova rodada de teste e de conferência. Há um caminho sem risco:

- **Parâmetros fiscais com `empresa_id = NULL`.** `erp.parametro_legal.empresa_id` aceita nulo 🔎, e legislação (TIPI, IN 1.234, LC 123) não pertence a uma empresa. Todo o D2 filtra `WHERE empresa_id = %s` 🔎 e a view de quarentena só pega `empresa_id IS NOT NULL` 🔎, então os parâmetros do D3 ficam invisíveis para o D2 **sem nenhuma alteração**.
- **Auditoria da NFS-e com `empresa_id = 4` (Horizonte)**, que é a empresa auditada. `auditoria_folha.empresa_id` é obrigatório 🔎; o D2 lê só `empresa_id = 1` 🔎 e a view junta por `dossie.empresa_id` (D2 → 1) 🔎. Nada vaza.
- **A view `auditoria.vw_pendencias_quarentena` só ganha blocos novos `UNION ALL` com `dossie = 'D3'`.** Os blocos existentes do D1/D2 não mudam.
- **Menu do contexto D3 sem as estações do D2** (cadastro, instrumentos, saneamento, onboarding, DP, folha). Como o D3 aponta para a mesma `empresa_id = 1`, abrir "Cadastro" no D3 editaria registros homologados do D2.

### A2. Uma única migração `011`, escrita uma vez na Fase 1
Os 8 planos editam a mesma `011_d3_setor_fiscal.sql`, cada um com seu pedaço. Consolidar tudo de uma vez na Fase 1:
- os novos valores dos `CHECK`s (`documento`, `matriz`, `categoria`, `tipo_registro`);
- as tabelas e colunas aprovadas abaixo;
- os blocos D3 da view.

Assim a usuária roda **uma** migração, e as fases seguintes só trazem código e SQL de dados.

### A3. Números nos planos são hipóteses, não respostas
Os planos já trazem "respostas" como IRRF 4,80%, código 6190, item 07.03, MVA 60% e PIS/COFINS 2,00/9,50. Pela regra da plataforma, nenhum desses valores pode virar constante de teste, default ou texto. Cada um entra como **parâmetro ou premissa com norma, link e data de consulta**, conferido e homologado pela contadora na tela. Os testes puros usam valores de fixture declarados como fixture, não como "o gabarito do caso".

### A4. Sem simuladores livres
F5 e F6 propõem formulários de "simulação rápida". Isso fica fora (YAGNI). O motor calcula sobre os **dados do caso**: a DI, a NF-e e as operações da Carta dos Sócios. Isso já dá a memória de cálculo que a régua pede.

### A5. Dependências reais (corrige o §5 do plano-mestre)
- F5 **não** depende de F3. Só depende da extração das DIs corrigida (B-F5).
- F6 depende das decisões §6 #1 e #2 (regime e Meia Ponte), não de F3.

### A6. Ordem de publicação proposta
1. **Fase 1 + F8** → primeiro deploy. Esqueleto do D3 com uma estação completa e o Doc 08.
2. **F3 + F1** → cadastro.
3. **Correção das DIs → F5.**
4. **F6**, só no Simples.
5. **F2 e F4**, versões enxutas.
6. **F7**, versão mínima.
7. Sustentação e emissão.

Cada item é um merge e um deploy. Não esperar tudo para publicar.

---

## B. Ajustes por plano

### F8 — Auditoria da NFS-e (começar por aqui)
1. **`empresa_id = 4`** nos registros de `auditoria_folha` (ver A1). Apagar as mudanças em `repo_d2.py` e `emissor_dossie2.py`, e não alterar o bloco `auditoria_trabalhista` da view; só acrescentar o bloco D3.
2. **O papel de trabalho tem 6 linhas, não 7.** O enunciado traz: Código do serviço, Município do ISS, IRRF, CSLL/PIS/Cofins, ISSQN e Total/líquido, com as colunas Informado / Correto / Fundamento / Providência. O "7 linhas" veio de um erro do plano-mestre, já corrigido. Seguir o enunciado ao pé da letra, sem separar CSLL, PIS e COFINS em linhas próprias.
3. **Conclusão e respostas vêm de premissas registradas.** O item correto da LC 116, o município competente e a aplicação da IN 1.234 a uma autarquia entram em `consulta_normativa` (`dossie = 'D3'`), com fonte. O motor recebe essas premissas, e a rota não passa argumentos digitados como `codigo_servico_correto="07.03"`.
4. **Sem categoria `iss` em parâmetros.** O líquido não depende da alíquota do ISS de Goiânia: o tomador simplesmente não retém. Basta a premissa "ISS devido no município do prestador; sem retenção pelo tomador", com a fonte (LC 116/2003, art. 3º, *caput*).
5. **Incluir o item 8 do roteiro do enunciado:** riscos fiscal, financeiro e contábil e a providência antes do pagamento, como achados. Os "links e dispositivos utilizados" vão para a tabela de fontes do Doc 08.
6. `situacao_achado` só aceita `saneado_v2`, `aberto_cliente` e `conforme` 🔎. Para NFS-e, usar `aberto_cliente` (nota a corrigir pelo prestador) e `conforme`, sem criar valor novo.
7. Conferido 🔎 na DANFSe: informado código **07.02.01** ("Execução de obra por administração"), local **Brasília/DF**, IRRF **1,5%**, total retido **R$ 1.061,48**, líquido **R$ 8.458,52**. As três inconsistências do plano batem com o documento.

### F1 — Parametrização fiscal da empresa
1. **Não acrescentar colunas em `erp.estabelecimento`.** Os dois estabelecimentos da Rota Sul estão homologados no D2 🔎. Salvar a ficha fiscal neles reabre a quarentena do D2, porque o `UPDATE` grava `status_validacao` e dispara o trigger. Criar **`erp.estabelecimento_fiscal`** (1:1 com `estabelecimento_id`, colunas fiscais, `checklist_fiscal_json` e quarentena própria). É uma tabela pequena que acaba com o acoplamento.
2. **Não inventar IE nem IM.** Se o caso não informa, o campo fica vazio, com o item do checklist "pendente — não informado pelo cliente". Não fabricar número de registro.
3. O enquadramento continua só leitura (correto no plano). O RBT12 de R$ 2.878.147,98 hoje existe **só como texto** na justificativa do enquadramento 🔎. Ver F6, item 3.
4. A divergência entre as duas "Rota Sul" (empresas 1 e 2) aparece só como leitura (correto no plano).

### F3 — Produtos e chamado do TI
1. **Tirar as alíquotas de `erp.regra_operacao`** (`aliq_*_micro`, `mva_micro`). As alíquotas moram só em `parametro_legal`, que é a fonte única; a regra guarda **códigos**: CFOP, CSOSN, CST PIS/COFINS, IPI, se tem ST e o cBenef.
2. **Tirar `campos_json` e `classificacao_resumo`.** A separação "fixo × depende da operação" já é a própria estrutura: o que está em `produto` é fixo e o que está em `regra_operacao` depende da operação. "Em pesquisa" é `status_validacao = 'pendente_revisao'` mais o texto em `observacao_ti`.
3. A Rota Sul é do **Simples (CRT 1)**: a regra usa **CSOSN**. Tirar a coluna `cst_icms`.
4. Quarentena em `erp.produto`: OK. `acervo_referencia` como padrão para os 10 itens e `pendente_revisao` só para o pneu PN-9018 (e a câmara CA-18, se a usuária quiser). O banco descreve o PN-9018 como "Pneu moto 90/90-18 TL" 🔎; o "57P" entra na `descricao_tecnica`.
5. O CEST da câmara (16.008.00 no banco 🔎 × 16.006.00 na 1ª versão) fica `alerta_inconsistencia` até a conferência no Convênio ICMS 142/2018 (correto no plano).

### F5 — Importação 🔴 bloqueador
1. **A extração das DIs está quebrada** 🔎. As 4 DIs têm **uma** adição cada, com valor aduaneiro, II, IPI, PIS e COFINS **todos zerados**. O PDF da DI 26/0001505-3 (`DI423697`) mostra **duas** adições com valores:
   - **001 — pneus (4011.40.00):** VA R$ 231.338,22; II 14,40%; IPI 15,00%; PIS 2,00%; COFINS 9,50%.
   - **002 — câmaras (4013.90.00):** VA R$ 32.591,05; II 16,00%; IPI 9,75%.

   O PDF traz ainda a taxa Siscomex (R$ 291,62) e o total debitado.

   **Fase 0 da F5:** corrigir o extrator de DI e reprocessar só `erp.di` e `erp.di_adicao` das 4 DIs, com SQL revisado pela usuária. Isso corrige o acervo do D4 também. Sem isso, a conferência "motor × DI" compara com zero.
2. **Alíquotas:** a DI é documento primário do caso e já declara as alíquotas. O motor usa os parâmetros com fonte oficial (TEC/TIPI/Lei 10.865) e **confere contra a DI**. As taxas 2,68/12,35 da planilha da aula entram como **divergência registrada** (modelo didático × documento do caso), e não como cenário paralelo. A explicação do plano ("Lei 10.865 com adicional de 1%") não foi conferida e não deve ir para o texto sem fonte.
3. **Siscomex na base do ICMS:** é premissa com fonte (LC 87/1996, art. 13, V, "e"), conferida contra a guia DARE-GO de ICMS-importação já no banco.
4. Tirar o simulador (A4), as mudanças no D2 (A1) e a dependência de F3 (A5).

### F6 — Vendas 🔴 conceito
1. **A Rota Sul é do Simples Nacional, Anexo I** 🔎 (enquadramento homologado). Na venda, ICMS próprio, PIS/COFINS e IPI **não** são calculados "por fora": estão dentro do DAS. O que sai do DAS é o **ICMS-ST retido como substituto**. O motor do D3 calcula:
   - (a) a **alíquota efetiva e o DAS** sobre a receita, com **segregação** da receita com ST e da receita monofásica no PGDAS-D;
   - (b) o **ICMS-ST** (base com MVA, menos o ICMS da operação própria pela regra do Simples).

   O cálculo "regime normal" (ICMS próprio, IPI e PIS/COFINS por fora) só entra se a decisão §6 #1 mantiver o comparativo de regimes no D3. **Recomendação: comparativo para o D4.**
2. **IPI do importador no Simples:** é premissa a pesquisar e registrar (LC 123/2006 e Res. CGSN 140/2018). Não codificar antes da fonte.
3. **RBT12 da Rota Sul:** hoje é só texto 🔎, e `erp.apuracao` tem apenas PGDAS-D da **Meia Ponte** (empresa 3) 🔎. Registrar o RBT12 (R$ 2.878.147,98, resposta G-05) como **dado de entrada com fonte**, em premissa ou parâmetro da empresa 1. Não ler `erp.apuracao` para a Rota Sul.
4. **Reaproveitar `motor_contabil.aliquota_efetiva_simples()`** 🔎. Ela já faz o cálculo para os Anexos III e V do D1, homologados. Acrescentar a tabela do Anexo I no mesmo padrão, em vez de criar uma função paralela e cadastrar 6 faixas em tela.
5. **As operações vêm da Carta dos Sócios.** Listar as transações que a carta descreve como premissas, citando a página, e calcular só essas.
6. A MVA de 60% vem da planilha da aula. Precisa de fonte (legislação de GO) antes de virar parâmetro homologado.

### F2 — Fluxo e obrigações
1. Aprovado. A mudança em `bpmn.py` (`raias` e `gateway_label` opcionais, com os defaults do D1) é pequena e segura. Testar que o SVG do D1 sai **idêntico** (comparar a string antes e depois).
2. Cortes: tirar `classificacao_risco` (o valor `'alto_na'` não tem significado) e `status_cumprimento`, porque `aplica_rota_sul` mais a justificativa já cobrem. As "duas situações de risco" e as "três dúvidas" da aula vão para `consulta_normativa` (P10), não para esta tabela.
3. As etapas do fluxograma são os 7 passos da aula (slide 25), fixos no código. A obrigação aponta para a etapa por `etapa_fluxo`.

### F4 — Documentos fiscais
1. **Limitar às 4 NF-e de entrada de importação.** Tirar a lista geral dos 551 documentos, os filtros e a paginação: não é produto do D3 e é tempo gasto.
2. **O CFOP não foi extraído** 🔎. Os 6 itens da NF-e `DARE187550` estão sem CFOP; o valor dos itens soma o VA da DI (R$ 263.929,27). A leitura comentada precisa do CFOP 3.102. Corrigir junto com a extração das DIs (F5), ou exibir o campo como "não extraído — ver PDF" com o link do arquivo.
3. Comentar a NF-e de 13/02/2026, ligada à DI 26/0001505-3, alinhada à F5. Ela é da **Meia Ponte**: o texto depende da decisão §6 #2.

### F7 — Fechamento fiscal
1. **Não existe um mês com os 4 pilares para a mesma empresa** 🔎:
   - **Rota Sul (empresa 1):** sem documentos fiscais e com só 4 lançamentos (os da folha do D2).
   - **Meia Ponte (empresa 3):** tem PGDAS-D e guias, mas nenhum lançamento contábil.
   - **"Rota Sul" do D4 (empresa 2):** tem 1.873 lançamentos.

   A conciliação automática de 4 pilares não fecha com nenhuma escolha.
2. **Versão mínima:** a tabela `fechamento_fiscal_etapa` (OK como está) para a competência que a usuária escolher, com os 7 passos preenchidos. A conciliação automática fica **só** com os pilares que existem para a empresa escolhida. Se for a Meia Ponte: faturamento × PGDAS-D × DAS, e a contabilidade marcada como "sem dados", que já é uma divergência a registrar. Sem motor de conciliação genérico.
3. É a última estação e a primeira candidata ao corte do §5.

---

## C. Decisões que a usuária ainda precisa tomar (bloqueiam F4, F6 e F7)
As do plano-mestre, §6:
1. Parecer de regime e reforma: D3 ou D4? (Recomendação: D4.)
2. Meia Ponte no D3: só achado ou cenário de cálculo?
3. Competência do fechamento.
4. Produto da ficha: pneu 90/90-18, com a câmara opcional?
5. Executor.

---

## Rodada 2 (05/12/2026): conferência da 01_FASE1 e dos F# editados

**Veredito: Fase 1 + F8 liberadas para implantação**, com os ajustes abaixo já aplicados em `01_FASE1_ESQUELETO_011.md` e `F8_auditoria_nfse.md`.

Conferido no Supabase (produção):
- `emp:rota_sul_d2` existe (empresa 1); `dossie` D3 e D4 estão com `empresa_id` nulo. O UPDATE da Parte A funciona.
- Os nomes das restrições batem com os DROPs do plano: `consulta_normativa_empresa_id_numero_questao_key`, `empresa_decisao_preliminar_empresa_id_ordem_key`, `documento_secao_documento_check`, `d1_matriz_criterio_matriz_check` (não existe `criterio_conformidade_matriz_check`; o `IF EXISTS` cobre), `parametro_legal_categoria_check`, `auditoria_folha_tipo_registro_check`.
- Todos os blocos D1/D2 da `vw_pendencias_quarentena` filtram `ds.codigo`; ligar o D3 à empresa 1 **não duplica** linhas do D2. Os consumidores (`repo.py`, `emissor_dossie2.py`) filtram por `dossie`; o `acervo_referencia` já é excluído (desde a 007).
- `erp.produto` hoje só tem `id, chave, codigo_interno, descricao, ncm, cest, origem, origem_registro`: as colunas de quarentena são todas novas.

Ajustes aplicados:
1. **View a partir de produção, não da 006**: produção tem o bloco `orcamento_tributario` (007) que a 006 não tem. Recriar a partir de `pg_get_viewdef` (senão some um bloco do D1).
2. **Blocos D3 sem join com `erp.dossie`**: emitem `'D3'` literal. Com join por `empresa_id`, a NFS-e (empresa 4) e os parâmetros (empresa nula) sumiriam da view.
3. **Registro na `auditoria.schema_migration` (coluna `versao`)**.
4. **Numeração de consultas por dossiê**: `repo.salvar_consulta` calcula o próximo número só por empresa e o INSERT só trata D1/D2; ajustar junto com a troca da unicidade.
5. **`planilha_dossie3.py` esqueleto já na Fase 1** (o despacho do xlsx/zip no D3 quebraria).
6. **Migração antes do merge**: a prévia da Vercel lê produção; a 011 é compatível com o código atual. Contar as pendências D1/D2 antes e depois.
7. **F8**: chave da Horizonte é `emp:horizonte` (não `emp:horizonte_d3`); premissas da NFS-e com `empresa_id` da Rota Sul (empresa do D3) e `decisao_impactada = 'F8'`.

F5 e F6: incorporaram os bloqueios da rodada 1 (extrator das DIs como Fase 0; Simples Anexo I com RBT12 como entrada com fonte, MVA e IPI do importador como premissa). Revisar de novo só antes dos deploys #3 e #4.
