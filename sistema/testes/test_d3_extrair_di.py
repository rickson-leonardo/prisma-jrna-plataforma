"""Testes puros do extrator de Extrato-DI e gerador SQL (D3 · F5)."""

from __future__ import annotations

import pytest

from sistema.erp.extrair_di import gerar_sql, ler_di_texto

_TEXTO_DI_SINTETICO = """\
EXTRATO DA DECLARAÇÃO DE IMPORTAÇÃO
Nº DA DI (FICTÍCIA)
26/0001505-3
DATA DE REGISTRO
13/02/2026
VALOR ADUANEIRO (R$)
R$ 263.929,27
ADIÇÕES E TRIBUTOS
Adição
NCM / descrição
Valor aduaneiro
II
IPI
PIS-Imp. (2,00%)
COFINS-Imp. (9,50%)
001
NCM 4011.40.00 – pneus novos de borracha para motocicletas
II 14,40% – IPI 15,00%
231.338,22
33.312,70
39.697,64
4.626,76
21.977,13
002
NCM 4013.90.00 – câmaras de ar de borracha (motocicletas)
II 16,00% – IPI 9,75%
32.591,05
5.214,57
3.686,05
651,82
3.096,15
TOTAIS
263.929,27
38.527,27
43.383,69
5.278,58
25.073,28
DÉBITO EM CONTA – TRIBUTOS FEDERAIS E TAXA
Taxa de utilização do Siscomex (DI + 2 adições – valores didáticos)
291,62
"""


def test_ler_di_texto_duas_adicoes_e_aliquotas() -> None:
    di = ler_di_texto(_TEXTO_DI_SINTETICO)

    assert di["numero_di"] == "26/0001505-3"
    assert di["pis_micro"] == 20_000
    assert di["cofins_micro"] == 95_000
    assert di["siscomex_centavos"] == 29_162

    assert len(di["adicoes"]) == 2
    ad1, ad2 = di["adicoes"]
    assert ad1 == {
        "numero_adicao": "001",
        "ncm": "4011.40.00",
        "descricao": "pneus novos de borracha para motocicletas",
        "ii_micro": 144_000,
        "ipi_micro": 150_000,
        "valor_aduaneiro_centavos": 23_133_822,
        "ii_centavos": 3_331_270,
        "ipi_centavos": 3_969_764,
        "pis_imp_centavos": 462_676,
        "cofins_imp_centavos": 2_197_713,
    }
    assert ad2 == {
        "numero_adicao": "002",
        "ncm": "4013.90.00",
        "descricao": "câmaras de ar de borracha (motocicletas)",
        "ii_micro": 160_000,
        "ipi_micro": 97_500,
        "valor_aduaneiro_centavos": 3_259_105,
        "ii_centavos": 521_457,
        "ipi_centavos": 368_605,
        "pis_imp_centavos": 65_182,
        "cofins_imp_centavos": 309_615,
    }
    assert di["totais"] == {
        "valor_aduaneiro_centavos": 26_392_927,
        "ii_centavos": 3_852_727,
        "ipi_centavos": 4_338_369,
        "pis_imp_centavos": 527_858,
        "cofins_imp_centavos": 2_507_328,
    }


def test_ler_di_texto_aceita_ponto_medio_nas_aliquotas() -> None:
    texto_ponto_medio = _TEXTO_DI_SINTETICO.replace(" – IPI ", " · IPI ")
    di = ler_di_texto(texto_ponto_medio)
    assert di["adicoes"][0]["ii_micro"] == 144_000
    assert di["adicoes"][1]["ipi_micro"] == 97_500


def test_ler_di_texto_divergencia_totais_levanta_value_error() -> None:
    texto_divergente = _TEXTO_DI_SINTETICO.replace("38.527,27", "38.527,28", 1)
    with pytest.raises(ValueError) as exc_info:
        ler_di_texto(texto_divergente)
    msg = str(exc_info.value)
    assert "26/0001505-3" in msg
    assert "ii_centavos" in msg


def test_gerar_sql_transacao_delete_dois_inserts_e_sem_update_di() -> None:
    di = ler_di_texto(_TEXTO_DI_SINTETICO)
    di["arquivo"] = "G021_2026-02-13_DI423697_01_Extrato-DI.pdf"
    sql = gerar_sql([di])

    assert "BEGIN;" in sql
    assert "COMMIT;" in sql
    assert "G021_2026-02-13_DI423697_01_Extrato-DI.pdf" in sql
    assert sql.count("DELETE FROM erp.di_adicao") == 1
    assert sql.count("INSERT INTO erp.di_adicao") == 2
    assert "'nrm:di_ad:pdf:26/0001505-3:001'" in sql
    assert "'nrm:di_ad:pdf:26/0001505-3:002'" in sql
    assert "UPDATE erp.di " not in sql
    assert "PIS-Imp. 2,00%" in sql
    assert "COFINS-Imp. 9,50%" in sql
    assert "II 14,40%" in sql
    assert "IPI 9,75%" in sql
    assert "FROM erp.di_adicao a" in sql
