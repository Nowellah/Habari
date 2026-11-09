import json
import re

from django.conf import settings

from channels.tests.test_gateway import GatewayTestCase
from core.messages import msg, reply_languages, status_words

PLACEHOLDER = re.compile(r"\{\w+\}")
COMMAND_WORDS = ("HELP", "STATUS", "STOP", "PIN", "DISTRICT")
LOCAL = ("lg", "sw", "rn")


def _flat(data, prefix=""):
    out = {}
    for key, value in data.items():
        if isinstance(value, dict):
            out.update(_flat(value, f"{prefix}{key}."))
        else:
            out[f"{prefix}{key}"] = value
    return out


def _load(lang):
    path = settings.SHARED_DIR / f"messages_{lang}.json"
    return _flat(json.loads(path.read_text(encoding="utf8")))


class MessageFilesTests(GatewayTestCase):
    def test_every_local_language_is_available(self):
        for lang in LOCAL:
            self.assertIn(lang, reply_languages())

    def test_every_english_text_has_a_translation(self):
        english = _load("en")
        for lang in LOCAL:
            missing = [k for k in english if k not in _load(lang)]
            self.assertEqual(missing, [], f"{lang} is missing texts")

    def test_placeholders_match_english(self):
        english = _load("en")
        for lang in LOCAL:
            for key, text in _load(lang).items():
                if key in english and key != "_note":
                    self.assertEqual(sorted(PLACEHOLDER.findall(english[key])),
                                     sorted(PLACEHOLDER.findall(text)), f"{lang}.{key}")

    def test_command_words_stay_in_english(self):
        english = _load("en")
        for lang in LOCAL:
            texts = _load(lang)
            for key, text in english.items():
                for word in COMMAND_WORDS:
                    if re.search(rf"\b{word}\b", text) and key in texts:
                        self.assertIn(word, texts[key], f"{lang}.{key} lost {word}")

    def test_translations_are_not_copies_of_english(self):
        english = _load("en")
        for lang in ("sw", "rn"):
            texts = _load(lang)
            same = [k for k in ("menu", "received", "danger", "hurt_ask", "next_keep", "share_more")
                    if texts[k] == english[k]]
            self.assertEqual(same, [], f"{lang} still English")

    def test_status_words_use_the_language(self):
        class Case:
            code = "HB-ABC234"
            status = "received"
        self.assertTrue(status_words(Case, "sw").startswith("Kesi HB-ABC234:"))
        self.assertTrue(status_words(Case, "rn").startswith("Ensonga HB-ABC234:"))


class ConversationInLanguageTests(GatewayTestCase):
    def test_swahili_report_is_answered_in_swahili(self):
        self.send("HELP", language="sw")
        self.send("2", language="sw")
        out = self.send("mtu mmoja anaendelea kuniomba pesa", language="sw")
        self.assertIn("Kesi", out["reply_text"])
        self.assertNotIn("It is not your fault", out["reply_text"])

    def test_runyankore_report_is_answered_in_runyankore(self):
        self.send("HELP", language="rn")
        self.send("2", language="rn")
        out = self.send("omuntu aratera ansaba sente", language="rn")
        self.assertIn("Ensonga", out["reply_text"])
        self.assertNotIn("It is not your fault", out["reply_text"])

    def test_english_text_is_unchanged(self):
        self.assertIn("not in trouble", msg("menu", "en"))
        self.assertIn("huna matatizo", msg("menu", "sw"))
        self.assertIn("toli omu buzibu", msg("menu", "rn"))


class LanguageStaysTests(GatewayTestCase):
    def test_menu_buttons_follow_the_chosen_language(self):
        for lang, first in (("sw", "Hatari"), ("rn", "Akabi"), ("lg", "Akabi"), ("en", "Danger")):
            sender = f"web-{lang}"
            self.send("MENU", channel="web", sender=sender, language=lang)
            out = self.send("REPORT", channel="web", sender=sender, language=lang)
            self.assertEqual(out["state"], "PICK_HARM", lang)
            self.assertEqual(out["options"][0]["label"], first, lang)

    def test_language_is_kept_when_later_text_looks_like_another_language(self):
        self.send("HELP", sender="+256700000777", language="sw")
        out = self.send("someone keeps asking me for money and threatens me", sender="+256700000777")
        self.assertNotIn("It is not your fault", out["reply_text"])
