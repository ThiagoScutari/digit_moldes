"""Tipos de peça, marcas, pessoas e limites. Valores iniciais = tabelas da spec (o auditor confere)."""
import re
import unicodedata

TIPOS_INICIAIS = (
    ("2", "Calça"), ("4", "Bermuda"), ("6", "Shorts"), ("8", "Saia"), ("30", "Camisa"), ("32", "Jaqueta"),
    ("34", "Camiseta"), ("36", "Blusa"), ("38", "Regata"), ("42", "Body"), ("44", "Vestido"), ("48", "Casaco"),
    ("50", "Colete"), ("54", "Macacão"), ("132", "Chemisier"), ("344", "Vestido Longo"),
)
MARCAS_INICIAIS = (("22", "Open"), ("24", "Isy"))
PESSOAS_INICIAIS = (("Fran", "interno"), ("Laura", "interno"), ("Thiago", "interno"), ("Debora", "interno"),
                    ("Mana", "externo"), ("João", "externo"), ("Alberto", "externo"))
LIMITES_INICIAIS = (("limite_basico", "5"), ("limite_medio", "7"))
TIPOS_PESSOA = ("interno", "externo")


class Recusado(ValueError):
    def __init__(self, mensagem: str, codigo_http: int = 422):
        super().__init__(mensagem)
        self.codigo_http = codigo_http


def semear(con) -> None:
    """Preenche só tabela vazia: o que o administrador editou nunca é sobrescrito."""
    for tabela, linhas, sql in (
        ("tipo_peca", TIPOS_INICIAIS, "INSERT INTO tipo_peca (codigo, nome) VALUES (?,?)"),
        ("marca", MARCAS_INICIAIS, "INSERT INTO marca (codigo, nome) VALUES (?,?)"),
        ("pessoa", PESSOAS_INICIAIS, "INSERT INTO pessoa (nome, tipo, ativo) VALUES (?,?,1)"),
        ("config", LIMITES_INICIAIS, "INSERT INTO config (chave, valor) VALUES (?,?)"),
    ):
        if not con.execute(f"SELECT 1 FROM {tabela} LIMIT 1").fetchone():
            con.executemany(sql, linhas)


# --- tipo e marca a partir do codProduto (spec: Chave: codProduto) ----------
def partes(cod: str) -> tuple[str | None, str | None]:
    """22202409 -> ('2', '22'). Fora de 8 a 10 dígitos (referência antiga): (None, None)."""
    if not cod or not cod.isdigit() or not 8 <= len(cod) <= 10:
        return None, None
    return cod[:-7], cod[-7:-5]


def nomes(con) -> tuple[dict, dict]:
    return (dict(con.execute("SELECT codigo, nome FROM tipo_peca")),
            dict(con.execute("SELECT codigo, nome FROM marca")))


def descrever_codigo(cod: str, tipos: dict, marcas: dict) -> dict:
    t, m = partes(cod)
    return {"tipo": t, "tipo_nome": (tipos.get(t) or f"Tipo {t} (sem nome)") if t else None,
            "marca": m, "marca_nome": (marcas.get(m) or f"Marca {m} (sem nome)") if m else None}


# --- cadastros --------------------------------------------------------------
def catalogo(con) -> dict:
    return {
        "tipos": [dict(r) for r in con.execute("SELECT codigo, nome FROM tipo_peca ORDER BY CAST(codigo AS INTEGER)")],
        "marcas": [dict(r) for r in con.execute("SELECT codigo, nome FROM marca ORDER BY codigo")],
        "pessoas": [dict(id=r["id"], nome=r["nome"], tipo=r["tipo"], ativo=bool(r["ativo"]))
                    for r in con.execute("SELECT * FROM pessoa ORDER BY ativo DESC, tipo, nome")],
        "limites": limites(con),
    }


def limites(con) -> dict:
    d = dict(con.execute("SELECT chave, valor FROM config"))
    return {"basico": int(d.get("limite_basico", 5)), "medio": int(d.get("limite_medio", 7))}


def salvar_codigo(con, tabela: str, codigo: str, nome: str) -> None:
    padrao = r"[1-9]\d{0,2}" if tabela == "tipo_peca" else r"\d{2}"
    codigo, nome = (codigo or "").strip(), (nome or "").strip()
    if not re.fullmatch(padrao, codigo):
        raise Recusado("código de tipo: 1 a 3 dígitos, sem zero à esquerda" if tabela == "tipo_peca"
                       else "código de marca: 2 dígitos")
    if not nome:
        raise Recusado("informe o nome")
    con.execute(f"INSERT INTO {tabela} (codigo, nome) VALUES (?,?) ON CONFLICT(codigo) DO UPDATE SET nome=excluded.nome",
                (codigo, nome))


def apagar_codigo(con, tabela: str, codigo: str) -> None:
    if not con.execute(f"DELETE FROM {tabela} WHERE codigo=?", (codigo,)).rowcount:
        raise Recusado("código não encontrado", 404)


def salvar_pessoa(con, pessoa_id: int | None, nome: str, tipo: str, ativo: bool = True) -> int:
    nome = (nome or "").strip()
    if not nome:
        raise Recusado("informe o nome")
    if tipo not in TIPOS_PESSOA:
        raise Recusado("tipo: interno ou externo")
    if pessoa_id is None:
        return con.execute("INSERT INTO pessoa (nome, tipo, ativo) VALUES (?,?,?)", (nome, tipo, int(ativo))).lastrowid
    if not con.execute("UPDATE pessoa SET nome=?, tipo=?, ativo=? WHERE id=?", (nome, tipo, int(ativo), pessoa_id)).rowcount:
        raise Recusado("pessoa não encontrada", 404)
    return pessoa_id


def salvar_limites(con, basico: int, medio: int) -> None:
    if not (1 <= basico < medio <= 999):
        raise Recusado("o limite do Básico precisa ser menor que o do Médio")
    con.executemany("INSERT INTO config (chave, valor) VALUES (?,?) ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor",
                    (("limite_basico", str(basico)), ("limite_medio", str(medio))))


def pessoa(con, pessoa_id: int):
    return con.execute("SELECT * FROM pessoa WHERE id=?", (pessoa_id,)).fetchone()


def _sem_acento(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t or "") if unicodedata.category(c) != "Mn").lower().strip()


def pessoa_do_usuario(con, nome_usuario: str) -> int | None:
    """Pessoa interna ativa com o mesmo primeiro nome do usuário, sem acento (spec: Digitalização automática)."""
    primeiro = _sem_acento((nome_usuario or "").split(" ")[0])
    for r in con.execute("SELECT id, nome FROM pessoa WHERE tipo='interno' AND ativo=1 ORDER BY id"):
        if _sem_acento(r["nome"].split(" ")[0]) == primeiro:
            return r["id"]
    return None
