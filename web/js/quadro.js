// Quadro: uma coluna por etapa. Administrador arrasta o cartão (ou usa "Mover para…" no celular);
// quem só tem quadro_ver vê sem mexer. Recebido AMC entra colando a lista de códigos.
import { api, h, toast, etiquetaServico } from "./comum.js";
import * as nav from "./nav.js";
import { mover } from "./etapas-ui.js";

const main = document.getElementById("conteudo");
let me, catalogo, colunas = [], podeMover = false, arrastado = null;
const filtro = { q: "", marca: "", tipo: "", dif: "", servico: "" };
const area = h("div", { class: "colunas" });
const resumo = h("span", { class: "pequeno suave" });

async function iniciar() {
  try { me = await nav.montar({ area: "quadro_ver", atual: "quadro" }); } catch (_) { return; }
  podeMover = me.areas.includes("quadro_mover");
  catalogo = await api("/api/catalogo");
  const sel = (rot, lista, chave) => h("select", { "aria-label": rot, onchange: (e) => { filtro[chave] = e.target.value; desenhar(); } },
    h("option", { value: "" }, rot), ...lista.map(([v, t]) => h("option", { value: v }, t)));
  const busca = h("input", { type: "search", placeholder: "Buscar codProduto", "aria-label": "Buscar codProduto",
    oninput: (e) => { filtro.q = e.target.value.trim(); desenhar(); } });
  const receber = h("section", { class: "cartao receber", hidden: true });
  const lote = h("section", { class: "cartao receber", hidden: true });
  main.append(
    h("div", { class: "linha-tit" }, h("h1", { style: "font-size:28px" }, "Quadro"), resumo),
    h("div", { class: "filtros" }, busca,
      sel("Todas as marcas", catalogo.marcas.map((m) => [m.codigo, m.nome]), "marca"),
      sel("Todos os tipos", catalogo.tipos.map((t) => [t.codigo, t.nome]), "tipo"),
      sel("Toda dificuldade", [["basico", "Básico"], ["medio", "Médio"], ["complexo", "Complexo"], ["sem", "Sem classificação"]], "dif"),
      sel("Todo serviço", [["convertido", "Convertido"], ["conf_grad", "Conf. e Grad."], ["sem", "Sem serviço"]], "servico"),
      podeMover ? h("button", { class: "btn btn-contorno btn-sm", style: "height:44px", type: "button",
        onclick: () => { receber.hidden = !receber.hidden; if (!receber.hidden) receber.querySelector("textarea").focus(); } }, "Receber referências") : null,
      podeMover ? h("button", { class: "btn btn-contorno btn-sm", style: "height:44px", type: "button",
        onclick: () => { lote.hidden = !lote.hidden; if (!lote.hidden) lote.querySelector("textarea").focus(); } }, "Entregar / faturar em lote") : null),
    podeMover ? montarReceber(receber) : receber,
    podeMover ? montarLote(lote) : lote,
    podeMover ? h("p", { class: "pequeno suave", style: "margin:0" }, "Arraste o cartão para outra coluna. No celular, use “Mover para…” no cartão.") : null,
    area);
  await carregar();
}

function montarReceber(caixa) {
  const txt = h("textarea", { rows: 5, placeholder: "Cole os códigos recebidos da AMC, um por linha ou separados por vírgula" });
  const saida = h("p", { class: "pequeno", style: "margin:0" });
  const btn = h("button", { class: "btn btn-pri btn-sm", type: "button", onclick: async () => {
    btn.disabled = true;
    try {
      const r = await api("/api/recebimentos", { method: "POST", json: { codigos: txt.value } });
      saida.replaceChildren(`${r.novas.length} nova(s), ${r.existentes.length} já existia(m).`,
        r.invalidos.length ? h("span", { class: "erro" }, ` Inválidos: ${r.invalidos.join(", ")}`) : "");
      if (!r.invalidos.length) txt.value = "";
      await carregar();
    } catch (e) { toast(e.message); }
    btn.disabled = false;
  } }, "Registrar Recebido AMC");
  caixa.append(h("label", { class: "campo" }, "Recebido AMC (data e hora de agora)", txt),
    h("div", { style: "display:flex;gap:12px;align-items:center;flex-wrap:wrap" }, btn, saida));
  return caixa;
}

function montarLote(caixa) {
  const txt = h("textarea", { rows: 6, placeholder: "Cole os códigos, um por linha. Pode colar data e código do Excel (21/10/2026  22202903): a data da linha vale para aquele código." });
  const para = h("select", { "aria-label": "Levar para" },
    h("option", { value: "faturado" }, "Faturado"), h("option", { value: "entregue" }, "Entregue AMC"));
  const nf = h("input", { type: "text", placeholder: "NF", "aria-label": "NF", style: "width:120px" });
  const data = h("input", { type: "date", "aria-label": "Data (quando a linha não traz)" });
  const saida = h("div", { class: "pequeno" });
  let conferido = "";
  const corpo = () => ({ codigos: txt.value, para: para.value, nf: para.value === "faturado" ? nf.value : null, data: data.value || null });
  const chave = () => JSON.stringify(corpo());
  const lista = (rot, itens) => itens.length ? h("p", { style: "margin:4px 0" }, h("b", {}, `${rot} (${itens.length}): `), itens.join(", ")) : null;
  const mostrar = (r) => {
    const dia = (iso) => new Date(iso).toLocaleDateString("pt-BR", { timeZone: "America/Sao_Paulo" });
    saida.replaceChildren(...[
      h("p", { style: "margin:4px 0" }, h("b", {}, r.simulado ? `Prévia: ${r.aplicadas.length} referência(s) vão mudar.` : `${r.aplicadas.length} referência(s) atualizada(s).`)),
      lista(r.simulado ? "Vão mudar" : "Mudaram", r.aplicadas.map((a) => `${a.cod} (${a.de} → ${dia(a.em)})`)),
      lista("Já estavam lá", r.ja_estavam),
      lista("Já estão adiante, ficam como estão", r.adiante.map((a) => `${a.cod} (${a.etapa})`)),
      lista("Não existem no app", r.nao_encontradas),
      lista("Repetidas na lista", r.repetidas),
      r.invalidos.length ? h("p", { class: "erro", style: "margin:4px 0" }, `Inválidos: ${r.invalidos.join(", ")}`) : null,
    ].filter(Boolean));  // replaceChildren escreve "null" na tela
  };
  const aplicar = h("button", { class: "btn btn-pri btn-sm", type: "button", disabled: true, onclick: async () => {
    if (chave() !== conferido) { aplicar.disabled = true; return; }
    aplicar.disabled = true;
    try {
      mostrar(await api("/api/lotes", { method: "POST", json: { ...corpo(), simular: false } }));
      conferido = "";
      await carregar();
    } catch (e) { toast(e.message); }
  } }, "Aplicar");
  const conferir = h("button", { class: "btn btn-contorno btn-sm", type: "button", onclick: async () => {
    conferir.disabled = true;
    try {
      const r = await api("/api/lotes", { method: "POST", json: { ...corpo(), simular: true } });
      mostrar(r);
      conferido = chave();
      aplicar.disabled = !r.aplicadas.length;
    } catch (e) { toast(e.message); }
    conferir.disabled = false;
  } }, "Conferir");
  const mudou = () => { if (chave() !== conferido) aplicar.disabled = true; nf.hidden = para.value !== "faturado"; };
  for (const el of [txt, para, nf, data]) el.addEventListener("input", mudou);
  para.addEventListener("change", mudou);
  caixa.append(h("label", { class: "campo" }, "Entregar ou faturar várias referências (fecha as etapas anteriores)", txt),
    h("div", { style: "display:flex;gap:12px;align-items:center;flex-wrap:wrap" }, para, nf, data, conferir, aplicar),
    saida);
  return caixa;
}

async function carregar() {
  colunas = await api("/api/quadro");
  desenhar();
}

function passa(c) {
  return (!filtro.q || c.cod_produto.includes(filtro.q)) && (!filtro.marca || c.marca === filtro.marca)
    && (!filtro.tipo || c.tipo === filtro.tipo) && (!filtro.dif || (c.dificuldade || "sem") === filtro.dif)
    && (!filtro.servico || (c.servico || "sem") === filtro.servico);
}

function desenhar() {
  let total = 0;
  area.replaceChildren(...colunas.map((col) => {
    const cartoes = col.cartoes.filter(passa);
    total += cartoes.length;
    const el = h("section", { class: "coluna", "aria-label": col.nome, "data-etapa": col.codigo },
      h("div", { class: "coluna-tit" }, h("span", {}, `${col.ordem} · ${col.nome}`), h("span", { class: "qtd" }, cartoes.length)),
      col.codigo === "faturado" ? h("div", { class: "coluna-sub" }, "Últimos 30 dias") : null,
      ...cartoes.map((c) => cartao(c, col)));
    if (podeMover) {
      el.addEventListener("dragover", (e) => { if (arrastado) { e.preventDefault(); el.classList.add("alvo"); } });
      el.addEventListener("dragleave", (e) => { if (!el.contains(e.relatedTarget)) el.classList.remove("alvo"); });
      el.addEventListener("drop", async (e) => {
        e.preventDefault(); el.classList.remove("alvo");
        const a = arrastado; arrastado = null;
        if (!a || a.etapa === col.codigo) return;
        await moverPara(a.cartao, col);
      });
    }
    return el;
  }));
  resumo.textContent = `${total} referência(s) no quadro`;
}

async function moverPara(c, col) {
  const r = await mover(c.cod_produto, col, catalogo, { pessoa_id: c.pessoa_id });
  if (r) await carregar();
}

function cartao(c, col) {
  const alto = c.dias !== null && c.dias >= 7 && c.status === "em_andamento";
  const el = h("article", { class: `cartao-ref${c.status === "concluida" ? " feito" : ""}`, draggable: podeMover ? "true" : null },
    h("div", { class: "linha" }, h("a", { class: "cod", href: `/pc/ref.html?cod=${c.cod_produto}` }, c.cod_produto),
      c.dificuldade_nome ? h("span", { class: `etiqueta dif-${c.dificuldade}`, style: "font-size:11px;padding:2px 8px" }, c.dificuldade_nome) : null),
    h("span", {}, [c.tipo_nome, c.marca_nome].filter(Boolean).join(" · ")),
    c.servico ? h("div", {}, Object.assign(etiquetaServico(c.servico, c.servico_nome), { style: "font-size:11px;padding:2px 8px" })) : null,
    h("div", { class: "linha" },
      h("span", {}, c.status === "concluida" ? (col.responsavel === "registro" ? "Registrado" : "Concluída") : (c.pessoa || "Sem responsável")),
      h("span", { class: alto ? "dias-alto" : "" }, c.dias === null ? "" : c.dias === 0 ? "hoje" : `${c.dias} d`)),
    c.nf ? h("span", {}, `NF ${c.nf}`) : null,
    podeMover ? h("select", { "aria-label": `Mover ${c.cod_produto} para`, onchange: async (e) => {
      const destino = colunas.find((x) => x.codigo === e.target.value);
      e.target.value = "";
      if (destino) await moverPara(c, destino);
    } }, h("option", { value: "" }, "Mover para…"), ...colunas.filter((x) => x.codigo !== col.codigo).map((x) => h("option", { value: x.codigo }, x.nome))) : null);
  if (podeMover) {
    el.addEventListener("dragstart", (e) => { arrastado = { cartao: c, etapa: col.codigo }; el.classList.add("arrastando"); e.dataTransfer.setData("text/plain", c.cod_produto); });
    el.addEventListener("dragend", () => { el.classList.remove("arrastando"); });
  }
  return el;
}

iniciar();
