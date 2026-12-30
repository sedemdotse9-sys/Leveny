"""Turns a Leveny page or stylesheet into the single (phone-style) layout.

Used once to convert the existing files, and by generator.py so that new and
edited pages come out the same way. Safe to run twice on the same text.
"""
import re

_TOUCH = r"(?:,\s*screen and \(orientation: landscape\) and \(max-height: 1024px\) and \(pointer: coarse\))?"
_PHONE_QUERY = re.compile(r"@media\s+(?:screen and\s+)?\(max-width:\s*1024px\)" + _TOUCH + r"\s*\{")
_SMALL_QUERY = re.compile(r"@media\s+screen and\s+\(max-width:\s*768px\)\s*\{")
_DESKTOP_QUERY = re.compile(r"@media\s+screen and\s+\(min-width:\s*1025px\)[^{]*\{")
_PAGE_BACKGROUND = re.compile(r"[ \t]*background:\s*url\([^)]*images/backgrounds/[^)]*\)[^;}]*;[ \t]*\r?\n?")


def _drop_blocks(css, query):
    while True:
        found = query.search(css)
        if not found:
            return css
        depth, i = 1, found.end()
        while depth and i < len(css):
            depth += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        css = css[:found.start()] + css[i:]


def unify_css(css, widen_small=False):
    css = _drop_blocks(css, _DESKTOP_QUERY)
    css = _PHONE_QUERY.sub("@media screen {", css)
    if widen_small:
        css = _SMALL_QUERY.sub("@media screen {", css)
    return _PAGE_BACKGROUND.sub("", css)


def unify_html(html, prefix="../", widen_small=False):
    # old desktop markup
    for pattern in (r"<header\b.*?</header>\s*",
                    r'<main class="(?:movie-page|request-container)".*?</main>\s*',
                    r'<footer class="copyright">.*?</footer>\s*',
                    r"<!-- =+\s*DESKTOP LAYOUT\s*=+ -->\s*"):
        html = re.sub(pattern, "", html, flags=re.S)
    html = re.sub(r"(<style[^>]*>)(.*?)(</style>)",
                  lambda m: m[1] + unify_css(m[2], widen_small) + m[3], html, flags=re.S)
    # the phone scripts now run at every width
    html = re.sub(r"function __isMobileViewport\(\) \{.*?\(pointer: coarse\)'\)\.matches\);\s*\}",
                  "function __isMobileViewport() {\n  return true;\n}", html, flags=re.S)
    if "css/unified.css" not in html:
        html = html.replace("</head>", f'<link href="{prefix}css/unified.css" rel="stylesheet"/>\n</head>', 1)
    return html
