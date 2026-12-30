"""Leveny layout fixes. Put this next to index.html and run:  python apply_fixes.py

1. Search results float over the slideshow instead of pushing it down.
2. No page shift when the Genres panel opens.
3. 5 movies per row on desktop, 3 on phones.
4. Darker unselected page numbers in light mode.
Safe to run more than once.
"""
import os, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
MARK = "/* === layout fixes 1 === */"

CSS = MARK + r'''
/* keep the scrollbar's space, so opening Genres doesn't shift the page */
html { scrollbar-gutter: stable; }

/* search results overlap the content below */
body #mobileSearchResults {
    position: absolute; left: 0; right: 0; margin: -6px auto 0;
    box-sizing: border-box; width: calc(100% - 24px); max-width: 1100px;
}

/* darker page numbers in light mode */
body:not(.dark-mode) .mob-page-btn:not(.active),
body:not(.dark-mode) .gr-page-btn:not(.active) {
    color: #111 !important; border-color: rgba(0,0,0,0.35) !important;
}

/* 3 per row on phones and tablets */
body #mobileMoviesSection, body #mobileGenreGrid, body #grGrid, body #mobRelatedGrid {
    grid-template-columns: repeat(3, minmax(0, 1fr)) !important; gap: 8px;
}
@media screen and (max-width: 1024px) {
    body .mob-card-info, body .mob-related-card-info, body .gr-card-info { padding: 6px 6px 8px; }
    body .mob-card-title, body .mob-related-card-title, body .gr-card-title { font-size: 11px; }
    /* Movie / Series tag goes under the title so the title has room */
    body .mob-card-title.mob-card-title-flex { flex-direction: column; align-items: flex-start; }
    body .mob-card-title-name { max-width: 100%; }
    body .mob-card-title .type-tag, body .mob-card-title .leveny-tag-stack { margin-left: 0; }
}

/* 5 per row on desktop */
@media screen and (min-width: 1025px) {
    body #mobileMoviesSection, body #mobileGenreGrid, body #grGrid, body #mobRelatedGrid {
        grid-template-columns: repeat(5, minmax(0, 1fr)) !important; gap: 16px;
    }
}
'''

# (file, old text, new text): page sizes that fill whole rows
EDITS = [
    ("js/mobile.js", "const PAGE_SIZE = 24;",
     "const PAGE_SIZE = window.innerWidth >= 1025 ? 25 : 24;"),
    ("genre-results.html", "const PAGE_SIZE = 18;",
     "const PAGE_SIZE = window.innerWidth >= 1025 ? 20 : 18;"),
    ("js/related.js", "const MOBILE_RELATED_COUNT = 4;",
     "const MOBILE_RELATED_COUNT = window.innerWidth >= 1025 ? 5 : 6;"),
]


def read(name):
    with open(os.path.join(ROOT, name), "rb") as fh:
        return fh.read().decode("utf-8")


def write(name, text):
    with open(os.path.join(ROOT, name), "wb") as fh:
        fh.write(text.encode("utf-8"))


changes, problems = {}, []
for name, old, new in EDITS + [("css/unified.css", None, None)]:
    if not os.path.isfile(os.path.join(ROOT, name)):
        problems.append(name + " not found")
        continue
    text = read(name)
    if old is None:
        if MARK not in text:
            changes[name] = text.rstrip() + "\n\n" + CSS
    elif new not in text:
        if old in text:
            changes[name] = text.replace(old, new, 1)
        else:
            problems.append(f"{name}: could not find '{old}'")

if problems:
    sys.exit("Nothing was changed:\n  " + "\n  ".join(problems))
for name, text in changes.items():
    write(name, text)
    print("updated", name)
print("Done." if changes else "Already applied, nothing to do.")
