from __future__ import annotations

import argparse
from pathlib import Path

from src import banco, classificacao, exportacoes
from src.importacao import importar_pasta
from src.limpeza import limpar

RAIZ = Path(__file__).resolve().parent.parent


def brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def executar(entrada: Path, saida: Path, dashboard: Path | None = None):
    bruto = importar_pasta(entrada)
    tratado, rel = limpar(bruto)
    tratado = classificacao.aplicar(tratado)

    saida.mkdir(parents=True, exist_ok=True)
    con = banco.carregar(tratado, saida / "financeiro.db")
    if dashboard is not None:
        exportacoes.gravar_dashboard(exportacoes.dados_dashboard(con, rel), dashboard)
    exportacoes.gravar_powerbi(con, saida / "powerbi")
    return tratado, rel, con


def main() -> None:
    parser = argparse.ArgumentParser(description="Importa, limpa e classifica os extratos e gera o SQLite, o dashboard e o pacote do Power BI.")
    parser.add_argument("--entrada", type=Path, default=RAIZ / "dados" / "brutos")
    parser.add_argument("--saida", type=Path, default=RAIZ / "saida")
    parser.add_argument("--sem-dashboard", action="store_true", help="não sobrescreve dashboard/dados.json")
    args = parser.parse_args()

    destino = None if args.sem_dashboard else RAIZ / "dashboard" / "dados.json"
    tratado, rel, con = executar(args.entrada, args.saida, destino)

    print("Qualidade dos dados")
    print(f"  linhas lidas ............ {rel.linhas_lidas}")
    print(f"  duplicadas removidas .... {rel.duplicadas}")
    print(f"  inválidas removidas ..... {len(rel.invalidas)}")
    for item in rel.invalidas:
        print(f"      {item['arquivo']} linha {item['linha']}: {', '.join(item['problemas'])}")
    print(f"  descrições padronizadas . {rel.descricoes_padronizadas}")
    print(f"  descrições vazias ....... {rel.descricoes_vazias} (classificadas pelo tipo)")
    print(f"  formatos de data ........ {rel.formatos_de_data}")
    print(f"  saldo inconsistente ..... {rel.inconsistencias_de_saldo}")
    print(f"  transações válidas ...... {len(tratado)}")
    resumo = banco.consultar(con, "SELECT * FROM vw_indicadores")[0]
    print(
        f"\nReceitas {brl(resumo['receitas'])} | Despesas {brl(resumo['despesas'])} | "
        f"Poupança {resumo['taxa_poupanca_pct']}% | Maior gasto: {resumo['maior_categoria_de_gasto']}"
    )
    print(f"Arquivos: {args.saida / 'financeiro.db'}, {args.saida / 'powerbi'}" + (f", {destino}" if destino else ""))


if __name__ == "__main__":
    main()
