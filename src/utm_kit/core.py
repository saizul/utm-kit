"""Build, parse, validate and strip campaign tracking parameters."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import SplitResult, parse_qsl, urlencode, urlsplit, urlunsplit

UTM_KEYS = ("utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "utm_id")
REQUIRED = ("utm_source", "utm_medium", "utm_campaign")
# Matomo (mtm_) and legacy Piwik (pk_) campaign parameters, removed together with UTM tags.
OTHER_CAMPAIGN_PREFIXES = ("mtm_", "pk_")
CLICK_IDS = (
    "gclid",
    "gbraid",
    "wbraid",
    "dclid",
    "fbclid",
    "msclkid",
    "ttclid",
    "twclid",
    "li_fat_id",
    "yclid",
    "mc_cid",
    "mc_eid",
    "_hsenc",
    "_hsmi",
    "igshid",
)
# Default channel groupings recognise these mediums; anything else lands in "Unassigned"/"Other".
KNOWN_MEDIUMS = (
    "cpc",
    "ppc",
    "paid",
    "paidsearch",
    "display",
    "banner",
    "cpm",
    "email",
    "social",
    "paid_social",
    "organic",
    "referral",
    "affiliate",
    "video",
    "sms",
    "push",
    "qr",
    "print",
    "audio",
)

_VALUE_OK = re.compile(r"^[a-z0-9][a-z0-9._\-]*$")


class UtmError(ValueError):
    """Raised for an unusable URL or campaign value."""


@dataclass
class Issue:
    level: str  # "error" | "warning"
    key: str
    message: str

    def __str__(self) -> str:
        return f"{self.level}: {self.key}: {self.message}"


@dataclass
class Report:
    url: str
    params: dict[str, str] = field(default_factory=dict)
    issues: list[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(i.level == "error" for i in self.issues)

    def as_dict(self) -> dict[str, object]:
        return {
            "url": self.url,
            "ok": self.ok,
            "params": self.params,
            "issues": [i.__dict__ for i in self.issues],
        }


def _split(url: str) -> SplitResult:
    if not url or not url.strip():
        raise UtmError("empty URL")
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise UtmError(f"not an absolute http(s) URL: {url!r}")
    return parts


def normalize_value(value: str) -> str:
    """Lowercase, trim and turn spaces into hyphens: 'Spring Sale ' -> 'spring-sale'."""
    v = re.sub(r"\s+", "-", value.strip().lower())
    return re.sub(r"-{2,}", "-", v)


def build(
    url: str,
    source: str,
    medium: str,
    campaign: str,
    term: str | None = None,
    content: str | None = None,
    campaign_id: str | None = None,
    normalize: bool = True,
) -> str:
    """Return ``url`` with UTM parameters set (existing UTM values are replaced)."""
    parts = _split(url)
    values = {
        "utm_source": source,
        "utm_medium": medium,
        "utm_campaign": campaign,
        "utm_term": term,
        "utm_content": content,
        "utm_id": campaign_id,
    }
    clean: dict[str, str] = {}
    for k, v in values.items():
        if v is None:
            continue
        v = normalize_value(v) if normalize else v.strip()
        if not v:
            if k in REQUIRED:
                raise UtmError(f"{k} must not be empty")
            continue
        clean[k] = v
    kept = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k not in UTM_KEYS]
    query = urlencode(kept + list(clean.items()))
    return urlunsplit((parts.scheme, parts.netloc, parts.path or "/", query, parts.fragment))


def parse(url: str) -> dict[str, str]:
    """Return the UTM parameters present in ``url`` (last value wins)."""
    parts = _split(url)
    return {k: v for k, v in parse_qsl(parts.query, keep_blank_values=True) if k in UTM_KEYS}


def strip(url: str, click_ids: bool = True, utm: bool = True, extra: tuple[str, ...] = ()) -> str:
    """Remove tracking parameters, keeping every other query parameter in order."""
    parts = _split(url)
    drop: set[str] = set(extra)
    if utm:
        drop.update(UTM_KEYS)
    if click_ids:
        drop.update(CLICK_IDS)
    kept = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if k not in drop and not (utm and k.startswith(OTHER_CAMPAIGN_PREFIXES))
    ]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(kept), parts.fragment))


def validate(
    url: str,
    allowed_sources: tuple[str, ...] = (),
    allowed_mediums: tuple[str, ...] = (),
) -> Report:
    """Check a tagged URL for problems that break or fragment campaign reports."""
    parts = _split(url)
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    rep = Report(url=url)
    seen: dict[str, int] = {}
    for k, v in pairs:
        lk = k.lower()
        if lk.startswith("utm_"):
            seen[lk] = seen.get(lk, 0) + 1
            if k != lk:
                rep.issues.append(Issue("error", k, "UTM keys are case sensitive; use lowercase"))
            elif lk not in UTM_KEYS:
                rep.issues.append(Issue("warning", k, "unknown utm_ parameter; check for a typo"))
            rep.params[lk] = v
        if k in CLICK_IDS:
            rep.issues.append(
                Issue("warning", k, "click ID in a shared link; strip it before publishing")
            )
    for k, n in seen.items():
        if n > 1:
            rep.issues.append(Issue("error", k, f"appears {n} times; analytics keeps only one"))
    for k in REQUIRED:
        if not rep.params.get(k):
            rep.issues.append(
                Issue("error", k, "missing (source, medium and campaign are required)")
            )
    for k, v in rep.params.items():
        if not v:
            continue
        if v != v.lower():
            rep.issues.append(Issue("warning", k, f"{v!r} has capitals; values are case sensitive"))
        if " " in v or "+" in v:
            rep.issues.append(Issue("warning", k, "contains spaces; use hyphens"))
        elif not _VALUE_OK.match(v.lower()):
            rep.issues.append(Issue("warning", k, f"{v!r} has unusual characters"))
    for key, allowed in (("utm_source", allowed_sources), ("utm_medium", allowed_mediums)):
        val = rep.params.get(key, "")
        if allowed and val and val.lower() not in {a.lower() for a in allowed}:
            rep.issues.append(Issue("error", key, f"{val!r} is not in the allowed list"))
    med = rep.params.get("utm_medium", "").lower()
    if med and med not in KNOWN_MEDIUMS:
        rep.issues.append(
            Issue(
                "warning",
                "utm_medium",
                f"{med!r} is not a standard medium; reports may group it as Other",
            )
        )
    if parts.fragment and "utm_" in parts.fragment:
        rep.issues.append(
            Issue("error", "fragment", "UTM parameters after # are not sent to the server")
        )
    if parts.scheme == "http":
        rep.issues.append(
            Issue("warning", "url", "http link; a redirect to https may drop parameters")
        )
    return rep
