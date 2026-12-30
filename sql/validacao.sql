.headers on
.mode column

SELECT * FROM vw_indicadores;

SELECT mes, receitas, despesas, resultado, saldo_final, saldo_informado_pelo_banco,
       CASE WHEN saldo_final = saldo_informado_pelo_banco THEN 'ok' ELSE 'DIVERGENTE' END AS conferencia
FROM vw_resumo_mensal;

SELECT categoria, ROUND(SUM(total), 2) AS total
FROM vw_gastos_categoria_mes
WHERE grupo = 'Despesa'
GROUP BY categoria
ORDER BY total DESC;

SELECT ROUND(SUM(receitas), 2) AS receitas, ROUND(SUM(despesas), 2) AS despesas
FROM vw_resumo_mensal
WHERE mes BETWEEN '2026-07' AND '2026-12';
