"""SQLite sem ORM. Esquema espelha docs/05_data/modelo.md (o auditor confere)."""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuario (
    id INTEGER PRIMARY KEY,
    login TEXT UNIQUE NOT NULL,
    nome TEXT NOT NULL,
    senha_hash TEXT NOT NULL,
    perfil TEXT NOT NULL,
    criado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS referencia (
    cod_produto TEXT PRIMARY KEY,
    tem_piloto INTEGER NOT NULL,
    status TEXT NOT NULL,
    observacao TEXT,
    criado_por INTEGER REFERENCES usuario(id),
    criado_em TEXT NOT NULL,
    atualizado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS foto (
    id INTEGER PRIMARY KEY,
    cod_produto TEXT NOT NULL REFERENCES referencia(cod_produto),
    papel TEXT NOT NULL,
    sequencia INTEGER NOT NULL,
    objeto TEXT NOT NULL,
    miniatura TEXT NOT NULL,
    tamanho_bytes INTEGER NOT NULL,
    largura INTEGER,
    altura INTEGER,
    sha256 TEXT NOT NULL,
    enviado_por INTEGER REFERENCES usuario(id),
    enviado_em TEXT NOT NULL,
    UNIQUE (cod_produto, papel, sequencia),
    UNIQUE (cod_produto, sha256)
);
CREATE TABLE IF NOT EXISTS sessao (
    token TEXT PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id),
    expira_em TEXT NOT NULL
);
"""


def agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def conectar(caminho: str) -> sqlite3.Connection:
    if caminho != ":memory:":
        Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(caminho, check_same_thread=False, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL") if caminho != ":memory:" else None
    con.executescript(ESQUEMA)
    return con
