// Login. Depois de entrar, volta para onde a pessoa estava ou vai para o Início do perfil.
import { api, h, icone } from "./comum.js";

const main = document.getElementById("conteudo");
const volta = new URLSearchParams(location.search).get("volta") || "";
const destino = (me) => (volta.startsWith("/") && !volta.startsWith("//") && !volta.startsWith("/entrar") ? volta : me.inicio);

async function iniciar() {
  try { location.replace(destino(await api("/api/me"))); return; } catch (_) { /* sem sessão: mostra o formulário */ }
  const erro = h("p", { class: "erro", hidden: true });
  const form = h("form", { style: "display:flex;flex-direction:column;gap:18px", onsubmit: async (ev) => {
    ev.preventDefault();
    const d = new FormData(form);
    try { location.replace(destino(await api("/api/login", { method: "POST", json: { login: d.get("login"), senha: d.get("senha") } }))); }
    catch (e) { erro.textContent = e.message; erro.hidden = false; }
  } },
    h("label", { class: "campo" }, "Usuário", h("input", { name: "login", autocomplete: "username", required: true, autocapitalize: "off" })),
    h("label", { class: "campo" }, "Senha", h("input", { name: "senha", type: "password", autocomplete: "current-password", required: true })),
    erro,
    h("button", { class: "btn btn-pri", type: "submit" }, "Entrar"));
  main.style.paddingTop = "72px";
  main.append(
    h("div", { style: "display:flex;flex-direction:column;gap:12px;margin-bottom:22px" },
      h("div", { class: "logo" }, icone.camera()),
      h("h1", { style: "font-size:32px" }, "Moldes"),
      h("p", { class: "suave", style: "margin:0;line-height:1.5" }, "Fotos de peças, tags, fichas e moldes, identificadas pelo codProduto.")),
    form);
  form.querySelector("input").focus();
}

if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
iniciar();
