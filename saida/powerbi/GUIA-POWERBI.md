# Montando o dashboard no Power BI

O Power BI Desktop só roda no Windows. Esta pasta tem tudo pronto para montar o mesmo dashboard da versão web e conferir os números.

| Arquivo | Conteúdo |
|---|---|
| `fato_transacoes.csv` | Uma linha por transação, já limpa e classificada |
| `dim_calendario.csv` | Um dia por linha, com mês, nome do mês e trimestre |
| `dim_categorias.csv` | Categorias e o grupo de cada uma (Receita, Despesa ou Investimento) |
| `conferencia_resumo_mensal.csv` | Os números esperados por mês, para conferir o resultado |
| `MEDIDAS.dax` | As medidas para copiar e colar |

Os CSVs estão no padrão brasileiro: separador `;`, vírgula decimal e UTF-8.

## 1. Importar os dados

1. **Página Inicial → Obter dados → Texto/CSV** e escolha `fato_transacoes.csv`.
2. Na prévia, confira:
   - **Origem do arquivo:** 65001 Unicode (UTF-8).
   - **Delimitador:** ponto e vírgula.
   - Se os valores aparecerem sem vírgula (ex.: `2591` em vez de `25,91`), clique em **Transformar dados**, selecione as colunas de valor e use **Alterar tipo → Usando localidade → Número decimal → Português (Brasil)**.
3. Repita para `dim_calendario.csv` e `dim_categorias.csv`.
4. No Power Query, defina o tipo **Data** para `fato_transacoes[dia]` e `dim_calendario[data]`, e **Data/hora** para `fato_transacoes[data]`.

## 2. Modelo

Em **Exibição de modelo**, crie os relacionamentos (muitos para um):

- `fato_transacoes[dia]` → `dim_calendario[data]`
- `fato_transacoes[categoria]` → `dim_categorias[categoria]`

Depois, selecione `dim_calendario` e use **Marcar como tabela de datas** com a coluna `data`. Isso faz o `DATEADD` funcionar.

Para os meses aparecerem em ordem (e não em ordem alfabética), selecione `dim_calendario[mes_nome]` e use **Classificar por coluna → mes**.

## 3. Medidas

Abra `MEDIDAS.dax` e crie cada medida com **Nova medida**. Formate:

- **Receitas, Despesas, Resultado, Investido, Saldo e Ticket médio:** Moeda, R$, 2 casas.
- **Taxa de poupança, Variação das despesas e Parte das despesas:** Porcentagem, 1 casa.

## 4. Visuais (igual à versão web)

| Visual | Campos |
|---|---|
| 4 **Cartões** | Receitas, Despesas, Resultado e Taxa de poupança |
| **Gráfico de colunas agrupadas** | Eixo: `dim_calendario[mes_nome]` · Valores: Receitas e Despesas |
| **Gráfico de linhas** | Eixo: `dim_calendario[mes_nome]` · Valor: Saldo ao fim do período |
| **Gráfico de barras** | Eixo: `dim_categorias[categoria]` · Valor: Despesas · Filtro do visual: `grupo` = Despesa |
| **Tabela** | data, descricao, categoria, valor · Filtro: `grupo` = Despesa · Classificar por valor |
| 2 **Segmentações** | `dim_calendario[mes]` (entre) e `dim_categorias[categoria]` |

Cores sugeridas, as mesmas da versão web: Receitas `#2a78d6`, Despesas `#eb6834` e Saldo `#1baf7a`.

## 5. Conferir os números

Sem nenhum filtro, os cartões precisam mostrar:

| Indicador | Valor esperado |
|---|---|
| Receitas | R$ 70.473,24 |
| Despesas | R$ 55.482,03 |
| Resultado | R$ 14.991,21 |
| Taxa de poupança | 21,3% |
| Saldo ao fim do período | R$ 13.691,21 |

Mês a mês, compare com `conferencia_resumo_mensal.csv` ou rode `sql/validacao.sql`. Se algum número divergir, o motivo mais comum é a localidade dos valores (passo 1.2) ou o relacionamento com o calendário (passo 2).
