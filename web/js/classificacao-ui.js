// Classificação da referência num modal (Sprint 2, ajuste do Thiago em 09/12): abre na lista e no detalhe.
import { api, h, toast, dataHora } from "./comum.js";

const OPCOES = [["basico", "Básico"], ["medio", "Médio"], ["complexo", "Complexo"]];

export function etiquetaDificuldade(dificuldade, nome, manual) {
  if (!dificuldade) return h("span", { class: "etiqueta et-opc" }, "Sem classificação");
  return h("span", { class: `etiqueta dif-${dificuldade}`, title: manual ? "Corrigida à mão" : "Calculada pelos painéis" }, nome + (manual ? " ✎" : ""));
}

// Campos da classificação, sem a janela: usados no modal "Editar" e no modal da miniatura (spec item 20).
// atual: { paineis, modelagem_complexa, dificuldade, manual }. valores() devolve o corpo do PUT.
export function camposClassificacao(atual, limites) {
  const paineis = h("input", { type: "number", min: "1", max: "999", value: atual.paineis ?? "", placeholder: "ex. 6" });
  const complexa = h("input", { type: "checkbox", checked: !!atual.modelagem_complexa });
  const manual = h("select", {}, h("option", { value: "" }, "Automática (pelos painéis)"),
    ...OPCOES.map(([v, t]) => h("option", { value: v, selected: atual.manual && atual.dificuldade === v }, t)));
  const previa = h("p", { class: "pequeno", style: "margin:0;font-weight:600" });
  const calcular = () => {
    if (manual.value) { previa.textContent = `Fica: ${OPCOES.find((o) => o[0] === manual.value)[1]} (à mão)`; return; }
    const n = Number(paineis.value);
    const d = complexa.checked ? "Complexo" : !paineis.value ? null : n <= limites.basico ? "Básico" : n <= limites.medio ? "Médio" : "Complexo";
    previa.textContent = d ? `Fica: ${d}` : "Fica sem classificação até informar os painéis.";
  };
  for (const el of [paineis, complexa, manual]) el.addEventListener("input", calcular);
  calcular();
  return {
    paineis,
    elementos: [
      h("label", { class: "campo" }, "Painéis", paineis),
      h("label", { class: "opcao" }, complexa, h("span", {}, "Tem franzidos, drapeados ou torções (sempre Complexo)")),
      h("label", { class: "campo" }, "Dificuldade", manual),
      h("p", { class: "pequeno suave", style: "margin:0;line-height:1.4" },
        `Automática: até ${limites.basico} painéis Básico, até ${limites.medio} Médio, acima Complexo.`),
      previa],
    valores: () => ({ paineis: paineis.value ? Number(paineis.value) : null, modelagem_complexa: complexa.checked, dificuldade: manual.value || null }),
  };
}

// atual: { paineis, modelagem_complexa, dificuldade, manual, classificado_por?, classificado_em? }
// Devolve o detalhe novo da referência, ou null se cancelou.
export function editar(cod, atual, limites) {
  return new Promise((resolve) => {
    const campos = camposClassificacao(atual, limites);
    const erro = h("p", { class: "erro", hidden: true, role: "alert" });
    const ok = h("button", { class: "btn btn-pri btn-sm", type: "submit" }, "Salvar");
    const form = h("form", { class: "dialogo-corpo" },
      h("h2", { style: "font-size:19px" }, `Classificação · ${cod}`),
      ...campos.elementos,
      atual.classificado_por ? h("p", { class: "pequeno suave", style: "margin:0" }, `Última alteração: ${atual.classificado_por} em ${dataHora(atual.classificado_em)}`) : null,
      erro,
      h("div", { style: "display:flex;gap:10px;justify-content:flex-end" },
        h("button", { class: "btn btn-sm", type: "button", onclick: () => fechar(null) }, "Cancelar"), ok));
    const dlg = h("dialog", { class: "dialogo", "aria-label": `Classificação de ${cod}` }, form);
    function fechar(v) { dlg.close(); dlg.remove(); resolve(v); }
    dlg.addEventListener("cancel", (e) => { e.preventDefault(); fechar(null); });
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      ok.disabled = true;
      try {
        const r = await api(`/api/referencias/${cod}/classificacao`, { method: "PUT",
          json: campos.valores() });
        toast(`Classificação de ${cod} salva.`);
        fechar(r);
      } catch (ex) { erro.hidden = false; erro.textContent = ex.message; ok.disabled = false; }
    });
    document.body.append(dlg);
    dlg.showModal();
    campos.paineis.focus();
  });
}
