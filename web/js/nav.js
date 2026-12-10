// Navegação comum: barra lateral (computador) ou barra no rodapé (celular), montada pelas áreas
// do perfil vindas de /api/me. Esconder um item aqui não protege nada: o servidor responde 403.
import { api, h, icone } from "./comum.js";

const ITENS = [
  { id: "inicio", rot: "Início", href: "/inicio/", ic: "casa", soComInicio: true },
  { id: "digitalizar", area: "digitalizar", rot: "Digitalizar", href: "/m/", ic: "camera" },
  { id: "meu", area: "meu_trabalho", rot: "Meu trabalho", href: "/meu/", ic: "lista" },
  { id: "referencias", area: "referencias", rot: "Referências", href: "/pc/", ic: "pasta" },
  { id: "quadro", area: "quadro_ver", rot: "Quadro", href: "/quadro/", ic: "quadro" },
  { id: "relatorios", area: "relatorios", rot: "Relatórios", href: "/relatorios/", ic: "grafico" },
  { id: "classificar", area: "referencias", rot: "Classificar fotos", href: "/classificar/", ic: "etiqueta" },
  { id: "cadastros", area: "cadastros", rot: "Cadastros", href: "/cadastros/", ic: "ajustes" },
  { id: "usuarios", area: "usuarios", rot: "Usuários", href: "/usuarios/", ic: "pessoas" },
];
const NO_RODAPE = 4;

export function itensDo(me) {
  return ITENS.filter((i) => (i.soComInicio ? me.inicio === "/inicio/" : me.areas.includes(i.area)));
}

export function irParaEntrar() {
  location.replace(`/entrar/?volta=${encodeURIComponent(location.pathname + location.search)}`);
}

async function sair() {
  await api("/api/logout", { method: "POST" }).catch(() => {});
  location.href = "/entrar/";
}

export function esconder(sim) { document.body.classList.toggle("sem-nav", !!sim); }

function link(i, atual, classe) {
  return h("a", { href: i.href, class: classe, "aria-current": i.id === atual ? "page" : null }, icone[i.ic](), h("span", {}, i.rot));
}

export async function montar({ area = null, atual = "" } = {}) {
  let me;
  try { me = await api("/api/me"); }
  catch (e) { if (e.status === 401) irParaEntrar(); throw e; }
  if (area && !me.areas.includes(area)) {
    location.replace(`${me.inicio}?aviso=sem-acesso`);
    throw new Error("sem acesso");
  }
  const itens = itensDo(me);

  const lateral = h("aside", { class: "lateral", "aria-label": "Navegação" },
    h("a", { class: "lateral-marca", href: me.inicio }, "Moldes"),
    h("nav", { class: "lateral-links" }, itens.map((i) => link(i, atual, "lateral-link"))),
    h("div", { class: "lateral-pe" },
      h("strong", {}, me.nome), h("span", { class: "pequeno suave" }, me.perfil_nome),
      h("a", { href: "/senha/", class: "pequeno", "aria-current": atual === "senha" ? "page" : null }, "Trocar senha"),
      h("button", { type: "button", class: "link pequeno", style: "color:var(--vermelho);text-align:left;padding:2px 0", onclick: sair }, "Sair")));

  const visiveis = itens.length > NO_RODAPE ? itens.slice(0, NO_RODAPE) : itens;
  const resto = itens.slice(visiveis.length);
  const gaveta = h("div", { class: "gaveta", hidden: true, role: "dialog", "aria-label": "Mais opções" },
    h("div", { class: "gaveta-fundo", onclick: () => (gaveta.hidden = true) }),
    h("div", { class: "gaveta-folha" },
      h("span", { class: "gaveta-alca", "aria-hidden": "true" }),
      resto.map((i) => link(i, atual, "gaveta-item")),
      h("a", { href: "/senha/", class: "gaveta-item" }, icone.chave(), h("span", {}, "Trocar senha")),
      h("button", { type: "button", class: "gaveta-item", style: "color:var(--vermelho)", onclick: sair }, icone.sair(), h("span", {}, "Sair"))));
  const maisAtivo = resto.some((i) => i.id === atual) || atual === "senha";
  const rodape = h("nav", { class: "rodape", "aria-label": "Navegação" },
    visiveis.map((i) => link(i, atual, "rodape-item")),
    h("button", { type: "button", class: "rodape-item", "aria-current": maisAtivo ? "page" : null, "aria-expanded": "false",
      onclick: (ev) => { gaveta.hidden = !gaveta.hidden; ev.currentTarget.setAttribute("aria-expanded", String(!gaveta.hidden)); } },
    icone.mais(), h("span", {}, "Mais")));

  document.body.classList.add("com-nav");
  document.body.prepend(lateral);
  document.body.append(rodape, gaveta);

  const q = new URLSearchParams(location.search);
  if (q.get("aviso") === "sem-acesso") {
    const alvo = document.querySelector("main");  // irmão do main: as telas trocam o conteúdo do main
    if (alvo) alvo.before(h("div", { class: "aviso aviso-acesso", role: "status" },
      h("span", {}, h("strong", {}, "Seu perfil não tem acesso a esta área."), " Você voltou para a sua tela inicial.")));
    q.delete("aviso");
    history.replaceState(null, "", location.pathname + (q.toString() ? `?${q}` : ""));
  }
  return me;
}
