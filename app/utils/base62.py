"""
Utilities for base62 encoding and decoding.

Base62 encoding converts a positive integer into a string consisting of
alphanumeric characters (0–9, a–z, A–Z).  It is commonly used in URL
shorteners to generate compact, human‑readable slugs.  Decoding performs the
inverse operation.
"""

from string import digits, ascii_lowercase, ascii_uppercase
from typing import Iterable


_ALPHABET: str = digits + ascii_lowercase + ascii_uppercase
_BASE: int = len(_ALPHABET)


def encode(number: int) -> str:
    """Encode a non‑negative integer into a base62 string.

    Args:
        number: The integer to encode.  Must be >= 0.

    Returns:
        A base62 string representation of the number.  Leading zeros are
        suppressed unless the number itself is zero.
    """
    if number < 0:
        raise ValueError("number must be non‑negative")
    if number == 0:
        return _ALPHABET[0]
    result = []
    n = number
    while n > 0:
        n, rem = divmod(n, _BASE)
        result.append(_ALPHABET[rem])
    return ''.join(reversed(result))


def decode(encoded: str) -> int:
    """Decode a base62 string back into a non‑negative integer.

    Args:
        encoded: The base62 string to decode.

    Returns:
        The decoded integer.
    """
    if not encoded:
        raise ValueError("encoded string must not be empty")
    number = 0
    for char in encoded:
        try:
            value = _ALPHABET.index(char)
        except ValueError:
            raise ValueError(f"invalid base62 character: {char}") from None
        number = number * _BASE + value
    return number