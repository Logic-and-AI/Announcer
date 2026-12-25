"""Translate the latest Greek posts and write the site's public data file."""

import argparse
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit

from pipeline import ATHENS, MODEL, OpusTranslator, get, parse_wordpress, translate_notice, web_url, write_page


SOURCE = "https://philosophy.uoi.gr/wp-json/wp/v2/posts"
COUNT = 20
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
    compatible = previous.get("schema") == SCHEMA and previous.get("model") == MODEL
    saved = {entry["url"]: entry for entry in previous["announcements"]} if compatible else {}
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
        announcements.append({
            "url": post.url,
            "published": published,
            "title": title,
            "body_html": body,
            "excerpt": post.excerpt,
            "fingerprint": fingerprint,
        })
        translated_count += 1

    if compatible and announcements == previous["announcements"]:
        return previous, translated_count
    return {
        "schema": SCHEMA,
        "model": MODEL,
        "updated_at": (now or datetime.now(ATHENS)).isoformat(timespec="seconds"),
        "announcements": announcements,
    }, translated_count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, help="Previously published JSON, used to reuse translations.")
    parser.add_argument("--output", type=Path, default=Path("dist/announcements.json"))
    args = parser.parse_args()
    source = os.environ.get("ANNOUNCEMENTS_SOURCE_URL") or SOURCE
    posts = load_posts(source)
    previous = json.loads(args.previous.read_text(encoding="utf-8")) if args.previous and args.previous.is_file() else None
    snapshot, count = make_snapshot(posts, previous, OpusTranslator())
    write_page(args.output, json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n")
    print(f"Prepared {len(posts)} announcements. Translated {count} new or edited posts.")


if __name__ == "__main__":
    main()
