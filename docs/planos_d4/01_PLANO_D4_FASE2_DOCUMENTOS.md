# Dossiê 4, fase 2: documentos, emissão e homologação

> **Executor:** Antigravity, com o orquestrador Gemini como `self` e a skill `agent-routing`. **De 0 a 100, sem paradas**: dúvidas vão para `docs/planos_d4/saida/LOG_ORQUESTRADOR.md`.
> **Autor:** Claude (06/12/2026). **O orquestrador escreve as specs** (`docs/planos_d4/specs_f2/`) e o lote (`batch_d4_f2.json`) a partir deste plano. Use o mesmo formato da fase 1 (`docs/planos_d4/specs/`, `batch_d4.json`).
> **Pré-requisito:** a fase 1 está concluída (ramo `d4-tecnico`; `docs/planos_d4/saida/RELATORIO_TECNICO.md`). **Todas** as regras do §4 e o canal de banco do §9 de `00_PLANO_D4_TECNICO.md` continuam valendo, com as exceções do §4 abaixo.
> **Prazo:** pacote emitido até **12/12/2026**. A entrega é em 14/12/2026, 23h59.

## 1. O que entregar

O enunciado do Doc 1 (`../D4/Atividade_Dossie4_Doc1_SN_Reforma_Tributaria_ALUNOS.docx`) pede uma **nota técnica** com 18 itens (seção 10), o quadro comparativo (seção 9), a matriz de evidências (seção 8) e as conclusões permitidas (seção 11). Seguimos o padrão do D3: um PDF por bloco, a planilha e o registro de revisão. Pasta de entrega: `G:\Meu Drive\Nath\Laboratório\Dossiê 04`, com arquivos nomeados "NN - Título".

| Nº | Documento (`documento`) | Itens da seção 10 | Perguntas | Quem redige |
|---|---|---|---|---|
| 00 | Índice geral e apresentação da consulta (`d4_00_indice`) | 1 | — | Gemini (estrutura); **Claude** (síntese final) |
| 01 | Fundamentação normativa: Parte I (`d4_01_normas`) | 2, 17 | Parte I, 1–13 | Gemini levanta os textos legais; **Claude** redige as respostas |
| 02 | Levantamento documental e enquadramento no Simples (`d4_02_enquadramento`) | 3, 4 | II-1 a II-3 | Gemini |
| 03 | Perfil de clientes e de vendas (`d4_03_clientes`) | 5 | II-4 a II-9 | Gemini |
| 04 | Fornecedores, compras e importações (`d4_04_aquisicoes`) | 6, 7 | II-10 a II-17 | Gemini |
| 05 | Simulação: Simples integral × híbrido e quadro comparativo (`d4_05_simulacao`) | 8, 9, 10, 11 | seção 5 e seção 9 | Gemini (tabelas e método); **Claude** (vantagens, desvantagens e riscos) |
| 06 | Divergências, lacunas e documentos adicionais (`d4_06_divergencias`) | 12, 13, 14 | II-18 a II-21 | Gemini |
| 07 | Recomendação preliminar e providências para 2027 (`d4_07_recomendacao`) | 15, 16 | seção 11 | **Claude** |
| 08 | Parecer sobre a carta dos sócios: grupo econômico, receita declarada e ética (`d4_08_parecer_carta`) | complementar (carta) | — | **Claude** |
| 09 | Matriz de evidências documentais (`d4_09_evidencias`) | 18 | seção 8 | Gemini |
| 10 | Premissas, riscos, dúvidas e fontes oficiais (`d4_10_premissas`) | 17 | — | Gemini |
| 11 | Declaração de uso de inteligência artificial (`d4_11_ia`) | — | Plano de Ensino | Gemini |
| 12 | `D4_Memoria_Calculo.xlsx` (planilha) | 8, 9 | — | Gemini (já existe; acabamento) |
| 13 | Registro de revisão do Dossiê 4 (`docs/D4_REGISTRO_REVISAO.md` → PDF) | — | — | Gemini |

**Docs marcados "Claude":** o Gemini cria a estrutura, as seções vazias (texto "Em redação pela RT") e as tabelas de números. Ele **não** redige parecer, recomendação, conclusão jurídica nem a resposta ética. Claude preenche esses textos depois, por SQL.

## 2. Padrão a seguir (estude antes de escrever código)

- **Emissor:** `sistema/web/emissor_dossie3.py`, com `DOCUMENTOS`, `VAGAS_D3`, `carregar_dados_dossie3`, carimbo de cabeçalho e rodapé com PyMuPDF e o CSS próprio.
- **Template:** `sistema/web/templates/pdf/d3_doc.html` e as macros de `_m.html`.
- **Textos:** ficam em `erp.documento_secao` (`dossie='D4'`, chave `sec:d4:NN:codigo`, `status_validacao='pendente_revisao'`, `origem_registro='usuario'`). Modelos: `docs/revisao_d3_sql/21_…` a `24_…`. Homologação no modelo de `26_homologa_textos.sql`.
- **Régua de conformidade:** `auditoria.criterio_conformidade` e `auditoria.avaliacao_conformidade` com `dossie='D4'`. Modelo: os SQL de régua do D3 em `docs/revisao_d3_sql/`. Um critério por item da seção 10 e um por exigência das seções 6 a 9 (fontes citadas, 12 evidências, quadro obrigatório).
- **Guia visual:** padrão DMA. Texto em página retrato e tabela em paisagem; nenhuma página quase vazia; letra mínima de 7,8 pt; nenhum jargão de sistema no corpo (`erp.`, `motor`, `d4_`), que fica só no Doc 13.
- **Planilha:** `sistema/d4/planilha_d4.py`. Acrescente a aba `Quadro_Comparativo` (seção 9, as 15 linhas) e confira o estilo com `planilha_dossie3.py`.
- **Números:** os documentos leem de `sistema.d4` (`base.carregar()` + `indicadores`, `motor_reforma`, `conciliacao`, `evidencias`). **Nenhum número digitado no texto**: o texto remete às tabelas ("Tabela 2").

## 3. Tarefas sugeridas (o orquestrador detalha as specs)

1. **SQL de dados das tabelas `d4_*`.** Um script em `sistema/d4/` gera `docs/revisao_d4_sql/01_…sql` que preenche `erp.d4_classificacao_bancaria`, `d4_premissas_apuradas` e `d4_evidencia_documental` a partir do motor, com trava, `origem_registro='motor_d4'` e `pendente_revisao`. Aplique na caixa e rode `rodar_tudo`: os `provisorio_ate` devem sumir.
2. **Migração 015** (`sistema/pg/migrations/015_d4_documentos.sql`): acrescenta os `documento` `d4_00_indice` … `d4_11_ia` no `CHECK` de `erp.documento_secao` e as matrizes `d4_p1`… no `CHECK` de `criterio_conformidade.matriz` (exceção do §4).
3. **Emissor e template do D4:** `sistema/web/emissor_dossie4.py` e `templates/pdf/d4_doc.html`, com vagas por documento.
4. **Ligação na plataforma:** contexto D4 em `sistema/web/app.py`, só acréscimo, no mesmo molde das linhas que tratam `D3` (escolha do emissor, xlsx, sessão). A tela de homologação deve listar as seções do D4.
5. **Textos dos Docs 02, 03, 04, 06, 09, 10, 11** (SQL `docs/revisao_d4_sql/1x_textos_…sql`): objetivo, método, leitura das tabelas e conclusão descritiva. Cada pergunta da Parte II é respondida **de forma explícita**, com remissão à tabela e à evidência. Onde o relatório técnico manda "Perguntas para Claude", escreva só o fato e deixe a vaga.
6. **Estrutura dos Docs 00, 01, 05, 07, 08**, com tabelas e seções-vaga para Claude.
7. **Levantamento normativo para o Doc 01** (só pesquisa, sem redação final): `docs/planos_d4/saida/LEVANTAMENTO_NORMATIVO.md`. Para cada uma das 13 perguntas da Parte I, traga:
   - o dispositivo (lei, artigo, parágrafo, inciso) e o **texto literal**;
   - o link oficial (planalto.gov.br, receita.fazenda.gov.br, www8.receita.fazenda.gov.br/SimplesNacional, CGIBS) e a data da consulta;
   - um nível de confiança.
   Fontes mínimas: LC 214/2025, LC 123/2006, Resolução CGSN 186/2026, Perguntas e Respostas do Simples Nacional, orientações da RFB e do CGIBS. **Não invente artigo.** O que não for achado na fonte oficial deve ser marcado "não localizado".
8. **Régua do D4** (SQL de critérios e avaliação inicial), mais a seção D4 da view de quarentena (bloco `UNION ALL`).
9. **Planilha:** aba `Quadro_Comparativo` e conferência final.
10. **Registro de revisão** (`docs/D4_REGISTRO_REVISAO.md`), no modelo de `docs/D3_REGISTRO_REVISAO.md`: cronologia, decisões, SQL aplicados, lacunas.
11. **Emissão de teste na caixa:** gere todos os PDFs a partir da caixa, em `docs/planos_d4/saida/pdf_teste/`, e rode a checagem de qualidade (`dens.py` do D3, se existir; senão um script equivalente): nenhuma página com menos de 150 caracteres, "Página X de Y", nenhuma tabela larga em retrato.

## 4. Exceções às regras da fase 1 (só estas)

- **Arquivos que podem ser alterados**, além de `sistema/d4/`, `docs/planos_d4/` e `docs/revisao_d4_sql/`:
  - **novos:** `sistema/web/emissor_dossie4.py`, `sistema/web/templates/pdf/d4_doc.html`, `sistema/testes/test_d4_*.py`, `sistema/pg/migrations/015_d4_*.sql`, `docs/D4_REGISTRO_REVISAO.md`;
  - **só com acréscimo:** `sistema/web/app.py` (ramos `D4`), `sistema/web/repo*.py` (constantes `MATRIZES_D4`) e templates de tela que listam dossiês, se for preciso. O comportamento do D1, D2 e D3 não pode mudar.
- **`CHECK` de lista:** pode ser trocado por um **superconjunto**. Todos os valores antigos são mantidos, e a trava confere isso antes e depois.
- **Regressão obrigatória** a cada tarefa que tocar arquivo compartilhado: `python -m pytest -q sistema/testes -k "d1 or d2 or d3 or d4" --deselect sistema/testes/test_web_dossie1_ux_pdf.py`. Nenhuma falha nova; as falhas que já existiam ficam anotadas no LOG.
- A emissão final para o Drive **não** é feita pelo Gemini. Ela acontece depois que a usuária aplicar os SQL na produção e Claude preencher os textos.

## 5. Fim da fase 2 (o que o orquestrador entrega)

1. Todas as tarefas commitadas no ramo `d4-tecnico`. Nada de merge nem push.
2. Teste de fogo de novo: a caixa recriada a partir do dump + 014 + 015 + `revisao_d4_sql` na ordem deve gerar saídas idênticas.
3. `PROPOSTAS_BANCO.md` atualizado, com **a lista para a produção na ordem**: 014 (se ainda não aplicada), 015 e os `revisao_d4_sql`.
4. `docs/planos_d4/saida/PARA_CLAUDE.md`, curto, com:
   - as chaves das seções-vaga que Claude deve preencher (Docs 00, 01, 05, 07, 08) e o que cada uma precisa responder;
   - o caminho do `LEVANTAMENTO_NORMATIVO.md`;
   - os fatos de apoio do relatório técnico que pedem julgamento (seção 9 do relatório).
   Claude lê **só** esse arquivo e o levantamento.
5. Os PDFs de teste em `saida/pdf_teste/` e o resultado da checagem de qualidade.
