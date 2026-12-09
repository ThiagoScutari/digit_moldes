// Início: um cartão por área do perfil. Quem só digitaliza não tem Início (vai para /m/).
import { h, icone } from "./comum.js";
import * as nav from "./nav.js";

const DESCRICAO = {
  digitalizar: "Fotografar uma referência nova ou continuar uma começada.",
  meu: "O que você digitalizou: hoje, na semana, no mês ou nas datas que escolher.",
  referencias: "Lista, detalhe e download em ZIP, individual ou em massa.",
  quadro: "Em que etapa cada referência está, com quem e desde quando.",
  relatorios: "Relatórios prontos por etapa, responsável e datas, em Excel ou PDF.",
  cadastros: "Tipos de peça, marcas, responsáveis e limites da dificuldade.",
  usuarios: "Criar pessoas, trocar perfil, redefinir senha, desativar.",
};
const IC = { digitalizar: "camera", meu: "lista", referencias: "pasta", quadro: "quadro", relatorios: "grafico", cadastros: "ajustes", usuarios: "pessoas" };

async function iniciar() {
  const me = await nav.montar({ atual: "inicio" });
  if (me.inicio !== "/inicio/") { location.replace(me.inicio); return; }
  const main = document.getElementById("conteudo");
  const cartoes = nav.itensDo(me).filter((i) => i.id !== "inicio").map((i, n) =>
    h("a", { class: `cartao-area${n === 0 ? " pri" : ""}`, href: i.href }, h("strong", {}, icone[IC[i.id]](), i.rot), h("span", {}, DESCRICAO[i.id])));
  main.append(h("h1", { style: "font-size:30px" }, `Olá, ${me.nome.split(" ")[0]}`), h("div", { class: "cartoes" }, cartoes));
}
iniciar().catch(() => {});
