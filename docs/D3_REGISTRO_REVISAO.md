# Dossiê 3 — Registro de revisão

Diário das correções, melhorias e decisões da revisão do D3, estação por estação.
Cada linha diz o que mudou, por quê e qual SQL aplicou a mudança (`docs/revisao_d3_sql/`).

## Como ler

- **Fictício**: dado que o caso não informa e que o grupo criou. Todo dado fictício também vira premissa no banco (Doc 09).
- **Pendente**: fica aberto de propósito. É um risco ou uma informação a pedir ao cliente.
- **Homologado**: conferido e aprovado pela RT (Nathalia Peres Araujo, CRC-DF 004.821/O-2).

## Linha do tempo

| Data | Etapa | O que foi feito | SQL / commit |
|---|---|---|---|
| 05/12/2026 | Deploy #1 | Migração 011 (tabelas fiscais do D3) e F8 (auditoria da NFS-e da Horizonte) | `011_d3_setor_fiscal.sql`, `01_f8_nfse_horizonte.sql`; merge `659c181` |
| 05/12/2026 | Deploys #2–#7 | Estações F1–F7, Docs 00–10, planilha, régua P1–P10 | `02` a `07`; merge `f4de736` |
| 05/12/2026 | Revisão F1 | Ficha fiscal da matriz e da filial fechada (ver abaixo) | `08_revisao_f1.sql` |
| 05/12/2026 | Revisão F1 | Item de CNAEs fechado pela 3ª Alteração Contratual (fictícia) | `09_revisao_f1_cnaes.sql` |

## Dados fictícios criados

| Dado | Matriz (Goiânia-GO) | Filial (Itajaí-SC) | Regra de formato |
|---|---|---|---|
| Inscrição estadual | 10.987.654-7 | 255.123.485 | 9 dígitos, dígito verificador módulo 11 (GO começa com 10, 11 ou 20–29) |
| Inscrição municipal | CAE 2.468.135-0 | 87.654 | Formato livre de cada prefeitura |
| Credenciamento NF-e | Credenciada na SEFAZ-GO | Credenciada na SEFAZ-SC | — |
| Certificado digital | e-CNPJ A1, válido até 30/09/2027 | (o mesmo, CNPJ raiz) | A1 vale 1 ano |
| Radar (Siscomex) | Limitada (até US$ 150 mil por semestre) | Não se aplica (habilitação é do CNPJ raiz) | IN RFB 1.984/2020 |

| 3ª Alteração Contratual | Arquivada na JUCEG em 16/10/2026; exclui 4541-2/01, 4541-2/03 e 4511-1/02 (matriz fica com 15 CNAEs) | Filial fica com 14 CNAEs | Cumpre a R-01 do D2 (prazo 20/10/2026) |

Premissas no banco: **PR-D3-01** (`cons:d3:f1:q09`, cadastro) e **PR-D3-02** (`cons:d3:f1:q10`, 3ª Alteração).

## Estações

### F1 — Parametrização fiscal (`08_revisao_f1.sql`)

- **Confirmado (vem do D2, já homologado):** Simples Nacional, porte EPP desde 01/01/2026, CRT 1, CNAE principal 4530-7/02.
- **CRT 1 conferido:** a receita de 12 meses (R$ 2.878.147,98) está abaixo do sublimite de R$ 3,6 milhões (LC 123/2006, arts. 13-A e 19).
- **Criado (fictício):** IE, IM, NF-e, certificado e Radar (tabela acima).
- **Controle de alteração:** responsável Grupo G07; aprovadora a RT. Vigência desde 01/01/2026.
- **CNAEs × Simples (resolvido com o `09`):** o D2 achou CNAEs de motocicletas e automóveis sob "importação", o que a LC 123/2006 (art. 17, VIII) proíbe no Simples, e recomendou excluí-los na 3ª Alteração até 20/10/2026 (R-01). No D3 assumimos que a alteração foi feita em 16/10/2026 (PR-D3-02). Para jan–out/2026 o risco é baixo: a proibição vale para quem *exerce* a importação de motos, e as 4 DIs do caso só trazem pneus e câmaras. O D2 não foi alterado (está congelado).
- **Status:** matriz e filial homologadas, sem itens pendentes.

### F2 — Obrigações

_A revisar._

### F3 — Produto e chamado do TI

_A revisar._

### F4 — NF-e de importação

_A revisar._

### F5 — Importação

_A revisar._

### F6 — Vendas e Simples

_A revisar._

### F7 — Fechamento

_A revisar._

### F8 — Auditoria da NFS-e

_A revisar (dados carregados no deploy #1)._

### Régua P1–P10 e sustentação

_A avaliar._
