// Service worker mínimo: torna o app instalável. Sem cache de API (dados sempre da rede);
// a fila offline das fotos vive no IndexedDB (js/fila.js), não aqui.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", () => {});
