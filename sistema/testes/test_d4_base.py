from datetime import date, datetime, timezone
from decimal import Decimal
import re

import pytest

from sistema.d4 import base


CHAVES_ERP_ESPERADAS = {
    "empresa",
    "estabelecimento",
    "conta_contabil",
    "lancamento",
    "partida",
    "saldo",
    "conta_bancaria",
    "movimento_bancario",
    "documento_fiscal",
    "documento_fiscal_item",
    "item_tributo",
    "pessoa",
    "pessoa_identificador",
    "guia",
    "guia_composicao",
    "apuracao",
    "estoque_movimento",
    "cambio",
    "comprovante",
    "recibo",
    "liquidacao_cartao",
    "liquidacao_cartao_venda",
    "fechamento_caixa",
    "contrato_credito",
    "parcela",
    "d4_classificacao_bancaria",
    "d4_premissas_apuradas",
    "d4_evidencia_documental",
    "vw_d4_faturamento_grupo_economico",
}

CHAVES_ACERVO_ESPERADAS = {
    "ext_extrato_linha",
    "ext_balancete_linha",
    "ext_diario_lancamento",
    "ext_razao_linha",
    "ext_estoque_linha",
    "ext_documento",
    "bru_arquivo",
}


class _FakeCursor:
    def __init__(self, respostas: dict[str, list[dict]], opcionais_presentes: tuple[str, ...] | None = None):
        self._respostas = respostas
        self._opcionais_presentes = (
            tuple(base.TABELAS_OPCIONAIS_D4)
            if opcionais_presentes is None
            else opcionais_presentes
        )
        self.comandos: list[str] = []
        self._atual: list[dict] = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql: str):
        self.comandos.append(sql)
        if sql == base._SQL_EXISTENCIA_OPCIONAIS:
            self._atual = [{"table_name": n} for n in self._opcionais_presentes]
            return
        chave_por_sql = {q: c for c, q in base.TABELAS_D4}
        chave = chave_por_sql.get(sql)
        self._atual = list(self._respostas.get(chave, [])) if chave else []

    def fetchall(self):
        return list(self._atual)


class _FakeConn:
    def __init__(self, respostas: dict[str, list[dict]], opcionais_presentes: tuple[str, ...] | None = None):
        self.cur = _FakeCursor(respostas, opcionais_presentes)
        self.fechada = False
        self.rollbacks = 0

    def cursor(self):
        return self.cur

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        self.fechada = True


def test_tabelas_d4_cobre_todas_as_tabelas_e_so_faz_select():
    chaves = [chave for chave, _ in base.TABELAS_D4]
    assert len(chaves) == len(set(chaves))
    assert set(chaves) == CHAVES_ERP_ESPERADAS | CHAVES_ACERVO_ESPERADAS

    proibidos = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE)\b", re.IGNORECASE)
    filtros_d4 = ("IN (2, 3)", "IN (3, 4, 5)", "dossie = 'D4'")
    for chave, sql in base.TABELAS_D4:
        assert sql.lstrip().upper().startswith("SELECT "), chave
        assert not proibidos.search(sql), chave
        assert any(f in sql for f in filtros_d4), chave
        if chave != "vw_d4_faturamento_grupo_economico":
            assert "ORDER BY" in sql.upper() and ("ORDER BY id" in sql or "ORDER BY t.id" in sql)

    sql_bru = dict(base.TABELAS_D4)["bru_arquivo"]
    assert "SELECT id, nome, caminho_relativo, tamanho_bytes FROM acervo.bru_arquivo" in sql_bru


def test_normalizar_linha_datas_decimal_e_centavos():
    linha = {
        "id": 10,
        "data_movimento": date(2026, 3, 15),
        "criado_em": datetime(2026, 3, 15, 12, 30, tzinfo=timezone.utc),
        "aliquota": Decimal("0.2650"),
        "valor_centavos": 150000,
        "faturamento_centavos": Decimal("12355138"),
        "parcial_centavos": Decimal("10.5"),
        "eh_ficticio": True,
        "nulo": None,
        "texto": "abc",
    }
    norm = base.normalizar_linha(linha)
    assert norm == {
        "id": 10,
        "data_movimento": "2026-03-15",
        "criado_em": "2026-03-15T12:30:00+00:00",
        "aliquota": "0.2650",
        "valor_centavos": 150000,
        "faturamento_centavos": 12355138,
        "parcial_centavos": "10.5",
        "eh_ficticio": True,
        "nulo": None,
        "texto": "abc",
    }
    assert type(norm["valor_centavos"]) is int
    assert type(norm["faturamento_centavos"]) is int
    assert type(norm["aliquota"]) is str
    assert type(norm["eh_ficticio"]) is bool


def test_montar_meta_conta_chaves_e_data():
    dados = {
        "empresa": [{"id": 2}, {"id": 3}],
        "lancamento": [],
        "arquivos_d4": [{"caminho_relativo": "a.pdf", "tamanho_bytes": 10}],
        "meta": {"ignorar": True},
    }
    meta = base.montar_meta(dados, data_ref=date(2026, 12, 6))
    assert meta == {
        "data": "2026-12-06",
        "contagem": {"empresa": 2, "lancamento": 0, "arquivos_d4": 1},
    }


def test_listar_arquivos_d4_recursivo_sem_abrir(tmp_path, monkeypatch):
    (tmp_path / "sub").mkdir()
    (tmp_path / "b.txt").write_bytes(b"12345")
    (tmp_path / "sub" / "a.pdf").write_bytes(b"123")

    def _proibir_open(*args, **kwargs):
        raise AssertionError("nao deve abrir arquivos ao listar")

    monkeypatch.setattr("builtins.open", _proibir_open)
    arqs = base.listar_arquivos_d4(tmp_path)
    assert arqs == [
        {"caminho_relativo": "b.txt", "tamanho_bytes": 5},
        {"caminho_relativo": "sub/a.pdf", "tamanho_bytes": 3},
    ]


def test_listar_arquivos_d4_pasta_inexistente(tmp_path):
    assert base.listar_arquivos_d4(tmp_path / "nao_existe") == []


def test_carregar_base_usa_read_only_ordena_por_id_e_monta_meta(tmp_path):
    (tmp_path / "M01.pdf").write_bytes(b"pdf")
    conn = _FakeConn(
        {
            "empresa": [
                {"id": 3, "nome_curto": "Meia Ponte"},
                {"id": 2, "nome_curto": "Rota Sul"},
            ],
            "vw_d4_faturamento_grupo_economico": [
                {
                    "ano_mes": "2026-01",
                    "empresa_chave": "emp:meia_ponte",
                    "faturamento_centavos": Decimal("33930595"),
                }
            ],
        }
    )

    res = base.carregar_base(conn, tmp_path)

    assert conn.cur.comandos[0] == "SET TRANSACTION READ ONLY"
    assert len(conn.cur.comandos) == 2 + len(base.TABELAS_D4)
    assert conn.rollbacks == 1
    assert [r["id"] for r in res["empresa"]] == [2, 3]
    assert res["vw_d4_faturamento_grupo_economico"][0]["faturamento_centavos"] == 33930595
    assert res["arquivos_d4"] == [{"caminho_relativo": "M01.pdf", "tamanho_bytes": 3}]
    assert res["meta"]["contagem"]["empresa"] == 2
    assert res["meta"]["contagem"]["arquivos_d4"] == 1
    assert len(res["meta"]["data"]) == 10


def test_carregar_abre_e_fecha_conexao_da_caixa(tmp_path, monkeypatch):
    conn = _FakeConn({"empresa": [{"id": 2}]})
    monkeypatch.setattr(base, "conectar_caixa", lambda: conn)

    res = base.carregar(tmp_path)

    assert conn.fechada is True
    assert res["empresa"] == [{"id": 2}]


def test_carregar_base_ignora_tabelas_opcionais_ausentes(tmp_path):
    conn = _FakeConn(
        {"d4_classificacao_bancaria": [{"id": 1, "categoria": "x"}]},
        opcionais_presentes=(),
    )
    res = base.carregar_base(conn, tmp_path)
    assert res["d4_classificacao_bancaria"] == []
    assert res["d4_premissas_apuradas"] == []
    assert res["d4_evidencia_documental"] == []
