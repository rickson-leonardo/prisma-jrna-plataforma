-- D3 · SQL 21: textos dos Docs 00 a 03 (abertura antes das tabelas; análise e conclusão depois).
-- Por quê: os PDFs do D3 eram só tabelas, sem objetivo, contexto, método nem conclusão (o D2 tem 92 seções; o D3 tinha 4).
-- Padrão de posição (emissor_dossie3._secao_no_fim): código "analise_*", "conclusao*" ou ordem >= 50 vai depois das tabelas.
-- Textos sem valores calculados: remetem às tabelas, cujos números saem do motor.
-- Fontes: Aula 17 (slides 24–37), LC 123/2006, Conv. ICMS 142/2018, registros já homologados das estações F1–F3.
-- Status pendente_revisao: a RT revisa e homologa na tela, documento por documento.
-- Rodar UMA vez. Se rodar de novo, a trava para com "já aplicado" e nada é gravado.
-- Redigido com apoio de IA (Claude).
BEGIN;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM erp.documento_secao WHERE chave LIKE 'sec:d3:0_:%' AND documento IN ('d3_00_indice','d3_01_fluxo_obrigacoes','d3_02_parametrizacao','d3_03_produtos_ti')) THEN
    RAISE EXCEPTION 'SQL 21 já aplicado (os Docs 00 a 03 já têm texto). Não rode de novo.';
  END IF;
END $$;

INSERT INTO erp.documento_secao
  (chave, empresa_id, documento, ordem, codigo_secao, titulo, conteudo_md, origem_registro, status_validacao, dossie)
SELECT v.chave, e.id, v.documento, v.ordem, v.codigo, v.titulo, v.md, 'usuario', 'pendente_revisao', 'D3'
  FROM erp.empresa e,
  (VALUES
-- ===================== Doc 00 — Índice geral =====================
  ('sec:d3:00:apresentacao', 'd3_00_indice', 1, 'apresentacao', 'Apresentação do Dossiê 3',
$md$O Dossiê 3 trata do **setor fiscal** da Rota Sul Importadora Ltda.: como a empresa transforma cada operação (importar, vender, transferir, contratar serviço) em documento fiscal, tributo apurado e obrigação entregue ao fisco, e como o escritório confere esse caminho no fechamento do mês.

O trabalho foi feito pelo escritório PRISMA JRNA Auditoria e Contabilidade (Grupo G07), com a contadora responsável técnica (RT) aprovando cada registro. Ele responde ao roteiro da Aula 17 (setor fiscal do Simples Nacional), da Aula 22 (fechamento fiscal) e ao caso prático de auditoria de NFS-e.

**Escopo.** A Rota Sul tem matriz em Goiânia (GO), que importa e distribui pneus e câmaras de ar de motocicleta, e filial em Itajaí (SC). Pela Carta dos Sócios, a operação de Goiânia de 2026 (importações e vendas) foi conduzida pela Meia Ponte Pneus e Acessórios, empresa dos mesmos sócios. Por isso as DIs, as NF-e e as guias analisadas nos Docs 04 a 07 são da Meia Ponte. O D3 confere os tributos dessas operações; a questão societária (quem deveria ser o importador e se as duas empresas podem ficar no Simples) é tratada no Dossiê 4.$md$),
  ('sec:d3:00:como_ler', 'd3_00_indice', 2, 'como_ler', 'Como ler os documentos',
$md$- **Texto em página vertical e tabelas em página horizontal**, como manda o padrão visual do escritório (DMA-PRISMA). Cada documento abre com objetivo, contexto e método, mostra as tabelas e fecha com a análise e a conclusão.
- **Nenhum valor é digitado à mão.** Os números das tabelas saem do recálculo da plataforma a partir dos documentos do acervo (NF-e, DI, PGDAS-D, guias) e das alíquotas da lei. A planilha de memória de cálculo (arquivo 11) refaz as mesmas contas com fórmulas abertas.
- **Selo de homologação.** Cada linha mostra se já foi aprovada pela RT. O quadro de quarentena deste índice resume a situação por módulo.
- **Códigos dos achados.** NF-xx = leitura da NF-e de entrada (Doc 04); IMP-xx = tributos na importação (Doc 05); V-xx = tributos nas vendas (Doc 06); AUD-NFSE-xx = auditoria da NFS-e (Doc 08); PR-D3-xx = premissas (Doc 09).
- **Erros do caso.** O material do professor tem erros propositais. Quando o documento do caso diverge da lei, o grupo segue a lei e registra a diferença como achado.$md$),
  ('sec:d3:00:analise_mapa', 'd3_00_indice', 50, 'analise_mapa', 'Mapa dos produtos pedidos e onde estão',
$md$| Produto pedido (Aulas 17, 22 e caso da NFS-e) | Onde está |
|---|---|
| P1 — Fluxo do setor fiscal do Simples Nacional, com pontos de controle | Doc 01 |
| P2 — Tabela de obrigações com fonte oficial e aplicabilidade | Doc 01 |
| P3 — Checklist de parametrização da empresa | Doc 02 |
| P4 — Ficha do produto e resposta ao chamado do TI | Doc 03 |
| P5 — Leitura comentada da NF-e de entrada de importação | Doc 04 |
| P6 — Tributos na importação direta | Doc 05 e planilha (arquivo 11) |
| P7 — Tributos nas vendas de Goiânia (Carta dos Sócios) | Doc 06 e planilha |
| P8 — Roteiro de fechamento fiscal em 7 passos | Doc 07 |
| P9 — Auditoria da NFS-e com papel de trabalho e conclusão | Doc 08 |
| P10 — Riscos, dúvidas, premissas, fontes e declaração de IA | Docs 09 e 10 |

A matriz de produtos deste índice traz a nota média que o grupo deu a si mesmo em cada produto (autoavaliação pela régua de conformidade), e o registro de revisão (arquivo 12) explica cada correção feita até a entrega.$md$),
  ('sec:d3:00:conclusao', 'd3_00_indice', 90, 'conclusao', 'Síntese dos principais achados',
$md$- **Importação (Docs 04 e 05):** o ICMS-importação foi recolhido a menor nas quatro DIs, porque a base deixou de fora o PIS e a Cofins-importação (NF-01) e uma nota usou 17% em vez de 19% (NF-02). O PIS e a Cofins-importação de pneus e câmaras foram recolhidos com a alíquota antiga da Lei 10.865/2004 (IMP-01), o que aumenta ainda mais a base do ICMS (IMP-02).
- **Vendas (Doc 06):** o ICMS-ST foi retido a menor, porque as notas usam a margem de pneu de caminhão e, nas vendas para outros estados, a margem ajustada, que o optante não usa (V-01); duas notas para o Espírito Santo saíram sem ST (V-02). A revenda de importados deveria ir para o Anexo II do Simples e o IPI pago por DARF é indevido (V-03). O DIFAL pago a não contribuinte é indevido para o optante (V-04).
- **Fechamento (Doc 07):** as guias de fevereiro de 2026 estão pagas, mas abaixo do devido; o PGDAS-D precisa de retificação e a DeSTDA não tem recibo no acervo.
- **NFS-e (Doc 08):** a nota da Horizonte **não pode ser paga como está**: código de obra para serviço de projeto, ISS atribuído ao município errado e IRRF com alíquota de pagamento entre empresas privadas.
- **Riscos (Doc 09):** a divisão da operação entre Rota Sul e Meia Ponte pode levar o fisco a somar as receitas e excluir as empresas do Simples; o ICMS-ST interestadual sem inscrição nos estados de destino expõe a mercadoria a retenção em barreira fiscal.

Os valores de cada achado estão nas tabelas dos documentos indicados.$md$),
-- ===================== Doc 01 — Fluxo e obrigações =====================
  ('sec:d3:01:objetivo', 'd3_01_fluxo_obrigacoes', 1, 'objetivo', 'Objetivo e escopo',
$md$Este documento mostra **como uma operação da Rota Sul vira obrigação fiscal** e quais obrigações a empresa precisa cumprir, com a fonte oficial de cada uma. Ele responde aos produtos P1 (fluxo do setor fiscal) e P2 (tabela de obrigações) da Aula 17.

O escopo é o da empresa no caso: optante do Simples Nacional, porte EPP, comércio atacadista de pneus e câmaras importados diretamente da Índia, com vendas em Goiás e para outros estados (DF, MG e ES) e uma filial em Santa Catarina.$md$),
  ('sec:d3:01:como_ler', 'd3_01_fluxo_obrigacoes', 2, 'como_ler', 'Como ler o fluxo',
$md$O fluxo tem **sete etapas**, na ordem em que o trabalho acontece (Aula 17, slide 26):

1. **Captura** — receber todos os documentos do mês (NF-e de entrada e de saída, DI, guias, extratos). Controle: completude e duplicidade.
2. **Conferência** — comparar cada documento com o pedido, o cadastro e a operação. Controle: lista de divergências.
3. **Classificação** — dar a cada operação o CFOP, o CSOSN e o tratamento tributário certo. Controle: fonte, vigência e responsável.
4. **Escrituração** — registrar entradas, saídas e estoque nos livros. Controle: totais e cadastros conciliados.
5. **Apuração** — calcular o DAS, o ICMS-ST e os demais tributos fora do DAS. Controle: memória de cálculo reproduzível.
6. **Obrigação** — transmitir declarações e pagar guias no prazo. Controle: recibo e arquivo transmitido.
7. **Pós-entrega** — tratar o que deu errado e evitar que se repita. Controle: plano de correção e prevenção.

Cada etapa aparece no fluxograma com o seu controle principal e a contagem das obrigações da Tabela 1 ligadas a ela. As raias separam quem age: a **operação** (compras, vendas, logística), o **setor fiscal** do escritório e o **fisco** (Receita Federal, SEFAZ e prefeitura).$md$),
  ('sec:d3:01:criterio', 'd3_01_fluxo_obrigacoes', 3, 'criterio', 'Critério de aplicabilidade',
$md$Uma obrigação foi marcada como "aplica-se" quando a lei a exige para a situação concreta da empresa, e não só para o regime em geral. Para cada linha da Tabela 1 o grupo registrou o órgão, a esfera, a periodicidade, o prazo, a condição que torna a obrigação exigível, a norma, o link oficial e a data da consulta.

As obrigações que **não se aplicam** também ficam na tabela, com o motivo, porque mostrar por que algo não é devido faz parte do controle: é o que evita pagar o que não se deve (como aconteceu com o DARF de IPI e o DIFAL) e deixar de entregar o que se deve.$md$),
  ('sec:d3:01:analise', 'd3_01_fluxo_obrigacoes', 50, 'analise', 'Análise do inventário',
$md$**O que a empresa precisa cumprir.** Na captura e na conferência estão o registro das DIs no Siscomex e a emissão das NF-e (de entrada de importação e de saída). Na escrituração, os livros de Entradas e de Inventário. Na apuração e na obrigação, o PGDAS-D e o DAS, a DEFIS anual, o ICMS-importação por DARE, o ICMS-ST das vendas em Goiás por DARE, o ICMS-ST das vendas para outros estados por GNRE e a DeSTDA.

**O que não se aplica, e por quê.**

- **DARF de IPI na revenda:** no Simples, o IPI da revenda de importados está dentro do DAS (Anexo II) e o optante não tem crédito de IPI (LC 123/2006, arts. 13 e 23). Os DARFs pagos no caso são indevidos (Doc 06, V-03).
- **DIFAL do optante remetente:** o STF afastou a cobrança do diferencial de alíquota do optante em venda a não contribuinte de outro estado (ADI 5469 e Tema 1093). Há estados que ainda cobram, o que fica registrado como risco (Doc 06, V-04).
- **EFD ICMS/IPI:** o optante é dispensado enquanto a receita ficar abaixo do sublimite estadual.

**Pontos de controle que mais pesaram no caso.** A conferência (etapa 2) teria pegado a base do ICMS-importação sem PIS e Cofins; a classificação (etapa 3), a margem de ST errada; e a apuração (etapa 5), a falta de segregação do Anexo II.$md$),
  ('sec:d3:01:conclusao', 'd3_01_fluxo_obrigacoes', 90, 'conclusao', 'Conclusão',
$md$O inventário cobre todas as operações do caso: importação, venda interna, venda interestadual e transferência para a filial. As obrigações aplicáveis estão ligadas à etapa do fluxo em que nascem, e as não aplicáveis estão justificadas. O fluxo e a tabela passam a servir de roteiro para o fechamento mensal (Doc 07): a cada mês, o setor fiscal confere se cada obrigação da tabela foi cumprida e arquiva o recibo.$md$),
-- ===================== Doc 02 — Parametrização =====================
  ('sec:d3:02:objetivo', 'd3_02_parametrizacao', 1, 'objetivo', 'Objetivo',
$md$Este documento registra **como a matriz e a filial devem estar cadastradas** para emitir documentos e apurar tributos sem erro, e confirma que a Rota Sul pode continuar no Simples Nacional. Responde ao produto P3 (checklist da empresa) da Aula 17.

O enquadramento (porte, regime e CNAE principal) vem do Dossiê 2, já homologado, e aqui só é lido. O que o D3 acrescenta são os atributos fiscais de cada estabelecimento: inscrições, CRT, credenciamento de NF-e, certificado digital e habilitação de importador.$md$),
  ('sec:d3:02:enquadramento', 'd3_02_parametrizacao', 2, 'enquadramento', 'A Rota Sul cabe no Simples Nacional?',
$md$A pergunta do slide 28 da Aula 17 é se uma empresa com **matriz, filial e importação** pode ficar no regime. A resposta do grupo é **sim, com duas condições**:

1. **Filial e importação não impedem o Simples.** A LC 123/2006 não proíbe filiais nem a importação de mercadorias em geral. A receita que conta é a da empresa inteira (matriz mais filial), que precisa ficar abaixo do limite do regime; para o ICMS vale ainda o sublimite estadual. A vedação do art. 17, VIII, atinge quem importa **automóveis e motocicletas**. Pneus e câmaras não estão nela.
2. **Os CNAEs de motocicletas precisam sair do contrato.** O Dossiê 2 achou CNAEs de comércio de motocicletas e automóveis listados sob "importação". O D3 adota como premissa que a 3ª Alteração Contratual os retirou (PR-D3-02, Doc 09).

**Ponto de atenção:** a Meia Ponte tem os mesmos sócios e a mesma atividade. A Carta dos Sócios apresenta a divisão como forma de manter as duas empresas no Simples. Se o fisco somar as receitas, o limite pode ser ultrapassado, com exclusão do regime e cobrança retroativa (LC 123/2006, art. 3º, § 4º, IV e V, e art. 29). Esse é o Risco 1 do Doc 09 e é analisado no Dossiê 4.$md$),
  ('sec:d3:02:metodo', 'd3_02_parametrizacao', 3, 'metodo', 'Método do checklist',
$md$Cada estabelecimento foi conferido com os itens de validação de cadastro da Aula 17 (slide 35): inscrição estadual ativa, inscrição municipal, CRT coerente com o porte, CNAEs compatíveis com o Simples, credenciamento para emitir NF-e na UF, certificado digital válido e habilitação no Radar para importar. Cada item recebe "ok", "pendente" ou "não aplicável" com a observação que justifica.

**Dados que o caso não traz.** Inscrições, credenciamento, certificado e Radar não aparecem no material do professor. Como a empresa é fictícia, o grupo criou esses dados com formato válido e os declarou como premissa (PR-D3-01, Doc 09), em vez de deixar o cadastro incompleto. Nenhum desses dados muda tributo.$md$),
  ('sec:d3:02:analise', 'd3_02_parametrizacao', 50, 'analise', 'Controle de alteração',
$md$Toda mudança de cadastro fiscal passa a ter **vigência, responsável e aprovador**. O responsável pelos registros é o Grupo G07 e a aprovadora é a RT; a vigência começa em 01/01/2026, quando a empresa passou a EPP. Uma alteração futura (nova inscrição, mudança de CRT ou de CNAE) entra como nova versão com data de início, sem apagar a anterior, para que uma nota antiga possa sempre ser conferida com o cadastro que valia na data.

O quadro "Duas 'Rota Sul'" registra uma divergência do próprio caso: o material do Dossiê 4 traz outra Rota Sul, em Joinville (SC), com outro CNPJ. Os dois cadastros foram mantidos separados, sem fusão, até a análise do D4.$md$),
  ('sec:d3:02:conclusao', 'd3_02_parametrizacao', 90, 'conclusao', 'Conclusão',
$md$Matriz e filial estão aptas a operar no Simples Nacional, com CRT 1, todos os itens do checklist conferidos e os dados ausentes do caso declarados como premissa. A filial de Itajaí não importa, por isso o Radar não se aplica a ela. Ficam como ponto de acompanhamento: a comprovação do arquivamento da 3ª Alteração Contratual na JUCEG (premissa PR-D3-02) e a análise conjunta das receitas com a Meia Ponte no Dossiê 4.$md$),
-- ===================== Doc 03 — Produto e chamado do TI =====================
  ('sec:d3:03:objetivo', 'd3_03_produtos_ti', 1, 'objetivo', 'Objetivo',
$md$O TI da Rota Sul abriu um chamado pedindo os códigos fiscais do pneu 90/90-18 57P para configurar o sistema de faturamento nas operações de importação direta, venda em Goiás, venda de Goiás para Santa Catarina e transferência da matriz para a filial (Aula 17, slides 30 e 34). Este documento traz a **ficha fiscal do produto** e a **resposta ao chamado**, e responde ao produto P4.

A câmara de ar foi incluída porque vem nas mesmas DIs e notas do pneu e tem margem de ST diferente.$md$),
  ('sec:d3:03:metodo', 'd3_03_produtos_ti', 2, 'metodo', 'Como a ficha está organizada',
$md$A ficha separa os dados em três grupos, porque cada um tem uma origem e um dono diferentes:

- **Fixos do produto** — descrição, NCM, CEST, origem, unidade e GTIN. Mudam só se o produto mudar. Ficam na ficha do produto.
- **Variam por operação** — CFOP, CSOSN, CST de PIS/Cofins e de IPI e a existência de ST. Dependem de para onde e para quem se vende. Ficam na tabela de operações.
- **Exigem pesquisa** — margem de ST de cada estado e acordos entre estados. Mudam com a lei e precisam de fonte e data de consulta. Ficam na tabela de parâmetros legais, cujas fontes estão no Doc 09.

O pneu é classificado na NCM 4011.40.00 (pneu novo de borracha para motocicleta) e no CEST 16.003.00; a câmara, na NCM 4013.90.00 e no CEST 16.008.00 (Convênio ICMS 142/2018, Anexo XVI). Os dois têm origem 1 (importação direta).$md$),
  ('sec:d3:03:analise_resposta', 'd3_03_produtos_ti', 50, 'analise_resposta', 'Resposta ao chamado do TI',
$md$> **Para:** TI da Rota Sul · **De:** setor fiscal (PRISMA JRNA) · **Assunto:** códigos fiscais do pneu 90/90-18 57P
>
> Configurar as quatro operações conforme a tabela de operações deste documento:
>
> 1. **Importação direta** — NF-e de entrada de emissão própria, CFOP 3.102, CSOSN 900, PIS/Cofins CST 98, IPI CST 49, sem ST. Os tributos da importação são pagos no desembaraço, fora do DAS; a nota informa a DI.
> 2. **Venda em Goiás** — CFOP 5.403, CSOSN 202, PIS/Cofins e IPI CST 99, **com ST**. Como importadora, a empresa é a substituta tributária e retém o ICMS-ST na nota.
> 3. **Venda de Goiás para Santa Catarina** — CFOP 6.403, CSOSN 202, PIS/Cofins e IPI CST 99, **com ST** pelo acordo entre os estados para pneus (Convênio ICMS 85/1993). O ICMS-ST vai para SC, por GNRE, salvo inscrição de substituto em SC. Se o comprador não for contribuinte, não há ST.
> 4. **Transferência da matriz para a filial** — CFOP 6.409, CSOSN 400, PIS/Cofins CST 49, IPI CST 99, **sem ICMS e sem ST**. A transferência entre estabelecimentos da mesma empresa não tem ICMS (STF, ADC 49; LC 204/2023) e o Convênio 142/2018 (cláusula nona, II) afasta a ST quando o destino não é varejista; a ST é retida depois, na venda feita pela filial.
>
> A margem de ST de cada estado não deve ficar fixa no cadastro do produto: o sistema deve buscá-la na tabela de parâmetros, que tem a data de vigência.$md$),
  ('sec:d3:03:analise_correcoes', 'd3_03_produtos_ti', 51, 'analise_correcoes', 'Correções em relação à proposta inicial',
$md$A revisão corrigiu dois pontos da primeira versão:

- **Transferência com ST.** A proposta inicial marcava ST na transferência da matriz para a filial. A cláusula nona, II, do Convênio 142/2018 afasta a ST na transferência interestadual quando o destino não é varejista; a ST cabe na venda seguinte, feita pela filial.
- **CEST da câmara de ar.** A primeira versão usava 16.006.00, que no Anexo XVI do Convênio 142/2018 é o de pneus recauchutados. O correto para câmara de ar é 16.008.00.

**Por que o CFOP fica na operação e não no produto:** o mesmo pneu recebe quatro CFOPs diferentes conforme a operação. Se o código ficasse fixo no cadastro do produto, a nota de transferência sairia com o CFOP de venda.$md$),
  ('sec:d3:03:conclusao', 'd3_03_produtos_ti', 90, 'conclusao', 'Conclusão',
$md$O pneu e a câmara têm ficha fiscal completa e o TI recebe os códigos das quatro operações com a fonte de cada um. Ficam dois pontos para o cadastro: atualizar a origem do fornecedor, que aparece como "Singapura/China" quando o exportador das DIs é da Índia (Doc 04, NF-04), e criar a ficha do pneu PN-8018, que aparece em nota sem cadastro (NF-05).$md$)
  ) AS v(chave, documento, ordem, codigo, titulo, md)
 WHERE e.chave = 'emp:rota_sul_d2';

DO $$
BEGIN
  IF (SELECT count(*) FROM erp.documento_secao
       WHERE dossie = 'D3' AND documento IN ('d3_00_indice','d3_01_fluxo_obrigacoes','d3_02_parametrizacao','d3_03_produtos_ti')) <> 19 THEN
    RAISE EXCEPTION 'Esperadas 19 seções nos Docs 00 a 03; nada foi gravado.';
  END IF;
END $$;

SELECT documento, ordem, titulo, length(conteudo_md) AS caracteres FROM erp.documento_secao
 WHERE dossie = 'D3' AND documento IN ('d3_00_indice','d3_01_fluxo_obrigacoes','d3_02_parametrizacao','d3_03_produtos_ti')
 ORDER BY documento, ordem;

COMMIT;
