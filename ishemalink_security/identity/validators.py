import re
import random
from typing import Tuple
from datetime import datetime


def check_rw_identity(nid: str) -> Tuple[bool, str]:
    """Validate Rwanda National ID format."""
    if not nid:
        return False, "National ID is required"
    
    clean_nid = re.sub(r'[\s\-]', '', nid)
    
    if not clean_nid.isdigit():
        return False, "National ID must contain only numeric digits"
    
    if len(clean_nid) != 16:
        return False, f"National ID must be exactly 16 digits. Got {len(clean_nid)} digits"
    
    if not clean_nid.startswith('1'):
        return False, "Invalid NID format. Must start with 1 (post-2008 format)"
    
    birth_year = clean_nid[1:5]
    try:
        year = int(birth_year)
        current_year = datetime.now().year
        if year < 1900 or year > current_year:
            return False, f"Invalid birth year: {year}"
    except ValueError:
        return False, "Invalid birth year format"
    
    return True, "Valid Rwanda National ID"


def validate_nid_with_birth_year(nid: str, birth_year: int) -> Tuple[bool, str]:
    """Validate NID and cross-check with provided birth year."""
    is_valid, error_msg = check_rw_identity(nid)
    if not is_valid:
        return False, error_msg
    
    clean_nid = re.sub(r'[\s\-]', '', nid)
    nid_birth_year = int(clean_nid[1:5])
    
    if abs(nid_birth_year - birth_year) > 1:
        return False, f"Birth year mismatch: NID shows {nid_birth_year}, provided {birth_year}"
    
    return True, "Valid NID with matching birth year"


def check_rw_mobile(phone: str) -> Tuple[bool, str]:
    """Validate Rwanda phone number format."""
    if not phone:
        return False, "Phone number is required"
    
    clean_phone = re.sub(r'[\s\-]', '', phone)
    
    if not clean_phone.startswith('+250'):
        return False, "Phone number must start with +250 (Rwanda country code)"
    
    if len(clean_phone) != 13:
        return False, "Phone number must be 13 characters (+250 followed by 9 digits)"
    
    if clean_phone[4] != '7':
        return False, "Rwanda mobile numbers must start with 7 after country code"
    
    if clean_phone[5] not in ['2', '3', '8', '9']:
        return False, "Invalid mobile operator prefix. Valid prefixes: 72, 73, 78, 79"
    
    if not clean_phone[4:].isdigit():
        return False, "Phone number must contain only digits after country code"
    
    return True, "Valid Rwanda phone number"


def prettify_mobile(phone: str) -> str:
    """Format Rwanda phone number for display."""
    clean = re.sub(r'[^\d+]', '', phone)
    if clean.startswith('0') and len(clean) == 10:
        clean = '+250' + clean[1:]
    if not clean.startswith('+') and len(clean) == 12:
        clean = '+' + clean
    if len(clean) == 13 and clean.startswith('+250'):
        return f"{clean[:4]} {clean[4:7]} {clean[7:10]} {clean[10:]}"
    return phone


def prettify_identity(nid: str) -> str:
    """Format Rwanda NID for display."""
    clean = re.sub(r'\D', '', nid)
    if len(clean) == 16:
        return f"{clean[:4]} {clean[4:8]} {clean[8:12]} {clean[12:]}"
    return nid


def generate_otp(length: int = 6) -> str:
    """Generate random OTP code."""
    return ''.join([str(random.randint(0, 9)) for _ in range(length)])