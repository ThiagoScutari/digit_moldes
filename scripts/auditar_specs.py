#!/usr/bin/env python
"""Confronta o que a especificação afirma com o que o código faz.

Roda no HOST, só com a biblioteca padrão (antes de a imagem existir):
    python scripts/auditar_specs.py
Sai com 1 em qualquer divergência; o hook de pre-commit e o CI dependem disso.
"""
import ast
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def ler(rel: str) -> str:
    return (RAIZ / rel).read_text(encoding="utf-8")


falhas: list[str] = []


def checar(rotulo: str, condicao: bool, detalhe: str = "") -> None:
    print(f"  [{'OK   ' if condicao else 'FALHA'}] {rotulo}" + (f" -> {detalhe}" if detalhe and not condicao else ""))
    if not condicao:
        falhas.append(rotulo)


spec = ler("docs/01_object/spec.md")
contrato = ler("docs/04_tests/contract.md")
modelo = ler("docs/05_data/modelo.md")
arquitetura = ler("docs/03_where/arquitetura.md")
papeis_py = ler("app/modules/fotos/papeis.py")
db_py = ler("app/db.py")
config_py = ler("app/config.py")
compose = ler("docker-compose.yml")
env_exemplo = ler(".env.example")
registro = ler("docs/rules/PORT-REGISTRY.md")
permissoes_py = ler("app/modules/usuarios/permissoes.py")

# ---------------------------------------------------------------------------
print("=== 1. Papéis de foto: tabela da spec x app/modules/fotos/papeis.py ===")
linha_spec = re.compile(r"^\| (\d{2}) \| `([a-z-]+)` \| ([^|]+?) \| (\d+) \| (\d+) \| (sim|não) \|$", re.M)
na_spec = [(int(o), c, n.strip(), int(mi), int(ma), s == "sim") for o, c, n, mi, ma, s in linha_spec.findall(spec)]
linha_py = re.compile(r'Papel\((\d+), "([a-z-]+)", "([^"]+)", (\d+), (\d+), (True|False),')
no_codigo = [(int(o), c, n, int(mi), int(ma), s == "True") for o, c, n, mi, ma, s in linha_py.findall(papeis_py)]
checar("spec lista papéis", len(na_spec) > 0, "tabela não encontrada na spec")
checar("código lista papéis", len(no_codigo) > 0, "PAPEIS não encontrado em papeis.py")
checar("papéis iguais (ordem, código, nome, mínimo, máximo, piloto)", na_spec == no_codigo,
       f"spec={na_spec} codigo={no_codigo}")

# ---------------------------------------------------------------------------
print("\n=== 2. Contrato x spec: números derivados da tabela de papéis ===")
com_piloto = [p for p in na_spec if p[3] >= 1]
sem_piloto = [p for p in com_piloto if not p[5]]
checar(f"contrato diz {len(na_spec)} papéis", f"São {len(na_spec)} papéis" in contrato)
checar(f"contrato diz {len(com_piloto)} obrigatórios com piloto", f"({len(com_piloto)})." in contrato)
checar(f"contrato diz {len(sem_piloto)} obrigatórios sem piloto", f"({len(sem_piloto)})." in contrato)
ordem_contrato = re.search(r"na ordem: ([a-z,\s-]+)\.", contrato)
checar("ordem dos papéis no contrato", bool(ordem_contrato) and
       [c.strip() for c in ordem_contrato.group(1).split(",")] == [p[1] for p in na_spec])

# ---------------------------------------------------------------------------
print("\n=== 3. Colunas: app/db.py x docs/05_data/modelo.md ===")
for tabela, corpo in re.findall(r"CREATE TABLE IF NOT EXISTS (\w+) \((.*?)\n\);", db_py, re.S):
    cols_codigo = {parte.split()[0] for ln in corpo.strip().splitlines()
                   if ln.strip() and not ln.strip().startswith("UNIQUE")
                   for parte in ln.split(",") if parte.strip()}
    secao = re.search(rf"### {tabela}\n(.*?)(?=\n### |\n## |\Z)", modelo, re.S)
    cols_doc = set(re.findall(r"^\| (\w+) \|", secao.group(1), re.M)) - {"Coluna"} if secao else set()
    checar(f"tabela {tabela}: colunas iguais", cols_codigo == cols_doc,
           f"só no código={sorted(cols_codigo - cols_doc)} só no doc={sorted(cols_doc - cols_codigo)}")

# ---------------------------------------------------------------------------
print("\n=== 4. Portas: arquitetura x docker-compose.yml x PORT-REGISTRY ===")
portas = re.findall(r"^\| (App FastAPI|MinIO API|MinIO console) \| (\d{4}) \| (\d{4}) \|$", arquitetura, re.M)
checar("arquitetura lista 3 portas", len(portas) == 3, str(portas))
for nome, host, cont in portas:
    checar(f"{nome} {host}:{cont} no compose", f'"127.0.0.1:{host}:{cont}"' in compose)
    checar(f"{nome} {host} reservada no PORT-REGISTRY", re.search(rf"\| {re.escape(nome)} \| \*\*{host}\*\* \|", registro) is not None)

# ---------------------------------------------------------------------------
print("\n=== 5. Variáveis de ambiente: config.py x .env.example x arquitetura x compose ===")
no_config = set(re.findall(r'os\.environ\.get\("([A-Z_]+)"', config_py))
no_exemplo = set(re.findall(r"^([A-Z_]+)=", env_exemplo, re.M))
na_arquitetura = set(re.findall(r"^\| `([A-Z_]+)` \|", arquitetura, re.M))
bloco_app = re.search(r"^  moldes-app:\n(.*?)(?=^  \S)", compose, re.M | re.S)
no_compose = set(re.findall(r"^\s+([A-Z_]+): \$\{", bloco_app.group(1), re.M)) if bloco_app else set()
checar("config.py == .env.example", no_config == no_exemplo, f"{sorted(no_config ^ no_exemplo)}")
checar("config.py == arquitetura.md", no_config == na_arquitetura, f"{sorted(no_config ^ na_arquitetura)}")
checar("config.py == environment do compose", no_config == no_compose, f"{sorted(no_config ^ no_compose)}")
for var, padrao in re.findall(r'os\.environ\.get\("([A-Z_]+)"\) or "([^"]*)"', config_py):
    checar(f"padrão de {var} documentado ({padrao})", f"| `{var}` | `{padrao}` |" in arquitetura)

# ---------------------------------------------------------------------------
print("\n=== 6. Permissões: tabela da spec x app/modules/usuarios/permissoes.py ===")
valores = {}
for no in ast.parse(permissoes_py).body:
    if isinstance(no, ast.Assign) and isinstance(no.targets[0], ast.Name):
        try:
            valores[no.targets[0].id] = ast.literal_eval(no.value)
        except ValueError:
            pass
cab = re.search(r"^\| Área \| (.+) \|$", spec, re.M)
perfis_spec = re.findall(r"`(\w+)`", cab.group(1)) if cab else []
linhas = re.findall(r"^\| `(\w+)` \| ((?:(?:sim|não) \| )*(?:sim|não)) \|$", spec, re.M)
areas_spec = [a for a, _ in linhas]
matriz_spec = {p: tuple(a for a, cels in linhas if cels.split(" | ")[i] == "sim") for i, p in enumerate(perfis_spec)}
codigo = valores.get("PERMISSOES", {})
checar("spec tem a tabela de permissões", bool(perfis_spec) and bool(linhas))
checar("áreas iguais e na mesma ordem", tuple(areas_spec) == tuple(valores.get("AREAS", ())),
       f"spec={areas_spec} codigo={valores.get('AREAS')}")
checar("perfis iguais e na mesma ordem", perfis_spec == list(codigo), f"spec={perfis_spec} codigo={list(codigo)}")
for perfil in perfis_spec:
    checar(f"{perfil}: mesmas áreas", set(matriz_spec.get(perfil, ())) == set(codigo.get(perfil, ())),
           f"spec={matriz_spec.get(perfil)} codigo={codigo.get(perfil)}")
checar(f"contrato diz {len(perfis_spec)} perfis e {len(areas_spec)} áreas",
       f"São {len(perfis_spec)} perfis e {len(areas_spec)} áreas" in contrato)
perfis_modelo = re.search(r"^\| perfil \| TEXT \| ([\w, ]+) \|$", modelo, re.M)
checar("modelo.md lista os mesmos perfis", bool(perfis_modelo) and
       [x.strip() for x in perfis_modelo.group(1).split(",")] == list(codigo))

# ---------------------------------------------------------------------------
print("\n=== 7. Etapas: tabela da spec x app/modules/etapas/service.py ===")
etapas_py = ler("app/modules/etapas/service.py")
etapas_spec = [(int(o), c, n.strip(), r.strip(), p == "sim") for o, c, n, r, p in
               re.findall(r"^\| (\d) \| `([a-z]+)` \| ([^|]+?) \| ([^|]+?) \| (sim|não) \|$", spec, re.M)]
etapas_cod = [(int(o), c, n, r, p == "True") for o, c, n, r, p in
              re.findall(r'Etapa\((\d+), "([a-z]+)", "([^"]+)", "([^"]+)", (True|False)\)', etapas_py)]
checar("spec lista etapas", len(etapas_spec) > 0)
checar("etapas iguais (ordem, código, nome, responsável, pode pular)", etapas_spec == etapas_cod,
       f"spec={etapas_spec} codigo={etapas_cod}")
checar(f"contrato diz {len(etapas_spec)} etapas e a ordem",
       f"São {len(etapas_spec)} etapas, na ordem: " + ", ".join(e[1] for e in etapas_spec) + "."
       in re.sub(r"\s+", " ", contrato))
puloveis = [e[1] for e in etapas_spec if e[4]]
checar(f"contrato diz as {len(puloveis)} que podem pular",
       f"Podem pular: {', '.join(puloveis)} ({len(puloveis)})." in contrato)

# ---------------------------------------------------------------------------
print("\n=== 8. Tipos e marcas: tabelas da spec x sementes em cadastros/service.py ===")
cad_valores = {}
for no in ast.parse(ler("app/modules/cadastros/service.py")).body:
    if isinstance(no, ast.Assign) and isinstance(no.targets[0], ast.Name):
        try:
            cad_valores[no.targets[0].id] = ast.literal_eval(no.value)
        except ValueError:
            pass
def tabela_codigo_nome(cabecalho):
    bloco = re.search(rf"^\| Código \| {cabecalho} \|\n\|---\|---\|\n((?:\| \d+ \| [^|]+ \|\n)+)", spec, re.M)
    return [tuple(x.strip() for x in l) for l in re.findall(r"^\| (\d+) \| ([^|]+) \|$", bloco.group(1), re.M)] if bloco else []
tipos_spec, marcas_spec = tabela_codigo_nome("Tipo"), tabela_codigo_nome("Marca")
checar("spec lista tipos e marcas", bool(tipos_spec) and bool(marcas_spec))
checar("tipos iguais (código e nome)", tipos_spec == list(cad_valores.get("TIPOS_INICIAIS", ())),
       f"spec={tipos_spec} codigo={cad_valores.get('TIPOS_INICIAIS')}")
checar("marcas iguais (código e nome)", marcas_spec == list(cad_valores.get("MARCAS_INICIAIS", ())),
       f"spec={marcas_spec} codigo={cad_valores.get('MARCAS_INICIAIS')}")
checar(f"contrato diz {len(tipos_spec)} tipos e {len(marcas_spec)} marcas",
       f"São {len(tipos_spec)} tipos e {len(marcas_spec)} marcas iniciais." in contrato)

# ---------------------------------------------------------------------------
print("\n=== 9. Relatórios: tabela da spec x app/modules/relatorios/service.py ===")
rel_py = ler("app/modules/relatorios/service.py")
rel_spec = re.findall(r"^\| `([a-z-]+)` \| ([^|`]+?) \| [^|]+ \|$", spec, re.M)
rel_cod = re.findall(r'Relatorio\("([a-z-]+)", "([^"]+)"', rel_py)
checar("spec lista relatórios", len(rel_spec) > 0)
checar("relatórios iguais (ordem, código, nome)", rel_spec == rel_cod, f"spec={rel_spec} codigo={rel_cod}")
checar(f"contrato diz {len(rel_spec)} relatórios", f"São {len(rel_spec)} relatórios." in contrato)

# ---------------------------------------------------------------------------
print("\n" + "=" * 60)
if falhas:
    print(f"DIVERGENCIAS ({len(falhas)}): " + "; ".join(falhas))
    sys.exit(1)
print("SPEC E CODIGO ESTAO SINCRONIZADOS")
