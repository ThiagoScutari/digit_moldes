"""Carga única do acervo antigo para o banco (spec: seção "Carga do acervo").

Uso (rode com --simular antes):
  python scripts/carregar_acervo.py --planilha docs/acervo/Modelagens_OPEN-ISY.xlsx \
      --acervo docs/acervo/moldes_e_imagens --usuario admin --simular
O banco é o de DB_PATH (padrão data/moldes.db). Só acrescenta: referência existente não muda.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import Config  # noqa: E402
from app.db import conectar  # noqa: E402
from app.modules.acervo import service as acervo  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--planilha", required=True)
    ap.add_argument("--acervo", default="", help="pasta moldes_e_imagens (para achar quem conferiu)")
    ap.add_argument("--usuario", default="admin", help="login que fica como quem registrou")
    ap.add_argument("--db", default=Config().db_path)
    ap.add_argument("--fotos", action="store_true", help="envia também as fotos (usa o MinIO da configuração)")
    ap.add_argument("--simular", action="store_true", help="mostra o que faria, sem gravar")
    a = ap.parse_args(argv)
    con = conectar(a.db)
    u = con.execute("SELECT id FROM usuario WHERE login=?", (a.usuario,)).fetchone()
    if not u:
        print(f"usuário {a.usuario!r} não existe no banco {a.db}")
        return 2
    plano = acervo.planejar(acervo.ler_planilha(a.planilha), acervo.conferentes_por_pasta(a.acervo))
    r = acervo.aplicar(con, plano, u["id"], simular=a.simular)
    print(f"banco: {a.db}{'  (SIMULACAO: nada gravado)' if a.simular else ''}")
    print(f"novas: {len(r['novas'])}  ja existiam (sem mudanca): {len(r['existentes'])}  invalidas: {len(r['invalidos'])}")
    for sit, n in sorted(r["por_situacao"].items()):
        print(f"  {sit}: {n}")
    conf = {}
    for it in plano.itens:
        if it.cod in r["novas"] and it.conferente:
            conf[it.conferente] = conf.get(it.conferente, 0) + 1
    print(f"conferencia com responsavel: {conf}")
    for cod in r["existentes"]:
        print(f"  ja existia: {cod}")
    for texto, motivo in r["invalidos"]:
        print(f"  INVALIDA {texto}: {motivo}")
    if a.fotos:
        if not a.acervo:
            print("--fotos precisa de --acervo")
            return 2
        alvo = acervo.sem_fotos(con, plano) if not a.simular else [it.cod for it in plano.itens]
        storage = None if a.simular else _storage()
        f = acervo.carregar_fotos(con, storage, acervo.fotos_por_referencia(a.acervo, alvo), u["id"], simular=a.simular)
        print(f"fotos: {sum(f['por_papel'].values())} em {f['referencias']} referencias  repetidas ignoradas: "
              f"{f['repetidas']}  com piloto: {f['com_piloto']}  erros: {len(f['erros'])}")
        for papel, n in sorted(f["por_papel"].items()):
            print(f"  {papel}: {n}")
        for caminho, motivo in f["erros"]:
            print(f"  ERRO {caminho}: {motivo}")
    return 0


def _storage():
    c = Config()
    if c.minio_endpoint == "memoria":
        from app.storage import MemoriaStorage
        return MemoriaStorage()
    from app.storage import MinioStorage
    return MinioStorage(c.minio_endpoint, c.minio_access_key, c.minio_secret_key, c.minio_bucket, c.minio_secure)


if __name__ == "__main__":
    raise SystemExit(main())
