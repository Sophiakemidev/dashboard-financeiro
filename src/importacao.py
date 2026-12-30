from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

COLUNAS = ["data", "tipo", "valor", "saldo_apos", "descricao", "conta"]

SINONIMOS = {
    "data": "data",
    "tipo": "tipo",
    "valor": "valor",
    "saldo_apos": "saldo_apos",
    "saldo apos": "saldo_apos",
    "descricao": "descricao",
    "conta": "conta",
}


def _normalizar_cabecalho(nome: str) -> str:
    sem_acento = nome.strip().lower().translate(str.maketrans("áâãéêíóôõúç", "aaaeeiooouc"))
    return SINONIMOS.get(sem_acento, sem_acento)


def ler_arquivo(caminho: Path) -> pd.DataFrame:
    amostra = caminho.read_text(encoding="utf-8")[:2048]
    separador = csv.Sniffer().sniff(amostra, delimiters=",;").delimiter
    df = pd.read_csv(caminho, sep=separador, dtype=str, keep_default_na=False, skip_blank_lines=True)
    df.columns = [_normalizar_cabecalho(c) for c in df.columns]
    faltando = set(COLUNAS) - set(df.columns)
    if faltando:
        raise ValueError(f"{caminho.name}: colunas ausentes {sorted(faltando)}")
    df = df[COLUNAS].copy()
    df["arquivo"] = caminho.name
    df["linha_no_arquivo"] = range(2, len(df) + 2)
    return df


def importar_pasta(pasta: Path) -> pd.DataFrame:
    arquivos = sorted(pasta.glob("*.csv"))
    if not arquivos:
        raise FileNotFoundError(f"Nenhum CSV encontrado em {pasta}")
    return pd.concat([ler_arquivo(a) for a in arquivos], ignore_index=True)
