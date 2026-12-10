// Edição por foto (spec item 8, ajuste de 10/12/2026): papel de cada foto e painéis de cada quadro.
import { api, h, toast } from "./comum.js";

// Seletor de papel. aoMudar() é chamado depois de gravar; em erro, volta ao papel atual.
export function seletorPapel(f, papeis, aoMudar) {
  const sel = h("select", { class: "foto-papel", "aria-label": `Papel de ${f.nome}` },
    ...papeis.map((p) => h("option", { value: p.codigo, selected: p.codigo === f.papel }, p.nome)));
  sel.addEventListener("change", async () => {
    sel.disabled = true;
    try {
      await api(`/api/fotos/${f.id}/papel`, { method: "PUT", json: { papel: sel.value } });
      toast(`Foto agora em ${papeis.find((p) => p.codigo === sel.value).nome}.`);
      await aoMudar();
    } catch (e) { toast(e.message); sel.value = f.papel; }
    sel.disabled = false;
  });
  return sel;
}

// Painéis de uma foto do Quadro de moldes. Grava ao sair do campo ou no Enter; aoSalvar() refaz a soma na tela.
export function campoPaineis(f, aoSalvar) {
  const inp = h("input", { type: "number", min: "1", max: "999", value: f.paineis ?? "", placeholder: "—",
    class: "foto-paineis", "aria-label": `Painéis no quadro ${f.nome}` });
  let gravado = inp.value;
  inp.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); inp.blur(); } });
  inp.addEventListener("change", async () => {
    if (inp.value === gravado) return;
    try {
      const r = await api(`/api/fotos/${f.id}/paineis`, { method: "PUT", json: { paineis: inp.value ? Number(inp.value) : null } });
      gravado = inp.value; f.paineis = r.paineis;
      await aoSalvar();
    } catch (e) { toast(e.message); inp.value = gravado; }
  });
  return h("label", { class: "foto-paineis-campo" }, "Painéis", inp);
}

export const somaPaineis = (fotos) => fotos.filter((f) => f.papel === "quadro-moldes" && f.paineis).reduce((s, f) => s + f.paineis, 0);
