// Meu trabalho: o que a pessoa fez no período (contas de dia feitas pelo servidor, horário de Brasília).
import { api, h, toast, somarDias, diaPorExtenso } from "./comum.js";
import * as nav from "./nav.js";

const main = document.getElementById("conteudo");
const F = { periodo: "hoje", de: "", ate: "", situacao: "todas", q: "", hoje: "" };

function intervalo() {
  const hoje = F.hoje;
  if (F.periodo === "hoje") return [hoje, hoje];
  if (F.periodo === "ontem") { const o = somarDias(hoje, -1); return [o, o]; }
  if (F.periodo === "semana") {
    const dow = new Date(`${hoje}T12:00:00Z`).getUTCDay(); // 0 = domingo
    return [somarDias(hoje, -((dow + 6) % 7)), hoje];      // de segunda até hoje
  }
  if (F.periodo === "mes") return [`${hoje.slice(0, 8)}01`, hoje];
  return [F.de || hoje, F.ate || F.de || hoje];
}

function chips(opcoes, chave, aoMudar) {
  return h("div", { class: "chips", role: "group" }, opcoes.map(([v, rot]) =>
    h("button", { type: "button", class: "chip", "aria-pressed": String(F[chave] === v), onclick: () => { F[chave] = v; aoMudar(); } }, rot)));
}

const lista = h("div", { style: "display:flex;flex-direction:column;gap:10px" });
const numeros = h("div", { class: "numeros" });
const filtros = h("div", { style: "display:flex;flex-direction:column;gap:10px" });

function desenharFiltros() {
  const datas = F.periodo === "datas" ? h("div", { class: "grade2" },
    h("label", { class: "campo" }, "De", h("input", { type: "date", value: F.de, max: F.hoje, onchange: (e) => { F.de = e.target.value; carregar(); } })),
    h("label", { class: "campo" }, "Até", h("input", { type: "date", value: F.ate, max: F.hoje, onchange: (e) => { F.ate = e.target.value; carregar(); } }))) : null;
  filtros.replaceChildren(...[
    chips([["hoje", "Hoje"], ["ontem", "Ontem"], ["semana", "Esta semana"], ["mes", "Este mês"], ["datas", "Escolher datas"]], "periodo",
      () => { if (F.periodo === "datas" && !F.de) { F.de = somarDias(F.hoje, -7); F.ate = F.hoje; } carregar(); }),
    datas,
    chips([["todas", "Todas"], ["concluidas", "Concluídas"], ["incompletas", "Incompletas"]], "situacao", carregar),
    busca].filter(Boolean));
}

let t;
const busca = h("input", { type: "search", placeholder: "Buscar codProduto", "aria-label": "Buscar codProduto", value: "",
  style: "height:44px;font-size:15px", oninput: (e) => { clearTimeout(t); F.q = e.target.value; t = setTimeout(carregar, 250); } });

function linha(i) {
  const n = `${i.fotos} foto${i.fotos === 1 ? "" : "s"}`;
  const fotos = i.fotos === i.fotos_minhas ? n : `${n} (${i.fotos_minhas} sua${i.fotos_minhas === 1 ? "" : "s"})`;
  return h("div", { class: "linha-trab" },
    h("div", { style: "display:flex;flex-direction:column;gap:2px;min-width:0" },
      h("strong", {}, i.cod_produto),
      h("span", { class: "pequeno suave" }, i.situacao === "incompleta" ? `${fotos} · ${i.faltantes === 1 ? "falta 1 obrigatória" : `faltam ${i.faltantes} obrigatórias`} · ${i.hora}` : `${fotos} · ${i.hora}`)),
    i.situacao === "concluida" ? h("span", { class: "etiqueta et-ok" }, "Concluída")
      : h("a", { class: "btn btn-sm btn-contorno", href: `/m/?cod=${encodeURIComponent(i.cod_produto)}` }, "Continuar"));
}

async function carregar() {
  desenharFiltros();
  const [de, ate] = intervalo();
  if (ate < de) { toast("A data final é anterior à inicial."); return; }
  let r;
  try { r = await api(`/api/meu-trabalho?de=${de}&ate=${ate}&situacao=${F.situacao}&q=${encodeURIComponent(F.q)}`); }
  catch (e) { toast(e.message); return; }
  numeros.replaceChildren(
    h("div", { class: "numero" }, h("b", {}, r.resumo.concluidas), h("span", {}, r.resumo.concluidas === 1 ? "concluída" : "concluídas")),
    h("div", { class: "numero" }, h("b", {}, r.resumo.incompletas), h("span", {}, r.resumo.incompletas === 1 ? "incompleta" : "incompletas")),
    h("div", { class: "numero" }, h("b", {}, r.resumo.fotos), h("span", {}, "fotos enviadas")));
  lista.replaceChildren(...(r.dias.length ? r.dias.flatMap((d) => [
    h("h2", { class: "dia-tit" }, `${d.data === r.hoje ? "Hoje, " : d.data === somarDias(r.hoje, -1) ? "Ontem, " : ""}${diaPorExtenso(d.data)} · ${d.concluidas} concluída(s)`),
    ...d.itens.map(linha)]) : [h("p", { class: "suave", style: "margin:8px 0" }, "Nada neste período.")]));
}

async function iniciar() {
  await nav.montar({ area: "meu_trabalho", atual: "meu" });
  F.hoje = (await api("/api/meu-trabalho")).hoje;
  main.append(h("h1", { style: "font-size:26px" }, "Meu trabalho"), filtros, numeros, lista);
  await carregar();
}
iniciar().catch(() => {});
