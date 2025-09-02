from url_shortener.app.utils import base62


def test_base62_encode_decode():
    # Test a range of numbers including edge cases
    test_numbers = [0, 1, 10, 61, 62, 12345, 987654321]
    for num in test_numbers:
        encoded = base62.encode(num)
        decoded = base62.decode(encoded)
        assert decoded == num, f"Failed round‑trip for {num}: {encoded} -> {decoded}"


def test_base62_invalid_decode():
    import pytest
    with pytest.raises(ValueError):
        base62.decode("")
    with pytest.raises(ValueError):
        base62.decode("!")