-- D4 · SQL 05: redação das 14 seções-vaga (Docs 00, 01, 05, 07 e 08) e notas dos 9 critérios da régua que dependiam delas.
-- Redação: Claude (07/12/2026), sobre o LEVANTAMENTO_NORMATIVO.md, conferido e complementado com a LC 227/2026
-- e as Resoluções CGSN 194/2026 e 196/2026. Os textos entram como pendente_revisao: a RT revisa e homologa na tela.
-- Nenhum valor calculado é digitado: os textos remetem às tabelas dos Docs 02 a 06 e 09. Constantes legais (teto, sublimite, datas) são citadas.
-- Rodar UMA vez, depois do SQL 04. Se rodar de novo, a trava para com "já aplicado".
BEGIN;

DO $$
DECLARE v int;
BEGIN
  SELECT count(*) INTO v FROM erp.documento_secao
   WHERE dossie = 'D4' AND conteudo_md LIKE 'Em redação pela RT%';
  IF v = 0 THEN
    RAISE EXCEPTION 'SQL 05 já aplicado (nenhuma vaga "Em redação pela RT" no D4). Não rode de novo.';
  END IF;
  IF v <> 14 THEN
    RAISE EXCEPTION 'Esperadas 14 vagas no D4; encontradas %. O banco mudou desde a redação. Nada foi gravado.', v;
  END IF;
END $$;

CREATE TEMP TABLE _txt (chave text PRIMARY KEY, md text) ON COMMIT DROP;

INSERT INTO _txt VALUES
-- ============================== DOC 01 ==============================
('sec:d4:01:parte_i_regime', $t$
**1. O Simples Nacional continuará existindo após a Reforma Tributária?**
Sim. A Reforma Tributária do consumo manteve o regime. A LC nº 214/2025 dispõe que os optantes pelo Simples Nacional e pelo MEI "ficam sujeitos às regras desses regimes" (art. 41, § 2º). A LC nº 123/2006 foi adaptada para incluir o IBS e a CBS entre os tributos do recolhimento unificado (art. 13, incisos IX e X, incluídos pela LC nº 214/2025, na redação da LC nº 227/2026), com efeitos a partir de 1º de janeiro de 2027.

**2. Como IBS e CBS serão tratados no Simples Nacional?**
Como regra, o IBS e a CBS passam a compor o Documento de Arrecadação do Simples Nacional (DAS), com a parcela de cada tributo definida nas tabelas dos Anexos da LC nº 123/2006 (art. 13, IX e X, e art. 18). Como exceção, o optante pode apurar e recolher o IBS e a CBS **fora** do DAS, pelo regime regular (LC nº 214/2025, art. 41, § 3º; LC nº 123/2006, art. 13, §§ 9º a 11, na redação da LC nº 227/2026).

**3. Quais são as duas formas de recolhimento disponíveis?**
- **Simples integral (Modelo A):** o IBS e a CBS são pagos dentro do DAS. É o que vale quando a empresa não exerce a opção (LC nº 214/2025, art. 47, § 9º, *caput*).
- **Simples híbrido (Modelo B):** a empresa continua no Simples Nacional para os demais tributos, mas apura o IBS e a CBS pelo regime regular, "hipótese em que as parcelas a eles relativas não serão devidas pelo regime do Simples Nacional" (Resolução CGSN nº 186/2026, art. 2º; LC nº 214/2025, art. 41, § 3º).

**4. A opção pelo regime regular de IBS e CBS retira a empresa do Simples?**
Não. A opção alcança apenas o IBS e a CBS. IRPJ, CSLL, CPP e os demais tributos abrangidos pelo regime continuam no DAS, e a empresa continua sujeita aos limites, às vedações e às causas de exclusão da LC nº 123/2006 (LC nº 214/2025, art. 41, §§ 2º e 3º; Resolução CGSN nº 186/2026, art. 2º). O Simples híbrido não é, por si só, exclusão do Simples Nacional.
$t$),

('sec:d4:01:parte_i_creditos_imp', $t$
**5. No Simples integral, a empresa poderá aproveitar créditos de suas aquisições?**
Não. Quando o IBS e a CBS são pagos pelo Simples Nacional, "não será permitida a apropriação de créditos do IBS e da CBS pelo optante pelo Simples Nacional" (LC nº 214/2025, art. 47, § 9º, I). A regra repete a lógica do art. 23 da LC nº 123/2006: o optante não se apropria de créditos dos tributos abrangidos pelo regime.

**6. Qual crédito poderá ser aproveitado pelos clientes da empresa?**
- **Simples integral:** o cliente do regime regular apropria crédito "em montante equivalente ao devido por meio desse regime", isto é, limitado ao IBS e à CBS efetivamente embutidos no DAS do fornecedor (LC nº 214/2025, art. 47, §§ 3º e 9º, II). A Resolução CGSN nº 196/2026 (DOU de 24/11/2026) exige que o documento fiscal do optante informe a condição de optante e o valor do crédito transferível, a partir de 1º/01/2027.
- **Simples híbrido:** o cliente apropria o crédito integral do IBS e da CBS destacados no documento fiscal, como em qualquer compra de contribuinte do regime regular, observadas as condições dos arts. 47 a 56 da LC nº 214/2025.
Na simulação do Doc 05, esse efeito aparece como "crédito dos clientes B2B" (percentual efetivo no DAS × alíquota conjunta).

**7. No Simples híbrido, como ocorrerá a apropriação dos créditos?**
Pela não cumulatividade do regime regular (LC nº 214/2025, art. 41, *caput* e § 3º, e arts. 47 a 56). A empresa apropria o IBS e a CBS incidentes nas aquisições de bens e serviços, inclusive nas importações, desde que a operação esteja em documento fiscal eletrônico idôneo e o tributo da etapa anterior tenha sido extinto, pelo pagamento ou pelas demais formas previstas em lei. Créditos de IBS e de CBS são apurados separadamente. Aquisições de fornecedores do Simples integral só geram o crédito limitado da resposta 6. Por isso a efetividade do crédito depende do perfil dos fornecedores (Doc 04).

**8. Como IBS e CBS incidem na importação por empresa optante pelo Simples, e que reflexos isso tem em cada modelo?**
O IBS e a CBS incidem na importação de bens do exterior por qualquer pessoa, "ainda que não inscrita ou obrigada a se inscrever no regime regular" (LC nº 214/2025, art. 63). O optante paga os dois tributos no desembaraço nos dois modelos.
- **Modelo A:** o valor pago na importação é custo. Não há crédito (art. 47, § 9º, I).
- **Modelo B:** o valor efetivamente pago na importação gera crédito para abater o débito das vendas (art. 78, c/c arts. 47 a 56).
Para as duas empresas, que importam diretamente (Doc 04), esse é o ponto que mais pesa a favor do Modelo B.
$t$),

('sec:d4:01:parte_i_opcao_prazos', $t$
**9. A escolha será realizada por empresa ou por estabelecimento?**
Por empresa. A opção pelo Simples Nacional é da pessoa jurídica (LC nº 123/2006, art. 16), e a opção pelo regime regular do IBS e da CBS é feita no Portal do Simples Nacional pelo contribuinte optante (Resolução CGSN nº 186/2026, art. 2º). Por isso ela alcança a matriz e todas as filiais. A Rota Sul não pode adotar o Modelo A em Joinville e o Modelo B em Itajaí. A Rota Sul e a Meia Ponte, por serem pessoas jurídicas distintas, fazem escolhas separadas.

**10. Quais são os prazos e os períodos de efeito da opção, inclusive o prazo de cancelamento?**
- **Periodicidade:** semestral. A opção é exercida para os semestres iniciados em janeiro e em julho e é irretratável em cada período (LC nº 123/2006, art. 13, §§ 9º a 11, na redação da LC nº 227/2026; LC nº 214/2025, art. 41, § 4º).
- **Para janeiro a junho de 2027:** a opção pôde ser feita no Portal do Simples Nacional até **30/10/2026** (Resolução CGSN nº 186/2026, art. 2º, na redação da Resolução CGSN nº 194/2026, DOU de 28/09/2026), com efeitos a partir de 1º/01/2027.
- **Cancelamento:** de **03/11/2026 a 20/12/2026**, em caráter irretratável (mesma resolução, art. 2º, parágrafo único).
- **Na data desta nota (dezembro de 2026):** o prazo de opção para o 1º semestre de 2027 **já terminou**, e o prazo de cancelamento **continua aberto até 20/12/2026**. O acervo não informa se a Rota Sul ou a Meia Ponte exerceram a opção. Isso deve ser confirmado com os sócios antes de 20/12/2026 (Doc 07).
- **Próxima janela:** para efeitos a partir de julho de 2027, conforme o calendário semestral divulgado pelo CGSN e pelo Manual da Receita Federal, a confirmar no Portal do Simples Nacional.

**11. A opção poderá ser alterada ou cancelada?**
Sim, dentro da janela de cancelamento (resposta 10). Depois dela, a escolha vale por todo o semestre. Há uma vedação adicional: o contribuinte que tenha recebido **ressarcimento** de créditos de IBS e CBS no ano-calendário corrente ou no anterior não pode deixar o regime regular (LC nº 214/2025, art. 41, § 5º).

**12. Quais obrigações e controles adicionais poderão surgir no modelo híbrido?**
A lei não traz uma lista fechada. As obrigações decorrem da submissão do IBS e da CBS ao regime regular (LC nº 214/2025, art. 41, § 3º, e arts. 47 a 56) e da regulamentação do CGSN, da Receita Federal e do Comitê Gestor do IBS. No mínimo:
- documentos fiscais eletrônicos com destaque de IBS e CBS (Resolução CGSN nº 196/2026);
- apuração periódica própria, separada do PGDAS-D, com controle de débitos e créditos por documento, inclusive dos pagos na importação;
- acompanhamento da extinção do débito do fornecedor, condição do crédito, e do recolhimento na liquidação financeira (*split payment*);
- parametrização do sistema de emissão;
- contabilidade e controle de estoques capazes de sustentar os créditos.
No caso, a Meia Ponte não tem contabilidade no acervo (Doc 06). Hoje ela não atende essas condições.

**13. Quais fontes oficiais sustentam as respostas?**
As fontes, com link e data de consulta, estão na síntese normativa abaixo e no Doc 10.
$t$),

('sec:d4:01:conclusao', $t$
**Síntese aplicada à Rota Sul e à Meia Ponte**
1. As duas empresas podem continuar no Simples Nacional em 2027, desde que atendam aos limites e às vedações da LC nº 123/2006. Esse é o pressuposto da comparação e é examinado no Doc 08.
2. A escolha entre os Modelos A e B é feita por empresa, vale por semestre e, para jan–jun/2027, já teve o prazo de opção encerrado em 30/10/2026. Resta apenas o cancelamento, até 20/12/2026.
3. O Modelo B devolve à empresa o crédito das aquisições e das importações e entrega ao cliente B2B o crédito integral. O Modelo A não dá crédito à empresa e limita o crédito do cliente ao que foi pago no DAS.

**Fontes oficiais consultadas (07/12/2026)**
- Lei Complementar nº 214/2025, arts. 41, 47, 63 e 78: https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm
- Lei Complementar nº 123/2006, arts. 3º, 13, 16, 18, 23 e 29: https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm
- Lei Complementar nº 227/2026, que alterou o art. 13 da LC nº 123/2006: https://www.planalto.gov.br/ccivil_03/leis/lcp/Lcp227.htm
- Resolução CGSN nº 186/2026, na redação da Resolução CGSN nº 194/2026 (DOU de 28/09/2026), e Resolução CGSN nº 196/2026 (DOU de 24/11/2026): https://www8.receita.fazenda.gov.br/SimplesNacional/
- Manual da Opção pelo Regime Regular do IBS e da CBS no Simples Nacional (Receita Federal): https://www8.receita.fazenda.gov.br/SimplesNacional/Arquivos/manual/
- Comitê Gestor do IBS: https://www.cgibs.gov.br

As alíquotas de 10% e 3,5% usadas no Doc 05 são premissas didáticas do enunciado e não alíquotas oficiais. Em 2027 vigora a transição prevista na EC nº 132/2023 e na LC nº 214/2025.
$t$),

-- ============================== DOC 05 ==============================
('sec:d4:05:analise_comparativa', $t$
**Quadro comparativo obrigatório (seção 9 do enunciado)**

| Critério | Simples integral (Modelo A) | Simples híbrido (Modelo B) |
|---|---|---|
| Permanência no Simples Nacional | Mantida | Mantida; só o IBS e a CBS saem do DAS |
| Forma de recolhimento | IBS e CBS no DAS, pelo percentual do Anexo | IBS e CBS em apuração própria, pelo regime regular |
| Crédito das aquisições das empresas | Nenhum | Integral nas aquisições tributadas e nas importações |
| Crédito dos clientes | Limitado ao valor pago no DAS | Integral, pelo destacado no documento |
| Impacto nas vendas B2B | Cliente perde crédito; pressão por desconto | Cliente aproveita o crédito integral; preço mais competitivo |
| Impacto nas vendas B2C | Neutro (consumidor não toma crédito) | Neutro no crédito; pode encarecer se o débito líquido subir |
| Preços e margens | Margem depende da carga fixa do DAS | Carga depende da relação entre compras creditáveis e vendas |
| Complexidade operacional | Baixa (PGDAS-D) | Alta (apuração própria, controle de créditos) |
| Necessidade de sistema | Emissor com campos do Simples | Emissor e escrituração com IBS e CBS destacados e créditos |
| Capital de giro | Desembolso no DAS do mês seguinte | Crédito da importação pago no desembaraço e recuperado depois; recolhimento na liquidação (*split payment*) |
| Riscos | Perda comercial com clientes B2B | Glosa de créditos sem documento idôneo ou sem extinção do débito anterior |
| Vantagens | Simplicidade e previsibilidade | Crédito próprio das importações; competitividade B2B |
| Desvantagens | Sem crédito; cliente B2B penalizado | Custo de conformidade; exige contabilidade e estoques confiáveis |

**Leitura dos resultados**
- **Rota Sul.** As aquisições potencialmente creditáveis, quase todas importação, ficam próximas da receita mensal, e as vendas são majoritariamente B2B (Doc 03). Nas tabelas da simulação, o Modelo B reduz o IBS e a CBS a recolher e ainda multiplica o crédito entregue aos clientes. O resultado é o mais favorável dos três recortes.
- **Meia Ponte.** Com receita maior e compras creditáveis proporcionalmente menores, o Modelo B aumenta o valor líquido a recolher (Doc 05, cenário apurado). Em troca, quase toda a venda é B2B e majoritariamente interestadual, para clientes que aproveitariam o crédito integral. A vantagem é comercial, não de caixa.
- **Conjunto.** O total quase empata entre os modelos, com leve vantagem do B, e o crédito aos clientes cresce muito. Mas o conjunto só existe como soma analítica: a escolha é feita por empresa (Doc 01, resposta 9).

**Efetividade dos créditos.** Os créditos do Modelo B dependem de documento fiscal idôneo e de tributo efetivamente pago na etapa anterior. Na importação, isso é seguro, porque o IBS e a CBS são pagos no desembaraço. Nos aluguéis e serviços, o crédito depende do regime do locador e do prestador, que o acervo não informa (Doc 04 e Doc 06). Esses valores devem ser tratados como crédito incerto, e o resultado do Modelo B como limite superior.

**Capital de giro.** No Modelo B, a empresa adianta o IBS e a CBS na importação e só recupera o valor ao abater o débito das vendas. Com o recolhimento na liquidação financeira, parte do débito sai no recebimento. Para importadoras com ciclo longo de estoque, isso pede caixa.

**Sistemas e conformidade.** O Modelo B exige apuração própria, controle de créditos e contabilidade regular. A Rota Sul tem escrituração (Doc 02). A Meia Ponte não tem (Doc 06).
$t$),

('sec:d4:05:conclusao', $t$
1. **Rota Sul:** o Modelo B é o mais vantajoso, no recolhimento e no crédito transferido aos clientes B2B, desde que a empresa permaneça no Simples Nacional e que os créditos das importações sejam documentados.
2. **Meia Ponte:** o Modelo B custa mais em caixa e dá ganho comercial. Ele não é viável enquanto a empresa não tiver contabilidade, controle de estoques e receita corretamente declarada (Doc 08).
3. **Conjunto:** a comparação agregada é apenas indicativa. A decisão é por empresa e está condicionada ao exame do Doc 08, porque a soma das receitas supera o teto do Simples Nacional.
4. As conclusões valem para as alíquotas didáticas do enunciado. A ordem de grandeza da vantagem muda com as alíquotas efetivas da transição, mas a lógica, crédito das importações e perfil B2B, se mantém.
$t$),

-- ============================== DOC 07 ==============================
('sec:d4:07:recomendacao_preliminar', $t$
Conforme a seção 11 do enunciado, a conclusão é dada por empresa.

**Meia Ponte: impossibilidade de recomendar uma alternativa.** Faltam as condições mínimas para comparar os modelos com segurança:
- não há contabilidade, nem controle de estoque, nem extratos de 2025 no acervo (Doc 06);
- a receita declarada no PGDAS-D é inferior à das NF-e emitidas (Doc 08);
- a permanência da empresa no Simples Nacional está em risco pelos fatos relatados na carta dos sócios (Doc 08).
Antes de escolher entre os Modelos A e B, é preciso regularizar a empresa.

**Rota Sul: recomendação preliminar e condicionada pelo Simples híbrido (Modelo B).** A simulação (Doc 05) mostra vantagem de recolhimento e de crédito aos clientes B2B, sustentada pelas importações diretas. A recomendação depende de três condições:
1. a Rota Sul permanecer no Simples Nacional após o exame do grupo econômico (Doc 08);
2. a confirmação dos créditos de aluguéis e serviços, com o regime de cada locador e prestador;
3. a adequação do sistema de emissão e de controle de créditos.

**Momento.** Para janeiro a junho de 2027, a janela de opção terminou em 30/10/2026 (Doc 01, resposta 10). Se a Rota Sul **não** optou, permanece no Modelo A no 1º semestre e se prepara para a próxima janela semestral. Se optou sem cumprir as condições acima, ainda pode cancelar até 20/12/2026.
$t$),

('sec:d4:07:providencias_2027', $t$
| Prazo | Providência | Responsável |
|---|---|---|
| Até 20/12/2026 | Confirmar no Portal do Simples Nacional se houve opção pelo regime regular de IBS e CBS para cada CNPJ; cancelar se as condições do Doc 07 não estiverem atendidas | Sócios e escritório |
| Imediato | Regularizar as divergências entre PGDAS-D e NF-e da Meia Ponte e transmitir o PGDAS-D faltante (Doc 08) | Escritório |
| Imediato | Decidir a estrutura societária das duas empresas à luz do Doc 08, com assessoria jurídica | Sócios |
| 1º trimestre de 2027 | Implantar a escrituração contábil da Meia Ponte e o controle de estoques das duas empresas | Escritório |
| 1º trimestre de 2027 | Emitir NF-e nas transferências entre matriz e filial da Rota Sul e conciliar o estoque físico com o contábil | Rota Sul |
| 1º semestre de 2027 | Adequar os emissores de NF-e e NFC-e aos campos de IBS e CBS e à informação de crédito exigida pela Resolução CGSN nº 196/2026 | Sócios e fornecedor de sistema |
| 1º semestre de 2027 | Levantar o regime tributário dos principais clientes, locadores e prestadores para medir o crédito efetivo | Escritório |
| Antes da próxima janela semestral | Refazer a simulação com as alíquotas efetivas e decidir a opção da Rota Sul para os efeitos a partir de julho de 2027 | Escritório e sócios |
| Mensal, durante 2027 | Acompanhar a receita bruta acumulada de cada empresa frente aos limites do Simples Nacional e ao sublimite estadual | Escritório |
$t$),

('sec:d4:07:conclusao', $t$
A recomendação é **preliminar** e vale nos termos da seção 11 do enunciado: Simples híbrido para a Rota Sul, sob condições; impossibilidade de recomendar para a Meia Ponte.

Condicionantes do encaminhamento:
1. Esta nota não substitui o parecer do Doc 08. Se a fiscalização somar as receitas das duas empresas, as duas podem ser excluídas do Simples Nacional, e a escolha entre os Modelos A e B deixa de existir.
2. Os documentos adicionais listados no Doc 06 devem ser entregues pelos sócios antes da decisão definitiva.
3. A decisão final sobre a opção é dos sócios, por escrito, depois de conhecerem os riscos expostos nos Docs 07 e 08.
$t$),

-- ============================== DOC 08 ==============================
('sec:d4:08:parecer_grupo_economico', $t$
**Fatos.** A carta dos sócios afirma que a Meia Ponte está registrada em nome de terceira pessoa da família, mas é conduzida pelos sócios da Rota Sul: eles negociam, definem preços, movimentam a conta (um deles por procuração), aportam recursos e retiram valores por PIX. A carta também diz que a divisão em dois CNPJ teve por finalidade manter cada empresa abaixo do teto do Simples Nacional. Os extratos confirmam aportes e retiradas dos sócios da Rota Sul na conta da Meia Ponte e o pró-labore fixo da titular formal (Doc 06; Doc 09).

**Enquadramento legal.**
- **Teto e soma das receitas.** O limite da EPP é de R$ 4.800.000,00 de receita bruta anual (LC nº 123/2006, art. 3º, II). Isoladas, as empresas ficam abaixo dele. Somadas, ultrapassam-no em 12 meses e na projeção de 2026 (Doc 02).
- **Vedações que alcançam a Rota Sul.** A LC nº 123/2006 veda o regime à empresa cujo sócio participe de outra empresa ou seja administrador ou equiparado de outra pessoa jurídica com fins lucrativos, quando a receita bruta global ultrapassa o limite (art. 3º, § 4º, IV e V). A atuação de sócio da Rota Sul como gestor de fato da Meia Ponte, inclusive por procuração, aproxima o caso do inciso V.
- **Interposição de pessoa.** A exclusão de ofício é prevista quando a constituição da empresa ocorre por interpostas pessoas (art. 29, IV). Nesse caso, a exclusão produz efeitos desde o próprio mês da ocorrência e impede nova opção por 3 anos, ou por 10 anos se houver artifício, ardil ou fraude (art. 29, §§ 1º e 2º).
- **Responsabilidade e confusão patrimonial.** O interesse comum e a confusão patrimonial (retiradas da conta da Meia Ponte para contas pessoais) podem levar à responsabilização solidária dos sócios e à desconsideração da personalidade jurídica (CTN, arts. 124, I, e 135, III; Código Civil, art. 50).
- **Sublimite estadual da Meia Ponte.** Mesmo isolada, a projeção anual de receita da Meia Ponte (Doc 02) supera o sublimite de R$ 3.600.000,00 para o ICMS no Simples Nacional (art. 13-A). Quando o excesso passa de 20%, o ICMS deixa de ser recolhido no DAS a partir do mês seguinte (art. 20 e parágrafos). Esse ponto deve ser verificado mês a mês.

**Parecer.** Os fatos descritos pelos próprios sócios caracterizam, em tese, **grupo econômico de fato com interposição de pessoa**. O risco é a exclusão retroativa das duas empresas do Simples Nacional, com cobrança das diferenças de tributos pelo regime normal, juros e multa qualificada, além de impedimento de retorno. A divisão da operação em dois CNPJ com finalidade exclusivamente tributária não é planejamento lícito: é a situação que a lei descreve como causa de exclusão.
$t$),

('sec:d4:08:parecer_receita_pgdas', $t$
**Fatos.**
- Em todos os meses de 2026 com PGDAS-D transmitido, a receita declarada pela Meia Ponte é **menor** que o total das NF-e de saída emitidas no mês (Doc 06).
- Em agosto de 2026 há NF-e emitidas e nenhum PGDAS-D.
- Em dezembro de 2025 há PGDAS-D sem NF-e no acervo.

**Enquadramento.**
- **Receita bruta e omissão.** A receita bruta do Simples Nacional é o produto da venda de bens (LC nº 123/2006, art. 3º, § 1º). A receita documentada em NF-e e não declarada é receita omitida. Aplicam-se as presunções de omissão da legislação de regência (art. 34) e as multas do lançamento de ofício.
- **Efeito em cadeia.** A diferença também aumenta a receita bruta acumulada (RBT12), que define a alíquota efetiva, o enquadramento no sublimite e no teto.
- **Saída pela regularização espontânea.** A retificação do PGDAS-D e o pagamento das diferenças antes de qualquer procedimento fiscal afastam a multa de ofício (denúncia espontânea, CTN, art. 138).

**Parecer.** A divergência é material e recorrente. Ela deve ser tratada como **erro a corrigir de imediato**, não como risco a monitorar:
1. conferir mês a mês as NF-e emitidas, canceladas e devolvidas contra o PGDAS-D;
2. retificar os PGDAS-D de janeiro a julho de 2026 e transmitir o de agosto;
3. recalcular as guias do DAS e do ICMS;
4. explicar a competência de dezembro de 2025.
A regularização não pode esperar dezembro: o pedido de "seguir como está" (Doc 08, ética) não se aplica a obrigação tributária em atraso.
$t$),

('sec:d4:08:etica_profissional', $t$
**O pedido.** Os sócios pedem que tudo "siga como está até dezembro", para fechar o ano abaixo do teto, e que o assunto seja tratado "com discrição".

**Fundamentos.**
- **Código de Ética Profissional do Contador (NBC PG 01).** O contador deve agir com integridade, objetividade e zelo e não pode ser conivente com erro, fraude ou ato contrário à lei.
- **Seção 360 da NBC PG 100, sobre descumprimento de leis e regulamentos.** O profissional que identifica descumprimento deve discuti-lo com a administração, recomendar a correção e documentar o tratamento.
- **Sigilo.** O dever de sigilo protege as informações do cliente perante terceiros. Ele não autoriza a omissão de informações devidas ao Fisco, nem a transmissão de declarações sabidamente incorretas.
- **Responsabilidade do contador.** O contador que prepara declarações com receita a menor sabendo da diferença pode responder com os sócios, inclusive na esfera penal (Lei nº 8.137/1990, art. 1º).
- **Comunicação de operações suspeitas.** O contador deve avaliar se há dever de comunicação ao COAF previsto na legislação de prevenção à lavagem de dinheiro aplicável à profissão (Lei nº 9.613/1998, art. 9º, parágrafo único, XIV, e normas do CFC).

**Posicionamento do escritório.**
1. **Recusar** a manutenção da situação até dezembro e a transmissão de declarações com receita sabidamente a menor.
2. **Manter o sigilo** perante terceiros, como dever profissional, mas **não** a omissão perante o Fisco.
3. **Comunicar por escrito** aos sócios os achados deste dossiê e as providências do Doc 07, com prazo para a decisão, e guardar essa comunicação nos papéis de trabalho.
4. Se os sócios recusarem a regularização, **renunciar** aos serviços na forma do contrato e das normas do CFC, sem assinar ou transmitir documentos que reflitam a situação irregular.
$t$),

('sec:d4:08:conclusao', $t$
1. A estrutura descrita na carta expõe a Rota Sul e a Meia Ponte à exclusão do Simples Nacional por grupo econômico de fato e interposição de pessoa. Isso precede qualquer escolha entre os Modelos A e B.
2. A receita declarada a menor pela Meia Ponte deve ser corrigida de imediato, por iniciativa da própria empresa.
3. O escritório continua a atuação **somente** se os sócios aceitarem por escrito o plano de regularização do Doc 07. O pedido de manutenção e de discrição é recusado com fundamento no Código de Ética Profissional do Contador.
4. A decisão sobre a estrutura societária é dos sócios, com apoio jurídico. Ao escritório cabe informar os riscos com clareza, registrar a comunicação e não participar de procedimento irregular.
$t$),

-- ============================== DOC 00 ==============================
('sec:d4:00:conclusao', $t$
**Resposta à consulta dos sócios, em cinco pontos**
1. **O Simples Nacional continua em 2027**, e a empresa pode escolher entre o Simples integral e o Simples híbrido. A escolha é por empresa e por semestre. Para o 1º semestre de 2027, o prazo de opção já terminou (30/10/2026) e o de cancelamento vai até 20/12/2026 (Doc 01).
2. **Os números do enunciado foram reproduzidos a partir dos documentos** (Docs 02 a 06), com as divergências e lacunas registradas e cada conclusão ligada a uma evidência (Doc 09).
3. **Rota Sul:** a simulação favorece o Simples híbrido, pelo crédito das importações e pelo perfil B2B. A recomendação é preliminar e condicionada (Docs 05 e 07).
4. **Meia Ponte:** não é possível recomendar um modelo. Faltam contabilidade e controles, e a receita declarada é inferior à faturada (Docs 06 a 08).
5. **Questão prévia:** a carta descreve uma estrutura que configura, em tese, grupo econômico de fato com interposição de pessoa. Somadas, as receitas ultrapassam o teto. A regularização vem antes da escolha do modelo, e o pedido de manutenção e discrição foi recusado com fundamento ético (Doc 08).
$t$);

UPDATE erp.documento_secao s
   SET conteudo_md = btrim(t.md, E'\n'), atualizado_em = now()
  FROM _txt t
 WHERE s.chave = t.chave AND s.dossie = 'D4' AND s.conteudo_md LIKE 'Em redação pela RT%';

-- Notas dos 9 critérios que dependiam destas seções (a RT homologa depois de revisar)
UPDATE auditoria.avaliacao_conformidade a
   SET nota = 4, justificativa_sustentacao = v.just, atualizado_em = now()
  FROM (VALUES
    ('av:d4:R4-01', 'Doc 00 apresenta a consulta e fecha com a síntese em cinco pontos ligada aos Docs 01 a 09.'),
    ('av:d4:R4-02', 'Doc 01 responde às 13 perguntas da Parte I, separadas por tema, com a síntese aplicada às duas empresas.'),
    ('av:d4:R4-03', 'Cada resposta do Doc 01 cita lei, artigo, parágrafo ou inciso, ou resolução do CGSN; fontes com link e data na síntese.'),
    ('av:d4:R4-12', 'Doc 05 compara os modelos por empresa e no conjunto, ligando simulação, crédito em cadeia e efeito comercial.'),
    ('av:d4:R4-13', 'Doc 05 traz o quadro da seção 9 com todos os critérios preenchidos para os dois modelos.'),
    ('av:d4:R4-14', 'Doc 05 analisa vantagens, desvantagens, riscos, efetividade dos créditos, capital de giro e sistemas; Doc 08 trata do risco societário e ético.'),
    ('av:d4:R4-18', 'Doc 07 conclui por empresa dentro da seção 11: híbrido condicionado para a Rota Sul; impossibilidade para a Meia Ponte.'),
    ('av:d4:R4-19', 'Doc 07 traz plano de providências para 2027 com prazo e responsável, alinhado às janelas da Resolução CGSN nº 186/2026.'),
    ('av:d4:R4-20', 'Doc 01 consolida as fontes oficiais com link e data da consulta, incluindo LC 227/2026 e Resoluções CGSN 194 e 196/2026.')
  ) AS v(chave, just)
 WHERE a.chave = v.chave AND a.dossie = 'D4';

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM erp.documento_secao WHERE dossie = 'D4' AND conteudo_md LIKE 'Em redação pela RT%') THEN
    RAISE EXCEPTION 'Sobrou vaga "Em redação pela RT" no D4; nada foi gravado.';
  END IF;
  IF (SELECT count(*) FROM auditoria.avaliacao_conformidade WHERE dossie = 'D4' AND nota IS NULL) <> 0 THEN
    RAISE EXCEPTION 'Sobrou critério do D4 sem nota; nada foi gravado.';
  END IF;
END $$;

SELECT documento, count(*) AS secoes, sum(length(conteudo_md)) AS caracteres
  FROM erp.documento_secao WHERE dossie = 'D4'
 GROUP BY documento ORDER BY documento;

COMMIT;
