-- D3 · SQL 23: textos dos Docs 07 (fechamento fiscal) e 08 (auditoria da NFS-e).
-- Mesmo padrão dos SQL 21 e 22. A conclusão já homologada do Doc 08 só muda de ordem (vai para 90).
-- Textos sem valores calculados: remetem às tabelas, cujos números saem do motor.
-- Status pendente_revisao: a RT revisa e homologa na tela.
-- Rodar UMA vez, depois do SQL 22. Se rodar de novo, a trava para com "já aplicado".
-- Redigido com apoio de IA (Claude).
BEGIN;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM erp.documento_secao WHERE chave = 'sec:d3:06:objetivo') THEN
    RAISE EXCEPTION 'Rode antes o SQL 22.';
  END IF;
  IF EXISTS (SELECT 1 FROM erp.documento_secao WHERE chave IN ('sec:d3:07:objetivo','sec:d3:08:objetivo')) THEN
    RAISE EXCEPTION 'SQL 23 já aplicado (os Docs 07 e 08 já têm texto novo). Não rode de novo.';
  END IF;
END $$;

UPDATE erp.documento_secao SET ordem = 90
 WHERE dossie = 'D3' AND chave = 'sec:d3:08:conclusao';

INSERT INTO erp.documento_secao
  (chave, empresa_id, documento, ordem, codigo_secao, titulo, conteudo_md, origem_registro, status_validacao, dossie)
SELECT v.chave, e.id, v.documento, v.ordem, v.codigo, v.titulo, v.md, 'usuario', 'pendente_revisao', 'D3'
  FROM erp.empresa e,
  (VALUES
-- ===================== Doc 07 — Fechamento fiscal =====================
  ('sec:d3:07:objetivo', 'd3_07_fechamento', 1, 'objetivo', 'Objetivo',
$md$Este documento aplica o **roteiro de fechamento fiscal** da Aula 22 a um mês real do caso, fevereiro de 2026, e responde ao produto P8. Fevereiro foi escolhido porque o acervo tem, para esse mês, todos os tipos de documento do fluxo: notas de venda, uma importação completa (DI 26/0001505-3, nota de entrada e guias), o PGDAS-D com o DAS e as guias de ICMS-ST.

Fechar o mês é chegar a um ponto em que o setor fiscal pode afirmar: os documentos estão todos aqui, os tributos foram apurados com memória de cálculo, as declarações foram transmitidas, as guias foram pagas no valor certo e as provas estão arquivadas. Quando algum desses pontos falha, o fechamento registra a divergência, a causa, o impacto, o responsável e o prazo.$md$),
  ('sec:d3:07:metodo', 'd3_07_fechamento', 2, 'metodo', 'Método: os sete passos',
$md$O roteiro tem sete passos (Aula 22, slide 16), feitos nesta ordem porque cada um usa o resultado do anterior:

1. **Confirmar cadastro** — regime, CRT, CNAE, inscrições e ficha dos produtos (Docs 02 e 03).
2. **Reunir documentos** — notas de entrada e saída, DI, guias, extratos e apurações do mês (Doc 04).
3. **Conciliar faturamento** — receita das notas × receita declarada no PGDAS-D.
4. **Apurar tributos** — recalcular cada tributo com memória reproduzível (Docs 05 e 06).
5. **Transmitir declarações** — PGDAS-D, DeSTDA e demais obrigações do inventário (Doc 01).
6. **Conferir guias** — DAS, DARE-GO, GNRE e DARF: devido × pago.
7. **Arquivar evidências** — memórias, recibos, guias e comprovantes ligados a cada obrigação.

**Como ler as tabelas.** A Tabela 1 mostra quais pilares de informação existem para o mês (notas, PGDAS-D, guias, contabilidade). A Tabela 2 confronta, tributo a tributo, o valor devido pelo recálculo, o declarado e o pago. A Tabela 3 registra cada passo com a situação, a divergência encontrada, a causa, o impacto, o responsável e o prazo.$md$),
  ('sec:d3:07:analise', 'd3_07_fechamento', 50, 'analise', 'Plano de regularização',
$md$O mês de fevereiro de 2026 **não pode ser dado como encerrado**. Dos sete passos, a reunião de documentos e a conciliação do faturamento estão concluídas; o arquivamento está em andamento; e quatro passos têm divergência:

| Passo | O que falta | Responsável | Prazo |
|---|---|---|---|
| 1. Confirmar cadastro | Corrigir a origem do produto (NF-04), criar a ficha do PN-8018 (NF-05) e tirar o "ME" do nome empresarial (V-05) | Grupo G07; aprovação da RT | Antes da próxima NF-e; nome na próxima alteração contratual |
| 4. Apurar tributos | Recalcular PIS/Cofins e ICMS da importação, ICMS-ST pela margem certa e DAS com o Anexo II | RT, com validação do professor | Antes da retificação |
| 5. Transmitir declarações | Retificar o PGDAS-D com a segregação do Anexo II e comprovar a DeSTDA | RT | Até a entrega do D4 (14/12/2026) |
| 6. Conferir guias | Pagar as guias complementares com juros e multa de mora (denúncia espontânea, CTN, art. 138) e pedir a restituição do DARF de IPI | RT; pagamento pelos sócios | Junto com a retificação |
| 7. Arquivar evidências | Arquivar as retificações e as guias complementares | Grupo G07 | Até a entrega do D4 |

A conciliação bancária não entra no fechamento fiscal: o pilar contábil não tem dados no D3 e fica para o Dossiê 4.$md$),
  ('sec:d3:07:conclusao', 'd3_07_fechamento', 90, 'conclusao', 'Conclusão',
$md$O roteiro funcionou como controle: os erros encontrados nos Docs 04 a 06 aparecem aqui como divergências de passos concretos, cada um com causa, responsável e prazo. A causa comum é de **parametrização**: alíquotas antigas na importação, margem de ST de outro produto e receita de importados apurada no anexo errado. Corrigir o cadastro e a tabela de parâmetros (passo 1) evita que os mesmos erros se repitam nos meses seguintes. Os demais meses de 2026 devem passar pelo mesmo roteiro depois da regularização de fevereiro.$md$),
-- ===================== Doc 08 — Auditoria da NFS-e =====================
  ('sec:d3:08:objetivo', 'd3_08_auditoria_nfse', 1, 'objetivo', 'Objetivo e contexto',
$md$Este documento responde ao caso prático de **auditoria da NFS-e** (produto P9). A Horizonte Projetos e Consultoria Ltda., de Goiânia, tributada pelo Lucro Presumido, emitiu uma NFS-e para uma autarquia federal sediada em Brasília. O serviço foi só a elaboração e entrega de projeto elétrico e de projeto de prevenção e combate a incêndio, feito e entregue a partir de Goiânia, sem obra, instalação, materiais ou deslocamento de equipe.

A nota foi enviada ao tomador para pagamento e há suspeita de que o valor líquido esteja errado. A missão é dizer se a nota pode ser **aceita para pagamento e escrituração** ou se precisa ser corrigida, com o valor líquido correto.$md$),
  ('sec:d3:08:metodo', 'd3_08_auditoria_nfse', 2, 'metodo', 'Método',
$md$A auditoria seguiu os oito itens do roteiro do caso e registrou o resultado no papel de trabalho de seis linhas pedido pelo enunciado: código do serviço, município do ISS, IRRF, CSLL/PIS/Cofins, ISSQN e total/líquido. Para cada linha, o papel de trabalho mostra o que a nota informa, o que a equipe considera correto, o fundamento e a providência.

As retenções foram recalculadas pela plataforma a partir do valor bruto da nota e das alíquotas da IN RFB 1.234/2012, cadastradas com a norma e a data de consulta (Tabela 4). O espelho da nota está na Tabela 1, o papel de trabalho na Tabela 2 e o quadro de achados na Tabela 3.$md$),
  ('sec:d3:08:analise_roteiro', 'd3_08_auditoria_nfse', 50, 'analise_roteiro', 'Respostas ao roteiro de investigação',
$md$1. **Descrição × código.** A descrição é de elaboração de projetos técnicos; o código informado na nota é o de execução de obra (07.02). Não conferem.
2. **Obra ou projeto?** Projeto. Não houve obra, instalação nem fornecimento de materiais; o serviço se enquadra no item 7.03 da lista da LC 116/2003 (elaboração de anteprojetos, projetos básicos e projetos executivos para trabalhos de engenharia), código nacional 07.03.02.
3. **Município do ISS.** Goiânia. O item 7.03 não está entre as exceções do art. 3º da LC 116/2003, então vale a regra geral: o ISS é devido no município do estabelecimento prestador. Sem exceção, o tomador de Brasília não tem de reter o ISS (art. 6º).
4. **Natureza do tomador.** Autarquia federal. Por ser entidade da administração pública federal, ela é obrigada a reter na fonte o IR, a CSLL, a Cofins e o PIS/Pasep sobre o pagamento.
5. **Norma aplicável.** IN RFB 1.234/2012, arts. 2º e 3º e Anexo I, que fixa as alíquotas por natureza do serviço e o código de recolhimento.
6. **Alíquotas informadas.** CSLL, Cofins e PIS/Pasep estão nas alíquotas do Anexo I. O IRRF foi informado pela alíquota de pagamento entre empresas privadas, e não pela do Anexo I para este serviço (código 6190).
7. **Recálculo.** Cada retenção, o total e o valor líquido correto estão no papel de trabalho (Tabela 2) e no quadro final do documento, ao lado dos valores informados na nota.
8. **Riscos e providência.** Estão na conclusão a seguir: a nota não deve ser paga antes da emissão de uma NFS-e substituta.$md$)
  ) AS v(chave, documento, ordem, codigo, titulo, md)
 WHERE e.chave = 'emp:rota_sul_d2';

DO $$
BEGIN
  IF (SELECT count(*) FROM erp.documento_secao
       WHERE dossie = 'D3' AND documento IN ('d3_07_fechamento','d3_08_auditoria_nfse')) <> 8 THEN
    RAISE EXCEPTION 'Esperadas 8 seções nos Docs 07 e 08 (7 novas + 1 já existente); nada foi gravado.';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM erp.documento_secao
       WHERE chave = 'sec:d3:08:conclusao' AND ordem = 90 AND status_validacao = 'homologado_contadora') THEN
    RAISE EXCEPTION 'A conclusão homologada do Doc 08 não ficou com ordem 90; nada foi gravado.';
  END IF;
END $$;

SELECT documento, ordem, titulo, status_validacao, length(conteudo_md) AS caracteres FROM erp.documento_secao
 WHERE dossie = 'D3' AND documento IN ('d3_07_fechamento','d3_08_auditoria_nfse')
 ORDER BY documento, ordem;

COMMIT;
