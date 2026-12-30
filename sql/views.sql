DROP VIEW IF EXISTS vw_resumo_mensal;
DROP VIEW IF EXISTS vw_comparacao_mensal;
DROP VIEW IF EXISTS vw_gastos_categoria_mes;
DROP VIEW IF EXISTS vw_indicadores;

CREATE VIEW vw_resumo_mensal AS
WITH por_mes AS (
    SELECT
        mes,
        SUM(CASE WHEN grupo = 'Receita' THEN valor_centavos ELSE 0 END)                 AS receitas,
        SUM(CASE WHEN grupo = 'Despesa' THEN valor_centavos ELSE 0 END)                 AS despesas,
        -SUM(CASE WHEN grupo = 'Investimento' THEN valor_com_sinal_centavos ELSE 0 END) AS investido,
        SUM(valor_com_sinal_centavos)                                                   AS variacao_saldo,
        COUNT(*)                                                                        AS transacoes
    FROM transacoes
    GROUP BY mes
),
saldo_inicial AS (
    SELECT saldo_apos_centavos - valor_com_sinal_centavos AS centavos
    FROM transacoes
    ORDER BY data, id
    LIMIT 1
),
ultimo_do_mes AS (
    SELECT mes, saldo_apos_centavos AS saldo_informado
    FROM (
        SELECT mes, saldo_apos_centavos,
               ROW_NUMBER() OVER (PARTITION BY mes ORDER BY data DESC, id DESC) AS ordem
        FROM transacoes
    )
    WHERE ordem = 1
)
SELECT
    p.mes,
    p.receitas / 100.0                                                            AS receitas,
    p.despesas / 100.0                                                            AS despesas,
    (p.receitas - p.despesas) / 100.0                                             AS resultado,
    p.investido / 100.0                                                           AS investido,
    ((SELECT centavos FROM saldo_inicial)
        + SUM(p.variacao_saldo) OVER (ORDER BY p.mes)) / 100.0                    AS saldo_final,
    u.saldo_informado / 100.0                                                     AS saldo_informado_pelo_banco,
    p.transacoes
FROM por_mes p
JOIN ultimo_do_mes u USING (mes)
ORDER BY p.mes;

CREATE VIEW vw_comparacao_mensal AS
SELECT
    mes,
    receitas,
    despesas,
    LAG(despesas) OVER (ORDER BY mes) AS despesas_mes_anterior,
    ROUND(100.0 * (despesas - LAG(despesas) OVER (ORDER BY mes)) / LAG(despesas) OVER (ORDER BY mes), 1)
        AS variacao_despesas_pct,
    ROUND(100.0 * (receitas - despesas) / receitas, 1) AS taxa_poupanca_pct
FROM vw_resumo_mensal;

CREATE VIEW vw_gastos_categoria_mes AS
SELECT mes, grupo, categoria, SUM(valor_centavos) / 100.0 AS total, COUNT(*) AS transacoes
FROM transacoes
GROUP BY mes, grupo, categoria
ORDER BY mes, total DESC;

CREATE VIEW vw_indicadores AS
SELECT
    SUM(CASE WHEN grupo = 'Receita' THEN valor_centavos ELSE 0 END) / 100.0 AS receitas,
    SUM(CASE WHEN grupo = 'Despesa' THEN valor_centavos ELSE 0 END) / 100.0 AS despesas,
    ROUND(100.0 * SUM(CASE WHEN grupo = 'Receita' THEN valor_centavos WHEN grupo = 'Despesa' THEN -valor_centavos ELSE 0 END)
          / SUM(CASE WHEN grupo = 'Receita' THEN valor_centavos ELSE 0 END), 1) AS taxa_poupanca_pct,
    ROUND(AVG(CASE WHEN grupo = 'Despesa' THEN valor_centavos END) / 100.0, 2) AS ticket_medio_despesa,
    (SELECT categoria FROM transacoes WHERE grupo = 'Despesa'
     GROUP BY categoria ORDER BY SUM(valor_centavos) DESC LIMIT 1)            AS maior_categoria_de_gasto
FROM transacoes;
