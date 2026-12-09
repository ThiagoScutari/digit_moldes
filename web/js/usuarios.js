// Usuários (só administrador). Sem exclusão: desativar preserva o histórico de quem fez o quê.
import { api, h, toast, dataCurta } from "./comum.js";
import * as nav from "./nav.js";

const PERFIS = [
  ["digitalizacao", "Digitalização", "Só o fluxo de fotos e o Meu trabalho"],
  ["digitalizacao_relatorios", "Digitalização + relatórios", "Fotos, referências, quadro (só ver) e relatórios"],
  ["admin", "Administrador", "Tudo, inclusive usuários"],
];
const main = document.getElementById("conteudo");
let me, usuarios = [], editando = null;
const corpoTabela = h("tbody");
const painel = h("aside", { class: "painel" });

async function carregar() {
  usuarios = await api("/api/usuarios");
  corpoTabela.replaceChildren(...usuarios.map((u) => h("tr", { class: editando && editando.id === u.id ? "atual" : "" },
    h("td", { style: "font-weight:600" }, u.nome),
    h("td", { class: "suave" }, u.login),
    h("td", {}, u.perfil_nome),
    h("td", {}, h("span", { class: `etiqueta ${u.ativo ? "et-ok" : "et-opc"}` }, u.ativo ? "Ativo" : "Desativado")),
    h("td", { class: "suave" }, u.ultimo_acesso ? dataCurta(u.ultimo_acesso) : "—"),
    h("td", { class: "dir" }, h("button", { type: "button", class: "link", onclick: () => abrir(u) }, "Editar")))));
}

function abrir(u) {
  editando = u;
  const proprio = u && u.login === me.login;
  const erro = h("p", { class: "erro", hidden: true });
  const nome = h("input", { name: "nome", value: u ? u.nome : "", required: true });
  const login = h("input", { name: "login", value: u ? u.login : "", required: true, autocapitalize: "off", readonly: !!u });
  const senha = h("input", { name: "senha", type: "password", autocomplete: "new-password", required: !u,
    placeholder: u ? "deixe vazio para manter" : "pelo menos 8 caracteres" });
  const radios = PERFIS.map(([v, rot, desc]) => h("label", { class: "opcao" },
    h("input", { type: "radio", name: "perfil", value: v, checked: (u ? u.perfil : "digitalizacao") === v, disabled: proprio }),
    h("span", {}, h("b", {}, rot), h("br"), h("span", { class: "suave" }, desc))));
  const valor = () => (radios.map((r) => r.querySelector("input")).find((i) => i.checked) || {}).value;

  async function salvar(ev) {
    ev.preventDefault(); erro.hidden = true;
    try {
      if (u) {
        const dados = { nome: nome.value };
        if (!proprio) dados.perfil = valor();
        if (senha.value) dados.senha = senha.value;
        await api(`/api/usuarios/${u.id}`, { method: "PUT", json: dados });
        toast(senha.value ? `${u.nome}: salvo. As sessões abertas foram encerradas.` : `${u.nome}: salvo.`);
      } else {
        await api("/api/usuarios", { method: "POST", json: { nome: nome.value, login: login.value, senha: senha.value, perfil: valor() } });
        toast(`${nome.value} criado. Passe a senha inicial para a pessoa.`);
      }
      editando = null; await carregar(); abrir(null);
    } catch (e) { erro.textContent = e.message; erro.hidden = false; }
  }

  async function alternarAtivo() {
    try {
      await api(`/api/usuarios/${u.id}`, { method: "PUT", json: { ativo: !u.ativo } });
      toast(u.ativo ? `${u.nome} desativado. As sessões abertas foram encerradas.` : `${u.nome} reativado.`);
      editando = null; await carregar(); abrir(null);
    } catch (e) { erro.textContent = e.message; erro.hidden = false; }
  }

  painel.replaceChildren(h("form", { style: "display:flex;flex-direction:column;gap:14px", onsubmit: salvar },
    h("h2", { style: "font-size:19px" }, u ? `Editar: ${u.nome}` : "Novo usuário"),
    h("label", { class: "campo" }, "Nome", nome),
    h("label", { class: "campo" }, "Login", login),
    h("fieldset", { style: "border:0;padding:0;background:none;gap:10px" }, h("legend", { style: "padding:0;margin-bottom:8px" }, "Perfil"), radios),
    h("label", { class: "campo" }, u ? "Redefinir senha" : "Senha inicial", senha),
    erro,
    h("div", { style: "display:flex;gap:10px;flex-wrap:wrap" },
      h("button", { class: "btn btn-pri btn-sm", type: "submit", style: "flex:1" }, u ? "Salvar" : "Criar"),
      u && !proprio ? h("button", { class: "btn btn-sm", type: "button", style: u.ativo ? "color:var(--vermelho);border-color:#e3b4ae" : "", onclick: alternarAtivo }, u.ativo ? "Desativar" : "Reativar") : null,
      u ? h("button", { class: "btn btn-sm", type: "button", onclick: () => { editando = null; carregar(); abrir(null); } }, "Cancelar") : null),
    proprio ? h("p", { class: "pequeno suave", style: "margin:0" }, "Na sua própria conta, o perfil e o Desativar ficam bloqueados, para o app nunca ficar sem administrador.") : null));
  carregar();
}

async function iniciar() {
  me = await nav.montar({ area: "usuarios", atual: "usuarios" });
  main.append(
    h("div", { class: "linha-tit" }, h("h1", { style: "font-size:28px" }, "Usuários"),
      h("button", { class: "btn btn-pri btn-sm", type: "button", onclick: () => abrir(null) }, "+ Novo usuário")),
    h("div", { class: "usuarios-grade" },
      h("section", { style: "display:flex;flex-direction:column;gap:10px" },
        h("div", { class: "tabela-caixa tabela-usuarios" }, h("table", {},
          h("thead", {}, h("tr", {}, ["Nome", "Login", "Perfil", "Situação", "Último acesso", ""].map((c) => h("th", {}, c)))),
          corpoTabela)),
        h("p", { class: "pequeno suave", style: "margin:0" }, "Não há exclusão: desativar preserva quem fez cada coisa e encerra as sessões abertas na hora.")),
      painel));
  await carregar();
  abrir(null);
}
iniciar().catch(() => {});
