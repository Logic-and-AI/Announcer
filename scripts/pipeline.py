"""Read and translate public WordPress posts using the Colab pipeline."""

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from lxml import html


MODEL = "Helsinki-NLP/opus-mt-tc-big-el-en"


ATHENS = ZoneInfo("Europe/Athens")


GREEK = re.compile(r"[\u0370-\u03ff\u1f00-\u1fff]")


KEEP = set("a b blockquote br caption code dd div dl dt em h2 h3 h4 h5 h6 hr i li ol p pre small span strong sub sup table tbody td th thead tr u ul".split())


REMOVE = set("button embed form iframe input noscript object script style svg template".split())


@dataclass(frozen=True)
class Notice:
    title: str
    body: str
    url: str
    published: datetime | None
    excerpt: bool = False


def web_url(value, base="", *, keep_fragment=False):
    """Resolve public web links and reject executable or credential-bearing URLs."""
    if not isinstance(value, str) or not value.strip():
        return ""
    result = urljoin(base, value.strip())
    parsed = urlsplit(result)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        return ""
    return result if keep_fragment else urlunsplit(parsed._replace(fragment=""))


def get(url):
    url = web_url(url)
    if not url:
        raise ValueError("Enter an HTTP or HTTPS announcements page, feed, or WordPress API URL.")
    request = Request(url, headers={
        "Accept": "application/json, application/rss+xml, application/atom+xml, text/html, */*;q=0.1",
        "User-Agent": "Public-Announcements-Translator/1.0",
    })
    with urlopen(request, timeout=30) as response:
        return response.read(), response.geturl()


def date_value(value, default_zone=ATHENS):
    if not value:
        return None
    value = value.strip()
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        try:
            result = parsedate_to_datetime(value)
        except (ValueError, TypeError):
            return None
    return result if result.tzinfo else result.replace(tzinfo=default_zone)


def plain_text(markup):
    wrapper = html.fragment_fromstring(markup or "", create_parent="div")
    return " ".join(wrapper.text_content().split())


def parse_wordpress(payload, base):
    rows = json.loads(payload)
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("Use a WordPress REST collection of published posts or announcements.")
    notices = []
    for row in rows:
        url = web_url(row.get("link"), base)
        title = plain_text((row.get("title") or {}).get("rendered"))
        body = row.get("content") or {}
        text = body.get("rendered", "")
        excerpt = not bool(text.strip())
        if excerpt:
            text = (row.get("excerpt") or {}).get("rendered", "")
        if url and title and row.get("status", "publish") == "publish" and not body.get("protected"):
            published = date_value(row.get("date_gmt"), timezone.utc) or date_value(row.get("date"))
            notices.append(Notice(title, text, url, published, excerpt))
    return notices


def clean_body(markup, base):
    root = html.fragment_fromstring(markup or "", create_parent="div")
    for element in list(root.iterdescendants()):
        if not isinstance(element.tag, str):
            if element.getparent() is not None:
                element.drop_tree()
            continue
        if element.tag in REMOVE:
            element.drop_tree()
        elif element.tag not in KEEP:
            element.drop_tag()
        else:
            url = web_url(element.get("href"), base, keep_fragment=True) if element.tag == "a" else ""
            spans = {key: element.get(key) for key in ("rowspan", "colspan")}
            element.attrib.clear()
            for key, value in spans.items():
                if element.tag in {"th", "td"} and value and value.isdecimal():
                    element.set(key, value)
            if url:
                element.set("href", url)
                element.set("target", "_blank")
                element.set("rel", "noopener noreferrer")
    root.set("class", "notice-body")
    return root


def split_text(text, token_count, limit=256):
    if token_count(text) <= limit:
        return [text]
    sentences = re.split(r"(?<=[.!?;;·])\s+", text)
    if len(sentences) > 1:
        return [part for sentence in sentences for part in split_text(sentence, token_count, limit)]
    midpoint = len(text) // 2
    left = text.rfind(" ", 0, midpoint)
    right = text.find(" ", midpoint)
    breaks = [index for index in (left, right) if 0 < index < len(text) - 1]
    if len(text) < 2:
        raise ValueError("An input segment exceeds the model's limit.")
    index = min(breaks, key=lambda item: abs(item - midpoint)) if breaks else midpoint
    return split_text(text[:index].strip(), token_count, limit) + split_text(text[index:].strip(), token_count, limit)


class OpusTranslator:
    def __init__(self):
        self.cache = {}
        self.model = None

    def ensure_model(self):
        if self.model is None:
            import torch
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

            self.torch = torch
            self.tokenizer = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=False)
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model = AutoModelForSeq2SeqLM.from_pretrained(MODEL, trust_remote_code=False, weights_only=True)
            self.model.to(self.device).eval()

    def __call__(self, texts):
        greek = list(dict.fromkeys(text for text in texts if GREEK.search(text) and text not in self.cache))
        if not greek:
            return [self.cache.get(text, text) for text in texts]
        self.ensure_model()

        def token_count(value):
            return len(self.tokenizer.encode(value, add_special_tokens=True))

        pieces = {text: split_text(text, token_count) for text in greek}
        missing = list(dict.fromkeys(piece for group in pieces.values() for piece in group if piece not in self.cache))
        for start in range(0, len(missing), 8):
            batch = missing[start:start + 8]
            data = self.tokenizer(batch, padding=True, return_tensors="pt").to(self.device)
            with self.torch.inference_mode():
                tokens = self.model.generate(**data, max_new_tokens=448, num_beams=4)
            for source, output in zip(batch, self.tokenizer.batch_decode(tokens, skip_special_tokens=True), strict=True):
                self.cache[source] = output.strip() or source
        for text, chunks in pieces.items():
            self.cache[text] = " ".join(self.cache[piece] for piece in chunks)
        return [self.cache.get(text, text) for text in texts]


def translate_notice(notice, translate):
    body = clean_body(notice.body, notice.url)
    slots = [(element, field, value) for element in body.iter() for field in ("text", "tail")
             if (value := getattr(element, field)) and value.strip()]
    texts = [notice.title] + [value.strip() for _, _, value in slots]
    title, *values = translate(texts)
    for (element, field, original), value in zip(slots, values, strict=True):
        leading = original[:len(original) - len(original.lstrip())]
        trailing = original[len(original.rstrip()):]
        setattr(element, field, leading + value + trailing)
    return title, html.tostring(body, encoding="unicode", with_tail=False)


def write_page(output, page):
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        handle.write(page)
        temporary = Path(handle.name)
    temporary.replace(path)
    return path
