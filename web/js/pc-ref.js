import { api, h, mb, dataCurta, etiquetaStatus, icone } from "./comum.js";

const conteudo = document.getElementById("conteudo");
const cod = new URLSearchParams(location.search).get("cod") || "";

async function iniciar() {
  let me;
  try { me = await api("/api/me"); document.getElementById("quem").textContent = me.login; }
  catch (_) { location.href = `/m/?volta=${encodeURIComponent(location.pathname + location.search)}`; return; }
  let ref, papeis;
  try { [ref, papeis] = await Promise.all([api(`/api/referencias/${encodeURIComponent(cod)}`), api("/api/papeis")]); }
  catch (e) { conteudo.append(h("p", { class: "erro" }, e.message)); return; }
  document.title = `${ref.cod_produto} · Moldes`;
  const porCodigo = Object.fromEntries(papeis.map((p) => [p.codigo, p]));
  const podeEditar = me.perfil !== "consulta";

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
  const obs = h("textarea", { rows: 3, style: "width:100%;font:inherit;font-size:15px;border:1px solid var(--borda);border-radius:10px;padding:10px", readonly: !podeEditar }, ref.observacao);
  const salvar = podeEditar ? h("button", { class: "btn btn-sm", type: "button", style: "align-self:flex-start", onclick: async () => {
    await api(`/api/referencias/${ref.cod_produto}/observacao`, { method: "PUT", json: { observacao: obs.value } });
    salvar.textContent = "Salvo";
  } }, "Salvar observação") : null;

  conteudo.append(
    h("div", { style: "display:flex;flex-wrap:wrap;gap:16px;align-items:center;justify-content:space-between" },
      h("div", { style: "display:flex;flex-direction:column;gap:6px" },
        h("div", { style: "display:flex;align-items:center;gap:12px" }, h("h1", { style: "font-size:32px" }, ref.cod_produto), etiquetaStatus(ref.status)),
        h("span", { class: "pequeno suave" }, `${ref.fotos.length} fotos · ${mb(ref.bytes)} · ${ref.tem_piloto ? "com" : "sem"} peça piloto · atualizada em ${dataCurta(ref.atualizado_em)}`),
        ref.faltantes.length ? h("span", { class: "erro" }, `Falta: ${ref.faltantes.map((c) => porCodigo[c].nome.toLowerCase()).join(", ")}`) : null),
      ref.fotos.length ? h("a", { class: "btn btn-pri", style: "height:48px", href: `/api/referencias/${ref.cod_produto}/zip` }, icone.baixar(), `Baixar ZIP (${ref.cod_produto}.zip)`) : null),
    grupos.length ? h("div", { class: "grupos" }, grupos) : h("p", { class: "suave" }, "Nenhuma foto ainda."),
    h("section", { class: "cartao", style: "display:flex;flex-direction:column;gap:8px" },
      h("h2", {}, "Observação"),
      pulados.length ? h("p", { class: "pequeno suave", style: "margin:0" }, `Sem foto: ${pulados.join(", ")}.`) : null,
      obs, salvar));
}

iniciar();
