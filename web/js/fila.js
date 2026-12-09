// Fila de envio no aparelho (IndexedDB). Sem rede, a foto espera aqui e reenvia sozinha.
const BANCO = "moldes", LOJA = "fila";
let ouvintes = [], rodando = false;
export const progresso = new Map(); // id -> 0..1

function abrir() {
  return new Promise((ok, falha) => {
    const req = indexedDB.open(BANCO, 1);
    req.onupgradeneeded = () => req.result.createObjectStore(LOJA, { keyPath: "id" });
    req.onsuccess = () => ok(req.result);
    req.onerror = () => falha(req.error);
  });
}

async function op(modo, fn) {
  const db = await abrir();
  return new Promise((ok, falha) => {
    const tx = db.transaction(LOJA, modo);
    const r = fn(tx.objectStore(LOJA));
    tx.oncomplete = () => ok(r && r.result);
    tx.onerror = () => falha(tx.error);
  });
}

export const listar = () => op("readonly", (s) => s.getAll());
const remover = (id) => op("readwrite", (s) => s.delete(id));

export function aoMudar(fn) { ouvintes.push(fn); }
function avisar(evento) { ouvintes.forEach((f) => f(evento)); }

export async function adicionar(cod, papel, blob) {
  const id = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  await op("readwrite", (s) => s.put({ id, cod, papel, blob, criado: Date.now() }));
  avisar({ tipo: "adicionado", id });
  processar();
  return id;
}

function enviarXhr(item) {
  return new Promise((ok, falha) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `/api/referencias/${encodeURIComponent(item.cod)}/fotos`);
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) { progresso.set(item.id, e.loaded / e.total); avisar({ tipo: "progresso", id: item.id }); } };
    xhr.onload = () => {
      let corpo = null; try { corpo = JSON.parse(xhr.responseText); } catch (_) {}
      if (xhr.status >= 200 && xhr.status < 300) ok(corpo);
      else falha({ status: xhr.status, detalhe: corpo && corpo.detail });
    };
    xhr.onerror = () => falha({ status: 0 });
    const fd = new FormData();
    fd.append("papel", item.papel);
    fd.append("arquivo", item.blob, "foto.jpg");
    xhr.send(fd);
  });
}

export async function processar() {
  if (rodando) return;
  rodando = true;
  try {
    for (const item of await listar()) {
      try {
        const foto = await enviarXhr(item);
        await remover(item.id);
        progresso.delete(item.id);
        avisar({ tipo: "enviado", id: item.id, cod: item.cod, foto });
      } catch (e) {
        progresso.delete(item.id);
        if (e.status === 0 || e.status >= 500) { avisar({ tipo: "sem-rede" }); break; } // tenta depois
        if (e.status === 401) { avisar({ tipo: "login" }); break; }
        await remover(item.id); // recusa definitiva (409, 422...): não adianta repetir
        avisar({ tipo: "recusado", id: item.id, cod: item.cod, mensagem: typeof e.detalhe === "string" ? e.detalhe : "foto recusada" });
      }
    }
  } finally { rodando = false; }
}

window.addEventListener("online", processar);
setInterval(processar, 15000);
