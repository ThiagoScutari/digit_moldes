#!/usr/bin/env python
"""Mede o acerto da sugestão por IA (ADR-009) nas fotos que JÁ têm papel. Não grava nada.

Na VPS (precisa de ANTHROPIC_API_KEY e do MinIO da configuração):
    docker compose run --rm moldes-app python scripts/testar_sugestao.py --por-papel 30
Gasta tokens: cerca de US$ 0,0001 por foto com o Haiku 5.5.
"""
import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PRECO_ENTRADA, PRECO_SAIDA = 0.10, 0.50  # US$ por milhão de tokens, Claude Haiku 5.5 (10/12/2026)


def main(argv=None) -> int:
    from app.config import Config
    from app.db import conectar
    from app.modules.fotos.papeis import A_CLASSIFICAR, PAPEIS
    from app.modules.sugestao import service
    from app.storage import MinioStorage

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--por-papel", type=int, default=30, help="quantas fotos de cada papel (as mais recentes)")
    ap.add_argument("--db", default=None)
    a = ap.parse_args(argv)
    cfg = Config()
    if not cfg.anthropic_api_key:
        print("ANTHROPIC_API_KEY vazia: nada a testar.")
        return 1
    import anthropic
    cliente = anthropic.Anthropic(api_key=cfg.anthropic_api_key)
    con = conectar(a.db or cfg.db_path)
    storage = MinioStorage(cfg.minio_endpoint, cfg.minio_access_key, cfg.minio_secret_key, cfg.minio_bucket, cfg.minio_secure)

    certo, total, conf = Counter(), Counter(), defaultdict(Counter)
    por_confianca = defaultdict(lambda: [0, 0])
    tokens = [0, 0]
    for p in PAPEIS:
        if p.codigo == A_CLASSIFICAR:
            continue
        ids = [r[0] for r in con.execute("SELECT id FROM foto WHERE papel=? ORDER BY id DESC LIMIT ?", (p.codigo, a.por_papel))]
        for i in ids:
            try:
                r = service.sugerir(con, storage, cliente, i, gravar=False)
            except Exception as e:  # segue com as outras
                print(f"  foto {i}: erro {e}")
                continue
            tokens[0] += r["uso"]["entrada"]; tokens[1] += r["uso"]["saida"]
            ok = r["papel_sugerido"] == p.codigo
            total[p.codigo] += 1; certo[p.codigo] += ok
            conf[p.codigo][r["papel_sugerido"]] += 1
            por_confianca[r["sugestao_confianca"]][0] += ok; por_confianca[r["sugestao_confianca"]][1] += 1
            print(f"  {i:>6} {p.codigo:15} -> {r['papel_sugerido']:15} {r['sugestao_confianca']:5} {'ok' if ok else 'ERRO'}", flush=True)

    print("\nAcerto por papel:")
    for c in total:
        print(f"  {c:15} {certo[c]:>3}/{total[c]:<3} ({100 * certo[c] / total[c]:.0f}%)  sugeriu: {dict(conf[c])}")
    n = sum(total.values())
    if n:
        print(f"\nGeral: {sum(certo.values())}/{n} ({100 * sum(certo.values()) / n:.0f}%)")
    for k in ("alta", "media", "baixa"):
        ok, t = por_confianca[k]
        if t:
            print(f"  confiança {k:5}: {ok}/{t} ({100 * ok / t:.0f}%)")
    custo = tokens[0] / 1e6 * PRECO_ENTRADA + tokens[1] / 1e6 * PRECO_SAIDA
    print(f"\nTokens: {tokens[0]} de entrada, {tokens[1]} de saída. Custo estimado: US$ {custo:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
