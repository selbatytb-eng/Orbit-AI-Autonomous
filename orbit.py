"""Paper-only trading engine. No live order endpoints."""
import json, os, math, urllib.request
from pathlib import Path

SYMBOLS = ("BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT")
COST = 0.0012
STATE = Path("state.json")

def request(url, payload=None, key=None):
    headers = {"Content-Type":"application/json","User-Agent":"OrbitPaper/1"}
    if key: headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(url, data=json.dumps(payload).encode() if payload is not None else None, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def load():
    return json.loads(STATE.read_text()) if STATE.exists() else {"cash":1000.0,"positions":{},"trades":[]}

def save(s):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=2))
    tmp.replace(STATE)

def market(symbol):
    rows = request("https://api.binance.com/api/v3/klines?symbol="+symbol+"&interval=5m&limit=101")
    return [{"open":float(r[1]),"high":float(r[2]),"low":float(r[3]),"close":float(r[4]),"volume":float(r[5])} for r in rows[:-1]], float(rows[-1][1])

def decide(symbol, candles, position):
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key: return {"action":"HOLD"}
    model = os.environ["ORBIT_MODEL"]
    prompt = {"symbol":symbol,"candles":candles,"position":position,"round_trip_cost":2*COST}
    result = request("https://openrouter.ai/api/v1/chat/completions", {"model":model,"messages":[{"role":"system","content":"Paper trading only. Return JSON with action BUY, SELL or HOLD, stop and target as absolute prices. Avoid weak opportunities and account for fees. Long only."},{"role":"user","content":json.dumps(prompt)}],"response_format":{"type":"json_object"}},key)
    return json.loads(result["choices"][0]["message"]["content"])

def apply(s, symbol, price, d):
    if not math.isfinite(price) or price <= 0: return
    p = s["positions"].get(symbol)
    if p:
        if price <= p["stop"] or price >= p["target"] or d.get("action") == "SELL":
            proceeds = p["qty"] * price * (1-COST)
            s["cash"] += proceeds
            s["trades"].append({"symbol":symbol,"pnl":proceeds-p["cost"]})
            del s["positions"][symbol]
        return
    if d.get("action") != "BUY" or len(s["positions"]) >= 3: return
    try: stop,target = float(d["stop"]),float(d["target"])
    except (KeyError,ValueError,TypeError): return
    if not (math.isfinite(stop) and math.isfinite(target) and 0 < stop < price < target): return
    if target/price-1 <= 2*COST: return
    qty = min(s["cash"]*0.005/(price-stop+COST*(price+stop)),s["cash"]/(price*(1+COST)))
    if qty <= 0: return
    cost = qty*price*(1+COST)
    s["cash"] -= cost
    s["positions"][symbol] = {"qty":qty,"cost":cost,"stop":stop,"target":target}

def main():
    s = load()
    for symbol in SYMBOLS:
        try:
            candles,price = market(symbol)
            p = s["positions"].get(symbol)
            if p and (price <= p["stop"] or price >= p["target"]):
                apply(s,symbol,price,{"action":"HOLD"})
            else:
                apply(s,symbol,price,decide(symbol,candles,p))
            save(s)
        except Exception as e:
            print(symbol, type(e).__name__)
    print(json.dumps(s,indent=2))

if __name__ == "__main__":
    main()
