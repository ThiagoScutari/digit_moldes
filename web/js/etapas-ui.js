// Peças de tela das etapas (Sprint 2), usadas no detalhe da referência e no Quadro.
import { api, h, dataHora, toast } from "./comum.js";

const STATUS = { pendente: "Pendente", em_andamento: "Em andamento", concluida: "Concluída", nao_se_aplica: "Não se aplica" };
const CLASSE = { pendente: "et-opc", em_andamento: "et-and", concluida: "et-ok", nao_se_aplica: "et-opc" };
export const nomeStatus = (s) => STATUS[s] || s;
export const etiquetaStatusEtapa = (s) => h("span", { class: `etiqueta ${CLASSE[s] || "et-opc"}` }, nomeStatus(s));

// Pergunta o destino (se não veio), o responsável e a NF, e move. Devolve o detalhe novo ou null.
export function mover(cod, destino, catalogo, atual = {}, destinos = null) {
  return new Promise((resolve) => {
    const sel = h("select", { style: "width:100%" });
    const nf = h("input", { placeholder: "ex. 4512", style: "width:100%" });
    const campoPessoa = h("label", { class: "campo" }, h("span"), sel);
    const campoNf = h("label", { class: "campo" }, "Nota fiscal (opcional)", nf);
    const nota = h("p", { class: "pequeno suave", style: "margin:0" }, "Registra a data e a hora de agora e quem registrou.");
    const titulo = h("h2", { style: "font-size:19px" });
    const erro = h("p", { class: "erro", hidden: true, role: "alert" });
    const ok = h("button", { class: "btn btn-pri btn-sm", type: "submit" }, "Mover");
    const escolha = destinos ? h("select", { style: "width:100%" }, h("option", { value: "" }, "Escolha a etapa…"),
      ...destinos.map((d) => h("option", { value: d.codigo }, `${d.ordem} · ${d.nome}${d.pode_pular ? " (pode pular)" : ""}`))) : null;
    function ajustar() {
      const d = destino;
      titulo.textContent = d ? `${cod} → ${d.nome}` : `Mover ${cod}`;
      const pede = d && d.responsavel !== "registro";
      campoPessoa.hidden = !pede; nota.hidden = !d || pede; campoNf.hidden = !d || d.codigo !== "faturado";
      if (pede) {
        campoPessoa.firstChild.textContent = d.responsavel === "interno" ? "Responsável (só internos)" : "Responsável";
        const pessoas = catalogo.pessoas.filter((p) => p.ativo && (d.responsavel !== "interno" || p.tipo === "interno"));
        sel.replaceChildren(h("option", { value: "" }, "Escolha…"),
          ...pessoas.map((p) => h("option", { value: p.id, selected: p.id === atual.pessoa_id }, `${p.nome}${p.tipo === "externo" ? " (externo)" : ""}`)));
      }
      ok.disabled = !d; erro.hidden = true;
    }
    if (escolha) escolha.addEventListener("change", () => { destino = destinos.find((x) => x.codigo === escolha.value) || null; ajustar(); });
    const form = h("form", { class: "dialogo-corpo" }, titulo,
      escolha ? h("label", { class: "campo" }, "Para qual etapa", escolha) : null,
      campoPessoa, campoNf, nota, erro,
      h("div", { style: "display:flex;gap:10px;justify-content:flex-end" },
        h("button", { class: "btn btn-sm", type: "button", onclick: () => fechar(null) }, "Cancelar"), ok));
    ajustar();
    const dlg = h("dialog", { class: "dialogo", "aria-label": `Mover ${cod}` }, form);
    function fechar(v) { dlg.close(); dlg.remove(); resolve(v); }
    dlg.addEventListener("cancel", (e) => { e.preventDefault(); fechar(null); });
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const pede = destino.responsavel !== "registro";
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
    (escolha || (destino && destino.responsavel !== "registro" ? sel : ok)).focus();
  });
}

const dias = (n) => (n === null || n === undefined ? "" : n === 1 ? "1 dia" : `${n} dias`);
// Etapa carregada do acervo antigo pode não ter data (spec, "Sem data").
const entrada = (e) => (e.inicio_em ? dataHora(e.inicio_em) : e.status === "nao_se_aplica" ? "" : "sem data");
const saida = (e) => (e.fim_em ? dataHora(e.fim_em) : e.status === "concluida" ? "sem data" : e.status === "nao_se_aplica" ? "" : "em aberto");
const pessoaDe = (e) => (e.pessoa ? `${e.pessoa}${e.pessoa_tipo === "externo" ? " (externo)" : ""}` : "");

// Cartão "Etapas" do detalhe: a etapa atual em destaque, o ciclo AMC e o histórico. podeMover: área quadro_mover.
export function cartaoEtapas(ref, definicoes, catalogo, podeMover, aoMudar) {
  const pos = ref.etapas.find((e) => e.codigo === ref.posicao);
  const campo = (rot, valor) => h("div", { class: "etapa-campo" }, h("span", {}, rot), h("strong", {}, valor || "—"));
  let atual;
  if (!pos) atual = h("p", { class: "suave", style: "margin:0" }, "Nenhuma etapa registrada ainda.");
  else {
    const registro = pos.responsavel === "registro";
    atual = h("div", { class: "etapa-atual" },
      h("div", { style: "display:flex;align-items:center;gap:10px;flex-wrap:wrap" },
        h("span", { class: "pequeno suave" }, `Etapa ${pos.ordem} de ${definicoes.length}`),
        h("strong", { style: "font-size:22px" }, pos.nome), etiquetaStatusEtapa(pos.status)),
      registro
        ? h("div", { class: "etapa-campos" }, campo("Registrado em", saida(pos)), campo("Há", dias(diasDesde(pos.fim_em))),
            pos.nf ? campo("NF", pos.nf) : null)
        : h("div", { class: "etapa-campos" }, campo("Responsável", pessoaDe(pos)), campo("Entrada", entrada(pos)),
            campo("Saída", saida(pos)), campo(pos.fim_em ? "Total" : "Até agora", dias(pos.dias))),
      podeMover ? h("div", { style: "display:flex;gap:10px;flex-wrap:wrap" },
        h("button", { class: "btn btn-pri btn-sm", type: "button", onclick: async () => {
          const destinos = definicoes.filter((d) => d.codigo !== ref.posicao);
          if (await mover(ref.cod_produto, null, catalogo, pos, destinos)) aoMudar();
        } }, "Mover etapa"),
        pos.status === "em_andamento" ? h("button", { class: "btn btn-sm", type: "button", onclick: async () => {
          try { await api(`/api/referencias/${ref.cod_produto}/etapas/${pos.codigo}/concluir`, { method: "POST" }); toast(`${pos.nome} concluída.`); aoMudar(); }
          catch (e) { toast(e.message); }
        } }, `Concluir ${pos.nome}`) : null) : null);
  }
  const c = ref.ciclo;
  const ciclo = c.recebido_em ? h("p", { class: "pequeno", style: "margin:0" },
    h("strong", {}, "Recebimento → entrega: "),
    c.entregue ? `${dias(c.dias_ate_entrega)} (recebido em ${dataHora(c.recebido_em)}, entregue em ${dataHora(c.entregue_em)})`
      : `${dias(c.dias_ate_entrega)} desde o recebimento em ${dataHora(c.recebido_em)}, ainda não entregue`,
    c.faturado_em ? ` · faturado ${dias(c.dias_ate_faturar)} depois da entrega` : "") : null;
  const passadas = ref.etapas.filter((e) => e.status !== "pendente");
  const tabela = h("div", { class: "tabela-caixa", style: "border:0" }, h("table", { style: "min-width:640px" },
    h("thead", {}, h("tr", {}, ["Etapa", "Situação", "Responsável", "Entrada", "Saída", "Dias"].map((t, i) => h("th", { class: i === 5 ? "dir" : "" }, t)))),
    h("tbody", {}, passadas.map((e) => h("tr", { class: e.codigo === ref.posicao ? "sel" : "" },
      h("td", { style: "font-weight:600" }, `${e.ordem} · ${e.nome}`),
      h("td", {}, etiquetaStatusEtapa(e.status)),
      h("td", {}, pessoaDe(e)),
      h("td", { class: "suave" }, entrada(e)),
      h("td", { class: "suave" }, saida(e) + (e.fim_em && e.nf ? ` · NF ${e.nf}` : "")),
      h("td", { class: "dir" }, dias(e.dias)))))));
  const log = h("details", {}, h("summary", { class: "pequeno", style: "cursor:pointer;font-weight:600" }, `Todas as mudanças (${ref.historico.length})`),
    h("ul", { class: "historico" }, ref.historico.map((x) => h("li", {},
      h("span", { class: "suave" }, dataHora(x.em)), " ",
      h("strong", {}, x.etapa_nome), `: ${nomeStatus(x.de)} → ${nomeStatus(x.para)}`,
      x.pessoa ? ` · ${x.pessoa}` : "", x.nf ? ` · NF ${x.nf}` : "", x.usuario ? ` · por ${x.usuario}` : ""))));
  return h("section", { class: "cartao", style: "display:flex;flex-direction:column;gap:14px" },
    h("h2", {}, "Etapa atual"), atual, ciclo,
    h("h2", { style: "margin-top:4px" }, "Histórico das etapas"),
    passadas.length ? tabela : h("p", { class: "suave pequeno", style: "margin:0" }, "Sem etapas registradas."), log);
}

function diasDesde(iso) {
  if (!iso) return null;
  const br = (d) => new Date(d.getTime() - 3 * 3600e3).toISOString().slice(0, 10);
  return Math.round((new Date(br(new Date())) - new Date(br(new Date(iso)))) / 864e5);
}
