"""Nome de arquivo do acervo D4 -> (modelo, prefixo do estabelecimento, data, doc_ref). Teste puro."""
from sistema.extracao.motor import parse_nome_arquivo_d4


def test_nfe_de_venda_de_goiania_vai_para_a_meia_ponte() -> None:
    # As NF-e "NFnnnn_" ficam em Goiania_PDFs_individuais; antes caiam na Rota Sul (erro E-01 do D3).
    assert parse_nome_arquivo_d4("NF3181_2026-01-05_NF3181_01_NFe-3181.pdf") == ("NFe", "G", "2026-01-05", "NF3181")


def test_prefixos_m_f_g_continuam_iguais() -> None:
    assert parse_nome_arquivo_d4("G001_2026-01-02_PIX657942_01_NFe-compra-41237.pdf")[1] == "G"
    assert parse_nome_arquivo_d4("M01_2025-01-04_TRF106997_01_NFe-1243.pdf")[1] == "M"
    assert parse_nome_arquivo_d4("F01_2025-01-02_BOL005_01_Boleto-aluguel.pdf")[1] == "F"
