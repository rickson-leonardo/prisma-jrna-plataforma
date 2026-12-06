-- D3 · SQL 24: textos dos Docs 09 (riscos, dúvidas, premissas e fontes) e 10 (declaração de uso de IA).
-- Mesmo padrão dos SQL 21 a 23. Último da série de textos.
-- Textos sem valores calculados: remetem às tabelas e aos registros já homologados.
-- Status pendente_revisao: a RT revisa e homologa na tela.
-- Rodar UMA vez, depois do SQL 23. Se rodar de novo, a trava para com "já aplicado".
-- Redigido com apoio de IA (Claude).
BEGIN;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM erp.documento_secao WHERE chave = 'sec:d3:08:objetivo') THEN
    RAISE EXCEPTION 'Rode antes o SQL 23.';
  END IF;
  IF EXISTS (SELECT 1 FROM erp.documento_secao WHERE chave IN ('sec:d3:09:objetivo','sec:d3:10:declaracao')) THEN
    RAISE EXCEPTION 'SQL 24 já aplicado (os Docs 09 e 10 já têm texto). Não rode de novo.';
  END IF;
END $$;

INSERT INTO erp.documento_secao
  (chave, empresa_id, documento, ordem, codigo_secao, titulo, conteudo_md, origem_registro, status_validacao, dossie)
SELECT v.chave, e.id, v.documento, v.ordem, v.codigo, v.titulo, v.md, 'usuario', 'pendente_revisao', 'D3'
  FROM erp.empresa e,
  (VALUES
-- ===================== Doc 09 — Riscos, dúvidas, premissas e fontes =====================
  ('sec:d3:09:objetivo', 'd3_09_premissas', 1, 'objetivo', 'Objetivo',
$md$Este documento reúne o que **sustenta** as conclusões do Dossiê 3 e responde ao produto P10: as situações de risco que a empresa precisa decidir, as dúvidas que o grupo leva para validação coletiva em sala, as premissas adotadas onde o caso não trazia informação e as fontes oficiais de cada parâmetro (Aula 17, slide 37).

**Como ler.** A Tabela 1 traz os riscos; a Tabela 2, as dúvidas; a Tabela 3, as premissas; e a Tabela 4, as fontes dos parâmetros. Cada linha tem a norma citada, o link oficial e a data da consulta, para que qualquer pessoa possa refazer a verificação.$md$),
  ('sec:d3:09:criterio', 'd3_09_premissas', 2, 'criterio', 'Risco, dúvida e premissa: a diferença',
$md$- **Risco** é uma situação que o grupo já entendeu e que pode gerar cobrança, multa ou perda do regime se a empresa não agir. Tem prazo de decisão.
- **Dúvida** é um ponto em que a lei admite mais de uma leitura. O grupo registra a sua posição, explica o efeito de cada leitura nos números e pede validação ao professor antes de tratar o resultado como definitivo.
- **Premissa** é um dado que o caso não traz e que o grupo precisou supor para seguir. Toda premissa é declarada, com o motivo e com o que mudaria se ela fosse diferente.

Separar os três evita apresentar como certo o que ainda depende de decisão ou de confirmação.$md$),
  ('sec:d3:09:analise', 'd3_09_premissas', 50, 'analise', 'Análise dos riscos e das dúvidas',
$md$**Risco 1 — Meia Ponte e Rota Sul.** É o ponto mais grave do dossiê. A Carta dos Sócios apresenta a Meia Ponte, dos mesmos sócios e com a mesma atividade, como forma de manter as duas empresas no Simples. Se o fisco somar as receitas, o limite do regime pode ser ultrapassado, com exclusão retroativa e cobrança de todos os tributos pelo regime normal (LC 123/2006, art. 3º, § 4º, e art. 29). A decisão é dos sócios e é analisada no Dossiê 4.

**Risco 2 — ST nas vendas para outros estados.** Sem inscrição de substituto no DF, em MG e no ES, o ICMS-ST tem de ser pago por GNRE antes de cada saída. Guia paga a menor ou depois da saída expõe a mercadoria a retenção em barreira fiscal e a autuação no estado de destino. A revisão do Doc 06 mostrou o risco na prática (V-01 e V-02).

**Dúvida 1 — IPI fora do DAS.** O grupo entende que não: o optante importador paga o IPI na DI e, na revenda, o IPI fica dentro do DAS pelo Anexo II, sem crédito. Os DARFs de IPI do acervo seriam indevidos (V-03).

**Dúvida 2 — PIS e Cofins monofásicos.** Não está claro se o regime monofásico de pneus alcança o importador optante. O recálculo do Doc 06 não tira o PIS e a Cofins do DAS; se o regime alcançar a empresa, o DAS recalculado diminui.

**Dúvida 3 — ST na transferência para a filial.** O grupo entende que a transferência para Santa Catarina não tem ICMS nem ST, e que a ST é retida na venda feita pela filial. Falta confirmar se a filial passa a ser substituta em SC.$md$),
  ('sec:d3:09:conclusao', 'd3_09_premissas', 90, 'conclusao', 'Conclusão',
$md$As conclusões do D3 dependem de quatro premissas declaradas: dados cadastrais fictícios com formato válido (PR-D3-01), arquivamento da 3ª Alteração Contratual (PR-D3-02), PIS e Cofins-importação pela lei vigente (PR-D3-03) e margens e alíquotas do ICMS-ST pela lei de cada estado (PR-D3-04). Nas duas últimas, o grupo seguiu a lei em vez dos documentos do caso e tratou a diferença como achado.

Os dois riscos pedem decisão da empresa antes da próxima operação. As três dúvidas ficam abertas para validação em sala; se a resposta for diferente da posição do grupo, os números dos Docs 05 e 06 são recalculados pela plataforma, sem digitação manual.$md$),
-- ===================== Doc 10 — Declaração de uso de IA =====================
  ('sec:d3:10:declaracao', 'd3_10_ia', 1, 'declaracao', 'Declaração de transparência',
$md$Declaramos que usamos ferramentas de inteligência artificial generativa como **apoio** na construção da plataforma, na proposta dos dados de partida, na redação dos textos e na conferência dos documentos deste dossiê. **A responsabilidade técnica, a verificação em fonte oficial e as decisões são do grupo**, e toda conclusão foi aprovada pela contadora responsável técnica.

| Etapa | O que a IA fez | O que ficou com o grupo |
|---|---|---|
| Estações F1 a F3 (cadastro, obrigações, produto) | Propôs registros de obrigações, parâmetros e regras de operação, com a fonte de cada um | Conferir cada fonte, corrigir e homologar |
| Estações F4 a F6 (importação e vendas) | Ajudou a programar o recálculo e a ler as notas e as DIs | Definir as regras, conferir os resultados por amostragem e decidir as premissas |
| Estação F7 (fechamento) | Organizou o roteiro de sete passos com os achados | Definir responsáveis, prazos e plano de regularização |
| Estação F8 (NFS-e) | Ajudou a montar o papel de trabalho e o recálculo das retenções | Conferir a LC 116/2003 e a IN RFB 1.234/2012 e emitir a conclusão |
| Textos dos documentos | Redigiu as versões iniciais | Revisar, corrigir e homologar na plataforma |
| Conferência do acervo | Comparou cada PDF com o registro gravado no banco | Conferir cada tipo de divergência antes de corrigir |

O registro por entregável está na Tabela 1 (diário de uso de IA).$md$),
  ('sec:d3:10:ferramentas', 'd3_10_ia', 2, 'ferramentas', 'Ferramentas e comandos',
$md$**Ferramentas**

1. **Claude (Anthropic), via Claude Code no VS Code** — construção das estações fiscais da plataforma, proposta dos registros e redação inicial dos textos.
2. **Gemini (Google), via Antigravity** — apoio na construção da plataforma e, pelo Antigravity CLI, conferência dos PDFs do acervo contra o banco, em lotes, como validador independente.
3. **Scripts Python** — conferência dos números dos PDFs emitidos e da planilha de memória de cálculo.

**Comandos resumidos (sem dados pessoais reais)**

- *"Ler o material do D3 (Aulas 17 e 22, enunciado e NFS-e, DIs e NF-e de Goiânia, Carta dos Sócios); propor cada registro como pendente; citar a fonte oficial de cada regra."*
- *"Só ler o PDF e a exportação do banco; não alterar nada; relatar cada divergência com o valor no banco e o valor no PDF."*
- *"Redigir os textos de abertura, análise e conclusão de cada documento sem digitar valores calculados; remeter às tabelas."*$md$),
  ('sec:d3:10:analise_verificacao', 'd3_10_ia', 50, 'analise_verificacao', 'Verificação independente e correções humanas',
$md$Nada sugerido por IA foi aceito sem conferência no material do caso ou em fonte oficial. A conferência mudou resultados em vários pontos:

| Tema | Proposta inicial | Correção após conferência | Fonte |
|---|---|---|---|
| Margem do ICMS-ST | Margem das NF-e do caso | Margem da lei para pneu de moto e câmara, e margem original para o optante | RCTE-GO; RICMS-MG; Convênio 142/2018 |
| PIS e Cofins-importação | Alíquotas das DIs | Alíquotas próprias de pneus e câmaras | Lei 10.865/2004, art. 8º, § 5º |
| ST na transferência para a filial | Com ST | Sem ST | Convênio 142/2018, cláusula nona, II |
| CEST da câmara de ar | 16.006.00 | 16.008.00 | Convênio 142/2018, Anexo XVI |
| IPI na revenda | DARF mensal | Dentro do DAS, Anexo II | LC 123/2006, arts. 18 e 23 |
| Dados importados do acervo | Registros com empresa, partes e datas trocadas | Corrigidos por SQL, depois da conferência PDF × banco | Documentos do acervo |

**Regras que o grupo manteve em todo o dossiê**

1. **Quarentena:** todo registro proposto por IA entra como pendente e só vale depois da homologação da contadora, registro a registro.
2. **Números só do motor:** nenhum valor calculado é digitado; os números saem do recálculo da plataforma ou de scripts de conferência, e a planilha (arquivo 11) refaz as contas com fórmulas abertas.
3. **Lei acima do documento do caso:** quando o documento diverge da lei, segue-se a lei e a diferença vira achado.$md$),
  ('sec:d3:10:conclusao', 'd3_10_ia', 90, 'conclusao', 'Proteção de dados (LGPD)',
$md$As empresas, pessoas e documentos do caso são fictícios. Nenhum dado pessoal real foi enviado às ferramentas de IA: os comandos usam só o material didático da disciplina. Os dados cadastrais que o caso não trazia foram criados com formato válido e declarados como premissa (PR-D3-01). O banco da plataforma só é alterado por scripts SQL revisados e rodados pelo grupo; as ferramentas de IA têm acesso apenas de leitura.$md$)
  ) AS v(chave, documento, ordem, codigo, titulo, md)
 WHERE e.chave = 'emp:rota_sul_d2';

DO $$
BEGIN
  IF (SELECT count(*) FROM erp.documento_secao
       WHERE dossie = 'D3' AND documento IN ('d3_09_premissas','d3_10_ia')) <> 8 THEN
    RAISE EXCEPTION 'Esperadas 8 seções nos Docs 09 e 10; nada foi gravado.';
  END IF;
END $$;

SELECT documento, count(*) AS secoes,
       count(*) FILTER (WHERE status_validacao = 'pendente_revisao') AS pendentes
  FROM erp.documento_secao WHERE dossie = 'D3'
 GROUP BY documento ORDER BY documento;

COMMIT;
