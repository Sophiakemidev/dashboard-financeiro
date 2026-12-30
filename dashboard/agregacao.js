const centavos = (valor) => Math.round(valor * 100);
const reais = (c) => c / 100;

export function meses(dados) {
  return dados.mensal.map((m) => m.mes);
}

function noPeriodo(mes, { de, ate }) {
  return mes >= de && mes <= ate;
}

export function periodoAnterior(listaMeses, { de, ate }) {
  const inicio = listaMeses.indexOf(de);
  const fim = listaMeses.indexOf(ate);
  const tamanho = fim - inicio + 1;
  if (inicio < 0 || fim < 0 || inicio - tamanho < 0) return null;
  return { de: listaMeses[inicio - tamanho], ate: listaMeses[inicio - 1] };
}

export function resumo(dados, filtro) {
  let receitas = 0;
  let despesas = 0;
  let despesasCategoria = 0;
  let transacoesCategoria = 0;
  for (const linha of dados.categorias_mes) {
    if (!noPeriodo(linha.mes, filtro)) continue;
    if (linha.grupo === "Receita") receitas += centavos(linha.total);
    if (linha.grupo === "Despesa") {
      despesas += centavos(linha.total);
      if (linha.categoria === filtro.categoria) {
        despesasCategoria += centavos(linha.total);
        transacoesCategoria += linha.transacoes;
      }
    }
  }
  const base = {
    receitas: reais(receitas),
    despesas: reais(despesas),
    resultado: reais(receitas - despesas),
    taxaPoupanca: receitas ? (receitas - despesas) / receitas : null,
  };
  if (!filtro.categoria) return base;
  return {
    ...base,
    categoria: filtro.categoria,
    gastoCategoria: reais(despesasCategoria),
    participacao: despesas ? despesasCategoria / despesas : null,
    transacoes: transacoesCategoria,
    ticketMedio: transacoesCategoria ? reais(Math.round(despesasCategoria / transacoesCategoria)) : null,
  };
}

export function porMes(dados, filtro) {
  const mapa = new Map(meses(dados).filter((m) => noPeriodo(m, filtro)).map((m) => [m, { mes: m, receitas: 0, despesas: 0 }]));
  for (const linha of dados.categorias_mes) {
    const alvo = mapa.get(linha.mes);
    if (!alvo) continue;
    if (linha.grupo === "Receita" && !filtro.categoria) alvo.receitas += centavos(linha.total);
    if (linha.grupo === "Despesa" && (!filtro.categoria || linha.categoria === filtro.categoria)) {
      alvo.despesas += centavos(linha.total);
    }
  }
  return [...mapa.values()].map((m) => ({ mes: m.mes, receitas: reais(m.receitas), despesas: reais(m.despesas) }));
}

export function porCategoria(dados, filtro) {
  const totais = new Map();
  for (const linha of dados.categorias_mes) {
    if (linha.grupo !== "Despesa" || !noPeriodo(linha.mes, filtro)) continue;
    totais.set(linha.categoria, (totais.get(linha.categoria) ?? 0) + centavos(linha.total));
  }
  return [...totais].map(([categoria, c]) => ({ categoria, total: reais(c) })).sort((a, b) => b.total - a.total);
}

export function saldoMensal(dados, filtro) {
  return dados.mensal.filter((m) => noPeriodo(m.mes, filtro)).map((m) => ({ mes: m.mes, saldo: m.saldo_final }));
}

export function maioresDespesas(dados, filtro, quantidade = 8, ignorar = ["Moradia"]) {
  return dados.transacoes
    .filter((t) => t.grupo === "Despesa" && noPeriodo(t.mes, filtro))
    .filter((t) => (filtro.categoria ? t.categoria === filtro.categoria : !ignorar.includes(t.categoria)))
    .sort((a, b) => a.valor - b.valor || b.data.localeCompare(a.data))
    .slice(0, quantidade);
}

export function variacao(atual, anterior) {
  if (anterior == null || anterior === 0 || atual == null) return null;
  return (atual - anterior) / Math.abs(anterior);
}
