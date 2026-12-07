# Dossiê 4 — Registro de revisão

Diário técnico das decisões, isolamento de banco, entregas por fase, achados e lacunas do Dossiê 4 (consulta complementar de Rota Sul Importadora Ltda. e Meia Ponte Pneus e Acessórios Ltda. – ME sobre IBS e CBS a partir de 2027).

## Como ler

- **Premissa apurada**: dado calculado por script determinístico sobre os documentos carregados (`sistema/d4/`), sem digitação manual nos textos.
- **Lacuna registrada**: informação não localizada no acervo original; não é estimada nem preenchida por suposição.
- **Pendente de revisão (`pendente_revisao`)**: registro gravado na plataforma para conferência e homologação pela contadora responsável técnica (RT), na quarentena (`auditoria.vw_pendencias_quarentena`).
- **Em redação pela RT**: seção-vaga de parecer normativo, comparativo estratégico, recomendação ou posicionamento ético-societário reservada à redação posterior de Claude / RT.

## Linha do tempo (Fases 1 e 2)

| Data | Etapa | O que foi feito | Artefato / SQL / commit |
|---|---|---|---|
| 06/12/2026 | Plano Fase 1 | Definição da arquitetura técnica, regras de isolamento e canal de propostas SQL | `00_PLANO_D4_TECNICO.md`; `9dc2ba0`, `9571a4b`, `34843b2` |
| 06/12/2026 | Caixa de areia | Cópia local `lab_d4_caixa` gerada a partir do Supabase com conferência de hashes e trava em `sistema/d4/conexao.py` | `criar_caixa.ps1`, `ultima_criacao.txt`; `d2591c3` |
| 06/12/2026 | Lote Fase 1 (T01–T10) | Implementação dos módulos `base.py`, diagnóstico, classificador bancário, conferência contábil, motor A/B, indicadores, conciliação, evidências, planilha e `rodar_tudo` | `77db418` a `a86a8c7` |
| 06/12/2026 | Migração 014 e teste de fogo | Consolidação de `PB-T03-1`, `PB-T04-1` e `PB-T08-1` na `014_d4_homologacao.sql`; recriação da caixa via dump e validação de saídas idênticas | `014_d4_homologacao.sql`, `PROPOSTAS_BANCO.md`; `fc0e471`, `5e9a932` |
| 06/12/2026 | Plano Fase 2 | Definição dos 14 entregáveis documentais, estrutura do emissor, régua e separação entre fatos (Gemini) e pareceres (Claude/RT) | `01_PLANO_D4_FASE2_DOCUMENTOS.md`, `batch_d4_f2.json`; `78d1dd5`, `5047afe` |
| 06/12/2026 | Planilha (F2-03) | Acréscimo da aba `Quadro_Comparativo` e geração em bytes em `sistema/d4/planilha_d4.py` | `c2a0043` |
| 06/12/2026 | SQL 01 (F2-01) | Gerador de carga das 3 tabelas `d4_*` (`gerar_sql_dados.py`) | `docs/revisao_d4_sql/01_popular_tabelas_d4.sql`; `04cc457` |
| 06/12/2026 | Migração 015 (F2-02) | Vínculo `D4`, ampliação superconjunto dos `CHECK`s, blocos D4 em quarentena e placar de conformidade | `sistema/pg/migrations/015_d4_documentos.sql`; `fcf38e0` |
| 06/12/2026 | SQLs 02, 03 e 04 (F2-05–F2-07) | Textos dos Docs 02–04, 06, 09–11; estrutura e 14 vagas dos Docs 00, 01, 05, 07 e 08; régua `R4-01` a `R4-22` | `02_textos_docs_gemini.sql`, `03_vagas_docs_claude.sql`, `04_regua_d4.sql`; `088a162`, `2f6242e`, `7e2c71a` |
| 06/12/2026 | Registro e guia (F2-10) | Registro de revisão do D4 e guia auto-contido para redação das vagas por Claude | `docs/D4_REGISTRO_REVISAO.md`, `docs/planos_d4/saida/PARA_CLAUDE.md` |
| 06/12/2026 | Emissor, web e PDFs (F2-08, F2-09, F2-11) | Emissor `emissor_dossie4.py`, template `d4_doc.html`, contexto `D4` em `app.py`/`repo.py`/`rotulos.py`, emissão de teste (`13/13` PDFs aprovados em `_qualidade.json`) e levantamento normativo | `emissor_dossie4.py`, `d4_doc.html`, `verificar_pdfs_d4.py`, `LEVANTAMENTO_NORMATIVO.md`, `pdf_teste/` |
| 07/12/2026 | Teste de fogo Fase 2 | Caixa recriada do dump inicial (`1.877` lançamentos), aplicação em ordem de `014`, `015` e `01`–`04`, bloqueio confirmado nas 6 travas e saídas `rodar_tudo` 100% idênticas (sem `provisorio_ate`) | `PROPOSTAS_BANCO.md`, `LOG_ORQUESTRADOR.md` |
| 07/12/2026 | SQL 05 (redação Claude) | Redação das 14 seções-vaga (Parte I do Doc 01, quadro e análise do Doc 05, recomendação e plano de 2027 do Doc 07, parecer e posição ética do Doc 08, síntese do Doc 00) e notas dos 9 critérios abertos da régua; levantamento normativo conferido e complementado com a LC 227/2026 e as Resoluções CGSN 194/2026 e 196/2026 | `docs/revisao_d4_sql/05_textos_claude_vagas.sql`; `0a0a31c` |
| 07/12/2026 | Aplicação em produção | Migrações `014` e `015` e SQL `01` a `05` aplicados no Supabase pela usuária | — |
| 07/12/2026 | SQL 06 (homologação) | Homologação pela RT das 59 seções, 22 critérios, 2 premissas apuradas, 1.122 classificações bancárias e 13 evidências da matriz; quarentena do D4 zerada | `docs/revisao_d4_sql/06_homologa_d4.sql`; `edfd047` |
| 07/12/2026 | SQL 07 (revisão final) | Duas correções de texto achadas na conferência do pacote: Doc 08 passa a citar a vedação do art. 3º, § 4º, III e V, da LC 123/2006 (o inciso IV trata de empresa não optante); Doc 09 deixa de dizer que a matriz está pendente. Emissor do Doc 00 deixa de contar duas vezes as seções na tabela de quarentena | `07_correcoes_pos_homologacao.sql` |
| 07/12/2026 | Publicação e emissão final | Ramo `d4-tecnico` publicado no `master` (deploy de produção); pacote emitido na pasta de entrega com nomes "NN - Título" | `edfd047` |

## Decisões técnicas e de isolamento

### Caixa local `lab_d4_caixa` e proteção da produção

- **Produção intocável**: nenhum script ou worker do D4 conecta no Supabase. Toda execução local passa por `sistema/d4/conexao.py` (`conectar_caixa()`), que valida o host local e o nome `lab_d4_caixa`, recusando qualquer outro destino.
- **Reprodutibilidade (teste de fogo)**: a caixa foi criada por `docs/planos_d4/caixa_areia/criar_caixa.ps1` com dump de segurança prévio (`%TEMP%\d4_caixa_inicial.dump`). Na Fase 1, a caixa foi destruída, restaurada do dump e atualizada apenas com `014_d4_homologacao.sql`, reproduzindo exatamente os mesmos JSONs e `RELATORIO_TECNICO.md`.
- **Isolamento de D1, D2 e D3**: as empresas `1`, `4`, `5` e `6` não são lidas nem alteradas pelo D4. O D4 opera exclusivamente sobre `empresa_id = 2` (Rota Sul Importadora Ltda., Joinville/SC e Itajaí/SC) e `empresa_id = 3` (Meia Ponte Pneus e Acessórios Ltda. – ME, Goiânia/GO).
- **Regras de cálculo e texto**: valores monetários trafegam em centavos inteiros (`int`), percentuais em `Decimal` com arredondamento `ROUND_HALF_UP` apenas na apresentação, e divergências entre fontes são registradas sem ajuste artificial. Os textos nas seções dos documentos não contêm valores calculados digitados e remetem às tabelas e à matriz de evidências.

### Migrações e scripts SQL (`014`, `015` e `01` a `07`)

| Arquivo | Papel e conteúdo | Travas e garantias |
|---|---|---|
| `sistema/pg/migrations/014_d4_homologacao.sql` | Consolida `PB-T03-1`, `PB-T04-1` e `PB-T08-1`, criando `erp.d4_classificacao_bancaria`, `erp.d4_premissas_apuradas` (`CHECK empresa_id IN (2, 3)`) e `erp.d4_evidencia_documental` (`CHECK empresa_id IN (2, 3)`) | Trava por `to_regclass(...)`; somente aditiva; registra em `auditoria.schema_migration` |
| `sistema/pg/migrations/015_d4_documentos.sql` | Vincula `erp.dossie` (`codigo = 'D4'`) a `emp:rota_sul_d4`; amplia `documento_secao_documento_check` (`d4_00_indice` a `d4_11_ia`) e `d1_matriz_criterio_matriz_check` (`d4_p1` a `d4_p10`) como superconjunto; adiciona blocos D4 em `vw_pendencias_quarentena` (`UNION ALL`) e `D4` em `vw_placar_conformidade` | Trava por `auditoria.schema_migration`; valida presença de todos os valores de D1, D2, D3 e D4 nos `CHECK`s antes do `COMMIT` |
| `docs/revisao_d4_sql/01_popular_tabelas_d4.sql` | Carga gerada por `sistema/d4/gerar_sql_dados.py`: 1.122 classificações bancárias, 2 registros de premissas apuradas e 765 evidências (13 selecionadas), com `origem_registro = 'motor_d4'` e `status_validacao = 'pendente_revisao'` | Exige `014`; trava se já houver linhas `motor_d4`; valida contagens exatas e ausência de `empresa_id IN (1, 4, 5, 6)` |
| `docs/revisao_d4_sql/02_textos_docs_gemini.sql` | Insere 36 seções (`pendente_revisao`) dos Docs 02, 03, 04, 06, 09, 10 e 11 vinculadas a `emp:rota_sul_d4`, cobrindo objetivo, método, leitura das tabelas e conclusão descritiva | Trava se `sec:d4:02:%` já existir; valida exatamente 36 seções inseridas |
| `docs/revisao_d4_sql/03_vagas_docs_claude.sql` | Insere 23 seções (`pendente_revisao`) dos Docs 00, 01, 05, 07 e 08, incluindo estrutura/método/mapa e 14 seções-vaga (`"Em redação pela RT"`) | Trava se `sec:d4:00:%` já existir; valida 23 seções totais e 14 vagas |
| `docs/revisao_d4_sql/04_regua_d4.sql` | Cria 22 critérios (`R4-01` a `R4-22`, matrizes `d4_p1` a `d4_p10`, peso 100 cada) e 22 avaliações iniciais para `emp:rota_sul_d4` (13 com nota 4 para blocos quantitativos/documentais e 9 com nota `NULL` aguardando RT/Claude) | Exige `015`; trava contra duplicação em `criterio_conformidade` e `avaliacao_conformidade`; valida 22 critérios, 10 matrizes e 22 avaliações |
| `docs/revisao_d4_sql/05_textos_claude_vagas.sql` | Preenche as 14 seções-vaga e dá nota aos 9 critérios abertos (`R4-01`–`R4-03`, `R4-12`–`R4-14`, `R4-18`–`R4-20`) | Trava se não houver exatamente 14 vagas; confere ao fim que não sobrou vaga nem critério sem nota |
| `docs/revisao_d4_sql/06_homologa_d4.sql` | Homologa seções, régua, premissas, classificações e evidências selecionadas, com justificativa da contadora | Exige o SQL 05; confere as contagens antes; confere ao fim que a quarentena do D4 está zerada |

## Achados principais (remetendo aos documentos e tabelas)

Os valores apurados constam exclusivamente das tabelas geradas pelas rotinas em `sistema/d4/`, do `RELATORIO_TECNICO.md` e da planilha `D4_Memoria_Calculo.xlsx`:

- **Enquadramento e faturamento (Doc 02, Tabelas 1–3; `RELATORIO_TECNICO.md` §2 q. 1–3 e §5)**: isoladamente, Rota Sul (contabilidade) e Meia Ponte (NF-e de saída) ficam abaixo do teto do Simples Nacional (LC 123/2006, art. 3º, II) tanto em 12 meses quanto na projeção de 2026, embora a Meia Ponte se aproxime do limite na projeção anual. Somadas, as duas operações superam o teto nos dois critérios. Na Rota Sul, a matriz concentra as entradas operacionais no extrato bancário e a filial de Itajaí concentra parcela minoritária de saídas sem ingressos próprios de receita.
- **Perfil de clientes e vendas (Doc 03, Tabelas 1–3; `RELATORIO_TECNICO.md` §2 q. 4–7)**: o conjunto tem forte predominância de vendas B2B, com diferença marcante entre as empresas — a Rota Sul opera apenas internamente em SC segundo o CFOP, com parcela relevante de varejo B2C e carteira B2B mais concentrada, enquanto a Meia Ponte realiza maioria de vendas interestaduais (DF, ES, MG), foco quase exclusivo em B2B e carteira pulverizada.
- **Fornecedores, compras e importações (Doc 04, Tabelas 1–4; `RELATORIO_TECNICO.md` §2 q. 10, 13–17)**: ambas dependem majoritariamente de importações diretas (com fornecedores distintos no exterior), complementadas na Meia Ponte por compras nacionais de capacetes. Há despesas recorrentes de frete rodoviário (CT-e), armazenagem e despacho aduaneiro (NFS-e) e utilidades, além de pagamentos de aluguel e honorários/autônomos sujeitos a verificação documental.
- **Simulação Modelo A × Modelo B (Doc 05; `D4_Memoria_Calculo.xlsx`, incluindo aba `Quadro_Comparativo`; `RELATORIO_TECNICO.md` §4)**: os cenários com premissas do enunciado e valores apurados nos documentos coincidem na média mensal (jan–ago/2026), com alíquotas didáticas. No conjunto, o Modelo B reduz ligeiramente o desembolso líquido mensal em comparação ao DAS do Modelo A e amplia expressivamente o crédito transferido aos clientes B2B, porém com efeitos opostos entre Rota Sul e Meia Ponte.
- **Divergências e sinais societários (Doc 06, Tabelas 1–4; Doc 08; `RELATORIO_TECNICO.md` §6–7)**: os números da Carta dos Sócios (14/09/2026) divergem para menor do faturamento contábil da Rota Sul e da faixa mensal das NF-e da Meia Ponte; na Meia Ponte, os valores declarados no PGDAS-D (jan–jul/2026) ficam abaixo das NF-e emitidas e não há PGDAS-D localizado em ago/2026; os extratos registram aportes e retiradas dos mesmos sócios em ambas as empresas, contrapartes em comum e pagamentos mensais de pró-labore à titular formal.
- **Matriz de evidências (Doc 09, Tabela 1; `RELATORIO_TECNICO.md` §8)**: selecionadas 13 evidências distintas sobre 765 candidatas, com existência física verificada dos arquivos originais no acervo e cobertura das categorias presentes para ambas as empresas.

## Lacunas conhecidas

### Lacunas do acervo e dos dados (`Doc 06`, `00_diagnostico.md` e `RELATORIO_TECNICO.md` §8)

- **Meia Ponte sem contabilidade e sem estoque**: 20 meses sem lançamentos contábeis na base e 0 registros de movimentação ou abertura de estoque.
- **Extratos de 2025 e PGDAS-D 08/2026 da Meia Ponte**: 12 meses de 2025 sem movimentos bancários e ausência do PGDAS-D de agosto/2026 apesar das NF-e emitidas no mês.
- **Débitos Siscomex sem guia individual (Meia Ponte)**: pagamentos de tributos aduaneiros no extrato sem guia correspondente em `erp.guia`, além de 8 NF-e de saída de ago/2026 sem recebimento liquidado no extrato na janela de conciliação.
- **Documentos da Rota Sul ausentes na base**: 0 NF-e de entrada de importação (apesar dos contratos de câmbio de 2025 e 2026), 0 NF-e de transferência matriz × filial (CFOP 5.152/6.152) apesar dos CT-e entre Itajaí e Joinville, ausência de NFC-e itemizadas de balcão, 168 NF-e sem `uf_destino` preenchida e diferença entre o saldo da planilha de coerência de estoques e o saldo contábil.
- **Dados cadastrais e bancários faltantes**: 3 contas bancárias sem saldo inicial explícito no extrato; ausência de identificação do regime tributário dos clientes B2B, fornecedores nacionais, locadores e prestadores de serviços; movimentos `537` e `689` (`TED418550`) da Rota Sul gravados com `valor_centavos = 0` na base original.

### Pendências após a homologação

- **Opção pelo regime regular de IBS e CBS:** confirmar com os sócios, no Portal do Simples Nacional, se houve opção para o 1º semestre de 2027; o cancelamento é possível até 20/12/2026 (Doc 01, resposta 10; Doc 07).
- **Fontes secundárias:** parte do calendário da Resolução CGSN nº 194/2026 e da Resolução CGSN nº 196/2026 foi conferida em publicações de entidades e de imprensa especializada; o Doc 01 registra a ressalva de conferência no Portal do Simples Nacional.
- **Documentos adicionais:** os itens listados no Doc 06 dependem de entrega pelos sócios e não alteram o pacote emitido.
