import re
from typing import Optional


def validate_sku(sku: str) -> tuple[bool, Optional[str]]:
    """Validate SKU format."""
    if not sku:
        return False, "SKU is required"

    if len(sku) > 100:
        return False, "SKU must be 100 characters or less"

    # Allow alphanumeric, hyphens, underscores
    if not re.match(r'^[A-Za-z0-9_-]+$', sku):
        return False, "SKU can only contain letters, numbers, hyphens, and underscores"

    return True, None


def validate_barcode(barcode: Optional[str]) -> tuple[bool, Optional[str]]:
    """Validate barcode format (EAN-13, UPC-A, etc.)."""
    if not barcode:
        return True, None

    # Remove spaces and hyphens
    clean = barcode.replace(" ", "").replace("-", "")

    # Check if all digits
    if not clean.isdigit():
        return False, "Barcode must contain only digits"

    # Common barcode lengths
    valid_lengths = [8, 12, 13, 14]  # EAN-8, UPC-A, EAN-13, GTIN-14
    if len(clean) not in valid_lengths:
        return False, f"Barcode must be {', '.join(map(str, valid_lengths))} digits"

    # Basic checksum validation for EAN-13/UPC-A
    if len(clean) in [12, 13]:
        if not _validate_ean_checksum(clean):
            return False, "Invalid barcode checksum"

    return True, None


def _validate_ean_checksum(code: str) -> bool:
    """Validate EAN-13/UPC-A checksum."""
    try:
        digits = [int(d) for d in code]
        check_digit = digits[-1]
        data_digits = digits[:-1]

        # Calculate checksum
        total = 0
        for i, digit in enumerate(data_digits):
            if i % 2 == 0:  # Odd position (1-indexed)
                total += digit
            else:  # Even position
                total += digit * 3

        calculated_check = (10 - (total % 10)) % 10
        return calculated_check == check_digit
    except Exception:
        return False


def validate_email(email: str) -> tuple[bool, Optional[str]]:
    """Validate email format."""
    if not email:
        return True, None  # Optional field

    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, "Invalid email format"

    return True, None


def validate_currency(currency: str) -> tuple[bool, Optional[str]]:
    """Validate ISO 4217 currency code."""
    if not currency:
        return False, "Currency is required"

    if len(currency) != 3:
        return False, "Currency must be 3 characters (ISO 4217)"

    if not currency.isalpha():
        return False, "Currency must contain only letters"

    return True, None