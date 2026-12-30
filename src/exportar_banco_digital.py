from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CONSULTA = """
SET TIME ZONE 'America/Sao_Paulo';
COPY (
    SELECT to_char(t.criada_em, 'YYYY-MM-DD"T"HH24:MI:SS') || to_char(t.criada_em, 'OF') || ':00' AS data,
           t.tipo,
           to_char(t.valor, 'FM999999999990.00')      AS valor,
           to_char(t.saldo_apos, 'FM999999999990.00') AS saldo_apos,
           COALESCE(t.descricao, '')                  AS descricao,
           c.numero                                   AS conta
    FROM transacoes t
    JOIN contas c ON c.id = t.conta_id
    WHERE (:'conta' = '' OR c.numero = :'conta')
    ORDER BY c.numero, t.criada_em, t.id
) TO STDOUT WITH (FORMAT csv, HEADER true);
"""


def localizar_psql() -> str:
    for candidato in (shutil.which("psql"), "/opt/homebrew/opt/postgresql@17/bin/psql"):
        if candidato and Path(candidato).exists():
            return candidato
    raise SystemExit("psql não encontrado. Instale o PostgreSQL ou ajuste o PATH.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Copia as transações do Banco Digital (PostgreSQL) para um CSV no formato do extrato.")
    parser.add_argument("--url", default="postgresql://banco:banco@localhost:5432/banco")
    parser.add_argument("--conta", default="", help="número da conta (vazio = todas)")
    parser.add_argument("--destino", type=Path, default=RAIZ / "dados" / "banco_digital" / "extrato_banco_digital.csv")
    args = parser.parse_args()

    resultado = subprocess.run(
        [localizar_psql(), args.url, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-v", f"conta={args.conta}"],
        input=CONSULTA, capture_output=True, text=True,
    )
    if resultado.returncode != 0:
        raise SystemExit(f"Erro ao consultar o Banco Digital:\n{resultado.stderr.strip()}")

    args.destino.parent.mkdir(parents=True, exist_ok=True)
    args.destino.write_text(resultado.stdout, encoding="utf-8")
    linhas = max(resultado.stdout.count("\n") - 1, 0)
    print(f"{linhas} transações copiadas para {args.destino}")


if __name__ == "__main__":
    main()
