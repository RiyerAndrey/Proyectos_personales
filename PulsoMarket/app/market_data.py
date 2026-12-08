from __future__ import annotations

import hashlib
import math
import time
from datetime import date, datetime, timedelta, timezone
from typing import Any
import httpx
from app import config

UNIVERSE = [
    {"symbol":"AAPL","name":"Apple Inc.","exchange":"NASDAQ","type":"Acción"},
    {"symbol":"MSFT","name":"Microsoft Corporation","exchange":"NASDAQ","type":"Acción"},
    {"symbol":"NVDA","name":"NVIDIA Corporation","exchange":"NASDAQ","type":"Acción"},
    {"symbol":"AMZN","name":"Amazon.com, Inc.","exchange":"NASDAQ","type":"Acción"},
    {"symbol":"GOOGL","name":"Alphabet Inc.","exchange":"NASDAQ","type":"Acción"},
    {"symbol":"META","name":"Meta Platforms, Inc.","exchange":"NASDAQ","type":"Acción"},
    {"symbol":"TSLA","name":"Tesla, Inc.","exchange":"NASDAQ","type":"Acción"},
    {"symbol":"JPM","name":"JPMorgan Chase & Co.","exchange":"NYSE","type":"Acción"},
    {"symbol":"SPY","name":"SPDR S&P 500 ETF Trust","exchange":"NYSE Arca","type":"ETF"},
    {"symbol":"QQQ","name":"Invesco QQQ Trust","exchange":"NASDAQ","type":"ETF"},
]
SYMBOLS = {item["symbol"]:item for item in UNIVERSE}
_CACHE: dict[str,tuple[float,Any]] = {}

class MarketDataError(RuntimeError):
    """Raised when a configured data provider cannot return valid data."""

def _cached(key: str, ttl: int, loader):
    now=time.time()
    cached=_CACHE.get(key)
    if cached and now-cached[0]<ttl:
        return cached[1]
    value=loader()
    _CACHE[key]=(now,value)
    return value

def _demo_history(symbol: str,count: int=240) -> list[dict[str,Any]]:
    """Deterministic synthetic OHLCV bars, visibly labelled as demo data."""
    seed=int(hashlib.sha256(symbol.encode("utf-8")).hexdigest()[:8],16)
    bases={"AAPL":210,"MSFT":420,"NVDA":135,"AMZN":190,"GOOGL":175,"META":590,"TSLA":330,"JPM":285,"SPY":600,"QQQ":520}
    price=float(bases.get(symbol,100+seed%250))*.78
    bars=[]; today=date.today(); index=0; day=today-timedelta(days=count*1.5)
    while len(bars)<count:
        if day.weekday()<5:
            cycle=math.sin(index/15.0+(seed%17))*.0012
            noise=(math.sin(index*12.9898+seed)+math.cos(index*4.1414+seed/3))*.0042
            previous=price; price=max(2.0,previous*(1+.00045+cycle+noise))
            spread=abs(math.sin(index*.73+seed))*.012
            bars.append({"date":day.isoformat(),"open":round(previous,4),
                "high":round(max(previous,price)*(1+spread),4),
                "low":round(min(previous,price)*(1-spread*.7),4),
                "close":round(price,4),
                "volume":int(1_500_000+abs(math.sin(index*.37+seed))*22_000_000)})
            index+=1
        day+=timedelta(days=1)
    return bars

def get_history(symbol: str) -> dict[str,Any]:
    symbol=symbol.upper().strip()
    if not config.ALPHA_VANTAGE_API_KEY:
        return {"symbol":symbol,"bars":_cached(f"demo-history:{symbol}",3600,lambda:_demo_history(symbol)),
                "source":"Datos sintéticos de demostración","mode":"demo",
                "as_of":datetime.now(timezone.utc).isoformat()}
    def load():
        try:
            response=httpx.get("https://www.alphavantage.co/query",
                params={"function":"TIME_SERIES_DAILY","symbol":symbol,"outputsize":"compact",
                        "apikey":config.ALPHA_VANTAGE_API_KEY},timeout=20)
            response.raise_for_status(); payload=response.json()
        except (httpx.HTTPError,ValueError) as exc:
            raise MarketDataError(f"No fue posible consultar Alpha Vantage: {exc}") from exc
        series=payload.get("Time Series (Daily)")
        if not series:
            detail=payload.get("Note") or payload.get("Information") or payload.get("Error Message") or "Respuesta inesperada del proveedor."
            raise MarketDataError(f"Alpha Vantage no entregó el historial de {symbol}: {detail}")
        bars=[]
        for day,row in series.items():
            bars.append({"date":day,"open":float(row["1. open"]),"high":float(row["2. high"]),
                         "low":float(row["3. low"]),"close":float(row["4. close"]),
                         "volume":int(row["5. volume"])})
        bars.sort(key=lambda item:item["date"])
        return {"symbol":symbol,"bars":bars,"source":"Alpha Vantage · serie diaria",
                "mode":"daily","as_of":bars[-1]["date"] if bars else None}
    return _cached(f"alpha-history:{symbol}",config.HISTORY_CACHE_TTL,load)

def get_quote(symbol: str,history: dict[str,Any]|None=None) -> dict[str,Any]:
    symbol=symbol.upper().strip()
    if config.FINNHUB_API_KEY:
        def load_live():
            try:
                response=httpx.get("https://finnhub.io/api/v1/quote",
                    params={"symbol":symbol,"token":config.FINNHUB_API_KEY},timeout=15)
                response.raise_for_status(); payload=response.json()
            except (httpx.HTTPError,ValueError) as exc:
                raise MarketDataError(f"No fue posible consultar Finnhub: {exc}") from exc
            if not payload.get("c"):
                raise MarketDataError(f"Finnhub no devolvió una cotización válida para {symbol}.")
            return {"symbol":symbol,"price":float(payload["c"]),"change":float(payload.get("d") or 0),
                "change_pct":float(payload.get("dp") or 0),"high":float(payload.get("h") or 0),
                "low":float(payload.get("l") or 0),"open":float(payload.get("o") or 0),
                "previous_close":float(payload.get("pc") or 0),"source":"Finnhub · cotización de EE. UU.",
                "mode":"provider","as_of":datetime.now(timezone.utc).isoformat()}
        return _cached(f"finnhub-quote:{symbol}",config.QUOTE_CACHE_TTL,load_live)
    history=history or get_history(symbol); bars=history["bars"]
    latest=bars[-1]; previous=bars[-2] if len(bars)>1 else latest
    change=latest["close"]-previous["close"]
    pct=change/previous["close"]*100 if previous["close"] else 0
    return {"symbol":symbol,"price":latest["close"],"change":change,"change_pct":pct,
        "high":latest["high"],"low":latest["low"],"open":latest["open"],
        "previous_close":previous["close"],"source":history["source"],"mode":history["mode"],
        "as_of":latest["date"]}

def get_company_news(symbol: str,limit: int=8) -> dict[str,Any]:
    symbol=symbol.upper().strip()
    if not config.FINNHUB_API_KEY:
        return {"symbol":symbol,"items":[],"mode":"demo","source":None,
            "message":"Conecta una clave de Finnhub para cargar noticias de empresas. No mostramos titulares inventados."}
    def load():
        end=date.today(); start=end-timedelta(days=7)
        try:
            response=httpx.get("https://finnhub.io/api/v1/company-news",
                params={"symbol":symbol,"from":start.isoformat(),"to":end.isoformat(),
                        "token":config.FINNHUB_API_KEY},timeout=20)
            response.raise_for_status(); payload=response.json()
        except (httpx.HTTPError,ValueError) as exc:
            raise MarketDataError(f"No fue posible consultar noticias en Finnhub: {exc}") from exc
        items=[]
        for row in payload[:limit]:
            items.append({"headline":row.get("headline","Sin título"),"summary":row.get("summary",""),
                "source":row.get("source","Fuente no indicada"),"url":row.get("url"),
                "datetime":row.get("datetime"),"image":row.get("image")})
        return {"symbol":symbol,"items":items,"mode":"provider","source":"Finnhub · noticias de empresa","message":None}
    return _cached(f"finnhub-news:{symbol}",config.NEWS_CACHE_TTL,load)

def search_symbols(query: str) -> list[dict[str,str]]:
    query=query.strip().upper()
    if not query:return UNIVERSE[:6]
    if config.FINNHUB_API_KEY:
        try:
            response=httpx.get("https://finnhub.io/api/v1/search",
                params={"q":query,"token":config.FINNHUB_API_KEY},timeout=15)
            response.raise_for_status(); rows=response.json().get("result",[])
            return [{"symbol":row.get("symbol",""),"name":row.get("description",""),
                "exchange":row.get("displaySymbol",""),"type":"Activo"}
                for row in rows[:12] if row.get("symbol")]
        except (httpx.HTTPError,ValueError):
            pass
    return [item for item in UNIVERSE if query in item["symbol"] or query in item["name"].upper()][:12]

def market_overview() -> dict[str,Any]:
    symbols=["SPY","QQQ","AAPL","NVDA"]; cards=[]
    for symbol in symbols:
        history=get_history(symbol); quote=get_quote(symbol,history)
        cards.append({"symbol":symbol,"name":SYMBOLS[symbol]["name"],"price":quote["price"],
            "change_pct":quote["change_pct"],"mode":quote["mode"],"source":quote["source"],"as_of":quote["as_of"]})
    modes={item["mode"] for item in cards}
    mode="provider" if modes=={"provider"} else ("demo" if modes=={"demo"} else "mixed")
    return {"items":cards,"mode":mode,"as_of":datetime.now(timezone.utc).isoformat()}
