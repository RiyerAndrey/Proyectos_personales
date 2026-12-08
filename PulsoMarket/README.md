# PulsoMarket

**Los mercados, en perspectiva.**

PulsoMarket es una plataforma web educativa de análisis financiero. Permite explorar activos, consultar históricos, observar indicadores técnicos, revisar noticias de una fuente externa cuando está configurada y experimentar con un modelo de Machine Learning evaluado cronológicamente.

> **Estado:** MVP 0.1. El proyecto no ejecuta operaciones, no recomienda comprar o vender y no promete rentabilidad. Las predicciones son experimentales. Los datos de demostración son sintéticos y no representan precios reales.

## Funcionalidades
- Dashboard con activos destacados (SPY, QQQ, AAPL y NVDA).
- Buscador de símbolos de un catálogo inicial; búsqueda ampliada con Finnhub opcional.
- Histórico OHLCV diario con Alpha Vantage opcional.
- Cotización estadounidense con Finnhub opcional; de lo contrario, utiliza el último cierre disponible en el histórico.
- Indicadores SMA 20, SMA 50, RSI 14 y MACD.
- Noticias de empresas con Finnhub opcional. Sin proveedor configurado, la aplicación no inventa titulares.
- Prediction Lab con Random Forest, evaluación temporal 80/20, MAE, RMSE, acierto direccional y comparación con un baseline de persistencia.
- Interfaz responsiva en español.

## Stack
Python 3.12+, FastAPI, httpx, NumPy, scikit-learn, HTML, CSS, JavaScript y Pytest.

## Ejecutar en Windows (PowerShell)
Desde la carpeta `PulsoMarket`:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```

Abre http://127.0.0.1:8000 y la documentación de API en http://127.0.0.1:8000/docs.

Sin claves API, la aplicación usa datos sintéticos claramente etiquetados. Para datos de proveedores, agrega tus claves privadas al archivo `.env` local. **Nunca publiques `.env` ni incluyas claves en el frontend, en GitHub o en capturas.**

```dotenv
ALPHA_VANTAGE_API_KEY=tu_clave
FINNHUB_API_KEY=tu_clave
```

## Fuentes de datos y frescura
- Alpha Vantage: histórico diario OHLCV. El acceso intradía y los datos de mercado estadounidenses en tiempo real o con retraso están sujetos al plan y a las condiciones de datos del proveedor/bolsa.
- Finnhub: cotización para acciones estadounidenses y noticias de empresa, sujeto al plan, límites y condiciones de licencia de la cuenta.
- Sin credenciales, solo se generan series sintéticas para probar interfaz, indicadores y modelo. El modo demo no debe confundirse con datos reales.

Documentación oficial:
- https://www.alphavantage.co/documentation/
- https://finnhub.io/docs/api

## Pruebas
```powershell
pytest -q
```

## Límites y siguientes pasos
- El MVP consulta series diarias; no representa cotizaciones en tiempo real por defecto.
- Las cotizaciones de Finnhub se consultan bajo demanda y están sujetas a los derechos de datos y límites del proveedor.
- La lista de búsqueda local es pequeña; la búsqueda externa requiere Finnhub.
- El análisis de noticias todavía no incorpora clasificación automática de sentimiento ni verificación cruzada de eventos.
- El modelo es un experimento de series temporales y puede rendir peor que el baseline. No se ha optimizado para decisiones financieras.
- Antes de abrirlo al público se requieren límites de uso, manejo de errores, monitoreo, seguridad, política de privacidad y revisión de licencias/derechos de redistribución de datos.

## Propósito
Demostrar integración de APIs, diseño frontend, análisis de series temporales, validación cronológica de modelos y comunicación responsable de incertidumbre.
