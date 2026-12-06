# Achados do validador agrupados por regra

Lotes lidos: 22 (22 concluídos). Achados: 1573. Registros do D2 (não mexer): 0.

| Grupo | Achados | Registros distintos | Gravidade | Empresas no banco |
|---|---|---|---|---|
| G01 empresa errada (registro no estabelecimento de outra empresa) | 183 | 183 | alta 183 | est:rota_sul_d4:matriz 183 |
| G02 CNPJ da filial 0002-71 → 0002-77 (E-07) | 80 | 80 | baixa 80 | est:rota_sul_d4:filial_itajai 80 |
| G03 parte vazia no banco — comprovante/contraparte | 6 | 6 | media 6 | est:rota_sul_d4:filial_itajai 3, est:rota_sul_d4:matriz 3 |
| G03 parte vazia no banco — comprovante/nome1 | 30 | 30 | media 30 | est:rota_sul_d4:filial_itajai 15, est:rota_sul_d4:matriz 15 |
| G03 parte vazia no banco — documento_fiscal/destinatario | 25 | 25 | media 25 | est:meia_ponte:matriz 20, est:rota_sul_d4:matriz 3, est:rota_sul_d4:filial_itajai 2 |
| G03 parte vazia no banco — documento_fiscal/emitente | 25 | 25 | media 25 | est:meia_ponte:matriz 20, est:rota_sul_d4:matriz 3, est:rota_sul_d4:filial_itajai 2 |
| G03 parte vazia no banco — documento_fiscal/nome1 | 23 | 23 | media 23 | est:rota_sul_d4:filial_itajai 12, est:rota_sul_d4:matriz 11 |
| G03 parte vazia no banco — documento_fiscal/nome2 | 20 | 20 | media 20 | est:rota_sul_d4:filial_itajai 12, est:rota_sul_d4:matriz 8 |
| G04 a própria empresa no lugar da outra parte — comprovante/contraparte | 320 | 320 | media 320 | est:meia_ponte:matriz 303, est:rota_sul_d4:matriz 15, est:rota_sul_d4:filial_itajai 2 |
| G04 a própria empresa no lugar da outra parte — comprovante/nome1 | 97 | 97 | media 97 | est:rota_sul_d4:matriz 85, est:rota_sul_d4:filial_itajai 12 |
| G04 a própria empresa no lugar da outra parte — documento_fiscal/emitente | 191 | 191 | media 191 | est:rota_sul_d4:matriz 183, est:meia_ponte:matriz 8 |
| G04 a própria empresa no lugar da outra parte — recibo/beneficiario | 12 | 12 | media 12 | est:meia_ponte:matriz 8, est:rota_sul_d4:filial_itajai 2, est:rota_sul_d4:matriz 2 |
| G04 a própria empresa no lugar da outra parte — recibo/nome1 | 24 | 24 | media 24 | est:rota_sul_d4:filial_itajai 12, est:rota_sul_d4:matriz 12 |
| G05 outra parte errada — cambio/exportador | 6 | 6 | media 6 | est:meia_ponte:matriz 4, est:rota_sul_d4:matriz 2 |
| G05 outra parte errada — cambio/nome1 | 17 | 17 | media 17 | est:rota_sul_d4:matriz 17 |
| G06 desconto comercial gravado como item positivo | 120 | 120 | alta 120 | est:rota_sul_d4:matriz 120 |
| G07 tributos informativos da fatura gravados como itens | 22 | 22 | alta 22 | est:rota_sul_d4:filial_itajai 13, est:rota_sul_d4:matriz 9 |
| G08 nome de pessoa com CNPJ, endereço ou (fictício) | 130 | 130 | baixa 130 | est:rota_sul_d4:matriz 77, est:rota_sul_d4:filial_itajai 45, est:meia_ponte:matriz 8 |
| G10 número do documento | 97 | 97 | baixa 97 | est:rota_sul_d4:matriz 55, est:rota_sul_d4:filial_itajai 24, est:meia_ponte:matriz 18 |
| G11 valor | 50 | 31 | alta 50 | est:rota_sul_d4:matriz 41, est:meia_ponte:matriz 8, est:rota_sul_d4:filial_itajai 1 |
| G12 tributo | 22 | 22 | alta 22 | est:rota_sul_d4:filial_itajai 10, est:rota_sul_d4:matriz 8, est:meia_ponte:matriz 4 |
| G13 data | 3 | 3 | media 3 | est:rota_sul_d4:matriz 3 |
| G14 inconsistência dentro do próprio PDF (não corrigir no banco) | 8 | 8 | baixa 8 | est:rota_sul_d4:matriz 8 |
| G90 falso positivo — contrato de crédito existe (erp.contrato_credito fora da exportação) | 3 | 1 | alta 3 | ? 3 |
| G91 falso positivo — tributos da DI ficam em erp.di_adicao (fora da exportação) | 4 | 4 | alta 4 | est:meia_ponte:matriz 4 |
| G92 falso positivo — apuração liga à empresa (empresa_id), não ao estabelecimento | 8 | 8 | alta 8 | null 8 |
| G93 falso positivo — erp.di não tem exportador (fica na NF-e de entrada e no câmbio) | 4 | 4 | media 4 | est:meia_ponte:matriz 4 |
| G99 outro | 43 | 43 | baixa 43 | est:rota_sul_d4:matriz 36, est:meia_ponte:matriz 7 |

## G01 empresa errada (registro no estabelecimento de outra empresa)

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-01 | NF3181_2026-01-05_NF3181_01_NFe-3181.pdf | documento_fiscal/9 | estabelecimento / cnpj_estabelecimento | est:rota_sul_d4:matriz / 12.345.678/0001-90 | Meia Ponte Pneus e Acessórios Ltda – ME / 41.234.567/0001-01 |
| Goiania_PDFs_individuais__2026-01 | NF3182_2026-01-05_NF3182_01_NFe-3182.pdf | documento_fiscal/10 | estabelecimento / cnpj_estabelecimento | est:rota_sul_d4:matriz / 12.345.678/0001-90 | Meia Ponte Pneus e Acessórios Ltda – ME / 41.234.567/0001-01 |
| Goiania_PDFs_individuais__2026-01 | NF3183_2026-01-06_NF3183_01_NFe-3183.pdf | documento_fiscal/11 | estabelecimento / cnpj_estabelecimento | est:rota_sul_d4:matriz / 12.345.678/0001-90 | Meia Ponte Pneus e Acessórios Ltda – ME / 41.234.567/0001-01 |
| Goiania_PDFs_individuais__2026-01 | NF3184_2026-01-08_NF3184_01_NFe-3184.pdf | documento_fiscal/12 | estabelecimento / cnpj_estabelecimento | est:rota_sul_d4:matriz / 12.345.678/0001-90 | Meia Ponte Pneus e Acessórios Ltda – ME / 41.234.567/0001-01 |
| Goiania_PDFs_individuais__2026-01 | NF3185_2026-01-09_NF3185_01_NFe-3185.pdf | documento_fiscal/13 | estabelecimento / cnpj_estabelecimento | est:rota_sul_d4:matriz / 12.345.678/0001-90 | Meia Ponte Pneus e Acessórios Ltda – ME / 41.234.567/0001-01 |

## G02 CNPJ da filial 0002-71 → 0002-77 (E-07)

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F01_2025-02-02_BOL005_01_Boleto-aluguel.pdf | titulo/10 | cnpj_estabelecimento | 12.345.678/0002-71 | 12.345.678/0002-77 |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F01_2025-02-02_BOL005_03_Recibo-aluguel.pdf | recibo/18 | cnpj_estabelecimento | 12.345.678/0002-71 | 12.345.678/0002-77 |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F02_2025-02-03_PGT398385_01_NFSe-2025-001875.pdf | documento_fiscal/243 | cnpj_estabelecimento | 12.345.678/0002-71 | 12.345.678/0002-77 |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F03_2025-02-04_FRT705052_01_CTe-004204.pdf | documento_fiscal/244 | cnpj_estabelecimento | 12.345.678/0002-71 | 12.345.678/0002-77 |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F04_2025-02-05_PGT100610_01_NFSe-2025-001882.pdf | documento_fiscal/245 | cnpj_estabelecimento | 12.345.678/0002-71 | 12.345.678/0002-77 |

## G03 parte vazia no banco — comprovante/contraparte

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Individuais_parte1_2025-02_a_2025-05__2025-05 | Filial/F03_2025-05-14_TED653463_01_Comprovante-TED-recebida.pdf | comprovante/546 | nome1 (contraparte) | null | Rota Sul Importadora Ltda – Matriz |
| Individuais_parte1_2025-02_a_2025-05__2025-05 | Matriz/M08_2025-05-13_TED653463_02_Comprovante-TED-enviada.pdf | comprovante/558 | nome1 (contraparte) | null | Rota Sul Importadora Ltda – Filial Itajaí/SC |
| raiz | F04_2025-01-22_TED311387_01_Comprovante-TED-recebida.pdf | comprovante/4 | nome1 (contraparte) | null | Rota Sul Importadora Ltda – Matriz |
| raiz | F06_2025-01-24_TED541270_01_Comprovante-TED-recebida.pdf | comprovante/6 | nome1 (contraparte) | null | Rota Sul Importadora Ltda – Matriz |
| raiz | M22_2025-01-22_TED311387_02_Comprovante-TED-enviada.pdf | comprovante/1102 | nome1 (contraparte) | null | Rota Sul Importadora Ltda – Filial Itajaí/SC |

## G03 parte vazia no banco — comprovante/nome1

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F06_2025-02-15_TED987401_01_Comprovante-TED-recebida.pdf | comprovante/441 | nome1 | null | Rota Sul Importadora Ltda – Matriz |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F07_2025-02-16_TED318684_01_Comprovante-TED-recebida.pdf | comprovante/442 | nome1 | null | Rota Sul Importadora Ltda – Matriz |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M15_2025-02-15_TED987401_02_Comprovante-TED-enviada.pdf | comprovante/458 | nome1 | null | Rota Sul Importadora Ltda – Filial Itajaí/SC |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M16_2025-02-16_TED318684_02_Comprovante-TED-enviada.pdf | comprovante/459 | nome1 | null | Rota Sul Importadora Ltda – Filial Itajaí/SC |
| Individuais_parte1_2025-02_a_2025-05__2025-03 | F06_2025-03-19_TED990541_01_Comprovante-TED-recebida.pdf | comprovante/478 | nome1 | null | Rota Sul Importadora Ltda – Matriz |

## G03 parte vazia no banco — documento_fiscal/destinatario

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-01 | G018_2026-01-12_DEB191283_01_Fatura-energia.pdf | documento_fiscal/6 | nome2 (destinatario) | null | Meia Ponte Pneus e Acessórios Ltda – ME |
| Goiania_PDFs_individuais__2026-01 | G020_2026-01-14_DEB662629_01_Fatura-telecom.pdf | documento_fiscal/7 | nome2 (destinatario) | null | Meia Ponte Pneus e Acessórios Ltda – ME |
| Goiania_PDFs_individuais__2026-02 | G019_2026-02-12_DEB703744_01_Fatura-energia.pdf | documento_fiscal/29 | nome2 (destinatario) | null | Meia Ponte Pneus e Acessórios Ltda – ME |
| Goiania_PDFs_individuais__2026-02 | G022_2026-02-13_DARE187550_03_NFe-entrada-importacao.pdf | documento_fiscal/30 | nome2 (destinatario) | null | Deccan Coast Rubber Industries Pvt Ltd (remetente/exportador) |
| Goiania_PDFs_individuais__2026-02 | G026_2026-02-18_DEB532310_01_Fatura-telecom.pdf | documento_fiscal/32 | nome2 (destinatario) | null | Meia Ponte Pneus e Acessórios Ltda – ME |

## G03 parte vazia no banco — documento_fiscal/emitente

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-01 | G018_2026-01-12_DEB191283_01_Fatura-energia.pdf | documento_fiscal/6 | nome1 (emitente) | null | Energia Centro-Oeste Distribuidora S.A. |
| Goiania_PDFs_individuais__2026-01 | G020_2026-01-14_DEB662629_01_Fatura-telecom.pdf | documento_fiscal/7 | nome1 (emitente) | null | Telecom Sul Comunicações S.A. |
| Goiania_PDFs_individuais__2026-02 | G019_2026-02-12_DEB703744_01_Fatura-energia.pdf | documento_fiscal/29 | nome1 (emitente) | null | Energia Centro-Oeste Distribuidora S.A. |
| Goiania_PDFs_individuais__2026-02 | G022_2026-02-13_DARE187550_03_NFe-entrada-importacao.pdf | documento_fiscal/30 | nome1 (emitente) | null | Meia Ponte Pneus e Acessórios Ltda – ME |
| Goiania_PDFs_individuais__2026-02 | G026_2026-02-18_DEB532310_01_Fatura-telecom.pdf | documento_fiscal/32 | nome1 (emitente) | null | Telecom Sul Comunicações S.A. |

## G03 parte vazia no banco — documento_fiscal/nome1

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F05_2025-02-15_DEB520688_01_Fatura-energia.pdf | documento_fiscal/246 | nome1 | null | Energia Sul Distribuidora S.A. |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M04_2025-02-04_DEB102133_01_Fatura-telecom.pdf | documento_fiscal/248 | nome1 | null | Telecom Sul Comunicações S.A. |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M28_2025-02-28_DEB297080_01_NFe-compra-001830.pdf | documento_fiscal/258 | nome1 | null | Papelaria e Suprimentos Praça Nova Ltda |
| Individuais_parte1_2025-02_a_2025-05__2025-03 | F04_2025-03-15_DEB578254_01_Fatura-energia.pdf | documento_fiscal/261 | nome1 | null | Energia Sul Distribuidora S.A. |
| Individuais_parte1_2025-02_a_2025-05__2025-04 | F05_2025-04-15_DEB171096_01_Fatura-energia.pdf | documento_fiscal/277 | nome1 | null | Energia Sul Distribuidora S.A. |

## G03 parte vazia no banco — documento_fiscal/nome2

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F05_2025-02-15_DEB520688_01_Fatura-energia.pdf | documento_fiscal/246 | nome2 | null | Rota Sul Importadora Ltda |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M04_2025-02-04_DEB102133_01_Fatura-telecom.pdf | documento_fiscal/248 | nome2 | null | Rota Sul Importadora Ltda |
| Individuais_parte1_2025-02_a_2025-05__2025-03 | F04_2025-03-15_DEB578254_01_Fatura-energia.pdf | documento_fiscal/261 | nome2 | null | Rota Sul Importadora Ltda |
| Individuais_parte1_2025-02_a_2025-05__2025-04 | F05_2025-04-15_DEB171096_01_Fatura-energia.pdf | documento_fiscal/277 | nome2 | null | Rota Sul Importadora Ltda |
| Individuais_parte1_2025-02_a_2025-05__2025-04 | M22_2025-04-17_DEB396190_01_Fatura-telecom.pdf | documento_fiscal/288 | nome2 | null | Rota Sul Importadora Ltda |

## G04 a própria empresa no lugar da outra parte — comprovante/contraparte

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-01 | G002_2026-01-05_TRF849130_01_Comprovante-PIX-recebido.pdf | comprovante/9 | nome1 (contraparte) | Meia Ponte Pneus e Acessórios Ltda – ME | Diego Antunes Pereira (fictício) |
| Goiania_PDFs_individuais__2026-01 | G003_2026-01-05_GNRE622404_02_Comprovante-pagto-tributo.pdf | comprovante/10 | nome1 (contraparte) | Meia Ponte Pneus e Acessórios Ltda – ME | Secretaria da Fazenda – ES (modelo didático) |
| Goiania_PDFs_individuais__2026-01 | G004_2026-01-05_GNRE994611_02_Comprovante-pagto-tributo.pdf | comprovante/11 | nome1 (contraparte) | Meia Ponte Pneus e Acessórios Ltda – ME | Secretaria da Fazenda – MG (modelo didático) |
| Goiania_PDFs_individuais__2026-01 | G006_2026-01-05_PIX999674_02_Comprovante-PIX-enviado.pdf | comprovante/13 | nome1 (contraparte) | Meia Ponte Pneus e Acessórios Ltda – ME | Tereza Cristina Alves Brandão (fictícia) |
| Goiania_PDFs_individuais__2026-01 | G007_2026-01-06_TRF287756_01_Comprovante-PIX-recebido.pdf | comprovante/14 | nome1 (contraparte) | Meia Ponte Pneus e Acessórios Ltda – ME | Cleiton Ramos de Souza (fictício) |

## G04 a própria empresa no lugar da outra parte — comprovante/nome1

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F08_2025-02-28_TAR028_01_Aviso-debito-tarifas.pdf | comprovante/443 | nome1 | Rota Sul Importadora Ltda | Banco Meridional S.A. (contraparte) |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M01_2025-02-01_DOC481640_02_Comprovante-credito-cartao.pdf | comprovante/444 | nome1 | Rota Sul Importadora Ltda | Meridional Pagamentos S.A. (contraparte) |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M19_2025-02-19_DAS271487_02_Comprovante-pagto-tributo.pdf | comprovante/462 | nome1 | Rota Sul Importadora Ltda | tributo federal – DAS (Rota Sul é o contribuinte/titular da conta) |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M20_2025-02-20_DOC406504_02_Comprovante-credito-cartao.pdf | comprovante/463 | nome1 | Rota Sul Importadora Ltda | Meridional Pagamentos S.A. (contraparte) |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M23_2025-02-23_DOC486594_02_Comprovante-credito-cartao.pdf | comprovante/466 | nome1 | Rota Sul Importadora Ltda | Meridional Pagamentos S.A. (contraparte) |

## G04 a própria empresa no lugar da outra parte — documento_fiscal/emitente

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-01 | G001_2026-01-02_PIX657942_01_NFe-compra-41237.pdf | documento_fiscal/4 | nome1 (emitente) | Meia Ponte Pneus e Acessórios Ltda – ME | Distribuidora de Capacetes Brasil Central Ltda |
| Goiania_PDFs_individuais__2026-01 | NF3181_2026-01-05_NF3181_01_NFe-3181.pdf | documento_fiscal/9 | nome1 (emitente) | Rota Sul Importadora Ltda | Meia Ponte Pneus e Acessórios Ltda – ME |
| Goiania_PDFs_individuais__2026-01 | NF3182_2026-01-05_NF3182_01_NFe-3182.pdf | documento_fiscal/10 | nome1 (emitente) | Rota Sul Importadora Ltda | Meia Ponte Pneus e Acessórios Ltda – ME |
| Goiania_PDFs_individuais__2026-01 | NF3183_2026-01-06_NF3183_01_NFe-3183.pdf | documento_fiscal/11 | nome1 (emitente) | Rota Sul Importadora Ltda | Meia Ponte Pneus e Acessórios Ltda – ME |
| Goiania_PDFs_individuais__2026-01 | NF3184_2026-01-08_NF3184_01_NFe-3184.pdf | documento_fiscal/12 | nome1 (emitente) | Rota Sul Importadora Ltda | Meia Ponte Pneus e Acessórios Ltda – ME |

## G04 a própria empresa no lugar da outra parte — recibo/beneficiario

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-01 | G021_2026-01-15_PIX241361_01_Recibo-autonomo.pdf | recibo/3 | nome1 (beneficiario) | Meia Ponte Pneus e Acessórios Ltda – ME | Wellington Pires da Cruz (fictício) |
| Goiania_PDFs_individuais__2026-02 | G027_2026-02-18_PIX797726_01_Recibo-autonomo.pdf | recibo/5 | nome1 (beneficiario) | Meia Ponte Pneus e Acessórios Ltda – ME | Wellington Pires da Cruz |
| Goiania_PDFs_individuais__2026-03 | G027_2026-03-16_PIX595746_01_Recibo-autonomo.pdf | recibo/7 | nome1 (beneficiario) | Meia Ponte Pneus e Acessórios Ltda – ME | Wellington Pires da Cruz |
| Goiania_PDFs_individuais__2026-04 | G023_2026-04-15_PIX748879_01_Recibo-autonomo.pdf | recibo/9 | nome1 (beneficiario) | Meia Ponte Pneus e Acessórios Ltda – ME | Wellington Pires da Cruz |
| Goiania_PDFs_individuais__2026-05 | G029_2026-05-15_PIX487216_01_Recibo-autonomo.pdf | recibo/11 | nome1 (beneficiario) | Meia Ponte Pneus e Acessórios Ltda – ME | Wellington Pires da Cruz (fictício) |

## G04 a própria empresa no lugar da outra parte — recibo/nome1

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F01_2025-02-02_BOL005_03_Recibo-aluguel.pdf | recibo/18 | nome1 | Rota Sul Importadora Ltda CNPJ 12.345.678/0002-77 | Administradora de Imóveis Cais do Porto Ltda (beneficiário) |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M03_2025-02-03_BOL005_03_Recibo-aluguel.pdf | recibo/19 | nome1 | Rota Sul Importadora Ltda | Administradora de Imóveis Praça Central Ltda (beneficiário) |
| Individuais_parte1_2025-02_a_2025-05__2025-03 | F01_2025-03-02_BOL005_03_Recibo-aluguel.pdf | recibo/22 | nome1 | Rota Sul Importadora Ltda CNPJ 12.345.678/0002-77 | Administradora de Imóveis Cais do Porto Ltda (beneficiário) |
| Individuais_parte1_2025-02_a_2025-05__2025-03 | M04_2025-03-03_BOL005_03_Recibo-aluguel.pdf | recibo/23 | nome1 | Rota Sul Importadora Ltda | Administradora de Imóveis Praça Central Ltda (beneficiário) |
| Individuais_parte1_2025-02_a_2025-05__2025-04 | F01_2025-04-02_BOL005_03_Recibo-aluguel.pdf | recibo/25 | nome1 | Rota Sul Importadora Ltda CNPJ 12.345.678/0002-77 | Administradora de Imóveis Cais do Porto Ltda (beneficiário) |

## G05 outra parte errada — cambio/exportador

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-01 | G016_2026-01-12_CAMB546217_01_Contrato-cambio.pdf | cambio/1 | nome1 (exportador) | Coromandel Trade Bank Ltd (fictitious) | Deccan Coast Rubber Industries Pvt Ltd |
| Goiania_PDFs_individuais__2026-03 | G030_2026-03-17_CAMB919423_01_Contrato-cambio.pdf | cambio/2 | nome1 (exportador) | Coromandel Trade Bank Ltd (fictitious) | Deccan Coast Rubber Industries Pvt Ltd |
| Goiania_PDFs_individuais__2026-05 | G032_2026-05-18_CAMB899769_01_Contrato-cambio.pdf | cambio/3 | nome1 (exportador) | Coromandel Trade Bank Ltd (fictitious) | Deccan Coast Rubber Industries Pvt Ltd |
| Goiania_PDFs_individuais__2026-07 | G033_2026-07-14_CAMB424161_01_Contrato-cambio.pdf | cambio/4 | nome1 (exportador) | Coromandel Trade Bank Ltd (fictitious) | Deccan Coast Rubber Industries Pvt Ltd |
| Individuais_parte1_2025-02_a_2025-05__2025-05 | Matriz/M20_2025-05-25_CAMB664412_01_Contrato-cambio.pdf | cambio/9 | nome1 (exportador) | Eastern Delta Bank Ltd (fictitious) | Dragon Pearl Rubber & Moto Parts Co., Ltd (gravou o banco no exterior em vez do exportador) |

## G05 outra parte errada — cambio/nome1

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M24_2025-02-24_CAMB377181_01_Contrato-cambio.pdf | cambio/5 | nome1 | Bank of Marina Bay Ltd (fictitious) | Lion Harbour Rubber & Moto Parts Pte Ltd (exportador; Bank of Marina Bay Ltd é o banco no exterior) |
| Individuais_parte1_2025-02_a_2025-05__2025-03 | M22_2025-03-21_CAMB201141_01_Contrato-cambio.pdf | cambio/6 | nome1 | Eastern Delta Bank Ltd (fictitious) | Dragon Pearl Rubber & Moto Parts Co., Ltd (exportador; Eastern Delta Bank Ltd é o banco no exterior) |
| Individuais_parte1_2025-02_a_2025-05__2025-04 | M17_2025-04-15_CAMB323545_01_Contrato-cambio.pdf | cambio/7 | nome1 | Eastern Delta Bank Ltd (fictitious) | Dragon Pearl Rubber & Moto Parts Co., Ltd (exportador; Eastern Delta Bank Ltd é o banco no exterior) |
| Individuais_parte1_2025-02_a_2025-05__2025-04 | M24_2025-04-18_CAMB512427_01_Contrato-cambio.pdf | cambio/8 | nome1 | Eastern Delta Bank Ltd (fictitious) | Dragon Pearl Rubber & Moto Parts Co., Ltd (exportador; Eastern Delta Bank Ltd é o banco no exterior) |
| Individuais_parte2_2025-06_a_2025-09__2025-06 | Matriz/M07_2025-06-07_CAMB794432_01_Contrato-cambio.pdf | cambio/10 | nome1 | Eastern Delta Bank Ltd (fictitious) | Dragon Pearl Rubber & Moto Parts Co., Ltd |

## G06 desconto comercial gravado como item positivo

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M02_2025-02-02_TRF928850_01_NFe-1259.pdf | documento_fiscal/247 | detalhe | itens=6 \| soma_itens=1813717 | 5 itens, soma R$ 17.396,90 (1739690); desconto R$ 740,27 (74027) somado como 6º item |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M06_2025-02-06_TRF128600_01_NFe-1260.pdf | documento_fiscal/249 | detalhe | itens=5 \| soma_itens=901234 | 4 itens, soma R$ 8.892,40 (889240); desconto R$ 119,94 (11994) somado como 5º item |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M07_2025-02-07_TRF286629_01_NFe-1262.pdf | documento_fiscal/250 | detalhe | itens=5 \| soma_itens=1244524 | 4 itens, soma R$ 11.995,60 (1199560); desconto R$ 449,64 (44964) somado como 5º item |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M08_2025-02-08_TRF533324_01_NFe-1263.pdf | documento_fiscal/251 | detalhe | itens=5 \| soma_itens=2192965 | 4 itens, soma R$ 21.421,70 (2142170); desconto R$ 507,95 (50795) somado como 5º item |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M09_2025-02-09_TRF629706_01_NFe-1261.pdf | documento_fiscal/252 | detalhe | itens=5 \| soma_itens=1835269 | 4 itens, soma R$ 17.638,30 (1763830); desconto R$ 714,39 (71439) somado como 5º item |

## G07 tributos informativos da fatura gravados como itens

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F05_2025-02-15_DEB520688_01_Fatura-energia.pdf | documento_fiscal/246 | detalhe | itens=6 \| soma_itens=68504 | 3 itens, soma R$ 566,41 (56641); somou os 3 tributos informativos (11863) como itens |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M04_2025-02-04_DEB102133_01_Fatura-telecom.pdf | documento_fiscal/248 | detalhe | itens=6 \| soma_itens=20271 | 3 itens, soma R$ 157,57 (15757); somou os 3 tributos informativos (4514) como itens |
| Individuais_parte1_2025-02_a_2025-05__2025-03 | F04_2025-03-15_DEB578254_01_Fatura-energia.pdf | documento_fiscal/261 | detalhe | itens=6 \| soma_itens=71016 | 3 itens, soma R$ 586,99 (58699); somou os 3 tributos informativos (12317) como itens |
| Individuais_parte1_2025-02_a_2025-05__2025-04 | F05_2025-04-15_DEB171096_01_Fatura-energia.pdf | documento_fiscal/277 | detalhe | itens=6 \| soma_itens=48840 | 3 itens, soma R$ 405,30 (40530); somou os 3 tributos informativos (8310) como itens |
| Individuais_parte1_2025-02_a_2025-05__2025-04 | M22_2025-04-17_DEB396190_01_Fatura-telecom.pdf | documento_fiscal/288 | detalhe | itens=6 \| soma_itens=109431 | 3 itens, soma R$ 850,61 (85061); somou os 3 tributos informativos (24370) como itens |

## G08 nome de pessoa com CNPJ, endereço ou (fictício)

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-01 | G016_2026-01-12_CAMB546217_02_Commercial-Invoice.pdf | comprovante/23 | nome1 (contraparte) | Deccan Coast Rubber Industries Pvt Ltd 14 Marina Road, Chennai 000000, India (fi | Deccan Coast Rubber Industries Pvt Ltd |
| Goiania_PDFs_individuais__2026-02 | G021_2026-02-13_DI423697_02_Comprovante-debito.pdf | comprovante/66 | nome1 (contraparte) | Receita Federal – Siscomex (modelo didático) | Receita Federal – Siscomex (contém "(modelo didático)") |
| Goiania_PDFs_individuais__2026-03 | G030_2026-03-17_CAMB919423_02_Commercial-Invoice.pdf | comprovante/120 | nome1 (contraparte) | Deccan Coast Rubber Industries Pvt Ltd 14 Marina Road, Chennai 000000, India (fi | Deccan Coast Rubber Industries Pvt Ltd |
| Goiania_PDFs_individuais__2026-04 | G039_2026-04-22_DI898380_02_Comprovante-debito.pdf | comprovante/185 | nome1 (contraparte) | Receita Federal – Siscomex (modelo didático) | Receita Federal – Siscomex (contém "(modelo didático)") |
| Goiania_PDFs_individuais__2026-05 | G032_2026-05-18_CAMB899769_02_Commercial-Invoice.pdf | comprovante/237 | nome1 (contraparte) | Deccan Coast Rubber Industries Pvt Ltd 14 Marina Road, Chennai 000000, India (fi | Deccan Coast Rubber Industries Pvt Ltd |

## G10 número do documento

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-01 | G020_2026-01-14_DEB662629_01_Fatura-telecom.pdf | documento_fiscal/7 | numero | Internet fibra 500 Mb + telefonia fixa | PLANO: Internet fibra 500 Mb + telefonia fixa (sem número de documento) |
| Goiania_PDFs_individuais__2026-02 | G019_2026-02-12_DEB703744_01_Fatura-energia.pdf | documento_fiscal/29 | numero | UC 0000003-3 (fictícia) | UC 0000003-3 (fictícia) — contém "(fictícia)" e é unidade consumidora, não número de fatura |
| Goiania_PDFs_individuais__2026-02 | G022_2026-02-13_DARE187550_03_NFe-entrada-importacao.pdf | documento_fiscal/30 | numero | 26/0001505- 3 | 26/0001505-3 (espaço indevido no número da DI) |
| Goiania_PDFs_individuais__2026-02 | G026_2026-02-18_DEB532310_01_Fatura-telecom.pdf | documento_fiscal/32 | numero | Internet fibra 500 Mb + telefonia fixa | descrição do plano gravada no campo numero (PDF sem número de fatura) |
| Goiania_PDFs_individuais__2026-03 | G026_2026-03-16_DEB832981_01_Fatura-telecom.pdf | documento_fiscal/57 | numero | Internet fibra 500 Mb + telefonia fixa | (sem número; texto é o campo PLANO) |

## G11 valor

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-01 | G005_2026-01-05_BOL637575_01_Boleto-aluguel.pdf | titulo/2 | valor_centavos | 0 | R$ 16.800,00 |
| Goiania_PDFs_individuais__2026-02 | G005_2026-02-05_BOL699384_01_Boleto-aluguel.pdf | titulo/3 | valor_centavos | 0 | R$ 16.800,00 (1680000) |
| Goiania_PDFs_individuais__2026-03 | G008_2026-03-05_BOL283090_01_Boleto-aluguel.pdf | titulo/4 | valor_centavos | 0 | R$ 16.800,00 (1680000) |
| Goiania_PDFs_individuais__2026-04 | G005_2026-04-06_BOL273028_01_Boleto-aluguel.pdf | titulo/5 | valor_centavos | 0 | R$ 16.800,00 (1680000) |
| Goiania_PDFs_individuais__2026-05 | G005_2026-05-05_BOL614344_01_Boleto-aluguel.pdf | titulo/6 | valor_centavos | 0 | R$ 16.800,00 (1680000) |

## G12 tributo

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-02 | G022_2026-02-13_DARE187550_03_NFe-entrada-importacao.pdf | documento_fiscal/30 | detalhe (tributos) | COFINS_IMP:2507328,II:3852727,IPI:4338369,PIS_IMP:527858 | faltam ICMS-importação R$ 83.515,64 (8351564), IOF R$ 1.001,82 (100182) e Siscomex+AFRMM R$ 9.198,32 |
| Goiania_PDFs_individuais__2026-04 | G040_2026-04-22_DARE307550_03_NFe-entrada-importacao.pdf | documento_fiscal/90 | detalhe (tributos) | COFINS_IMP:2339266,II:3587994,IPI:4071307,PIS_IMP:492477 | faltam ICMS-importação R$ 78.115,81 (7811581), IOF R$ 929,16 (92916) e Siscomex+AFRMM R$ 9.259,37 (9 |
| Goiania_PDFs_individuais__2026-06 | G044_2026-06-23_DARE876318_03_NFe-entrada-importacao.pdf | documento_fiscal/155 | detalhe (tributos) | COFINS_IMP:2104978,II:3232563,IPI:3649202,PIS_IMP:443153 | faltam ICMS-importação R$ 61.541,58 (6154158), IOF R$ 833,92 (83392) e Siscomex+AFRMM R$ 9.239,57 (9 |
| Goiania_PDFs_individuais__2026-08 | G033_2026-08-19_DARE412784_03_NFe-entrada-importacao.pdf | documento_fiscal/217 | detalhe (tributos) | COFINS_IMP:3528037,II:5393000,IPI:6207342,PIS_IMP:742745 | faltam ICMS-importação R$ 116.831,77 (11683177), IOF R$ 1.395,97 (139597) e Siscomex+AFRMM R$ 9.300, |
| Individuais_parte1_2025-02_a_2025-05__2025-02 | F05_2025-02-15_DEB520688_01_Fatura-energia.pdf | documento_fiscal/246 | detalhe (tributos) | ausente | ICMS R$ 91,46 (9146), PIS R$ 4,84 (484), COFINS R$ 22,33 (2233) |

## G13 data

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Individuais_parte1_2025-02_a_2025-05__2025-02 | M28_2025-02-28_DEB297080_01_NFe-compra-001830.pdf | documento_fiscal/258 | data | 2025-02-28 | 27/02/2025 (2025-02-27) |
| Individuais_parte3_2025-10_a_2026-01_1__2026-01 | M23_2026-01-25_DEB681881_01_NFe-compra-001838.pdf | documento_fiscal/424 | data | 2026-01-25 | 23/01/2026 (data de emissão; 25/01/2026 é a data de pagamento) |
| Individuais_parte4_2026-02_a_2026-05__2026-02 | M15_2026-02-16_DEB407871_01_NFe-compra-001861.pdf | documento_fiscal/438 | data | 2026-02-16 | 13/02/2026 (data de emissão; 16/02/2026 é a data de pagamento) |

## G14 inconsistência dentro do próprio PDF (não corrigir no banco)

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Individuais_parte2_2025-06_a_2025-09__2025-06 | Matriz/M01_2025-06-01_TRF946178_01_NFe-1293.pdf | documento_fiscal/312 | tributacao | - | CSOSN 102 (sem permissão de crédito) contradiz Dados Adicionais (Permite o aproveitamento do crédito |
| Individuais_parte2_2025-06_a_2025-09__2025-06 | Matriz/M03_2025-06-03_TRF615830_01_NFe-1295.pdf | documento_fiscal/313 | tributacao | - | CSOSN 102 (sem permissão de crédito) contradiz Dados Adicionais (Permite o aproveitamento do crédito |
| Individuais_parte2_2025-06_a_2025-09__2025-06 | Matriz/M04_2025-06-04_TRF478381_01_NFe-1294.pdf | documento_fiscal/314 | tributacao | - | CSOSN 102 (sem permissão de crédito) contradiz Dados Adicionais (Permite o aproveitamento do crédito |
| Individuais_parte2_2025-06_a_2025-09__2025-06 | Matriz/M08_2025-06-08_TRF408845_01_NFe-1296.pdf | documento_fiscal/316 | tributacao | - | CSOSN 102 (sem permissão de crédito) contradiz Dados Adicionais (Permite o aproveitamento do crédito |
| Individuais_parte2_2025-06_a_2025-09__2025-06 | Matriz/M12_2025-06-12_TRF884103_01_NFe-1297.pdf | documento_fiscal/318 | tributacao | - | CSOSN 102 (sem permissão de crédito) contradiz Dados Adicionais (Permite o aproveitamento do crédito |

## G90 falso positivo — contrato de crédito existe (erp.contrato_credito fora da exportação)

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| raiz | M25_2025-04-18_EMP2221_01_CCB.pdf | N/A | registro | NENHUM REGISTRO NO BANCO | Cédula de Crédito Bancário CCB-2025-2221 (16/04/2025, liberação 18/04/2025, principal R$ 325.000,00, |
| raiz | M25_2025-04-18_EMP2221_02_Cronograma-pagamentos.pdf | N/A | registro | NENHUM REGISTRO NO BANCO | Cronograma de pagamentos CCB-2025-2221 (60 parcelas, principal R$ 325.000,00, juros R$ 254.958,61, t |
| raiz | M25_2025-04-18_EMP2221_05_Posicao-contrato-parcelas-pagas.pdf | N/A | registro | NENHUM REGISTRO NO BANCO | Posição do contrato CCB-2025-2221 em 31/08/2026 (16 parcelas de juros liquidadas, total R$ 84.110,08 |

## G91 falso positivo — tributos da DI ficam em erp.di_adicao (fora da exportação)

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-02 | G021_2026-02-13_DI423697_01_Extrato-DI.pdf | di/1 | detalhe (tributos) | ausente | II R$ 38.527,27; IPI R$ 43.383,69; PIS-Imp R$ 5.278,58; COFINS-Imp R$ 25.073,28; Taxa Siscomex R$ 29 |
| Goiania_PDFs_individuais__2026-04 | G039_2026-04-22_DI898380_01_Extrato-DI.pdf | di/2 | detalhe (tributos) | ausente | II R$ 35.879,94; IPI R$ 40.713,07; PIS-Imp R$ 4.924,77; COFINS-Imp R$ 23.392,66; Taxa Siscomex R$ 29 |
| Goiania_PDFs_individuais__2026-06 | G043_2026-06-23_DI957961_01_Extrato-DI.pdf | di/3 | detalhe (tributos) | ausente | II R$ 32.325,63; IPI R$ 36.492,02; PIS-Imp R$ 4.431,53; COFINS-Imp R$ 21.049,78; Taxa Siscomex R$ 29 |
| Goiania_PDFs_individuais__2026-08 | G032_2026-08-19_DI557533_01_Extrato-DI.pdf | di/4 | detalhe (tributos) | ausente | II R$ 53.930,00; IPI R$ 62.073,42; PIS-Imp R$ 7.427,45; COFINS-Imp R$ 35.280,37; Taxa Siscomex R$ 29 |

## G92 falso positivo — apuração liga à empresa (empresa_id), não ao estabelecimento

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-01 | G024_2026-01-20_DAS415080_01_PGDAS-D.pdf | apuracao/1 | estabelecimento / cnpj_estabelecimento | null / null | Meia Ponte Pneus e Acessórios Ltda – ME / 41.234.567/0001-01 |
| Goiania_PDFs_individuais__2026-02 | G030_2026-02-20_DAS864351_01_PGDAS-D.pdf | apuracao/2 | estabelecimento / cnpj_estabelecimento | null / null | Meia Ponte Pneus e Acessórios Ltda – ME / 41.234.567/0001-01 |
| Goiania_PDFs_individuais__2026-03 | G039_2026-03-20_DAS246447_01_PGDAS-D.pdf | apuracao/3 | estabelecimento / cnpj_estabelecimento | null / null | est:meia_ponte:matriz / 41.234.567/0001-01 (Meia Ponte Pneus e Acessórios Ltda – ME) |
| Goiania_PDFs_individuais__2026-04 | G032_2026-04-20_DAS620026_01_PGDAS-D.pdf | apuracao/4 | estabelecimento / cnpj_estabelecimento | null / null | est:meia_ponte:matriz / 41.234.567/0001-01 (Meia Ponte Pneus e Acessórios Ltda – ME) |
| Goiania_PDFs_individuais__2026-05 | G035_2026-05-20_DAS414746_01_PGDAS-D.pdf | apuracao/5 | estabelecimento / cnpj_estabelecimento | null / null | Meia Ponte Pneus e Acessórios Ltda – ME (41.234.567/0001-01) |

## G93 falso positivo — erp.di não tem exportador (fica na NF-e de entrada e no câmbio)

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-02 | G021_2026-02-13_DI423697_01_Extrato-DI.pdf | di/1 | nome1 (exportador) | null | Deccan Coast Rubber Industries Pvt Ltd |
| Goiania_PDFs_individuais__2026-04 | G039_2026-04-22_DI898380_01_Extrato-DI.pdf | di/2 | nome1 (exportador) | null | Deccan Coast Rubber Industries Pvt Ltd |
| Goiania_PDFs_individuais__2026-06 | G043_2026-06-23_DI957961_01_Extrato-DI.pdf | di/3 | nome1 (exportador) | null | Deccan Coast Rubber Industries Pvt Ltd |
| Goiania_PDFs_individuais__2026-08 | G032_2026-08-19_DI557533_01_Extrato-DI.pdf | di/4 | nome1 (exportador) | null | Deccan Coast Rubber Industries Pvt Ltd |

## G99 outro

| Lote | PDF | tabela/id | campo | banco | PDF |
|---|---|---|---|---|---|
| Goiania_PDFs_individuais__2026-01 | G016_2026-01-12_CAMB546217_02_Commercial-Invoice.pdf | comprovante/23 | valor_centavos | 4889390 | USD 48,893.90 (moeda estrangeira sem indicação de moeda; não é BRL) |
| Goiania_PDFs_individuais__2026-02 | G021_2026-02-13_DI423697_01_Extrato-DI.pdf | di/1 | detalhe (taxa) | taxa=USD · 5.3980 (taxa da data do registro – didática) | 5.3980 (texto descritivo misturado à taxa) |
| Goiania_PDFs_individuais__2026-03 | G030_2026-03-17_CAMB919423_02_Commercial-Invoice.pdf | comprovante/120 | valor_centavos | 4530607 | USD 45,306.07 (moeda USD sem indicação de moeda no registro) |
| Goiania_PDFs_individuais__2026-04 | G039_2026-04-22_DI898380_01_Extrato-DI.pdf | di/2 | detalhe (taxa) | taxa=USD · 5.4350 (taxa da data do registro – didática) | 5.4350 (texto descritivo misturado à taxa) |
| Goiania_PDFs_individuais__2026-06 | G043_2026-06-23_DI957961_01_Extrato-DI.pdf | di/3 | detalhe (taxa) | taxa=USD · 5.4230 (taxa da data do registro – didática) | 5.4230 (texto descritivo misturado à taxa) |
