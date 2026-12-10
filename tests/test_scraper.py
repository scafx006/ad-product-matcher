import pytest

pytest.importorskip("httpx")

from app.scraper import extract_product_image_url  # noqa: E402

PAGE = "https://shop.example.com/products/widget"


def test_prefers_og_image():
    html = """
    <html><head>
      <meta name="twitter:image" content="https://cdn.example.com/tw.jpg">
      <meta property="og:image" content="https://cdn.example.com/og.jpg">
    </head><body><img src="/body.jpg"></body></html>
    """
    assert extract_product_image_url(html, PAGE) == "https://cdn.example.com/og.jpg"


def test_falls_back_to_twitter_image():
    html = '<meta name="twitter:image" content="https://cdn.example.com/tw.jpg"><img src="/a.jpg">'
    assert extract_product_image_url(html, PAGE) == "https://cdn.example.com/tw.jpg"


def test_falls_back_to_first_img_and_resolves_relative_url():
    html = '<body><img src="/images/widget.png"><img src="/second.png"></body>'
    assert extract_product_image_url(html, PAGE) == "https://shop.example.com/images/widget.png"


def test_relative_og_image_is_resolved():
    html = '<meta property="og:image" content="//cdn.example.com/og.jpg">'
    assert extract_product_image_url(html, PAGE) == "https://cdn.example.com/og.jpg"


def test_returns_none_without_images():
    assert extract_product_image_url("<html><body><p>No images</p></body></html>", PAGE) is None
