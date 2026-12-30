from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

import pandas as pd

TIPOS = {
    "deposito": "DEPOSITO",
    "saque": "SAQUE",
    "transferencia_enviada": "TRANSFERENCIA_ENVIADA",
    "transferencia enviada": "TRANSFERENCIA_ENVIADA",
    "transferencia_recebida": "TRANSFERENCIA_RECEBIDA",
    "transferencia recebida": "TRANSFERENCIA_RECEBIDA",
}
ENTRADAS = {"DEPOSITO", "TRANSFERENCIA_RECEBIDA"}


@dataclass
class Relatorio:

    linhas_lidas: int = 0
    invalidas: list[dict] = field(default_factory=list)
    duplicadas: int = 0
    descricoes_vazias: int = 0
    formatos_de_data: dict[str, int] = field(default_factory=dict)
    inconsistencias_de_saldo: int = 0
    descricoes_padronizadas: int = 0

    @property
    def linhas_validas(self) -> int:
        return self.linhas_lidas - len(self.invalidas) - self.duplicadas


def sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def normalizar_texto(texto: str) -> str:
    limpo = re.sub(r"\s+", " ", texto or "").strip()
    limpo = re.sub(r"\s*-\s*", " - ", limpo)
    return limpo


MINUSCULAS = {"a", "as", "o", "os", "e", "de", "da", "das", "do", "dos", "em", "na", "no", "para", "com"}


def capitalizar(texto: str) -> str:
    palavras = texto.lower().split(" ")
    return " ".join(p if (i and p in MINUSCULAS) else p[:1].upper() + p[1:] for i, p in enumerate(palavras))


def grafia_mais_comum(grafias: pd.Series) -> str:
    mistas = grafias[grafias.map(lambda g: g != g.upper() and g != g.lower())]
    if mistas.empty:
        return capitalizar(grafias.iloc[0]) if grafias.iloc[0] else ""
    contagem = mistas.value_counts()
    maximo = contagem.max()
    candidatas = [g for g, n in contagem.items() if n == maximo]
    return max(candidatas, key=lambda g: (g != sem_acento(g), g))


def converter_valor(texto: str) -> float | None:
    t = (texto or "").replace("R$", "").replace(" ", "").strip()
    if not t:
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    if not re.fullmatch(r"-?\d+(\.\d{1,2})?", t):
        return None
    return round(float(t), 2)


PADROES_DATA = [
    ("iso_com_fuso", r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$", "%Y-%m-%dT%H:%M:%S%z"),
    ("dd/mm/aaaa", r"^\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}$", "%d/%m/%Y %H:%M:%S"),
    ("iso_sem_fuso", r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$", "%Y-%m-%d %H:%M:%S"),
]


def converter_data(texto: str) -> tuple[pd.Timestamp | None, str | None]:
    t = (texto or "").strip()
    for nome, padrao, formato in PADROES_DATA:
        if re.match(padrao, t):
            data = pd.to_datetime(t, format=formato)
            if data.tzinfo is not None:
                data = data.tz_convert("America/Sao_Paulo").tz_localize(None)
            return data, nome
    return None, None


def limpar(bruto: pd.DataFrame) -> tuple[pd.DataFrame, Relatorio]:
    rel = Relatorio(linhas_lidas=len(bruto))
    registros = []

    for linha in bruto.itertuples(index=False):
        data, formato = converter_data(linha.data)
        tipo = TIPOS.get(sem_acento(linha.tipo.strip().lower()))
        valor = converter_valor(linha.valor)
        saldo = converter_valor(linha.saldo_apos)
        problemas = [
            nome
            for nome, ok in [("data", data is not None), ("tipo", tipo is not None), ("valor", valor is not None and valor > 0), ("saldo", saldo is not None)]
            if not ok
        ]
        if problemas:
            rel.invalidas.append({"arquivo": linha.arquivo, "linha": linha.linha_no_arquivo, "problemas": problemas})
            continue
        rel.formatos_de_data[formato] = rel.formatos_de_data.get(formato, 0) + 1
        descricao = normalizar_texto(linha.descricao)
        if not descricao:
            rel.descricoes_vazias += 1
        registros.append(
            {
                "data": data,
                "tipo": tipo,
                "valor": valor,
                "saldo_apos": saldo,
                "descricao": descricao,
                "conta": linha.conta.strip(),
                "arquivo": linha.arquivo,
            }
        )

    df = pd.DataFrame(registros)

    df["_desc_chave"] = df["descricao"].map(lambda d: sem_acento(d).lower())
    df["descricao"] = df.groupby("_desc_chave")["descricao"].transform(grafia_mais_comum)
    rel.descricoes_padronizadas = int((df["descricao"] != pd.Series([r["descricao"] for r in registros])).sum())

    chave = ["data", "tipo", "valor", "saldo_apos", "conta"]
    antes = len(df)
    df = df.drop_duplicates(subset=chave + ["_desc_chave"], keep="first").drop(columns="_desc_chave")
    rel.duplicadas = antes - len(df)

    df = df.sort_values(["conta", "data"], kind="stable").reset_index(drop=True)
    df["sinal"] = df["tipo"].map(lambda t: 1 if t in ENTRADAS else -1)
    df["valor_com_sinal"] = (df["valor"] * df["sinal"]).round(2)

    esperado = (df.groupby("conta")["saldo_apos"].shift(1) + df["valor_com_sinal"]).round(2)
    df["saldo_confere"] = esperado.isna() | (esperado == df["saldo_apos"])
    rel.inconsistencias_de_saldo = int((~df["saldo_confere"]).sum())
    return df, rel
