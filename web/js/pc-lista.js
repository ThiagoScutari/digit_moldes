import { api, h, mb, dataCurta, etiquetaStatus, icone } from "./comum.js";

const $ = (id) => document.getElementById(id);
let todas = [], visiveis = [];
const selecionadas = new Set();

async function iniciar() {
  try { const me = await api("/api/me"); $("quem").textContent = me.login; }
  catch (_) { location.href = `/m/?volta=${encodeURIComponent(location.pathname)}`; return; }
  await carregar();
}

async function carregar() {
  todas = await api(`/api/referencias?q=${encodeURIComponent($("busca").value)}&status=${$("status").value}`);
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
      h("td", {}, h("a", { href: `/pc/ref.html?cod=${encodeURIComponent(r.cod_produto)}`, style: "font-weight:600;text-decoration:none" }, r.cod_produto)),
      h("td", {}, etiquetaStatus(r.status)),
      h("td", { class: "dir" }, r.fotos),
      h("td", { class: "dir" }, r.fotos ? mb(r.bytes) : "—"),
      h("td", {}, r.tem_piloto ? "Sim" : "Não"),
      h("td", { class: "suave" }, dataCurta(r.atualizado_em)),
      h("td", { class: "suave" }, r.criado_por_login || ""),
      h("td", { class: "dir" }, r.fotos ? h("a", { href: `/api/referencias/${r.cod_produto}/zip`, style: "font-weight:600;text-decoration:none" }, "ZIP") : ""));
  }));
  $("todas").checked = visiveis.length > 0 && visiveis.every((r) => selecionadas.has(r.cod_produto));
  barraSelecao();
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
$("status").addEventListener("change", carregar);
$("periodo").addEventListener("change", desenhar);
$("todas").addEventListener("change", (e) => { visiveis.forEach((r) => (e.target.checked ? selecionadas.add(r.cod_produto) : selecionadas.delete(r.cod_produto))); desenhar(); });
$("limpar").addEventListener("click", () => { selecionadas.clear(); desenhar(); });
$("colar").addEventListener("click", () => { $("colagem").hidden = !$("colagem").hidden; $("lista-cod").focus(); });
$("selecionar").addEventListener("click", async () => {
  const r = await api(`/api/downloads/conferir?codigos=${encodeURIComponent($("lista-cod").value)}`);
  r.encontrados.forEach((c) => selecionadas.add(c));
  $("ausentes").textContent = r.ausentes.length ? `Não encontrados: ${r.ausentes.join(", ")}` : "";
  // garante que as selecionadas apareçam mesmo fora do filtro atual
  $("busca").value = ""; $("status").value = ""; $("periodo").value = "";
  await carregar();
});

iniciar();
