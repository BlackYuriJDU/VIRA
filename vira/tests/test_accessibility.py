"""Static accessibility smoke checks for the server-rendered UI."""
from __future__ import annotations

import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "vira" / "web" / "static"


class _AuditParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lang = ""
        self.labels = set()
        self.controls = []
        self.images = []
        self.buttons = []
        self.headings = []
        self.ids = set()
        self.skip_links = []
        self.tabindex = []
        self._stack = []
        self._open_buttons = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "html":
            self.lang = values.get("lang", "")
        if values.get("id"):
            self.ids.add(values["id"])
        if tag == "label" and values.get("for"):
            self.labels.add(values["for"])
        if tag == "img":
            self.images.append(values)
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.headings.append((tag, values))
        if tag == "a" and "skip-link" in (values.get("class") or "").split():
            self.skip_links.append(values)
        if tag in {"input", "select", "textarea"}:
            self.controls.append((tag, values, "label" in self._stack))
        if tag == "button":
            entry = {"attrs": values, "text": []}
            self.buttons.append(entry)
            self._open_buttons.append(entry)
        if "tabindex" in values:
            self.tabindex.append(values["tabindex"])
        if tag not in {"input", "img", "br", "hr", "meta", "link", "source"}:
            self._stack.append(tag)

    def handle_data(self, data):
        text = data.strip()
        if not text:
            return
        for button in self._open_buttons:
            button["text"].append(text)

    def handle_endtag(self, tag):
        if tag == "button" and self._open_buttons:
            self._open_buttons.pop()
        if tag in self._stack:
            while self._stack and self._stack.pop() != tag:
                pass


def _audit(name: str) -> _AuditParser:
    parser = _AuditParser()
    parser.feed((STATIC / name).read_text(encoding="utf-8"))
    return parser


class AccessibilitySmokeTests(unittest.TestCase):
    def test_every_page_declares_language_and_heading(self):
        for name in ("dashboard.html", "chat.html", "login.html", "forgot.html"):
            with self.subTest(page=name):
                parser = _audit(name)
                self.assertTrue(parser.lang)
                self.assertTrue(any(tag == "h1" for tag, _ in parser.headings))

    def test_images_have_alt_text(self):
        for name in ("dashboard.html", "chat.html", "login.html", "forgot.html"):
            with self.subTest(page=name):
                for image in _audit(name).images:
                    self.assertIn("alt", image, image.get("src"))

    def test_form_controls_have_accessible_names(self):
        for name in ("dashboard.html", "chat.html", "login.html", "forgot.html"):
            parser = _audit(name)
            for tag, attrs, in_label in parser.controls:
                if attrs.get("type") in {"hidden", "submit"}:
                    continue
                named = (
                    attrs.get("aria-label")
                    or attrs.get("aria-labelledby")
                    or attrs.get("title")
                    or attrs.get("id") in parser.labels
                    or in_label
                )
                with self.subTest(page=name, control=attrs.get("id") or tag):
                    self.assertTrue(named, f"{name}: {tag} {attrs.get('id')}")

    def test_icon_only_buttons_have_names(self):
        for name in ("dashboard.html", "chat.html"):
            parser = _audit(name)
            for button in parser.buttons:
                text = " ".join(button["text"]).strip()
                attrs = button["attrs"]
                if text:
                    continue
                with self.subTest(page=name, button=attrs.get("id")):
                    self.assertTrue(attrs.get("aria-label") or attrs.get("title"))

    def test_keyboard_navigation_contract(self):
        for name in ("dashboard.html", "chat.html", "login.html", "forgot.html"):
            parser = _audit(name)
            for value in parser.tabindex:
                with self.subTest(page=name, tabindex=value):
                    self.assertLessEqual(int(value), 0, "positive tabindex breaks tab order")

        for name, target in (("dashboard.html", "main"), ("chat.html", "chat-main")):
            parser = _audit(name)
            with self.subTest(page=name):
                self.assertTrue(parser.skip_links, "missing skip link")
                self.assertEqual(parser.skip_links[0].get("href"), f"#{target}")
                self.assertIn(target, parser.ids)

    def test_focus_visible_styles_exist(self):
        for name in ("style.css", "chat.css"):
            with self.subTest(stylesheet=name):
                css = (STATIC / name).read_text(encoding="utf-8")
                self.assertIn(":focus-visible", css)
                self.assertIn("outline", css)


if __name__ == "__main__":
    unittest.main()
