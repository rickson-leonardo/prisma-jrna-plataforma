"""Testes puros (sem banco / sem Supabase) do contexto D4 na aplicacao web."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sistema.web import emissor_dossie1, emissor_dossie2, emissor_dossie3, emissor_dossie4, repo, rotulos
from sistema.web.app import create_app


class _FakeCursor:
    def __init__(self, resultados: list[Any], log: list[tuple[str, Any]]) -> None:
        self._resultados = resultados
        self._log = log
        self._ultimo: Any = None

    def __enter__(self) -> "_FakeCursor":
        return self

    def __exit__(self, *args: Any) -> None:
        return None

    def execute(self, sql: str, params: Any = None) -> None:
        self._log.append((sql, params))
        self._ultimo = self._resultados.pop(0) if self._resultados else []

    def fetchone(self) -> Any:
        if isinstance(self._ultimo, list):
            return self._ultimo[0] if self._ultimo else None
        return self._ultimo

    def fetchall(self) -> list[Any]:
        if isinstance(self._ultimo, list):
            return self._ultimo
        return [self._ultimo] if self._ultimo is not None else []


class _FakeConn:
    def __init__(self, resultados: list[Any], log: list[tuple[str, Any]]) -> None:
        self._resultados = resultados
        self._log = log
        self.committed = False

    def __enter__(self) -> "_FakeConn":
        return self

    def __exit__(self, *args: Any) -> None:
        return None

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self._resultados, self._log)

    def commit(self) -> None:
        self.committed = True


def test_repo_e_rotulos_constantes_d4_sem_quebrar_d1_d2_d3() -> None:
    assert repo.DOSSIES_VALIDOS == ("D1", "D2", "D3", "D4")
    assert repo.EMPRESA_CHAVE_D4 == "emp:rota_sul_d4"
    assert repo.EMPRESAS_POR_DOSSIE == {
        "D1": repo.EMPRESA_CHAVE_D1,
        "D2": repo.EMPRESA_CHAVE_D2,
        "D3": repo.EMPRESA_CHAVE_D2,
        "D4": repo.EMPRESA_CHAVE_D4,
    }
    assert repo.MATRIZES_D4 == tuple(f"d4_p{i}" for i in range(1, 11))
    assert len(repo.DOCUMENTOS_SECAO_D4) == 12
    assert set(repo.DOCUMENTOS_SECAO_D4) == set(emissor_dossie4.DOCUMENTOS.keys())

    for doc in repo.DOCUMENTOS_SECAO_D4:
        assert doc in repo.DOCUMENTOS_SECAO
        assert doc in rotulos.ROTULOS["documento_d4"]
        assert doc in rotulos.ROTULOS["documento"]

    for mz in repo.MATRIZES_D4:
        assert mz in rotulos.ROTULOS["matriz_d4"]
        assert mz in rotulos.ROTULOS["matriz"]

    for mod in (
        "d4_classificacao_bancaria",
        "d4_premissas_apuradas",
        "d4_evidencia_documental",
        "d4_documentos",
    ):
        assert mod in rotulos.ROTULOS["modulo"]
        assert rotulos.MODULO_ESTACAO[mod] == "emissao"

    # D1, D2 e D3 preservados
    assert repo.MATRIZES_D1 == ("plano_negocios", "contrato_social", "memorando", "fluxo_abertura")
    assert len(repo.MATRIZES_D2) == 9
    assert len(repo.MATRIZES_D3) == 10
    assert all(d in repo.DOCUMENTOS_SECAO for d in repo.DOCUMENTOS_SECAO_D1)
    assert all(d in repo.DOCUMENTOS_SECAO for d in repo.DOCUMENTOS_SECAO_D2)
    assert all(d in repo.DOCUMENTOS_SECAO for d in repo.DOCUMENTOS_SECAO_D3)


def test_repo_funcoes_d4_sem_banco(monkeypatch: Any) -> None:
    emp_d4 = {"id": 2, "chave": "emp:rota_sul_d4", "nome_curto": "Rota Sul", "pessoa_id": 20}
    monkeypatch.setattr(repo, "dossie_em_foco", lambda dossie=None: "D4")

    chamou_d1 = False

    def _falha_d1(*args: Any, **kwargs: Any) -> list[Any]:
        nonlocal chamou_d1
        chamou_d1 = True
        raise AssertionError("validar_coerencia_dossie1 nao deve ser chamado para D4")

    monkeypatch.setattr(repo, "validar_coerencia_dossie1", _falha_d1)

    # 1) carregar_sustentacao com matriz invalida cai em d4_p1 e monta destinos D4
    log_sust: list[tuple[str, Any]] = []
    conn_sust = _FakeConn(
        [
            emp_d4,  # empresa_em_foco
            [],  # consultas
            [],  # decisoes
            [],  # placar
            [
                {"id": 1, "matriz": "d4_p1", "bloco": "P1", "codigo": "R4-01"},
                {"id": 2, "matriz": "d4_p8", "bloco": "P8", "codigo": "R4-20"},
                {"id": 3, "matriz": "d4_p10", "bloco": "P10", "codigo": "R4-22"},
            ],  # criterios
            [],  # sec_ids
            [],  # cl_ids
            [],  # etapas_rows
            [],  # diario_ia
            {"total": 22},  # total_criterios
        ],
        log_sust,
    )
    monkeypatch.setattr(repo, "conectar_pg", lambda: conn_sust)
    res_sust = repo.carregar_sustentacao(matriz="matriz_invalida")
    assert res_sust["empresa"]["dossie"] == "D4"
    assert res_sust["matriz_ativa"] == "d4_p1"
    assert res_sust["matrizes_disponiveis"] == repo.MATRIZES_D4
    assert res_sust["total_criterios"] == 22
    assert res_sust["criterios"][0]["destino_url"] == "/emissao#secoes"
    assert res_sust["criterios"][1]["destino_url"] == "/sustentacao#consultas"
    assert res_sust["criterios"][2]["destino_url"] == "/sustentacao#diario-ia"

    # 2) salvar_consulta (INSERT) em D4 grava colunas PR e dossie='D4' sem acionar D1
    log_cons: list[tuple[str, Any]] = []
    conn_cons = _FakeConn(
        [
            emp_d4,  # empresa_em_foco
            {"prox": 1},  # MAX(numero_questao)
            None,  # INSERT
            {"chave": "emp:rota_sul_d4"},  # _validar_coerencia
        ],
        log_cons,
    )
    monkeypatch.setattr(repo, "conectar_pg", lambda: conn_cons)
    repo.salvar_consulta(
        None,
        {
            "enunciado": "Premissa Reforma",
            "resposta_autoral": "Analise LC 214/2025",
            "norma_citada": "LC 214/2025",
            "link_oficial": "https://www.planalto.gov.br",
            "data_acesso": "2026-12-06",
            "responsavel_decisao": "RT",
            "prazo_decisao": "2026-12-12",
            "impacto_se_alterada": "Altera simulacao",
            "status_validacao": "pendente_revisao",
        },
    )
    assert conn_cons.committed
    assert not chamou_d1
    insert_sql, insert_params = log_cons[2]
    assert "responsavel_decisao" in insert_sql
    assert insert_params[0] == "cons:usr:d4:q01"
    assert insert_params[-1] == "D4"

    # 3) salvar_diario_ia (INSERT) em D4
    log_ia: list[tuple[str, Any]] = []
    conn_ia = _FakeConn([emp_d4, {"nxt": 7}, None], log_ia)
    monkeypatch.setattr(repo, "conectar_pg", lambda: conn_ia)
    repo.salvar_diario_ia(
        None,
        {
            "entregavel": "Doc 05",
            "ferramenta": "Claude",
            "finalidade": "Revisao editorial",
            "fonte_oficial": "LC 214/2025",
            "revisao_humana": "Conferido pela RT",
            "status_validacao": "pendente_revisao",
        },
    )
    assert conn_ia.committed
    ia_sql, ia_params = log_ia[2]
    assert "INSERT INTO auditoria.diario_ia" in ia_sql
    assert ia_params[0] == "ia:d4:usr:7"
    assert ia_params[1] == "D4"

    # 4) carregar_emissao em D4
    log_em: list[tuple[str, Any]] = []
    conn_em = _FakeConn(
        [
            emp_d4,
            [{"id": 10, "documento": "d4_00_indice", "titulo": "Indice"}],
            [{"modulo": "d4_documentos", "total": 1, "homologados": 0, "inconsistencias": 0, "pendentes": 1}],
        ],
        log_em,
    )
    monkeypatch.setattr(repo, "conectar_pg", lambda: conn_em)
    res_em = repo.carregar_emissao()
    assert res_em["empresa"]["dossie"] == "D4"
    assert res_em["secoes"][0]["documento"] == "d4_00_indice"
    assert res_em["quarentena"][0]["modulo"] == "d4_documentos"

    # 5) salvar_secao aceita documento d4_00_indice
    log_sec: list[tuple[str, Any]] = []
    conn_sec = _FakeConn([emp_d4, {"prox": 1}, {"id": 99}, {"chave": "emp:rota_sul_d4"}], log_sec)
    monkeypatch.setattr(repo, "conectar_pg", lambda: conn_sec)
    sid = repo.salvar_secao(
        None,
        {
            "documento": "d4_00_indice",
            "codigo_secao": "apresentacao",
            "titulo": "Apresentacao",
            "conteudo_md": "Texto",
            "status_validacao": "pendente_revisao",
        },
    )
    assert sid == 99
    assert conn_sec.committed
    assert not chamou_d1


def test_app_guard_rotas_d4_e_d1_d2_d3_intactos() -> None:
    app = create_app()
    client = app.test_client()

    rotas_bloqueadas_d4 = (
        "/planejamento",
        "/cadastro",
        "/instrumentos",
        "/legalizacao",
        "/onboarding",
        "/dp",
        "/folha",
        "/fiscal",
        "/fiscal/nfse",
    )
    for rota in rotas_bloqueadas_d4:
        resp = client.post("/contexto/selecionar", data={"dossie": "D4", "next": rota})
        assert resp.status_code == 302
        assert resp.headers["Location"].endswith("/sustentacao"), f"{rota} -> {resp.headers['Location']}"

    resp_em = client.post("/contexto/selecionar", data={"dossie": "D4", "next": "/emissao"})
    assert resp_em.status_code == 302
    assert resp_em.headers["Location"].endswith("/emissao")

    resp_sust = client.post("/contexto/selecionar", data={"dossie": "D4", "next": "/sustentacao?matriz=d4_p2"})
    assert resp_sust.status_code == 302
    assert resp_sust.headers["Location"].endswith("/sustentacao")

    # Comportamento de D1, D2 e D3 preservado
    assert client.post("/contexto/selecionar", data={"dossie": "D1", "next": "/onboarding"}).headers["Location"].endswith("/")
    assert client.post("/contexto/selecionar", data={"dossie": "D1", "next": "/fiscal/nfse"}).headers["Location"].endswith("/")
    assert client.post("/contexto/selecionar", data={"dossie": "D2", "next": "/planejamento"}).headers["Location"].endswith("/")
    assert client.post("/contexto/selecionar", data={"dossie": "D2", "next": "/fiscal/nfse"}).headers["Location"].endswith("/")
    assert client.post("/contexto/selecionar", data={"dossie": "D3", "next": "/cadastro"}).headers["Location"].endswith("/")
    assert client.post("/contexto/selecionar", data={"dossie": "D3", "next": "/fiscal/nfse"}).headers["Location"].endswith("/fiscal/nfse")


def test_app_emissor_previa_zip_xlsx_sustentacao_d4(monkeypatch: Any, tmp_path: Path) -> None:
    app = create_app()
    client = app.test_client()

    monkeypatch.setattr(repo, "progresso_por_estacao", lambda dossie=None: {})

    # 1) /emissao?dossie=D4 resolve para emissor_dossie4 e lista seus 12 DOCUMENTOS
    monkeypatch.setattr(
        repo,
        "carregar_emissao",
        lambda: {
            "empresa": {"id": 2, "dossie": "D4", "nome_curto": "Rota Sul"},
            "secoes": [],
            "quarentena": [
                {
                    "modulo": "d4_documentos",
                    "total": 12,
                    "homologados": 0,
                    "inconsistencias": 0,
                    "pendentes": 12,
                }
            ],
        },
    )
    chamou_pacote_d4 = False
    pacote_fake = [
        {
            "doc": k,
            "arquivo": v["arquivo"],
            "curto": v["curto"],
            "nn": v["nn"],
            "existe": False,
            "emitido_em": None,
            "paginas": None,
            "orientacao": None,
            "ok": None,
            "fontes": None,
            "esparsas": None,
            "pendencias": None,
        }
        for k, v in emissor_dossie4.DOCUMENTOS.items()
    ]

    def _fake_situacao() -> list[dict[str, Any]]:
        nonlocal chamou_pacote_d4
        chamou_pacote_d4 = True
        return pacote_fake

    monkeypatch.setattr(emissor_dossie4, "situacao_pacote", _fake_situacao)

    resp_em = client.get("/emissao?dossie=D4")
    assert resp_em.status_code == 200
    html_em = resp_em.get_data(as_text=True)
    assert chamou_pacote_d4
    assert "D4 · Reforma" in html_em
    assert "Emissão do Dossiê 4" in html_em
    assert "Dossiê 4 — Rota Sul e Meia Ponte (Reforma)" in html_em
    assert "Pacote do Dossiê 4" in html_em
    assert "plataforma/exportacoes/dossie4/" in html_em
    assert 'value="d4_00_indice" selected' in html_em
    for doc_cod, info in emissor_dossie4.DOCUMENTOS.items():
        assert f'value="{doc_cod}"' in html_em
        assert info["arquivo"] in html_em

    # 2) /sustentacao?dossie=D4 usa MATRIZES_D4
    capturado_sust: dict[str, Any] = {}

    def _fake_sust(matriz: str | None = None, apenas_pendentes: bool = False) -> dict[str, Any]:
        capturado_sust["matriz"] = matriz
        return {
            "empresa": {"id": 2, "dossie": "D4", "nome_curto": "Rota Sul"},
            "placar": [],
            "total_criterios": 22,
            "criterios": [],
            "matriz_ativa": matriz or "d4_p1",
            "apenas_pendentes": apenas_pendentes,
            "matrizes_disponiveis": repo.MATRIZES_D4,
            "consultas": [
                {
                    "id": 1,
                    "numero_questao": 1,
                    "enunciado": "Premissa D4",
                    "norma_citada": "LC 214/2025",
                    "data_acesso": "2026-12-06",
                    "link_oficial": "https://www.planalto.gov.br",
                    "resposta_autoral": "Resposta",
                    "status_validacao": "pendente_revisao",
                    "origem_registro": "usuario",
                }
            ],
            "decisoes": [],
            "diario_ia": [],
        }

    monkeypatch.setattr(repo, "carregar_sustentacao", _fake_sust)
    resp_sust = client.get("/sustentacao?dossie=D4&matriz=invalida")
    assert resp_sust.status_code == 200
    assert capturado_sust["matriz"] == "d4_p1"
    html_sust = resp_sust.get_data(as_text=True)
    assert "Sustentação do Dossiê 4" in html_sust
    assert "matrizes P1–P10" in html_sust
    assert "PR-01" in html_sust
    assert "Diário transparente de IA — Dossiê 4" in html_sust
    for i in range(1, 11):
        assert f"matriz=d4_p{i}" in html_sust

    # 3) /emissao/previa/<doc> resolve emissor_dossie4 mesmo quando sessao ativa e D1
    monkeypatch.setattr(
        emissor_dossie4,
        "html_documento",
        lambda doc, para_web=False: f"<html>D4_PREVIA:{doc}:{para_web}</html>",
    )
    resp_prev = client.get("/emissao/previa/d4_05_simulacao?dossie=D1")
    assert resp_prev.status_code == 200
    assert resp_prev.get_data(as_text=True) == "<html>D4_PREVIA:d4_05_simulacao:True</html>"
    assert client.get("/emissao/previa/d4_inexistente").status_code == 404

    # 4) /emissao/pacote.zip retorna nome correto para D4 e preserva D1, D2, D3
    fake_zip = tmp_path / "pacote.zip"
    fake_zip.write_bytes(b"PK\x05\x06" + b"\x00" * 18)
    for mod in (emissor_dossie1, emissor_dossie2, emissor_dossie3, emissor_dossie4):
        monkeypatch.setattr(mod, "compactar_pacote", lambda _p=fake_zip: _p)

    esperados_zip = {
        "D1": "Dossie1_PRISMA_JRNA.zip",
        "D2": "Dossie2_Rota_Sul_G07.zip",
        "D3": "Dossie3_Rota_Sul_G07.zip",
        "D4": "Dossie4_Rota_Sul_Meia_Ponte.zip",
    }
    for dossie, nome_zip in esperados_zip.items():
        r_zip = client.get(f"/emissao/pacote.zip?dossie={dossie}")
        assert r_zip.status_code == 200
        assert nome_zip in r_zip.headers.get("Content-Disposition", "")

    # 5) /emissao/planilha.xlsx?dossie=D4 usa conectar_pg + carregar_base + gravar_xlsx_bytes_d4
    import sistema.d4.base as d4_base
    import sistema.d4.planilha_d4 as d4_planilha
    import sistema.pg.db as pg_db

    passos_xlsx: list[str] = []

    @contextmanager
    def _fake_conectar_pg():
        passos_xlsx.append("conectar_pg")
        yield "FAKE_CONN"

    def _fake_carregar_base(conn: Any) -> dict[str, Any]:
        assert conn == "FAKE_CONN"
        passos_xlsx.append("carregar_base")
        return {"ok": True}

    def _fake_gravar_xlsx_bytes_d4(base: Any) -> bytes:
        assert base == {"ok": True}
        passos_xlsx.append("gravar_xlsx_bytes_d4")
        return b"PK\x03\x04FAKE_D4_XLSX"

    monkeypatch.setattr(pg_db, "conectar_pg", _fake_conectar_pg)
    monkeypatch.setattr(d4_base, "carregar_base", _fake_carregar_base)
    monkeypatch.setattr(d4_planilha, "gravar_xlsx_bytes_d4", _fake_gravar_xlsx_bytes_d4)

    r_xlsx = client.get("/emissao/planilha.xlsx?dossie=D4")
    assert r_xlsx.status_code == 200
    assert emissor_dossie4.XLSX_NOME in r_xlsx.headers.get("Content-Disposition", "")
    assert r_xlsx.data == b"PK\x03\x04FAKE_D4_XLSX"
    assert passos_xlsx == ["conectar_pg", "carregar_base", "gravar_xlsx_bytes_d4"]


def test_base_html_d4_isolado_e_d1_d2_d3_preservados() -> None:
    app = create_app()
    app.jinja_env.globals["progresso_estacoes"] = lambda: {}

    app.jinja_env.globals["dossie_ativo"] = lambda: "D4"
    with app.test_request_context("/"):
        html_d4 = app.jinja_env.get_template("base.html").render()
    assert "D4 · Reforma" in html_d4
    assert "Dossiê 4 (Rota Sul e Meia Ponte · Reforma)" in html_d4
    assert "Sustentação do Dossiê 4" in html_d4
    assert "Emissão Dossiê 4" in html_d4
    assert "Escopo: Dossiê 4 (Reforma Tributária)" in html_d4
    for rota in ("/cadastro", "/instrumentos", "/legalizacao", "/planejamento", "/onboarding", "/dp", "/folha", "/fiscal"):
        assert f'href="{rota}"' not in html_d4

    for cod, esperado in (
        ("D1", "Dossiê 1 (PRISMA JRNA)"),
        ("D2", "Dossiê 2 (Rota Sul)"),
        ("D3", "Dossiê 3 (Rota Sul · Fiscal)"),
    ):
        app.jinja_env.globals["dossie_ativo"] = lambda _c=cod: _c
        with app.test_request_context("/"):
            rendered = app.jinja_env.get_template("base.html").render()
        assert esperado in rendered
        assert "D4 · Reforma" in rendered
