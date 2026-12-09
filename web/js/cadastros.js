// Cadastros (só administrador): tipos de peça, marcas, responsáveis e limites da dificuldade.
import { api, h, toast } from "./comum.js";
import * as nav from "./nav.js";

const main = document.getElementById("conteudo");
const grade = h("div", { class: "cad-grade" });
let cat;

async function iniciar() {
  try { await nav.montar({ area: "cadastros", atual: "cadastros" }); } catch (_) { return; }
  main.append(h("h1", { style: "font-size:28px" }, "Cadastros"),
    h("p", { class: "suave", style: "margin:0;line-height:1.5" }, "O tipo e a marca saem do codProduto: 362202589 é tipo 36 e marca 22. Códigos sem nome aparecem como “Tipo 36 (sem nome)”."),
    grade);
  await carregar();
}

async function carregar(novo) {
  cat = novo || await api("/api/catalogo");
  grade.replaceChildren(listaCodigos("Tipos de peça", "tipos", cat.tipos, "1 a 3 dígitos"),
    listaCodigos("Marcas", "marcas", cat.marcas, "2 dígitos"), pessoas(), limites());
}

async function chamar(caminho, metodo, json) {
  try { return await api(caminho, { method: metodo, json }); }
  catch (e) { toast(e.message); return null; }
}

function listaCodigos(titulo, caminho, itens, dica) {
  const codigo = h("input", { inputmode: "numeric", placeholder: "Código", style: "width:90px", "aria-label": `Código (${dica})` });
  const nome = h("input", { placeholder: "Nome", style: "flex:1;min-width:120px", "aria-label": "Nome" });
  const salvar = async () => {
    const r = await chamar(`/api/cadastros/${caminho}`, "PUT", { codigo: codigo.value.trim(), nome: nome.value.trim() });
    if (r) { toast("Salvo."); carregar(r); }
  };
  return h("section", { class: "painel" }, h("h2", { style: "font-size:17px" }, titulo),
    h("ul", { class: "cad-lista" }, itens.map((i) => h("li", {},
      h("span", {}, h("strong", { style: "display:inline-block;min-width:44px" }, i.codigo), i.nome),
      h("span", { style: "display:flex;gap:12px" },
        h("button", { class: "link pequeno", type: "button", onclick: () => { codigo.value = i.codigo; nome.value = i.nome; nome.focus(); } }, "Editar"),
        h("button", { class: "link pequeno", type: "button", style: "color:var(--vermelho)", onclick: async () => {
          if (!window.confirm(`Apagar ${i.codigo} · ${i.nome}? As referências continuam, só ficam “sem nome”.`)) return;
          const r = await chamar(`/api/cadastros/${caminho}/${i.codigo}`, "DELETE");
          if (r) carregar(r);
        } }, "Apagar"))))),
    h("div", { class: "cad-form" }, codigo, nome, h("button", { class: "btn btn-pri btn-sm", type: "button", onclick: salvar }, "Salvar")),
    h("p", { class: "pequeno suave", style: "margin:0" }, `Código com ${dica}. Salvar um código que já existe troca o nome.`));
}

function pessoas() {
  const nome = h("input", { placeholder: "Nome", style: "flex:1;min-width:120px", "aria-label": "Nome" });
  const tipo = h("select", { "aria-label": "Interno ou externo" }, h("option", { value: "interno" }, "Interno"), h("option", { value: "externo" }, "Externo"));
  return h("section", { class: "painel" }, h("h2", { style: "font-size:17px" }, "Responsáveis"),
    h("p", { class: "pequeno suave", style: "margin:0;line-height:1.4" }, "Quem faz cada etapa. Externos (sem login) só entram em Variante, Conferência e Graduação."),
    h("ul", { class: "cad-lista" }, cat.pessoas.map((p) => h("li", { style: p.ativo ? "" : "opacity:.6" },
      h("span", {}, h("strong", {}, p.nome), h("span", { class: "pequeno suave" }, ` · ${p.tipo}${p.ativo ? "" : " · desativado"}`)),
      h("span", { style: "display:flex;gap:12px" },
        h("button", { class: "link pequeno", type: "button", onclick: async () => {
          const novo = window.prompt("Nome", p.nome);
          if (novo && await chamar(`/api/cadastros/pessoas/${p.id}`, "PUT", { nome: novo, tipo: p.tipo, ativo: p.ativo })) carregar();
        } }, "Renomear"),
        h("button", { class: "link pequeno", type: "button", onclick: async () => {
          if (await chamar(`/api/cadastros/pessoas/${p.id}`, "PUT", { nome: p.nome, tipo: p.tipo, ativo: !p.ativo })) carregar();
        } }, p.ativo ? "Desativar" : "Reativar"))))),
    h("div", { class: "cad-form" }, nome, tipo, h("button", { class: "btn btn-pri btn-sm", type: "button", onclick: async () => {
      if (await chamar("/api/cadastros/pessoas", "POST", { nome: nome.value.trim(), tipo: tipo.value })) { toast("Responsável incluído."); carregar(); }
    } }, "Incluir")));
}

function limites() {
  const b = h("input", { type: "number", min: "1", value: cat.limites.basico, style: "width:90px" });
  const m = h("input", { type: "number", min: "2", value: cat.limites.medio, style: "width:90px" });
  return h("section", { class: "painel" }, h("h2", { style: "font-size:17px" }, "Dificuldade"),
    h("div", { class: "cad-form" }, h("label", { class: "campo" }, "Básico até (painéis)", b), h("label", { class: "campo" }, "Médio até (painéis)", m),
      h("button", { class: "btn btn-pri btn-sm", type: "button", onclick: async () => {
        if (await chamar("/api/cadastros/limites", "PUT", { basico: Number(b.value), medio: Number(m.value) })) { toast("Limites salvos."); carregar(); }
      } }, "Salvar")),
    h("p", { class: "pequeno suave", style: "margin:0;line-height:1.4" },
      `Acima de ${cat.limites.medio} painéis é Complexo. Franzidos, drapeados e torções são sempre Complexo. Vale para as próximas classificações.`));
}

iniciar();
