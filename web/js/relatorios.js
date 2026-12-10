// Relatórios prontos (Sprint 2): escolhe, filtra, vê na tela e baixa em Excel ou PDF.
import { api, h, icone, somarDias } from "./comum.js";
import * as nav from "./nav.js";

const main = document.getElementById("conteudo");
let lista, catalogo, etapas, atual = null, pedido = 0;
const q = new URLSearchParams(location.search);
const hoje = new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10);  // Brasília
const campos = {
  de: h("input", { type: "date", value: hoje.slice(0, 8) + "01" }),
  ate: h("input", { type: "date", value: hoje }),
  marca: h("select"), tipo: h("select"), etapa: h("select"), pessoa_id: h("select"),
};
const menu = h("nav", { class: "rel-menu", "aria-label": "Relatórios" });
const saida = h("section", { class: "rel-saida" });

async function iniciar() {
  try { await nav.montar({ area: "relatorios", atual: "relatorios" }); } catch (_) { return; }
  [lista, catalogo, etapas] = await Promise.all([api("/api/relatorios"), api("/api/catalogo"), api("/api/etapas")]);
  const op = (sel, vazio, itens) => sel.append(h("option", { value: "" }, vazio), ...itens.map(([v, t]) => h("option", { value: v }, t)));
  op(campos.marca, "Todas", catalogo.marcas.map((m) => [m.codigo, m.nome]));
  op(campos.tipo, "Todos", catalogo.tipos.map((t) => [t.codigo, t.nome]));
  campos.etapa.append(...etapas.map((e) => h("option", { value: e.codigo }, e.nome)));
  campos.etapa.value = "digitalizacao";
  op(campos.pessoa_id, "Todos", catalogo.pessoas.filter((p) => p.ativo).map((p) => [p.id, p.nome]));
  for (const c of Object.values(campos)) c.addEventListener("change", gerar);
  menu.append(...lista.map((r) => h("button", { type: "button", class: "rel-item", "data-codigo": r.codigo, onclick: () => escolher(r) },
    h("strong", {}, r.nome), h("span", {}, r.descricao))));
  main.classList.add("rel-pagina");
  main.append(h("h1", { style: "font-size:28px" }, "Relatórios"), h("div", { class: "rel-grade" }, menu, saida));
  escolher(lista.find((r) => r.codigo === q.get("r")) || lista[0]);
}

function escolher(r) {
  atual = r;
  menu.querySelectorAll(".rel-item").forEach((b) => b.setAttribute("aria-current", String(b.dataset.codigo === r.codigo)));
  history.replaceState(null, "", `?r=${r.codigo}`);
  gerar();
}

function parametros(formato) {
  const p = new URLSearchParams({ formato });
  if (atual.usa_periodo) { p.set("de", campos.de.value); p.set("ate", campos.ate.value); }
  for (const k of ["marca", "tipo"]) if (campos[k].value) p.set(k, campos[k].value);
  if (atual.parametro === "etapa") p.set("etapa", campos.etapa.value);
  if (["por-responsavel", "lista-responsavel", "tempo-etapa"].includes(atual.codigo) && campos.pessoa_id.value) p.set("pessoa_id", campos.pessoa_id.value);
  return p;
}

async function gerar() {
  const pede = (rot, el) => h("label", { class: "campo" }, rot, el);
  const atalhos = atual.usa_periodo ? h("div", { class: "chips" },
    [["Este mês", hoje.slice(0, 8) + "01", hoje], ["Últimos 7 dias", somarDias(hoje, -6), hoje], ["Últimos 30 dias", somarDias(hoje, -29), hoje]]
      .map(([t, de, ate]) => h("button", { type: "button", class: "chip", "aria-pressed": String(campos.de.value === de && campos.ate.value === ate),
        onclick: () => { campos.de.value = de; campos.ate.value = ate; gerar(); } }, t))) : null;
  const filtros = h("div", { class: "rel-filtros" },
    atual.usa_periodo ? [pede("De", campos.de), pede("Até", campos.ate)] : null,
    atual.parametro === "etapa" ? pede("Etapa", campos.etapa) : null,
    ["por-responsavel", "lista-responsavel", "tempo-etapa"].includes(atual.codigo) ? pede("Responsável", campos.pessoa_id) : null,
    pede("Marca", campos.marca), pede("Tipo", campos.tipo));
  const tabela = h("div", { class: "tabela-caixa" }, h("p", { class: "suave", style: "padding:16px;margin:0" }, "Carregando…"));
  const botoes = h("div", { style: "display:flex;gap:10px;flex-wrap:wrap" },
    h("a", { class: "btn btn-pri btn-sm", href: `/api/relatorios/${atual.codigo}?${parametros("xlsx")}` }, icone.baixar(), "Excel (.xlsx)"),
    h("a", { class: "btn btn-sm btn-contorno", href: `/api/relatorios/${atual.codigo}?${parametros("pdf")}` }, icone.baixar(), "PDF"));
  const info = h("p", { class: "pequeno suave", style: "margin:0" });
  // replaceChildren escreve "null" para filho nulo (relatório sem período): só os que existem.
  saida.replaceChildren(...[h("div", { style: "display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:flex-start" },
    h("div", { style: "display:flex;flex-direction:column;gap:4px" }, h("h2", { style: "font-size:20px" }, atual.nome), h("span", { class: "pequeno suave" }, atual.descricao)), botoes),
    atalhos, filtros, info, tabela].filter(Boolean));
  const meu = ++pedido;  // trocar de relatório no meio da carga: a resposta antiga não sobrescreve a nova
  try {
    const url = `/api/relatorios/${atual.codigo}?${parametros("json")}`;
    let r;
    // "Failed to fetch" = a conexão caiu antes da resposta (rede, ou o app reiniciando): tenta mais uma vez.
    try { r = await api(url); } catch (e) { if (e instanceof TypeError) { await new Promise((ok) => setTimeout(ok, 1500)); r = await api(url); } else throw e; }
    if (meu !== pedido) return;
    info.textContent = `${r.total} registro(s) · gerado em ${r.gerado_em}`;
    tabela.replaceChildren(r.linhas.length ? h("table", { style: "min-width:0" },
      h("thead", {}, h("tr", {}, r.colunas.map((c) => h("th", {}, c)))),
      h("tbody", {}, r.linhas.map((l) => h("tr", { style: ["Total", "Média"].includes(l[0]) ? "font-weight:700" : "" }, l.map((v, i) =>
        h("td", { class: typeof v === "number" ? "dir" : "" }, i === r.colunas.indexOf("codProduto") && /^\d+$/.test(v) ? h("a", { href: `/pc/ref.html?cod=${v}` }, v) : v ?? ""))))))
      : h("p", { class: "suave", style: "padding:16px;margin:0" }, "Nenhum registro com esses filtros."));
  } catch (e) {
    if (meu !== pedido) return;
    const rede = e instanceof TypeError;
    tabela.replaceChildren(h("div", { style: "padding:16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap" },
      h("p", { class: "erro", style: "margin:0" }, rede ? "Sem resposta do servidor. Confira a internet e tente de novo." : e.message),
      h("button", { type: "button", class: "btn btn-sm", onclick: gerar }, "Tentar de novo")));
  }
}

iniciar();
