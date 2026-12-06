# Validação — .

| PDF (nome do arquivo) | tabela/id | campo | valor no banco | valor no PDF | tipo | gravidade |
|---|---|---|---|---|---|---|
| F01_2025-01-02_BOL005_01_Boleto-aluguel.pdf | titulo/1 | cnpj_estabelecimento | 12.345.678/0002-71 | 12.345.678/0002-77 | outro | baixa |
| F01_2025-01-02_BOL005_01_Boleto-aluguel.pdf | titulo/1 | nome1 (beneficiario) | Administradora de Imóveis Cais do Porto Ltda CNPJ 31.112.233/0001-01 | Administradora de Imóveis Cais do Porto Ltda (CNPJ embutido no nome) | nome_sujo | baixa |
| F01_2025-01-02_BOL005_02_Comprovante-pagto-boleto.pdf | comprovante/1 | nome1 (contraparte) | Administradora de Imóveis Cais do Porto Ltda CNPJ 31.112.233/0001-01 | Administradora de Imóveis Cais do Porto Ltda (CNPJ embutido no nome) | nome_sujo | baixa |
| F01_2025-01-02_BOL005_03_Recibo-aluguel.pdf | recibo/1 | cnpj_estabelecimento | 12.345.678/0002-71 | 12.345.678/0002-77 | outro | baixa |
| F01_2025-01-02_BOL005_03_Recibo-aluguel.pdf | recibo/1 | numero | BOL005 | 2025/0001 (BOL005 é a ref. do boleto) | numero | baixa |
| F01_2025-01-02_BOL005_03_Recibo-aluguel.pdf | recibo/1 | nome1 (beneficiario) | Rota Sul Importadora Ltda CNPJ 12.345.678/0002-77 | Administradora de Imóveis Cais do Porto Ltda (Rota Sul é o pagador) | parte_errada | media |
| F01_2025-01-02_BOL005_03_Recibo-aluguel.pdf | recibo/1 | nome1 (beneficiario) | Rota Sul Importadora Ltda CNPJ 12.345.678/0002-77 | CNPJ embutido no nome da parte | nome_sujo | baixa |
| F02_2025-01-15_DEB902764_01_Fatura-energia.pdf | documento_fiscal/1 | cnpj_estabelecimento | 12.345.678/0002-71 | 12.345.678/0002-77 | outro | baixa |
| F02_2025-01-15_DEB902764_01_Fatura-energia.pdf | documento_fiscal/1 | nome1 (emitente) | null | Energia Sul Distribuidora S.A. | parte_errada | media |
| F02_2025-01-15_DEB902764_01_Fatura-energia.pdf | documento_fiscal/1 | nome2 (destinatario) | null | Rota Sul Importadora Ltda | parte_errada | media |
| F02_2025-01-15_DEB902764_01_Fatura-energia.pdf | documento_fiscal/1 | detalhe | itens=6 \| soma_itens=62842 | 3 itens, soma R$ 520,02 (52002); tributos informativos ICMS 83,58 + PIS 4,42 + COFINS 20,40 = 108,40 somados como itens | valor | alta |
| F03_2025-01-19_PGT202655_01_NFSe-2025-001874.pdf | documento_fiscal/2 | cnpj_estabelecimento | 12.345.678/0002-71 | 12.345.678/0002-77 | outro | baixa |
| F04_2025-01-22_TED311387_01_Comprovante-TED-recebida.pdf | comprovante/4 | nome1 (contraparte) | null | Rota Sul Importadora Ltda – Matriz | parte_errada | media |
| F05_2025-01-24_FRT294643_01_CTe-0004203.pdf | documento_fiscal/3 | cnpj_estabelecimento | 12.345.678/0002-71 | 12.345.678/0002-77 | outro | baixa |
| F06_2025-01-24_TED541270_01_Comprovante-TED-recebida.pdf | comprovante/6 | nome1 (contraparte) | null | Rota Sul Importadora Ltda – Matriz | parte_errada | media |
| F07_2025-01-28_TAR028_01_Aviso-debito-tarifas.pdf | comprovante/7 | nome1 (contraparte) | Rota Sul Importadora Ltda | Banco Meridional S.A. (Rota Sul é o titular da conta) | parte_errada | media |
<!-- progresso: INICIO=25 -->
| M01_2025-01-04_TRF106997_01_NFe-1243.pdf | documento_fiscal/539 | detalhe | itens=6 \| soma_itens=1012988 | 5 itens, subtotal R$ 9.886,30 (988630) menos desconto comercial R$ 243,58 = R$ 9.642,72 (desconto somado como 6º item positivo) | valor | alta |
| M02_2025-01-05_BOL005_01_Boleto-aluguel.pdf | titulo/57 | nome1 (beneficiario) | Administradora de Imóveis Praça Central Ltda CNPJ 30.445.566/0001-99 | Administradora de Imóveis Praça Central Ltda (CNPJ embutido no nome) | nome_sujo | baixa |
| M02_2025-01-05_BOL005_02_Comprovante-pagto-boleto.pdf | comprovante/1082 | nome1 (contraparte) | Administradora de Imóveis Praça Central Ltda CNPJ 30.445.566/0001-99 | Administradora de Imóveis Praça Central Ltda (CNPJ embutido no nome) | nome_sujo | baixa |
| M02_2025-01-05_BOL005_03_Recibo-aluguel.pdf | recibo/81 | numero | BOL005 | 2025/0001 (BOL005 é a ref. do boleto) | numero | baixa |
| M02_2025-01-05_BOL005_03_Recibo-aluguel.pdf | recibo/81 | nome1 (beneficiario) | Rota Sul Importadora Ltda | Administradora de Imóveis Praça Central Ltda (Rota Sul é o pagador) | parte_errada | media |
| M03_2025-01-06_DOC623475_01_Comprovante-deposito-especie.pdf | comprovante/1083 | nome1 (contraparte) | Rota Sul Importadora Ltda | titular da própria conta (depósito em espécie no Banco Meridional S.A.) | parte_errada | media |
| M04_2025-01-08_CAMB151714_01_Contrato-cambio.pdf | cambio/33 | nome1 (exportador) | Bank of Marina Bay Ltd (fictitious) | Lion Harbour Rubber & Moto Parts Pte Ltd (Bank of Marina Bay Ltd é o banco no exterior) | parte_errada | media |
| M04_2025-01-08_CAMB151714_01_Contrato-cambio.pdf | cambio/33 | nome1 (exportador) | Bank of Marina Bay Ltd (fictitious) | "(fictitious)" embutido no nome da parte | nome_sujo | baixa |
| M04_2025-01-08_CAMB151714_02_Commercial-Invoice.pdf | comprovante/1084 | numero | CAMB151714 | LH-24-1187 (CAMB151714 é a Bank Reference) | numero | baixa |
| M04_2025-01-08_CAMB151714_02_Commercial-Invoice.pdf | comprovante/1084 | valor_centavos | 1640000 | USD 16,400.00 (valor em USD gravado sem moeda no campo em centavos de R$) | valor | alta |
| M04_2025-01-08_CAMB151714_02_Commercial-Invoice.pdf | comprovante/1084 | nome1 (contraparte) | Lion Harbour Rubber & Moto Parts Pte Ltd 88 Marina Boulevard, #00-00 (fictitious address), Singapore 000000 | Lion Harbour Rubber & Moto Parts Pte Ltd (endereço e "(fictitious address)" embutidos no nome) | nome_sujo | baixa |
| M05_2025-01-10_DOC340242_01_Comprovante-deposito-especie.pdf | comprovante/1085 | nome1 (contraparte) | Rota Sul Importadora Ltda | titular da própria conta (depósito em espécie no Banco Meridional S.A.) | parte_errada | media |
| M06_2025-01-11_PGT937893_01_NFSe-2025-000342.pdf | documento_fiscal/540 | valor_centavos | 0 | R$ 3.157,13 (315713) | valor | alta |
| M06_2025-01-11_PGT937893_01_NFSe-2025-000342.pdf | documento_fiscal/540 | detalhe | itens=0 | 2 itens (R$ 2.150,00 + R$ 1.007,13 = R$ 3.157,13 / 315713) | valor | alta |
| M07_2025-01-12_DOC415963_01_Comprovante-deposito-especie.pdf | comprovante/1087 | nome1 (contraparte) | Rota Sul Importadora Ltda | titular da própria conta (depósito em espécie no Banco Meridional S.A.) | parte_errada | media |
<!-- progresso: INICIO=50 -->
| M08_2025-01-13_DARE566735_02_Comprovante-pagto-tributo.pdf | comprovante/1088 | nome1 (contraparte) | Rota Sul Importadora Ltda | Secretaria da Fazenda Estadual (Rota Sul é a contribuinte/titular da conta) | parte_errada | media |
| M09_2025-01-13_TRF853891_01_NFe-1254.pdf | documento_fiscal/541 | detalhe | itens=6 \| soma_itens=1298783 | 5 itens, subtotal R$ 12.499,60 (1249960) menos desconto comercial R$ 488,23 = R$ 12.011,37 (desconto somado como 6º item positivo) | valor | alta |
| M10_2025-01-13_TRF977731_01_NFe-1251.pdf | documento_fiscal/542 | detalhe | itens=6 \| soma_itens=1939406 | 5 itens, subtotal R$ 18.889,10 (1888910) menos desconto comercial R$ 504,96 = R$ 18.384,14 (desconto somado como 6º item positivo) | valor | alta |
| M11_2025-01-13_DOC717200_01_Comprovante-deposito-especie.pdf | comprovante/1091 | nome1 (contraparte) | Rota Sul Importadora Ltda | titular da própria conta (depósito em espécie no Banco Meridional S.A.) | parte_errada | media |
| M12_2025-01-13_TRF124663_01_NFe-1250.pdf | documento_fiscal/543 | detalhe | itens=7 \| soma_itens=1084583 | 6 itens, subtotal R$ 10.716,60 (1071660) menos desconto comercial R$ 129,23 = R$ 10.587,37 (desconto somado como 7º item positivo) | valor | alta |
| M13_2025-01-13_TRF128175_01_NFe-1252.pdf | documento_fiscal/544 | detalhe | itens=5 \| soma_itens=1607212 | 4 itens, subtotal R$ 15.657,80 (1565780) menos desconto comercial R$ 414,32 = R$ 15.243,48 (desconto somado como 5º item positivo) | valor | alta |
| M17_2025-01-16_DEB752056_01_Fatura-energia.pdf | documento_fiscal/546 | nome1 (emitente) | null | Energia Sul Distribuidora S.A. | parte_errada | media |
| M17_2025-01-16_DEB752056_01_Fatura-energia.pdf | documento_fiscal/546 | nome2 (destinatario) | null | Rota Sul Importadora Ltda | parte_errada | media |
| M17_2025-01-16_DEB752056_01_Fatura-energia.pdf | documento_fiscal/546 | detalhe | itens=6 \| soma_itens=119766 | 3 itens, soma R$ 988,74 (98874); tributos informativos ICMS 161,07 + PIS 8,53 + COFINS 39,32 = 208,92 somados como itens | valor | alta |
| M18_2025-01-18_TRF274664_01_NFe-1255.pdf | documento_fiscal/547 | detalhe | itens=6 \| soma_itens=1353054 | 5 itens, subtotal R$ 13.172,60 (1317260) menos desconto comercial R$ 357,94 = R$ 12.814,66 (desconto somado como 6º item positivo) | valor | alta |
| M19_2025-01-18_DOC236177_02_Comprovante-credito-cartao.pdf | comprovante/1099 | nome1 (contraparte) | Rota Sul Importadora Ltda | Meridional Pagamentos S.A. (Rota Sul é a favorecida/titular da conta) | parte_errada | media |
| M20_2025-01-19_DOC458578_02_Comprovante-credito-cartao.pdf | comprovante/1100 | nome1 (contraparte) | Rota Sul Importadora Ltda | Meridional Pagamentos S.A. (Rota Sul é a favorecida/titular da conta) | parte_errada | media |
<!-- progresso: INICIO=75 -->
| M21_2025-01-20_DAS110663_02_Comprovante-pagto-tributo.pdf | comprovante/1101 | nome1 (contraparte) | Rota Sul Importadora Ltda | tributo federal DAS (Rota Sul é a contribuinte/titular da conta) | parte_errada | media |
| M22_2025-01-22_TED311387_01_Memorando-transferencia.pdf | memorando/24 | numero | TED311387 | 2025/001 (TED311387 é a ref. do extrato) | numero | baixa |
| M22_2025-01-22_TED311387_02_Comprovante-TED-enviada.pdf | comprovante/1102 | nome1 (contraparte) | null | Rota Sul Importadora Ltda – Filial Itajaí/SC | parte_errada | media |
| M23_2025-01-24_TRF880696_01_NFe-1256.pdf | documento_fiscal/548 | detalhe | itens=7 \| soma_itens=1588514 | 6 itens, subtotal R$ 15.466,10 (1546610) menos desconto comercial R$ 419,04 = R$ 15.047,06 (desconto somado como 7º item positivo) | valor | alta |
| M24_2025-01-24_TED541270_01_Memorando-transferencia.pdf | memorando/25 | numero | TED541270 | 2025/002 (TED541270 é a ref. do extrato) | numero | baixa |
| M24_2025-01-24_TED541270_02_Comprovante-TED-enviada.pdf | comprovante/1104 | nome1 (contraparte) | null | Rota Sul Importadora Ltda – Filial Itajaí/SC | parte_errada | media |
| M25_2025-01-25_TRF195728_01_NFe-1257.pdf | documento_fiscal/549 | detalhe | itens=7 \| soma_itens=2055302 | 6 itens, subtotal R$ 19.834,90 (1983490) menos desconto comercial R$ 718,12 = R$ 19.116,78 (desconto somado como 7º item positivo) | valor | alta |
| M25_2025-04-18_EMP2221_01_CCB.pdf | N/A | registro | NENHUM REGISTRO NO BANCO | Cédula de Crédito Bancário CCB-2025-2221 (16/04/2025, liberação 18/04/2025, principal R$ 325.000,00, Doc/Ref EMP2221) | nao_importado | alta |
| M25_2025-04-18_EMP2221_02_Cronograma-pagamentos.pdf | N/A | registro | NENHUM REGISTRO NO BANCO | Cronograma de pagamentos CCB-2025-2221 (60 parcelas, principal R$ 325.000,00, juros R$ 254.958,61, total R$ 579.958,61) | nao_importado | alta |
| M25_2025-04-18_EMP2221_03_Comprovante-liberacao-credito.pdf | comprovante/1106 | nome1 (contraparte) | Rota Sul Importadora Ltda | Banco Meridional S.A. / Helena Duarte Lima (Rota Sul é a titular da conta creditada) | parte_errada | media |
| M25_2025-04-18_EMP2221_05_Posicao-contrato-parcelas-pagas.pdf | N/A | registro | NENHUM REGISTRO NO BANCO | Posição do contrato CCB-2025-2221 em 31/08/2026 (16 parcelas de juros liquidadas, total R$ 84.110,08) | nao_importado | alta |
| M26_2025-01-25_TRF532138_01_NFe-1258.pdf | documento_fiscal/550 | detalhe | itens=7 \| soma_itens=1155880 | 6 itens, subtotal R$ 11.131,30 (1113130) menos desconto comercial R$ 427,50 = R$ 10.703,80 (desconto somado como 7º item positivo) | valor | alta |
| M27_2025-01-25_DOC940852_01_Comprovante-deposito-especie.pdf | comprovante/1109 | nome1 (contraparte) | Rota Sul Importadora Ltda | titular da própria conta (depósito em espécie no Banco Meridional S.A.) | parte_errada | media |
| M28_2025-01-27_DOC142206_02_Comprovante-credito-cartao.pdf | comprovante/1110 | nome1 (contraparte) | Rota Sul Importadora Ltda | Meridional Pagamentos S.A. (Rota Sul é a favorecida/titular da conta) | parte_errada | media |
| M29_2025-01-28_TAR028_01_Aviso-debito-tarifas.pdf | comprovante/1111 | nome1 (contraparte) | Rota Sul Importadora Ltda | Banco Meridional S.A. (Rota Sul é a titular da conta) | parte_errada | media |
<!-- progresso: INICIO=97 -->

## FIM
