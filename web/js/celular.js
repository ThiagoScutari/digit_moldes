// App do celular: referência → passo a passo → revisão (workflow aprovado em 09/12/2026).
// Login em /entrar/; navegação e permissão por área em nav.js (Sprint 3).
import { api, ErroApi, h, icone, toast, dataCurta } from "./comum.js";
import * as fila from "./fila.js";
import * as nav from "./nav.js";

const app = document.getElementById("app");
const camera = document.getElementById("camera");
const E = { me: null, papeis: [], ref: null, passo: 0, previa: null, tela: "" };

const papel = (cod) => E.papeis.find((p) => p.codigo === cod);
const doisDigitos = (n) => String(n).padStart(2, "0");

async function iniciar() {
  try { E.me = await nav.montar({ area: "digitalizar", atual: "digitalizar" }); }
  catch (_) { return; }
  E.papeis = await api("/api/papeis");
  const cod = new URLSearchParams(location.search).get("cod");
  if (cod) {
    history.replaceState(null, "", location.pathname);
    try { E.ref = await api(`/api/referencias/${encodeURIComponent(cod)}`); telaRevisao(); }
    catch (e) { toast(e.message); telaReferencia(); }
  } else telaReferencia();
  fila.processar();
}

// A barra de navegação some na sequência de fotos (a câmera e a prévia ocupam a tela) e volta no resto.
function trocar(...filhos) { nav.esconder(E.tela === "passo"); app.replaceChildren(...filhos); window.scrollTo(0, 0); }

function cabecalhoSimples() {
  return h("header", { class: "topo" }, h("div", { class: "topo-in" },
    h("span", { class: "marca" }, "Moldes"),
    h("span", { class: "pequeno suave" }, E.me.nome)));
}

// 2 · Referência
async function telaReferencia() {
  E.tela = "referencia"; E.ref = null; E.previa = null;
  let temPiloto = true, normalizado = null, existe = false, temporizador;
  const info = h("span", { class: "ok" });
  const entrada = h("input", { inputmode: "numeric", autocomplete: "off", placeholder: "ex. 22202902", "aria-describedby": "info-cod" });
  info.id = "info-cod";
  const sim = h("button", { type: "button", class: "escolha", "aria-pressed": "true", onclick: () => piloto(true) }, "Sim");
  const nao = h("button", { type: "button", class: "escolha", "aria-pressed": "false", onclick: () => piloto(false) }, "Não");
  const grupoPiloto = h("fieldset", {}, h("legend", {}, "Tem peça piloto?"), h("div", { class: "grade2" }, sim, nao),
    h("p", { class: "pequeno suave", style: "margin:0;line-height:1.4" }, "Sem piloto, os passos de piloto frente, costas e detalhe são pulados."));
  const comecar = h("button", { class: "btn btn-pri", type: "button", disabled: true, onclick: abrirRef }, "Começar");
  function piloto(v) { temPiloto = v; sim.setAttribute("aria-pressed", String(v)); nao.setAttribute("aria-pressed", String(!v)); }

  entrada.addEventListener("input", () => {
    clearTimeout(temporizador); normalizado = null; comecar.disabled = true;
    const v = entrada.value.trim();
    if (!v) { info.textContent = ""; return; }
    temporizador = setTimeout(async () => {
      try {
        const r = await api(`/api/referencias/normalizar?cod=${encodeURIComponent(v)}`);
        normalizado = r.cod_produto; existe = r.existe;
        info.className = "ok";
        const peca = [r.tipo_nome, r.marca_nome].filter(Boolean).join(" · ");
        info.replaceChildren("Será salvo como ", h("strong", {}, r.cod_produto), peca ? ` · ${peca}` : "",
          h("br"), existe ? (r.piloto_definido ? "Já existe, abre para completar" : "Recebida da AMC, falta dizer se tem piloto") : "Referência nova");
        grupoPiloto.hidden = existe && r.piloto_definido;
        comecar.textContent = existe ? "Abrir referência" : "Começar";
        comecar.disabled = false;
      } catch (e) { info.className = "erro"; info.textContent = e.message; }
    }, 300);
  });

  async function abrirRef() {
    comecar.disabled = true;
    try { E.ref = await api("/api/referencias", { method: "POST", json: { cod_produto: normalizado, tem_piloto: temPiloto } }); irParaPrimeiroPendente(); }
    catch (e) { toast(e.message); comecar.disabled = false; }
  }

  const hoje = h("div");
  const recentes = h("section", { style: "display:flex;flex-direction:column;gap:10px;margin-top:6px" });
  trocar(cabecalhoSimples(), h("div", { class: "corpo" },
    h("h1", { style: "font-size:26px" }, "Nova digitalização"),
    h("label", { class: "campo cod" }, "codProduto", entrada, info),
    grupoPiloto, comecar, hoje, recentes));
  entrada.focus();

  // Atalho do Meu trabalho e as incompletas desta pessoa (não a lista geral, que é da área Referências).
  try {
    const [dia, pendentes] = await Promise.all([api("/api/meu-trabalho"),
      api("/api/meu-trabalho?de=2020-01-01&situacao=incompletas")]);
    const n = dia.resumo.concluidas;
    hoje.replaceChildren(h("a", { class: "item-ref", href: "/meu/" },
      h("span", { style: "display:flex;flex-direction:column;gap:2px" },
        h("strong", { style: "font-size:15px" }, n ? `Hoje você concluiu ${n} referência${n > 1 ? "s" : ""}` : "Hoje você ainda não concluiu referências"),
        h("span", { class: "pequeno suave" }, `${dia.resumo.fotos} foto(s) enviada(s) hoje`)),
      h("span", { class: "pequeno", style: "font-weight:600;color:var(--azul)" }, "Ver")));
    const lista = pendentes.dias.flatMap((d) => d.itens).slice(0, 5);
    if (lista.length) recentes.append(h("h2", { class: "suave" }, "Continuar de onde parou"),
      ...lista.map((r) => h("button", { type: "button", class: "item-ref", onclick: async () => { E.ref = await api(`/api/referencias/${r.cod_produto}`); telaRevisao(); } },
        h("span", { style: "display:flex;flex-direction:column;gap:2px" }, h("strong", { style: "font-size:17px" }, r.cod_produto),
          h("span", { class: "pequeno suave" }, `${r.fotos} foto(s) · faltam ${r.faltantes} obrigatória(s) · ${dataCurta(r.quando)}`)),
        h("span", { class: "etiqueta et-and" }, "Incompleta"))));
  } catch (_) {}
}

function papeisDaRef() { return E.ref.papeis.map(papel); }
function fotosDo(cod) { return E.ref.fotos.filter((f) => f.papel === cod); }

function irParaPrimeiroPendente() {
  const ps = papeisDaRef();
  const i = ps.findIndex((p) => fotosDo(p.codigo).length < Math.max(1, p.minimo));
  E.passo = i === -1 ? 0 : i;
  telaPasso();
}

async function recarregarRef() { E.ref = await api(`/api/referencias/${E.ref.cod_produto}`); }

// 3 e 4 · Passo a passo, com prévia e envio
async function telaPasso() {
  E.tela = "passo";
  const ps = papeisDaRef(), p = ps[E.passo], fotos = fotosDo(p.codigo);
  const naFila = (await fila.listar()).filter((i) => i.cod === E.ref.cod_produto && i.papel === p.codigo);
  const total = fotos.length + naFila.length;

  const barras = h("div", { class: "passos", style: `grid-template-columns:repeat(${ps.length},minmax(0,1fr))` },
    ps.map((q, i) => h("span", { class: i === E.passo ? "atual" : fotosDo(q.codigo).length >= Math.max(1, q.minimo) ? "feito" : "" })));
  const cab = h("header", { class: "cab" }, h("div", { class: "cab-l" },
    h("button", { class: "link", type: "button", onclick: telaReferencia }, "‹ Sair"),
    h("strong", { style: "font-size:17px" }, E.ref.cod_produto),
    h("span", { class: "pequeno suave" }, `Passo ${E.passo + 1} de ${ps.length}`)), barras);

  const titulo = h("div", { style: "display:flex;flex-direction:column;gap:8px" },
    h("span", { class: p.minimo ? "etiqueta et-obr" : "etiqueta et-opc", style: "align-self:flex-start" }, p.minimo ? "Obrigatória" : "Opcional"),
    h("h1", { style: "font-size:28px" }, `${doisDigitos(p.ordem)} · ${p.nome}`),
    h("p", { style: "margin:0;line-height:1.5;color:#3d3b37" }, p.instrucao));

  const corpo = [titulo];
  if (E.previa) {
    corpo.push(h("div", { class: "previa" }, h("img", { src: E.previa.url, alt: `Prévia: ${p.nome}` })),
      h("div", { class: "grade2" },
        h("button", { class: "btn", type: "button", onclick: () => { descartarPrevia(); camera.click(); } }, "Refazer"),
        h("button", { class: "btn btn-pri", type: "button", onclick: usarFoto }, "Usar foto")));
  } else if (total === 0) {
    corpo.push(h("div", { class: "vazio" }, h("span", {}, "Nenhuma foto ainda")));
  }

  if (fotos.length || naFila.length) {
    corpo.push(h("section", { class: "cartao", style: "display:flex;flex-direction:column;gap:10px" },
      h("h2", { class: "suave" }, "Neste passo"),
      fotos.map((f) => h("div", { class: "linha-foto" },
        h("img", { class: "thumb", src: `/api/fotos/${f.id}/miniatura`, alt: "", width: 56, height: 42 }),
        h("span", { class: "nome" }, f.nome),
        h("button", { class: "link", type: "button", "aria-label": `Apagar ${f.nome}`, onclick: () => apagar(f) }, p.maximo === 1 ? "Refazer" : "Apagar"))),
      naFila.map((i) => h("div", { class: "linha-foto" },
        h("span", { class: "thumb", style: "width:56px;height:42px" }),
        h("span", { class: "nome" }, "Enviando…", h("span", { class: "barra" }, h("span", { id: `prog-${i.id}`, style: `width:${Math.round((fila.progresso.get(i.id) || 0) * 100)}%` }))),
        h("span", { class: "pequeno suave" }, navigator.onLine ? "" : "na fila")))));
  }

  if (!E.previa && total < p.maximo) {
    corpo.push(h("button", { class: total ? "btn btn-contorno" : "btn btn-pri btn-grande", type: "button", onclick: () => camera.click() },
      icone.camera(), total ? "+ Adicionar outra" : "Tirar foto"));
  }

  if (p.codigo === "quadro-moldes") corpo.push(campoPaineis());

  const ultimo = E.passo === ps.length - 1;
  const proximoTexto = !total && !p.minimo ? "Pular ›" : ultimo ? "Revisar ›" : "Próximo ›";
  corpo.push(h("div", { class: "grade2" },
    h("button", { class: "btn", type: "button", disabled: E.passo === 0, onclick: () => { descartarPrevia(); E.passo--; telaPasso(); } }, "‹ Passo anterior"),
    h("button", { class: "btn btn-esc", type: "button", disabled: !!E.previa, onclick: () => { if (ultimo) telaRevisao(); else { E.passo++; telaPasso(); } } }, proximoTexto)),
    h("button", { class: "link", type: "button", style: "align-self:center", onclick: () => { descartarPrevia(); telaRevisao(); } }, "Ver todas"));

  trocar(cab, h("div", { class: "corpo" }, corpo));
}

// Painéis do molde (Sprint 2): opcional no celular; a dificuldade é calculada no servidor.
function campoPaineis() {
  const atual = E.ref.classificacao && E.ref.classificacao.paineis;
  const msg = h("span", { class: "pequeno suave", style: "font-weight:400" },
    E.ref.classificacao && E.ref.classificacao.dificuldade_nome ? `Dificuldade: ${E.ref.classificacao.dificuldade_nome}` : "Opcional");
  const entrada = h("input", { type: "number", inputmode: "numeric", min: "1", max: "999", value: atual ?? "", placeholder: "ex. 6" });
  entrada.addEventListener("change", async () => {
    const v = entrada.value.trim();
    try {
      E.ref = await api(`/api/referencias/${E.ref.cod_produto}/paineis`, { method: "PUT", json: { paineis: v ? Number(v) : null } });
      msg.textContent = E.ref.classificacao.dificuldade_nome ? `Salvo · Dificuldade: ${E.ref.classificacao.dificuldade_nome}` : "Salvo";
    } catch (e) { msg.textContent = e.message; }
  });
  return h("label", { class: "campo cartao" }, "Quantos painéis tem o molde?", entrada, msg);
}

function descartarPrevia() { if (E.previa) URL.revokeObjectURL(E.previa.url); E.previa = null; }

camera.addEventListener("change", () => {
  const arq = camera.files && camera.files[0];
  camera.value = "";
  if (!arq || E.tela !== "passo") return;
  descartarPrevia();
  E.previa = { blob: arq, url: URL.createObjectURL(arq) };
  telaPasso();
});

async function usarFoto() {
  const p = papeisDaRef()[E.passo];
  const blob = E.previa.blob;
  descartarPrevia();
  await fila.adicionar(E.ref.cod_produto, p.codigo, blob);
  telaPasso();
}

async function apagar(f) {
  if (!window.confirm(`Apagar ${f.nome}?`)) return;
  try { await api(`/api/fotos/${f.id}`, { method: "DELETE" }); await recarregarRef(); telaPasso(); }
  catch (e) { toast(e.message); }
}

// 5 · Revisão e concluir
async function telaRevisao() {
  E.tela = "revisao";
  await recarregarRef().catch(() => {});
  const naFila = (await fila.listar()).filter((i) => i.cod === E.ref.cod_produto);
  const ps = papeisDaRef();
  const itens = ps.map((p, i) => {
    const fotos = fotosDo(p.codigo), falta = E.ref.faltantes.includes(p.codigo);
    const fila_n = naFila.filter((x) => x.papel === p.codigo).length;
    const ir = () => { E.passo = i; telaPasso(); };
    return h("li", { class: falta && !fila_n ? "falta" : "" },
      fotos.length ? h("img", { class: "thumb", src: `/api/fotos/${fotos[0].id}/miniatura`, alt: "", width: 44, height: 44 })
        : falta ? h("span", { class: "buraco" }) : h("span", { class: "thumb", style: "width:44px;height:44px" }),
      h("span", { class: "rot" }, `${doisDigitos(p.ordem)} · ${p.nome}`,
        falta && !fila_n ? h("span", { class: "pequeno", style: "color:var(--vermelho)" }, "Falta · obrigatória") : null),
      falta && !fila_n ? h("button", { class: "btn btn-perigo", type: "button", onclick: ir }, "Fotografar")
        : h("button", { class: "link pequeno", type: "button", onclick: ir },
          fila_n ? `${fila_n} na fila` : fotos.length ? `${fotos.length} foto${fotos.length > 1 ? "s" : ""}` : p.minimo ? "" : "Pulada"));
  });
  const pode = !E.ref.faltantes.length && !naFila.length;
  trocar(
    h("header", { class: "topo" }, h("div", { class: "topo-in" },
      h("button", { class: "link", type: "button", onclick: () => telaPasso() }, "‹ Voltar"),
      h("strong", { style: "font-size:17px" }, E.ref.cod_produto),
      h("span", { class: "pequeno suave" }, "Revisão"))),
    h("div", { class: "corpo", style: "gap:14px" },
      naFila.length ? h("div", { class: "aviso" }, `${navigator.onLine ? "Enviando" : "Sem rede"}: ${naFila.length} foto(s) na fila, envia(m) sozinha(s).`) : null,
      E.ref.status === "completa" ? h("div", { class: "aviso", style: "background:var(--verde-claro);color:var(--verde)" }, "Referência completa.") : null,
      h("ul", { class: "lista-rev" }, itens),
      h("button", { class: "btn btn-pri", type: "button", disabled: !pode, onclick: concluir }, "Concluir referência"),
      pode ? null : h("p", { class: "pequeno suave", style: "margin:-4px 0 0;text-align:center" }, "Complete as obrigatórias para concluir."),
      h("button", { class: "link", type: "button", style: "align-self:center;font-weight:600", onclick: telaReferencia }, "Nova referência")));
}

async function concluir() {
  try { await api(`/api/referencias/${E.ref.cod_produto}/concluir`, { method: "POST" }); toast(`${E.ref.cod_produto} concluída.`); telaReferencia(); }
  catch (e) {
    if (e instanceof ErroApi && e.status === 409) toast("Ainda faltam fotos obrigatórias.");
    else toast(e.message);
    telaRevisao();
  }
}

fila.aoMudar(async (ev) => {
  if (ev.tipo === "progresso") {
    const barra = document.getElementById(`prog-${ev.id}`);
    if (barra) barra.style.width = `${Math.round(fila.progresso.get(ev.id) * 100)}%`;
    return;
  }
  if (ev.tipo === "recusado") toast(`Foto recusada: ${ev.mensagem}`);
  if (ev.tipo === "login") { nav.irParaEntrar(); return; }
  if (E.ref && ev.cod === E.ref.cod_produto && (ev.tipo === "enviado" || ev.tipo === "recusado")) {
    await recarregarRef().catch(() => {});
    if (E.tela === "passo") telaPasso(); else if (E.tela === "revisao") telaRevisao();
  }
});

if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
iniciar();
