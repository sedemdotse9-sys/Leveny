# -*- coding: utf-8 -*-
"""
app.py — Leveny movie page generator (local tool)

Run this from the ROOT of your site repo (same folder as index.html,
movies/, css/, js/) with:

    pip install flask
    python app.py

Then open http://127.0.0.1:5000 in your browser.

On submit it will:
  1. Write movies/<html_filename>
  2. Write css/<css_filename>
  3. Append a matching entry to js/movies.js

If SITE_ROOT below isn't correct for your setup (e.g. you keep this
tool in a subfolder instead of the repo root), just change it.
"""

import os
import re
import json
import urllib.parse
import urllib.request
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify

from generator import (
    GENRE_META, GENRE_ORDER, build_html, build_css,
    build_movies_js_entry, append_to_movies_js, next_css_filename,
    build_series_html, build_movies_js_entry_series, find_series_file,
    parse_series_data, merge_series_episodes, rebuild_series_html_from_record,
    remove_series_episode, move_movies_js_entry_to_end,
)

# ----------------------------------------------------------------------
# Change this if app.py does not live at your repo root.
# ----------------------------------------------------------------------
SITE_ROOT = os.path.dirname(os.path.abspath(__file__))
MOVIES_DIR = os.path.join(SITE_ROOT, "movies")
SERIES_DIR = os.path.join(SITE_ROOT, "series")
CSS_DIR = os.path.join(SITE_ROOT, "css")
MOVIES_JS_PATH = os.path.join(SITE_ROOT, "js", "movies.js")

# ----------------------------------------------------------------------
# Keeps each series' latest season/episode on its js/movies.js entry, so
# the "S# | E0#" label on the cards is always current.
# ----------------------------------------------------------------------
def _latest_of(record):
    best = None
    for season, episodes in record.get("seasons", {}).items():
        for ep in episodes:
            key = (int(season), int(ep["episode"]))
            if best is None or key > best:
                best = key
    return best


def sync_series_latest_in_movies_js(filename, record):
    if not os.path.exists(MOVIES_JS_PATH):
        return False
    with open(MOVIES_JS_PATH, "r", encoding="utf-8", newline="") as fh:
        raw = fh.read()
    crlf = "\r\n" in raw
    lines = raw.replace("\r\n", "\n").split("\n")
    idx = [i for i, line in enumerate(lines) if f"series/{filename}" in line]
    if not idx:
        return False
    i = idx[0]
    latest = _latest_of(record)
    line = re.sub(r"season: \d+, episode: \d+, ", "", lines[i])
    if latest:
        line = line.replace(
            'type: "series", ',
            f'type: "series", season: {latest[0]}, episode: {latest[1]}, ',
            1,
        )
    if line != lines[i]:
        lines[i] = line
        text = "\n".join(lines)
        if crlf:
            text = text.replace("\n", "\r\n")
        with open(MOVIES_JS_PATH, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
    return True


def sync_all_series_latest():
    """Brings every series entry in movies.js up to date from its page."""
    if not os.path.isdir(SERIES_DIR):
        return
    for name in sorted(os.listdir(SERIES_DIR)):
        if not name.endswith("_series.html"):
            continue
        try:
            with open(os.path.join(SERIES_DIR, name), "r", encoding="utf-8") as fh:
                record = parse_series_data(fh.read())
        except Exception:
            continue
        if record and record.get("seasons"):
            sync_series_latest_in_movies_js(name, record)

app = Flask(__name__)
app.secret_key = "leveny-local-tool"  # local use only


@app.route("/", methods=["GET"])
def index():
    return render_template(
        "form.html",
        genres=GENRE_ORDER,
        genre_meta=GENRE_META,
        next_css=next_css_filename(CSS_DIR),
    )


@app.route("/generate", methods=["POST"])
def generate():
    f = request.form

    title = f.get("title", "").strip()
    genre = f.get("genre", "").strip()
    html_filename = f.get("html_filename", "").strip()
    css_filename = f.get("css_filename", "").strip()
    imdb_id = f.get("imdb_id", "").strip()
    download_link = f.get("download_link", "").strip()
    summary = f.get("summary", "").strip()
    year = f.get("year", "").strip()
    runtime = f.get("runtime", "").strip()
    poster_file = f.get("poster_file", "").strip()

    errors = []
    if not title:
        errors.append("Title is required.")
    if genre not in GENRE_META:
        errors.append("Please choose a valid genre.")
    if not html_filename.endswith(".html"):
        errors.append("HTML filename must end in .html")
    if not css_filename.endswith(".css"):
        errors.append("CSS filename must end in .css")
    if not imdb_id:
        errors.append("IMDb ID is required.")
    if not download_link:
        errors.append("Download link is required.")
    if not summary:
        errors.append("Summary is required.")
    if not year.isdigit():
        errors.append("Year must be a number.")
    if not runtime.isdigit():
        errors.append("Runtime must be a number (minutes).")
    if not poster_file:
        errors.append("Poster filename is required (even if the image isn't ready yet).")

    html_path = os.path.join(MOVIES_DIR, html_filename)
    css_path = os.path.join(CSS_DIR, css_filename)

    if not errors and os.path.exists(html_path):
        errors.append(f"movies/{html_filename} already exists — choose a different filename.")
    if not errors and os.path.exists(css_path):
        errors.append(f"css/{css_filename} already exists — choose a different filename.")

    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("index"))

    data = {
        "title": title,
        "genre": genre,
        "html_filename": html_filename,
        "css_filename": css_filename,
        "imdb_id": imdb_id,
        "download_link": download_link,
        "summary": summary,
        "year": year,
        "runtime": runtime,
        "poster_file": poster_file,
    }

    html_content = build_html(data)
    css_content = build_css(data)
    entry_line = build_movies_js_entry(data)

    os.makedirs(MOVIES_DIR, exist_ok=True)
    os.makedirs(CSS_DIR, exist_ok=True)

    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(html_content)

    with open(css_path, "w", encoding="utf-8") as fh:
        fh.write(css_content)

    try:
        append_to_movies_js(MOVIES_JS_PATH, entry_line)
        js_ok = True
    except Exception as e:
        js_ok = False
        flash(f"Movie page + CSS were created, but movies.js could not be updated automatically: {e}", "error")
        flash(f"Add this line yourself to js/movies.js:  {entry_line}", "error")

    if js_ok:
        flash(f'"{title}" was created successfully!', "success")
        flash(f"movies/{html_filename}", "file")
        flash(f"css/{css_filename}", "file")
        flash("Entry appended to js/movies.js", "file")

    return redirect(url_for("index"))


@app.route("/lookup", methods=["GET"])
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

    params = {"apikey": key, "t": title, "type": kind, "plot": "full"}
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


@app.route("/check_series", methods=["GET"])
def check_series():
    """
    Called by the form's JS as the user types a series title, so it can
    switch between "brand new series" fields and "add episodes to an
    existing series" fields.
    """
    title = request.args.get("title", "").strip()
    if not title:
        return jsonify({"exists": False})

    path, filename, exists = find_series_file(SERIES_DIR, title)
    if not exists:
        return jsonify({"exists": False, "filename": filename})

    with open(path, "r", encoding="utf-8") as fh:
        html_text = fh.read()

    record = parse_series_data(html_text)
    if not record:
        # A file sits at that path but isn't a Leveny series page we
        # know how to parse — treat it as "new" would be unsafe (it'd
        # overwrite it), so report it separately instead.
        return jsonify({"exists": True, "filename": filename, "unrecognized": True})

    return jsonify({
        "exists": True,
        "filename": filename,
        "meta": record["meta"],
        "seasons": record["seasons"],
    })


@app.route("/list_series", methods=["GET"])
def list_series():
    """
    Returns the titles of every existing series page, so the form can
    suggest them while you type in the title box.
    """
    titles = []
    if os.path.isdir(SERIES_DIR):
        for name in sorted(os.listdir(SERIES_DIR)):
            if not name.endswith("_series.html"):
                continue
            try:
                with open(os.path.join(SERIES_DIR, name), "r", encoding="utf-8") as fh:
                    record = parse_series_data(fh.read())
            except Exception:
                continue
            if record and record.get("meta", {}).get("title"):
                titles.append(record["meta"]["title"])
    return jsonify(titles)


@app.route("/generate_series", methods=["POST"])
def generate_series():
    f = request.form

    title = f.get("title", "").strip()
    season = f.get("season", "").strip()
    episodes_raw = f.get("episodes_json", "").strip()

    errors = []
    if not title:
        errors.append("Title is required.")
    if not season.isdigit():
        errors.append("Season must be a whole number.")

    episodes = []
    if not episodes_raw:
        errors.append("At least one episode (with a download link) is required.")
    else:
        try:
            for ep in json.loads(episodes_raw):
                dl = str(ep.get("download", "")).strip()
                if not dl:
                    raise ValueError("empty download link")
                episode_record = {"episode": int(ep["episode"]), "download": dl}
                ep_title = str(ep.get("title", "")).strip()
                if ep_title:
                    episode_record["title"] = ep_title
                # Per-episode IMDb ID / summary / year / runtime. Blank
                # means "reuse the show's value".
                for key in ("imdb_id", "summary", "year", "runtime"):
                    value = str(ep.get(key, "")).strip()
                    if not value:
                        continue
                    if key in ("year", "runtime") and not value.isdigit():
                        errors.append(
                            f"Episode {episode_record['episode']}: {key} must be a number."
                        )
                    episode_record[key] = value
                episodes.append(episode_record)
            if not episodes:
                errors.append("At least one episode (with a download link) is required.")
        except Exception:
            errors.append("Episode data was malformed — please re-add the episode rows.")

    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("index", mode="series"))

    os.makedirs(SERIES_DIR, exist_ok=True)
    os.makedirs(CSS_DIR, exist_ok=True)

    path, filename, exists = find_series_file(SERIES_DIR, title)

    if exists:
        # -------- Adding episodes to an existing series (or editing some) --------
        with open(path, "r", encoding="utf-8") as fh:
            existing_html = fh.read()

        record = parse_series_data(existing_html)
        if not record:
            flash(
                f"series/{filename} already exists but isn't a series page this "
                f"tool created — it was left untouched.",
                "error",
            )
            return redirect(url_for("index", mode="series"))

        season_key = str(int(season))

        # Episodes being edited. The form sends every loaded episode as
        # {"season", "episode"} in edit_originals_json. A single edit may
        # still send edit_original_season / edit_original_episode.
        originals = []
        raw_originals = f.get("edit_originals_json", "").strip()
        if raw_originals:
            try:
                for o in json.loads(raw_originals):
                    s = str(o.get("season", "")).strip()
                    e = str(o.get("episode", "")).strip()
                    if s.isdigit() and e.isdigit():
                        originals.append((str(int(s)), int(e)))
            except Exception:
                flash("Edit data was malformed, so nothing was changed.", "error")
                return redirect(url_for("index", mode="series"))
        else:
            orig_season = f.get("edit_original_season", "").strip()
            orig_episode = f.get("edit_original_episode", "").strip()
            if orig_season.isdigit() and orig_episode.isdigit():
                originals.append((str(int(orig_season)), int(orig_episode)))
        editing = bool(originals)

        if editing:
            # Take the originals out first, so renumbered or moved episodes
            # don't end up listed twice.
            for o_season, o_episode in originals:
                remove_series_episode(record, o_season, o_episode)

            # Refuse if a new number would land on an episode that isn't part
            # of this edit. Nothing has been written yet, so nothing changes.
            new_numbers = sorted({int(ep["episode"]) for ep in episodes})
            taken = {int(e["episode"]) for e in record["seasons"].get(season_key, [])}
            clashes = [n for n in new_numbers if n in taken]
            if clashes:
                flash(
                    f"Season {season_key} already has episode(s) "
                    f"{', '.join(str(n) for n in clashes)} that aren't part of this "
                    f"edit, so nothing was changed. Pick different numbers.",
                    "error",
                )
                return redirect(url_for("index", mode="series"))

        # The show's IMDb ID is fixed once the series exists: every episode
        # added or edited uses it, whatever the form sent.
        series_imdb = str(record.get("imdb_id") or record.get("meta", {}).get("imdb_id") or "").strip()
        for ep in episodes:
            ep.pop("imdb_id", None)
            if series_imdb:
                ep["imdb_id"] = series_imdb

        merge_series_episodes(record, season_key, episodes)
        html_content = rebuild_series_html_from_record(record)

        with open(path, "w", encoding="utf-8") as fh:
            fh.write(html_content)

        sync_series_latest_in_movies_js(filename, record)

        if editing:
            if len(episodes) == 1:
                flash(f'Updated Season {season_key} Episode {episodes[0]["episode"]} of "{title}"!', "success")
            else:
                flash(f'Updated {len(episodes)} episodes in Season {season_key} of "{title}"!', "success")
        else:
            flash(f'Added {len(episodes)} episode(s) to Season {season_key} of "{title}"!', "success")
            # New episodes = "updated": send the series back to the top of
            # the lists (last entry in movies.js is shown first).
            try:
                moved = move_movies_js_entry_to_end(MOVIES_JS_PATH, f"../series/{filename}")
            except Exception as e:
                moved = False
                flash(f"Episodes were added, but movies.js could not be reordered: {e}", "error")
            else:
                if moved:
                    flash("Moved to the top of the lists in js/movies.js", "file")
                else:
                    flash(
                        f'Couldn\'t find the "{title}" entry in js/movies.js, so it was not moved to the top.',
                        "error",
                    )
        flash(f"series/{filename}", "file")
        return redirect(url_for("index", mode="series"))

    # -------- Brand-new series --------
    genre = f.get("genre", "").strip()
    imdb_id = f.get("imdb_id", "").strip()
    summary = f.get("summary", "").strip()
    year = f.get("year", "").strip()
    runtime = f.get("runtime", "").strip()
    poster_file = f.get("poster_file", "").strip()

    if genre not in GENRE_META:
        errors.append("Please choose a valid genre.")
    if not imdb_id:
        errors.append("Show IMDb ID is required.")
    if not summary:
        errors.append("Summary is required.")
    if not year.isdigit():
        errors.append("Year must be a number.")
    if not runtime.isdigit():
        errors.append("Episode runtime must be a number (minutes).")
    if not poster_file:
        errors.append("Poster filename is required (even if the image isn't ready yet).")

    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("index", mode="series"))

    for ep in episodes:
        ep.pop("imdb_id", None)  # new series: every episode uses the show's IMDb ID

    css_filename = next_css_filename(CSS_DIR)
    css_path = os.path.join(CSS_DIR, css_filename)

    data = {
        "title": title,
        "genre": genre,
        "html_filename": filename,
        "css_filename": css_filename,
        "imdb_id": imdb_id,
        "summary": summary,
        "year": year,
        "runtime": runtime,
        "poster_file": poster_file,
        "seasons": {season: episodes},
    }

    html_content = build_series_html(data)
    css_content = build_css(data)
    entry_line = build_movies_js_entry_series(data)

    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html_content)
    with open(css_path, "w", encoding="utf-8") as fh:
        fh.write(css_content)

    try:
        append_to_movies_js(MOVIES_JS_PATH, entry_line)
        sync_series_latest_in_movies_js(filename, {"seasons": data["seasons"]})
        js_ok = True
    except Exception as e:
        js_ok = False
        flash(f"Series page + CSS were created, but movies.js could not be updated automatically: {e}", "error")
        flash(f"Add this line yourself to js/movies.js:  {entry_line}", "error")

    if js_ok:
        flash(f'"{title}" (Series) was created successfully!', "success")
        flash(f"series/{filename}", "file")
        flash(f"css/{css_filename}", "file")
        flash("Entry appended to js/movies.js", "file")

    return redirect(url_for("index", mode="series"))


if __name__ == "__main__":
    sync_all_series_latest()
    app.run(debug=True)
