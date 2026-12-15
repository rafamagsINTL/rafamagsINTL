"""Gera assets/activity.svg: o gráfico de contribuições do GitHub no visual magaRAW.

Uso: GH_TOKEN=... python3 scripts/activity.py [--json dados.json]
Roda todo dia pelo GitHub Actions (.github/workflows/atividade.yml).
"""
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.request

USER = os.environ.get("GH_USER", "rafamagsINTL")
ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
OUT = ROOT / "assets" / "activity.svg"

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
CORES = {
    "NONE": "#1b1429",
    "FIRST_QUARTILE": "#4c1d95",
    "SECOND_QUARTILE": "#7c3aed",
    "THIRD_QUARTILE": "#a78bfa",
    "FOURTH_QUARTILE": "#ff7a1a",
}

W, H = 1200, 386
X0, Y0, CELL, GAP = 84, 194, 16, 4
STEP = CELL + GAP


def buscar():
    if "--json" in sys.argv:
        return json.loads(pathlib.Path(sys.argv[sys.argv.index("--json") + 1]).read_text())
    token = os.environ["GH_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"Erro do GitHub: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def plural(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def hoje():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    except Exception:
        return dt.date.today()


def gerar(cal):
    weeks = cal["weeks"]
    dias = [d for w in weeks for d in w["contributionDays"]]
    ativos = [d for d in dias if d["contributionCount"] > 0]

    melhor = atual = 0
    for d in dias:
        atual = atual + 1 if d["contributionCount"] > 0 else 0
        melhor = max(melhor, atual)
    top = max(dias, key=lambda d: d["contributionCount"]) if dias else None

    f500 = (FONTS / "sg500.b64").read_text().strip()
    f700 = (FONTS / "sg700.b64").read_text().strip()
    total = cal["totalContributions"]

    s = []
    s.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
             f'aria-label="Atividade no GitHub: {plural(total, "contribuição", "contribuições")} no último ano.">')
    s.append("<defs><style>")
    s.append(f'@font-face{{font-family:SG;font-weight:500;src:url(data:font/woff2;base64,{f500}) format("woff2")}}')
    s.append(f'@font-face{{font-family:SG;font-weight:700;src:url(data:font/woff2;base64,{f700}) format("woff2")}}')
    s.append('text{font-family:SG,"Segoe UI",system-ui,sans-serif}')
    s.append(".scan{animation:scan 7s linear infinite}")
    s.append(f"@keyframes scan{{from{{transform:translateX(0)}}to{{transform:translateX({W + 300}px)}}}}")
    s.append(".on{animation:on 2.6s ease-in-out infinite}")
    s.append("@keyframes on{50%{opacity:.6}}")
    s.append("</style>")
    s.append(f'<clipPath id="clip"><rect width="{W}" height="{H}" rx="26"/></clipPath>')
    gw = len(weeks) * STEP - GAP
    s.append(f'<clipPath id="grid"><rect x="{X0}" y="{Y0}" width="{gw}" height="{7 * STEP - GAP}"/></clipPath>')
    s.append('<linearGradient id="card" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a1328"/><stop offset="1" stop-color="#110c1b"/></linearGradient>')
    s.append('<linearGradient id="band" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#a78bfa" stop-opacity="0"/>'
             '<stop offset=".7" stop-color="#a78bfa" stop-opacity=".22"/><stop offset="1" stop-color="#ff7a1a" stop-opacity=".45"/></linearGradient>')
    s.append('<filter id="blur" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="60"/></filter>')
    s.append('<filter id="glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="3" result="b"/>'
             '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    s.append("</defs>")

    s.append('<g clip-path="url(#clip)">')
    s.append(f'<rect width="{W}" height="{H}" fill="url(#card)"/>')
    s.append('<circle cx="40" cy="0" r="190" fill="#6d28d9" opacity=".4" filter="url(#blur)"/>')
    s.append(f'<circle cx="{W - 40}" cy="{H}" r="160" fill="#ff7a1a" opacity=".12" filter="url(#blur)"/>')

    # cabeçalho
    s.append('<text x="48" y="60" font-size="13" font-weight="700" fill="#ff7a1a" letter-spacing="2.6">ATIVIDADE NO GITHUB</text>')
    s.append(f'<text x="46" y="122" font-size="54" font-weight="700" fill="#f4effc" letter-spacing="-1.5">{total}</text>')
    s.append(f'<text x="48" y="150" font-size="16" font-weight="500" fill="#a99cc0">'
             f'{"contribuição" if total == 1 else "contribuições"} no último ano</text>')

    stats = [
        (str(len(ativos)), "dias ativos" if len(ativos) != 1 else "dia ativo"),
        (plural(melhor, "dia", "dias"), "melhor sequência"),
        (str(top["contributionCount"]) if top else "0",
         f"recorde em {dt.date.fromisoformat(top['date']).strftime('%d/%m')}" if top and top["contributionCount"] else "recorde do ano"),
    ]
    xs = [700, 860, 1000]
    for (valor, rotulo), x in zip(stats, xs):
        s.append(f'<text x="{x}" y="108" font-size="28" font-weight="700" fill="#f4effc" letter-spacing="-.5">{valor}</text>')
        s.append(f'<text x="{x}" y="132" font-size="13" font-weight="500" fill="#a99cc0">{rotulo}</text>')
    s.append(f'<line x1="680" y1="82" x2="680" y2="140" stroke="#fff" stroke-opacity=".08"/>')

    # meses
    ultimo_mes, ultimo_x = None, -100
    for i, w in enumerate(weeks):
        d0 = dt.date.fromisoformat(w["contributionDays"][0]["date"])
        if d0.month != ultimo_mes:
            x = X0 + i * STEP
            if x - ultimo_x >= 44 and i < len(weeks) - 2:
                s.append(f'<text x="{x}" y="{Y0 - 10}" font-size="12" font-weight="500" fill="#a99cc0">{MESES[d0.month - 1]}</text>')
                ultimo_x = x
            ultimo_mes = d0.month
    for linha, nome in [(1, "seg"), (3, "qua"), (5, "sex")]:
        s.append(f'<text x="48" y="{Y0 + linha * STEP + 12}" font-size="12" font-weight="500" fill="#a99cc0">{nome}</text>')

    # grade
    for i, w in enumerate(weeks):
        for d in w["contributionDays"]:
            dia = dt.date.fromisoformat(d["date"])
            linha = (dia.weekday() + 1) % 7  # domingo no topo, como no GitHub
            x, y = X0 + i * STEP, Y0 + linha * STEP
            nivel = d["contributionLevel"]
            cor = CORES.get(nivel, CORES["NONE"])
            if nivel == "NONE":
                s.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="4" fill="{cor}" stroke="#fff" stroke-opacity=".04"/>')
            else:
                extra = ' filter="url(#glow)"' if nivel in ("THIRD_QUARTILE", "FOURTH_QUARTILE") else ""
                s.append(f'<rect class="on" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="4" fill="{cor}"{extra}>'
                         f'<title>{d["date"]}: {plural(d["contributionCount"], "contribuição", "contribuições")}</title></rect>')

    # brilho que varre a grade
    s.append(f'<g clip-path="url(#grid)"><rect class="scan" x="-240" y="{Y0}" width="160" height="{7 * STEP - GAP}" fill="url(#band)"/></g>')

    # rodapé
    s.append(f'<text x="48" y="{H - 26}" font-size="12.5" font-weight="500" fill="#a99cc0">Atualizado em {hoje().strftime("%d/%m/%Y")} · magaRAW</text>')
    lx = 1004
    s.append(f'<text x="{lx - 8}" y="{H - 26}" text-anchor="end" font-size="12.5" font-weight="500" fill="#a99cc0">menos</text>')
    for j, nivel in enumerate(CORES):
        s.append(f'<rect x="{lx + j * 20}" y="{H - 39}" width="{CELL}" height="{CELL}" rx="4" fill="{CORES[nivel]}"/>')
    s.append(f'<text x="{lx + 5 * 20 + 4}" y="{H - 26}" font-size="12.5" font-weight="500" fill="#a99cc0">mais</text>')

    s.append("</g>")
    s.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="25.5" fill="none" stroke="#fff" stroke-opacity=".1"/>')
    s.append("</svg>")
    return "\n".join(s) + "\n"


if __name__ == "__main__":
    OUT.write_text(gerar(buscar()))
    print(f"{OUT} gerado")
