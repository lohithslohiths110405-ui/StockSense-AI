"""Mobile number normalization helpers."""


def normalize_mobile_number(value: str) -> str:
    """Return a formatting-independent mobile number or raise for invalid input."""

    value = value.strip()
    if (
        not value
        or value.count("+") > 1
        or ("+" in value and not value.startswith("+"))
        or any(character not in "+0123456789 ().-" for character in value)
    ):
        raise ValueError("Enter a valid mobile number.")

    digits = "".join(character for character in value if character in "0123456789")
    if digits.startswith("00"):
        digits = digits[2:]
    if not 7 <= len(digits) <= 15:
        raise ValueError("Mobile number must contain 7 to 15 digits.")
    return digits
