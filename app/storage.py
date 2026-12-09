"""Armazenamento de arquivos. MinIO em produção; MemoriaStorage nos testes."""
import io
from typing import Iterator, Protocol


class Storage(Protocol):
    def gravar(self, chave: str, dados: bytes, content_type: str) -> None: ...
    def ler(self, chave: str) -> bytes: ...
    def ler_stream(self, chave: str) -> Iterator[bytes]: ...
    def mover(self, origem: str, destino: str) -> None: ...


class MemoriaStorage:
    def __init__(self) -> None:
        self.objetos: dict[str, bytes] = {}

    def gravar(self, chave, dados, content_type):
        self.objetos[chave] = bytes(dados)

    def ler(self, chave):
        return self.objetos[chave]

    def ler_stream(self, chave):
        dados = self.objetos[chave]
        for i in range(0, len(dados), 64 * 1024):
            yield dados[i:i + 64 * 1024]

    def mover(self, origem, destino):
        self.objetos[destino] = self.objetos.pop(origem)


class MinioStorage:
    def __init__(self, endpoint, access_key, secret_key, bucket, secure):
        from minio import Minio  # import tardio: testes não precisam do servidor
        self.cliente = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=secure)
        self.bucket = bucket
        if not self.cliente.bucket_exists(bucket):
            self.cliente.make_bucket(bucket)

    def gravar(self, chave, dados, content_type):
        self.cliente.put_object(self.bucket, chave, io.BytesIO(dados), len(dados), content_type=content_type)

    def ler(self, chave):
        resp = self.cliente.get_object(self.bucket, chave)
        try:
            return resp.read()
        finally:
            resp.close()
            resp.release_conn()

    def ler_stream(self, chave):
        resp = self.cliente.get_object(self.bucket, chave)
        try:
            yield from resp.stream(64 * 1024)
        finally:
            resp.close()
            resp.release_conn()

    def mover(self, origem, destino):
        from minio.commonconfig import CopySource
        self.cliente.copy_object(self.bucket, destino, CopySource(self.bucket, origem))
        self.cliente.remove_object(self.bucket, origem)
