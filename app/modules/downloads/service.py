"""ZIP em streaming: nada de arquivo temporário; ZIP_STORED porque JPEG não encolhe."""
import zipfile
from typing import Iterable, Iterator

from app.modules.fotos import service as fotos
from app.modules.referencias import service as referencias


class _Cano:
    """Arquivo só-escrita que acumula bytes para o gerador repassar."""

    def __init__(self) -> None:
        self.pedacos: list[bytes] = []

    def write(self, b) -> int:
        self.pedacos.append(bytes(b))
        return len(b)

    def flush(self) -> None:
        pass

    def esvaziar(self) -> bytes:
        dados = b"".join(self.pedacos)
        self.pedacos.clear()
        return dados


def _zip(con, storage, itens: Iterable[tuple[str, str]]) -> Iterator[bytes]:
    cano = _Cano()
    with zipfile.ZipFile(cano, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as zf:
        for nome, chave in itens:
            with zf.open(nome, "w", force_zip64=True) as destino:
                for pedaco in storage.ler_stream(chave):
                    destino.write(pedaco)
                    if sum(map(len, cano.pedacos)) >= 1 << 20:
                        yield cano.esvaziar()
            yield cano.esvaziar()
    yield cano.esvaziar()


def zip_referencia(con, storage, cod: str) -> Iterator[bytes]:
    referencias.obter(con, cod)
    return _zip(con, storage, fotos.arquivos_para_zip(con, cod))


def conferir_codigos(con, entradas: list[str]) -> tuple[list[str], list[str]]:
    """Normaliza e separa (encontrados, ausentes). Entrada inválida conta como ausente."""
    achados, ausentes = [], []
    for e in entradas:
        if not e.strip():
            continue
        try:
            cod = referencias.normalizar(e)
            referencias.obter(con, cod)
        except (referencias.CodigoInvalido, referencias.NaoEncontrada):
            ausentes.append(e.strip())
            continue
        if cod not in achados:
            achados.append(cod)
    return achados, ausentes


def zip_em_massa(con, storage, codigos: list[str]) -> Iterator[bytes]:
    itens = [(f"{cod}/{nome}", chave) for cod in codigos for nome, chave in fotos.arquivos_para_zip(con, cod)]
    return _zip(con, storage, itens)
