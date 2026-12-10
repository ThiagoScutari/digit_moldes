"""Configuração lida do ambiente. Os padrões aqui são os de docs/03_where/arquitetura.md."""
import os
from dataclasses import dataclass


def _bool(valor: str) -> bool:
    return valor.strip().lower() in ("1", "true", "sim", "yes")


@dataclass(frozen=True)
class Config:
    db_path: str = os.environ.get("DB_PATH") or "data/moldes.db"
    minio_endpoint: str = os.environ.get("MINIO_ENDPOINT") or "moldes-minio:9000"
    minio_access_key: str = os.environ.get("MINIO_ACCESS_KEY", "")
    minio_secret_key: str = os.environ.get("MINIO_SECRET_KEY", "")
    minio_bucket: str = os.environ.get("MINIO_BUCKET") or "moldes"
    minio_secure: bool = _bool(os.environ.get("MINIO_SECURE") or "false")
    cookie_secure: bool = _bool(os.environ.get("COOKIE_SECURE") or "true")
    admin_login: str = os.environ.get("ADMIN_LOGIN") or "admin"
    admin_senha: str = os.environ.get("ADMIN_SENHA", "")
    anthropic_api_key: str = os.environ.get("ANTHROPIC_API_KEY", "")

    def resumo(self) -> str:
        """Configuração efetiva sem segredos, para imprimir no boot (regra 7)."""
        return (
            f"DB_PATH={self.db_path} MINIO_ENDPOINT={self.minio_endpoint} "
            f"MINIO_BUCKET={self.minio_bucket} MINIO_SECURE={self.minio_secure} "
            f"COOKIE_SECURE={self.cookie_secure} ADMIN_LOGIN={self.admin_login} "
            f"MINIO_ACCESS_KEY={'definida' if self.minio_access_key else 'VAZIA'} "
            f"ADMIN_SENHA={'definida' if self.admin_senha else 'VAZIA'} "
            f"ANTHROPIC_API_KEY={'definida' if self.anthropic_api_key else 'VAZIA'}"
        )
