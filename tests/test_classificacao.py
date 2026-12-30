import pytest

from src.classificacao import classificar


@pytest.mark.parametrize(
    "descricao, tipo, esperado",
    [
        ("Salário - Tech Solutions Ltda", "TRANSFERENCIA_RECEBIDA", ("Salário", "Receita")),
        ("13º SALARIO - 1ª parcela", "TRANSFERENCIA_RECEBIDA", ("Salário", "Receita")),
        ("Pix recebido - Projeto freelance", "TRANSFERENCIA_RECEBIDA", ("Renda extra", "Receita")),
        ("Aluguel - Imobiliária Lar Feliz", "TRANSFERENCIA_ENVIADA", ("Moradia", "Despesa")),
        ("hortifruti da vila", "TRANSFERENCIA_ENVIADA", ("Mercado", "Despesa")),
        ("Farmacia Bem Estar", "TRANSFERENCIA_ENVIADA", ("Saúde", "Despesa")),
        ("Aplicação - Poupança", "TRANSFERENCIA_ENVIADA", ("Investimentos", "Investimento")),
        ("Resgate - Poupança", "TRANSFERENCIA_RECEBIDA", ("Investimentos", "Investimento")),
        ("Pix - Bruno Lima", "TRANSFERENCIA_ENVIADA", ("Transferências a pessoas", "Despesa")),
        ("Pix recebido - Bruno Lima", "TRANSFERENCIA_RECEBIDA", ("Outras receitas", "Receita")),
        ("", "SAQUE", ("Saque", "Despesa")),
        ("", "TRANSFERENCIA_ENVIADA", ("Outros", "Despesa")),
    ],
)
def test_classificar(descricao, tipo, esperado):
    assert classificar(descricao, tipo) == esperado


def test_salario_so_conta_como_receita_quando_entra_dinheiro():
    assert classificar("Salário da diarista", "TRANSFERENCIA_ENVIADA")[1] == "Despesa"
