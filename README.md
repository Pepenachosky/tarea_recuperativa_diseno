# Tienda con Mercado Pago (Checkout Orders API)

Tienda mínima de un solo producto que crea una orden en Mercado Pago, redirige al checkout y muestra el resultado del pago.

- **backend/**: API en FastAPI que usa el SDK de Mercado Pago.
- **frontend/**: React + Vite. Página del producto (`/`) y página de resultado (`/resultado?ref=...`).

## Requisitos

- Python 3.10+
- Node.js 20+
- Credenciales de prueba de Mercado Pago

## Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Crea `backend/.env`:

```env
MP_ACCESS_TOKEN=TEST-xxxxxxxx
MP_PAYER_EMAIL=comprador@testuser.com
FRONTEND_URL=http://localhost:5173
```

Levanta el servidor (puerto 8000):

```bash
uvicorn main:app --reload
```

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Abre http://localhost:5173. Vite redirige `/api` al backend en `localhost:8000`.

## Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/orders` | Crea una orden (`{"product_id": "zapato-001"}`) y devuelve `checkout_url` |
| GET | `/api/orders/{external_reference}` | Devuelve el estado de la orden y `resultado` (`aprobado`, `rechazado`, `pendiente`, `sin_pagar`, ...) |

## Tests

```bash
cd backend
pytest
```
