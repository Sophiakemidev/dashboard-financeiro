from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

from src.banco import consultar
from src.limpeza import Relatorio


def dados_dashboard(con: sqlite3.Connection, rel: Relatorio) -> dict:
    return {
        "titular": "Ana Souza (cliente fictícia)",
        "conta": "10000001",
        "mensal": consultar(con, "SELECT mes, receitas, despesas, resultado, investido, saldo_final FROM vw_resumo_mensal"),
        "categorias_mes": consultar(con, "SELECT mes, grupo, categoria, total, transacoes FROM vw_gastos_categoria_mes"),
        "transacoes": consultar(
            con,
            """SELECT data, mes, descricao, categoria, grupo, valor_com_sinal_centavos / 100.0 AS valor
               FROM transacoes ORDER BY data DESC, id DESC""",
        ),
        "qualidade": {
            "linhas_lidas": rel.linhas_lidas,
            "linhas_validas": rel.linhas_validas,
            "duplicadas_removidas": rel.duplicadas,
            "invalidas_removidas": len(rel.invalidas),
            "descricoes_vazias": rel.descricoes_vazias,
            "descricoes_padronizadas": rel.descricoes_padronizadas,
            "formatos_de_data": dict(sorted(rel.formatos_de_data.items())),
            "inconsistencias_de_saldo": rel.inconsistencias_de_saldo,
        },
    }


def gravar_dashboard(dados: dict, caminho: Path) -> None:
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def gravar_powerbi(con: sqlite3.Connection, pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    opcoes = {"sep": ";", "decimal": ",", "float_format": "%.2f", "index": False, "encoding": "utf-8-sig"}

    fato = pd.read_sql_query(
        """SELECT id, data, substr(data, 1, 10) AS dia, mes, tipo, descricao, categoria, grupo,
                  valor_centavos / 100.0 AS valor,
                  valor_com_sinal_centavos / 100.0 AS valor_com_sinal,
                  saldo_apos_centavos / 100.0 AS saldo_apos
           FROM transacoes ORDER BY data, id""",
        con,
    )
    fato.to_csv(pasta / "fato_transacoes.csv", **opcoes)

    datas = pd.date_range(fato["data"].min()[:10], fato["data"].max()[:10], freq="D")
    nomes_meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    pd.DataFrame(
        {
            "data": datas.strftime("%Y-%m-%d"),
            "ano": datas.year,
            "mes_numero": datas.month,
            "mes": datas.strftime("%Y-%m"),
            "mes_nome": [f"{nomes_meses[d.month - 1]}/{d.year}" for d in datas],
            "trimestre": "T" + ((datas.month - 1) // 3 + 1).astype(str),
            "dia_semana": datas.day_of_week + 1,
        }
    ).to_csv(pasta / "dim_calendario.csv", **opcoes)

    pd.read_sql_query(
        "SELECT DISTINCT categoria, grupo FROM transacoes ORDER BY grupo, categoria", con
    ).to_csv(pasta / "dim_categorias.csv", **opcoes)

    pd.read_sql_query("SELECT mes, receitas, despesas, resultado, investido, saldo_final FROM vw_resumo_mensal", con).to_csv(
        pasta / "conferencia_resumo_mensal.csv", **opcoes
    )
