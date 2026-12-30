import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import * as a from "./agregacao.js";

const dados = JSON.parse(readFileSync(new URL("./dados.json", import.meta.url), "utf-8"));
const ano = { de: "2026-01", ate: "2026-12", categoria: "" };
const somaCentavos = (lista, campo) => lista.reduce((s, x) => s + Math.round(x[campo] * 100), 0) / 100;

test("totais do ano batem com o resumo mensal vindo do SQL", () => {
  const r = a.resumo(dados, ano);
  assert.equal(r.receitas, somaCentavos(dados.mensal, "receitas"));
  assert.equal(r.despesas, somaCentavos(dados.mensal, "despesas"));
  assert.equal(r.resultado, somaCentavos(dados.mensal, "resultado"));
});

test("o gráfico mensal soma o mesmo que os cartões", () => {
  const semestre = { de: "2026-07", ate: "2026-12", categoria: "" };
  const meses = a.porMes(dados, semestre);
  assert.equal(meses.length, 6);
  assert.equal(somaCentavos(meses, "despesas"), a.resumo(dados, semestre).despesas);
});

test("filtro de categoria considera só as despesas dela", () => {
  const filtro = { ...ano, categoria: "Mercado" };
  const r = a.resumo(dados, filtro);
  const esperado = somaCentavos(dados.categorias_mes.filter((c) => c.categoria === "Mercado"), "total");
  assert.equal(r.gastoCategoria, esperado);
  assert.equal(somaCentavos(a.porMes(dados, filtro), "despesas"), esperado);
  assert.ok(a.porMes(dados, filtro).every((m) => m.receitas === 0));
  assert.ok(a.maioresDespesas(dados, filtro, 50).every((t) => t.categoria === "Mercado"));
});

test("categorias somam o total de despesas e vêm do maior para o menor", () => {
  const categorias = a.porCategoria(dados, ano);
  assert.equal(somaCentavos(categorias, "total"), a.resumo(dados, ano).despesas);
  assert.ok(categorias.every((c, i) => i === 0 || categorias[i - 1].total >= c.total));
});

test("período anterior tem o mesmo tamanho e não existe antes do primeiro mês", () => {
  const lista = a.meses(dados);
  assert.deepEqual(a.periodoAnterior(lista, { de: "2026-07", ate: "2026-12" }), { de: "2026-01", ate: "2026-06" });
  assert.deepEqual(a.periodoAnterior(lista, { de: "2026-12", ate: "2026-12" }), { de: "2026-11", ate: "2026-11" });
  assert.equal(a.periodoAnterior(lista, ano), null);
});

test("maiores despesas vêm em ordem do maior gasto e deixam o aluguel de fora sem filtro", () => {
  const lista = a.maioresDespesas(dados, ano, 5);
  assert.equal(lista.length, 5);
  assert.ok(lista.every((t) => t.categoria !== "Moradia"));
  assert.ok(a.maioresDespesas(dados, { ...ano, categoria: "Moradia" }, 3).every((t) => t.categoria === "Moradia"));
  assert.ok(lista.every((t, i) => i === 0 || lista[i - 1].valor <= t.valor));
});
