import re

_PHONE_RE = re.compile(r"(?<!\w)(\+?\d[\d().\s-]{6,}\d)(?!\w)")


def extract_phone(text, country="UNKNOWN"):
    """Return one normalized phone candidate, without guessing an unknown country."""
    for match in _PHONE_RE.finditer(str(text or "")):
        raw = match.group(1).strip()
        digits = re.sub(r"\D", "", raw)
        if raw.startswith("+") or digits.startswith("00"):
            if digits.startswith("00"):
                digits = digits[2:]
            if 8 <= len(digits) <= 15:
                return "+" + digits
        elif country == "BR":
            national = digits
            if len(national) in (10, 11):
                return "+55" + national
            if len(national) in (12, 13) and national.startswith("55"):
                return "+" + national
    return None


def is_brazilian_mobile(phone, country="UNKNOWN"):
    if country != "BR" or not phone:
        return False
    digits = re.sub(r"\D", "", phone)
    national = digits[2:] if digits.startswith("55") else digits
    return len(national) == 11 and national[2] == "9"
