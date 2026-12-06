-- D4 · SQL 04: régua de conformidade do Dossiê 4 (22 critérios R4-01 a R4-22 nas matrizes d4_p1 a d4_p10)
-- e avaliações iniciais vinculadas a emp:rota_sul_d4 (status_validacao = 'pendente_revisao').
-- Cobre todos os 18 itens da seção 10 do Doc 1 e as exigências específicas das seções 5/7, 6, 8 e 9.
-- Rodar UMA vez, após a migração 015_d4_documentos.sql. Se rodar de novo, a trava interrompe.
BEGIN;

DO $$
DECLARE
    v_qtd_crit int;
    v_qtd_av   int;
BEGIN
    SELECT count(*) INTO v_qtd_crit
      FROM auditoria.criterio_conformidade
     WHERE dossie = 'D4';

    IF v_qtd_crit > 0 THEN
        RAISE EXCEPTION '04_regua_d4 já aplicado (% critérios do D4 encontrados). Não rode de novo.', v_qtd_crit;
    END IF;

    SELECT count(*) INTO v_qtd_av
      FROM auditoria.avaliacao_conformidade
     WHERE dossie = 'D4';

    IF v_qtd_av > 0 THEN
        RAISE EXCEPTION '04_regua_d4 já aplicado (% avaliações do D4 encontradas). Não rode de novo.', v_qtd_av;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM auditoria.schema_migration WHERE versao = '015_d4_documentos'
    ) THEN
        RAISE EXCEPTION 'Rode antes a migração 015_d4_documentos.sql.';
    END IF;
END $$;

-- 1) Critérios R4-01..R4-22 (matrizes d4_p1 a d4_p10, peso 100 cada)
INSERT INTO auditoria.criterio_conformidade
    (chave, matriz, bloco, bloco_titulo, bloco_peso, codigo, descricao, referencia_fonte, dossie)
VALUES
    ('crit:d4:R4-01', 'd4_p1', 'P1', '1. Apresentação da consulta e fundamentação normativa (Parte I)', 100, 'R4-01',
     'Item 1 da seção 10: apresentação da consulta dos sócios, contexto da hipótese de permanência no Simples Nacional a partir de 2027 e síntese das conclusões para Rota Sul e Meia Ponte.',
     'Doc 1, seção 2 e seção 10, item 1', 'D4'),

    ('crit:d4:R4-02', 'd4_p1', 'P1', '1. Apresentação da consulta e fundamentação normativa (Parte I)', 100, 'R4-02',
     'Item 2 da seção 10: síntese das regras aplicáveis ao Simples integral (Modelo A) e ao Simples híbrido (Modelo B) na apuração de IBS e CBS, respondendo às 13 perguntas da Parte I.',
     'Doc 1, seção 6 (Parte I, q. 1–13) e seção 10, item 2', 'D4'),

    ('crit:d4:R4-03', 'd4_p1', 'P1', '1. Apresentação da consulta e fundamentação normativa (Parte I)', 100, 'R4-03',
     'Exigência da seção 6: indicação precisa de dispositivo oficial (lei, artigo, parágrafo, inciso, resolução ou pergunta oficial) para todas as 13 respostas da Parte I, vedada resposta sem fonte normativa.',
     'Doc 1, seção 6 (LC 214/2025, LC 123/2006, Res. CGSN 186/2026, P&R Simples Nacional, RFB e CGIBS)', 'D4'),

    ('crit:d4:R4-04', 'd4_p2', 'P2', '2. Levantamento documental e enquadramento no Simples', 100, 'R4-04',
     'Item 3 da seção 10: levantamento documental completo do acervo SIGAA para Rota Sul (matriz Joinville e filial Itajaí) e Meia Ponte (Goiânia), cobrindo extratos, documentos fiscais, guias, contabilidade, estoques e câmbios.',
     'Doc 1, seção 7 (Parte II) e seção 10, item 3', 'D4'),

    ('crit:d4:R4-05', 'd4_p2', 'P2', '2. Levantamento documental e enquadramento no Simples', 100, 'R4-05',
     'Item 4 da seção 10: análise de enquadramento e do limite do Simples Nacional (teto de R$ 4.800.000,00) para Rota Sul, Meia Ponte e conjunto em 12 meses e na projeção de 2026, mais participação matriz versus filial (Parte II, q. 1–3).',
     'Doc 1, seção 7 (Parte II, q. 1–3) e seção 10, item 4; LC 123/2006, art. 3º', 'D4'),

    ('crit:d4:R4-06', 'd4_p3', 'P3', '3. Perfil dos clientes, fornecedores, compras e importações', 100, 'R4-06',
     'Item 5 da seção 10: análise do perfil dos clientes e das vendas por empresa e no conjunto (internas × interestaduais, B2B × B2C, concentração, identificação do regime dos clientes e impacto do crédito reduzido) (Parte II, q. 4–9).',
     'Doc 1, seção 7 (Parte II, q. 4–9) e seção 10, item 5', 'D4'),

    ('crit:d4:R4-07', 'd4_p3', 'P3', '3. Perfil dos clientes, fornecedores, compras e importações', 100, 'R4-07',
     'Item 6 da seção 10: análise do perfil dos fornecedores nacionais e do exterior, verificação de regime tributário disponível nos documentos e potencial de geração de crédito no Simples híbrido (Parte II, q. 11–12).',
     'Doc 1, seção 7 (Parte II, q. 11–12) e seção 10, item 6', 'D4'),

    ('crit:d4:R4-08', 'd4_p3', 'P3', '3. Perfil dos clientes, fornecedores, compras e importações', 100, 'R4-08',
     'Item 7 da seção 10: análise das compras e importações diretas, tributos aduaneiros, fretes, armazenagem, serviços aduaneiros e despesas creditáveis, transferências matriz–filial e estoques/custo (Parte II, q. 10, 13–17).',
     'Doc 1, seção 7 (Parte II, q. 10, 13–17) e seção 10, item 7', 'D4'),

    ('crit:d4:R4-09', 'd4_p4', 'P4', '4. Simulação A × B (enunciado e apurado) e Parte II quantitativa', 100, 'R4-09',
     'Item 8 da seção 10: simulação do Simples integral (Modelo A) para o conjunto, Rota Sul e Meia Ponte, apurando IBS e CBS hipotéticos no DAS, aproveitamento de créditos e crédito dos clientes B2B.',
     'Doc 1, seções 4, 5.1 e seção 10, item 8', 'D4'),

    ('crit:d4:R4-10', 'd4_p4', 'P4', '4. Simulação A × B (enunciado e apurado) e Parte II quantitativa', 100, 'R4-10',
     'Item 9 da seção 10: simulação do Simples híbrido (Modelo B) para o conjunto, Rota Sul e Meia Ponte, apurando débito sobre vendas, crédito sobre aquisições creditáveis, valor líquido e crédito dos clientes B2B.',
     'Doc 1, seções 4, 5.2 e seção 10, item 9', 'D4'),

    ('crit:d4:R4-11', 'd4_p4', 'P4', '4. Simulação A × B (enunciado e apurado) e Parte II quantitativa', 100, 'R4-11',
     'Exigência das seções 5 e 7: confronto da simulação A × B nos cenários enunciado (seção 4) e apurado (Parte II) com análise de sensibilidade, justificativa do tratamento de tributos/despesas e respostas quantitativas da Parte II.',
     'Doc 1, seções 4, 5 e 7 (Parte II)', 'D4'),

    ('crit:d4:R4-12', 'd4_p5', 'P5', '5. Quadro comparativo, vantagens, desvantagens e riscos', 100, 'R4-12',
     'Item 10 da seção 10: quadro comparativo entre Simples integral e Simples híbrido integrando impacto financeiro, crédito em cadeia, efeito comercial B2B/B2C e exigência de controles.',
     'Doc 1, seção 9 e seção 10, item 10', 'D4'),

    ('crit:d4:R4-13', 'd4_p5', 'P5', '5. Quadro comparativo, vantagens, desvantagens e riscos', 100, 'R4-13',
     'Exigência da seção 9: quadro comparativo obrigatório preenchido para todos os 13 critérios (permanência no Simples Nacional, forma de recolhimento, crédito das aquisições das empresas, crédito dos clientes, impacto B2B, impacto B2C, preços e margens, complexidade operacional, necessidade de sistema, capital de giro, riscos, vantagens e desvantagens).',
     'Doc 1, seção 9 (Quadro comparativo obrigatório)', 'D4'),

    ('crit:d4:R4-14', 'd4_p5', 'P5', '5. Quadro comparativo, vantagens, desvantagens e riscos', 100, 'R4-14',
     'Item 11 da seção 10: análise crítica de vantagens, desvantagens e riscos (efetividade dos créditos, custos de conformidade, preços e margens, sistemas, capital de giro, risco societário e ético).',
     'Doc 1, seção 5.2 e seção 10, item 11', 'D4'),

    ('crit:d4:R4-15', 'd4_p6', 'P6', '6. Divergências, informações não localizadas e documentos adicionais', 100, 'R4-15',
     'Item 12 da seção 10: divergências identificadas entre a carta dos sócios e os documentos do acervo (faturamento, médias mensais, localização, estoque e PGDAS-D) e conciliação bancária/contábil, cada uma com evidência (Parte II, q. 18–19).',
     'Doc 1, seção 7 (Parte II, q. 18–19) e seção 10, item 12', 'D4'),

    ('crit:d4:R4-16', 'd4_p6', 'P6', '6. Divergências, informações não localizadas e documentos adicionais', 100, 'R4-16',
     'Item 13 da seção 10: registro explícito das informações não localizadas no SIGAA (contabilidade e estoque da Meia Ponte, extratos 2025 da Meia Ponte, PGDAS-D 08/2026, NF-e de transferência e importação da Rota Sul) (Parte II, q. 20).',
     'Doc 1, seção 7 (Parte II, q. 20) e seção 10, item 13', 'D4'),

    ('crit:d4:R4-17', 'd4_p6', 'P6', '6. Divergências, informações não localizadas e documentos adicionais', 100, 'R4-17',
     'Item 14 da seção 10: lista objetiva dos documentos adicionais necessários a solicitar aos sócios e à administração para controle de débitos e créditos e conclusão definitiva da análise (Parte II, q. 21).',
     'Doc 1, seção 7 (Parte II, q. 21) e seção 10, item 14', 'D4'),

    ('crit:d4:R4-18', 'd4_p7', 'P7', '7. Recomendação preliminar e providências para 2027', 100, 'R4-18',
     'Item 15 da seção 10: recomendação preliminar fundamentada na legislação, na simulação e nos documentos do acervo, respeitando as conclusões permitidas na seção 11 e o exame ético-societário da carta dos sócios.',
     'Doc 1, seção 10, item 15 e seção 11', 'D4'),

    ('crit:d4:R4-19', 'd4_p7', 'P7', '7. Recomendação preliminar e providências para 2027', 100, 'R4-19',
     'Item 16 da seção 10: providências para 2027 (regularização contábil e documental, controles de débitos e créditos, prazos de opção/cancelamento e diligências societárias).',
     'Doc 1, seção 10, item 16', 'D4'),

    ('crit:d4:R4-20', 'd4_p8', 'P8', '8. Referências oficiais e premissas', 100, 'R4-20',
     'Item 17 da seção 10: consolidação das referências oficiais consultadas com norma, dispositivo, link oficial e data da consulta, acompanhada das premissas didáticas e apuradas do estudo.',
     'Doc 1, seção 6 e seção 10, item 17', 'D4'),

    ('crit:d4:R4-21', 'd4_p9', 'P9', '9. Matriz de evidências documentais', 100, 'R4-21',
     'Item 18 da seção 10: matriz de evidências documentais ligando cada conclusão ao tipo de documento, nome exato do arquivo no SIGAA, data ou competência, valor e informação extraída.',
     'Doc 1, seção 8 e seção 10, item 18', 'D4'),

    ('crit:d4:R4-22', 'd4_p10', 'P10', '10. Cobertura documental mínima (seção 8) e declaração de uso de IA', 100, 'R4-22',
     'Exigência da seção 8 e transparência acadêmica: matriz com no mínimo 12 documentos distintos do SIGAA, sendo ao menos 4 por empresa (Rota Sul e Meia Ponte), registro padronizado de lacunas e declaração de uso de IA.',
     'Doc 1, seção 8 (Exigência mínima sugerida); Plano de Ensino CCA0174', 'D4')
ON CONFLICT (chave) DO NOTHING;

-- 2) Avaliações iniciais vinculadas a emp:rota_sul_d4 (status_validacao = 'pendente_revisao')
INSERT INTO auditoria.avaliacao_conformidade
    (chave, empresa_id, criterio_id, nota_v1, nota, nao_aplicavel, referencia_localizacao, justificativa_sustentacao,
     origem_registro, status_validacao, autor, dossie)
SELECT 'av:d4:' || c.codigo,
       e.id,
       c.id,
       NULL,
       v.nota,
       false,
       v.ref_loc,
       v.just,
       'usuario',
       'pendente_revisao',
       'Grupo G07',
       'D4'
  FROM auditoria.criterio_conformidade c
  JOIN erp.empresa e ON e.chave = 'emp:rota_sul_d4'
  JOIN (VALUES
    ('R4-01', NULL::int, 'Doc 00 (d4_00_indice)',
     'Aguarda redação da síntese final da consulta dos sócios pela RT após preenchimento dos Docs 01, 05, 07 e 08.'),
    ('R4-02', NULL::int, 'Doc 01 (d4_01_normas)',
     'Aguarda redação das respostas normativas das 13 perguntas da Parte I pela RT com base no levantamento normativo.'),
    ('R4-03', NULL::int, 'Doc 01 (d4_01_normas); Doc 10 (d4_10_premissas)',
     'Aguarda vinculação final dos dispositivos legais, links oficiais e datas de consulta em cada resposta da Parte I pela RT.'),
    ('R4-04', 4, 'Doc 02 (d4_02_enquadramento); Relatório Técnico',
     'Levantamento completo do acervo de Rota Sul (matriz/filial) e Meia Ponte executado por script auditável sobre a base carregada.'),
    ('R4-05', 4, 'Doc 02 (d4_02_enquadramento); Relatório Técnico (Parte II, q. 1–3)',
     'Faturamento em 12 meses e jan–ago/2026, projeção anual contra o teto de R$ 4.800.000,00 e participação matriz × filial apurados objetivamente; análise jurídica do grupo econômico remetida ao Doc 08.'),
    ('R4-06', 4, 'Doc 03 (d4_03_clientes); Relatório Técnico (Parte II, q. 4–9)',
     'Proporções B2B/B2C, internas/interestaduais, Top 10 clientes e HHI apurados para ambas as empresas; ausência de regime dos clientes nos documentos registrada como lacuna.'),
    ('R4-07', 4, 'Doc 04 (d4_04_aquisicoes); Relatório Técnico (Parte II, q. 11–12)',
     'Perfil de fornecedores nacionais e do exterior, identificação de optante do Simples nas compras nacionais e classificação de aquisições creditáveis concluídos.'),
    ('R4-08', 4, 'Doc 04 (d4_04_aquisicoes); Relatório Técnico (Parte II, q. 10, 13–17)',
     'Importações diretas, guias e tributos aduaneiros, CT-e de frete, armazenagem/despacho, despesas creditáveis, ausência de NF-e de transferência e situação dos estoques apurados.'),
    ('R4-09', 4, 'Doc 05 (d4_05_simulacao); D4_Memoria_Calculo.xlsx',
     'Simulação do Modelo A (Simples integral) calculada com fórmulas na planilha e script determinístico para conjunto, Rota Sul e Meia Ponte.'),
    ('R4-10', 4, 'Doc 05 (d4_05_simulacao); D4_Memoria_Calculo.xlsx',
     'Simulação do Modelo B (Simples híbrido) calculada com débito, crédito sobre aquisições creditáveis, líquido e crédito B2B para conjunto e empresas isoladas.'),
    ('R4-11', 4, 'Doc 05 (d4_05_simulacao); D4_Memoria_Calculo.xlsx; Relatório Técnico',
     'Cenários enunciado e apurado confrontados com análise de sensibilidade e respostas quantitativas da Parte II geradas sem valores digitados.'),
    ('R4-12', NULL::int, 'Doc 05 (d4_05_simulacao)',
     'Aguarda redação da leitura comparativa qualitativa entre Modelo A e Modelo B pela RT.'),
    ('R4-13', NULL::int, 'Doc 05 (d4_05_simulacao); D4_Memoria_Calculo.xlsx (aba Quadro_Comparativo)',
     'Aguarda preenchimento qualitativo completo dos 13 critérios obrigatórios da seção 9 pela RT.'),
    ('R4-14', NULL::int, 'Doc 05 (d4_05_simulacao); Doc 08 (d4_08_parecer_carta)',
     'Aguarda redação de vantagens, desvantagens, riscos, capital de giro e parecer ético-societário pela RT.'),
    ('R4-15', 4, 'Doc 06 (d4_06_divergencias); Relatório Técnico (Parte II, q. 18–19)',
     'Divergências entre a carta dos sócios e o acervo (faturamento, médias mensais, localização, estoque e PGDAS-D) e conciliação bancária/contábil inventariadas com evidência.'),
    ('R4-16', 4, 'Doc 06 (d4_06_divergencias); Relatório Técnico (Parte II, q. 20)',
     'Lacunas do acervo SIGAA listadas explicitamente: contabilidade e estoque da Meia Ponte, extratos 2025 da Meia Ponte, PGDAS-D 08/2026 e NF-e de transferência/importação da Rota Sul.'),
    ('R4-17', 4, 'Doc 06 (d4_06_divergencias); Relatório Técnico (Parte II, q. 21)',
     'Relação de documentos adicionais a solicitar aos sócios e à administração consolidada para viabilizar controle de débitos e créditos.'),
    ('R4-18', NULL::int, 'Doc 07 (d4_07_recomendacao); Doc 08 (d4_08_parecer_carta)',
     'Aguarda definição e redação da recomendação preliminar pela RT conforme as conclusões permitidas na seção 11.'),
    ('R4-19', NULL::int, 'Doc 07 (d4_07_recomendacao)',
     'Aguarda redação do plano de providências para 2027 pela RT.'),
    ('R4-20', NULL::int, 'Doc 01 (d4_01_normas); Doc 10 (d4_10_premissas)',
     'Aguarda validação final das referências oficiais pela RT após conclusão da fundamentação normativa no Doc 01.'),
    ('R4-21', 4, 'Doc 09 (d4_09_evidencias); D4_Memoria_Calculo.xlsx',
     'Matriz de evidências montada e persistida para homologação com tipo de documento, nome do arquivo no SIGAA, competência, valor e informação extraída.'),
    ('R4-22', 4, 'Doc 09 (d4_09_evidencias); Doc 11 (d4_11_ia)',
     'Matriz seleciona 13 documentos distintos do SIGAA (4 da Rota Sul e 9 da Meia Ponte), superando o mínimo de 12 documentos e 4 por empresa; declaração de IA prevista no Doc 11.')
  ) AS v(cod, nota, ref_loc, just)
    ON v.cod = c.codigo
 WHERE c.dossie = 'D4'
ON CONFLICT (chave) DO NOTHING;

-- 3) Conferência final antes do COMMIT
DO $$
DECLARE
    v_crit_total int;
    v_av_total   int;
    v_matrizes   int;
    v_pend       int;
    v_emp_id     bigint;
    v_emp_av     int;
BEGIN
    SELECT count(*), count(DISTINCT matriz)
      INTO v_crit_total, v_matrizes
      FROM auditoria.criterio_conformidade
     WHERE dossie = 'D4';

    IF v_crit_total <> 22 THEN
        RAISE EXCEPTION 'Esperados 22 critérios para dossie = D4 (encontrados %).', v_crit_total;
    END IF;

    IF v_matrizes <> 10 THEN
        RAISE EXCEPTION 'Esperadas 10 matrizes distintas (d4_p1..d4_p10) para dossie = D4 (encontradas %).', v_matrizes;
    END IF;

    SELECT id INTO v_emp_id FROM erp.empresa WHERE chave = 'emp:rota_sul_d4';
    IF v_emp_id IS NULL THEN
        RAISE EXCEPTION 'Empresa emp:rota_sul_d4 não encontrada.';
    END IF;

    SELECT count(*),
           count(*) FILTER (WHERE status_validacao = 'pendente_revisao' AND origem_registro = 'usuario'),
           count(*) FILTER (WHERE empresa_id = v_emp_id)
      INTO v_av_total, v_pend, v_emp_av
      FROM auditoria.avaliacao_conformidade
     WHERE dossie = 'D4';

    IF v_av_total <> 22 THEN
        RAISE EXCEPTION 'Esperadas 22 avaliações para dossie = D4 (encontradas %).', v_av_total;
    END IF;

    IF v_pend <> 22 OR v_emp_av <> 22 THEN
        RAISE EXCEPTION 'Avaliações D4 inválidas: pendentes=% emp_rota_sul_d4=% (esperado 22).', v_pend, v_emp_av;
    END IF;
END $$;

COMMIT;
