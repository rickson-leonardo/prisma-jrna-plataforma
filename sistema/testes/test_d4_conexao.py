import pytest

from sistema.d4.conexao import validar_url_caixa


def test_aceita_so_a_caixa_local():
    validar_url_caixa("postgresql://u:s@localhost:5432/lab_d4_caixa")


@pytest.mark.parametrize("url", [
    "postgresql://u:s@db.qyuocganeujiitakpgqp.supabase.co:5432/postgres",
    "postgresql://u:s@aws-0-sa-east-1.pooler.supabase.com:5432/postgres",
    "postgresql://u:s@localhost:5432/lab_contabil",
])
def test_recusa_supabase_e_outros_bancos(url):
    with pytest.raises(RuntimeError):
        validar_url_caixa(url)
