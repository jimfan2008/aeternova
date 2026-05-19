from typing import Any
import re


SQL_INJECTION_PATTERNS = [
    re.compile(r"'.*OR.*'='", re.IGNORECASE),
    re.compile(r"'.*OR\s+1\s*=\s*1", re.IGNORECASE),
    re.compile(r"DROP\s+TABLE", re.IGNORECASE),
    re.compile(r"UNION\s+SELECT", re.IGNORECASE),
    re.compile(r"--", re.IGNORECASE),
]

XSS_PATTERNS = [
    re.compile(r"<script[^>]*>", re.IGNORECASE),
    re.compile(r"on\w+\s*=", re.IGNORECASE),
    re.compile(r"javascript\s*:", re.IGNORECASE),
]

SENSITIVE_FIELDS = {
    "password", "secret", "token", "api_key", "credit_card", "ssn", "phone", "email"
}

_rate_limit_store: dict[str, int] = {}

_requires_2fa: dict[str, bool] = {}


async def enforce_https(headers: dict) -> dict:
    scheme = headers.get("x-forwarded-proto", headers.get("scheme", "http"))
    if scheme != "https":
        return {"enforced": False, "redirect": True}
    return {"enforced": True, "redirect": False}


async def check_sql_injection(input_str: str) -> dict:
    for pattern in SQL_INJECTION_PATTERNS:
        if pattern.search(input_str):
            return {"safe": False, "blocked": True, "reason": "SQL注入检测"}
    return {"safe": True, "blocked": False}


async def check_xss(input_str: str) -> dict:
    for pattern in XSS_PATTERNS:
        if pattern.search(input_str):
            return {"safe": False, "blocked": True, "reason": "XSS攻击检测"}
    return {"safe": True, "blocked": False}


async def rate_limit_check(client_ip: str, max_requests: int = 100, window_seconds: int = 60) -> dict:
    count = _rate_limit_store.get(client_ip, 0)
    if count >= max_requests:
        return {"allowed": False, "blocked": True, "reason": "请求频率超限"}
    _rate_limit_store[client_ip] = count + 1
    return {"allowed": True, "blocked": False}


async def mask_sensitive_data(data: dict) -> dict:
    masked = {}
    for key, value in data.items():
        if any(sensitive in key.lower() for sensitive in SENSITIVE_FIELDS):
            if isinstance(value, str) and len(value) > 4:
                masked[key] = value[:2] + "****" + value[-2:]
            else:
                masked[key] = "****"
        else:
            masked[key] = value
    return masked


async def require_2fa(user_role: str) -> dict:
    if user_role in ("治理层", "管理层", "governance", "management"):
        return {"required": True, "message": "需要双因素认证"}
    return {"required": False}


def set_2fa_requirement(user_id: str, required: bool) -> None:
    _requires_2fa[user_id] = required


async def check_2fa(user_id: str) -> dict:
    required = _requires_2fa.get(user_id, False)
    return {"required": required, "verified": False if required else True}


async def schedule_penetration_test() -> dict:
    return {"scheduled": True, "frequency": "quarterly", "last_test": "", "next_test": ""}
