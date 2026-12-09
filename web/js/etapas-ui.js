// Peças de tela das etapas (Sprint 2), usadas no detalhe da referência e no Quadro.
import { api, h, dataHora, toast } from "./comum.js";

const STATUS = { pendente: "Pendente", em_andamento: "Em andamento", concluida: "Concluída", nao_se_aplica: "Não se aplica" };
const CLASSE = { pendente: "et-opc", em_andamento: "et-and", concluida: "et-ok", nao_se_aplica: "et-opc" };
export const nomeStatus = (s) => STATUS[s] || s;
export const etiquetaStatusEtapa = (s) => h("span", { class: `etiqueta ${CLASSE[s] || "et-opc"}` }, nomeStatus(s));

// Pergunta o que falta para mover (responsável, NF) e move. Devolve o detalhe novo da referência ou null.
export function mover(cod, destino, catalogo, atual = {}) {
  return new Promise((resolve) => {
    const pede = destino.responsavel !== "registro";
    const pessoas = catalogo.pessoas.filter((p) => p.ativo && (destino.responsavel !== "interno" || p.tipo === "interno"));
    const sel = h("select", { required: true, style: "width:100%" }, h("option", { value: "" }, "Escolha…"),
      ...pessoas.map((p) => h("option", { value: p.id, selected: p.id === atual.pessoa_id }, `${p.nome}${p.tipo === "externo" ? " (externo)" : ""}`)));
    const nf = h("input", { placeholder: "ex. 4512", style: "width:100%" });
    const erro = h("p", { class: "erro", hidden: true, role: "alert" });
    const ok = h("button", { class: "btn btn-pri btn-sm", type: "submit" }, "Mover");
    const form = h("form", { method: "dialog", class: "dialogo-corpo" },
      h("h2", { style: "font-size:19px" }, `${cod} → ${destino.nome}`),
      pede ? h("label", { class: "campo" }, destino.responsavel === "interno" ? "Responsável (só internos)" : "Responsável", sel)
        : h("p", { class: "pequeno suave", style: "margin:0" }, "Registra a data e a hora de agora e quem registrou."),
      destino.codigo === "faturado" ? h("label", { class: "campo" }, "Nota fiscal (opcional)", nf) : null,
      erro,
      h("div", { style: "display:flex;gap:10px;justify-content:flex-end" },
        h("button", { class: "btn btn-sm", type: "button", onclick: () => fechar(null) }, "Cancelar"), ok));
    const dlg = h("dialog", { class: "dialogo", "aria-label": `Mover ${cod}` }, form);
    function fechar(v) { dlg.close(); dlg.remove(); resolve(v); }
    dlg.addEventListener("cancel", (e) => { e.preventDefault(); fechar(null); });
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (pede && !sel.value) { erro.hidden = false; erro.textContent = "Escolha o responsável."; return; }
      ok.disabled = true;
      try {
        const r = await api(`/api/referencias/${cod}/mover`, { method: "POST",
          json: { para: destino.codigo, pessoa_id: pede ? Number(sel.value) : null, nf: nf.value.trim() || null } });
        toast(`${cod} em ${destino.nome}.`);
        fechar(r);
      } catch (ex) { erro.hidden = false; erro.textContent = ex.message; ok.disabled = false; }
    });
    document.body.append(dlg);
    dlg.showModal();
    (pede ? sel : ok).focus();
  });
}

// Cartão "Etapas" do detalhe. podeMover: área quadro_mover.
export function cartaoEtapas(ref, definicoes, catalogo, podeMover, aoMudar) {
  const pos = ref.etapas.find((e) => e.codigo === ref.posicao);
  const linhas = ref.etapas.map((e) => h("tr", { class: e.codigo === ref.posicao ? "sel" : "" },
    h("td", { style: "font-weight:600" }, `${e.ordem} · ${e.nome}`),
    h("td", {}, etiquetaStatusEtapa(e.status)),
    h("td", {}, e.pessoa ? `${e.pessoa}${e.pessoa_tipo === "externo" ? " (externo)" : ""}` : ""),
    h("td", { class: "suave" }, dataHora(e.inicio_em)),
    h("td", { class: "suave" }, dataHora(e.fim_em)),
    h("td", {}, e.nf || "")));
  const acoes = [];
  if (podeMover) {
    const destino = h("select", { "aria-label": "Mover para", style: "height:40px;font-size:15px" },
      ...definicoes.map((d) => h("option", { value: d.codigo, selected: d.codigo === ref.posicao }, `${d.ordem} · ${d.nome}`)));
    acoes.push(h("div", { style: "display:flex;gap:8px;flex-wrap:wrap;align-items:center" },
      h("span", { class: "pequeno", style: "font-weight:600" }, "Mover para"), destino,
      h("button", { class: "btn btn-pri btn-sm", type: "button", onclick: async () => {
        const d = definicoes.find((x) => x.codigo === destino.value);
        const atual = ref.etapas.find((x) => x.codigo === d.codigo);
        const r = await mover(ref.cod_produto, d, catalogo, atual);
        if (r) aoMudar();
      } }, "Mover"),
      pos && pos.status === "em_andamento" ? h("button", { class: "btn btn-sm", type: "button", onclick: async () => {
        try { await api(`/api/referencias/${ref.cod_produto}/etapas/${pos.codigo}/concluir`, { method: "POST" }); toast(`${pos.nome} concluída.`); aoMudar(); }
        catch (e) { toast(e.message); }
      } }, `Concluir ${pos.nome}`) : null));
  }
  const hist = h("details", {}, h("summary", { class: "pequeno", style: "cursor:pointer;font-weight:600" }, `Histórico (${ref.historico.length})`),
    h("ul", { class: "historico" }, ref.historico.map((x) => h("li", {},
      h("span", { class: "suave" }, dataHora(x.em)), " ",
      h("strong", {}, x.etapa_nome), `: ${nomeStatus(x.de)} → ${nomeStatus(x.para)}`,
      x.pessoa ? ` · ${x.pessoa}` : "", x.nf ? ` · NF ${x.nf}` : "", x.usuario ? ` · por ${x.usuario}` : ""))));
  return h("section", { class: "cartao", style: "display:flex;flex-direction:column;gap:12px" },
    h("div", { style: "display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap" },
      h("h2", {}, "Etapas"), h("span", { class: "pequeno suave" }, pos ? `Agora: ${pos.nome} (${nomeStatus(pos.status).toLowerCase()})` : "Sem etapa registrada")),
    h("div", { class: "tabela-caixa", style: "border:0" }, h("table", { style: "min-width:640px" },
      h("thead", {}, h("tr", {}, ["Etapa", "Situação", "Responsável", "Início", "Fim", "NF"].map((t) => h("th", {}, t)))),
      h("tbody", {}, linhas))),
    ...acoes, hist);
}
