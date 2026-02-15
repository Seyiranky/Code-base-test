import re
from typing import Tuple, Dict, Any
from django.core.exceptions import ValidationError
from datetime import datetime

def check_rw_mobile(num: str) -> bool:
    if not num:
        return False
    sanitized = num.replace(" ", "").replace("-", "")
    pattern = r'^\+2507[2-9]\d{7}$'
    return bool(re.match(pattern, sanitized))

def check_rw_identity(doc: str) -> bool:
    if not doc:
        return False
    sanitized = doc.replace(" ", "").replace("-", "")
    pattern = r'^1\d{15}$'
    return bool(re.match(pattern, sanitized))

def verify_mobile_detailed(num: str) -> Tuple[bool, str]:
    if not num:
        return False, "Phone number is required"
    sanitized = num.replace(" ", "").replace("-", "")
    if not sanitized.startswith("+250"):
        return False, "Phone number must start with +250 (Rwanda country code)"
    if len(sanitized) != 13:
        return False, "Phone number must be 13 characters (+250 followed by 9 digits)"
    if sanitized[4] != '7':
        return False, "Rwanda mobile numbers must start with 7 after country code"
    if sanitized[5] not in ['2', '3', '8', '9']:
        return False, "Invalid mobile operator prefix. Valid prefixes: 72, 73, 78, 79"
    if not sanitized[4:].isdigit():
        return False, "Phone number must contain only digits after country code"
    return True, "Valid Rwanda phone number"

def verify_identity_detailed(doc: str) -> Tuple[bool, str]:
    if not doc:
        return False, "National ID is required"
    sanitized = doc.replace(" ", "").replace("-", "")
    if not sanitized.isdigit():
        return False, "National ID must contain only numeric digits"
    if len(sanitized) != 16:
        return False, f"National ID must be exactly 16 digits. Got {len(sanitized)} digits"
    if not sanitized.startswith('1'):
        return False, "Invalid NID format. Must start with 1 (post-2008 format)"
    birth_yr = sanitized[1:5]
    try:
        yr = int(birth_yr)
        curr_yr = datetime.now().year
        if yr < 1900 or yr > curr_yr:
            return False, f"Invalid birth year: {yr}"
    except ValueError:
        return False, "Invalid birth year format in NID"
    return True, "Valid Rwanda National ID"

def prettify_mobile(num: str) -> str:
    sanitized = re.sub(r'[^\d+]', '', num)
    if sanitized.startswith('0') and len(sanitized) == 10:
        sanitized = '+250' + sanitized[1:]
    if not sanitized.startswith('+') and len(sanitized) == 12:
        sanitized = '+' + sanitized
    if len(sanitized) == 13 and sanitized.startswith('+250'):
        return f"{sanitized[:4]} {sanitized[4:7]} {sanitized[7:10]} {sanitized[10:]}"
    return num

def prettify_identity(doc: str) -> str:
    sanitized = re.sub(r'\D', '', doc)
    if len(sanitized) == 16:
        return f"{sanitized[0]} {sanitized[1:5]} {sanitized[5:9]} {sanitized[9:13]} {sanitized[13:]}"
    return doc

def django_validate_rwanda_phone(val: str) -> None:
    ok, msg = verify_mobile_detailed(val)
    if not ok:
        raise ValidationError(msg)

def django_validate_rwanda_nid(val: str) -> None:
    ok, msg = verify_identity_detailed(val)
    if not ok:
        raise ValidationError(msg)

def get_nid_validation_response(doc: str) -> Dict[str, Any]:
    ok, msg = verify_identity_detailed(doc)
    if ok:
        return {"valid": True, "nid": prettify_identity(doc), "message": "Valid Rwanda National ID"}
    return {"valid": False, "error": msg}

def get_phone_validation_response(num: str) -> Dict[str, Any]:
    ok, msg = verify_mobile_detailed(num)
    if ok:
        return {"valid": True, "phone": prettify_mobile(num), "message": "Valid Rwanda phone number"}
    return {"valid": False, "error": msg}
