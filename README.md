# Dashboard de Inteligência Financeira

![CI](https://github.com/Sophiakemidev/dashboard-financeiro/actions/workflows/ci.yml/badge.svg)

Pipeline em **Python, Pandas e SQL** que importa extratos bancários fictícios, limpa e classifica as transações e calcula indicadores financeiros. Os resultados aparecem num **dashboard interativo** e num pacote pronto para o **Power BI**.

**Acesse:** https://painel-financeiro-sophiaakemi.vercel.app

> **Ambiente de simulação.** A cliente (Ana Souza), a conta e todos os valores são fictícios.

![Dashboard com cartões de receitas, despesas, resultado e poupança, gráfico mensal, saldo e gastos por categoria](docs/dashboard.jpg)

## Objetivo

Transformar extratos "sujos", como os de exportações reais, em informação confiável, e **provar** que os números do dashboard estão certos, conferindo-os com consultas SQL.

Este é o Case 02 do meu portfólio. Ele usa o mesmo formato de extrato do [Banco Digital (Case 01)](https://github.com/Sophiakemidev/banco-digital) e inclui um exportador que copia as transações daquele sistema.

## Funcionalidades

- **Importação** de extratos CSV em três formatos diferentes: separador, formato de data, formato de valor e cabeçalhos variam.
- **Limpeza:**
  - remove linhas duplicadas de exportações sobrepostas;
  - descarta linhas inválidas, informando o arquivo e a linha;
  - padroniza descrições;
  - converte as datas para o horário de Brasília.
- **Conferência do saldo**, linha a linha: saldo anterior + movimento = saldo informado pelo banco.
- **Classificação** das transações em 17 categorias, por regras de palavras-chave.
- **Receitas, despesas e resultado** por mês, com investimentos separados.
- **Saldo mensal calculado em SQL**, com função de janela, e comparado com o saldo do banco.
- **Comparação entre períodos:** mês contra mês anterior, em SQL, e qualquer período contra o anterior de mesmo tamanho, no dashboard.
- **Gastos por categoria** e **indicadores:** taxa de poupança, ticket médio e maior categoria de gasto.
- **Dashboard** com gráficos interativos, filtros por período e por categoria, tabelas com os dados, modo escuro e versão para celular.
- **Validação dos resultados:** testes automatizados garantem que Pandas, SQL e dashboard mostram os mesmos números, centavo por centavo.

## Tecnologias

| Camada | Tecnologia |
|---|---|
| Processamento | Python 3.14 e Pandas 3 |
| Banco analítico | SQLite (views com `GROUP BY`, `CASE`, `LAG`, `ROW_NUMBER` e `SUM() OVER`) |
| Dashboard | HTML, CSS e JavaScript, com gráficos em SVG feitos à mão, sem biblioteca |
| BI | Pacote para Power BI: CSVs, medidas DAX e guia |
| Testes | pytest e `node --test` |
| CI e publicação | GitHub Actions e Vercel |

## Contribuição individual

Projeto individual.

## Arquitetura

```
dados/brutos/*.csv ──► importacao.py ──► limpeza.py ──► classificacao.py ──► banco.py ──► SQLite + views SQL
 (12 extratos,          lê formatos       duplicadas,     categoria e         grava em          │
  3 formatos)           diferentes        inválidas,      grupo               centavos          ├──► dashboard/dados.json ──► dashboard web
                                          datas, saldo                                          └──► saida/powerbi/*.csv  ──► Power BI
```

Todos os números do dashboard **saem das views SQL**. O Pandas faz a limpeza e serve de segunda conta independente nos testes.

```
src/
├── gerar_dados.py            simulador dos extratos fictícios (com problemas de propósito)
├── exportar_banco_digital.py copia as transações do Banco Digital (PostgreSQL) no mesmo formato
├── importacao.py             detecta o separador e unifica os cabeçalhos
├── limpeza.py                conversão, padronização, duplicadas, inválidas e conferência do saldo
├── classificacao.py          regras de categoria
├── banco.py                  carga no SQLite
├── exportacoes.py            dados do dashboard e arquivos do Power BI
└── pipeline.py               roda tudo e imprime o relatório de qualidade
sql/
├── views.sql                 views analíticas
└── validacao.sql             consultas para conferir o dashboard à mão
dashboard/                    site estático (index.html, app.js, agregacao.js, dados.json)
saida/powerbi/                CSVs, MEDIDAS.dax e GUIA-POWERBI.md
tests/                        testes de limpeza, classificação e validação
```

### Modelagem

Uma tabela fato, no formato que o Power BI também usa:

| Coluna | Tipo | Observação |
|---|---|---|
| `data` | TEXT | `AAAA-MM-DD HH:MM:SS`, horário de Brasília |
| `mes` | TEXT | `AAAA-MM` |
| `tipo` | TEXT | DEPOSITO, SAQUE, TRANSFERENCIA_ENVIADA ou TRANSFERENCIA_RECEBIDA |
| `descricao`, `categoria` | TEXT | |
| `grupo` | TEXT | Receita, Despesa ou Investimento (`CHECK`) |
| `valor_centavos` | INTEGER | Sempre positivo (`CHECK`) |
| `valor_com_sinal_centavos` | INTEGER | Negativo para saídas |
| `saldo_apos_centavos` | INTEGER | Saldo informado pelo banco |

Os valores ficam em **centavos inteiros**, para que somar milhares de linhas não acumule erro de arredondamento.

| View | O que calcula |
|---|---|
| `vw_resumo_mensal` | Receitas, despesas, resultado, investido e saldo de cada mês. O saldo é calculado com `SUM() OVER` e comparado com o informado pelo banco. |
| `vw_comparacao_mensal` | Variação das despesas contra o mês anterior (`LAG`) e taxa de poupança |
| `vw_gastos_categoria_mes` | Total e quantidade por categoria em cada mês |
| `vw_indicadores` | Totais, taxa de poupança, ticket médio e maior categoria do período |

## Como executar

**Pré-requisitos:** Python 3.12 ou mais novo. Para os testes do dashboard, Node.js 20 ou mais novo.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python -m src.gerar_dados   # gera os 12 extratos em dados/brutos (opcional: já vêm no repositório)
python -m src.pipeline      # limpa, classifica, grava no SQLite e gera dashboard e Power BI

python -m http.server -d dashboard 8000   # abre o dashboard em http://localhost:8000
```

Saída do pipeline:

```
Qualidade dos dados
  linhas lidas ............ 495
  duplicadas removidas .... 16
  inválidas removidas ..... 3
      extrato_2026-03.csv linha 42: valor, saldo
      extrato_2026-07.csv linha 44: valor, saldo
      extrato_2026-10.csv linha 45: valor, saldo
  descrições padronizadas . 89
  descrições vazias ....... 3 (classificadas pelo tipo)
  formatos de data ........ {'iso_com_fuso': 162, 'dd/mm/aaaa': 151, 'iso_sem_fuso': 179}
  saldo inconsistente ..... 0
  transações válidas ...... 476

Receitas R$ 70.473,24 | Despesas R$ 55.482,03 | Poupança 21.3% | Maior gasto: Moradia
```

### Usando os dados do Banco Digital (Case 01)

Com o [Banco Digital](https://github.com/Sophiakemidev/banco-digital) rodando localmente, copie as transações dele e rode o mesmo pipeline sobre a cópia:

```bash
python -m src.exportar_banco_digital   # gera dados/banco_digital/extrato_banco_digital.csv
python -m src.pipeline --entrada dados/banco_digital --saida saida/banco_digital --sem-dashboard
```

O dashboard trabalha sobre uma **cópia**, nunca sobre o banco transacional, como acontece em análises reais: relatórios não devem sobrecarregar o sistema que processa as operações.

### Power BI

O passo a passo está em [`saida/powerbi/GUIA-POWERBI.md`](saida/powerbi/GUIA-POWERBI.md): importação, relacionamentos, medidas DAX, visuais e os valores esperados para conferir.

## Os dados de exemplo

O simulador cria o ano de 2026 da Ana:
- salário mensal, com aumento em julho;
- 13º salário em novembro e dezembro;
- aluguel, contas, mercado, transporte e assinaturas;
- férias em julho, pagas em parte com um resgate da poupança;
- Black Friday e presentes de Natal.

Para testar a limpeza, os arquivos têm problemas de propósito:

| Problema | Como aparece | Como o pipeline resolve |
|---|---|---|
| Formatos diferentes | `2026-01-05T09:30:00-03:00`, `05/01/2026 09:30:00`; `1234.56`, `1.234,56`, `R$ 1.234,56`; separador `,` ou `;` | Detecta o separador e reconhece cada formato |
| Exportações sobrepostas | Cada mês repete os 2 últimos dias do anterior | Remove duplicadas. A chave inclui o saldo após a operação, então duas compras iguais no mesmo segundo **não** são confundidas |
| Grafias diferentes | `PADARIA PÃO QUENTE`, `padaria pão quente`, `Padaria Pao Quente` | Usa a grafia mais frequente |
| Linhas corrompidas | Valor `erro` ou vazio | Descarta e informa arquivo e linha |
| Descrição vazia | 3 transações | Classifica pelo tipo da operação |

## Testes

```bash
python -m pytest -q                      # 35 testes
node --test dashboard/agregacao.test.mjs  # 6 testes
```

| Arquivo | O que garante |
|---|---|
| `test_limpeza.py` | Conversão de valores e datas (incluindo fuso), padronização, duplicadas, linhas inválidas e saldo que não fecha |
| `test_classificacao.py` | Categoria de cada tipo de descrição, inclusive casos sem descrição |
| `test_validacao.py` | Nenhuma transação some ou sobra. O saldo do SQL é igual ao do banco nos 12 meses. Resumo mensal, categorias e comparação dão **o mesmo valor em Pandas, SQL e `dados.json`**. O arquivo do Power BI confere com o SQL. O `dados.json` publicado está atualizado. |
| `agregacao.test.mjs` | Os filtros do dashboard somam o mesmo que o SQL, para o ano, um semestre e uma categoria. O período anterior tem o mesmo tamanho. |

No GitHub Actions, além dos testes, o CI gera os dados do zero e confere que o resultado é idêntico ao que está publicado.

## Resultados (2026, dados fictícios)

| Indicador | Valor |
|---|---|
| Receitas | R$ 70.473,24 |
| Despesas | R$ 55.482,03 |
| Resultado | R$ 14.991,21 |
| Taxa de poupança | 21,3% |
| Maior categoria de gasto | Moradia (R$ 19.800,00) |
| Saldo final | R$ 13.691,21 |

- **2º semestre contra o 1º:** as receitas subiram 24,3%, com o aumento e o 13º, e as despesas subiram 20,6%. A taxa de poupança melhorou 2,4 pontos percentuais.
- **Julho** foi o único mês negativo, por causa das férias.

| Filtro por categoria | Celular |
|---|---|
| ![Dashboard filtrado pela categoria Mercado no 2º semestre](docs/filtro-categoria.jpg) | ![Dashboard no celular](docs/celular.jpg) |

## Limitações conhecidas

- **Classificação por regras:** uma descrição nova, que não combina com nenhuma regra, cai em "Outros". Não há aprendizado de máquina.
- **Uma conta só:** os dados de exemplo têm uma única cliente e uma única conta.
- **Dashboard estático:** os dados são gerados pelo pipeline e publicados junto com o site, então não há atualização em tempo real.
- **Power BI fora do repositório:** não há arquivo `.pbix`, porque o Power BI Desktop só existe para Windows. O guia mostra como montar.

## Melhorias futuras

- [ ] Classificação com aprendizado de máquina, treinada a partir das regras atuais
- [ ] Orçamento por categoria, com alerta quando passar do limite
- [ ] Vários clientes, com filtro por conta
- [ ] Rodar o pipeline automaticamente a cada nova exportação do Banco Digital
