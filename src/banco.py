from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
VIEWS = RAIZ / "sql" / "views.sql"


def centavos(serie: pd.Series) -> pd.Series:
    return (serie * 100).round().astype("int64")


def carregar(df: pd.DataFrame, caminho: Path) -> sqlite3.Connection:
    caminho.unlink(missing_ok=True)
    con = sqlite3.connect(caminho)
    con.execute(
        """
        CREATE TABLE transacoes (
            id                        INTEGER PRIMARY KEY,
            data                      TEXT    NOT NULL,
            mes                       TEXT    NOT NULL,
            conta                     TEXT    NOT NULL,
            tipo                      TEXT    NOT NULL,
            descricao                 TEXT    NOT NULL,
            categoria                 TEXT    NOT NULL,
            grupo                     TEXT    NOT NULL CHECK (grupo IN ('Receita', 'Despesa', 'Investimento')),
            valor_centavos            INTEGER NOT NULL CHECK (valor_centavos > 0),
            valor_com_sinal_centavos  INTEGER NOT NULL,
            saldo_apos_centavos       INTEGER NOT NULL
        )
        """
    )
    tabela = pd.DataFrame(
        {
            "data": df["data"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            "mes": df["data"].dt.strftime("%Y-%m"),
            "conta": df["conta"],
            "tipo": df["tipo"],
            "descricao": df["descricao"],
            "categoria": df["categoria"],
            "grupo": df["grupo"],
            "valor_centavos": centavos(df["valor"]),
            "valor_com_sinal_centavos": centavos(df["valor_com_sinal"]),
            "saldo_apos_centavos": centavos(df["saldo_apos"]),
        }
    )
    tabela.to_sql("transacoes", con, if_exists="append", index=False)
    con.executescript(VIEWS.read_text(encoding="utf-8"))
    con.commit()
    return con


def consultar(con: sqlite3.Connection, sql: str, parametros: tuple = ()) -> list[dict]:
    con.row_factory = sqlite3.Row
    return [dict(linha) for linha in con.execute(sql, parametros)]
