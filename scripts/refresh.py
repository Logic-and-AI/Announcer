"""Translate the latest Greek posts and write the site's public data file."""

import argparse
import hashlib
import json
import os
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit

from context_translation import MODEL, REUSABLE_VERSIONS, VERSION, EuroLLMTranslator
from pipeline import ATHENS, get, parse_wordpress, plain_text, translate_notice, web_url, write_page


SOURCE = "https://philosophy.uoi.gr/wp-json/wp/v2/posts"
COUNT = 10
SCHEMA = 1


def load_posts(source, download=get):
    endpoint = urlsplit(web_url(source))
    if endpoint.scheme != "https" or endpoint.hostname != urlsplit(SOURCE).hostname:
        raise ValueError("Set the public WordPress REST posts URL on philosophy.uoi.gr.")
    parameters = parse_qs(endpoint.query)
    parameters.update(
        per_page=COUNT,
        orderby="date",
        order="desc",
        status="publish",
        _fields="id,link,date,date_gmt,status,title,content,excerpt",
    )
    url = urlunsplit(endpoint._replace(query=urlencode(parameters, doseq=True)))
    payload, actual_url = download(url)
    if urlsplit(actual_url).hostname != endpoint.hostname:
        raise ValueError("The WordPress feed redirected to a different host.")
    unique = {
        post.url: post for post in parse_wordpress(payload, actual_url)
        if post.published and urlsplit(post.url).hostname == endpoint.hostname
    }
    if not unique:
        raise ValueError("The public WordPress feed returned no dated announcements.")
    return sorted(unique.values(), key=lambda post: post.published, reverse=True)[:COUNT]


def make_snapshot(posts, previous, translate, *, now=None):
    previous = previous or {}
    compatible = (previous.get("schema") == SCHEMA and previous.get("model") == MODEL
                  and previous.get("translation_version") in REUSABLE_VERSIONS)
    saved = {entry["url"]: entry for entry in previous["announcements"]
             if not entry.get("translation_incomplete")} if compatible else {}
    announcements = []
    translated_count = 0
    for post in posts:
        published = post.published.astimezone(ATHENS).isoformat()
        source_text = json.dumps([post.title, post.body, published, post.excerpt], ensure_ascii=False)
        fingerprint = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
        cached = saved.get(post.url)
        if cached and cached.get("fingerprint") == fingerprint:
            announcements.append(cached)
            continue
        title, body = translate_notice(post, translate)
        entry = {
            "url": post.url,
            "published": published,
            "title": title,
            "body_html": body,
            "excerpt": post.excerpt,
            "fingerprint": fingerprint,
        }
        if getattr(translate, "used_source_text", False):
            entry["translation_incomplete"] = True
        announcements.append(entry)
        translated_count += 1

    if compatible and previous.get("translation_version") == VERSION and announcements == previous["announcements"]:
        return previous, translated_count
    return {
        "schema": SCHEMA,
        "model": MODEL,
        "translation_version": VERSION,
        "updated_at": (now or datetime.now(ATHENS)).isoformat(timespec="seconds"),
        "announcements": announcements,
    }, translated_count


def preview_report(snapshot, previous):
    existing = {entry["url"]: entry for entry in (previous or {}).get("announcements", [])}
    sections = ["# English announcement translation preview", "This run did not publish any translations."]
    for number, entry in enumerate(snapshot["announcements"], start=1):
        sections.append(f"## Notice {number}")
        versions = [("Current", existing.get(entry["url"])), ("EuroLLM preview", entry)]
        for label, notice in versions:
            if not notice:
                continue
            title = escape(notice["title"])
            body = escape(plain_text(notice["body_html"])[:300])
            sections.append(f"<p><strong>{label}</strong> · {title}</p>")
            if body:
                sections.append(f"<p>{body}</p>")
        url = escape(entry["url"], quote=True)
        sections.append(f'<p><a href="{url}">Greek original</a></p>')
    return "\n\n".join(sections) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, help="Previously published JSON, used to reuse translations.")
    parser.add_argument("--output", type=Path, default=Path("dist/announcements.json"))
    parser.add_argument("--preview", action="store_true", help="Compare five samples without publishing.")
    args = parser.parse_args()
    source = os.environ.get("ANNOUNCEMENTS_SOURCE_URL") or SOURCE
    posts = load_posts(source)
    previous = json.loads(args.previous.read_text(encoding="utf-8")) if args.previous and args.previous.is_file() else None
    print(f"Using {MODEL}.", flush=True)
    snapshot, count = make_snapshot(posts[:5] if args.preview else posts, previous, EuroLLMTranslator())
    if args.preview:
        report = preview_report(snapshot, previous)
        if summary_path := os.environ.get("GITHUB_STEP_SUMMARY"):
            with Path(summary_path).open("a", encoding="utf-8") as summary:
                summary.write(report)
        else:
            print(report)
        return
    write_page(args.output, json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n")
    print(f"Prepared {len(posts)} announcements. Processed {count} with EuroLLM.")
    incomplete = sum(entry.get("translation_incomplete", False) for entry in snapshot["announcements"])
    if incomplete:
        print(f"{incomplete} announcements include source text retained after validation.")


if __name__ == "__main__":
    main()
