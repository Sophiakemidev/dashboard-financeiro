from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.limpeza import sem_acento

RECEITA, DESPESA, INVESTIMENTO = "Receita", "Despesa", "Investimento"


@dataclass(frozen=True)
class Regra:
    categoria: str
    grupo: str
    palavras: tuple[str, ...]
    tipos: tuple[str, ...] = ()


REGRAS: list[Regra] = [
    Regra("Investimentos", INVESTIMENTO, ("aplicacao", "resgate", "poupanca")),
    Regra("Salário", RECEITA, ("salario",), ("TRANSFERENCIA_RECEBIDA", "DEPOSITO")),
    Regra("Renda extra", RECEITA, ("freelance",), ("TRANSFERENCIA_RECEBIDA",)),
    Regra("Moradia", DESPESA, ("aluguel", "condominio", "iptu")),
    Regra("Contas da casa", DESPESA, ("energia", "agua", "internet", "celular", "luz paulista", "saneamento")),
    Regra("Mercado", DESPESA, ("mercado", "supermercado", "hortifruti")),
    Regra("Alimentação", DESPESA, ("delivery", "restaurante", "padaria", "cafe", "lanchonete")),
    Regra("Transporte", DESPESA, ("corrida", "vaicar", "bilhete unico", "posto", "combustivel")),
    Regra("Saúde", DESPESA, ("farmacia", "clinica", "consulta", "drogaria")),
    Regra("Lazer e assinaturas", DESPESA, ("streamflix", "musica ja", "cinema", "show", "ingresso")),
    Regra("Educação", DESPESA, ("curso", "livraria", "academia dev")),
    Regra("Viagem", DESPESA, ("passagem", "hospedagem", "pousada", "hotel")),
    Regra("Compras", DESPESA, ("loja", "eletronicos", "black friday")),
    Regra("Saque", DESPESA, ("saque",)),
]

OUTRAS_RECEITAS = ("Outras receitas", RECEITA)
TRANSFERENCIAS = ("Transferências a pessoas", DESPESA)
OUTROS = ("Outros", DESPESA)


def classificar(descricao: str, tipo: str) -> tuple[str, str]:
    texto = sem_acento(descricao or "").lower()
    for regra in REGRAS:
        if regra.tipos and tipo not in regra.tipos:
            continue
        if any(p in texto for p in regra.palavras):
            return regra.categoria, regra.grupo
    if tipo == "SAQUE":
        return "Saque", DESPESA
    if tipo in ("TRANSFERENCIA_RECEBIDA", "DEPOSITO"):
        return OUTRAS_RECEITAS
    if texto.startswith("pix"):
        return TRANSFERENCIAS
    return OUTROS


def aplicar(df: pd.DataFrame) -> pd.DataFrame:
    resultado = df.copy()
    pares = [classificar(d, t) for d, t in zip(resultado["descricao"], resultado["tipo"])]
    resultado["categoria"] = [c for c, _ in pares]
    resultado["grupo"] = [g for _, g in pares]
    return resultado
