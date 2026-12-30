import json

import pandas as pd
import pytest

from src import gerar_dados
from src.banco import consultar
from src.pipeline import RAIZ, executar


@pytest.fixture(scope="module")
def resultado(tmp_path_factory):
    saida = tmp_path_factory.mktemp("saida")
    painel = saida / "dados.json"
    tratado, rel, con = executar(RAIZ / "dados" / "brutos", saida, painel)
    return tratado, rel, con, json.loads(painel.read_text(encoding="utf-8")), saida


def test_nenhuma_transacao_se_perde_nem_sobra(resultado):
    tratado, rel, *_ = resultado
    assert len(tratado) == len(gerar_dados.simular()) == rel.linhas_validas
    assert rel.duplicadas == 16 and len(rel.invalidas) == 3


def test_saldo_calculado_em_sql_bate_com_o_saldo_do_banco_em_todos_os_meses(resultado):
    _, rel, con, *_ = resultado
    meses = consultar(con, "SELECT mes, saldo_final, saldo_informado_pelo_banco FROM vw_resumo_mensal")
    assert len(meses) == 12
    assert all(m["saldo_final"] == m["saldo_informado_pelo_banco"] for m in meses)
    assert rel.inconsistencias_de_saldo == 0


def test_resumo_mensal_pandas_igual_sql_igual_dashboard(resultado):
    tratado, _, con, painel, _ = resultado
    tratado = tratado.assign(mes=tratado["data"].dt.strftime("%Y-%m"))
    pandas_mes = (
        tratado.pivot_table(index="mes", columns="grupo", values="valor", aggfunc="sum", fill_value=0).round(2)
    )
    sql = {m["mes"]: m for m in consultar(con, "SELECT * FROM vw_resumo_mensal")}
    json_mes = {m["mes"]: m for m in painel["mensal"]}

    for mes, linha in pandas_mes.iterrows():
        assert sql[mes]["receitas"] == pytest.approx(linha["Receita"], abs=0.001) == json_mes[mes]["receitas"]
        assert sql[mes]["despesas"] == pytest.approx(linha["Despesa"], abs=0.001) == json_mes[mes]["despesas"]


def test_gastos_por_categoria_pandas_igual_sql_igual_dashboard(resultado):
    tratado, _, con, painel, _ = resultado
    pandas_cat = tratado[tratado["grupo"] == "Despesa"].groupby("categoria")["valor"].sum().round(2)
    sql_cat = {
        r["categoria"]: r["total"]
        for r in consultar(con, "SELECT categoria, ROUND(SUM(total), 2) AS total FROM vw_gastos_categoria_mes WHERE grupo = 'Despesa' GROUP BY categoria")
    }
    json_cat = pd.DataFrame(painel["categorias_mes"]).query("grupo == 'Despesa'").groupby("categoria")["total"].sum().round(2)

    assert set(pandas_cat.index) == set(sql_cat) == set(json_cat.index)
    for categoria, total in pandas_cat.items():
        assert sql_cat[categoria] == pytest.approx(total, abs=0.001)
        assert json_cat[categoria] == pytest.approx(total, abs=0.001)


def test_comparacao_entre_meses_igual_ao_pandas(resultado):
    tratado, _, con, *_ = resultado
    despesas = tratado[tratado["grupo"] == "Despesa"].groupby(tratado["data"].dt.strftime("%Y-%m"))["valor"].sum()
    esperado = (despesas.pct_change() * 100).round(1)
    sql = {r["mes"]: r["variacao_despesas_pct"] for r in consultar(con, "SELECT mes, variacao_despesas_pct FROM vw_comparacao_mensal")}
    assert sql["2026-01"] is None
    for mes, variacao in esperado.dropna().items():
        assert sql[mes] == pytest.approx(variacao, abs=0.051)


def test_arquivo_de_conferencia_do_powerbi_bate_com_o_sql(resultado):
    *_, con, _, saida = resultado
    conferencia = pd.read_csv(saida / "powerbi" / "conferencia_resumo_mensal.csv", sep=";", decimal=",")
    fato = pd.read_csv(saida / "powerbi" / "fato_transacoes.csv", sep=";", decimal=",")
    indicadores = consultar(con, "SELECT receitas, despesas FROM vw_indicadores")[0]
    assert conferencia["receitas"].sum() == pytest.approx(indicadores["receitas"])
    assert fato.loc[fato["grupo"] == "Despesa", "valor"].sum() == pytest.approx(indicadores["despesas"])


def test_dados_do_dashboard_publicado_estao_atualizados(resultado):
    *_, painel, _ = resultado
    publicado = json.loads((RAIZ / "dashboard" / "dados.json").read_text(encoding="utf-8"))
    assert publicado == painel, "Rode `python -m src.pipeline` para atualizar dashboard/dados.json"
