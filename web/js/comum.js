// Utilidades compartilhadas. Dados da API entram no DOM só por textContent.
export function h(tag, attrs = {}, ...filhos) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2).toLowerCase(), v);
    else if (k === "class") el.className = v;
    else if (k === "style") el.style.cssText = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const f of filhos.flat()) if (f !== null && f !== undefined && f !== false) el.append(f instanceof Node ? f : String(f));
  return el;
}

export class ErroApi extends Error {
  constructor(status, detalhe) {
    super(typeof detalhe === "string" ? detalhe : (detalhe && detalhe.mensagem) || `erro ${status}`);
    this.status = status; this.detalhe = detalhe;
  }
}

export async function api(caminho, opcoes = {}) {
  const o = { credentials: "same-origin", ...opcoes };
  if (o.json !== undefined) { o.body = JSON.stringify(o.json); o.headers = { "Content-Type": "application/json" }; delete o.json; }
  const r = await fetch(caminho, o);
  const tipo = r.headers.get("content-type") || "";
  const corpo = tipo.includes("json") ? await r.json() : await r.text();
  if (!r.ok) throw new ErroApi(r.status, corpo && corpo.detail !== undefined ? corpo.detail : corpo);
  return corpo;
}

export function toast(msg) {
  const t = h("div", { class: "toast", role: "status" }, msg);
  document.body.append(t);
  setTimeout(() => t.remove(), 3500);
}

export function mb(bytes) {
  if (bytes >= 1e9) return (bytes / 1e9).toFixed(1).replace(".", ",") + " GB";
  return Math.max(1, Math.round(bytes / 1e6)) + " MB";
}

export function dataCurta(iso) {
  const d = new Date(iso);
  return d.toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" }) + " " +
    d.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
}

export function etiquetaStatus(status) {
  return status === "completa"
    ? h("span", { class: "etiqueta et-ok" }, "Completa")
    : h("span", { class: "etiqueta et-and" }, "Em andamento");
}

export const icone = {
  camera: () => svg('<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="4"/>'),
  baixar: () => svg('<path d="M12 4v12M6 10l6 6 6-6M4 20h16"/>'),
  lixeira: () => svg('<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>'),
  casa: () => svg('<path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/>'),
  lista: () => svg('<path d="M9 6h11M9 12h11M9 18h11M4 6h1M4 12h1M4 18h1"/>'),
  pasta: () => svg('<path d="M3 6h6l2 2h10v11H3z"/>'),
  pessoas: () => svg('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.6 3.4-5.5 6.5-5.5s5.7 1.9 6.5 5.5"/><path d="M16 4.6a3.5 3.5 0 010 6.8M18.5 14.8c1.5.9 2.6 2.6 3 5.2"/>'),
  mais: () => svg('<path d="M4 7h16M4 12h16M4 17h16"/>'),
  chave: () => svg('<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3"/>'),
  sair: () => svg('<path d="M15 4h4v16h-4M10 8l-4 4 4 4M6 12h10"/>'),
  quadro: () => svg('<rect x="3" y="4" width="5" height="16" rx="1"/><rect x="10" y="4" width="5" height="10" rx="1"/><rect x="17" y="4" width="4" height="13" rx="1"/>'),
  grafico: () => svg('<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>'),
  etiqueta: () => svg('<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.5"/>'),
  ajustes: () => svg('<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>'),
};

// Etapa atual da referência (Sprint 2). Concluída = aguardando a próxima.
export function etiquetaEtapa(nome, status) {
  if (!nome) return h("span", { class: "etiqueta et-opc" }, "Sem etapa");
  return h("span", { class: `etiqueta ${status === "concluida" ? "et-ok" : "et-and"}`, title: status === "concluida" ? "Concluída, aguardando a próxima etapa" : "Em andamento" },
    status === "concluida" ? `${nome} ✓` : nome);
}

// Serviço entregue (spec: "Serviço"): sai das etapas Conversão e Graduação.
export function etiquetaServico(codigo, nome) {
  if (!codigo) return h("span", { class: "suave" }, "—");
  return h("span", { class: `etiqueta sv-${codigo}`, title: codigo === "conf_grad" ? "Conferido e graduado" : "Digitalizado e convertido" }, nome);
}

export function dataHora(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleDateString("pt-BR") + " " + d.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
}

// Data AAAA-MM-DD sem fuso (as contas de dia são do servidor, em horário de Brasília).
export function somarDias(iso, n) {
  const d = new Date(`${iso}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}
export function diaPorExtenso(iso) {
  const d = new Date(`${iso}T12:00:00Z`);
  return d.toLocaleDateString("pt-BR", { weekday: "short", day: "2-digit", month: "2-digit", timeZone: "UTC" });
}
function svg(corpo) {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("width", "20"); s.setAttribute("height", "20");
  s.setAttribute("fill", "none"); s.setAttribute("stroke", "currentColor"); s.setAttribute("stroke-width", "2");
  s.setAttribute("stroke-linecap", "round"); s.setAttribute("stroke-linejoin", "round"); s.setAttribute("aria-hidden", "true");
  s.innerHTML = corpo; // markup fixo deste arquivo, nunca dado da API
  return s;
}
