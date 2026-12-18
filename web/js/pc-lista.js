import { api, h, mb, dataCurta, etiquetaStatus, etiquetaEtapa, etiquetaServico, icone } from "./comum.js";
import * as nav from "./nav.js";
import { editar, etiquetaDificuldade } from "./classificacao-ui.js";
import { abrir as abrirModal, camposDaLinha } from "./ref-modal.js";
import { excluir } from "./excluir-ui.js";

const $ = (id) => document.getElementById(id);
let todas = [], visiveis = [], catalogo, ctxModal;
const selecionadas = new Set();

async function iniciar() {
  let me;
  try { me = await nav.montar({ area: "referencias", atual: "referencias" }); } catch (_) { return; }
  const [cat, etapas, papeis] = await Promise.all([api("/api/catalogo"), api("/api/etapas"), api("/api/papeis")]);
  catalogo = cat;
  $("excluir-sel").hidden = !me.areas.includes("excluir_referencias");
  ctxModal = { papeis, definicoes: etapas, catalogo: cat, podeMover: me.areas.includes("quadro_mover") };
  const opcoes = (sel, lista) => sel.append(...lista.map(([v, t]) => h("option", { value: v }, t)));
  opcoes($("f-etapa"), etapas.map((e) => [e.codigo, e.nome]));
  opcoes($("f-tipo"), cat.tipos.map((t) => [t.codigo, `${t.codigo} · ${t.nome}`]));
  opcoes($("f-marca"), cat.marcas.map((m) => [m.codigo, `${m.codigo} · ${m.nome}`]));
  const q = new URLSearchParams(location.search);  // atalhos vindos do Quadro e do Início
  for (const [k, id] of [["etapa", "f-etapa"], ["servico", "f-servico"], ["tipo", "f-tipo"], ["marca", "f-marca"], ["dificuldade", "f-dif"]]) if (q.get(k)) $(id).value = q.get(k);
  if ([...q.keys()].length) $("periodo").value = "";
  await carregar();
}

async function carregar() {
  const p = new URLSearchParams({ q: $("busca").value, status: $("status").value, etapa: $("f-etapa").value, servico: $("f-servico").value,
    tipo: $("f-tipo").value, marca: $("f-marca").value, dificuldade: $("f-dif").value });
  todas = await api(`/api/referencias?${p}`);
  desenhar();
}

function filtroPeriodo(r) {
  const dias = $("periodo").value;
  if (!dias) return true;
  const limite = dias === "1" ? new Date(new Date().toDateString()) : new Date(Date.now() - 30 * 864e5);
  return new Date(r.atualizado_em) >= limite;
}

function desenhar() {
  visiveis = todas.filter(filtroPeriodo);
  $("totais").textContent = `${visiveis.length} referência(s) · ${mb(visiveis.reduce((s, r) => s + r.bytes, 0))}`;
  $("linhas").replaceChildren(...visiveis.map((r) => {
    const marcado = selecionadas.has(r.cod_produto);
    return h("tr", { class: marcado ? "sel" : "" },
      h("td", {}, h("input", { type: "checkbox", checked: marcado, "aria-label": `Selecionar ${r.cod_produto}`, onchange: (e) => alternar(r.cod_produto, e.target.checked) })),
      h("td", { class: "capa-td" }, h("button", { type: "button", class: "capa", "aria-label": `Abrir fotos e classificação de ${r.cod_produto}`, onclick: () => abrirModal(r.cod_produto, ctxModal, (c) => atualizarLinha(r.cod_produto, c)) },
        r.capa_id ? h("img", { src: `/api/fotos/${r.capa_id}/miniatura`, alt: "", loading: "lazy" }) : h("span", { class: "capa-vazia" }, "sem foto"))),
      h("td", {}, h("a", { href: `/pc/ref.html?cod=${encodeURIComponent(r.cod_produto)}`, style: "font-weight:600;text-decoration:none" }, r.cod_produto)),
      h("td", {}, [r.tipo_nome, r.marca_nome].filter(Boolean).join(" · ") || "—"),
      h("td", {}, etiquetaEtapa(r.etapa_nome, r.etapa_status)),
      h("td", {}, etiquetaServico(r.servico, r.servico_nome)),
      h("td", {}, h("button", { type: "button", class: "classif", "aria-label": `Editar classificação de ${r.cod_produto}`, onclick: () => classificar(r) },
        etiquetaDificuldade(r.dificuldade, r.dificuldade_nome, r.dificuldade_manual),
        r.modelagem_complexa ? h("span", { class: "pequeno suave", title: "Franzidos, drapeados ou torções" }, "franzidos") : null,
        h("span", { class: "pequeno classif-editar" }, "Editar"))),
      h("td", { class: "dir" }, r.paineis ?? "—"),
      h("td", {}, etiquetaStatus(r.status)),
      h("td", { class: "dir" }, r.fotos),
      h("td", { class: "dir" }, r.fotos ? mb(r.bytes) : "—"),
      h("td", { class: "suave" }, dataCurta(r.atualizado_em)),
      h("td", { class: "dir" }, r.fotos ? h("a", { href: `/api/referencias/${r.cod_produto}/zip`, style: "font-weight:600;text-decoration:none" }, "ZIP") : ""));
  }));
  $("todas").checked = visiveis.length > 0 && visiveis.every((r) => selecionadas.has(r.cod_produto));
  barraSelecao();
}

async function classificar(r) {
  const novo = await editar(r.cod_produto, { paineis: r.paineis, modelagem_complexa: r.modelagem_complexa, dificuldade: r.dificuldade,
    manual: !!r.dificuldade_manual }, catalogo.limites);
  if (novo) atualizarLinha(r.cod_produto, camposDaLinha(novo));
}

// Depois de salvar no modal: atualiza só a linha, sem recarregar a lista (spec item 20).
function atualizarLinha(cod, campos) {
  const r = todas.find((x) => x.cod_produto === cod);
  if (!r) return;
  Object.assign(r, campos);
  desenhar();
}

function alternar(cod, sim) { sim ? selecionadas.add(cod) : selecionadas.delete(cod); desenhar(); }

function barraSelecao() {
  const n = selecionadas.size;
  $("selecao").hidden = n === 0;
  if (!n) return;
  const sel = todas.filter((r) => selecionadas.has(r.cod_produto));
  const fotos = sel.reduce((s, r) => s + r.fotos, 0), bytes = sel.reduce((s, r) => s + r.bytes, 0);
  $("sel-texto").replaceChildren(h("strong", {}, `${n} selecionada(s)`), sel.length === n ? ` · ${fotos} fotos · cerca de ${mb(bytes)}` : "");
  const link = $("baixar-sel");
  link.replaceChildren(icone.baixar(), "Baixar ZIP");
  link.href = `/api/downloads/zip?codigos=${encodeURIComponent([...selecionadas].join(","))}`;
}

let t;
$("busca").addEventListener("input", () => { clearTimeout(t); t = setTimeout(carregar, 250); });
for (const id of ["status", "f-etapa", "f-servico", "f-tipo", "f-marca", "f-dif"]) $(id).addEventListener("change", carregar);
$("periodo").addEventListener("change", desenhar);
$("todas").addEventListener("change", (e) => { visiveis.forEach((r) => (e.target.checked ? selecionadas.add(r.cod_produto) : selecionadas.delete(r.cod_produto))); desenhar(); });
$("excluir-sel").addEventListener("click", async () => {
  // Códigos selecionados fora da lista carregada também vão (vieram do "Colar lista").
  const porCod = Object.fromEntries(todas.map((r) => [r.cod_produto, r]));
  const feitos = await excluir([...selecionadas].map((c) => porCod[c] || { cod_produto: c }));
  if (!feitos.length) return;
  feitos.forEach((c) => selecionadas.delete(c));
  await carregar();
});
$("limpar").addEventListener("click", () => { selecionadas.clear(); desenhar(); });
$("colar").addEventListener("click", () => { $("colagem").hidden = !$("colagem").hidden; $("lista-cod").focus(); });
$("selecionar").addEventListener("click", async () => {
  const r = await api(`/api/downloads/conferir?codigos=${encodeURIComponent($("lista-cod").value)}`);
  r.encontrados.forEach((c) => selecionadas.add(c));
  $("ausentes").textContent = r.ausentes.length ? `Não encontrados: ${r.ausentes.join(", ")}` : "";
  // garante que as selecionadas apareçam mesmo fora do filtro atual
  for (const id of ["busca", "status", "periodo", "f-etapa", "f-servico", "f-tipo", "f-marca", "f-dif"]) $(id).value = "";
  await carregar();
});

iniciar();
