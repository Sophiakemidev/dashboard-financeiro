import pandas as pd
import pytest

from src.limpeza import converter_data, converter_valor, grafia_mais_comum, limpar, normalizar_texto


@pytest.mark.parametrize(
    "texto, esperado",
    [("1234.56", 1234.56), ("1.234,56", 1234.56), ("R$ 1.234,56", 1234.56), ("74,5", 74.5), ("0,99", 0.99), ("", None), ("erro", None), ("12,345", None)],
)
def test_converter_valor(texto, esperado):
    assert converter_valor(texto) == esperado


def test_converter_data_entende_os_tres_formatos_e_converte_para_brasilia():
    assert converter_data("2026-01-05T09:30:00-03:00") == (pd.Timestamp("2026-01-05 09:30:00"), "iso_com_fuso")
    assert converter_data("2026-01-05T12:30:00+00:00")[0] == pd.Timestamp("2026-01-05 09:30:00")
    assert converter_data("05/01/2026 09:30:00") == (pd.Timestamp("2026-01-05 09:30:00"), "dd/mm/aaaa")
    assert converter_data("2026-01-05 09:30:00") == (pd.Timestamp("2026-01-05 09:30:00"), "iso_sem_fuso")
    assert converter_data("ontem") == (None, None)


def test_normalizar_texto():
    assert normalizar_texto("  Pix  -  Bruno   Lima ") == "Pix - Bruno Lima"
    assert normalizar_texto("") == ""


def test_grafia_so_em_maiusculas_e_capitalizada():
    assert grafia_mais_comum(pd.Series(["PASSAGEM - VOE BRASIL"])) == "Passagem - Voe Brasil"
    assert grafia_mais_comum(pd.Series(["PADARIA PÃO QUENTE", "PADARIA PÃO QUENTE", "Padaria Pão Quente"])) == "Padaria Pão Quente"
    assert grafia_mais_comum(pd.Series(["consulta da clínica"])) == "Consulta da Clínica"


def test_grafia_mais_comum_prefere_a_mais_frequente_e_no_empate_a_acentuada():
    assert grafia_mais_comum(pd.Series(["PADARIA", "Padaria", "Padaria"])) == "Padaria"
    assert grafia_mais_comum(pd.Series(["Farmacia Bem", "Farmácia Bem"])) == "Farmácia Bem"


def bruto(linhas):
    df = pd.DataFrame(linhas, columns=["data", "tipo", "valor", "saldo_apos", "descricao", "conta"])
    df["arquivo"] = "teste.csv"
    df["linha_no_arquivo"] = range(2, len(df) + 2)
    return df


def test_remove_duplicadas_de_exportacoes_sobrepostas_mas_mantem_compras_iguais_legitimas():
    df, rel = limpar(
        bruto(
            [
                ["2026-01-01 10:00:00", "TRANSFERENCIA_RECEBIDA", "100.00", "100.00", "Pix recebido", "1"],
                ["2026-01-02 10:00:00", "TRANSFERENCIA_ENVIADA", "10.00", "90.00", "Café", "1"],
                ["02/01/2026 10:00:00", "Transferência enviada", "10,00", "90,00", "CAFÉ", "1"],
                ["2026-01-02 10:00:00", "TRANSFERENCIA_ENVIADA", "10.00", "80.00", "Café", "1"],
            ]
        )
    )
    assert rel.duplicadas == 1
    assert len(df) == 3
    assert rel.inconsistencias_de_saldo == 0


def test_linhas_invalidas_sao_removidas_e_reportadas_com_o_motivo():
    df, rel = limpar(
        bruto(
            [
                ["2026-01-01 10:00:00", "DEPOSITO", "50.00", "50.00", "Depósito", "1"],
                ["2026-01-01 11:00:00", "TRANSFERENCIA_ENVIADA", "erro", "", "Linha corrompida", "1"],
                ["data ruim", "PAGAMENTO", "5.00", "45.00", "x", "1"],
            ]
        )
    )
    assert len(df) == 1
    assert [i["problemas"] for i in rel.invalidas] == [["valor", "saldo"], ["data", "tipo"]]


def test_detecta_saldo_que_nao_fecha():
    _, rel = limpar(
        bruto(
            [
                ["2026-01-01 10:00:00", "DEPOSITO", "50.00", "50.00", "Depósito", "1"],
                ["2026-01-02 10:00:00", "SAQUE", "10.00", "45.00", "Saque", "1"],
            ]
        )
    )
    assert rel.inconsistencias_de_saldo == 1
