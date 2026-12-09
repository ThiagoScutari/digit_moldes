import { api, h, mb, dataCurta, dataHora, etiquetaStatus, etiquetaEtapa, icone, toast } from "./comum.js";
import * as nav from "./nav.js";
import { cartaoEtapas } from "./etapas-ui.js";

const conteudo = document.getElementById("conteudo");
const voltar = conteudo.firstElementChild;
const cod = new URLSearchParams(location.search).get("cod") || "";
let me, papeis, definicoes, catalogo;

async function iniciar() {
  try { me = await nav.montar({ area: "referencias", atual: "referencias" }); } catch (_) { return; }
  try { [papeis, definicoes, catalogo] = await Promise.all([api("/api/papeis"), api("/api/etapas"), api("/api/catalogo")]); }
  catch (e) { conteudo.append(h("p", { class: "erro" }, e.message)); return; }
  await desenhar();
}

async function desenhar() {
  let ref;
  try { ref = await api(`/api/referencias/${encodeURIComponent(cod)}`); }
  catch (e) { conteudo.replaceChildren(voltar, h("p", { class: "erro" }, e.message)); return; }
  document.title = `${ref.cod_produto} · Moldes`;
  const porCodigo = Object.fromEntries(papeis.map((p) => [p.codigo, p]));

  const grupos = ref.papeis.map((c) => {
    const p = porCodigo[c], fotos = ref.fotos.filter((f) => f.papel === c);
    if (!fotos.length) return null;
    return h("section", { class: "cartao grupo" },
      h("h2", {}, `${String(p.ordem).padStart(2, "0")} · ${p.nome}`),
      h("div", { class: "fotos" }, fotos.map((f) => h("figure", { class: f.largura > f.altura ? "largo" : "" },
        h("a", { href: `/api/fotos/${f.id}/original`, "aria-label": `Baixar ${f.nome}` }, h("img", { src: `/api/fotos/${f.id}/miniatura`, alt: f.nome, loading: "lazy" })),
        h("figcaption", {}, h("span", { title: f.nome }, f.nome),
          h("a", { href: `/api/fotos/${f.id}/original`, "aria-label": `Baixar ${f.nome}`, style: "display:flex" }, icone.baixar()))))));
  }).filter(Boolean);

  const pulados = ref.papeis.filter((c) => !ref.fotos.some((f) => f.papel === c)).map((c) => porCodigo[c].nome);
  const obs = h("textarea", { rows: 3, style: "width:100%;font:inherit;font-size:15px;border:1px solid var(--borda);border-radius:10px;padding:10px" }, ref.observacao);
  const salvar = h("button", { class: "btn btn-sm", type: "button", style: "align-self:flex-start", onclick: async () => {
    await api(`/api/referencias/${ref.cod_produto}/observacao`, { method: "PUT", json: { observacao: obs.value } });
    salvar.textContent = "Salvo";
  } }, "Salvar observação");
  const peca = [ref.tipo_nome, ref.marca_nome].filter(Boolean).join(" · ");
  const pos = ref.etapas.find((e) => e.codigo === ref.posicao);

  conteudo.replaceChildren(voltar,
    h("div", { style: "display:flex;flex-wrap:wrap;gap:16px;align-items:center;justify-content:space-between" },
      h("div", { style: "display:flex;flex-direction:column;gap:6px" },
        h("div", { style: "display:flex;align-items:center;gap:12px;flex-wrap:wrap" }, h("h1", { style: "font-size:32px" }, ref.cod_produto),
          etiquetaStatus(ref.status), etiquetaEtapa(pos && pos.nome, pos && pos.status)),
        h("span", { class: "pequeno suave" }, [peca, `${ref.fotos.length} fotos · ${mb(ref.bytes)}`,
          ref.piloto_definido ? `${ref.tem_piloto ? "com" : "sem"} peça piloto` : "piloto ainda não informada",
          `atualizada em ${dataCurta(ref.atualizado_em)}`].filter(Boolean).join(" · ")),
        ref.faltantes.length ? h("span", { class: "erro" }, `Falta: ${ref.faltantes.map((c) => porCodigo[c].nome.toLowerCase()).join(", ")}`) : null),
      ref.fotos.length ? h("a", { class: "btn btn-pri", style: "height:48px", href: `/api/referencias/${ref.cod_produto}/zip` }, icone.baixar(), `Baixar ZIP (${ref.cod_produto}.zip)`) : null),
    h("div", { class: "detalhe-grade" }, cartaoClassificacao(ref),
      cartaoEtapas(ref, definicoes, catalogo, me.areas.includes("quadro_mover"), desenhar)),
    grupos.length ? h("div", { class: "grupos" }, grupos) : h("p", { class: "suave" }, "Nenhuma foto ainda."),
    h("section", { class: "cartao", style: "display:flex;flex-direction:column;gap:8px" },
      h("h2", {}, "Observação"),
      pulados.length ? h("p", { class: "pequeno suave", style: "margin:0" }, `Sem foto: ${pulados.join(", ")}.`) : null,
      obs, salvar));
}

// Classificação: painéis + modelagem complexa calculam a dificuldade; dá para corrigir à mão.
function cartaoClassificacao(ref) {
  const c = ref.classificacao, lim = catalogo.limites;
  const paineis = h("input", { type: "number", min: "1", max: "999", value: c.paineis ?? "", style: "width:110px;height:44px", "aria-label": "Painéis" });
  const complexa = h("input", { type: "checkbox", checked: c.modelagem_complexa });
  const manual = h("select", { style: "height:44px;font-size:15px", "aria-label": "Dificuldade" },
    h("option", { value: "" }, "Automática"), ...[["basico", "Básico"], ["medio", "Médio"], ["complexo", "Complexo"]]
      .map(([v, t]) => h("option", { value: v, selected: c.manual && c.dificuldade === v }, t)));
  const salvar = h("button", { class: "btn btn-pri btn-sm", type: "button", onclick: async () => {
    try {
      await api(`/api/referencias/${ref.cod_produto}/classificacao`, { method: "PUT",
        json: { paineis: paineis.value ? Number(paineis.value) : null, modelagem_complexa: complexa.checked, dificuldade: manual.value || null } });
      toast("Classificação salva."); desenhar();
    } catch (e) { toast(e.message); }
  } }, "Salvar");
  return h("section", { class: "cartao", style: "display:flex;flex-direction:column;gap:12px" },
    h("div", { style: "display:flex;justify-content:space-between;align-items:center;gap:10px" }, h("h2", {}, "Classificação"),
      c.dificuldade_nome ? h("span", { class: `etiqueta dif-${c.dificuldade}` }, c.dificuldade_nome + (c.manual ? " (à mão)" : "")) : h("span", { class: "etiqueta et-opc" }, "Sem classificação")),
    h("div", { style: "display:flex;gap:14px;flex-wrap:wrap;align-items:flex-end" },
      h("label", { class: "campo" }, "Painéis", paineis),
      h("label", { class: "campo" }, "Dificuldade", manual),
      h("label", { class: "opcao", style: "padding-bottom:10px" }, complexa, h("span", {}, "Franzidos, drapeados ou torções"))),
    h("p", { class: "pequeno suave", style: "margin:0;line-height:1.4" },
      `Automática: até ${lim.basico} painéis Básico, até ${lim.medio} Médio, acima Complexo. Franzidos, drapeados e torções: sempre Complexo.`),
    c.classificado_por ? h("p", { class: "pequeno suave", style: "margin:0" }, `Por ${c.classificado_por} em ${dataHora(c.classificado_em)}`) : null,
    salvar);
}

iniciar();
