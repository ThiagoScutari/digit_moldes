"""Conexão compartilhada entre as threads das rotas (achado no teste ponta a ponta da Sprint 2)."""
from concurrent.futures import ThreadPoolExecutor

from app.db import conectar


def test_muitas_threads_na_mesma_conexao(tmp_path):
    con = conectar(str(tmp_path / "t.db"))
    con.executemany("INSERT INTO tipo_peca (codigo, nome) VALUES (?, ?) ON CONFLICT DO NOTHING",
                    [(str(900 + i), f"T{i}") for i in range(50)])

    def ler(_):
        return len(list(con.execute("SELECT * FROM tipo_peca"))), con.execute("SELECT count(*) FROM marca").fetchone()[0]

    with ThreadPoolExecutor(16) as ex:
        resultados = list(ex.map(ler, range(400)))
    assert set(resultados) == {(66, 2)}
