"""Relatórios prontos (spec: seção Relatórios). Cada um devolve colunas e linhas; o export só formata."""
import io
from collections import namedtuple
from datetime import date, datetime, timedelta, timezone

from app.modules.cadastros import service as cadastros
from app.modules.classificacao import service as classificacao
from app.modules.etapas import service as etapas
from app.modules.referencias.service import BRASILIA, _utc

Relatorio = namedtuple("Relatorio", "codigo nome descricao usa_periodo parametro")

RELATORIOS = (
    Relatorio("por-etapa", "Quantidade por etapa", "Referências em cada etapa agora", False, None),
    Relatorio("por-responsavel", "Quantidade por responsável", "Em andamento agora e concluídas no período, por pessoa", True, None),
    Relatorio("lista-etapa", "Referências por etapa", "Referências numa etapa, com responsável e dias na etapa", False, "etapa"),
    Relatorio("lista-responsavel", "Referências por responsável", "O que está em andamento com cada pessoa", False, "pessoa"),
    Relatorio("faturadas", "Faturadas por data", "Faturadas no período, com data, hora e NF", True, None),
    Relatorio("a-faturar", "A faturar", "Entregues e ainda não faturadas", False, None),
    Relatorio("entregues", "Entregues por data", "Entregues na AMC no período", True, None),
    Relatorio("recebidas", "Recebidas por data", "Recebidas da AMC no período", True, None),
    Relatorio("tempo-etapa", "Tempo por etapa", "Tempo médio de cada etapa por responsável, nas concluídas no período", True, None),
    Relatorio("ciclo-amc", "Do recebimento à entrega", "Dias do Recebido AMC até a Entrega AMC, nas entregues no período", True, None),
    Relatorio("geral", "Relatório Geral", "Todas as referências, com etapa, classificação, fotos e faturamento", False, None),
)
POR_CODIGO = {r.codigo: r for r in RELATORIOS}


class Recusado(ValueError):
    pass


def _dia(texto: str, padrao: date) -> date:
    if not texto:
        return padrao
    try:
        return date.fromisoformat(texto)
    except ValueError:
        raise Recusado(f"data inválida: {texto!r} (use AAAA-MM-DD)")


def _local(iso: str | None) -> str:
    if not iso:
        return ""
    return datetime.fromisoformat(iso).astimezone(BRASILIA).strftime("%d/%m/%Y %H:%M")


def _dias(iso: str | None) -> int | None:
    if not iso:
        return None
    return (datetime.now(timezone.utc) - datetime.fromisoformat(iso)).days


def gerar(con, codigo: str, de: str = "", ate: str = "", marca: str = "", tipo: str = "", etapa: str = "",
          pessoa_id: int | None = None) -> dict:
    if codigo not in POR_CODIGO:
        raise Recusado(f"relatório desconhecido: {codigo}")
    rel = POR_CODIGO[codigo]
    hoje = datetime.now(BRASILIA).date()
    d0, d1 = _dia(de, hoje.replace(day=1)), _dia(ate, hoje)
    if d1 < d0:
        raise Recusado("a data final é anterior à inicial")
    if etapa and etapa not in etapas.POR_CODIGO:
        raise Recusado(f"etapa desconhecida: {etapa}")
    ini, fim = _utc(d0), _utc(d1 + timedelta(days=1))
    tipos, marcas = cadastros.nomes(con)
    pessoas = {r["id"]: r for r in con.execute("SELECT * FROM pessoa")}
    refs = {r["cod_produto"]: r for r in con.execute(
        "SELECT r.cod_produto, r.dificuldade, r.paineis, r.status, r.atualizado_em, COUNT(f.id) AS fotos, "
        "COALESCE(SUM(f.tamanho_bytes),0) AS bytes FROM referencia r LEFT JOIN foto f ON f.cod_produto = r.cod_produto "
        "GROUP BY r.cod_produto")}

    def passa(cod):
        t, m = cadastros.partes(cod)
        return (not marca or m == marca) and (not tipo or t == tipo)

    def ident(cod):
        d = cadastros.descrever_codigo(cod, tipos, marcas)
        return [cod, d["tipo_nome"] or "", d["marca_nome"] or ""]

    linhas_etapa: dict = {}
    for r in con.execute("SELECT * FROM etapa_referencia"):
        if r["cod_produto"] in refs and passa(r["cod_produto"]):
            linhas_etapa.setdefault(r["cod_produto"], {})[r["etapa"]] = r
    pos = {cod: etapas.posicao({k: v["status"] for k, v in ls.items()}) for cod, ls in linhas_etapa.items()}

    def no_periodo(iso):
        return bool(iso) and ini <= iso < fim

    colunas, linhas = [], []
    if codigo == "por-etapa":
        colunas = ["Etapa", "Em andamento", "Concluída, aguardando a próxima", "Total"]
        for e in etapas.ETAPAS:
            st = [linhas_etapa[c][e.codigo]["status"] for c, p in pos.items() if p == e.codigo]
            linhas.append([e.nome, st.count("em_andamento"), st.count("concluida"), len(st)])
        linhas.append(["Total", sum(x[1] for x in linhas), sum(x[2] for x in linhas), sum(x[3] for x in linhas)])
    elif codigo == "por-responsavel":
        colunas = ["Responsável", "Interno ou externo", "Em andamento agora", "Concluídas no período"]
        cont: dict = {}
        for ls in linhas_etapa.values():
            for r in ls.values():
                if not r["pessoa_id"]:
                    continue
                c = cont.setdefault(r["pessoa_id"], [0, 0])
                if r["status"] == "em_andamento":
                    c[0] += 1
                elif r["status"] == "concluida" and no_periodo(r["fim_em"]):
                    c[1] += 1
        for pid, (a, b) in sorted(cont.items(), key=lambda x: pessoas[x[0]]["nome"]):
            if pessoa_id and pid != pessoa_id:
                continue
            linhas.append([pessoas[pid]["nome"], pessoas[pid]["tipo"], a, b])
    elif codigo == "lista-etapa":
        alvo = etapa or "digitalizacao"
        colunas = ["codProduto", "Tipo", "Marca", "Dificuldade", "Situação", "Responsável", "Desde", "Dias"]
        for cod, p in sorted(pos.items()):
            if p != alvo:
                continue
            r = linhas_etapa[cod][p]
            desde = r["inicio_em"] if r["status"] == "em_andamento" else r["fim_em"]
            linhas.append(ident(cod) + [classificacao.NOMES.get(refs[cod]["dificuldade"], ""),
                                        "Em andamento" if r["status"] == "em_andamento" else "Concluída",
                                        pessoas[r["pessoa_id"]]["nome"] if r["pessoa_id"] in pessoas else "",
                                        _local(desde), _dias(desde)])
        linhas.sort(key=lambda x: -(x[7] or 0))
    elif codigo == "lista-responsavel":
        colunas = ["Responsável", "codProduto", "Tipo", "Marca", "Etapa", "Desde", "Dias"]
        for cod, ls in linhas_etapa.items():
            for r in ls.values():
                if r["status"] != "em_andamento" or not r["pessoa_id"] or (pessoa_id and r["pessoa_id"] != pessoa_id):
                    continue
                linhas.append([pessoas[r["pessoa_id"]]["nome"]] + ident(cod) +
                              [etapas.POR_CODIGO[r["etapa"]].nome, _local(r["inicio_em"]), _dias(r["inicio_em"])])
        linhas.sort(key=lambda x: (x[0], -(x[6] or 0)))
    elif codigo in ("faturadas", "entregues", "recebidas"):
        alvo = {"faturadas": "faturado", "entregues": "entregue", "recebidas": "recebido"}[codigo]
        colunas = ["codProduto", "Tipo", "Marca", f"{etapas.POR_CODIGO[alvo].nome} em"] + (["NF"] if alvo == "faturado" else [])
        achados = [(cod, ls[alvo]) for cod, ls in linhas_etapa.items()
                   if alvo in ls and ls[alvo]["status"] == "concluida" and no_periodo(ls[alvo]["fim_em"])]
        for cod, r in sorted(achados, key=lambda x: x[1]["fim_em"] or ""):
            linhas.append(ident(cod) + [_local(r["fim_em"])] + ([r["nf"] or ""] if alvo == "faturado" else []))
    elif codigo == "a-faturar":
        colunas = ["codProduto", "Tipo", "Marca", "Entregue AMC em", "Dias desde a entrega"]
        achados = [(cod, ls["entregue"]) for cod, ls in linhas_etapa.items()
                   if "entregue" in ls and ls["entregue"]["status"] == "concluida"
                   and not ("faturado" in ls and ls["faturado"]["status"] == "concluida")]
        for cod, r in sorted(achados, key=lambda x: x[1]["fim_em"] or ""):
            linhas.append(ident(cod) + [_local(r["fim_em"]), _dias(r["fim_em"])])
    elif codigo == "tempo-etapa":
        colunas = ["Etapa", "Responsável", "Interno ou externo", "Quantidade", "Média (dias)"]
        grupos: dict = {}
        for ls in linhas_etapa.values():
            for r in ls.values():
                if (r["status"] != "concluida" or not r["inicio_em"] or not no_periodo(r["fim_em"])
                        or etapas.POR_CODIGO[r["etapa"]].responsavel == "registro"):
                    continue
                if pessoa_id and r["pessoa_id"] != pessoa_id:
                    continue
                dur = etapas.dias_entre(r["inicio_em"], r["fim_em"])
                grupos.setdefault((etapas.INDICE[r["etapa"]], r["pessoa_id"]), []).append(dur)
        for (i, pid), durs in sorted(grupos.items(), key=lambda x: x[0][0]):
            p = pessoas.get(pid)
            linhas.append([etapas.ETAPAS[i].nome, p["nome"] if p else "(sem responsável)", p["tipo"] if p else "",
                           len(durs), round(sum(durs) / len(durs), 1)])

    elif codigo == "ciclo-amc":
        colunas = ["codProduto", "Tipo", "Marca", "Recebido AMC em", "Entregue AMC em", "Dias"]
        achados = [(cod, ls["recebido"], ls["entregue"]) for cod, ls in linhas_etapa.items()
                   if "entregue" in ls and ls["entregue"]["status"] == "concluida" and no_periodo(ls["entregue"]["fim_em"])
                   and "recebido" in ls and ls["recebido"]["status"] == "concluida"]
        for cod, rec, ent in sorted(achados, key=lambda x: x[2]["fim_em"] or ""):
            linhas.append(ident(cod) + [_local(rec["fim_em"]), _local(ent["fim_em"]), etapas.dias_entre(rec["fim_em"], ent["fim_em"])])
        if linhas:
            com_dias = [l[5] for l in linhas if l[5] is not None]
            if com_dias:
                linhas.append(["Média", "", "", "", "", round(sum(com_dias) / len(com_dias), 1)])

    elif codigo == "geral":
        colunas = ["codProduto", "Tipo", "Marca", "Etapa", "Serviço", "Classificação", "Painéis", "Fotos", "Qtd. fotos",
                   "Tamanho (MB)", "Atualizado", "Faturado em", "NF"]
        for cod, ref in sorted(refs.items(), key=lambda x: x[1]["atualizado_em"] or "", reverse=True):
            if not passa(cod):
                continue
            p = pos.get(cod)
            fat = linhas_etapa.get(cod, {}).get("faturado")
            fat = fat if fat is not None and fat["status"] == "concluida" else None
            linhas.append(ident(cod) + [
                etapas.POR_CODIGO[p].nome if p else "",
                etapas.SERVICO_NOMES.get(etapas.servico({k: v["status"] for k, v in linhas_etapa.get(cod, {}).items()}), ""),
                classificacao.NOMES.get(ref["dificuldade"], ""), ref["paineis"],
                "Completa" if ref["status"] == "completa" else "Em andamento", ref["fotos"],
                round(ref["bytes"] / 1e6, 1) if ref["fotos"] else None, _local(ref["atualizado_em"]),
                (_local(fat["fim_em"]) or "sem data") if fat else "", (fat["nf"] or "") if fat else ""])

    filtros = []
    if rel.usa_periodo:
        filtros.append(f"Período: {d0.strftime('%d/%m/%Y')} a {d1.strftime('%d/%m/%Y')}")
    if marca:
        filtros.append(f"Marca: {marcas.get(marca, marca)}")
    if tipo:
        filtros.append(f"Tipo: {tipos.get(tipo, tipo)}")
    if rel.parametro == "etapa":
        filtros.append(f"Etapa: {etapas.POR_CODIGO[etapa or 'digitalizacao'].nome}")
    if pessoa_id and pessoa_id in pessoas:
        filtros.append(f"Responsável: {pessoas[pessoa_id]['nome']}")
    return {"codigo": codigo, "nome": rel.nome, "descricao": rel.descricao, "de": d0.isoformat(), "ate": d1.isoformat(),
            "filtros": filtros, "gerado_em": datetime.now(BRASILIA).strftime("%d/%m/%Y %H:%M"),
            "colunas": colunas, "linhas": linhas,
            "total": len(linhas) - (1 if codigo == "por-etapa" or (codigo == "ciclo-amc" and linhas) else 0)}


# --- Exportação -------------------------------------------------------------
def para_xlsx(r: dict) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    ws = wb.active
    ws.title = r["nome"][:31]
    ws.append([r["nome"]])
    ws["A1"].font = Font(bold=True, size=14)
    for f in r["filtros"]:
        ws.append([f])
    ws.append([f"Gerado em {r['gerado_em']} (horário de Brasília)"])
    ws.append([])
    ws.append(r["colunas"])
    cab = ws.max_row
    for c in ws[cab]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="EAEEFB")
    for linha in r["linhas"]:
        ws.append(["" if v is None else v for v in linha])
    ws.freeze_panes = ws.cell(row=cab + 1, column=1)
    for i, nome in enumerate(r["colunas"], 1):
        largura = max([len(str(nome))] + [len(str(l[i - 1])) for l in r["linhas"] if i - 1 < len(l)])
        ws.column_dimensions[get_column_letter(i)].width = min(max(10, largura + 2), 50)
    saida = io.BytesIO()
    wb.save(saida)
    return saida.getvalue()


def _latin1(v) -> str:
    return ("" if v is None else str(v)).replace("—", "-").replace("–", "-").encode("latin-1", "replace").decode("latin-1")


def para_pdf(r: dict) -> bytes:
    from fpdf import FPDF
    pdf = FPDF(orientation="L", format="A4")
    pdf.set_auto_page_break(True, margin=12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, _latin1(r["nome"]), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for f in r["filtros"]:
        pdf.cell(0, 6, _latin1(f), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, _latin1(f"Gerado em {r['gerado_em']} (horário de Brasília) · {r['total']} registro(s)"),
             new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 9)
    if r["linhas"]:
        from fpdf.fonts import FontFace
        cab_estilo = FontFace(emphasis="BOLD", fill_color=(234, 238, 251))
        with pdf.table(headings_style=cab_estilo, line_height=5) as tabela:
            cab = tabela.row()
            for c in r["colunas"]:
                cab.cell(_latin1(c))
            for linha in r["linhas"]:
                lr = tabela.row()
                for v in linha:
                    lr.cell(_latin1(v))
    else:
        pdf.cell(0, 8, "Nenhum registro.", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
