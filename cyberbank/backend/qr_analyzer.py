from __future__ import annotations
from typing import Dict, Any, Tuple, List
from urllib.parse import urlparse, parse_qs
import re

_ALLOWED_VPA_SUFFIXES = {
    "upi", "ybl", "axl", "ibl", "okicici", "okaxis", "oksbi", "okhdfcbank", "paytm"
}

_VPA_REGEX = re.compile(r"^[a-zA-Z0-9._\-]{2,}@[a-zA-Z0-9._\-]{2,}$")


def parse_upi_uri(qr_text: str) -> Dict[str, Any]:
    text = (qr_text or "").strip()
    parsed = urlparse(text)
    is_upi = parsed.scheme.lower() == "upi"
    params: Dict[str, Any] = {}
    if parsed.query:
        for k, v in parse_qs(parsed.query, keep_blank_values=True).items():
            params[k] = v[0] if v else ""
    return {
        "is_upi": is_upi,
        "action": parsed.netloc,
        "params": params,
        "raw": text,
    }


def assess_qr(qr_text: str) -> Tuple[float, List[str], Dict[str, Any]]:
    info = parse_upi_uri(qr_text)
    reasons: List[str] = []
    risk = 0.0

    if not info["is_upi"]:
        reasons.append("non-upi-qr")
        risk += 0.8

    text_lower = info["raw"].lower()
    if "http://" in text_lower or "https://" in text_lower:
        reasons.append("contains-http-link")
        risk += 0.5

    params = info.get("params", {})
    vpa = params.get("pa", "")
    if not vpa:
        reasons.append("missing-vpa-pa")
        risk += 0.6
    else:
        if not _VPA_REGEX.match(vpa):
            reasons.append("invalid-vpa-format")
            risk += 0.4
        if "@" in vpa:
            suffix = vpa.split("@", 1)[1]
            if suffix not in _ALLOWED_VPA_SUFFIXES:
                reasons.append(f"unknown-vpa-suffix:{suffix}")
                risk += 0.3
        if " " in vpa:
            reasons.append("vpa-has-whitespace")
            risk += 0.3

    payee_name = params.get("pn", "")
    if not payee_name:
        reasons.append("missing-payee-name-pn")
        risk += 0.2

    currency = params.get("cu", "")
    if currency and currency.upper() != "INR":
        reasons.append(f"non-inr-currency:{currency}")
        risk += 0.4

    amount = params.get("am")
    try:
        if amount:
            amt = float(amount)
            if amt <= 0:
                reasons.append("non-positive-amount")
                risk += 0.2
            if amt > 50000:
                reasons.append("high-amount")
                risk += 0.4
    except ValueError:
        reasons.append("invalid-amount")
        risk += 0.3

    # Suspicious extra parameters indicating redirection or tampering
    for suspicious in ("url", "cburl", "callback", "redirect", "refurl"):
        if suspicious in params:
            reasons.append(f"suspicious-param:{suspicious}")
            risk += 0.3

    # Bound risk between 0 and 1
    risk = max(0.0, min(1.0, risk))
    return risk, reasons, info
