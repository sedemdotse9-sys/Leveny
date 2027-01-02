"""Leveny generator + site tweaks.

Put this file in the ROOT of the Leveny repo (next to index.html) and run:

    python apply_generator_tweaks.py

What it does:

1. Colour transition
   - The generator's form (templates/form.html) fades its background
     slowly (1.6s, soft ease-in-out) as the slideshow colours change.
   - Any site stylesheet linked from a movie or series page that is missing
     the fade gets it added to its mobile body rule.
   - Generated pages already include it (CSS_TEMPLATE in generator.py).
   - The generator form gets the homepage's slideshow colour cycle: every
     15 seconds the accent changes and, in light mode, the page background
     takes that slide's soft colour. The seven colours are read from
     js/mobile.js so they always match the homepage.

2. Backgrounds removed from the generator
   - No "Background filename" field in the movie or series form.
   - app.py no longer reads, validates or passes background_file.
   - Generated page CSS no longer uses a background image on desktop.
   - New movies.js entries and series records no longer get a background key.
   - js/related.js falls back to the poster when a movie has no background,
     so related cards on desktop still show an image.

5. Title lookup (saves typing)
   - A "Look up IMDb details" button next to the title fills in the IMDb ID,
     full plot summary, year, runtime and genre from OMDb (omdbapi.com).
     The genre is matched to the site's genres; superhero has no OMDb match,
     so pick that one yourself.
   - Works for movies and series. Type "Title (2026)" to pick a specific year.
   - Needs a free OMDb key in omdb_key.txt next to app.py (or the
     OMDB_API_KEY environment variable). omdb_key.txt is added to .gitignore.

6. Discover number removed
   - The homepage no longer uses the discover number (the old slide rows are
     gone), so the field is removed from both forms, from app.py, from the
     generator, and from the discover lines in js/movies.js.

7. Desktop fixes
   - No stretch past the top or bottom of the page when dragging (desktop).
   - Desktop Genres slide-up uses the slideshow accent colour, not lavender.
   - The generator form's colour changes fade smoothly, like the homepage.

Safe to run more than once. If a file doesn't match what it expects, the
script stops and changes nothing.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
TRANSITION_LINE = "transition: background-color 1s ease, color 0.4s ease;"

changes = {}   # name -> new text
problems = []


def read(name):
    if name in changes:
        return changes[name]
    path = os.path.join(ROOT, name)
    if not os.path.isfile(path):
        problems.append(f"{name} not found")
        return None
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def edit(name, old, new, expect=1, regex=False, done=None):
    """Replace `old` with `new` in `name`.

    expect: how many matches are expected.
    done:   text that proves the change is already in place. If `old` isn't
            found and `done` is present (or done is None, meaning this is a
            pure removal), the edit counts as already applied.
    """
    text = read(name)
    if text is None:
        return
    if regex:
        found = len(re.findall(old, text, flags=re.S))
    else:
        found = text.count(old)

    if found == expect:
        if regex:
            changes[name] = re.sub(old, new, text, flags=re.S)
        else:
            changes[name] = text.replace(old, new)
    elif found == 0:
        if done is not None and done not in text:
            problems.append(f"{name}: could not find text to change: {old[:70]!r}")
    else:
        problems.append(f"{name}: expected {expect} match(es), found {found}: {old[:70]!r}")


# ---------------------------------------------------------------------------
# 1 + 2. Generator interface: templates/form.html
# ---------------------------------------------------------------------------
FORM = "templates/form.html"

# Colour transition: slow, soft fade for the background (1.6s) and text (0.6s)
SMOOTH_LINE = "transition: background-color 1.6s cubic-bezier(0.45, 0, 0.55, 1), color 0.6s ease;"
# If an earlier run already set the 1s version, soften it (first),
# otherwise replace the original 0.4s line.
edit(FORM,
     "    transition: background-color 1s ease, color 0.4s ease;",
     "    " + SMOOTH_LINE)
edit(FORM,
     "    transition: background-color .4s, color .4s;",
     "    " + SMOOTH_LINE,
     done=SMOOTH_LINE)

# Remove the Background filename field (movie and series forms)
edit(FORM,
     r'\n[ \t]*<div class="field">\s*<label>Background filename</label>\s*'
     r'<input[^>]*name="background_file"[^>]*>\s*'
     r'<div class="hint">images/backgrounds/[^<]*</div>\s*</div>',
     "",
     expect=2, regex=True, done=None)

# JS: stop auto-filling / tracking the background filename
edit(FORM,
     "  // Auto-generate html/poster/background filenames from the title,",
     "  // Auto-generate html/poster filenames from the title,",
     done="  // Auto-generate html/poster filenames from the title,")
edit(FORM,
     "  //     -> around_the_world_in_80_days_backg.jpg\n",
     "", done=None)
edit(FORM,
     "  const bgField     = document.getElementById('backgroundFilename');\n",
     "", done=None)
edit(FORM,
     "  const dirty = { html: false, poster: false, background: false };",
     "  const dirty = { html: false, poster: false };",
     done="  const dirty = { html: false, poster: false };")
edit(FORM,
     "  bgField.addEventListener('input', () => { dirty.background = true; });\n",
     "", done=None)
edit(FORM,
     "    if (!dirty.background) bgField.value = slug + '_backg.jpg';\n",
     "", done=None)
edit(FORM,
     "'Genre, poster and background stay as they are.'",
     "'Genre and poster stay as they are.'",
     done="'Genre and poster stay as they are.'")

# ---------------------------------------------------------------------------
# 2. app.py: stop reading / validating / passing background_file
# ---------------------------------------------------------------------------
APP = "app.py"
edit(APP,
     r'    background_file = f\.get\("background_file", ""\)\.strip\(\)\n',
     "", expect=2, regex=True, done=None)
edit(APP,
     r'    if not background_file:\n'
     r'        errors\.append\("Background filename is required \(even if the image isn\'t ready yet\)\."\)\n',
     "", expect=2, regex=True, done=None)
edit(APP,
     r'        "background_file": background_file,\n'
     r'        "background_path": f"images/backgrounds/\{background_file\}",\n',
     "", expect=2, regex=True, done=None)

# ---------------------------------------------------------------------------
# 2. generator.py: page CSS, movies.js entries, series records
# ---------------------------------------------------------------------------
GEN = "generator.py"
edit(GEN,
     "    /* ---- DESKTOP background image ---- */\n"
     "    body {\n"
     "      font-family: Verdana, Geneva, Tahoma, sans-serif;\n"
     "      background: url(../__BACKGROUND_PATH__) center/cover fixed no-repeat;\n",
     "    /* ---- DESKTOP page colour ---- */\n"
     "    body {\n"
     "      font-family: Verdana, Geneva, Tahoma, sans-serif;\n"
     "      background-color: #0D0D0D;\n",
     done="DESKTOP page colour")
edit(GEN,
     '    css = css.replace("__BACKGROUND_PATH__", data["background_path"])\n',
     "", done=None)
edit(GEN,
     "        f'discover: {data[\"discover\"]} , '\n"
     "        f'background: \"images/backgrounds/{data[\"background_file\"]}\"}},'",
     "        f'discover: {data[\"discover\"]}}},'",
     expect=2, done="")
edit(GEN,
     r'\n[ \t]*"background_file": data\["background_file"\],',
     "", expect=1, regex=True, done=None)

# ---------------------------------------------------------------------------
# 3. js/related.js: desktop related cards fall back to the poster
# ---------------------------------------------------------------------------
edit("js/related.js",
     "url('../${m.background}')",
     "url('../${m.background || m.poster}')",
     done="m.background || m.poster")

# ---------------------------------------------------------------------------
# 4. Generator form: the homepage's slideshow colour cycle
# ---------------------------------------------------------------------------
mobile_js = read("js/mobile.js")
slides_block = ""
if mobile_js and "const SLIDES = [" in mobile_js and "const INTERVAL" in mobile_js:
    slides_block = mobile_js.split("const SLIDES = [", 1)[1].split("const INTERVAL", 1)[0]


def slide_field(name):
    return re.findall(name + r":\s*'([^']+)'", slides_block)


accents = slide_field("accent")
soft = slide_field("softBg")
glows = slide_field("glow")
dims = slide_field("dim")

form_text = read(FORM)
if form_text is None:
    pass
elif "SLIDE_COLOURS" in form_text:
    pass  # already added
elif not (accents and len(accents) == len(soft) == len(glows) == len(dims)):
    problems.append("js/mobile.js: could not read the slide colours")
elif form_text.count("</body>") != 1:
    problems.append(f"{FORM}: expected one </body> tag")
else:
    rows = ",\n".join(
        f"    {{ accent: '{a}', softBg: '{sb}', glow: '{g}', dim: '{d}' }}"
        for a, sb, g, d in zip(accents, soft, glows, dims))
    colour_script = (
        "<script>\n"
        "  /* SLIDE_COLOURS: the homepage's slideshow colour cycle (js/mobile.js).\n"
        "     Every 15 seconds the accent changes; in light mode the page background\n"
        "     takes that slide's soft colour, in dark mode it stays #0D0D0D. */\n"
        "  const SLIDE_COLOURS = [\n" + rows + "\n  ];\n"
        "  const COLOUR_INTERVAL = 15000;\n"
        "  let colourIdx = 0;\n\n"
        "  function paintColours() {\n"
        "    const s = SLIDE_COLOURS[colourIdx];\n"
        "    const root = document.documentElement.style;\n"
        "    root.setProperty('--accent', s.accent);\n"
        "    root.setProperty('--accent-glow', s.glow);\n"
        "    root.setProperty('--accent-dim', s.dim);\n"
        "    document.body.style.backgroundColor =\n"
        "      document.body.classList.contains('light') ? s.softBg : '#0D0D0D';\n"
        "  }\n\n"
        "  function toggleTheme() {\n"
        "    document.body.classList.toggle('light');\n"
        "    paintColours();\n"
        "  }\n\n"
        "  paintColours();\n"
        "  setInterval(() => {\n"
        "    colourIdx = (colourIdx + 1) % SLIDE_COLOURS.length;\n"
        "    paintColours();\n"
        "  }, COLOUR_INTERVAL);\n"
        "</script>\n")
    changes[FORM] = form_text.replace("</body>", colour_script + "</body>")

# the theme button now also repaints the colours
edit(FORM,
     "onclick=\"document.body.classList.toggle('light')\"",
     "onclick=\"toggleTheme()\"",
     done="onclick=\"toggleTheme()\"")

# ---------------------------------------------------------------------------
# 5. Title lookup: fill IMDb ID, summary, year and runtime from OMDb
# ---------------------------------------------------------------------------
OMDB_HELPER_TEXT = r'''OMDB_GENRE_TO_SITE = {
    "action": "action", "animation": "animation", "fantasy": "fantasy",
    "sci-fi": "scifi", "family": "family", "thriller": "thriller",
    "horror": "horror", "musical": "musical", "romance": "romance", "drama": "drama",
}


def _site_genre(omdb_genres):
    """Return the first OMDb genre that matches a genre on the site, or ''."""
    for part in (omdb_genres or "").split(","):
        key = OMDB_GENRE_TO_SITE.get(part.strip().lower())
        if key:
            return key
    return ""


'''

LOOKUP_ROUTE = r'''@app.route("/lookup", methods=["GET"])
def lookup():
    """Look up a title on OMDb and return IMDb ID, year, runtime and plot."""
    title = (request.args.get("title") or "").strip()
    kind = "series" if request.args.get("type") == "series" else "movie"
    if not title:
        return jsonify({"error": "Type the title first."}), 400

    year_hint = ""
    m = re.match(r"^(.*?)\s*\((\d{4})\)$", title)   # "Title (2026)"
    if m:
        title, year_hint = m.group(1).strip(), m.group(2)

    key = _omdb_key()
    if not key:
        return jsonify({"error": "No OMDb key found. Put your key in omdb_key.txt next to app.py."}), 500

    params = {"apikey": key, "t": title, "type": kind, "plot": "short"}
    if year_hint:
        params["y"] = year_hint
    try:
        url = "https://www.omdbapi.com/?" + urllib.parse.urlencode(params)
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return jsonify({"error": f"Lookup failed: {exc}"}), 502

    if data.get("Response") != "True":
        return jsonify({"error": data.get("Error", "Not found.")}), 404

    year = re.search(r"\d{4}", data.get("Year") or "")
    runtime = re.search(r"\d+", data.get("Runtime") or "")
    plot = data.get("Plot") or ""
    return jsonify({
        "title": data.get("Title", title),
        "imdb_id": data.get("imdbID", "") if data.get("imdbID") != "N/A" else "",
        "year": year.group(0) if year else "",
        "runtime": runtime.group(0) if runtime else "",
        "summary": "" if plot == "N/A" else plot,
        "genre": _site_genre(data.get("Genre")),
    })


OMDB_GENRE_TO_SITE = {
    "action": "action", "animation": "animation", "fantasy": "fantasy",
    "sci-fi": "scifi", "family": "family", "thriller": "thriller",
    "horror": "horror", "musical": "musical", "romance": "romance", "drama": "drama",
}


def _site_genre(omdb_genres):
    """Return the first OMDb genre that matches a genre on the site, or ''."""
    for part in (omdb_genres or "").split(","):
        key = OMDB_GENRE_TO_SITE.get(part.strip().lower())
        if key:
            return key
    return ""


def _omdb_key():
    key = os.environ.get("OMDB_API_KEY", "").strip()
    if not key and os.path.isfile(os.path.join(SITE_ROOT, "omdb_key.txt")):
        with open(os.path.join(SITE_ROOT, "omdb_key.txt"), encoding="utf-8") as fh:
            key = fh.read().strip()
    return key


'''

app_text = read(APP)
if app_text is not None and "def lookup()" not in app_text:
    if app_text.count('@app.route("/check_series"') != 1 or "import json\nfrom flask import" not in app_text:
        problems.append("app.py: could not find where to add the lookup route")
    else:
        changes[APP] = (app_text
            .replace("import json\nfrom flask import",
                     "import json\nimport urllib.parse\nimport urllib.request\nfrom flask import", 1)
            .replace('@app.route("/check_series"', LOOKUP_ROUTE + '@app.route("/check_series"', 1))

# Genre: map OMDb genres to the site's genre keys (for existing installs)
if "def _site_genre" not in (read(APP) or ""):
    edit(APP, "def _omdb_key():", OMDB_HELPER_TEXT + "def _omdb_key():")
edit(APP, '        "summary": "" if plot == "N/A" else plot,\n    })',
     '        "summary": "" if plot == "N/A" else plot,\n        "genre": _site_genre(data.get("Genre")),\n    })',
     done='"genre": _site_genre')

# Ask OMDb for the full plot (longer summary) instead of the short one
edit(APP, '"plot": "short"', '"plot": "full"', done='"plot": "full"')

# .gitignore: keep the key out of git
gi = read(".gitignore")
if gi is not None and "omdb_key.txt" not in gi:
    changes[".gitignore"] = gi.rstrip("\n") + "\n\n# OMDb API key - never commit\nomdb_key.txt\n"

# Button + status line, placed after the title input.
# Icon only: a plain "i" in a circle, drawn in the current text colour.
LOOKUP_ICON = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/>'
    '<line x1="12" y1="8" x2="12.01" y2="8"/></svg>')
LOOKUP_BUTTON = (
    '      <button type="button" id="lookupBtn" class="lookup-btn" '
    'title="Look up IMDb details" aria-label="Look up IMDb details">' + LOOKUP_ICON + '</button>\n'
    '      <div class="hint" id="lookupStatus"></div>\n')
form_text = read(FORM)
if form_text is not None and 'id="lookupBtn"' not in form_text:
    anchor = '      <datalist id="seriesTitleList"></datalist>\n'
    if form_text.count(anchor) == 1:
        form_text = form_text.replace(anchor, anchor + LOOKUP_BUTTON, 1)
    else:
        problems.append(f"{FORM}: could not find the title field to add the lookup button")
elif form_text is not None and 'aria-label="Look up IMDb details"' not in form_text:
    # upgrade the older text/emoji button to the icon-only one
    form_text = re.sub(r'      <button type="button" id="lookupBtn"[^\n]*</button>\n',
                       lambda m: LOOKUP_BUTTON.split("\n", 1)[0] + "\n", form_text, count=1)

# Small, quiet style for the button, before </head>
# (replaces the earlier, louder version if it was applied before)
LOOKUP_CSS = (
    "<style>\n"
    "  /* lookup-btn-icon */\n"
    "  .lookup-btn { display: inline-flex; align-items: center; margin-top: 6px;\n"
    "    padding: 4px 7px; border-radius: 8px; line-height: 0;\n"
    "    border: 1px solid rgba(128,128,128,.35); background: transparent;\n"
    "    color: inherit; opacity: .7;\n"
    "    cursor: pointer; transition: opacity .2s, border-color .2s; }\n"
    "  .lookup-btn:hover { opacity: 1; border-color: var(--accent); }\n"
    "  .lookup-btn:disabled { opacity: .4; cursor: default; }\n"
    "</style>\n")
if form_text is not None and "lookup-btn-icon" not in form_text:
    # only the small style block this script wrote before (it contains no "<")
    form_text = re.sub(r"<style>\n  (?:/\* lookup-btn-[a-z]+ \*/\n  )?\.lookup-btn \{[^<]*</style>\n", "", form_text)
    if form_text.count("</head>") == 1:
        form_text = form_text.replace("</head>", LOOKUP_CSS + "</head>", 1)
    else:
        problems.append(f"{FORM}: expected one </head> tag")

# Script that calls /lookup and fills the fields
LOOKUP_JS = r"""<script>
  /* LOOKUP_TITLE: fills IMDb ID, summary, year, runtime and genre from OMDb via /lookup,
     and lists any field OMDb does not have. */
  (function () {
    const btn = document.getElementById('lookupBtn');
    const status = document.getElementById('lookupStatus');
    if (!btn) return;
    const ids = {
      movie:  { imdb: 'movieImdb',  summary: 'movieSummary',  year: 'movieYear',  runtime: 'movieRuntime',  genre: 'movieGenre' },
      series: { imdb: 'seriesImdb', summary: 'seriesSummary', year: 'seriesYear', runtime: 'seriesRuntime', genre: 'seriesGenre' }
    };
    const isSeries = () => document.getElementById('modeSeriesBtn').classList.contains('active');
    const setStatus = (msg, bad) => {
      status.textContent = msg;
      status.style.color = bad ? '#ff6b6b' : '';
    };

    btn.addEventListener('click', async () => {
      const title = document.getElementById('titleInput').value.trim();
      if (!title) { setStatus('Type the title first.', true); return; }
      const kind = isSeries() ? 'series' : 'movie';
      setStatus('Looking up...');
      btn.disabled = true;
      try {
        const res = await fetch('/lookup?' + new URLSearchParams({ title: title, type: kind }));
        const data = await res.json();
        if (!res.ok) { setStatus(data.error || 'Lookup failed.', true); return; }
        const f = ids[kind];
        const fill = (id, val) => { const el = document.getElementById(id); if (el && val) el.value = val; };
        fill(f.imdb, data.imdb_id);
        fill(f.summary, data.summary);
        fill(f.year, data.year);
        fill(f.runtime, data.runtime);
        fill(f.genre, data.genre);
        const missing = [];
        if (!data.imdb_id) missing.push('IMDb ID');
        if (!data.summary) missing.push('summary');
        if (!data.year) missing.push('year');
        if (!data.runtime) missing.push('runtime');
        if (!data.genre) missing.push('genre');
        setStatus('Filled from OMDb: ' + data.title + (data.year ? ' (' + data.year + ')' : '') +
                  (missing.length
                     ? '. Not on OMDb, so fill these in by hand: ' + missing.join(', ') + '.'
                     : '. Check the details before saving.'));
      } catch (e) {
        setStatus('Lookup failed: ' + e.message, true);
      } finally {
        btn.disabled = false;
      }
    });
  })();
</script>
"""
if form_text is not None and "and lists any field OMDb" not in form_text:
    # drop the older lookup script (it ends at the first </script> after its marker)
    form_text = re.sub(r"<script>\n  /\* LOOKUP_TITLE:.*?</script>\n", "", form_text, flags=re.S)
    if form_text.count("</body>") == 1:
        form_text = form_text.replace("</body>", LOOKUP_JS + "</body>", 1)
    else:
        problems.append(f"{FORM}: expected one </body> tag")
if form_text is not None:
    changes[FORM] = form_text

# ---------------------------------------------------------------------------
# 6. Discover number: removed everywhere (the homepage no longer uses it)
# ---------------------------------------------------------------------------
# generator.py: movie and series builders
edit(GEN,
     '        f\'poster: "images/posters/{data["poster_file"]}", \'\n'
     '        f\'discover: {data["discover"]}}},\'\n',
     '        f\'poster: "images/posters/{data["poster_file"]}"}},\'\n',
     expect=2, done='f\'poster: "images/posters/{data["poster_file"]}"}},\'')
# generator.py: series record
edit(GEN, r'\n[ \t]*"discover": data\["discover"\],', "", expect=1, regex=True, done=None)

# app.py
edit(APP, r'    discover = f\.get\("discover", ""\)\.strip\(\)\n', "", expect=2, regex=True, done=None)
edit(APP, r'    if not discover\.isdigit\(\):\n        errors\.append\("Discover page number must be a number\."\)\n',
     "", expect=2, regex=True, done=None)
edit(APP, r'        "discover": discover,\n', "", expect=2, regex=True, done=None)

# templates/form.html: both forms
edit(FORM,
     r'\n[ \t]*<div class="field">\s*<label>Discover page number</label>\s*'
     r'<input[^>]*name="discover"[^>]*>\s*</div>',
     "", expect=2, regex=True, done=None)

# js/movies.js: take "discover: N" out of each movie/series entry, and its comment
mv = read("js/movies.js")
if mv is not None and re.search(r"^\s*\{ title:.*discover:", mv, flags=re.M):
    out_lines = []
    for line in mv.split("\n"):
        if line.lstrip().startswith("{ title:") and "discover:" in line:
            line = re.sub(r"\s*discover:\s*\d+\s*,?", "", line, count=1)
        out_lines.append(line)
    changes["js/movies.js"] = "\n".join(out_lines)
edit("js/movies.js",
     "   discover: 1=blue, 2=yellow, 3=green, 4=red, 5=dark, 6=orange, 7=purple\n",
     "", done=None)
edit("js/movies.js", "movie page, discover pages)", "movie page)", done="movie page)")

# ---------------------------------------------------------------------------
# 7. Desktop fixes
# ---------------------------------------------------------------------------
UNIFIED = "css/unified.css"
DESKTOP_CSS = r"""/* DESKTOP-FIXES */
/* no stretch past the top or bottom of the page on desktop */
@media screen and (min-width: 1025px) {
    html, body { overscroll-behavior-y: none; }
}

/* desktop Genres slide-up uses the page's accent colour, not lavender */
@media screen and (min-width: 1025px) {
    body #mobileGenresPanel, body #mobGenrePanel, body #grGenrePanel {
        border-top: 1px solid var(--accent-dim, rgba(0,168,255,0.12)) !important;
        box-shadow: 0 -8px 40px rgba(0,0,0,0.70),
                    0 0 40px var(--accent-glow, rgba(0,168,255,0.45)) !important;
    }
    body #mobileGenresPanel h3, body #mobGenrePanel h3, body #grGenrePanel h3 {
        color: var(--accent, #00A8FF) !important;
        text-shadow: 0 0 14px var(--accent-glow, rgba(0,168,255,0.45)) !important;
    }
    body #mobileGenresPanel .mob-genre-item, body #mobGenrePanel .mob-genre-pill,
    body #grGenrePanel .mob-genre-pill {
        border: 1px solid var(--accent-dim, rgba(0,168,255,0.12)) !important;
    }
    body #mobileGenresPanel .mob-genre-item:active, body #mobGenrePanel .mob-genre-pill:active,
    body #grGenrePanel .mob-genre-pill:active {
        background: var(--accent-dim, rgba(0,168,255,0.12)) !important;
        border-color: var(--accent, #00A8FF) !important;
    }
}
"""
ut = read(UNIFIED)
if ut is not None and "/* DESKTOP-FIXES */" not in ut:
    changes[UNIFIED] = ut.rstrip("\n") + "\n\n" + DESKTOP_CSS

# Generator form: register the accent colours so they fade smoothly
PROPERTY_CSS = r"""  /* smooth colour fade: the slideshow accent animates instead of jumping */
  @property --accent { syntax: '<color>'; inherits: true; initial-value: #00A8FF; }
  @property --accent-glow { syntax: '<color>'; inherits: true; initial-value: rgba(0,168,255,0.45); }
  @property --accent-dim { syntax: '<color>'; inherits: true; initial-value: rgba(0,168,255,0.12); }
  :root {
    transition: --accent 1.6s cubic-bezier(0.45,0,0.55,1),
                --accent-glow 1.6s cubic-bezier(0.45,0,0.55,1),
                --accent-dim 1.6s cubic-bezier(0.45,0,0.55,1);
  }
"""
ft = read(FORM)
if ft is not None and "@property --accent-glow" not in ft:
    if ft.count("</style>") >= 1:
        changes[FORM] = ft.replace("</style>", PROPERTY_CSS + "</style>", 1)
    else:
        problems.append(f"{FORM}: no <style> block to add the colour fade to")

# ---------------------------------------------------------------------------
# 1. Site stylesheets: add the fade wherever a movie/series page is missing it
# ---------------------------------------------------------------------------
linked = set()
for page in glob.glob(os.path.join(ROOT, "movies", "*.html")) + \
            glob.glob(os.path.join(ROOT, "series", "*.html")):
    with open(page, encoding="utf-8") as fh:
        for href in re.findall(r'href="\.\./(css/style\d*\.css)"', fh.read()):
            linked.add(href)

BODY_NO_FADE = re.compile(r"(\n[ \t]*margin: 0;\n)([ \t]*)(background: none !important;)")
site_css_fixed = []
for rel in sorted(linked):
    text = read(rel)
    if text is None or "background-color 1s ease" in text:
        continue
    if len(BODY_NO_FADE.findall(text)) == 1:
        changes[rel] = BODY_NO_FADE.sub(
            lambda m: m.group(1) + m.group(2) + TRANSITION_LINE + "\n" + m.group(2) + m.group(3),
            text)
        site_css_fixed.append(rel)

# ---------------------------------------------------------------------------
if problems:
    sys.exit("Nothing was changed. Fix these first:\n  " + "\n  ".join(problems))

for name, text in changes.items():
    path = os.path.join(ROOT, name)
    with open(path, encoding="utf-8") as fh:
        if fh.read() == text:
            continue   # already the same, nothing to write
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print("updated", name)
if site_css_fixed:
    print(f"added colour fade to {len(site_css_fixed)} stylesheet(s)")
print("Done." if changes else "Already applied, nothing to do.")
if not os.environ.get("OMDB_API_KEY") and not os.path.isfile(os.path.join(ROOT, "omdb_key.txt")):
    print("\nOne more step for the title lookup: get a free key at https://www.omdbapi.com/apikey.aspx")
    print("and save it in a file called omdb_key.txt next to app.py.")
