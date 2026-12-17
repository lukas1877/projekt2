"""A dependency-free local stock market dashboard."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, urlencode
from urllib.request import Request, build_opener, ProxyHandler
from urllib.error import URLError, HTTPError
import json
import os
import time

HOST = "127.0.0.1"
PORT = int(os.environ.get("PORT", "8000"))
ROOT = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (compatible; MarketBoard/1.0)"
DIRECT = build_opener(ProxyHandler({}))
NEWS_CACHE = {}
NEWS_TTL = 180
FX_CACHE = None
FX_TTL = 300


def get_json(url):
    req = Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    # The local environment may advertise a loopback proxy that is not running.
    # Market data is fetched directly so that stale proxy settings cannot break it.
    with DIRECT.open(req, timeout=12) as response:
        return json.loads(response.read().decode("utf-8"))


def quote(symbol, period="1d", interval="5m"):
    symbol = symbol.strip().upper()
    if not symbol or len(symbol) > 20 or any(c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-^=" for c in symbol):
        raise ValueError("Enter a valid ticker symbol.")
    url = f"https://query2.finance.yahoo.com/v8/finance/chart/{symbol}?range={period}&interval={interval}"
    data = get_json(url)["chart"]
    if data.get("error"):
        raise ValueError(data["error"].get("description") or "Quote unavailable.")
    result = data["result"][0]
    meta = result["meta"]
    closes = result.get("indicators", {}).get("quote", [{}])[0].get("close", [])
    points = [{"time": t, "value": c} for t, c in zip(result.get("timestamp", []), closes) if c is not None]
    price = meta.get("regularMarketPrice")
    prev = meta.get("chartPreviousClose", meta.get("previousClose"))
    if price is None and points:
        price = points[-1]["value"]
    if prev is None:
        prev = price
    return {
        "symbol": symbol,
        "name": meta.get("longName") or meta.get("shortName") or symbol,
        "price": price,
        "previousClose": prev,
        "change": (price - prev) if price is not None and prev is not None else 0,
        "changePercent": ((price - prev) / prev * 100) if price is not None and prev else 0,
        "currency": meta.get("currency", "USD"),
        "exchange": meta.get("exchangeName", ""),
        "marketState": meta.get("marketState", ""),
        "points": points,
    }


def usd_eur_rate():
    global FX_CACHE
    now = time.time()
    if FX_CACHE and now - FX_CACHE[0] < FX_TTL:
        return FX_CACHE[1]
    data = get_json("https://query2.finance.yahoo.com/v8/finance/chart/EURUSD=X?range=1d&interval=1d")["chart"]
    if data.get("error"):
        raise ValueError(data["error"].get("description") or "Exchange rate unavailable.")
    meta = data["result"][0]["meta"]
    eur_usd = meta.get("regularMarketPrice") or meta.get("previousClose")
    if not eur_usd or eur_usd <= 0:
        raise ValueError("Exchange rate unavailable.")
    result = {"rate": 1 / eur_usd, "updatedAt": int(now)}
    FX_CACHE = (now, result)
    return result


def news(category):
    queries = {
        "technology": "technology",
        "finance": "finance",
    }
    if category not in queries:
        raise ValueError("Choose technology or finance news.")
    cached = NEWS_CACHE.get(category)
    if cached and time.time() - cached[0] < NEWS_TTL:
        return cached[1]
    params = urlencode({"q": queries[category], "quotesCount": 0, "newsCount": 12, "listsCount": 0})
    data = get_json("https://query2.finance.yahoo.com/v1/finance/search?" + params)
    items = []
    seen = set()
    for entry in data.get("news", []):
        link = entry.get("link", "")
        parsed_link = urlparse(link)
        if parsed_link.scheme != "https" or not parsed_link.hostname or not (parsed_link.hostname == "yahoo.com" or parsed_link.hostname.endswith(".yahoo.com")):
            continue
        key = entry.get("uuid") or link
        if key in seen:
            continue
        seen.add(key)
        thumbnail = None
        resolutions = (entry.get("thumbnail") or {}).get("resolutions", [])
        if resolutions and resolutions[0].get("url", "").startswith("https://"):
            thumbnail = resolutions[0]["url"]
        items.append({
            "title": entry.get("title", ""),
            "publisher": entry.get("publisher", "Yahoo Finance"),
            "link": link,
            "publishedAt": entry.get("providerPublishTime"),
            "thumbnail": thumbnail,
            "category": category,
        })
    result = {"category": category, "items": items, "updatedAt": int(time.time())}
    NEWS_CACHE[category] = (time.time(), result)
    return result


class Handler(BaseHTTPRequestHandler):
    def send_json(self, payload, status=200):
        raw = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        if parsed.path == "/api/quote":
            try:
                self.send_json(quote(params.get("symbol", [""])[0], params.get("range", ["1d"])[0], params.get("interval", ["5m"])[0]))
            except (ValueError, KeyError, IndexError, URLError, HTTPError, TimeoutError) as exc:
                self.send_json({"error": str(exc) or "Market data could not be loaded."}, 502)
            except Exception as exc:
                self.send_json({"error": f"Market data error: {exc}"}, 502)
            return
        if parsed.path == "/api/fx/usd-eur":
            try:
                self.send_json(usd_eur_rate())
            except Exception as exc:
                self.send_json({"error": f"Exchange rate could not be loaded: {exc}"}, 502)
            return
        if parsed.path == "/api/news":
            try:
                category = params.get("category", [""])[0]
                self.send_json(news(category))
            except ValueError as exc:
                self.send_json({"error": str(exc)}, 400)
            except Exception as exc:
                self.send_json({"error": f"News could not be loaded: {exc}"}, 502)
            return
        if parsed.path == "/api/search":
            q = params.get("q", [""])[0].strip()
            if not q:
                self.send_json({"results": []}); return
            try:
                data = get_json("https://query2.finance.yahoo.com/v1/finance/search?" + urlencode({"q": q, "quotesCount": 8, "newsCount": 0}))
                results = [{"symbol": x.get("symbol"), "name": x.get("shortname") or x.get("longname") or x.get("symbol"), "exchange": x.get("exchange", "")}
                           for x in data.get("quotes", []) if x.get("quoteType") == "EQUITY" and x.get("symbol")]
                self.send_json({"results": results})
            except Exception as exc:
                self.send_json({"error": str(exc), "results": []}, 502)
            return
        path = "/index.html" if parsed.path == "/" else parsed.path
        file_path = os.path.abspath(os.path.join(ROOT, path.lstrip("/")))
        if not file_path.startswith(ROOT + os.sep) or not os.path.isfile(file_path):
            self.send_error(404); return
        ext = os.path.splitext(file_path)[1]
        content_type = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "application/javascript; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".webmanifest": "application/manifest+json; charset=utf-8"}.get(ext, "application/octet-stream")
        with open(file_path, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))


if __name__ == "__main__":
    print(f"MarketBoard running at http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop.")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
