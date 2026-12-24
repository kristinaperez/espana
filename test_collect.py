import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request

from collect import LIMIT, Redirects, checked, collect, fetch, parse_feed

SOURCE = {"name": "A", "site": "https://example.org/"}


class Intake(unittest.TestCase):
    def test_rss(self):
        xml = b"""<rss version="2.0"><channel>
          <item><title><![CDATA[<b>Local</b>]]></title><description>secret</description>
          <link>https://example.org/post?utm_source=x</link>
          <pubDate>Sat, 05 Dec 2026 12:00:00 GMT</pubDate></item>
          <item><link>https://example.org/post#top</link></item>
          <item><link>https://other.example/post</link></item>
        </channel></rss>"""
        self.assertEqual(parse_feed(xml, SOURCE), [
            dict(title="Local", url="https://example.org/post", publishedAt="2026-12-05")])

    def test_atom_without_publication_date(self):
        xml = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
          <title>News</title><link rel="self" href="/api"/><link href="/story"/>
          <updated>2026-12-01T10:00:00Z</updated><content>secret</content>
        </entry></feed>"""
        self.assertEqual(parse_feed(xml, SOURCE), [
            dict(title="News", url="https://example.org/story", publishedAt=None)])

    def test_limits(self):
        for url in ["https://example.org.fake/", "http://example.org/", "https://user@example.org/"]:
            with self.assertRaises(ValueError):
                checked(url, SOURCE["site"])
        with self.assertRaises(ValueError):
            parse_feed(b"x" * (LIMIT + 1), SOURCE)

    def test_blank_lines_before_declaration(self):
        xml = (b'\n<?xml version="1.0" encoding="UTF-8"?><rss><channel><item>'
               b"<link>https://example.org/post</link></item></channel></rss>")
        self.assertEqual(parse_feed(xml, SOURCE)[0]["url"], "https://example.org/post")

    def test_rejected_documents(self):
        for xml, reason in [
                (b"\n<!doctype html><html></html>", "HTML page"),
                (b'<!DOCTYPE rss [<!ENTITY a "b">]><rss><channel/></rss>', "Unsupported XML"),
                (b"<rss><channel/></rss>", "no entries"),
                (b"x" * (LIMIT + 1), "exceeds")]:
            with self.assertRaisesRegex(ValueError, reason):
                parse_feed(xml, SOURCE)

    def test_newsletter_placeholder(self):
        def parse(link):
            return parse_feed(f"<rss><channel><item><link>{link}</link></item></channel></rss>".encode(), SOURCE)

        for link in ["https://example.org/post/?adt_ei={{ email }}",
                     "https://example.org/post/?adt_ei={{ email }}&amp;utm_source=x#top"]:
            self.assertEqual(parse(link)[0]["url"], "https://example.org/post/")
        self.assertEqual(parse("https://example.org/post/?a=1&amp;adt_ei={{ email }}")[0]["url"],
                         "https://example.org/post/?a=1")
        for link in ["https://example.org/post/?a={{ email }}", "https://example.org/a b?adt_ei=x",
                     "https://other.example/?adt_ei={{ email }}"]:
            with self.assertRaisesRegex(ValueError, "No matching"):
                parse(link)

    def test_feed_host(self):
        feed = "https://feeds.example.net/a"
        with patch("collect.build_opener") as opener:
            response = opener.return_value.open.return_value.__enter__.return_value
            response.geturl.return_value = feed
            response.read.return_value = (b"<rss><channel><item><link>https://example.org/post</link></item>"
                                          b"<item><link>https://feeds.example.net/x</link></item></channel></rss>")
            rows = fetch({**SOURCE, "feed": feed, "feedHost": "feeds.example.net"})
            self.assertEqual([row["url"] for row in rows], ["https://example.org/post"])
            opener.reset_mock()
            for source in [{"feed": feed}, {"feed": feed, "feedHost": "example.net"},
                           {"feed": "http://feeds.example.net/a", "feedHost": "feeds.example.net"}]:
                with self.assertRaises(ValueError):
                    fetch({**SOURCE, **source})
            opener.assert_not_called()

    def test_redirects(self):
        request = Request("https://feeds.example.net/a")
        for url in ["http://feeds.example.net/a", "https://example.org/a", "https://127.0.0.1/"]:
            with self.assertRaises(ValueError):
                Redirects().redirect_request(request, None, 302, "", {}, url)

    def test_outage(self):
        def load(source):
            if source["name"] == "A":
                raise TimeoutError("simulated outage")
            return [{"url": "https://example.com/new"}]

        with tempfile.TemporaryDirectory() as tmp:
            queue = Path(tmp) / "queue.json"
            old = [{"url": "https://example.org/old"}]
            queue.write_text(json.dumps({"A": old}))
            collect([SOURCE, {"name": "B"}], queue, load)
            self.assertEqual(json.loads(queue.read_text()), {"A": old, "B": load({"name": "B"})})
