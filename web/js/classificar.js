// Classificar fotos (spec itens 21 e 22): grade de miniaturas de um papel, sugestão da IA e troca em lote.
// A IA só sugere; o papel muda quando alguém aplica.
import { api, h, toast } from "./comum.js";
import * as nav from "./nav.js";

const main = document.getElementById("conteudo");
const CONF = { alta: "alta", media: "média", baixa: "baixa" };
let me, papeis, nomePapel, ia, fotos = [];
const marcadas = new Set();

const selPapel = h("select", { "aria-label": "Papel das fotos mostradas" });
const selFiltro = h("select", { "aria-label": "Filtro de sugestão" },
  h("option", { value: "" }, "Todas"), h("option", { value: "sem" }, "Sem sugestão"),
  h("option", { value: "alta" }, "Sugestão com confiança alta"), h("option", { value: "outras" }, "Sugestão média ou baixa"));
const selDestino = h("select", { "aria-label": "Papel a aplicar" });
const info = h("span", { class: "pequeno suave" });
const progresso = h("span", { class: "pequeno", role: "status" });
const erros = h("ul", { class: "cl-erros" });
const grade = h("div", { class: "cl-grade" });
const btnIa = h("button", { type: "button", class: "btn btn-pri btn-sm", onclick: sugerirTodas }, "Sugerir com IA");
const btnAplicar = h("button", { type: "button", class: "btn btn-sm", onclick: () => aplicar(() => selDestino.value) }, "Aplicar às marcadas");
const btnAceitar = h("button", { type: "button", class: "btn btn-sm", onclick: () => aplicar((f) => f.papel_sugerido) }, "Aceitar sugestões das marcadas");

async function iniciar() {
  try { me = await nav.montar({ area: "referencias", atual: "classificar" }); } catch (_) { return; }
  [papeis, ia] = await Promise.all([api("/api/papeis"), api("/api/sugestao")]);
  nomePapel = Object.fromEntries(papeis.map((p) => [p.codigo, p.nome]));
  selPapel.append(...papeis.map((p) => h("option", { value: p.codigo, selected: p.codigo === "a-classificar" }, p.nome)));
  selDestino.append(...papeis.map((p) => h("option", { value: p.codigo }, p.nome)));
  selPapel.addEventListener("change", carregar);
  selFiltro.addEventListener("change", desenhar);
  const podeIa = ia.ligada && me.areas.includes("cadastros");
  main.append(
    h("div", { class: "linha-tit" }, h("h1", { style: "font-size:28px" }, "Classificar fotos"), info),
    h("p", { class: "pequeno suave", style: "margin:0;max-width:760px;line-height:1.45" },
      "Marque as fotos e aplique um papel. ", podeIa ? "\"Sugerir com IA\" olha a miniatura de cada foto sem sugestão e propõe um papel; nada muda até você aplicar." :
        ia.ligada ? "As sugestões da IA são pedidas por um administrador." : "A sugestão por IA está desligada (falta a chave no servidor)."),
    h("div", { class: "cl-barra" }, h("label", { class: "campo" }, "Mostrar", selPapel), h("label", { class: "campo" }, "Sugestão", selFiltro),
      podeIa ? btnIa : null, progresso),
    h("div", { class: "cl-barra" },
      h("button", { type: "button", class: "btn btn-sm btn-contorno", onclick: () => marcar((f) => true) }, "Marcar todas"),
      h("button", { type: "button", class: "btn btn-sm btn-contorno", onclick: () => marcar((f) => f.sugestao_confianca === "alta") }, "Marcar as de confiança alta"),
      h("button", { type: "button", class: "btn btn-sm btn-contorno", onclick: () => { marcadas.clear(); desenhar(); } }, "Desmarcar"),
      btnAceitar, h("span", { class: "pequeno" }, "ou"), selDestino, btnAplicar),
    erros, grade);
  await carregar();
}

async function carregar() {
  marcadas.clear();
  grade.replaceChildren(h("p", { class: "suave" }, "Carregando…"));
  fotos = await api(`/api/fotos?papel=${encodeURIComponent(selPapel.value)}`);
  desenhar();
}

function visiveis() {
  const f = selFiltro.value;
  return fotos.filter((x) => !f || (f === "sem" ? !x.papel_sugerido : f === "alta" ? x.sugestao_confianca === "alta" : x.papel_sugerido && x.sugestao_confianca !== "alta"));
}

function marcar(cond) { visiveis().filter(cond).forEach((f) => marcadas.add(f.id)); desenhar(); }

function desenhar() {
  const lista = visiveis();
  const semSug = fotos.filter((f) => !f.papel_sugerido).length;
  info.textContent = `${fotos.length} foto(s) em ${nomePapel[selPapel.value]} · ${semSug} sem sugestão · ${marcadas.size} marcada(s)`;
  btnIa.textContent = semSug ? `Sugerir com IA (${semSug})` : "Sugerir com IA";
  btnIa.disabled = !semSug;
  btnAplicar.disabled = btnAceitar.disabled = !marcadas.size;
  grade.replaceChildren(...(lista.length ? lista.map(cartao) : [h("p", { class: "suave" }, "Nenhuma foto aqui.")]));
}

function cartao(f) {
  const sim = marcadas.has(f.id);
  const alternar = () => { sim ? marcadas.delete(f.id) : marcadas.add(f.id); desenhar(); };
  return h("div", { class: "cl-item", role: "checkbox", "aria-checked": String(sim), tabindex: "0", onclick: alternar,
    onkeydown: (e) => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); alternar(); } } },
    h("input", { type: "checkbox", checked: sim, tabindex: "-1", "aria-hidden": "true" }),
    h("img", { src: `/api/fotos/${f.id}/miniatura`, alt: f.nome, loading: "lazy" }),
    h("div", { style: "display:flex;justify-content:space-between;gap:6px;align-items:center" },
      h("a", { class: "cl-cod", href: `/pc/ref.html?cod=${encodeURIComponent(f.cod_produto)}`, target: "_blank", onclick: (e) => e.stopPropagation() }, f.cod_produto),
      h("a", { class: "pequeno", href: `/api/fotos/${f.id}/original`, target: "_blank", onclick: (e) => e.stopPropagation() }, "original")),
    f.papel_sugerido
      ? h("span", { class: `cl-sug ${f.sugestao_confianca}` }, `IA: ${f.papel_sugerido === "a-classificar" ? "não sabe" : nomePapel[f.papel_sugerido]} (${CONF[f.sugestao_confianca] || ""})`)
      : h("span", { class: "cl-sug" }, "sem sugestão"));
}

// Uma foto por chamada, 3 de cada vez: o progresso aparece e um erro não para as outras.
async function sugerirTodas() {
  const fila = fotos.filter((f) => !f.papel_sugerido);
  let feitas = 0, falhas = 0, parar = false;
  btnIa.disabled = true;
  erros.replaceChildren();
  const trabalhador = async () => {
    while (fila.length && !parar) {
      const f = fila.shift();
      try { Object.assign(f, await api(`/api/fotos/${f.id}/sugerir`, { method: "POST" })); feitas++; }
      catch (e) {
        falhas++;
        if (e.status === 502 || e.status === 503) { parar = true; erros.append(h("li", {}, e.message)); }
      }
      progresso.textContent = `IA: ${feitas} de ${feitas + fila.length + falhas}${falhas ? ` · ${falhas} com erro` : ""}…`;
      if (feitas % 6 === 0) desenhar();
    }
  };
  await Promise.all([trabalhador(), trabalhador(), trabalhador()]);
  progresso.textContent = `IA: ${feitas} sugestão(ões) prontas${falhas ? `, ${falhas} com erro` : ""}.`;
  desenhar();
}

async function aplicar(destinoDe) {
  const alvo = fotos.filter((f) => marcadas.has(f.id));
  const linhas = [];
  let ok = 0;
  btnAplicar.disabled = btnAceitar.disabled = true;
  for (const f of alvo) {
    const papel = destinoDe(f);
    if (!papel || papel === f.papel) continue;
    try { await api(`/api/fotos/${f.id}/papel`, { method: "PUT", json: { papel } }); ok++; marcadas.delete(f.id); f.papel = papel; }
    catch (e) { linhas.push(h("li", {}, `${f.cod_produto} (${f.nome}): ${e.message}`)); }
  }
  fotos = fotos.filter((f) => f.papel === selPapel.value);
  erros.replaceChildren(...linhas);
  toast(`${ok} foto(s) reclassificada(s)${linhas.length ? `, ${linhas.length} com erro` : ""}.`);
  desenhar();
}

iniciar();
