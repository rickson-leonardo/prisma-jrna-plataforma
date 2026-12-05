# Plano de Implantação — Fase 1: Esqueleto D3 & Migração Única `011_d3_setor_fiscal.sql`

- **Estação / Etapa:** Fase 1 — Esqueleto do contexto `D3 · Fiscal`, migração única `011_d3_setor_fiscal.sql` e emissor D3 base
- **Referências:** `PLANO_D3_FISCAL.md` §§4–5, `00_REVISAO_CLAUDE.md` (Ajustes Transversais A1, A2, A6)
- **Deploy:** **Deploy #1** (em conjunto com [F8_auditoria_nfse.md](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/docs/planos_d3/F8_auditoria_nfse.md))
- **Modo:** `ponytail: full` (YAGNI, mínimo viável que funciona, zero abstrações desnecessárias, tetos explícitos)

---

## Goal Description

Consolidar em **uma única migração idempotente (`011_d3_setor_fiscal.sql`)** todas as alterações de schema do D3 (A2), isolar o D3 sem tocar em **uma linha do D2** (A1) e entregar o esqueleto web do contexto **D3 · Fiscal** (`DOSSIES_VALIDOS = ("D1", "D2", "D3")`, menu D3 exclusivo em `base.html`, `emissor_dossie3.py` + `d3_doc.html` com índice `d3_00_indice`).

Assim, a usuária executa **apenas uma** migração no PostgreSQL/Supabase na Fase 1, e todas as entregas seguintes (F8 → F3+F1 → F5 → F6 → F2+F4 → F7 → Sustentação/Emissão) contêm exclusivamente código Python/HTML e SQL de dados revisado.

---

## Decisões Ponytail (YAGNI & Tetos)

| Decisão | O que é reaproveitado / não criado | Marcação `ponytail:` (teto e caminho de upgrade) |
|---|---|---|
| Isolamento D2 × D3 sem alterar código do D2 | Parâmetros fiscais em `erp.parametro_legal` usam `empresa_id = NULL` (invisíveis ao D2 que filtra `WHERE empresa_id = %s` e à query `dp_parametros` que exige `empresa_id IS NOT NULL`). Auditoria da NFS-e em `erp.auditoria_folha` usa `empresa_id = 4` (Horizonte), invisível ao D2 que lê `empresa_id = 1`. | `ponytail: isolamento apoiado em empresa_id = NULL (parametro_legal) e empresa_id = 4 (auditoria_folha); se outra empresa fiscal precisar de parâmetro próprio isolado do D2, adicionar coluna dossie em parametro_legal.` |
| Blocos existentes da `vw_pendencias_quarentena` intocados | Não modifica nenhuma linha dos blocos `D1`/`D2` da view; apenas anexa blocos `UNION ALL` novos para `dossie = 'D3'`. | `ponytail: view mantém contratos de saída idênticos (modulo, chave, titulo, origem_registro, status_validacao, apontamento_auditoria, dossie, empresa_id).` |
| Menu D3 sem estações do D2 | Como `D3` aponta para `empresa_id = 1` (Rota Sul), o menu de `base.html` quando `dossie == 'D3'` **omite** `cadastro`, `instrumentos`, `legalizacao`, `onboarding`, `dp` e `folha`, impedindo reabrir registros homologados do D2. | `ponytail: estações societárias/DP/folha ficam acessíveis somente no contexto D2; o D3 expõe apenas Painel (0), F1–F8, Sustentação (5) e Emissão (6).` |
| Migração única `011` na Fase 1 | Evita múltiplas migrações (`011`..`018`) e alterações incrementais em `CHECK`s/views a cada estação. | `ponytail: schema completo do D3 criado na Fase 1; eventual decisão aberta da §6 que exija coluna extra só será acrescentada se aprovada antes da execução.` |

---

## User Review Required

> [!CAUTION]
> **Zero alterações no código do D2 (`repo_d2.py`, `emissor_dossie2.py`, `motor_folha.py`):** O D2 está homologado e emitido. Todo o isolamento D2 × D3 é garantido pelos dados (`empresa_id = NULL` em `erp.parametro_legal`, `empresa_id = 4` em `erp.auditoria_folha`, tabela própria `erp.estabelecimento_fiscal` para F1 e remoção das telas do D2 no menu D3).

> [!IMPORTANT]
> **Colisão corrigida em `erp.consulta_normativa` e `erp.empresa_decisao_preliminar`:** Hoje `erp.consulta_normativa` possui `UNIQUE (empresa_id, numero_questao)` sem `dossie` (idem `erp.empresa_decisao_preliminar` com `UNIQUE (empresa_id, ordem)`). Como D2 e D3 compartilham `empresa_id = 1`, a migração `011` **deve** trocar essas unicidades para incluir `dossie`, evitando colisão ao gravar premissas do D3.

> [!NOTE]
> **Ordem de publicação incremental (`00_REVISAO_CLAUDE.md` A6):**
> 1. Fase 1 + F8 (primeiro deploy com Doc 08 completo)
> 2. F3 + F1 (cadastro)
> 3. Correção do extrator de DIs → F5
> 4. F6 (Simples Nacional)
> 5. F2 e F4 (versões enxutas)
> 6. F7 (versão mínima)
> 7. Sustentação (`d3_p1`..`d3_p10`) e emissão final (Docs 00, 09, 10)

---

## Open Questions

1. Confirmar vínculo de `erp.dossie` (`codigo = 'D3'`) com `empresa_id = 1` (`emp:rota_sul_d2`) e `competencia` definida conforme decisão §6 #3 (`PLANO_D3_FISCAL.md`).
2. Confirmar as decisões da §6 antes dos deploys correspondentes (não bloqueiam a Fase 1 nem a F8).

---

## Proposed Changes

### 1. Migração Única e Idempotente (`011_d3_setor_fiscal.sql`)

#### [NEW] [011_d3_setor_fiscal.sql](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/pg/migrations/011_d3_setor_fiscal.sql)
- **Parte A — Vínculo do Dossiê D3 e unicidade multi-dossiê:**
  ```sql
  UPDATE erp.dossie
  SET empresa_id = (SELECT id FROM erp.empresa WHERE chave = 'emp:rota_sul_d2')
  WHERE codigo = 'D3' AND empresa_id IS NULL;

  ALTER TABLE erp.consulta_normativa DROP CONSTRAINT IF EXISTS consulta_normativa_empresa_id_numero_questao_key;
  ALTER TABLE erp.consulta_normativa DROP CONSTRAINT IF EXISTS consulta_normativa_emp_dos_num_key;
  ALTER TABLE erp.consulta_normativa ADD CONSTRAINT consulta_normativa_emp_dos_num_key
      UNIQUE (empresa_id, dossie, numero_questao);

  ALTER TABLE erp.empresa_decisao_preliminar DROP CONSTRAINT IF EXISTS empresa_decisao_preliminar_empresa_id_ordem_key;
  ALTER TABLE erp.empresa_decisao_preliminar DROP CONSTRAINT IF EXISTS empresa_decisao_preliminar_emp_dos_ord_key;
  ALTER TABLE erp.empresa_decisao_preliminar ADD CONSTRAINT empresa_decisao_preliminar_emp_dos_ord_key
      UNIQUE (empresa_id, dossie, ordem);
  ```
- **Parte B — Ampliação única dos `CHECK`s existentes:**
  - `erp.documento_secao`: dropar `documento_secao_documento_check` e recriar incluindo `'d3_00_indice'`, `'d3_01_fluxo_obrigacoes'`, `'d3_02_parametrizacao'`, `'d3_03_produtos_ti'`, `'d3_04_nfe_importacao'`, `'d3_05_importacao'`, `'d3_06_vendas'`, `'d3_07_fechamento'`, `'d3_08_auditoria_nfse'`, `'d3_09_premissas'`, `'d3_10_ia'`.
  - `auditoria.criterio_conformidade`: dropar `d1_matriz_criterio_matriz_check` e `criterio_conformidade_matriz_check`, recriar incluindo `'d3_p1'`..`'d3_p10'`.
  - `erp.parametro_legal`: dropar `parametro_legal_categoria_check` e recriar incluindo `'ii'`, `'ipi'`, `'pis_cofins_imp'`, `'icms'`, `'icms_st_mva'`, `'pis_cofins_monofasico'`, `'simples_anexo_i'`, `'retencao_federal_in1234'` (**sem `'iss'`**).
  - `erp.auditoria_folha`: dropar `auditoria_folha_tipo_registro_check` e recriar incluindo `'papel_trabalho_nfse'`, `'achado_nfse'`.
- **Parte C — Tabelas e colunas do D3 (todas com FKs indexadas, quarentena padrão e trigger `trg_*_upd`):**
  1. `erp.estabelecimento_fiscal` (F1 — 1:1 com `estabelecimento_id`, sem tocar em `erp.estabelecimento`).
  2. `erp.obrigacao_fiscal` (F2 — sem `classificacao_risco` e sem `status_cumprimento`; com `raia_fluxo` e `etapa_fluxo INTEGER CHECK (etapa_fluxo BETWEEN 1 AND 7)`).
  3. Alterações em `erp.produto` (F3 — colunas fiscais + quarentena com default `'acervo_referencia'` + trigger) e nova tabela `erp.regra_operacao` (F3 — somente códigos: `cfop`, `csosn`, `cst_pis_cofins`, `cst_ipi`, `sujeito_st`, `cbenef`, `observacao_ti`, sem alíquotas nem `cst_icms`/`campos_json`/`classificacao_resumo`).
  4. `erp.fechamento_fiscal_etapa` (F7 — 7 passos por `(empresa_id, competencia)`).
- **Parte D — Views (mantendo todos os blocos D1/D2 inalterados):**
  - `auditoria.vw_placar_conformidade`: `WHERE ds.codigo IN ('D1', 'D2', 'D3')` (também a partir do `pg_get_viewdef` de produção).
- **Parte E — Registro:** `INSERT INTO auditoria.schema_migration (versao) VALUES ('011_d3_setor_fiscal') ON CONFLICT DO NOTHING;` (a coluna é `versao`).
  - `auditoria.vw_pendencias_quarentena`: **partir do `pg_get_viewdef` de produção** (não do arquivo da 006: produção já tem o bloco `orcamento_tributario` da 007, e a 006 está defasada), manter todos os blocos D1/D2 sem alteração e acrescentar apenas os blocos D3. **Os blocos D3 emitem `'D3'::text AS dossie` literal e não fazem `JOIN erp.dossie`** (o D3 aponta para a empresa 1; a NFS-e é da empresa 4 e os parâmetros têm `empresa_id` nulo, então um join por `empresa_id` perderia linhas). O `fiscal_produtos` emite `NULL::bigint AS empresa_id` (produto não tem empresa):
    - `'fiscal_parametrizacao'` (`erp.estabelecimento_fiscal` ligado a `ds.codigo = 'D3'`)
    - `'fiscal_obrigacoes'` (`erp.obrigacao_fiscal` ligado a `ds.codigo = 'D3'`)
    - `'fiscal_produtos'` (`erp.produto WHERE status_validacao <> 'acervo_referencia'`)
    - `'fiscal_regras_operacao'` (`erp.regra_operacao` ligado a `ds.codigo = 'D3'`)
    - `'fiscal_parametros'` (`erp.parametro_legal WHERE empresa_id IS NULL`)
    - `'fiscal_fechamento'` (`erp.fechamento_fiscal_etapa` ligado a `ds.codigo = 'D3'`)
    - `'fiscal_auditoria_nfse'` (`erp.auditoria_folha WHERE empresa_id = 4 AND tipo_registro IN ('papel_trabalho_nfse','achado_nfse')`)
    - `'diario_ia'` (`auditoria.diario_ia WHERE ia.dossie = 'D3'`)

---

### 2. Esqueleto de Contexto D3 na Aplicação Web

#### [MODIFY] [repo.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/repo.py)
- Atualizar:
  ```python
  DOSSIES_VALIDOS = ("D1", "D2", "D3")
  EMPRESAS_POR_DOSSIE = {"D1": EMPRESA_CHAVE_D1, "D2": EMPRESA_CHAVE_D2, "D3": EMPRESA_CHAVE_D2}
  MATRIZES_D3 = ("d3_p1", "d3_p2", "d3_p3", "d3_p4", "d3_p5", "d3_p6", "d3_p7", "d3_p8", "d3_p9", "d3_p10")
  DOCUMENTOS_SECAO_D3 = (
      "d3_00_indice", "d3_01_fluxo_obrigacoes", "d3_02_parametrizacao", "d3_03_produtos_ti",
      "d3_04_nfe_importacao", "d3_05_importacao", "d3_06_vendas", "d3_07_fechamento",
      "d3_08_auditoria_nfse", "d3_09_premissas", "d3_10_ia",
  )
  ```
- Garantir em `carregar_sustentacao()` e `carregar_emissao()` suporte a `cod == "D3"` filtrando `MATRIZES_D3` e `DOCUMENTOS_SECAO_D3`.
- `salvar_consulta()` (repo.py, perto da linha 1219): o próximo `numero_questao` passa a ser calculado por `empresa_id` **e** `dossie` (`... WHERE empresa_id = %s AND dossie = %s`), coerente com a nova unicidade; o ramo de INSERT precisa aceitar `cod == "D3"` (hoje só trata D1/D2). Mesma conferência para `empresa_decisao_preliminar.ordem`.

#### [MODIFY] [app.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/app.py)
- Em `post_contexto_selecionar()`: ao trocar para `D3`, redirecionar para `painel` se o usuário vier de estação exclusiva de D1/D2 (`planejamento`, `cadastro`, `instrumentos`, `legalizacao`, `onboarding`, `dp`, `folha`), e ao sair de `D3` para D1/D2 redirecionar para `painel` se vier de `/fiscal/*`.
- Em `_emissor_ativo()`, `baixar_xlsx_online()` e `baixar_zip()`: despachar `emissor_dossie3` e `planilha_dossie3` quando `repo.dossie_em_foco() == "D3"`.

#### [MODIFY] [base.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/base.html)
- Adicionar botão `<button type="submit" name="dossie" value="D3" ...>D3 · Fiscal</button>` no seletor de contexto.
- Quando `_da == 'D3'`: exibir **apenas** `0 painel`, estações `F1..F8` cujo endpoint já exista (`endpoint_existe(...)`), `5 sustentacao` e `6 emissao` — **sem** exibir `cadastro`, `instrumentos`, `legalizacao`, `onboarding`, `dp` ou `folha`.

#### [MODIFY] [rotulos.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/rotulos.py) & [ajuda.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/ajuda.py)
- Registrar rótulos base de `d3_p1`..`d3_p10`, `d3_00_indice`..`d3_10_ia` e mapeamento `MODULO_ESTACAO` para os novos módulos D3.

#### [NEW] planilha_dossie3.py (esqueleto)
- Criar já na Fase 1 com `_montar_workbook_d3(dados)` mínimo (aba `Parametros_Fiscais`), senão o despacho de `baixar_xlsx_online()`/`baixar_zip()` no contexto D3 quebra antes da F8.

#### [NEW] [emissor_dossie3.py](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/emissor_dossie3.py) & [d3_doc.html](file:///c:/Users/Asa%20Branca/Github/UnB-Laboratorio-Contabil/plataforma/sistema/web/templates/pdf/d3_doc.html)
- Esqueleto enxuto espelhando `emissor_dossie2.py` (reutilizando `emissor_dossie1.CSS`, `JS_ORIENTACAO`, `verificar_pdf`, `_base.html`, `_m.html`, `fontes_pdf.py`), inicialmente com `d3_00_indice` e ganhando cada bloco `d3_01`..`d3_10` conforme cada estação for publicada.

---

## Verification Plan

### Automated Tests
Executar a partir de `plataforma/` (100% **testes puros**, sem DB):
```powershell
python -m pytest sistema/testes/test_d3_esqueleto.py -q
python -m pytest sistema/testes/test_d2_revisao.py -q
```
Cobertura obrigatória:
1. `DOSSIES_VALIDOS` contém `("D1", "D2", "D3")` e `base.html` no contexto `D3` **não** renderiza links para `cadastro`, `instrumentos`, `legalizacao`, `onboarding`, `dp` ou `folha`.
2. `emissor_dossie3.html_documento("d3_00_indice", para_web=True, dados=_fixture_dados_d3())` gera HTML válido no padrão DMA v3.
3. Zero alterações e zero regressões na suíte pura do D2 (`test_d2_revisao.py`).

### Manual Verification
**Ordem corrigida: migração antes do merge.** A prévia da Vercel lê o banco de produção, então sem a 011 aplicada o contexto D3 da prévia quebra. A 011 é compatível com o código atual (D1/D2 não leem nada novo; com `DOSSIES_VALIDOS = ("D1","D2")` o vínculo do D3 não aparece).
1. Antes de rodar: conferir no Supabase que `SELECT count(*) FROM auditoria.vw_pendencias_quarentena WHERE dossie IN ('D1','D2')` e o placar dão o mesmo número antes e depois (anotar o "antes").
2. A usuária roda `011_d3_setor_fiscal.sql` uma vez no SQL Editor (`BEGIN; ... COMMIT;`, tudo ou nada).
3. Conferir o "depois" (mesmos números do D1/D2) e só então subir o branch da Fase 1 (+ F8) e testar a prévia alternando `D1 · Prisma`, `D2 · Rota Sul` e `D3 · Fiscal`.
4. Merge em `master` só com o ok da usuária.
