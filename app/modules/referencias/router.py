from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from app.modules.cadastros import service as cadastros
from app.modules.classificacao import service as classificacao
from app.modules.etapas import service as etapas
from app.modules.fotos import service as fotos
from app.modules.fotos.papeis import papeis_da_referencia
from app.modules.usuarios.router import exige

from . import service

router = APIRouter(prefix="/api")


class NovaReferencia(BaseModel):
    cod_produto: str
    tem_piloto: bool


class Observacao(BaseModel):
    observacao: str


class Classificacao(BaseModel):
    paineis: int | None = None
    modelagem_complexa: bool = False
    dificuldade: str | None = None  # vazio = automática


class Status(BaseModel):
    status: str


class Paineis(BaseModel):
    paineis: int | None = None


def _con(request: Request):
    return request.app.state.con


def _cod(entrada: str) -> str:
    try:
        return service.normalizar(entrada)
    except service.CodigoInvalido as e:
        raise HTTPException(422, str(e))


def _existe(con, cod: str):
    try:
        return service.obter(con, cod)
    except service.NaoEncontrada:
        raise HTTPException(404, f"referência {cod} não encontrada")


def detalhe(con, cod: str) -> dict:
    r = _existe(con, cod)
    lista = fotos.listar(con, cod)
    tipos, marcas = cadastros.nomes(con)
    usuarios = dict(con.execute("SELECT id, nome FROM usuario"))
    return {
        "cod_produto": r["cod_produto"], "tem_piloto": bool(r["tem_piloto"]), "piloto_definido": bool(r["piloto_definido"]),
        "status": r["status"], "observacao": r["observacao"] or "", "criado_em": r["criado_em"],
        "atualizado_em": r["atualizado_em"],
        "fotos": lista, "faltantes": fotos.faltantes(con, cod),
        "bytes": sum(f["tamanho_bytes"] for f in lista),
        "papeis": [p.codigo for p in papeis_da_referencia(bool(r["tem_piloto"]))],
        **cadastros.descrever_codigo(cod, tipos, marcas),
        "classificacao": classificacao.descrever(r, usuarios),
        **etapas.descrever(con, cod),
    }


@router.get("/referencias/normalizar")
def normalizar(cod: str, request: Request, _=Depends(exige("digitalizar", "referencias"))):
    con = _con(request)
    c = _cod(cod)
    r = con.execute("SELECT piloto_definido FROM referencia WHERE cod_produto=?", (c,)).fetchone()
    tipos, marcas = cadastros.nomes(con)
    return {"cod_produto": c, "existe": bool(r), "piloto_definido": bool(r["piloto_definido"]) if r else False,
            **cadastros.descrever_codigo(c, tipos, marcas)}


@router.get("/referencias")
def listar(request: Request, q: str = "", status: str = "", tipo: str = "", marca: str = "", dificuldade: str = "",
           etapa: str = "", servico: str = "", _=Depends(exige("referencias"))):
    con = _con(request)
    tipos, marcas = cadastros.nomes(con)
    pos = etapas.posicoes(con)
    servicos = etapas.servicos(con)
    out = []
    for r in service.listar(con, q, status):
        d = cadastros.descrever_codigo(r["cod_produto"], tipos, marcas)
        e, est = pos.get(r["cod_produto"], (None, None))
        if (tipo and d["tipo"] != tipo) or (marca and d["marca"] != marca) or (etapa and e != etapa):
            continue
        if dificuldade and (r["dificuldade"] or "sem") != dificuldade:
            continue
        sv = servicos.get(r["cod_produto"])
        if servico and (sv or "sem") != servico:
            continue
        r.update(d, etapa=e, etapa_nome=etapas.POR_CODIGO[e].nome if e else None, etapa_status=est,
                 servico=sv, servico_nome=etapas.SERVICO_NOMES.get(sv),
                 dificuldade_nome=classificacao.NOMES.get(r["dificuldade"]))
        out.append(r)
    return out


@router.post("/referencias")
def criar(dados: NovaReferencia, request: Request, u=Depends(exige("digitalizar"))):
    con = _con(request)
    try:
        r, nova = service.criar_ou_obter(con, dados.cod_produto, dados.tem_piloto, u)
    except service.CodigoInvalido as e:
        raise HTTPException(422, str(e))
    return {"nova": nova, **detalhe(con, r["cod_produto"])}


@router.get("/referencias/{cod}")
def ver(cod: str, request: Request, _=Depends(exige("digitalizar", "referencias"))):
    return detalhe(_con(request), _cod(cod))


@router.post("/referencias/{cod}/concluir")
def concluir(cod: str, request: Request, u=Depends(exige("digitalizar"))):
    con = _con(request)
    c = _cod(cod)
    _existe(con, c)
    falta = service.concluir(con, c, u)
    if falta:
        raise HTTPException(409, {"mensagem": "faltam fotos obrigatórias", "faltantes": falta})
    return detalhe(con, c)


@router.put("/referencias/{cod}/observacao")
def observar(cod: str, dados: Observacao, request: Request, _=Depends(exige("referencias"))):
    con = _con(request)
    c = _cod(cod)
    _existe(con, c)
    service.definir_observacao(con, c, dados.observacao.strip())
    return detalhe(con, c)


@router.put("/referencias/{cod}/classificacao")
def classificar(cod: str, dados: Classificacao, request: Request, u=Depends(exige("referencias"))):
    con = _con(request)
    c = _cod(cod)
    _existe(con, c)
    try:
        classificacao.classificar(con, c, dados.paineis, dados.modelagem_complexa, dados.dificuldade or None, u["id"])
    except classificacao.Recusada as e:
        raise HTTPException(422, str(e))
    return detalhe(con, c)


@router.put("/referencias/{cod}/status")
def mudar_status(cod: str, dados: Status, request: Request, u=Depends(exige("referencias"))):
    con = _con(request)
    c = _cod(cod)
    _existe(con, c)
    try:
        service.definir_status(con, c, dados.status, u["id"])
    except ValueError as e:
        raise HTTPException(422, str(e))
    return detalhe(con, c)


@router.put("/referencias/{cod}/paineis")
def paineis(cod: str, dados: Paineis, request: Request, u=Depends(exige("digitalizar"))):
    con = _con(request)
    c = _cod(cod)
    _existe(con, c)
    try:
        classificacao.definir_paineis(con, c, dados.paineis, u["id"])
    except classificacao.Recusada as e:
        raise HTTPException(422, str(e))
    return detalhe(con, c)


@router.delete("/referencias/{cod}")
def excluir(cod: str, request: Request, _=Depends(exige("excluir_referencias"))):
    con = _con(request)
    c = _cod(cod)
    _existe(con, c)
    falhas = service.excluir(con, request.app.state.storage, c)
    return {"ok": True, "cod_produto": c, "arquivos_nao_movidos": falhas}


@router.get("/meu-trabalho")
def meu_trabalho(request: Request, de: str = "", ate: str = "", situacao: str = "todas", q: str = "",
                 u=Depends(exige("meu_trabalho"))):
    try:
        return service.trabalho_de(_con(request), u["id"], de, ate, situacao, q)
    except ValueError as e:
        raise HTTPException(422, str(e))
