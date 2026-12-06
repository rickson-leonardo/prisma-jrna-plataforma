-- D4 · SQL 03: estrutura (abertura/método/mapa) e vagas dos Docs 00, 01, 05, 07 e 08.
-- Por quê: cria a estrutura textual sem números calculados digitados e reserva as seções
-- normativas, comparativas, de recomendação e de parecer ético-jurídico ("Em redação pela RT").
-- Padrão de posição: abertura/método com ordem < 50 (antes das tabelas); análise, vagas e conclusão com ordem >= 50 (depois das tabelas).
-- Status pendente_revisao: a RT redige/revisa e homologa na plataforma, documento por documento.
-- Rodar UMA vez após a migração 015_d4_documentos.sql. Se rodar de novo, a trava interrompe com "já aplicado".
BEGIN;

DO $$
BEGIN
  IF EXISTS (
    SELECT 1
      FROM erp.documento_secao
     WHERE chave LIKE 'sec:d4:00:%'
  ) THEN
    RAISE EXCEPTION '03_vagas_docs_claude já aplicado (seções do Doc 00 já existem). Não rode de novo.';
  END IF;
END $$;

INSERT INTO erp.documento_secao
  (chave, empresa_id, documento, ordem, codigo_secao, titulo, conteudo_md, origem_registro, status_validacao, dossie)
SELECT v.chave, e.id, v.documento, v.ordem, v.codigo, v.titulo, v.md, 'usuario', 'pendente_revisao', 'D4'
  FROM erp.empresa e,
  (VALUES
-- ===================== Doc 00 — Índice geral =====================
  ('sec:d4:00:apresentacao', 'd4_00_indice', 1, 'apresentacao', 'Apresentação da consulta dos sócios',
$md$O Dossiê 4 responde à **consulta complementar dos sócios** da Rota Sul Importadora Ltda. (matriz em Joinville/SC e filial em Itajaí/SC) e da Meia Ponte Pneus e Acessórios Ltda. – ME (Goiânia/GO) sobre a forma de apuração de IBS e CBS na Reforma Tributária a partir de 2027, na hipótese de permanência no Simples Nacional.

O trabalho foi elaborado pelo escritório PRISMA JRNA Auditoria e Contabilidade (Grupo G07), com revisão e homologação pela contadora responsável técnica (RT). Ele complementa o diagnóstico tributário do Dossiê 3 sem pressupor migração de regime, comparando o **Modelo A (Simples integral)** — recolhimento de IBS e CBS dentro do DAS — e o **Modelo B (Simples híbrido)** — permanência no Simples Nacional para os demais tributos com apuração regular de IBS e CBS fora do DAS.

**Escopo das duas empresas.** Conforme a Carta dos Sócios de 14/09/2026, a Meia Ponte é conduzida na prática pelos mesmos sócios da Rota Sul, embora conste em nome de terceira pessoa da família. Por isso, todos os levantamentos documentais, simulações e análises de enquadramento examinam cada empresa isoladamente e o conjunto das duas operações.$md$),

  ('sec:d4:00:como_ler', 'd4_00_indice', 2, 'como_ler', 'Como ler os documentos',
$md$- **Texto em página vertical e tabelas largas em página horizontal**, seguindo o padrão visual do escritório (DMA-PRISMA). Cada documento abre com objetivo e método, apresenta as tabelas apuradas e fecha com análise, parecer ou conclusão.
- **Nenhum número calculado é digitado no texto.** Os valores das tabelas vêm da apuração padronizada sobre os documentos do acervo (contabilidade, extratos bancários, NF-e, CT-e, NFS-e, contratos de câmbio, guias e PGDAS-D), e a planilha de memória de cálculo (arquivo 12) reproduz as mesmas contas com fórmulas abertas.
- **Selo de homologação e quarentena.** Cada registro indica se foi homologado pela RT. O quadro de quarentena deste índice resume as pendências por bloco antes da emissão definitiva.
- **Divisão de responsabilidade editorial.** Os levantamentos quantitativos e documentais (Docs 02, 03, 04, 06, 09, 10 e 11) expõem os fatos apurados e remetem às evidências. As respostas normativas, a avaliação estratégica da simulação, a recomendação preliminar, o parecer sobre a Carta dos Sócios e a síntese final (Docs 01, 05, 07, 08 e conclusão deste índice) ficam reservadas à redação da RT.$md$),

  ('sec:d4:00:analise_mapa', 'd4_00_indice', 50, 'analise_mapa', 'Mapa dos 18 itens da seção 10 e onde estão',
$md$| Item obrigatório (seção 10 do Documento 1) | Onde está |
|---|---|
| 1 — Apresentação da consulta dos sócios | Doc 00 |
| 2 — Síntese das regras aplicáveis | Doc 01 |
| 3 — Levantamento documental | Doc 02 |
| 4 — Análise de enquadramento e do limite do Simples (Rota Sul, Meia Ponte e conjunto) | Doc 02 |
| 5 — Análise do perfil dos clientes | Doc 03 |
| 6 — Análise do perfil dos fornecedores | Doc 04 |
| 7 — Análise das compras e importações | Doc 04 |
| 8 — Simulação do Simples integral | Doc 05 e planilha (arquivo 12) |
| 9 — Simulação do Simples híbrido | Doc 05 e planilha (arquivo 12) |
| 10 — Quadro comparativo | Doc 05 e planilha (arquivo 12) |
| 11 — Vantagens, desvantagens e riscos | Doc 05 |
| 12 — Divergências identificadas entre a carta dos sócios e os documentos | Doc 06 |
| 13 — Informações não localizadas | Doc 06 |
| 14 — Documentos adicionais necessários | Doc 06 |
| 15 — Recomendação preliminar | Doc 07 |
| 16 — Providências para 2027 | Doc 07 |
| 17 — Referências oficiais | Docs 01 e 10 |
| 18 — Matriz de evidências documentais | Doc 09 |

O pacote inclui ainda o parecer complementar sobre a Carta dos Sócios (Doc 08), a declaração de uso de inteligência artificial (Doc 11), a planilha de memória de cálculo com fórmulas abertas (arquivo 12) e o registro de revisão do dossiê (arquivo 13). O quadro de conformidade deste índice consolida a autoavaliação pela régua do Dossiê 4.$md$),

  ('sec:d4:00:conclusao', 'd4_00_indice', 90, 'conclusao', 'Síntese final do Dossiê 4',
$md$Em redação pela RT — aguarda síntese executiva final após o preenchimento dos Docs 01, 05, 07 e 08.$md$),

-- ===================== Doc 01 — Fundamentação normativa (Parte I) =====================
  ('sec:d4:01:objetivo', 'd4_01_normas', 1, 'objetivo', 'Objetivo e escopo da fundamentação normativa',
$md$Este documento reúne a **fundamentação normativa** sobre a permanência no Simples Nacional na Reforma Tributária e sobre a escolha entre o Simples integral (Modelo A) e o Simples híbrido (Modelo B) para apuração de IBS e CBS a partir de 2027.

Ele responde aos itens 2 (síntese das regras aplicáveis) e 17 (referências oficiais) da seção 10 e às treze questões da Parte I do Documento 1 do Dossiê 4, servindo de base jurídica para as análises documentais, para a simulação comparativa (Doc 05) e para a recomendação preliminar (Doc 07).$md$),

  ('sec:d4:01:metodo', 'd4_01_normas', 2, 'metodo', 'Método de pesquisa e fontes oficiais',
$md$Cada resposta normativa deve indicar expressamente a fonte oficial utilizada (lei, artigo, parágrafo, inciso, resolução ou pergunta oficial), acompanhada do endereço oficial e da data de consulta consolidados na tabela de referências deste documento e do Doc 10.

O levantamento observa o conjunto mínimo exigido pelo enunciado: Lei Complementar nº 214/2025, Lei Complementar nº 123/2006, regulamentação do Comitê Gestor do Simples Nacional (incluindo a Resolução CGSN nº 186/2026), Perguntas e Respostas do Simples Nacional e orientações oficiais da Receita Federal do Brasil e do Comitê Gestor do IBS. Qualquer ponto sem dispositivo oficial localizado deve constar expressamente como pendente de confirmação.$md$),

  ('sec:d4:01:parte_i_regime', 'd4_01_normas', 50, 'parte_i_regime', 'Parte I — Simples Nacional, IBS/CBS e modalidades de recolhimento',
$md$Em redação pela RT — aguarda respostas normativas da Parte I (perguntas 1 a 4): continuidade do Simples Nacional após a Reforma Tributária, tratamento de IBS e CBS no regime, modalidades integral e híbrida e permanência no Simples na opção pelo regime regular de IBS e CBS, com citação das fontes oficiais.$md$),

  ('sec:d4:01:parte_i_creditos_imp', 'd4_01_normas', 60, 'parte_i_creditos_imp', 'Parte I — Créditos de IBS/CBS e incidência na importação',
$md$Em redação pela RT — aguarda respostas normativas da Parte I (perguntas 5 a 8): vedação ou aproveitamento de créditos próprios no Simples integral e no Simples híbrido, crédito transferível aos clientes e regras de incidência de IBS e CBS na importação direta por optante do Simples, com citação das fontes oficiais.$md$),

  ('sec:d4:01:parte_i_opcao_prazos', 'd4_01_normas', 70, 'parte_i_opcao_prazos', 'Parte I — Opção, prazos, cancelamento, obrigações e fontes',
$md$Em redação pela RT — aguarda respostas normativas da Parte I (perguntas 9 a 13): abrangência da opção (por empresa ou por estabelecimento), prazos e efeitos da opção e do cancelamento, possibilidade de alteração, obrigações e controles adicionais no modelo híbrido e consolidação das fontes oficiais.$md$),

  ('sec:d4:01:conclusao', 'd4_01_normas', 90, 'conclusao', 'Síntese normativa',
$md$Em redação pela RT — aguarda fechamento da síntese normativa da Parte I após a revisão das fontes oficiais aplicáveis à Rota Sul e à Meia Ponte.$md$),

-- ===================== Doc 05 — Simulação integral × híbrido =====================
  ('sec:d4:05:objetivo', 'd4_05_simulacao', 1, 'objetivo', 'Objetivo e escopo da simulação comparativa',
$md$Este documento compara quantitativa e qualitativamente o **Modelo A (Simples integral)** e o **Modelo B (Simples híbrido)** para a Rota Sul, para a Meia Ponte e para o conjunto das duas operações, atendendo aos itens 8, 9, 10 e 11 da seção 10 e às seções 5 e 9 do Documento 1 do Dossiê 4.

Os cálculos são apresentados em base mensal (média do período de referência) e em projeção anual, reproduzidos tanto sobre as premissas do enunciado quanto sobre os valores apurados diretamente nos documentos do acervo, permitindo verificar eventual sensibilidade entre os dois cenários.$md$),

  ('sec:d4:05:metodo', 'd4_05_simulacao', 2, 'metodo', 'Método de cálculo das fórmulas A e B e leitura do quadro comparativo',
$md$As tabelas deste documento aplicam de forma uniforme as fórmulas da seção 5 do enunciado sobre as bases mensais consolidadas (e respectiva projeção anual obtida pela multiplicação da média mensal pelos meses do ano), usando a alíquota conjunta hipotética do regime regular e o percentual efetivo hipotético dentro do DAS registrados nas tabelas:

- **Modelo A (Simples integral):** o valor hipotético de IBS e CBS no DAS corresponde à receita bruta total multiplicada pelo percentual efetivo hipotético no DAS; a empresa não apropria crédito próprio sobre aquisições; o crédito hipotético dos clientes pessoas jurídicas corresponde às vendas B2B multiplicadas pelo mesmo percentual efetivo hipotético no DAS.
- **Modelo B (Simples híbrido):** o débito sobre vendas resulta da receita bruta total multiplicada pela alíquota conjunta hipotética; o crédito sobre aquisições resulta do total de aquisições potencialmente creditáveis multiplicado pela alíquota conjunta hipotética; o valor líquido hipotético corresponde à diferença entre o débito sobre vendas e o crédito sobre aquisições; o crédito hipotético dos clientes pessoas jurídicas corresponde às vendas B2B multiplicadas pela alíquota conjunta hipotética.
- **Caráter didático das alíquotas:** os percentuais adotados na simulação constituem premissas exclusivamente didáticas para comparar a lógica econômica dos dois modelos e não representam alíquotas oficiais ou definitivas. Os valores numéricos de ambos os cenários e as diferenças linha a linha constam nas tabelas deste documento e na planilha de memória de cálculo (arquivo 12).
- **Quadro comparativo (seção 9):** consolida o confronto entre Simples integral e Simples híbrido nos critérios obrigatórios de permanência no regime, forma de recolhimento, créditos próprios e dos clientes, efeitos em vendas B2B e B2C, preços e margens, complexidade operacional, sistemas, capital de giro, riscos, vantagens e desvantagens.$md$),

  ('sec:d4:05:analise_comparativa', 'd4_05_simulacao', 50, 'analise_comparativa', 'Vantagens, desvantagens, riscos, capital de giro e leitura estratégica',
$md$Em redação pela RT — aguarda análise estratégica dos resultados das tabelas e do quadro comparativo: vantagens, desvantagens, riscos, efetividade dos créditos nas aquisições e importações, impacto sobre clientes B2B e B2C, preços e margens, capital de giro, sistemas e custos de conformidade.$md$),

  ('sec:d4:05:conclusao', 'd4_05_simulacao', 90, 'conclusao', 'Conclusão da simulação comparativa',
$md$Em redação pela RT — aguarda síntese conclusiva do confronto entre Modelo A (Simples integral) e Modelo B (Simples híbrido) para a Rota Sul, para a Meia Ponte e para o conjunto.$md$),

-- ===================== Doc 07 — Recomendação e providências para 2027 =====================
  ('sec:d4:07:objetivo', 'd4_07_recomendacao', 1, 'objetivo', 'Objetivo e escopo da recomendação preliminar',
$md$Este documento estrutura a **recomendação preliminar** sobre o modelo de apuração de IBS e CBS e o plano de **providências preparatórias para 2027**, atendendo aos itens 15 e 16 da seção 10 e à seção 11 do Documento 1 do Dossiê 4.

Nos termos da seção 11 do enunciado, a conclusão técnica pode indicar a permanência no Simples integral, a adoção do Simples híbrido ou a impossibilidade de recomendar uma alternativa diante da insuficiência de informações. A decisão deve articular a fundamentação normativa (Doc 01), o enquadramento e o perfil operacional (Docs 02 a 04), a simulação comparativa (Doc 05), as divergências e lacunas documentais (Doc 06), o parecer sobre a Carta dos Sócios (Doc 08) e a matriz de evidências (Doc 09).$md$),

  ('sec:d4:07:recomendacao_preliminar', 'd4_07_recomendacao', 50, 'recomendacao_preliminar', 'Recomendação preliminar fundamentada',
$md$Em redação pela RT — aguarda definição da recomendação preliminar entre Simples integral, Simples híbrido ou impossibilidade de recomendação diante das lacunas documentais e do enquadramento conjunto da Rota Sul e da Meia Ponte.$md$),

  ('sec:d4:07:providencias_2027', 'd4_07_recomendacao', 70, 'providencias_2027', 'Providências para 2027',
$md$Em redação pela RT — aguarda plano de providências contábeis, fiscais, documentais, societárias e de sistemas para 2027, compatível com a recomendação preliminar e os prazos normativos.$md$),

  ('sec:d4:07:conclusao', 'd4_07_recomendacao', 90, 'conclusao', 'Conclusão e condicionantes do encaminhamento',
$md$Em redação pela RT — aguarda encerramento formal das condicionantes e dos próximos passos junto à administração das empresas.$md$),

-- ===================== Doc 08 — Parecer sobre a Carta dos Sócios =====================
  ('sec:d4:08:objetivo', 'd4_08_parecer_carta', 1, 'objetivo', 'Contexto e pontos alegados na Carta dos Sócios',
$md$Este documento complementar organiza o **parecer técnico, tributário e ético** sobre os fatos relatados na Carta dos Sócios de 14/09/2026 e confrontados com os registros do acervo documental.

Os principais pontos alegados na carta que exigem apreciação pela RT são:

- **Titularidade e gestão de fato:** a Meia Ponte consta em nome de terceira pessoa da família, mas as negociações com fornecedores, a formação de preços, o atendimento a clientes e a movimentação bancária são conduzidos pelos sócios da Rota Sul, sem contrato escrito entre as partes.
- **Divisão societária com finalidade tributária:** os sócios informam expressamente que a operação foi repartida em dois cadastros para manter cada empresa abaixo do limite do Simples Nacional, reconhecendo que a Meia Ponte atua como frente complementar da mesma atividade.
- **Fluxos financeiros com sócios e pró-labore:** há aportes e retiradas via transferências bancárias para contas pessoais dos sócios e pagamentos mensais de pró-labore à titular formal, cujos totais constam nas tabelas deste documento e do Doc 06.
- **Faturamento informado na carta versus documentos fiscais e PGDAS-D:** os valores mencionados na carta divergem dos montantes apurados na contabilidade, nas NF-e emitidas e nas apurações declaradas no PGDAS-D (incluindo competência com emissão de notas sem declaração localizada), conforme detalhado nas tabelas de conciliação e divergências (Docs 02 e 06).
- **Pedido de manutenção e discrição:** os sócios solicitam manter a estrutura inalterada até o fim do exercício para permanecer abaixo do teto do regime e pedem tratamento discreto do assunto.

Os fatos numéricos e as evidências documentais de suporte constam nas tabelas deste documento, dos Docs 02 e 06 e da matriz de evidências (Doc 09), reservando-se integralmente à RT o juízo jurídico, tributário e ético nas seções seguintes.$md$),

  ('sec:d4:08:parecer_grupo_economico', 'd4_08_parecer_carta', 50, 'parecer_grupo_economico', 'Parecer sobre grupo econômico e limite do Simples Nacional',
$md$Em redação pela RT — aguarda parecer jurídico-tributário sobre a configuração de grupo econômico de fato, interposição de pessoa, soma das receitas frente ao teto da LC 123/2006 e riscos de exclusão retroativa do Simples Nacional.$md$),

  ('sec:d4:08:parecer_receita_pgdas', 'd4_08_parecer_carta', 60, 'parecer_receita_pgdas', 'Parecer sobre receita declarada no PGDAS-D versus NF-e',
$md$Em redação pela RT — aguarda parecer tributário sobre as divergências mensais entre o faturamento declarado no PGDAS-D e as NF-e emitidas pela Meia Ponte, a ausência de PGDAS-D em competência com faturamento e o plano de regularização fiscal.$md$),

  ('sec:d4:08:etica_profissional', 'd4_08_parecer_carta', 70, 'etica_profissional', 'Ética profissional e resposta ao pedido de manutenção e discrição',
$md$Em redação pela RT — aguarda posicionamento ético fundamentado na NBC PG 01 sobre o pedido dos sócios de manter a situação até dezembro e tratá-la com discrição, abrangendo independência profissional, recusa de conivência, comunicação formal e sigilo.$md$),

  ('sec:d4:08:conclusao', 'd4_08_parecer_carta', 90, 'conclusao', 'Conclusão do parecer sobre a Carta dos Sócios',
$md$Em redação pela RT — aguarda consolidação conclusiva do parecer sobre a Carta dos Sócios e definição das condições éticas e técnicas para continuidade da atuação do escritório.$md$)
  ) AS v(chave, documento, ordem, codigo, titulo, md)
 WHERE e.chave = 'emp:rota_sul_d4';

DO $$
DECLARE
  v_total   integer;
  v_vagas   integer;
BEGIN
  SELECT count(*),
         count(*) FILTER (WHERE conteudo_md LIKE '%Em redação pela RT%')
    INTO v_total, v_vagas
    FROM erp.documento_secao
   WHERE dossie = 'D4'
     AND documento IN ('d4_00_indice', 'd4_01_normas', 'd4_05_simulacao', 'd4_07_recomendacao', 'd4_08_parecer_carta');

  IF v_total <> 23 THEN
    RAISE EXCEPTION 'Esperadas 23 seções nos Docs 00, 01, 05, 07 e 08; encontradas %. Nada foi gravado.', v_total;
  END IF;

  IF v_vagas <> 14 THEN
    RAISE EXCEPTION 'Esperadas 14 vagas com "Em redação pela RT"; encontradas %. Nada foi gravado.', v_vagas;
  END IF;
END $$;

SELECT documento, ordem, codigo_secao, titulo, length(conteudo_md) AS caracteres
  FROM erp.documento_secao
 WHERE dossie = 'D4'
   AND documento IN ('d4_00_indice', 'd4_01_normas', 'd4_05_simulacao', 'd4_07_recomendacao', 'd4_08_parecer_carta')
 ORDER BY documento, ordem;

COMMIT;
