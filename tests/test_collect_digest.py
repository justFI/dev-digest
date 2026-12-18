import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from scripts import collect_digest


class SafeUrlTests(unittest.TestCase):
    def test_only_http_and_https_urls_are_accepted(self):
        self.assertTrue(collect_digest.is_safe_http_url("https://example.com/story"))
        self.assertTrue(collect_digest.is_safe_http_url("http://example.com/story"))
        self.assertFalse(collect_digest.is_safe_http_url("javascript:alert(1)"))
        self.assertFalse(collect_digest.is_safe_http_url("//example.com/story"))
        self.assertFalse(collect_digest.is_safe_http_url("https:///story"))

    def test_feed_items_with_unsafe_links_are_ignored(self):
        response = Mock()
        response.content = b"<rss />"
        feed = SimpleNamespace(
            entries=[
                {
                    "title": "Unsafe link",
                    "link": "javascript:alert(1)",
                    "summary": "A sufficiently long summary.",
                },
                {
                    "title": "Safe link",
                    "link": "https://example.com/story",
                    "summary": "A sufficiently long summary.",
                },
            ]
        )
        with (
            patch.object(collect_digest.requests, "get", return_value=response),
            patch.object(collect_digest.feedparser, "parse", return_value=feed),
        ):
            items = collect_digest.fetch_feed("https://example.com/feed", "test")

        self.assertEqual([item["title"] for item in items], ["Safe link"])

    def test_unsafe_media_urls_are_ignored(self):
        entry = {
            "media_content": [
                {"url": "javascript:alert(1)"},
                {"url": "https://example.com/image.png"},
            ]
        }

        self.assertEqual(
            collect_digest.extract_media(entry, ""),
            ["https://example.com/image.png"],
        )

    def test_search_index_includes_ai_summary(self):
        config = {"categories": [{"id": "ai", "name": "AI"}]}
        items = {
            "ai": [
                {
                    "title": "Example",
                    "describe": "Description text",
                    "ai_summary": "Distinctive summary phrase",
                    "origin_url": "https://example.com/story",
                    "source_label": "Example feed",
                    "media": [],
                }
            ]
        }

        rendered = collect_digest.render_html(items, config)

        self.assertIn(
            'data-text="description text distinctive summary phrase"',
            rendered,
        )


if __name__ == "__main__":
    unittest.main()
