PRODUCTS = {
    "zapato-001": {
        "id": "zapato-001",
        "title": "Zapatilla Runner",
        "description": "Zapatilla de running, talla 42",
        "unit_price": "49990",
    },
}


def build_order_body(product: dict, external_reference: str, payer_email: str, frontend_url: str) -> dict:
    return_url = f"{frontend_url.rstrip('/')}/resultado?ref={external_reference}"
    return {
        "type": "online",
        "processing_mode": "manual",
        "total_amount": product["unit_price"],
        "external_reference": external_reference,
        "description": product["title"],
        "payer": {"email": payer_email},
        "items": [
            {
                "external_code": product["id"],
                "title": product["title"],
                "description": product["description"],
                "quantity": 1,
                "unit_price": product["unit_price"],
            }
        ],
        "config": {
            "online": {
                "success_url": return_url,
                "failure_url": return_url,
                "pending_url": return_url,
                "auto_return": "all",
            }
        },
    }


_PASSTHROUGH = {"canceled", "expired", "refunded", "charged_back"}
_STATUS_MAP = {
    "processed": "aprobado",
    "failed": "rechazado",
    "processing": "pendiente",
    "action_required": "pendiente",
    "created": "sin_pagar",
}


def map_status(status: str) -> str:
    if status in _PASSTHROUGH:
        return status
    return _STATUS_MAP.get(status, "desconocido")
