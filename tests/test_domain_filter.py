from url_shortener.app.utils import domain_filter


def test_extract_domain():
    assert domain_filter.extract_domain("https://www.example.com/foo") == "example.com"
    assert domain_filter.extract_domain("https://sub.subdomain.test.example.com") == "example.com"
    assert domain_filter.extract_domain("http://localhost:8000") == "localhost"


def test_is_blocked():
    # Using the default BLOCKED_DOMAINS from the module
    assert domain_filter.is_blocked("http://malware.test/path") is True
    assert domain_filter.is_blocked("http://good.test/path") is False