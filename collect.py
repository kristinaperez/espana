"""Manual RSS/Atom intake. No writes to the website."""
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit, parse_qsl, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
QUEUE = Path.home() / ".espana-lecturas" / "candidates.json"
LIMIT = 4 * 1024 * 1024
ATOM = "{http://www.w3.org/2005/Atom}"


def checked(url, origin):
    parts = urlsplit(url)
    host = urlsplit(origin).hostname.removeprefix("www.")
    if (parts.scheme != "https" or parts.netloc.lower() not in {host, "www." + host}
            or "\\" in url or any(c.isspace() for c in url)):
        raise ValueError("Unexpected URL: " + url)
    return parts


class Redirects(HTTPRedirectHandler):
    max_redirections = 4

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        checked(newurl, req.full_url)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def day(raw):
    for parse in (datetime.fromisoformat, parsedate_to_datetime):
        try:
            return parse(raw.strip()).date().isoformat()
        except (ValueError, OverflowError, TypeError):
            pass
    return None


def parse_feed(xml, source):
    if len(xml) > LIMIT:
        raise ValueError(f"Feed exceeds {LIMIT} bytes")
    # Some sites print blank lines before the XML declaration.
    xml = xml.lstrip()
    if xml[:14].lower() == b"<!doctype html" or xml[:5].lower() == b"<html":
        raise ValueError("HTML page instead of a feed")
    if b"<!DOCTYPE" in xml.upper() or b"\0" in xml:
        raise ValueError("Unsupported XML")
    root = ET.fromstring(xml)
    atom = root.tag == ATOM + "feed"
    if not atom and (root.tag != "rss" or root.find("channel") is None):
        raise ValueError("Expected RSS or Atom")
    entries = root.findall(ATOM + "entry" if atom else "channel/item")
    if not entries:
        raise ValueError("Feed has no entries")
    results = {}
    for entry in entries:
        if atom:
            link = next((e.get("href") for e in entry.findall(ATOM + "link")
                         if e.get("rel", "alternate") == "alternate"
                         and e.get("type", "text/html") == "text/html"), None)
        else:
            link = entry.findtext("link")
        if not link or not link.strip():
            continue
        # Unfilled newsletter placeholder: ?adt_ei={{ email }}
        link = re.sub(r"([?&])adt_ei=[^&#]*", r"\1", link.strip())
        try:
            parts = checked(urljoin(source["site"], link), source["site"])
        except ValueError:
            continue
        query = urlencode([(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                           if not k.lower().startswith("utm_") and k.lower() not in ("fbclid", "gclid")])
        url = parts._replace(netloc=parts.netloc.lower(), fragment="", query=query).geturl()
        title = entry.findtext(ATOM + "title" if atom else "title", "")
        plain = re.sub(r"<[^>]*>", "", unescape(title))
        date = day(entry.findtext(ATOM + "published" if atom else "pubDate", ""))
        results.setdefault(url, dict(title=" ".join(plain.split())[:300], publishedAt=date, url=url))
    if not results:
        raise ValueError("No matching article links")
    return list(results.values())


def fetch(source):
    feed = source["feed"]
    # feedHost: exact external feed host approved by the editor in feeds.json.
    # Article links must still belong to the site.
    checked(feed, "https://" + source["feedHost"] if "feedHost" in source else source["site"])
    request = Request(feed, headers={"User-Agent": "EspanaLecturas/1.0"})
    with build_opener(Redirects()).open(request, timeout=8) as response:
        checked(response.geturl(), feed)
        return parse_feed(response.read(LIMIT + 1), source)


def worker(source):
    # Bound total time even for a slow stream or repeated redirects.
    run = subprocess.run([sys.executable, __file__, "--one", json.dumps(source)],
                         capture_output=True, timeout=18)
    if run.returncode:
        raise ValueError(run.stderr.decode(errors="replace").strip().splitlines()[-1])
    return json.loads(run.stdout)


def collect(sources, queue=QUEUE, load=worker):
    previous = json.loads(queue.read_text("utf8")) if queue.exists() else {}
    output, seen = {}, set()
    for source in sources:
        name = source["name"]
        if not source.get("enabled", True):
            continue
        try:
            rows = load(source)
            print(name, len(rows))
        except (ValueError, OSError, subprocess.TimeoutExpired) as error:
            print(name, error, file=sys.stderr)
            rows = previous.get(name, [])
        output[name] = []
        for row in rows:
            if row["url"] not in seen:
                output[name].append(row)
                seen.add(row["url"])
    queue.parent.mkdir(parents=True, exist_ok=True)
    temp = queue.with_suffix(".tmp")
    temp.write_text(json.dumps(output, ensure_ascii=False, indent=2), "utf8")
    temp.replace(queue)
    print(queue)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--one"]:
        print(json.dumps(fetch(json.loads(sys.argv[2]))))
    else:
        collect(json.loads((ROOT / "data/feeds.json").read_text("utf8")))
