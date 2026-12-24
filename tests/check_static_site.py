#!/usr/bin/env python3
"""Check the three Enderloom information pages without network or a build."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import unittest
import re

ROOT = Path(__file__).resolve().parents[1]
PAGES = ("index.html", "privacy.html", "terms.html")


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class StaticSiteTests(unittest.TestCase):
    def test_first_link_skips_to_focusable_main(self):
        for name in PAGES:
            with self.subTest(page=name):
                tags = Page(ROOT / name).tags
                links = [attrs for tag, attrs in tags if tag == "a"]
                self.assertEqual(links[0].get("href"), "#main")
                self.assertIn("skip", links[0].get("class", "").split())
                mains = [attrs for tag, attrs in tags if tag == "main"]
                self.assertEqual(len(mains), 1)
                self.assertEqual(mains[0].get("id"), "main")
                self.assertEqual(mains[0].get("tabindex"), "-1")
                self.assertEqual(sum(attrs.get("id") == "main" for _, attrs in tags), 1)

    def test_local_navigation_and_robots_intent(self):
        for name in PAGES:
            with self.subTest(page=name):
                tags = Page(ROOT / name).tags
                self.assertIn(
                    ("meta", {"name": "robots", "content": "noindex,nofollow,noarchive"}),
                    tags,
                )
                for _, attrs in tags:
                    value = attrs.get("href") or attrs.get("src")
                    if not value:
                        continue
                    url = urlsplit(value)
                    if url.scheme or url.netloc:
                        continue  # Outbound availability is a separate live check.
                    dest = ROOT / (url.path or name)
                    if dest.is_dir():
                        dest = dest / "index.html"
                    self.assertTrue(dest.resolve().is_relative_to(ROOT), value)
                    self.assertTrue(dest.is_file(), value)
                    if url.fragment:
                        ids = [attrs.get("id") for _, attrs in Page(dest).tags]
                        self.assertIn(url.fragment, ids, value)

    def test_narrow_navigation_can_wrap(self):
        css = (ROOT / "style.css").read_text(encoding="utf-8")
        mobile = css.split("@media(max-width:480px)", 1)[1]
        for selector in ("header", "nav"):
            with self.subTest(selector=selector):
                rule = re.search(r"\b" + selector + r"\s*\{([^}]*)\}", mobile)
                self.assertIsNotNone(rule)
                self.assertIn("flex-wrap:wrap", rule.group(1))
        self.assertIn(".skip:focus", css)


if __name__ == "__main__":
    unittest.main()
