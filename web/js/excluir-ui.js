// Excluir referências (spec item 23, só administrador). Pede para digitar EXCLUIR antes de apagar.
import { api, h, mb, toast } from "./comum.js";

// refs: [{ cod_produto, fotos, bytes }]. Devolve a lista dos códigos excluídos (vazia se cancelou).
export function excluir(refs) {
  return new Promise((resolve) => {
    const fotos = refs.reduce((s, r) => s + (r.fotos || 0), 0), bytes = refs.reduce((s, r) => s + (r.bytes || 0), 0);
    const campo = h("input", { type: "text", autocomplete: "off", "aria-label": "Digite EXCLUIR para confirmar" });
    const botao = h("button", { class: "btn btn-perigo btn-sm", type: "submit", disabled: true },
      refs.length === 1 ? "Excluir referência" : `Excluir ${refs.length} referências`);
    const erro = h("p", { class: "erro", hidden: true, role: "alert" });
    campo.addEventListener("input", () => { botao.disabled = campo.value.trim().toUpperCase() !== "EXCLUIR"; });
    const form = h("form", { class: "dialogo-corpo" },
      h("h2", { style: "font-size:19px" }, refs.length === 1 ? `Excluir ${refs[0].cod_produto}?` : `Excluir ${refs.length} referências?`),
      refs.length > 1 ? h("p", { class: "pequeno", style: "margin:0;max-height:120px;overflow:auto;line-height:1.5" }, refs.map((r) => r.cod_produto).join(", ")) : null,
      h("p", { class: "pequeno", style: "margin:0;line-height:1.4" },
        fotos ? `Somem ${fotos} foto(s) (${mb(bytes)}), as etapas e o histórico. ` : "Somem as etapas e o histórico. ",
        "Não dá para desfazer pela tela."),
      h("label", { class: "campo" }, "Digite EXCLUIR para confirmar", campo),
      erro, h("div", { style: "display:flex;gap:10px;justify-content:flex-end" },
        h("button", { class: "btn btn-sm", type: "button", onclick: () => fechar() }, "Cancelar"), botao));
    const dlg = h("dialog", { class: "dialogo", "aria-label": "Excluir referências" }, form);
    const feitos = [];
    function fechar() { dlg.close(); dlg.remove(); resolve(feitos); }
    dlg.addEventListener("cancel", (e) => { e.preventDefault(); fechar(); });
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (botao.disabled) return;
      botao.disabled = true;
      const falhas = [];
      for (const r of refs) {
        try { await api(`/api/referencias/${encodeURIComponent(r.cod_produto)}`, { method: "DELETE" }); feitos.push(r.cod_produto); }
        catch (ex) { falhas.push(`${r.cod_produto}: ${ex.message}`); }
      }
      if (falhas.length) { erro.hidden = false; erro.textContent = `Não excluídas: ${falhas.join("; ")}`; return; }
      toast(feitos.length === 1 ? `${feitos[0]} excluída.` : `${feitos.length} referências excluídas.`);
      fechar();
    });
    document.body.append(dlg);
    dlg.showModal();
    campo.focus();
  });
}
