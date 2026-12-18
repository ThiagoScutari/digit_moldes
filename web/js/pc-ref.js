import { api, h, mb, dataCurta, etiquetaStatus, etiquetaEtapa, icone, toast, etiquetaServico } from "./comum.js";
import * as nav from "./nav.js";
import { cartaoEtapas, mover } from "./etapas-ui.js";
import { editar, etiquetaDificuldade } from "./classificacao-ui.js";
import { seletorPapel, campoPaineis, somaPaineis } from "./foto-ui.js";
import { excluir } from "./excluir-ui.js";
import { ampliar } from "./ref-modal.js";

const conteudo = document.getElementById("conteudo");
const voltar = conteudo.firstElementChild;
const cod = new URLSearchParams(location.search).get("cod") || "";
let me, papeis, definicoes, catalogo, atualizarTopo = async () => {};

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

  // "A classificar" (fotos da carga do acervo) não está nos papéis da referência: entra só se tiver foto.
  // Cada foto: papel editável; no Quadro de moldes, os painéis daquele quadro (spec item 8).
  const comFotos = ref.fotos.some((f) => f.papel === "a-classificar") ? [...ref.papeis, "a-classificar"] : ref.papeis;
  const somaQuadro = h("span", { class: "pequeno suave", style: "font-weight:400" });
  const mostrarSoma = () => {
    const n = somaPaineis(ref.fotos);
    somaQuadro.textContent = n ? ` · ${n} painéis no total` : " · digite os painéis de cada quadro";
  };
  mostrarSoma();
  // Clicar na foto amplia (setas passam por todas, na ordem da tela); baixar só pelo ícone.
  // Lixeira em cada foto apaga só ela; a caixa marca várias e apaga de uma vez pela barra que aparece embaixo.
  const podeApagar = me.areas.includes("digitalizar");
  marcadas.clear();
  barra.hidden = true;
  const emOrdem = comFotos.flatMap((c) => ref.fotos.filter((f) => f.papel === c));
  const nomePapel = Object.fromEntries(Object.values(porCodigo).map((p) => [p.codigo, p.nome]));
  const grupos = comFotos.map((c) => {
    const p = porCodigo[c], fotos = ref.fotos.filter((f) => f.papel === c);
    if (!fotos.length) return null;
    return h("section", { class: "cartao grupo" },
      h("h2", {}, `${String(p.ordem).padStart(2, "0")} · ${p.nome}`, c === "quadro-moldes" ? somaQuadro : null),
      h("div", { class: "fotos" }, fotos.map((f) => h("figure", { class: f.largura > f.altura ? "largo" : "" },
        h("button", { type: "button", class: "foto-ampliar", "aria-label": `Ampliar ${f.nome}`, onclick: () => ampliar(emOrdem, emOrdem.indexOf(f), nomePapel) },
          h("img", { src: `/api/fotos/${f.id}/miniatura`, alt: f.nome, loading: "lazy" })),
        h("figcaption", {},
          podeApagar ? h("input", { type: "checkbox", class: "foto-marcar", "aria-label": `Selecionar ${f.nome}`, title: "Selecionar para apagar",
            checked: marcadas.has(f.id), onchange: (e) => marcar(f, e.target) }) : null,
          h("span", { title: f.nome }, f.nome),
          h("span", { class: "foto-acoes" },
            h("a", { href: `/api/fotos/${f.id}/original`, "aria-label": `Baixar ${f.nome}`, title: "Baixar original", style: "display:flex" }, icone.baixar()),
            podeApagar ? h("button", { type: "button", class: "foto-apagar", "aria-label": `Apagar ${f.nome}`, title: "Apagar esta foto",
              onclick: () => apagar([f]) }, icone.lixeira()) : null)),
        h("div", { class: "foto-edicao" }, seletorPapel(f, papeis, desenhar),
          c === "quadro-moldes" ? campoPaineis(f, async () => { await atualizarTopo(); mostrarSoma(); }) : null)))));
  }).filter(Boolean);

  const pulados = ref.papeis.filter((c) => !ref.fotos.some((f) => f.papel === c)).map((c) => porCodigo[c].nome);
  const obs = h("textarea", { rows: 3, style: "width:100%;font:inherit;font-size:15px;border:1px solid var(--borda);border-radius:10px;padding:10px" }, ref.observacao);
  const salvar = h("button", { class: "btn btn-sm", type: "button", style: "align-self:flex-start", onclick: async () => {
    await api(`/api/referencias/${ref.cod_produto}/observacao`, { method: "PUT", json: { observacao: obs.value } });
    salvar.textContent = "Salvo";
  } }, "Salvar observação");
  const topo = h("div", { style: "display:flex;flex-wrap:wrap;gap:16px;align-items:center;justify-content:space-between" });
  const desenharTopo = () => topo.replaceChildren(...cabecalho(ref, porCodigo));
  // Depois de gravar painéis de um quadro: só o topo muda (classificação e status), sem redesenhar as fotos.
  atualizarTopo = async () => { ref = await api(`/api/referencias/${encodeURIComponent(cod)}`); desenharTopo(); };
  desenharTopo();

  conteudo.replaceChildren(voltar, topo,
    cartaoEtapas(ref, definicoes, catalogo, me.areas.includes("quadro_mover"), desenhar),
    grupos.length ? h("div", { class: "grupos" }, grupos) : h("p", { class: "suave" }, "Nenhuma foto ainda."),
    h("section", { class: "cartao", style: "display:flex;flex-direction:column;gap:8px" },
      h("h2", {}, "Observação"),
      pulados.length ? h("p", { class: "pequeno suave", style: "margin:0" }, `Sem foto: ${pulados.join(", ")}.`) : null,
      obs, salvar),
    me.areas.includes("excluir_referencias")
      ? h("section", { class: "cartao", style: "display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between" },
        h("span", { class: "pequeno suave" }, "Código criado por engano ou repetido? Excluir apaga a referência, as fotos e as etapas."),
        h("button", { class: "btn btn-perigo btn-sm", type: "button", onclick: async () => {
          if ((await excluir([{ cod_produto: ref.cod_produto, fotos: ref.fotos.length, bytes: ref.bytes }])).length) location.href = "/pc/";
        } }, "Excluir referência"))
      : null);
}

// Seleção de fotos para apagar (spec, item 8).
const marcadas = new Map();
const contagem = h("span", {});
const barra = h("div", { class: "barra-selecao", hidden: true, role: "region", "aria-label": "Fotos selecionadas" }, contagem,
  h("button", { class: "btn btn-sm", type: "button", onclick: () => {
    marcadas.clear();
    document.querySelectorAll(".foto-marcar:checked").forEach((c) => { c.checked = false; c.closest("figure").classList.remove("marcada"); });
    mostrarBarra();
  } }, "Limpar"),
  h("button", { class: "btn btn-perigo btn-sm", type: "button", onclick: () => apagar([...marcadas.values()]) }, icone.lixeira(), "Apagar selecionadas"));
document.body.append(barra);

function mostrarBarra() {
  barra.hidden = !marcadas.size;
  contagem.textContent = marcadas.size === 1 ? "1 foto selecionada" : `${marcadas.size} fotos selecionadas`;
}

function marcar(f, caixa) {
  caixa.checked ? marcadas.set(f.id, f) : marcadas.delete(f.id);
  caixa.closest("figure").classList.toggle("marcada", caixa.checked);
  mostrarBarra();
}

// Confirma, apaga uma por uma e redesenha; os arquivos vão para a lixeira do armazenamento.
async function apagar(fotos) {
  const lista = fotos.map((f) => `• ${f.nome}`).join("\n");
  if (!window.confirm(`Apagar ${fotos.length === 1 ? "esta foto" : `estas ${fotos.length} fotos`}?\n\n${lista}\n\nElas saem da referência.`)) return;
  let ok = 0, erro = null;
  for (const f of fotos) {
    try { await api(`/api/fotos/${f.id}`, { method: "DELETE" }); ok++; } catch (e) { erro = e.message; }
  }
  toast(erro ? `${ok} de ${fotos.length} apagadas. ${erro}` : (ok === 1 ? "1 foto apagada." : `${ok} fotos apagadas.`));
  await desenhar();
}

// Topo do detalhe: os três selos são editáveis (spec item 8): Fotos, Etapa e Classificação.
function cabecalho(ref, porCodigo) {
  const peca = [ref.tipo_nome, ref.marca_nome].filter(Boolean).join(" · ");
  const pos = ref.etapas.find((e) => e.codigo === ref.posicao);
  const podeMover = me.areas.includes("quadro_mover");
  const selo = (rotulo, titulo, filhos, onclick) => h("button", { type: "button", class: "classif", "aria-label": rotulo, title: titulo, onclick },
    ...filhos, h("span", { class: "pequeno classif-editar" }, "Editar"));
  return [
    h("div", { style: "display:flex;flex-direction:column;gap:6px" },
      h("div", { style: "display:flex;align-items:center;gap:12px;flex-wrap:wrap" }, h("h1", { style: "font-size:32px" }, ref.cod_produto),
        selo("Editar status das fotos", "Status das fotos", [etiquetaStatus(ref.status)], async () => {
          if (await editarStatus(ref)) desenhar();
        }),
        podeMover
          ? selo("Mover etapa", "Mover para outra etapa", [etiquetaEtapa(pos && pos.nome, pos && pos.status)], async () => {
            const destinos = definicoes.filter((d) => d.codigo !== ref.posicao);
            if (await mover(ref.cod_produto, null, catalogo, pos || {}, destinos)) desenhar();
          })
          : etiquetaEtapa(pos && pos.nome, pos && pos.status),
        ref.servico ? etiquetaServico(ref.servico, ref.servico_nome) : null,
        selo("Editar classificação", "Classificação", [etiquetaDificuldade(ref.classificacao.dificuldade, ref.classificacao.dificuldade_nome, ref.classificacao.manual),
          ref.classificacao.paineis ? h("span", { class: "pequeno suave" }, `${ref.classificacao.paineis} painéis`) : null].filter(Boolean), async () => {
          if (await editar(ref.cod_produto, ref.classificacao, catalogo.limites)) desenhar();
        })),
      h("span", { class: "pequeno suave" }, [peca, `${ref.fotos.length} fotos · ${mb(ref.bytes)}`,
        ref.piloto_definido ? `${ref.tem_piloto ? "com" : "sem"} peça piloto` : "piloto ainda não informada",
        `atualizada em ${dataCurta(ref.atualizado_em)}`].filter(Boolean).join(" · ")),
      ref.faltantes.length && ref.status !== "completa" ? h("span", { class: "erro" }, `Falta: ${ref.faltantes.map((c) => porCodigo[c].nome.toLowerCase()).join(", ")}`) : null),
    ref.fotos.length ? h("a", { class: "btn btn-pri", style: "height:48px", href: `/api/referencias/${ref.cod_produto}/zip` }, icone.baixar(), `Baixar ZIP (${ref.cod_produto}.zip)`) : null,
  ].filter(Boolean);
}

// Selo Fotos: Em andamento ou Completa, à mão. Devolve true se gravou.
function editarStatus(ref) {
  return new Promise((resolve) => {
    const opcoes = [["em_andamento", "Em andamento"], ["completa", "Completa"]];
    const radios = opcoes.map(([v, t]) => h("label", { class: "opcao" },
      h("input", { type: "radio", name: "st", value: v, checked: ref.status === v }), h("span", {}, t)));
    const erro = h("p", { class: "erro", hidden: true, role: "alert" });
    const form = h("form", { class: "dialogo-corpo" }, h("h2", { style: "font-size:19px" }, `Fotos · ${ref.cod_produto}`), ...radios,
      h("p", { class: "pequeno suave", style: "margin:0;line-height:1.4" },
        "Fica completa sozinha quando tem os painéis e uma foto da piloto. Aqui você corrige à mão; as etapas não mudam."),
      erro, h("div", { style: "display:flex;gap:10px;justify-content:flex-end" },
        h("button", { class: "btn btn-sm", type: "button", onclick: () => fechar(false) }, "Cancelar"),
        h("button", { class: "btn btn-pri btn-sm", type: "submit" }, "Salvar")));
    const dlg = h("dialog", { class: "dialogo", "aria-label": `Status das fotos de ${ref.cod_produto}` }, form);
    function fechar(v) { dlg.close(); dlg.remove(); resolve(v); }
    dlg.addEventListener("cancel", (e) => { e.preventDefault(); fechar(false); });
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const status = form.querySelector("input[name=st]:checked").value;
      if (status === ref.status) return fechar(false);
      try {
        await api(`/api/referencias/${ref.cod_produto}/status`, { method: "PUT", json: { status } });
        toast(`Fotos de ${ref.cod_produto}: ${opcoes.find((o) => o[0] === status)[1]}.`);
        fechar(true);
      } catch (ex) { erro.hidden = false; erro.textContent = ex.message; }
    });
    document.body.append(dlg);
    dlg.showModal();
  });
}

iniciar();
