from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI,HTTPException,Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.analytics import calculate_indicators
from app.config import APP_NAME,APP_VERSION
from app.market_data import MarketDataError,SYMBOLS,get_company_news,get_history,get_quote,market_overview,search_symbols
from app.predictions import run_experiment

BASE_DIR=Path(__file__).resolve().parent

@asynccontextmanager
async def lifespan(_app:FastAPI):
    yield

app=FastAPI(title=f"{APP_NAME} API",version=APP_VERSION,
    description="Análisis informativo de mercados, noticias e investigación experimental de series temporales.",
    lifespan=lifespan)
app.mount("/static",StaticFiles(directory=BASE_DIR/"static"),name="static")

@app.get("/",include_in_schema=False)
def home():return FileResponse(BASE_DIR/"static"/"index.html")

@app.get("/api/health")
def health():return {"status":"ok","app":APP_NAME,"version":APP_VERSION}

@app.get("/api/market/overview")
def overview():
    try:return market_overview()
    except MarketDataError as exc:raise HTTPException(status_code=502,detail=str(exc)) from exc

@app.get("/api/stocks/search")
def search(q:str=Query(default="",max_length=80)):return {"items":search_symbols(q)}

@app.get("/api/stocks/{symbol}")
def stock(symbol:str):
    symbol=symbol.upper().strip()
    if len(symbol)>12 or not symbol.replace(".","").replace("-","").isalnum():
        raise HTTPException(status_code=422,detail="Símbolo no válido.")
    try:
        history=get_history(symbol); quote=get_quote(symbol,history); indicators=calculate_indicators(history["bars"])
        modes={history["mode"],quote["mode"]}; combined_mode=next(iter(modes)) if len(modes)==1 else "mixed"
        return {"symbol":symbol,"company":SYMBOLS.get(symbol,{}).get("name",symbol),
            "quote":quote,"source":history["source"],"quote_source":quote["source"],
            "mode":combined_mode,"history_mode":history["mode"],"as_of":history["as_of"],
            "history":indicators["bars"],"indicators":indicators["summary"]}
    except MarketDataError as exc:raise HTTPException(status_code=502,detail=str(exc)) from exc

@app.get("/api/news")
def news(symbol:str=Query(default="AAPL",max_length=12)):
    try:return get_company_news(symbol)
    except MarketDataError as exc:raise HTTPException(status_code=502,detail=str(exc)) from exc

@app.get("/api/predictions/{symbol}")
def prediction(symbol:str,horizon:int=Query(default=5,ge=1,le=20)):
    try:
        history=get_history(symbol.upper().strip())
        result=run_experiment(history["bars"],horizon)
        result["symbol"]=symbol.upper().strip();result["data_mode"]=history["mode"];result["data_source"]=history["source"]
        return result
    except MarketDataError as exc:raise HTTPException(status_code=502,detail=str(exc)) from exc
    except ValueError as exc:raise HTTPException(status_code=422,detail=str(exc)) from exc
