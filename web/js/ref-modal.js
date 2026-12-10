// Modal da miniatura na lista do PC (spec item 20): fotos da piloto e da ficha técnica, no meio os
// quadros de moldes com os painéis de cada um, foto ampliada, e troca de Classificação e Etapa sem sair da lista.
import { api, h, toast, etiquetaEtapa } from "./comum.js";
import { camposClassificacao } from "./classificacao-ui.js";
import { mover } from "./etapas-ui.js";
import { campoPaineis, somaPaineis } from "./foto-ui.js";

const PAPEIS_DO_MODAL = ["piloto-frente", "piloto-costas", "piloto-detalhe", "ficha-tecnica"];

// Campos da linha da lista que saem do detalhe (GET/PUT) ou da resposta do mover.
export function camposDaLinha(resp) {
  const out = {};
  if (resp.status) out.status = resp.status;  // painéis + foto da piloto deixam a referência completa (spec item 6)
  if (resp.classificacao) {
    const c = resp.classificacao;
    Object.assign(out, { paineis: c.paineis, modelagem_complexa: c.modelagem_complexa, dificuldade: c.dificuldade,
      dificuldade_nome: c.dificuldade_nome, dificuldade_manual: c.manual });
  }
  if (resp.etapas) {
    const pos = resp.etapas.find((e) => e.codigo === resp.posicao);
    Object.assign(out, { etapa: resp.posicao || null, etapa_nome: pos ? pos.nome : null, etapa_status: pos ? pos.status : null });
  }
  return out;
}

// ctx: { papeis, definicoes, catalogo, podeMover }. aoMudar(campos) atualiza a linha da lista.
export async function abrir(cod, ctx, aoMudar) {
  const corpo = h("div", { class: "rm-corpo" }, h("p", { class: "suave" }, "Carregando…"));
  const dlg = h("dialog", { class: "dialogo rm", "aria-label": `Referência ${cod}` },
    h("div", { class: "rm-topo" },
      h("h2", { style: "font-size:20px;margin:0" }, cod),
      h("span", { class: "pequeno suave", id: "rm-sub" }),
      h("button", { class: "btn btn-sm", type: "button", style: "margin-left:auto", onclick: () => fechar() }, "Fechar")),
    corpo);
  function fechar() { dlg.close(); dlg.remove(); }
  dlg.addEventListener("cancel", (e) => { e.preventDefault(); fechar(); });
  document.body.append(dlg);
  dlg.showModal();

  let ref;
  try { ref = await api(`/api/referencias/${encodeURIComponent(cod)}`); }
  catch (e) { corpo.replaceChildren(h("p", { class: "erro" }, e.message)); return; }
  const nomePapel = Object.fromEntries(ctx.papeis.map((p) => [p.codigo, p.nome]));
  const sub = dlg.querySelector("#rm-sub");
  const subtitulo = () => {
    const p = ref.classificacao.paineis;
    sub.textContent = [[ref.tipo_nome, ref.marca_nome].filter(Boolean).join(" · "), p ? `${p} painéis` : "painéis não informados"]
      .filter(Boolean).join(" · ");
  };
  subtitulo();

  // Fotos: piloto (se a referência tem) e ficha técnica.
  const quadros = ref.fotos.filter((f) => f.papel === "quadro-moldes");
  const fotos = [...ref.fotos.filter((f) => PAPEIS_DO_MODAL.includes(f.papel)), ...quadros];  // ordem das setas no ampliar
  const papeisVisiveis = PAPEIS_DO_MODAL.filter((c) => ref.papeis.includes(c) || fotos.some((f) => f.papel === c));
  const grupos = papeisVisiveis.map((c) => {
    const doPapel = fotos.filter((f) => f.papel === c && f.papel !== "quadro-moldes");
    return h("section", { class: "rm-grupo" }, h("h3", {}, nomePapel[c] || c),
      doPapel.length
        ? h("div", { class: "rm-fotos" }, doPapel.map((f) => h("button", { type: "button", class: "rm-foto", "aria-label": `Ampliar ${f.nome}`,
            onclick: () => ampliar(fotos, fotos.indexOf(f), nomePapel) }, h("img", { src: `/api/fotos/${f.id}/miniatura`, alt: f.nome, loading: "lazy" }))))
        : h("p", { class: "pequeno suave", style: "margin:0" }, "Sem foto."));
  });
  const colFotos = h("div", { class: "rm-col-fotos" },
    ref.tem_piloto ? null : h("p", { class: "pequeno suave", style: "margin:0" }, "Referência sem peça piloto."), grupos);

  // Quadros de moldes: painéis por quadro; a soma vira os painéis da referência (spec item 8).
  const soma = h("span", { class: "pequeno suave" });
  const mostrarSoma = () => { const n = somaPaineis(quadros); soma.textContent = n ? `${n} painéis no total` : "Digite os painéis de cada quadro."; };
  mostrarSoma();
  const colQuadro = h("div", { class: "rm-col-quadro" },
    h("h3", {}, nomePapel["quadro-moldes"] || "Quadro de moldes"), soma,
    quadros.length
      ? h("div", { class: "rm-quadros" }, quadros.map((f) => h("div", { class: "rm-quadro" },
          h("button", { type: "button", class: "rm-foto", "aria-label": `Ampliar ${f.nome}`, onclick: () => ampliar(fotos, fotos.indexOf(f), nomePapel) },
            h("img", { src: `/api/fotos/${f.id}/miniatura`, alt: f.nome, loading: "lazy" })),
          campoPaineis(f, async () => {
            mostrarSoma();
            ref = await api(`/api/referencias/${encodeURIComponent(cod)}`);
            campos.paineis.value = ref.classificacao.paineis ?? "";
            campos.paineis.dispatchEvent(new Event("input"));
            subtitulo();
            aoMudar(camposDaLinha(ref));
          }))))
      : h("p", { class: "pequeno suave", style: "margin:0" }, "Sem foto."));

  // Classificação: mesmos campos do modal "Editar"; salva pelo PUT que já existe.
  const campos = camposClassificacao({ paineis: ref.classificacao.paineis, modelagem_complexa: ref.classificacao.modelagem_complexa,
    dificuldade: ref.classificacao.dificuldade, manual: ref.classificacao.manual }, ctx.catalogo.limites);
  const erro = h("p", { class: "erro", hidden: true, role: "alert" });
  const salvar = h("button", { class: "btn btn-pri btn-sm", type: "submit" }, "Salvar classificação");
  const form = h("form", { class: "rm-classif" }, h("h3", {}, "Classificação"), ...campos.elementos, erro,
    h("div", { style: "display:flex;justify-content:flex-end" }, salvar));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    salvar.disabled = true; erro.hidden = true;
    try {
      ref = await api(`/api/referencias/${cod}/classificacao`, { method: "PUT", json: campos.valores() });
      subtitulo();
      aoMudar(camposDaLinha(ref));
      toast(`Classificação de ${cod} salva.`);
    } catch (ex) { erro.hidden = false; erro.textContent = ex.message; }
    salvar.disabled = false;
  });

  // Etapa: o mover que já existe (pede responsável e NF). Sem a área quadro_mover, só leitura.
  const caixaEtapa = h("div", { class: "rm-etapa" });
  const desenharEtapa = () => {
    const pos = ref.etapas.find((e) => e.codigo === ref.posicao);
    const linha = [h("h3", {}, "Etapa"), etiquetaEtapa(pos && pos.nome, pos && pos.status)];
    if (ctx.podeMover) {
      const destinos = ctx.definicoes.filter((d) => d.codigo !== ref.posicao);
      const sel = h("select", { "aria-label": "Mover para a etapa" }, h("option", { value: "" }, "Mover para…"),
        ...destinos.map((d) => h("option", { value: d.codigo }, `${d.ordem} · ${d.nome}${d.pode_pular ? " (pode pular)" : ""}`)));
      sel.addEventListener("change", async () => {
        const destino = destinos.find((d) => d.codigo === sel.value);
        if (!destino) return;
        const r = await mover(cod, destino, ctx.catalogo, pos || {});
        if (r) { ref = { ...ref, ...r }; aoMudar(camposDaLinha(r)); }
        desenharEtapa();
      });
      linha.push(sel);
    } else linha.push(h("p", { class: "pequeno suave", style: "margin:0" }, "Seu perfil não troca a etapa (só no Quadro, por quem move)."));
    caixaEtapa.replaceChildren(...linha);
  };
  desenharEtapa();

  corpo.replaceChildren(colFotos, colQuadro, h("div", { class: "rm-col-edicao" }, caixaEtapa, form,
    h("a", { href: `/pc/ref.html?cod=${encodeURIComponent(cod)}`, class: "pequeno" }, "Abrir o detalhe completo")));
}

// Foto ampliada: original ajustado à tela; clique alterna para 100%; setas passam; Esc fecha.
export function ampliar(fotos, i, nomePapel) {
  const img = h("img", { alt: "" });
  const legenda = h("span", {});
  const palco = h("div", { class: "visor-palco ajustada" }, img);
  const anterior = h("button", { class: "btn btn-sm", type: "button", "aria-label": "Foto anterior", onclick: () => ir(-1) }, "‹");
  const proxima = h("button", { class: "btn btn-sm", type: "button", "aria-label": "Próxima foto", onclick: () => ir(1) }, "›");
  const dlg = h("dialog", { class: "visor", "aria-label": "Foto ampliada" },
    h("div", { class: "visor-barra" }, legenda, h("span", { class: "visor-dica" }, "Clique na foto para ver em 100%"),
      h("div", { style: "display:flex;gap:8px;margin-left:auto" }, anterior, proxima,
        h("a", { class: "btn btn-sm", id: "visor-baixar" }, "Baixar"),
        h("button", { class: "btn btn-sm", type: "button", onclick: () => fechar() }, "Fechar"))),
    palco);
  function mostrar() {
    const f = fotos[i];
    palco.classList.add("ajustada");
    legenda.textContent = `${nomePapel[f.papel] || f.papel} · ${i + 1} de ${fotos.length}`;
    img.alt = f.nome;
    img.src = `/api/fotos/${f.id}/original`;
    dlg.querySelector("#visor-baixar").href = `/api/fotos/${f.id}/original`;
    anterior.disabled = i === 0; proxima.disabled = i === fotos.length - 1;
  }
  function ir(d) { const n = i + d; if (n >= 0 && n < fotos.length) { i = n; mostrar(); } }
  function fechar() { dlg.close(); dlg.remove(); }
  img.addEventListener("click", () => palco.classList.toggle("ajustada"));
  dlg.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") { e.preventDefault(); ir(-1); }
    if (e.key === "ArrowRight") { e.preventDefault(); ir(1); }
  });
  dlg.addEventListener("cancel", (e) => { e.preventDefault(); fechar(); });
  document.body.append(dlg);
  mostrar();
  dlg.showModal();
}
