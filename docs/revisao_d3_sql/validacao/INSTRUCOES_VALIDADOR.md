# Instruções para o validador (somente leitura e relatório)

## Objetivo

Compare cada PDF do acervo D4 com os registros que o banco gravou a partir dele. Encontre e relate as divergências. Não corrija nada.

## Regras

1. Do not change the database. You have no database access. Use only the CSV export.
2. Do not change any file, except your report file.
3. Write only to the report file that the task names.
4. Do not invent values. Every finding must quote the value in the PDF and the value in the bank row.
5. When the PDF and the bank agree, write nothing for that field.
6. Money in the bank is in centavos. R$ 1.234,56 in the PDF is 123456 in the bank.
7. Dates in the bank are AAAA-MM-DD. Dates in the PDF are DD/MM/AAAA.
8. The documents are didactic and fictitious. A CNPJ with an invalid check digit is normal. Do not report it.

## Procedure

1. Run: `python docs/revisao_d3_sql/validacao/preparar_lote.py <PASTA> <INICIO> 25`. Start with INICIO = 0.
2. Read the output. For each PDF, compare the PDF text with each "BANCO:" line.
3. Check these fields:
   - estabelecimento / cnpj_estabelecimento: the company that owns the document. Use the CNPJ, the name and the city printed in the PDF. Prefix G = Meia Ponte (Goiânia); M = Rota Sul matriz (Joinville); F = Rota Sul filial (Itajaí).
   - papel1/nome1 and papel2/nome2: the parties. Emitente is who issues the document. Destinatário is who receives it. Contraparte is the OTHER party, not the owner of the account. Beneficiário is who receives the money.
   - tipo, numero, data, competencia.
   - valor_centavos and valor2_centavos.
   - detalhe: item count, sum of items, taxes (IPI, ICMS_ST, ICMS and others), fees, rates.
4. Also report:
   - a PDF with "NENHUM REGISTRO NO BANCO" (the import skipped it), if the PDF is a document that should create a record;
   - a party name with a CNPJ, an address or "(fictício)" inside the name;
   - an inconsistency inside the PDF itself (for example, the sum of items is different from the total). Mark it as "documento".
5. Append the findings of the 25 PDFs to the report file. Then run the script again with INICIO = the value of PROXIMO_INICIO.
6. Stop when PROXIMO_INICIO = FIM. Then append the line `## FIM` to the report.

## Report format

Start the report with `# Validação — <PASTA>`. Write one table row per finding:

| PDF (nome do arquivo) | tabela/id | campo | valor no banco | valor no PDF | tipo | gravidade |
|---|---|---|---|---|---|---|

- tipo: `empresa_errada`, `parte_errada`, `valor`, `data`, `numero`, `tributo`, `nao_importado`, `nome_sujo`, `documento`, `outro`.
- gravidade: `alta` (wrong company, wrong value, wrong tax, missing record); `media` (wrong party, wrong date); `baixa` (name format, other).

After every 25 PDFs, append the line `<!-- progresso: INICIO=<n> -->`. If you restart, continue after the last progress line.
