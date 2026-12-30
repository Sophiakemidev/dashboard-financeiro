from __future__ import annotations

import calendar
import csv
import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "dados" / "brutos"
ANO = 2026
CONTA = "10000001"
SALDO_INICIAL = Decimal("1250.00")
ENTRADAS = {"DEPOSITO", "TRANSFERENCIA_RECEBIDA"}


@dataclass
class Movimento:
    quando: datetime
    tipo: str
    valor: Decimal
    descricao: str
    saldo_apos: Decimal = Decimal("0")


def reais(valor: float) -> Decimal:
    return Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def quinto_dia_util(ano: int, mes: int) -> date:
    dia, uteis = date(ano, mes, 1), 0
    while True:
        if dia.weekday() < 5:
            uteis += 1
            if uteis == 5:
                return dia
        dia += timedelta(days=1)


def planejar_mes(r: random.Random, mes: int) -> list[tuple[date, str, Decimal, str]]:
    ultimo = calendar.monthrange(ANO, mes)[1]
    dia = lambda d: date(ANO, mes, min(d, ultimo))
    aleatorio = lambda: date(ANO, mes, r.randint(1, ultimo))
    ev: list[tuple[date, str, Decimal, str]] = []

    salario = 4800.00 if mes < 7 else 5150.00
    ev.append((quinto_dia_util(ANO, mes), "TRANSFERENCIA_RECEBIDA", reais(salario), "Salário - Tech Solutions Ltda"))
    if mes == 11:
        ev.append((dia(30), "TRANSFERENCIA_RECEBIDA", reais(2575.00), "13º salário - 1ª parcela - Tech Solutions Ltda"))
    if mes == 12:
        ev.append((dia(18), "TRANSFERENCIA_RECEBIDA", reais(2575.00), "13º salário - 2ª parcela - Tech Solutions Ltda"))
    if mes in (3, 6, 9, 10):
        ev.append((aleatorio(), "TRANSFERENCIA_RECEBIDA", reais(r.choice([650, 900, 1200, 1500])), "Pix recebido - Projeto freelance"))
    if r.random() < 0.5:
        ev.append((aleatorio(), "TRANSFERENCIA_RECEBIDA", reais(r.uniform(20, 90)), "Pix recebido - Bruno Lima"))
    if mes == 1:
        ev.append((dia(2), "DEPOSITO", reais(300.00), "Depósito em dinheiro"))

    ev.append((dia(10), "TRANSFERENCIA_ENVIADA", reais(1650.00), "Aluguel - Imobiliária Lar Feliz"))
    energia = r.uniform(170, 230) if mes in (1, 2, 3, 12) else r.uniform(110, 160)
    ev.append((dia(15), "TRANSFERENCIA_ENVIADA", reais(energia), "Energia - Luz Paulista"))
    ev.append((dia(18), "TRANSFERENCIA_ENVIADA", reais(r.uniform(58, 92)), "Água - Saneamento SP"))
    ev.append((dia(12), "TRANSFERENCIA_ENVIADA", reais(109.90), "Internet - NetFibra"))
    ev.append((dia(20), "TRANSFERENCIA_ENVIADA", reais(59.90), "Celular - Fala Mais"))

    ev.append((dia(8), "TRANSFERENCIA_ENVIADA", reais(39.90), "Assinatura StreamFlix"))
    ev.append((dia(9), "TRANSFERENCIA_ENVIADA", reais(21.90), "Assinatura Musica Já"))
    if mes >= 3:
        ev.append((dia(3), "TRANSFERENCIA_ENVIADA", reais(89.90), "Curso online - Academia Dev"))

    festas = 1.35 if mes == 12 else 1.0
    variaveis = [
        (r.randint(5, 7), (40, 260), ["Mercado Bom Preço", "Supermercado Central", "Hortifruti da Vila"]),
        (int(r.randint(6, 10) * festas), (16, 85), ["Delivery Já", "Restaurante Sabor Caseiro", "Padaria Pão Quente", "Café Grão Fino"]),
        (r.randint(4, 8), (14, 42), ["Corrida - VaiCar"]),
        (r.randint(1, 2), (100, 100), ["Recarga Bilhete Único"]),
        (r.randint(1, 3), (22, 140), ["Farmácia Bem Estar"]),
        (r.randint(0, 2), (38, 76), ["Cinema Estação"]),
        (r.randint(0, 2), (20, 180), ["Pix - Bruno Lima"]),
    ]
    for qtd, (minimo, maximo), lojas in variaveis:
        for _ in range(qtd):
            ev.append((aleatorio(), "TRANSFERENCIA_ENVIADA", reais(r.uniform(minimo, maximo)), r.choice(lojas)))

    if mes in (2, 6, 10):
        ev.append((aleatorio(), "TRANSFERENCIA_ENVIADA", reais(250.00), "Consulta - Clínica Vida"))
    if r.random() < 0.45:
        ev.append((aleatorio(), "TRANSFERENCIA_ENVIADA", reais(r.uniform(60, 220)), r.choice(["Loja Moda Viva", "Livraria Saber"])))
    if mes == 11:
        ev.append((dia(27), "TRANSFERENCIA_ENVIADA", reais(899.00), "Eletrônicos Center - Black Friday"))
        ev.append((dia(28), "TRANSFERENCIA_ENVIADA", reais(r.uniform(150, 280)), "Loja Moda Viva"))
    if mes == 12:
        for loja in ["Loja Moda Viva", "Livraria Saber", "Eletrônicos Center"]:
            ev.append((dia(r.randint(10, 23)), "TRANSFERENCIA_ENVIADA", reais(r.uniform(90, 420)), loja))
    if mes == 7:
        ev.append((dia(14), "TRANSFERENCIA_ENVIADA", reais(980.00), "Passagem - Voe Brasil"))
        ev.append((dia(16), "TRANSFERENCIA_ENVIADA", reais(640.00), "Hospedagem - Pousada Mar Azul"))

    for _ in range(r.randint(0, 2)):
        ev.append((aleatorio(), "SAQUE", reais(r.choice([50, 100, 150, 200])), "Saque - Caixa 24h"))

    ev.append((quinto_dia_util(ANO, mes) + timedelta(days=1), "TRANSFERENCIA_ENVIADA", reais(r.choice([250, 300, 350])), "Aplicação - Poupança"))
    if mes == 7:
        ev.append((dia(12), "TRANSFERENCIA_RECEBIDA", reais(1000.00), "Resgate - Poupança"))
    return ev


def simular(semente: int = 2026) -> list[Movimento]:
    r = random.Random(semente)
    movimentos: list[Movimento] = []
    usados: set[datetime] = set()
    saldo = SALDO_INICIAL

    for mes in range(1, 13):
        eventos = planejar_mes(r, mes)
        com_horario = []
        for d, tipo, valor, descricao in eventos:
            while True:
                quando = datetime(d.year, d.month, d.day, r.randint(7, 22), r.randint(0, 59), r.randint(0, 59))
                if quando not in usados:
                    usados.add(quando)
                    break
            com_horario.append(Movimento(quando, tipo, valor, descricao))

        for m in sorted(com_horario, key=lambda x: x.quando):
            if m.tipo in ENTRADAS:
                saldo += m.valor
            elif saldo >= m.valor:
                saldo -= m.valor
            else:
                continue
            m.saldo_apos = saldo
            movimentos.append(m)
    return movimentos


TIPOS_POR_EXTENSO = {
    "DEPOSITO": "Depósito",
    "SAQUE": "Saque",
    "TRANSFERENCIA_ENVIADA": "Transferência enviada",
    "TRANSFERENCIA_RECEBIDA": "Transferência recebida",
}


def bagunçar_descricao(r: random.Random, texto: str) -> str:
    sorteio = r.random()
    if sorteio < 0.08:
        return texto.upper()
    if sorteio < 0.14:
        return f"  {texto.lower()} "
    if sorteio < 0.18:
        return texto.replace("á", "a").replace("ã", "a").replace("ç", "c").replace("é", "e").replace("ú", "u")
    if sorteio < 0.21:
        return texto.replace(" - ", "  -  ")
    return texto


def brl(valor: Decimal) -> str:
    inteiro, centavos = f"{valor:.2f}".split(".")
    return f"{int(inteiro):,}".replace(",", ".") + "," + centavos


def exportar(movimentos: list[Movimento], semente: int = 7) -> None:
    r = random.Random(semente)
    PASTA.mkdir(parents=True, exist_ok=True)
    for antigo in PASTA.glob("extrato_*.csv"):
        antigo.unlink()

    for mes in range(1, 13):
        inicio = datetime(ANO, mes, 1)
        desde = inicio - timedelta(days=2) if mes > 1 else inicio
        fim = datetime(ANO + (mes == 12), mes % 12 + 1, 1)
        linhas = [m for m in movimentos if desde <= m.quando < fim]
        versao = "v1" if mes <= 4 else "v2" if mes <= 8 else "v3"
        caminho = PASTA / f"extrato_{ANO}-{mes:02d}.csv"

        with caminho.open("w", newline="", encoding="utf-8") as arquivo:
            if versao == "v1":
                w = csv.writer(arquivo)
                w.writerow(["data", "tipo", "valor", "saldo_apos", "descricao", "conta"])
                for m in linhas:
                    w.writerow([m.quando.isoformat() + "-03:00", m.tipo, f"{m.valor:.2f}", f"{m.saldo_apos:.2f}", bagunçar_descricao(r, m.descricao), CONTA])
            elif versao == "v2":
                w = csv.writer(arquivo, delimiter=";")
                w.writerow(["Data", "Tipo", "Valor", "Saldo após", "Descrição", "Conta"])
                for m in linhas:
                    w.writerow([m.quando.strftime("%d/%m/%Y %H:%M:%S"), m.tipo, brl(m.valor), brl(m.saldo_apos), bagunçar_descricao(r, m.descricao), CONTA])
            else:
                w = csv.writer(arquivo, quoting=csv.QUOTE_ALL)
                w.writerow(["DATA", "TIPO", "VALOR", "SALDO APÓS", "DESCRIÇÃO", "CONTA"])
                for m in linhas:
                    w.writerow([m.quando.strftime("%Y-%m-%d %H:%M:%S"), TIPOS_POR_EXTENSO[m.tipo], "R$ " + brl(m.valor), "R$ " + brl(m.saldo_apos), bagunçar_descricao(r, m.descricao), CONTA])

            if mes in (3, 7, 10):
                arquivo.write(("2026-%02d-15 12:00:00" % mes) + (",TRANSFERENCIA_ENVIADA,erro,,Linha corrompida," if versao == "v1" else ";TRANSFERENCIA_ENVIADA;;;Linha corrompida;" if versao == "v2" else ',"Transferência enviada","","","Linha corrompida",""') + "\n")

    agosto = PASTA / f"extrato_{ANO}-08.csv"
    linhas = agosto.read_text(encoding="utf-8").splitlines()
    for i in (5, 17, 29):
        partes = linhas[i].split(";")
        partes[4] = ""
        linhas[i] = ";".join(partes)
    agosto.write_text("\n".join(linhas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    movimentos = simular()
    exportar(movimentos)
    print(f"{len(movimentos)} movimentações simuladas em {ANO}; saldo final R$ {brl(movimentos[-1].saldo_apos)}")
    print(f"Arquivos gravados em {PASTA}")
