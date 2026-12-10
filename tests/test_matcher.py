from app.matcher import DEFAULT_THRESHOLD, best_match, dhash, similarity


def test_hash_is_16_hex_chars(image_bytes):
    h = dhash(image_bytes())
    assert len(h) == 16
    int(h, 16)


def test_same_image_resized_and_recompressed_still_matches(image_bytes):
    original = dhash(image_bytes(seed=1, size=512))
    competitor_copy = dhash(image_bytes(seed=1, size=180, fmt="JPEG"))
    assert similarity(original, competitor_copy) >= DEFAULT_THRESHOLD


def test_different_products_do_not_match(image_bytes):
    a = dhash(image_bytes(seed=1))
    b = dhash(image_bytes(seed=4))
    assert similarity(a, b) < DEFAULT_THRESHOLD


def test_similarity_bounds():
    assert similarity("0" * 16, "0" * 16) == 1.0
    assert similarity("0" * 16, "f" * 16) == 0.0


def test_best_match_picks_highest_score_above_threshold():
    target = "ffffffffffffffff"
    catalog = [
        (1, "fffffffffffffff0"),  # 4 bits off -> 0.9375
        (2, "ffffffffffffffff"),  # exact -> 1.0
        (3, "0000000000000000"),  # far
    ]
    result = best_match(target, catalog)
    assert result is not None
    assert result.product_id == 2
    assert result.score == 1.0


def test_best_match_returns_none_when_nothing_is_close():
    assert best_match("ffffffffffffffff", [(1, "0000000000000000")]) is None


def test_best_match_empty_catalog():
    assert best_match("ffffffffffffffff", []) is None
