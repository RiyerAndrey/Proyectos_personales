from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_and_home():
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/").status_code == 200

def test_search_and_stock_endpoints():
    assert client.get("/api/stocks/search?q=APPLE").json()["items"][0]["symbol"] == "AAPL"
    stock = client.get("/api/stocks/AAPL")
    assert stock.status_code == 200
    assert stock.json()["symbol"] == "AAPL"
    assert len(stock.json()["history"]) >= 100

def test_news_endpoint_does_not_invent_articles_without_provider_key():
    news = client.get("/api/news?symbol=AAPL").json()
    assert news["items"] == []
    assert news["mode"] == "demo"
