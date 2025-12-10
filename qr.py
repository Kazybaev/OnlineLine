import base64
import hmac
import io
import json
from hashlib import sha256
from typing import Tuple

import qrcode

SECRET_KEY = b"super-secret-key-change-me"


def _sign(data: str) -> str:
    return hmac.new(SECRET_KEY, data.encode("utf-8"), sha256).hexdigest()


def create_qr_base64(payload: dict) -> str:
    """Build QR code image from payload with signature and return base64 PNG."""
    json_payload = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    signature = _sign(json_payload)
    envelope = {"data": payload, "signature": signature}
    qr = qrcode.QRCode(box_size=6, border=2)
    qr.add_data(json.dumps(envelope, ensure_ascii=False, separators=(",", ":")))
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def verify_signature(qr_json: str) -> Tuple[bool, dict]:
    try:
        parsed = json.loads(qr_json)
        data = parsed.get("data")
        signature = parsed.get("signature")
        if not data or not signature:
            return False, {}
        recalculated = _sign(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
        return hmac.compare_digest(signature, recalculated), parsed
    except Exception:
        return False, {}

