import json
import tempfile
import unittest
from pathlib import Path

from collect import LIMIT, checked, collect, parse_feed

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
