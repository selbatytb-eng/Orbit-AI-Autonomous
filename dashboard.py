"""Read-only mobile dashboard. Bind locally; use authenticated HTTPS proxy for remote access."""
import json, html, os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def render():
    s=json.loads(Path("state.json").read_text()) if Path("state.json").exists() else {"cash":1000,"positions":{},"trades":[]}
    trades=s.get("trades",[])
    pnl=sum(t["pnl"] for t in trades)
    wins=sum(t["pnl"]>0 for t in trades)
    esc=lambda x:html.escape(str(x))
    positions="".join(f'<tr><td>{esc(k)}</td><td>{v["cost"]:.2f}</td><td>{v["stop"]:.6g}</td><td>{v["target"]:.6g}</td></tr>' for k,v in s.get("positions",{}).items())
    history="".join(f'<tr><td>{esc(t["symbol"])}</td><td class="{ "up" if t["pnl"]>=0 else "down"}">{t["pnl"]:+.2f}</td><td>{esc(t.get("exit_reason",""))}</td><td>{esc(t.get("entry_reason",""))}</td></tr>' for t in reversed(trades[-50:]))
    lessons="".join("<li>"+esc(x)+"</li>" for x in s.get("lessons",[]))
    votes="".join("<li>"+esc(t["symbol"])+": "+esc(v.get("model"))+" — "+esc(v.get("vote"))+" — "+esc(v.get("reason"))+"</li>" for t in trades[-10:] for v in t.get("committee",[]))
    winrate=f"{100*wins/len(trades):.1f}%" if trades else "—"
    return f"""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="30"><title>ORBIT Paper</title><style>
    *{{box-sizing:border-box}}body{{background:#10141c;color:#eef2f8;font:16px system-ui;margin:auto;padding:20px;max-width:900px}}h1{{font-size:24px}}h2{{font-size:18px}}.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}}article,section{{background:#1b2330;border-radius:12px;padding:16px;margin-bottom:12px}}strong{{display:block;font-size:24px;margin-top:8px}}.up{{color:#70e1a1}}.down{{color:#ff9292}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{padding:10px;text-align:left;border-bottom:1px solid #354052}}small{{color:#aab8ca}}li{{margin:8px 0;overflow-wrap:anywhere}}</style>
    <h1>ORBIT / PAPER TRADING</h1><p><small>Simulation uniquement · Actualisation 30 s · USDT</small></p>
    <div class="grid"><article>Solde disponible<strong>{s["cash"]:.2f}</strong></article><article>Capital réalisé<strong>{1000+pnl:.2f}</strong></article><article>PnL réalisé<strong class="{'up' if pnl>=0 else 'down'}">{pnl:+.2f}</strong></article><article>Winrate<strong>{winrate}</strong></article><article>Trades clôturés<strong>{len(trades)}</strong></article><article>Positions ouvertes<strong>{len(s.get("positions",{}))}</strong></article></div>
    <section><h2>Positions ouvertes</h2><div class="scroll"><table><tr><th>Actif</th><th>Coût</th><th>SL</th><th>TP</th></tr>{positions}</table></div><small>Valorisation en temps réel non disponible.</small></section>
    <section><h2>Historique</h2><div class="scroll"><table><tr><th>Actif</th><th>PnL</th><th>Sortie</th><th>Raison</th></tr>{history}</table></div></section>
    <section><h2>Mémoire IA</h2><ul>{lessons}</ul></section><section><h2>Votes du comité (trades clôturés)</h2><ul>{votes}</ul></section></html>"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!="/":
            self.send_error(404)
            return
        try:
            body=render().encode()
        except Exception:
            self.send_error(503,"State unavailable")
            return
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

if __name__=="__main__":
    ThreadingHTTPServer(("127.0.0.1",int(os.environ.get("DASHBOARD_PORT","8080"))),Handler).serve_forever()
