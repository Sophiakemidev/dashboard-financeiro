import * as calc from "./agregacao.js";

const $ = (s) => document.querySelector(s);
const SVG = "http://www.w3.org/2000/svg";
const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const compacto = new Intl.NumberFormat("pt-BR", { notation: "compact", maximumFractionDigits: 1 });
const pct = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 1 });
const NOMES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
const nomeMes = (m) => NOMES[Number(m.slice(5)) - 1];
const nomeMesAno = (m) => `${nomeMes(m)}/${m.slice(2, 4)}`;
const eixoMoeda = (v) => (v === 0 ? "R$ 0" : `R$ ${compacto.format(v)}`);

const SERIES = {
  receitas: { nome: "Receitas", cor: "var(--serie-1)" },
  despesas: { nome: "Despesas", cor: "var(--serie-2)" },
};

let dados;
let listaMeses;
const filtro = { de: "", ate: "", categoria: "" };

function el(nome, atributos = {}, pai) {
  const n = document.createElementNS(SVG, nome);
  for (const [k, v] of Object.entries(atributos)) n.setAttribute(k, v);
  if (pai) pai.append(n);
  return n;
}

function texto(pai, x, y, conteudo, atributos = {}) {
  const t = el("text", { x, y, ...atributos }, pai);
  t.textContent = conteudo;
  return t;
}

function marcas(maximo, quantidade = 4) {
  if (maximo <= 0) return [0];
  const bruto = maximo / quantidade;
  const potencia = 10 ** Math.floor(Math.log10(bruto));
  const passo = [1, 2, 2.5, 5, 10].map((m) => m * potencia).find((p) => p >= bruto);
  const lista = [];
  for (let v = 0; v <= maximo + passo * 0.001; v += passo) lista.push(Math.round(v));
  if (lista.at(-1) < maximo) lista.push(lista.at(-1) + passo);
  return lista;
}

function caminhoBarraVertical(x, y, largura, altura, raio = 4) {
  const r = Math.min(raio, largura / 2, altura);
  return `M${x},${y + altura}V${y + r}Q${x},${y} ${x + r},${y}H${x + largura - r}Q${x + largura},${y} ${x + largura},${y + r}V${y + altura}Z`;
}

function caminhoBarraHorizontal(x, y, largura, altura, raio = 4) {
  const r = Math.min(raio, altura / 2, largura);
  return `M${x},${y}H${x + largura - r}Q${x + largura},${y} ${x + largura},${y + r}V${y + altura - r}Q${x + largura},${y + altura} ${x + largura - r},${y + altura}H${x}Z`;
}

const dica = $("#dica");
function mostrarDica(evento, titulo, linhas) {
  dica.replaceChildren();
  const forte = document.createElement("strong");
  forte.textContent = titulo;
  dica.append(forte);
  for (const { rotulo, valor, cor } of linhas) {
    const linha = document.createElement("div");
    linha.className = "dica__linha";
    linha.innerHTML = `<span>${cor ? `<i style="--c:${cor}"></i>` : ""}<span></span></span><b></b>`;
    linha.querySelector("span span").textContent = rotulo;
    linha.querySelector("b").textContent = valor;
    dica.append(linha);
  }
  dica.hidden = false;
  const { innerWidth: w, innerHeight: h } = window;
  const caixa = dica.getBoundingClientRect();
  let x = evento.clientX + 14;
  let y = evento.clientY + 14;
  if (x + caixa.width > w - 8) x = evento.clientX - caixa.width - 14;
  if (y + caixa.height > h - 8) y = evento.clientY - caixa.height - 14;
  dica.style.left = `${Math.max(8, x)}px`;
  dica.style.top = `${Math.max(8, y)}px`;
}
const esconderDica = () => (dica.hidden = true);

function barrasMensais(alvo, meses, chaves) {
  alvo.replaceChildren();
  if (!meses.length) return;
  const largura = alvo.clientWidth;
  const altura = 260;
  const m = { topo: 12, direita: 8, base: 28, esquerda: 64 };
  const area = { l: largura - m.esquerda - m.direita, a: altura - m.topo - m.base };
  const maximo = Math.max(...meses.flatMap((p) => chaves.map((k) => p[k])));
  const eixo = marcas(maximo);
  const topoEscala = eixo.at(-1);
  const y = (v) => m.topo + area.a - (v / topoEscala) * area.a;

  const svg = el("svg", { viewBox: `0 0 ${largura} ${altura}`, height: altura, role: "img" }, alvo);
  svg.setAttribute("aria-label", `${chaves.map((k) => SERIES[k].nome).join(" e ")} por mês. A tabela abaixo tem os valores.`);

  for (const v of eixo) {
    el("line", { x1: m.esquerda, x2: largura - m.direita, y1: y(v), y2: y(v), class: v === 0 ? "linha-base" : "linha-grade" }, svg);
    texto(svg, m.esquerda - 8, y(v) + 4, eixoMoeda(v), { "text-anchor": "end" });
  }

  const faixa = area.l / meses.length;
  const gap = 2;
  const larguraGrupo = Math.min(faixa * 0.72, 64);
  const larguraBarra = (larguraGrupo - gap * (chaves.length - 1)) / chaves.length;
  const destaque = el("rect", { y: m.topo, height: area.a, width: faixa, fill: "var(--grade)", opacity: 0 }, svg);

  meses.forEach((p, i) => {
    const centro = m.esquerda + faixa * i + faixa / 2;
    const inicio = centro - larguraGrupo / 2;
    chaves.forEach((k, j) => {
      const v = p[k];
      if (v <= 0) return;
      const x = inicio + j * (larguraBarra + gap);
      el("path", { d: caminhoBarraVertical(x, y(v), larguraBarra, y(0) - y(v)), style: `fill:${SERIES[k].cor}` }, svg);
    });
    if (faixa > 34 || i % 2 === 0) texto(svg, centro, altura - 8, nomeMes(p.mes), { "text-anchor": "middle" });

    const alvoMes = el("rect", { x: m.esquerda + faixa * i, y: m.topo, width: faixa, height: area.a, class: "alvo" }, svg);
    alvoMes.addEventListener("pointermove", (e) => {
      destaque.setAttribute("x", m.esquerda + faixa * i);
      destaque.setAttribute("opacity", 0.45);
      const linhas = chaves.map((k) => ({ rotulo: SERIES[k].nome, valor: moeda.format(p[k]), cor: SERIES[k].cor }));
      if (chaves.length === 2) linhas.push({ rotulo: "Resultado", valor: moeda.format(p.receitas - p.despesas) });
      mostrarDica(e, nomeMesAno(p.mes), linhas);
    });
    alvoMes.addEventListener("pointerleave", () => {
      destaque.setAttribute("opacity", 0);
      esconderDica();
    });
  });
}

function linhaSaldo(alvo, pontos) {
  alvo.replaceChildren();
  if (!pontos.length) return;
  const largura = alvo.clientWidth;
  const altura = window.innerWidth > 860 ? 360 : 240;
  const m = { topo: 16, direita: 64, base: 28, esquerda: 64 };
  const area = { l: largura - m.esquerda - m.direita, a: altura - m.topo - m.base };
  const eixo = marcas(Math.max(...pontos.map((p) => p.saldo)));
  const topoEscala = eixo.at(-1);
  const passo = pontos.length > 1 ? area.l / (pontos.length - 1) : 0;
  const x = (i) => m.esquerda + (pontos.length > 1 ? i * passo : area.l / 2);
  const y = (v) => m.topo + area.a - (v / topoEscala) * area.a;

  const svg = el("svg", { viewBox: `0 0 ${largura} ${altura}`, height: altura, role: "img" }, alvo);
  svg.setAttribute("aria-label", `Saldo ao fim de cada mês, terminando em ${moeda.format(pontos.at(-1).saldo)}.`);
  for (const v of eixo) {
    el("line", { x1: m.esquerda, x2: largura - m.direita, y1: y(v), y2: y(v), class: v === 0 ? "linha-base" : "linha-grade" }, svg);
    texto(svg, m.esquerda - 8, y(v) + 4, eixoMoeda(v), { "text-anchor": "end" });
  }
  const passoRotulo = Math.max(1, Math.ceil(pontos.length / Math.max(1, Math.floor(area.l / 44))));
  const ultimoRotulado = Math.floor((pontos.length - 1) / passoRotulo) * passoRotulo;
  pontos.forEach((p, i) => {
    const ultimo = i === pontos.length - 1 && i - ultimoRotulado >= passoRotulo / 2 + 0.5;
    if (i % passoRotulo === 0 || ultimo) texto(svg, x(i), altura - 8, nomeMes(p.mes), { "text-anchor": "middle" });
  });

  el("path", {
    d: pontos.map((p, i) => `${i ? "L" : "M"}${x(i)},${y(p.saldo)}`).join(""),
    fill: "none",
    style: "stroke:var(--serie-3)",
    "stroke-width": 2,
    "stroke-linejoin": "round",
    "stroke-linecap": "round",
  }, svg);

  const ultimo = pontos.length - 1;
  el("circle", { cx: x(ultimo), cy: y(pontos[ultimo].saldo), r: 4, style: "fill:var(--serie-3);stroke:var(--superficie)", "stroke-width": 2 }, svg);
  texto(svg, x(ultimo) + 8, y(pontos[ultimo].saldo) + 4, eixoMoeda(pontos[ultimo].saldo), { class: "rotulo-forte" });

  const mira = el("line", { y1: m.topo, y2: m.topo + area.a, class: "mira", opacity: 0 }, svg);
  const marcador = el("circle", { r: 4, style: "fill:var(--serie-3);stroke:var(--superficie)", "stroke-width": 2, opacity: 0 }, svg);
  const camada = el("rect", { x: m.esquerda - passo / 2, y: m.topo, width: area.l + passo, height: area.a, class: "alvo" }, svg);
  camada.addEventListener("pointermove", (e) => {
    const caixa = svg.getBoundingClientRect();
    const posicao = ((e.clientX - caixa.left) / caixa.width) * largura;
    const i = Math.max(0, Math.min(pontos.length - 1, Math.round((posicao - m.esquerda) / (passo || 1))));
    mira.setAttribute("x1", x(i));
    mira.setAttribute("x2", x(i));
    mira.setAttribute("opacity", 1);
    marcador.setAttribute("cx", x(i));
    marcador.setAttribute("cy", y(pontos[i].saldo));
    marcador.setAttribute("opacity", 1);
    mostrarDica(e, nomeMesAno(pontos[i].mes), [{ rotulo: "Saldo", valor: moeda.format(pontos[i].saldo), cor: "var(--serie-3)" }]);
  });
  camada.addEventListener("pointerleave", () => {
    mira.setAttribute("opacity", 0);
    marcador.setAttribute("opacity", 0);
    esconderDica();
  });
}

function barrasCategorias(alvo, lista, selecionada) {
  alvo.replaceChildren();
  if (!lista.length) {
    alvo.innerHTML = `<p class="vazio">Sem despesas no período.</p>`;
    return;
  }
  const largura = alvo.clientWidth;
  const linha = 30;
  const maiorNome = Math.max(...lista.map((c) => c.categoria.length));
  const m = { topo: 4, direita: 64, esquerda: Math.min(maiorNome * 6.6 + 14, largura * 0.55) };
  const altura = m.topo + lista.length * linha;
  const maximo = lista[0].total;
  const total = lista.reduce((s, c) => s + c.total, 0);
  const area = largura - m.esquerda - m.direita;

  const svg = el("svg", { viewBox: `0 0 ${largura} ${altura}`, height: altura, role: "img" }, alvo);
  svg.setAttribute("aria-label", `Despesas por categoria. A maior é ${lista[0].categoria}, com ${moeda.format(lista[0].total)}.`);
  el("line", { x1: m.esquerda, x2: m.esquerda, y1: 0, y2: altura, class: "linha-base" }, svg);

  lista.forEach((c, i) => {
    const y = m.topo + i * linha;
    const comprimento = Math.max(2, (c.total / maximo) * area);
    const grupo = el("g", { class: `barra-categoria${selecionada && selecionada !== c.categoria ? " apagada" : ""}`, tabindex: 0, role: "button" }, svg);
    grupo.setAttribute("aria-label", `${c.categoria}: ${moeda.format(c.total)}. Filtrar por esta categoria.`);
    el("rect", { x: 0, y, width: largura, height: linha, class: "alvo" }, grupo);
    texto(grupo, m.esquerda - 10, y + linha / 2 + 4, c.categoria, { "text-anchor": "end", class: "rotulo-valor" });
    el("path", { d: caminhoBarraHorizontal(m.esquerda, y + 6, comprimento, linha - 12), style: "fill:var(--serie-2)" }, grupo);
    texto(grupo, m.esquerda + comprimento + 8, y + linha / 2 + 4, compacto.format(c.total), { class: "rotulo-valor" });

    const escolher = () => definirFiltro({ categoria: filtro.categoria === c.categoria ? "" : c.categoria });
    grupo.addEventListener("click", escolher);
    grupo.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        escolher();
      }
    });
    grupo.addEventListener("pointermove", (e) =>
      mostrarDica(e, c.categoria, [
        { rotulo: "Total", valor: moeda.format(c.total), cor: "var(--serie-2)" },
        { rotulo: "Das despesas", valor: pct.format(c.total / total) },
      ]),
    );
    grupo.addEventListener("pointerleave", esconderDica);
  });
}

function tabela(alvo, cabecalhos, linhas, classe = "") {
  const t = document.createElement("table");
  if (classe) t.className = classe;
  const cab = t.createTHead().insertRow();
  for (const [rotulo, numerico] of cabecalhos) {
    const th = document.createElement("th");
    th.textContent = rotulo;
    if (numerico) th.className = "num";
    cab.append(th);
  }
  const corpo = t.createTBody();
  for (const linha of linhas) {
    const tr = corpo.insertRow();
    linha.forEach((valor, i) => {
      const td = tr.insertCell();
      td.textContent = valor;
      if (cabecalhos[i][1]) td.className = "num";
    });
  }
  alvo.replaceChildren(t);
}

const SETA_CIMA = `<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 3l5 6H3z" fill="currentColor"/></svg>`;
const SETA_BAIXO = `<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 13l5-6H3z" fill="currentColor"/></svg>`;

function cartao({ rotulo, valor, delta, subirEhBom, textoDelta }) {
  const div = document.createElement("div");
  div.className = "cartao";
  div.innerHTML = `<p class="cartao__rotulo"></p><p class="cartao__valor"></p><p class="cartao__delta"></p>`;
  div.querySelector(".cartao__rotulo").textContent = rotulo;
  div.querySelector(".cartao__valor").textContent = valor;
  const linhaDelta = div.querySelector(".cartao__delta");
  if (delta == null || textoDelta == null) {
    linhaDelta.textContent = textoDelta ?? "Sem período anterior para comparar";
  } else {
    const subiu = delta > 0;
    const bom = delta === 0 ? null : subiu === subirEhBom;
    if (bom !== null) linhaDelta.classList.add(bom ? "cartao__delta--bom" : "cartao__delta--ruim");
    linhaDelta.innerHTML = `${delta === 0 ? "" : subiu ? SETA_CIMA : SETA_BAIXO}<span></span>`;
    linhaDelta.querySelector("span").textContent = textoDelta;
  }
  return div;
}

function desenharCartoes() {
  const atual = calc.resumo(dados, filtro);
  const periodo = calc.periodoAnterior(listaMeses, filtro);
  const anterior = periodo ? calc.resumo(dados, { ...periodo, categoria: filtro.categoria }) : null;
  const sufixo = periodo ? ` vs ${nomeMesAno(periodo.de)}${periodo.de === periodo.ate ? "" : "–" + nomeMesAno(periodo.ate)}` : "";
  const variacaoTexto = (a, b) => {
    const v = calc.variacao(a, b);
    return v == null ? null : `${v > 0 ? "+" : ""}${pct.format(v)}${sufixo}`;
  };
  const pontos = (a, b) => (a == null || b == null ? null : `${a - b > 0 ? "+" : ""}${((a - b) * 100).toFixed(1).replace(".", ",")} p.p.${sufixo}`);

  const cartoes = filtro.categoria
    ? [
        { rotulo: `Gasto em ${filtro.categoria}`, valor: moeda.format(atual.gastoCategoria), delta: anterior && calc.variacao(atual.gastoCategoria, anterior.gastoCategoria), subirEhBom: false, textoDelta: anterior && variacaoTexto(atual.gastoCategoria, anterior.gastoCategoria) },
        { rotulo: "Parte das despesas", valor: atual.participacao == null ? "–" : pct.format(atual.participacao), delta: anterior && atual.participacao - anterior.participacao, subirEhBom: false, textoDelta: anterior && pontos(atual.participacao, anterior.participacao) },
        { rotulo: "Transações", valor: String(atual.transacoes), textoDelta: anterior ? `${anterior.transacoes}${sufixo}` : null },
        { rotulo: "Ticket médio", valor: atual.ticketMedio == null ? "–" : moeda.format(atual.ticketMedio), delta: anterior && calc.variacao(atual.ticketMedio, anterior.ticketMedio), subirEhBom: false, textoDelta: anterior && variacaoTexto(atual.ticketMedio, anterior.ticketMedio) },
      ]
    : [
        { rotulo: "Receitas", valor: moeda.format(atual.receitas), delta: anterior && calc.variacao(atual.receitas, anterior.receitas), subirEhBom: true, textoDelta: anterior && variacaoTexto(atual.receitas, anterior.receitas) },
        { rotulo: "Despesas", valor: moeda.format(atual.despesas), delta: anterior && calc.variacao(atual.despesas, anterior.despesas), subirEhBom: false, textoDelta: anterior && variacaoTexto(atual.despesas, anterior.despesas) },
        { rotulo: "Resultado", valor: moeda.format(atual.resultado), delta: anterior && atual.resultado - anterior.resultado, subirEhBom: true, textoDelta: anterior && `${atual.resultado - anterior.resultado > 0 ? "+" : "−"}${moeda.format(Math.abs(atual.resultado - anterior.resultado))}${sufixo}` },
        { rotulo: "Taxa de poupança", valor: atual.taxaPoupanca == null ? "–" : pct.format(atual.taxaPoupanca), delta: anterior && atual.taxaPoupanca - anterior.taxaPoupanca, subirEhBom: true, textoDelta: anterior && pontos(atual.taxaPoupanca, anterior.taxaPoupanca) },
      ];
  $("#cartoes").replaceChildren(...cartoes.map(cartao));
}

const ATALHOS = [
  { rotulo: "Ano todo", de: "2026-01", ate: "2026-12" },
  { rotulo: "1º semestre", de: "2026-01", ate: "2026-06" },
  { rotulo: "2º semestre", de: "2026-07", ate: "2026-12" },
  { rotulo: "Último trimestre", de: "2026-10", ate: "2026-12" },
];

function preencherControles() {
  const opcoesMeses = listaMeses.map((m) => new Option(nomeMesAno(m), m));
  $("#de").replaceChildren(...opcoesMeses.map((o) => o.cloneNode(true)));
  $("#ate").replaceChildren(...opcoesMeses);
  const categorias = calc.porCategoria(dados, { de: listaMeses[0], ate: listaMeses.at(-1) }).map((c) => c.categoria);
  $("#categoria").replaceChildren(new Option("Todas", ""), ...categorias.map((c) => new Option(c, c)));
  $("#atalhos").replaceChildren(
    ...ATALHOS.map((a) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = a.rotulo;
      b.addEventListener("click", () => definirFiltro({ de: a.de, ate: a.ate }));
      return b;
    }),
  );
  $("#de").addEventListener("change", (e) => definirFiltro({ de: e.target.value, ate: e.target.value > filtro.ate ? e.target.value : filtro.ate }));
  $("#ate").addEventListener("change", (e) => definirFiltro({ ate: e.target.value, de: e.target.value < filtro.de ? e.target.value : filtro.de }));
  $("#categoria").addEventListener("change", (e) => definirFiltro({ categoria: e.target.value }));
  $("#limpar").addEventListener("click", () => definirFiltro({ de: listaMeses[0], ate: listaMeses.at(-1), categoria: "" }));
}

function definirFiltro(mudancas) {
  Object.assign(filtro, mudancas);
  const parametros = new URLSearchParams({ de: filtro.de, ate: filtro.ate });
  if (filtro.categoria) parametros.set("categoria", filtro.categoria);
  history.replaceState(null, "", `#${parametros}`);
  desenhar();
}

function lerFiltroDaUrl() {
  const p = new URLSearchParams(location.hash.slice(1));
  const valido = (m) => listaMeses.includes(m);
  filtro.de = valido(p.get("de")) ? p.get("de") : listaMeses[0];
  filtro.ate = valido(p.get("ate")) && p.get("ate") >= filtro.de ? p.get("ate") : listaMeses.at(-1);
  filtro.categoria = calc.porCategoria(dados, { de: listaMeses[0], ate: listaMeses.at(-1) }).some((c) => c.categoria === p.get("categoria")) ? p.get("categoria") : "";
}

function desenhar() {
  $("#de").value = filtro.de;
  $("#ate").value = filtro.ate;
  $("#categoria").value = filtro.categoria;
  for (const [i, b] of [...$("#atalhos").children].entries()) {
    b.setAttribute("aria-pressed", ATALHOS[i].de === filtro.de && ATALHOS[i].ate === filtro.ate);
  }
  const quantidade = listaMeses.indexOf(filtro.ate) - listaMeses.indexOf(filtro.de) + 1;
  $("#descricao-periodo").textContent =
    `${nomeMesAno(filtro.de)}${quantidade > 1 ? " a " + nomeMesAno(filtro.ate) : ""} · ${quantidade} ${quantidade > 1 ? "meses" : "mês"}` +
    (filtro.categoria ? ` · categoria ${filtro.categoria}` : "");

  desenharCartoes();

  const mensais = calc.porMes(dados, filtro);
  const chaves = filtro.categoria ? ["despesas"] : ["receitas", "despesas"];
  $("#titulo-mensal").textContent = filtro.categoria ? `Gastos com ${filtro.categoria} por mês` : "Receitas e despesas por mês";
  $("#sub-mensal").textContent = filtro.categoria ? "Só as despesas da categoria escolhida" : "Investimentos não contam como despesa";
  $("#legenda-mensal").innerHTML = chaves.length > 1 ? chaves.map((k) => `<li><i style="--c:${SERIES[k].cor}"></i>${SERIES[k].nome}</li>`).join("") : "";
  barrasMensais($("#grafico-mensal"), mensais, chaves);
  tabela(
    $("#tabela-mensal"),
    [["Mês"], ...chaves.map((k) => [SERIES[k].nome, true]), ...(chaves.length > 1 ? [["Resultado", true]] : [])],
    mensais.map((p) => [nomeMesAno(p.mes), ...chaves.map((k) => moeda.format(p[k])), ...(chaves.length > 1 ? [moeda.format(p.receitas - p.despesas)] : [])]),
  );

  const saldo = calc.saldoMensal(dados, filtro);
  linhaSaldo($("#grafico-saldo"), saldo);
  tabela($("#tabela-saldo"), [["Mês"], ["Saldo", true]], saldo.map((p) => [nomeMesAno(p.mes), moeda.format(p.saldo)]));

  const categorias = calc.porCategoria(dados, filtro);
  const total = categorias.reduce((s, c) => s + c.total, 0);
  barrasCategorias($("#grafico-categorias"), categorias, filtro.categoria);
  tabela($("#tabela-categorias"), [["Categoria"], ["Total", true], ["Parte", true]], categorias.map((c) => [c.categoria, moeda.format(c.total), pct.format(c.total / total)]));

  $("#sub-maiores").textContent = filtro.categoria
    ? `Em ${filtro.categoria}, no período escolhido`
    : "No período escolhido, sem contar o aluguel (gasto fixo)";
  const maiores = calc.maioresDespesas(dados, filtro);
  if (maiores.length) {
    tabela(
      $("#maiores"),
      [["Data"], ["Descrição"], ["Categoria"], ["Valor", true]],
      maiores.map((t) => [`${t.data.slice(8, 10)}/${t.data.slice(5, 7)}`, t.descricao || "(sem descrição)", t.categoria, moeda.format(Math.abs(t.valor))]),
      "maiores",
    );
  } else {
    $("#maiores").innerHTML = `<p class="vazio">Nenhuma despesa no período.</p>`;
  }
}

function desenharQualidade() {
  const q = dados.qualidade;
  const itens = [
    ["Linhas lidas", q.linhas_lidas],
    ["Transações válidas", q.linhas_validas],
    ["Duplicadas removidas", q.duplicadas_removidas],
    ["Inválidas removidas", q.invalidas_removidas],
    ["Descrições padronizadas", q.descricoes_padronizadas],
    ["Saldos que não conferem", q.inconsistencias_de_saldo],
  ];
  $("#qualidade").innerHTML = itens.map(() => `<div><dt></dt><dd></dd></div>`).join("");
  [...$("#qualidade").children].forEach((div, i) => {
    div.querySelector("dt").textContent = itens[i][0];
    div.querySelector("dd").textContent = itens[i][1].toLocaleString("pt-BR");
  });
}

async function iniciar() {
  dados = await (await fetch("dados.json")).json();
  listaMeses = calc.meses(dados);
  $("#titular").textContent = `${dados.titular} · conta ${dados.conta}`;
  preencherControles();
  lerFiltroDaUrl();
  desenharQualidade();
  desenhar();

  let agendado = false;
  new ResizeObserver(() => {
    if (agendado) return;
    agendado = true;
    requestAnimationFrame(() => {
      agendado = false;
      desenhar();
    });
  }).observe($("main"));
}

iniciar();
