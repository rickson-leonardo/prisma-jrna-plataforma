"""Camada de leitura somente-leitura da caixa de areia do D4 (lab_d4_caixa)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import subprocess
from pathlib import Path
from typing import Any, Mapping, Sequence

from sistema.d4.conexao import conectar_caixa

EMPRESAS_D4 = (2, 3)
ESTABELECIMENTOS_D4 = (3, 4, 5)

_PLATAFORMA = Path(__file__).resolve().parents[2]
D4_DIR_PADRAO = _PLATAFORMA.parent / "D4"

# Subconsulta das pessoas referenciadas pelas empresas (2, 3) e estabelecimentos (3, 4, 5).
_SQL_PESSOAS_D4 = (
    "SELECT pessoa_id FROM erp.empresa WHERE id IN (2, 3) AND pessoa_id IS NOT NULL "
    "UNION SELECT emitente_pessoa_id FROM erp.documento_fiscal "
    "WHERE estabelecimento_id IN (3, 4, 5) AND emitente_pessoa_id IS NOT NULL "
    "UNION SELECT destinatario_pessoa_id FROM erp.documento_fiscal "
    "WHERE estabelecimento_id IN (3, 4, 5) AND destinatario_pessoa_id IS NOT NULL "
    "UNION SELECT exportador_pessoa_id FROM erp.cambio "
    "WHERE estabelecimento_id IN (3, 4, 5) AND exportador_pessoa_id IS NOT NULL "
    "UNION SELECT contraparte_pessoa_id FROM erp.comprovante "
    "WHERE estabelecimento_id IN (3, 4, 5) AND contraparte_pessoa_id IS NOT NULL "
    "UNION SELECT beneficiario_pessoa_id FROM erp.recibo "
    "WHERE estabelecimento_id IN (3, 4, 5) AND beneficiario_pessoa_id IS NOT NULL "
    "UNION SELECT socio_pessoa_id FROM erp.participacao_societaria "
    "WHERE empresa_id IN (2, 3) AND socio_pessoa_id IS NOT NULL "
    "UNION SELECT beneficiario_pessoa_id FROM erp.titulo "
    "WHERE estabelecimento_id IN (3, 4, 5) AND beneficiario_pessoa_id IS NOT NULL"
)

# (chave_no_dict, sql) — tabela nova aprovada no §9 entra com uma linha.
# Regra de ligacao ao D4 verificada no information_schema da caixa:
#   - direta por empresa_id IN (2, 3): empresa(id), estabelecimento, conta_contabil,
#     lancamento, saldo, conta_bancaria, apuracao, estoque_movimento, contrato_credito;
#   - direta por estabelecimento_id IN (3, 4, 5): documento_fiscal, guia, cambio,
#     comprovante, recibo, liquidacao_cartao, fechamento_caixa;
#   - via tabela pai: partida(lancamento), movimento_bancario(conta_bancaria),
#     documento_fiscal_item(documento_fiscal), item_tributo(documento_fiscal; item_id pode ser NULL),
#     guia_composicao(guia), liquidacao_cartao_venda(liquidacao_cartao), parcela(contrato_credito);
#   - referenciadas: pessoa e pessoa_identificador via _SQL_PESSOAS_D4;
#   - view: vw_d4_faturamento_grupo_economico via erp.empresa.chave (sem coluna id);
#   - acervo: bru_arquivo.dossie = 'D4' e ext_* via arquivo_id -> bru_arquivo.id.
TABELAS_D4: list[tuple[str, str]] = [
    # --- erp ---
    ("empresa", "SELECT * FROM erp.empresa WHERE id IN (2, 3) ORDER BY id"),
    ("estabelecimento", "SELECT * FROM erp.estabelecimento WHERE empresa_id IN (2, 3) ORDER BY id"),
    ("conta_contabil", "SELECT * FROM erp.conta_contabil WHERE empresa_id IN (2, 3) ORDER BY id"),
    ("lancamento", "SELECT * FROM erp.lancamento WHERE empresa_id IN (2, 3) ORDER BY id"),
    (
        "partida",
        "SELECT t.* FROM erp.partida t "
        "JOIN erp.lancamento l ON l.id = t.lancamento_id "
        "WHERE l.empresa_id IN (2, 3) ORDER BY t.id",
    ),
    ("saldo", "SELECT * FROM erp.saldo WHERE empresa_id IN (2, 3) ORDER BY id"),
    ("conta_bancaria", "SELECT * FROM erp.conta_bancaria WHERE empresa_id IN (2, 3) ORDER BY id"),
    (
        "movimento_bancario",
        "SELECT t.* FROM erp.movimento_bancario t "
        "JOIN erp.conta_bancaria c ON c.id = t.conta_bancaria_id "
        "WHERE c.empresa_id IN (2, 3) ORDER BY t.id",
    ),
    (
        "documento_fiscal",
        "SELECT * FROM erp.documento_fiscal WHERE estabelecimento_id IN (3, 4, 5) ORDER BY id",
    ),
    (
        "documento_fiscal_item",
        "SELECT t.* FROM erp.documento_fiscal_item t "
        "JOIN erp.documento_fiscal d ON d.id = t.documento_fiscal_id "
        "WHERE d.estabelecimento_id IN (3, 4, 5) ORDER BY t.id",
    ),
    (
        "item_tributo",
        "SELECT t.* FROM erp.item_tributo t "
        "JOIN erp.documento_fiscal d ON d.id = t.documento_fiscal_id "
        "WHERE d.estabelecimento_id IN (3, 4, 5) ORDER BY t.id",
    ),
    ("pessoa", f"SELECT * FROM erp.pessoa WHERE id IN ({_SQL_PESSOAS_D4}) ORDER BY id"),
    (
        "pessoa_identificador",
        f"SELECT * FROM erp.pessoa_identificador WHERE pessoa_id IN ({_SQL_PESSOAS_D4}) ORDER BY id",
    ),
    ("guia", "SELECT * FROM erp.guia WHERE estabelecimento_id IN (3, 4, 5) ORDER BY id"),
    (
        "guia_composicao",
        "SELECT t.* FROM erp.guia_composicao t "
        "JOIN erp.guia g ON g.id = t.guia_id "
        "WHERE g.estabelecimento_id IN (3, 4, 5) ORDER BY t.id",
    ),
    ("apuracao", "SELECT * FROM erp.apuracao WHERE empresa_id IN (2, 3) ORDER BY id"),
    ("estoque_movimento", "SELECT * FROM erp.estoque_movimento WHERE empresa_id IN (2, 3) ORDER BY id"),
    ("cambio", "SELECT * FROM erp.cambio WHERE estabelecimento_id IN (3, 4, 5) ORDER BY id"),
    ("comprovante", "SELECT * FROM erp.comprovante WHERE estabelecimento_id IN (3, 4, 5) ORDER BY id"),
    ("recibo", "SELECT * FROM erp.recibo WHERE estabelecimento_id IN (3, 4, 5) ORDER BY id"),
    (
        "liquidacao_cartao",
        "SELECT * FROM erp.liquidacao_cartao WHERE estabelecimento_id IN (3, 4, 5) ORDER BY id",
    ),
    (
        "liquidacao_cartao_venda",
        "SELECT t.* FROM erp.liquidacao_cartao_venda t "
        "JOIN erp.liquidacao_cartao c ON c.id = t.liquidacao_id "
        "WHERE c.estabelecimento_id IN (3, 4, 5) ORDER BY t.id",
    ),
    (
        "fechamento_caixa",
        "SELECT * FROM erp.fechamento_caixa WHERE estabelecimento_id IN (3, 4, 5) ORDER BY id",
    ),
    ("contrato_credito", "SELECT * FROM erp.contrato_credito WHERE empresa_id IN (2, 3) ORDER BY id"),
    (
        "parcela",
        "SELECT t.* FROM erp.parcela t "
        "JOIN erp.contrato_credito c ON c.id = t.contrato_id "
        "WHERE c.empresa_id IN (2, 3) ORDER BY t.id",
    ),
    (
        "d4_classificacao_bancaria",
        "SELECT t.* FROM erp.d4_classificacao_bancaria t "
        "JOIN erp.movimento_bancario m ON m.id = t.movimento_bancario_id "
        "JOIN erp.conta_bancaria c ON c.id = m.conta_bancaria_id "
        "WHERE c.empresa_id IN (2, 3) ORDER BY t.id",
    ),
    (
        "d4_premissas_apuradas",
        "SELECT * FROM erp.d4_premissas_apuradas WHERE empresa_id IN (2, 3) ORDER BY id",
    ),
    (
        "d4_evidencia_documental",
        "SELECT * FROM erp.d4_evidencia_documental WHERE empresa_id IN (2, 3) ORDER BY id",
    ),
    (
        "vw_d4_faturamento_grupo_economico",
        "SELECT v.* FROM erp.vw_d4_faturamento_grupo_economico v "
        "JOIN erp.empresa e ON e.chave = v.empresa_chave "
        "WHERE e.id IN (2, 3) ORDER BY v.ano_mes, v.empresa_chave",
    ),
    # --- acervo ---
    (
        "ext_extrato_linha",
        "SELECT t.* FROM acervo.ext_extrato_linha t "
        "JOIN acervo.bru_arquivo a ON a.id = t.arquivo_id "
        "WHERE a.dossie = 'D4' ORDER BY t.id",
    ),
    (
        "ext_balancete_linha",
        "SELECT t.* FROM acervo.ext_balancete_linha t "
        "JOIN acervo.bru_arquivo a ON a.id = t.arquivo_id "
        "WHERE a.dossie = 'D4' ORDER BY t.id",
    ),
    (
        "ext_diario_lancamento",
        "SELECT t.* FROM acervo.ext_diario_lancamento t "
        "JOIN acervo.bru_arquivo a ON a.id = t.arquivo_id "
        "WHERE a.dossie = 'D4' ORDER BY t.id",
    ),
    (
        "ext_razao_linha",
        "SELECT t.* FROM acervo.ext_razao_linha t "
        "JOIN acervo.bru_arquivo a ON a.id = t.arquivo_id "
        "WHERE a.dossie = 'D4' ORDER BY t.id",
    ),
    (
        "ext_estoque_linha",
        "SELECT t.* FROM acervo.ext_estoque_linha t "
        "JOIN acervo.bru_arquivo a ON a.id = t.arquivo_id "
        "WHERE a.dossie = 'D4' ORDER BY t.id",
    ),
    (
        "ext_documento",
        "SELECT t.* FROM acervo.ext_documento t "
        "JOIN acervo.bru_arquivo a ON a.id = t.arquivo_id "
        "WHERE a.dossie = 'D4' ORDER BY t.id",
    ),
    (
        "bru_arquivo",
        "SELECT id, nome, caminho_relativo, tamanho_bytes "
        "FROM acervo.bru_arquivo WHERE dossie = 'D4' ORDER BY id",
    ),
]


TABELAS_OPCIONAIS_D4 = frozenset({
    "d4_classificacao_bancaria",
    "d4_premissas_apuradas",
    "d4_evidencia_documental",
})

_SQL_EXISTENCIA_OPCIONAIS = (
    "SELECT table_name FROM information_schema.tables "
    "WHERE table_schema = 'erp' AND table_name IN ("
    "'d4_classificacao_bancaria', 'd4_premissas_apuradas', 'd4_evidencia_documental')"
)


def normalizar_linha(linha: Mapping[str, Any]) -> dict[str, Any]:
    """Converte date/datetime para ISO, centavos para int e demais Decimal para str."""
    out: dict[str, Any] = {}
    for chave, valor in linha.items():
        if valor is None or isinstance(valor, bool):
            out[chave] = valor
        elif isinstance(valor, date):
            out[chave] = valor.isoformat()
        elif isinstance(valor, Decimal):
            if chave.endswith("_centavos") and valor == valor.to_integral_value():
                out[chave] = int(valor)
            else:
                out[chave] = str(valor)
        else:
            out[chave] = valor
    return out


def montar_meta(
    dados: Mapping[str, Sequence[Any]],
    data_ref: date | str | None = None,
) -> dict[str, Any]:
    """Monta metadados com contagem por chave e data ISO."""
    if data_ref is None:
        data_iso = date.today().isoformat()
    elif isinstance(data_ref, date):
        data_iso = data_ref.isoformat()
    else:
        data_iso = str(data_ref)
    return {
        "data": data_iso,
        "contagem": {k: len(v) for k, v in dados.items() if k != "meta"},
    }


def _resolver_d4_dir(d4_dir: Path | str | None) -> Path:
    if d4_dir is not None:
        return Path(d4_dir)
    if D4_DIR_PADRAO.exists():
        return D4_DIR_PADRAO
    try:
        comum = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"],
            cwd=_PLATAFORMA,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        candidato = (_PLATAFORMA / comum).resolve().parent.parent / "D4"
        if candidato.exists():
            return candidato
    except (OSError, subprocess.CalledProcessError):
        pass
    return D4_DIR_PADRAO


def listar_arquivos_d4(d4_dir: Path | str | None = None) -> list[dict[str, Any]]:
    """Lista arquivos de d4_dir recursivamente, sem abrir o conteudo."""
    raiz = _resolver_d4_dir(d4_dir)
    if not raiz.exists():
        return []
    arquivos = [
        {
            "caminho_relativo": p.relative_to(raiz).as_posix(),
            "tamanho_bytes": p.stat().st_size,
        }
        for p in raiz.rglob("*")
        if p.is_file()
    ]
    arquivos.sort(key=lambda a: a["caminho_relativo"])
    return arquivos


def carregar_base(conn: Any, d4_dir: Path | str | None = None) -> dict[str, Any]:
    """Executa todas as consultas de TABELAS_D4 em transacao READ ONLY e lista d4_dir."""
    dados: dict[str, Any] = {}
    with conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute(_SQL_EXISTENCIA_OPCIONAIS)
        presentes = {r["table_name"] for r in cur.fetchall()}
        for chave, sql in TABELAS_D4:
            if not sql.lstrip().upper().startswith("SELECT "):
                raise ValueError(f"Consulta nao-SELECT recusada em TABELAS_D4: {chave}")
            if chave in TABELAS_OPCIONAIS_D4 and chave not in presentes:
                dados[chave] = []
                continue
            cur.execute(sql)
            linhas = [normalizar_linha(r) for r in cur.fetchall()]
            if linhas and "id" in linhas[0]:
                linhas.sort(key=lambda r: r["id"])
            dados[chave] = linhas
    rollback = getattr(conn, "rollback", None)
    if callable(rollback):
        rollback()
    dados["arquivos_d4"] = listar_arquivos_d4(d4_dir)
    dados["meta"] = montar_meta(dados)
    return dados


def carregar(d4_dir: Path | str | None = None) -> dict[str, Any]:
    """Abre conexao com a caixa de areia (lab_d4_caixa) e carrega toda a base do D4."""
    conn = conectar_caixa()
    try:
        return carregar_base(conn, d4_dir)
    finally:
        conn.close()
