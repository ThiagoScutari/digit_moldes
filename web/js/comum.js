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
};
function svg(corpo) {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("width", "20"); s.setAttribute("height", "20");
  s.setAttribute("fill", "none"); s.setAttribute("stroke", "currentColor"); s.setAttribute("stroke-width", "2");
  s.setAttribute("stroke-linecap", "round"); s.setAttribute("stroke-linejoin", "round"); s.setAttribute("aria-hidden", "true");
  s.innerHTML = corpo; // markup fixo deste arquivo, nunca dado da API
  return s;
}
