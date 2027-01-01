from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from html.parser import HTMLParser
from pathlib import Path
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.parse import quote, urljoin
from urllib.request import urlopen


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.footer_links = []
        self.in_footer = False
        self.assets = set()
        self.headings = 0

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if tag == "footer":
            self.in_footer = True
        if "id" in attributes:
            self.ids.add(attributes["id"])
        if tag == "h1":
            self.headings += 1
        if tag == "a":
            self.links.append(attributes.get("href", ""))
            if self.in_footer:
                self.footer_links.append(attributes.get("href", ""))
        if tag == "img":
            self.assets.add(attributes["src"])
        if tag == "link" and attributes.get("rel") in ("stylesheet", "icon", "preload"):
            self.assets.add(attributes["href"])

    def handle_endtag(self, tag):
        if tag == "footer":
            self.in_footer = False


class RequestHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        site = Path(__file__).resolve().parents[1] / "docs"
        cls.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(RequestHandler, directory=str(site))
        )
        cls.thread = Thread(target=cls.server.serve_forever)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def test_homepage(self):
        with urlopen(self.base_url + "/", timeout=5) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers.get_content_type(), "text/html")
            html = response.read().decode("utf-8")
        self.assertIn("<title>Equipped Workouts | Put Your Gear to Work</title>", html)
        self.assertIn('name="viewport"', html)
        self.assertIn('name="description"', html)
        self.assertIn("In development for Android", html)
        self.assertNotIn("<script", html)
        page = Page()
        page.feed(html)
        self.assertEqual(page.headings, 1)

    def test_custom_domain(self):
        with urlopen(self.base_url + "/CNAME", timeout=5) as response:
            self.assertEqual(response.read().decode("utf-8").strip(), "equippedworkouts.com")

    def test_page_links_and_assets(self):
        external_references = {
            "https://policies.google.com/privacy",
            "https://developer.android.com/identity/data/autobackup",
            "https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement",
        }
        for path in ("/", "/privacy/"):
            with urlopen(self.base_url + path, timeout=5) as response:
                page = Page()
                page.feed(response.read().decode("utf-8"))
            for link in page.links:
                with self.subTest(page=path, link=link):
                    if link.startswith("#"):
                        self.assertIn(link[1:], page.ids)
                    elif link.startswith("https://"):
                        self.assertIn(link, external_references)
                    elif link.startswith("mailto:"):
                        self.assertEqual(link, "mailto:contact@equippedworkouts.com")
                    else:
                        self.assertIn(link, ("/", "/privacy/"), "No unpublished destinations")
                        with urlopen(self.base_url + link, timeout=5) as response:
                            self.assertEqual(response.status, 200)
            self.assertTrue(page.assets)
            for asset in page.assets:
                with self.subTest(page=path, asset=asset):
                    self.assertFalse(asset.startswith(("http:", "https:", "//")))
                    with urlopen(urljoin(self.base_url + path, asset), timeout=5) as response:
                        self.assertEqual(response.status, 200)
                        self.assertTrue(response.read())

    def test_privacy_draft_and_footer_navigation(self):
        with urlopen(self.base_url + "/", timeout=5) as response:
            home = Page()
            home.feed(response.read().decode("utf-8"))
        self.assertIn("/privacy/", home.footer_links)
        with urlopen(self.base_url + "/privacy/", timeout=5) as response:
            self.assertEqual(response.headers.get_content_type(), "text/html")
            html = response.read().decode("utf-8")
        page = Page()
        page.feed(html)
        self.assertEqual(page.headings, 1)
        self.assertIn("/", page.footer_links)
        self.assertIn("<title>Privacy Policy | Equipped Workouts</title>", html)
        self.assertIn('href="https://equippedworkouts.com/privacy/"', html)
        self.assertIn('name="robots" content="noindex"', html)
        self.assertIn('aria-label="Draft status"', html)
        self.assertIn("published under the name Layman Works", html)
        self.assertIn("mailto:contact@equippedworkouts.com", page.links)
        self.assertNotIn("No contact address has been selected", html)
        self.assertNotIn("Cloudflare", html)
        self.assertNotIn("personal email address", html)
        self.assertTrue({"app-data", "android-backup", "deletion", "website", "privacy-contact"} <= page.ids)
        self.assertNotIn("<script", html)
        self.assertNotIn("<form", html)
        self.assertNotIn("<iframe", html)

    def test_jekyll_is_disabled(self):
        with urlopen(self.base_url + "/.nojekyll", timeout=5) as response:
            self.assertEqual(response.status, 200)

    def test_approved_art_supports_the_app(self):
        for asset in ("red-hero.webp", "red-sandbag.webp"):
            with self.subTest(asset=asset):
                with urlopen(self.base_url + "/assets/" + asset, timeout=5) as response:
                    self.assertEqual(response.headers.get_content_type(), "image/webp")
                    image = response.read()
                    self.assertEqual(image[:4], b"RIFF")
                    self.assertEqual(image[8:12], b"WEBP")
        with urlopen(self.base_url + "/", timeout=5) as response:
            html = response.read().decode("utf-8")
        self.assertIn('class="hero-art"', html)
        self.assertIn('class="phone"', html)
        self.assertIn('class="equipment-action"', html)
        self.assertIn('src="assets/red-sandbag.webp"', html)
        for label in ("Kettlebells", "Sandbags", "Clubs", "Ropes"):
            self.assertIn(f"<h3>{label}</h3>", html)
        self.assertNotIn("Meet Red", html)
        self.assertNotIn("meet-red", html)

    def test_repository_files_are_not_published(self):
        for path in (
            "README.md", "PRIVACY_AUDIT.md", "mise.toml", "scripts/verify.py", "scripts/verify-browser.mjs",
            "scripts/prepare-red-art.sh", "art/red/Red Masked Hero in Athletic Shorts.png",
            "art/red/Red Masked Hero with Kettlebell.png",
            "art/red/Red Masked Hero Carrying Sandbag.png",
        ):
            with self.subTest(path=path):
                with self.assertRaises(HTTPError) as error:
                    urlopen(self.base_url + "/" + quote(path), timeout=5).close()
                self.addCleanup(error.exception.close)
                self.assertEqual(error.exception.code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
