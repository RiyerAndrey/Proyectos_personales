# CierreClaro

**Control sencillo de ventas, gastos e inventario para tiendas pequeñas.**

CierreClaro es un MVP para una tienda de barrio en Colombia. Permite registrar productos, ventas, gastos y cuentas pendientes, y consultar un resumen de la actividad diaria.

> Estado: MVP 0.1 — prototipo local. No es un sistema contable ni de facturación electrónica. No usar todavía para guardar datos personales sensibles o como registro financiero oficial.

## Funcionalidades

- Catálogo de productos con costo, precio, existencias y alerta de stock bajo.
- Ventas con varios productos y formas de pago: efectivo, digital o fiado.
- Descuento automático de inventario y validación de existencias.
- Cuentas pendientes con abonos parciales.
- Registro de gastos.
- Panel con ventas, pagos recibidos, costos, gastos y resultado operativo estimado.
- Interfaz en español adaptable a móvil y escritorio.
- API REST documentada automáticamente por FastAPI.

<img width="1349" height="583" alt="image" src="https://github.com/user-attachments/assets/f1c7d9a2-fc44-42e5-aafd-02a3793998ab" />


## Tecnologías

Python 3.11+, FastAPI, SQLAlchemy 2.x, SQLite, Pydantic, HTML, CSS, JavaScript y Pytest.

## Ejecutar en Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r CierreClaro/requirements.txt
uvicorn app.main:app --app-dir CierreClaro --reload
```

Abre http://127.0.0.1:8000 y la documentación de la API en http://127.0.0.1:8000/docs.

También puedes entrar a la carpeta CierreClaro y ejecutar allí `uvicorn app.main:app --reload`.

## Pruebas

Desde la carpeta CierreClaro:

```bash
pytest -q
```

## Estructura

```text
CierreClaro/
├── app/
│   ├── main.py
│   ├── db.py
│   ├── models.py
│   └── static/
│       ├── index.html
│       ├── styles.css
│       └── app.js
├── docs/
│   ├── PRODUCT_BRIEF.md
│   └── FINANCIAL_RULES.md
├── tests/
├── requirements.txt
└── README.md
```

## Límites y seguridad

- Esta versión no incluye autenticación ni separación de datos entre negocios.
- No publiques esta aplicación abierta en Internet ni cargues datos reales sensibles.
- Antes de un piloto real se necesitan autenticación, permisos, HTTPS, copias de seguridad, migraciones, pruebas de seguridad y revisión de privacidad.
- No genera facturación electrónica ni reportes tributarios.

## Validación del producto

El usuario inicial son tiendas pequeñas. Antes de ampliar funcionalidades, la siguiente tarea es observar cómo tres tenderos registran ventas, fiados e inventario, probar el MVP con datos ficticios y recoger comentarios concretos.

Consulta `docs/PRODUCT_BRIEF.md` y `docs/FINANCIAL_RULES.md` para conocer el alcance y las definiciones de los indicadores.
