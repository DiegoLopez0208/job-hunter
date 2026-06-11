import html
import re

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def clean_html_description(raw: str, limit: int = 500) -> str:
    """API descriptions arrive as HTML, often entity-escaped (&lt;div&gt;).
    Unescape twice (Greenhouse double-escapes), strip tags, collapse whitespace."""
    if not raw:
        return ""
    text = html.unescape(html.unescape(raw))
    text = _TAG_RE.sub(" ", text)
    text = _WS_RE.sub(" ", text).strip()
    return text[:limit]
