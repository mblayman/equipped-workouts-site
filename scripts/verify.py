from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen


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
        self.assertIn("<title>Equipped Workouts</title>", html)
        self.assertIn("<h1>Equipped Workouts</h1>", html)
        self.assertIn('name="viewport"', html)

    def test_custom_domain_is_not_enabled_yet(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.base_url + "/CNAME", timeout=5).close()
        self.addCleanup(error.exception.close)
        self.assertEqual(error.exception.code, 404)

    def test_jekyll_is_disabled(self):
        with urlopen(self.base_url + "/.nojekyll", timeout=5) as response:
            self.assertEqual(response.status, 200)

    def test_repository_files_are_not_published(self):
        for path in ("README.md", "mise.toml", "scripts/verify.py"):
            with self.subTest(path=path):
                with self.assertRaises(HTTPError) as error:
                    urlopen(self.base_url + "/" + path, timeout=5).close()
                self.addCleanup(error.exception.close)
                self.assertEqual(error.exception.code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
