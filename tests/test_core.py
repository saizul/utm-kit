import pytest

from utm_kit import UtmError, build, normalize_value, parse, strip, validate

BASE = "https://example.com/pricing"


def test_build_basic():
    u = build(BASE, "newsletter", "email", "Spring Sale")
    assert (
        u
        == "https://example.com/pricing?utm_source=newsletter&utm_medium=email&utm_campaign=spring-sale"
    )


def test_build_keeps_other_params_and_replaces_utm():
    u = build("https://example.com/?ref=1&utm_source=old", "fb", "social", "x")
    assert u.startswith("https://example.com/?ref=1&")
    assert "utm_source=old" not in u
    assert parse(u)["utm_source"] == "fb"


def test_build_optional_fields():
    u = build(BASE, "google", "cpc", "brand", term="ai agent", content="ad-a", campaign_id="42")
    p = parse(u)
    assert p["utm_term"] == "ai-agent"
    assert p["utm_content"] == "ad-a"
    assert p["utm_id"] == "42"


def test_build_keep_case():
    u = build(BASE, "Google", "cpc", "Brand", normalize=False)
    assert parse(u)["utm_source"] == "Google"


def test_build_adds_root_path():
    assert build("https://example.com", "a", "email", "c").startswith("https://example.com/?")


def test_build_keeps_fragment():
    assert build(BASE + "#plans", "a", "email", "c").endswith("#plans")


@pytest.mark.parametrize("field", ["source", "medium", "campaign"])
def test_build_required_empty(field):
    kw = {"source": "a", "medium": "email", "campaign": "c"}
    kw[field] = "   "
    with pytest.raises(UtmError):
        build(BASE, **kw)


def test_build_empty_optional_ignored():
    assert "utm_term" not in build(BASE, "a", "email", "c", term="  ")


@pytest.mark.parametrize("bad", ["", "  ", "example.com", "ftp://x.org/a", "/relative"])
def test_bad_urls(bad):
    with pytest.raises(UtmError):
        parse(bad)


def test_normalize_value():
    assert normalize_value("  Black  Friday Sale ") == "black-friday-sale"
    assert normalize_value("a - b") == "a-b"


def test_parse_only_utm():
    assert parse("https://example.com/?a=1&utm_medium=email") == {"utm_medium": "email"}


def test_parse_encoded_spaces():
    assert parse("https://example.com/?utm_campaign=spring%20sale")["utm_campaign"] == "spring sale"


def test_strip_all():
    u = "https://example.com/p?id=7&utm_source=x&gclid=abc&fbclid=def#top"
    assert strip(u) == "https://example.com/p?id=7#top"


def test_strip_keep_utm():
    u = "https://example.com/p?utm_source=x&gclid=abc"
    assert strip(u, utm=False) == "https://example.com/p?utm_source=x"


def test_strip_keep_click_ids():
    u = "https://example.com/p?utm_source=x&gclid=abc"
    assert strip(u, click_ids=False) == "https://example.com/p?gclid=abc"


def test_strip_extra():
    assert strip("https://example.com/?ref=tw&a=1", extra=("ref",)) == "https://example.com/?a=1"


def test_strip_no_query():
    assert strip(BASE) == BASE


def test_validate_good():
    r = validate(build(BASE, "newsletter", "email", "launch"))
    assert r.ok and r.issues == []


def test_validate_missing_required():
    r = validate("https://example.com/?utm_source=x")
    keys = {i.key for i in r.issues if i.level == "error"}
    assert keys == {"utm_medium", "utm_campaign"}
    assert not r.ok


def test_validate_uppercase_key():
    r = validate("https://example.com/?UTM_SOURCE=x&utm_medium=email&utm_campaign=c")
    assert any(i.key == "UTM_SOURCE" and i.level == "error" for i in r.issues)


def test_validate_duplicate():
    r = validate("https://example.com/?utm_source=a&utm_source=b&utm_medium=email&utm_campaign=c")
    assert any("2 times" in i.message for i in r.issues)


def test_validate_typo_key():
    r = validate("https://example.com/?utm_sorce=a&utm_source=a&utm_medium=email&utm_campaign=c")
    assert any(i.key == "utm_sorce" and i.level == "warning" for i in r.issues)


def test_validate_capitals_and_spaces():
    r = validate("https://example.com/?utm_source=Face%20Book&utm_medium=social&utm_campaign=c")
    msgs = " ".join(i.message for i in r.issues)
    assert "capitals" in msgs and "spaces" in msgs
    assert r.ok


def test_validate_unknown_medium():
    r = validate("https://example.com/?utm_source=a&utm_medium=whatsappgroup&utm_campaign=c")
    assert any(i.key == "utm_medium" for i in r.issues)


def test_validate_click_id_warning():
    r = validate(build(BASE, "a", "email", "c") + "&fbclid=zzz")
    assert any(i.key == "fbclid" for i in r.issues)


def test_validate_fragment_utm():
    r = validate("https://example.com/#utm_source=a")
    assert any(i.key == "fragment" for i in r.issues)


def test_validate_http_warning():
    r = validate("http://example.com/?utm_source=a&utm_medium=email&utm_campaign=c")
    assert any(i.key == "url" for i in r.issues)
    assert r.ok


def test_report_as_dict():
    d = validate("https://example.com/?utm_source=a").as_dict()
    assert d["ok"] is False and isinstance(d["issues"], list)


def test_strip_matomo_and_piwik():
    u = "https://example.com/?mtm_campaign=x&pk_kwd=y&page=2"
    assert strip(u) == "https://example.com/?page=2"
    assert strip(u, utm=False) == u


def test_allow_lists():
    url = "https://example.com/?utm_source=fb&utm_medium=social&utm_campaign=c"
    assert validate(url, allowed_sources=("facebook",)).ok is False
    assert validate(url, allowed_sources=("FB",), allowed_mediums=("social",)).ok is True
