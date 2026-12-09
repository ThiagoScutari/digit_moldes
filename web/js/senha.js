// Trocar a própria senha. As outras sessões da pessoa são encerradas pelo servidor.
import { api, h, toast } from "./comum.js";
import * as nav from "./nav.js";

async function iniciar() {
  await nav.montar({ atual: "senha" });
  const main = document.getElementById("conteudo");
  const erro = h("p", { class: "erro", hidden: true });
  const campo = (rot, nome, auto, ajuda) => h("label", { class: "campo" }, rot,
    h("input", { name: nome, type: "password", autocomplete: auto, required: true }), ajuda ? h("span", { class: "pequeno suave", style: "font-weight:400" }, ajuda) : null);
  const form = h("form", { style: "display:flex;flex-direction:column;gap:16px", onsubmit: async (ev) => {
    ev.preventDefault();
    const d = new FormData(form);
    erro.hidden = true;
    if (d.get("nova") !== d.get("repetir")) { erro.textContent = "A nova senha e a repetição não são iguais."; erro.hidden = false; return; }
    try {
      await api("/api/me/senha", { method: "POST", json: { atual: d.get("atual"), nova: d.get("nova") } });
      form.reset(); toast("Senha trocada. Outros aparelhos vão pedir login de novo.");
    } catch (e) { erro.textContent = e.message; erro.hidden = false; }
  } },
    campo("Senha atual", "atual", "current-password"),
    campo("Nova senha", "nova", "new-password", "Pelo menos 8 caracteres"),
    campo("Repetir nova senha", "repetir", "new-password"),
    erro,
    h("button", { class: "btn btn-pri", type: "submit" }, "Salvar"));
  main.append(h("h1", { style: "font-size:26px" }, "Trocar senha"), form);
}
iniciar().catch(() => {});
