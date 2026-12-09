"""Mock webhook protocol: v1=hex(HMAC-SHA256(ts + '.' + event_id + '.' + raw_body))."""

import hashlib
import hmac
import re


def sign_mock_webhook(secret: str, timestamp: str, event_id: str, raw_body: bytes) -> str:
    message = timestamp.encode("ascii") + b"." + event_id.encode("ascii") + b"." + raw_body
    return "v1=" + hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def verify_mock_webhook(secret: str, timestamp: str, event_id: str, raw_body: bytes, signature: str) -> bool:
    if re.fullmatch(r"v1=[0-9a-f]{64}", signature) is None:
        return False
    try:
        expected = sign_mock_webhook(secret, timestamp, event_id, raw_body)
    except UnicodeEncodeError:
        return False
    return hmac.compare_digest(expected, signature)
