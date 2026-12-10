"""SQLite sem ORM. Esquema espelha docs/05_data/modelo.md (o auditor confere)."""
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuario (
    id INTEGER PRIMARY KEY,
    login TEXT UNIQUE NOT NULL,
    nome TEXT NOT NULL,
    senha_hash TEXT NOT NULL,
    perfil TEXT NOT NULL,
    criado_em TEXT NOT NULL,
    ativo INTEGER NOT NULL DEFAULT 1,
    ultimo_acesso TEXT
);
CREATE TABLE IF NOT EXISTS referencia (
    cod_produto TEXT PRIMARY KEY,
    tem_piloto INTEGER NOT NULL,
    status TEXT NOT NULL,
    observacao TEXT,
    criado_por INTEGER REFERENCES usuario(id),
    criado_em TEXT NOT NULL,
    atualizado_em TEXT NOT NULL,
    concluido_por INTEGER REFERENCES usuario(id),
    concluido_em TEXT,
    piloto_definido INTEGER NOT NULL DEFAULT 1,
    paineis INTEGER,
    modelagem_complexa INTEGER NOT NULL DEFAULT 0,
    dificuldade TEXT,
    dificuldade_manual INTEGER NOT NULL DEFAULT 0,
    classificado_por INTEGER REFERENCES usuario(id),
    classificado_em TEXT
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
    paineis INTEGER,
    papel_sugerido TEXT,
    sugestao_confianca TEXT,
    sugerido_em TEXT,
    UNIQUE (cod_produto, papel, sequencia),
    UNIQUE (cod_produto, sha256)
);
CREATE TABLE IF NOT EXISTS tipo_peca (
    codigo TEXT PRIMARY KEY,
    nome TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS marca (
    codigo TEXT PRIMARY KEY,
    nome TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pessoa (
    id INTEGER PRIMARY KEY,
    nome TEXT NOT NULL,
    tipo TEXT NOT NULL,
    ativo INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS config (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS etapa_referencia (
    id INTEGER PRIMARY KEY,
    cod_produto TEXT NOT NULL REFERENCES referencia(cod_produto),
    etapa TEXT NOT NULL,
    status TEXT NOT NULL,
    pessoa_id INTEGER REFERENCES pessoa(id),
    nf TEXT,
    inicio_em TEXT,
    fim_em TEXT,
    registrado_por INTEGER REFERENCES usuario(id),
    UNIQUE (cod_produto, etapa)
);
CREATE TABLE IF NOT EXISTS etapa_historico (
    id INTEGER PRIMARY KEY,
    cod_produto TEXT NOT NULL,
    etapa TEXT NOT NULL,
    de_status TEXT NOT NULL,
    para_status TEXT NOT NULL,
    pessoa_id INTEGER,
    nf TEXT,
    usuario_id INTEGER REFERENCES usuario(id),
    em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessao (
    token TEXT PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id),
    expira_em TEXT NOT NULL
);
"""


# Colunas que entraram depois da primeira versão: banco antigo ganha a coluna no boot (ADR-004).
COLUNAS_NOVAS = (
    ("usuario", "ativo", "INTEGER NOT NULL DEFAULT 1"),
    ("usuario", "ultimo_acesso", "TEXT"),
    ("referencia", "concluido_por", "INTEGER REFERENCES usuario(id)"),
    ("referencia", "concluido_em", "TEXT"),
    ("referencia", "piloto_definido", "INTEGER NOT NULL DEFAULT 1"),
    ("referencia", "paineis", "INTEGER"),
    ("referencia", "modelagem_complexa", "INTEGER NOT NULL DEFAULT 0"),
    ("referencia", "dificuldade", "TEXT"),
    ("referencia", "dificuldade_manual", "INTEGER NOT NULL DEFAULT 0"),
    ("referencia", "classificado_por", "INTEGER REFERENCES usuario(id)"),
    ("referencia", "classificado_em", "TEXT"),
    ("foto", "paineis", "INTEGER"),
    ("foto", "papel_sugerido", "TEXT"),
    ("foto", "sugestao_confianca", "TEXT"),
    ("foto", "sugerido_em", "TEXT"),
)


def migrar(con: sqlite3.Connection) -> None:
    """Só acrescenta; nunca apaga nem renomeia. Idempotente."""
    for tabela, coluna, tipo in COLUNAS_NOVAS:
        existentes = {r[1] for r in con.execute(f"PRAGMA table_info({tabela})")}
        if coluna not in existentes:
            con.execute(f"ALTER TABLE {tabela} ADD COLUMN {coluna} {tipo}")
    # Sprint 3: perfis antigos viram o perfil mais restrito; o admin reclassifica pela tela.
    con.execute("UPDATE usuario SET perfil='digitalizacao' WHERE perfil IN ('fotografa','consulta')")
    con.execute("UPDATE referencia SET concluido_por=criado_por, concluido_em=atualizado_em "
                "WHERE status='completa' AND concluido_em IS NULL")
    # 10/12/2026: painéis + foto da piloto = completa (spec, funcionalidade 6), também nas que já existiam.
    con.execute(
        "UPDATE referencia SET status='completa', concluido_por=COALESCE(concluido_por, criado_por), "
        "concluido_em=COALESCE(concluido_em, atualizado_em) WHERE status='em_andamento' AND paineis IS NOT NULL "
        "AND EXISTS (SELECT 1 FROM foto f WHERE f.cod_produto = referencia.cod_produto "
        "AND f.papel IN ('piloto-frente','piloto-costas','piloto-detalhe'))")
    # Sprint 2: cadastros iniciais (só em tabela vazia) e Digitalização das referências que já existiam.
    from app.modules.cadastros.service import semear
    semear(con)
    con.execute(
        "INSERT INTO etapa_referencia (cod_produto, etapa, status, inicio_em, fim_em, registrado_por) "
        "SELECT cod_produto, 'digitalizacao', CASE status WHEN 'completa' THEN 'concluida' ELSE 'em_andamento' END, "
        "criado_em, CASE status WHEN 'completa' THEN COALESCE(concluido_em, atualizado_em) END, criado_por "
        "FROM referencia r WHERE NOT EXISTS (SELECT 1 FROM etapa_referencia e WHERE e.cod_produto = r.cod_produto)")
    # Etapas em sequência estrita: referência sem Recebido AMC ganha o registro na data em que foi criada.
    con.execute(
        "INSERT INTO etapa_referencia (cod_produto, etapa, status, inicio_em, fim_em, registrado_por) "
        "SELECT cod_produto, 'recebido', 'concluida', criado_em, criado_em, criado_por FROM referencia r "
        "WHERE NOT EXISTS (SELECT 1 FROM etapa_referencia e WHERE e.cod_produto = r.cod_produto AND e.etapa = 'recebido')")


def agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class _Resultado:
    """Cursor já lido: as linhas vêm todas dentro da trava, então ninguém fica com um cursor aberto."""
    def __init__(self, cur):
        self._linhas = cur.fetchall()
        self.rowcount, self.lastrowid, self.description = cur.rowcount, cur.lastrowid, cur.description

    def __iter__(self):
        return iter(self._linhas)

    def fetchone(self):
        return self._linhas[0] if self._linhas else None

    def fetchall(self):
        return list(self._linhas)


class ConexaoSegura:
    """Uma conexão SQLite compartilhada pelas threads do FastAPI (rotas síncronas rodam em threadpool).

    Duas rotas usando a mesma conexão ao mesmo tempo dão `sqlite3.InterfaceError` (visto ao abrir o detalhe,
    que pede várias miniaturas juntas). A trava serializa cada comando; o resultado sai já lido.
    Funciona porque não há transação de vários comandos (autocommit, isolation_level=None)."""
    def __init__(self, con: sqlite3.Connection):
        self._con, self._trava = con, threading.RLock()

    def execute(self, sql, parametros=()):
        with self._trava:
            return _Resultado(self._con.execute(sql, parametros))

    def executemany(self, sql, sequencia):
        with self._trava:
            return _Resultado(self._con.executemany(sql, sequencia))

    def executescript(self, script):
        with self._trava:
            return self._con.executescript(script)

    def __getattr__(self, nome):
        return getattr(self._con, nome)


def conectar(caminho: str) -> ConexaoSegura:
    if caminho != ":memory:":
        Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    bruta = sqlite3.connect(caminho, check_same_thread=False, isolation_level=None)
    bruta.row_factory = sqlite3.Row
    con = ConexaoSegura(bruta)
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL") if caminho != ":memory:" else None
    con.executescript(ESQUEMA)
    migrar(con)
    return con
