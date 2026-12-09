import { api, h, mb, dataCurta, etiquetaStatus, etiquetaEtapa, icone } from "./comum.js";
import * as nav from "./nav.js";
import { cartaoEtapas } from "./etapas-ui.js";
import { editar, etiquetaDificuldade } from "./classificacao-ui.js";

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

  // "A classificar" (fotos da carga do acervo) não está nos papéis da referência: entra só se tiver foto.
  const comFotos = ref.fotos.some((f) => f.papel === "a-classificar") ? [...ref.papeis, "a-classificar"] : ref.papeis;
  const grupos = comFotos.map((c) => {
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
          etiquetaStatus(ref.status), etiquetaEtapa(pos && pos.nome, pos && pos.status),
          h("button", { type: "button", class: "classif", "aria-label": "Editar classificação", onclick: async () => {
            if (await editar(ref.cod_produto, ref.classificacao, catalogo.limites)) desenhar();
          } }, etiquetaDificuldade(ref.classificacao.dificuldade, ref.classificacao.dificuldade_nome, ref.classificacao.manual),
            ref.classificacao.paineis ? h("span", { class: "pequeno suave" }, `${ref.classificacao.paineis} painéis`) : null,
            h("span", { class: "pequeno classif-editar" }, "Editar"))),
        h("span", { class: "pequeno suave" }, [peca, `${ref.fotos.length} fotos · ${mb(ref.bytes)}`,
          ref.piloto_definido ? `${ref.tem_piloto ? "com" : "sem"} peça piloto` : "piloto ainda não informada",
          `atualizada em ${dataCurta(ref.atualizado_em)}`].filter(Boolean).join(" · ")),
        ref.faltantes.length ? h("span", { class: "erro" }, `Falta: ${ref.faltantes.map((c) => porCodigo[c].nome.toLowerCase()).join(", ")}`) : null),
      ref.fotos.length ? h("a", { class: "btn btn-pri", style: "height:48px", href: `/api/referencias/${ref.cod_produto}/zip` }, icone.baixar(), `Baixar ZIP (${ref.cod_produto}.zip)`) : null),
    cartaoEtapas(ref, definicoes, catalogo, me.areas.includes("quadro_mover"), desenhar),
    grupos.length ? h("div", { class: "grupos" }, grupos) : h("p", { class: "suave" }, "Nenhuma foto ainda."),
    h("section", { class: "cartao", style: "display:flex;flex-direction:column;gap:8px" },
      h("h2", {}, "Observação"),
      pulados.length ? h("p", { class: "pequeno suave", style: "margin:0" }, `Sem foto: ${pulados.join(", ")}.`) : null,
      obs, salvar));
}

iniciar();
