import hashlib
import io

from PIL import Image, ImageOps

from app.db import agora
from app.modules.referencias import service as referencias

from .papeis import A_CLASSIFICAR, POR_CODIGO, nome_arquivo, obrigatorios, papeis_da_referencia

LADO_MINIATURA = 400
FORMATOS = {"JPEG": ("jpg", "image/jpeg"), "PNG": ("png", "image/png")}


class Recusada(ValueError):
    """Regra de negócio violada. codigo_http diz como a API responde."""

    def __init__(self, mensagem: str, codigo_http: int):
        super().__init__(mensagem)
        self.codigo_http = codigo_http


def _extensao(objeto: str) -> str:
    return objeto.rsplit(".", 1)[-1]


def faltantes(con, cod: str) -> list[str]:
    r = referencias.obter(con, cod)
    contagem = dict(con.execute(
        "SELECT papel, COUNT(*) FROM foto WHERE cod_produto=? GROUP BY papel", (cod,)).fetchall())
    return [p for p in obrigatorios(bool(r["tem_piloto"])) if contagem.get(p, 0) < POR_CODIGO[p].minimo]


def miniatura(img: Image.Image) -> bytes:
    """JPEG de até 400 px no maior lado, sem EXIF (tira GPS)."""
    m = ImageOps.exif_transpose(img).convert("RGB")
    m.thumbnail((LADO_MINIATURA, LADO_MINIATURA))
    saida = io.BytesIO()
    m.save(saida, "JPEG", quality=80)  # sem exif=: nada de metadado
    return saida.getvalue()


def enviar(con, storage, cod: str, papel: str, dados: bytes, usuario_id: int) -> dict:
    r = referencias.obter(con, cod)
    if papel not in POR_CODIGO:
        raise Recusada(f"papel desconhecido: {papel}", 422)
    p = POR_CODIGO[papel]
    if p not in papeis_da_referencia(bool(r["tem_piloto"])) and papel != A_CLASSIFICAR:
        raise Recusada(f"{p.nome}: esta referência não tem peça piloto", 422)
    try:
        img = Image.open(io.BytesIO(dados))
        img.load()
    except Exception:
        raise Recusada("o arquivo não é uma imagem válida", 422)
    if img.format not in FORMATOS:
        raise Recusada(f"formato {img.format} não aceito (use JPEG ou PNG)", 422)
    sha = hashlib.sha256(dados).hexdigest()
    if con.execute("SELECT 1 FROM foto WHERE cod_produto=? AND sha256=?", (cod, sha)).fetchone():
        raise Recusada("esta foto já foi enviada nesta referência", 409)
    qtd, ultima = con.execute(
        "SELECT COUNT(*), COALESCE(MAX(sequencia),0) FROM foto WHERE cod_produto=? AND papel=?",
        (cod, papel)).fetchone()
    if qtd >= p.maximo:
        raise Recusada(f"{p.nome}: máximo de {p.maximo} foto(s); apague uma para refazer", 409)
    seq = ultima + 1
    ext, ctype = FORMATOS[img.format]
    objeto = f"{cod}/{papel}/{seq}_{sha[:12]}.{ext}"
    thumb = f"{cod}/thumbs/{papel}_{seq}_{sha[:12]}.jpg"
    storage.gravar(objeto, dados, ctype)
    storage.gravar(thumb, miniatura(img), "image/jpeg")
    cur = con.execute(
        "INSERT INTO foto (cod_produto, papel, sequencia, objeto, miniatura, tamanho_bytes, largura, altura, "
        "sha256, enviado_por, enviado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (cod, papel, seq, objeto, thumb, len(dados), img.width, img.height, sha, usuario_id, agora()))
    referencias.tocar(con, cod)
    referencias.recalcular_status(con, cod, usuario_id)
    return descrever(con, cur.lastrowid)


def obter(con, foto_id: int):
    f = con.execute("SELECT * FROM foto WHERE id=?", (foto_id,)).fetchone()
    if not f:
        raise referencias.NaoEncontrada(f"foto {foto_id}")
    return f


def descrever(con, foto_id: int) -> dict:
    f = obter(con, foto_id)
    return {
        "id": f["id"], "papel": f["papel"], "sequencia": f["sequencia"],
        "tamanho_bytes": f["tamanho_bytes"], "largura": f["largura"], "altura": f["altura"],
        "enviado_em": f["enviado_em"], "paineis": f["paineis"],
        "papel_sugerido": f["papel_sugerido"], "sugestao_confianca": f["sugestao_confianca"],
        "nome": nome_arquivo(f["cod_produto"], f["papel"], f["sequencia"], _extensao(f["objeto"])),
    }


def listar(con, cod: str) -> list[dict]:
    ids = [r[0] for r in con.execute(
        "SELECT id FROM foto WHERE cod_produto=? ORDER BY papel, sequencia", (cod,))]
    fotos = [descrever(con, i) for i in ids]
    fotos.sort(key=lambda f: (POR_CODIGO[f["papel"]].ordem, f["sequencia"]))
    return fotos


def apagar(con, storage, foto_id: int) -> None:
    """Tira a foto da referência; o original e a miniatura vão para `lixeira/` (spec, item 8)."""
    f = obter(con, foto_id)
    con.execute("DELETE FROM foto WHERE id=?", (foto_id,))
    for k in (f["objeto"], f["miniatura"]):
        try:
            storage.mover(k, f"lixeira/{k}")
        except Exception:  # arquivo já sumido: a foto sai do banco do mesmo jeito
            pass
    if f["papel"] == QUADRO and f["paineis"] is not None:
        _somar_paineis(con, f["cod_produto"], f["enviado_por"])
    referencias.tocar(con, f["cod_produto"])
    referencias.recalcular_status(con, f["cod_produto"])


QUADRO = "quadro-moldes"


def _somar_paineis(con, cod: str, usuario_id: int) -> None:
    """Soma dos painéis das fotos do quadro vira os painéis da referência (spec, item 8)."""
    from app.modules.classificacao import service as classificacao
    total, qtd = con.execute("SELECT COALESCE(SUM(paineis),0), COUNT(paineis) FROM foto WHERE cod_produto=? AND papel=?",
                             (cod, QUADRO)).fetchone()
    classificacao.definir_paineis(con, cod, min(total, 999) if qtd else None, usuario_id)


def definir_paineis(con, foto_id: int, paineis: int | None, usuario_id: int) -> None:
    f = obter(con, foto_id)
    if f["papel"] != QUADRO:
        raise Recusada("painéis só nas fotos do Quadro de moldes", 422)
    if paineis is not None and not (0 < paineis <= 999):
        raise Recusada("painéis: um número de 1 a 999", 422)
    con.execute("UPDATE foto SET paineis=? WHERE id=?", (paineis, foto_id))
    _somar_paineis(con, f["cod_produto"], usuario_id)
    referencias.tocar(con, f["cod_produto"])


def mudar_papel(con, foto_id: int, papel: str, usuario_id: int) -> None:
    """Reclassifica uma foto: vai para o fim do papel novo (spec, item 8)."""
    f = obter(con, foto_id)
    if papel not in POR_CODIGO:
        raise Recusada(f"papel desconhecido: {papel}", 422)
    if papel == f["papel"]:
        return
    cod, p = f["cod_produto"], POR_CODIGO[papel]
    qtd, ultima = con.execute("SELECT COUNT(*), COALESCE(MAX(sequencia),0) FROM foto WHERE cod_produto=? AND papel=?",
                              (cod, papel)).fetchone()
    if qtd >= p.maximo:
        raise Recusada(f"{p.nome} já tem {p.maximo} foto(s); troque o papel da outra antes", 409)
    if p.so_com_piloto:
        con.execute("UPDATE referencia SET tem_piloto=1, piloto_definido=1 WHERE cod_produto=? AND tem_piloto=0", (cod,))
    con.execute("UPDATE foto SET papel=?, sequencia=?, paineis=NULL WHERE id=?", (papel, ultima + 1, foto_id))
    if f["papel"] == QUADRO and f["paineis"] is not None:
        _somar_paineis(con, cod, usuario_id)
    referencias.tocar(con, cod)
    referencias.recalcular_status(con, cod, usuario_id)


def arquivos_para_zip(con, cod: str) -> list[tuple[str, str]]:
    """(nome no zip, chave no storage), na ordem do passo a passo."""
    out = []
    for f in listar(con, cod):
        objeto = obter(con, f["id"])["objeto"]
        out.append((f["nome"], objeto))
    return out
