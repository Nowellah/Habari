import json
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from channels.gateway import _pin_hash
from core import tracking
from core.models import Case, Message, Reporter


def make_case(**kw):
    reporter = Reporter.objects.create(pseudo_id="p-track", channel="web")
    defaults = dict(code="HB-TRK001", reporter=reporter, channel="web", severity=3, summary="private details")
    return Case.objects.create(**{**defaults, **kw})


class TrackingTests(TestCase):
    def post(self, code="HB-TRK001", word=""):
        return self.client.post("/api/case-status", json.dumps({"code": code, "word": word}), content_type="application/json")

    def setUp(self):
        cache.clear()

    def test_a_new_case_is_received_and_waiting(self):
        make_case()
        data = self.post().json()
        self.assertEqual([s["state"] for s in data["steps"]], ["done", "current", "todo", "todo", "todo", "todo"])
        self.assertFalse(data["closed"])
        self.assertIn("within 2 hours", data["goal"])

    def test_progress_marks_earlier_steps_done_and_the_current_one(self):
        case = make_case(status=Case.Status.IN_PROGRESS, ack_at=timezone.now())
        data = tracking.track(case)
        self.assertEqual([s["state"] for s in data["steps"]], ["done", "done", "done", "current", "todo", "todo"])
        self.assertEqual(data["goal"], "")

    def test_a_closed_case_shows_how_long_it_took_and_skips_what_it_did_not_need(self):
        opened = timezone.now() - timedelta(days=3, hours=4)
        case = make_case(created_at=opened, status=Case.Status.CLOSED, closed_at=opened + timedelta(hours=5))
        data = tracking.track(case)
        self.assertTrue(data["closed"])
        self.assertEqual(data["took"], "5 hours")
        self.assertEqual(data["steps"][3]["state"], "skipped")
        self.assertEqual(data["steps"][5]["state"], "done")
        self.assertEqual(data["steps"][-1]["title"], "Closed")

    def test_an_open_case_counts_up_from_when_it_was_made(self):
        make_case(created_at=timezone.now() - timedelta(hours=2, minutes=10))
        self.assertEqual(self.post().json()["took"], "2 hours 10 min")

    def test_nothing_private_is_returned(self):
        case = make_case(category="sextortion", alleged_role="family")
        body = json.dumps(tracking.track(case))
        for secret in ("private details", "sextortion", "family", "severity"):
            self.assertNotIn(secret, body)

    def test_messages_for_the_child_are_shown_but_not_what_the_child_wrote(self):
        case = make_case()
        Message.objects.create(case=case, direction="in", text="my secret words", channel="web")
        Message.objects.create(case=case, direction="out", text="A helper is looking at this.", channel="web")
        data = self.post().json()
        self.assertEqual([m["text"] for m in data["messages"]], ["A helper is looking at this."])

    def test_unknown_code_is_a_gentle_404(self):
        r = self.post("HB-NOPE99")
        self.assertEqual(r.status_code, 404)
        self.assertIn("could not find", r.json()["message"])

    def test_a_secret_word_is_needed_when_one_was_set_and_wrong_guesses_are_limited(self):
        case = make_case()
        case.reporter.pin_hash = _pin_hash(case.reporter, "mango")
        case.reporter.save()
        self.assertEqual(self.post().status_code, 403)
        self.assertEqual(self.post(word="wrong").status_code, 403)
        self.assertEqual(self.post(word="MANGO").status_code, 200)
        for _ in range(8):
            self.post(word="guess")
        self.assertEqual(self.post(word="mango").status_code, 429)

    def test_the_code_is_not_case_sensitive(self):
        make_case()
        self.assertEqual(self.post("hb-trk001").status_code, 200)

    def test_human_durations(self):
        self.assertEqual(tracking.human(20), "less than a minute")
        self.assertEqual(tracking.human(60), "1 minute")
        self.assertEqual(tracking.human(3 * 86400 + 100), "3 days")


class CaseReplyTests(TestCase):
    def setUp(self):
        cache.clear()
        self.case = make_case(severity=2, pick="3")

    def post(self, **body):
        return self.client.post("/api/case-reply", body, content_type="application/json")

    def test_child_can_reply_to_the_officer(self):
        r = self.post(code=self.case.code, text="I am at my aunt's house now")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(self.case.messages.filter(direction="in", text__contains="aunt").exists())

    def test_reply_reopens_a_closed_case(self):
        self.case.status = Case.Status.CLOSED
        self.case.save(update_fields=["status"])
        self.post(code=self.case.code, text="He came again")
        self.assertNotEqual(Case.objects.get(pk=self.case.pk).status, Case.Status.CLOSED)

    def test_empty_reply_is_rejected(self):
        self.assertEqual(self.post(code=self.case.code, text="  ").status_code, 400)

    def test_unknown_code_is_not_found(self):
        self.assertEqual(self.post(code="HB-NOPE00", text="hello").status_code, 404)

    def test_secret_word_is_required_when_one_was_set(self):
        from channels.gateway import _pin_hash
        owner = self.case.reporter
        owner.pin_hash = _pin_hash(owner, "blue")
        owner.save(update_fields=["pin_hash"])
        self.assertEqual(self.post(code=self.case.code, text="hi").status_code, 403)
        self.assertEqual(self.post(code=self.case.code, text="hi", word="red").status_code, 403)
        self.assertEqual(self.post(code=self.case.code, text="hi", word="blue").status_code, 200)


class VoiceReplyTests(TestCase):
    AUDIO = b"\x1a\x45\xdf\xa3" + b"\x00" * 400

    def setUp(self):
        import shutil, tempfile
        from django.test import override_settings
        cache.clear()
        self.media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(shutil.rmtree, self.media, True)
        self.case = make_case(severity=2, pick="3")

    def test_voice_message_is_listed_and_playable_for_its_owner(self):
        from channels import voice_replies
        name = voice_replies.save(self.AUDIO)
        self.case.messages.create(direction="out", text=voice_replies.marker(name), channel="web")
        track = self.client.post("/api/case-status", json.dumps({"code": self.case.code}), content_type="application/json").json()
        self.assertEqual(track["messages"][0]["audio"], name)
        r = self.client.post("/api/case-audio", json.dumps({"code": self.case.code, "file": name}), content_type="application/json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "audio/webm")

    def test_a_file_not_on_the_case_or_an_odd_name_is_not_found(self):
        from channels import voice_replies
        name = voice_replies.save(self.AUDIO)
        for file in (name, "../../etc/passwd"):
            r = self.client.post("/api/case-audio", json.dumps({"code": self.case.code, "file": file}), content_type="application/json")
            self.assertEqual(r.status_code, 404)

    def test_only_real_audio_is_stored(self):
        from channels import voice_replies
        self.assertIsNone(voice_replies.save(b"not audio at all" * 40))
        self.assertIsNone(voice_replies.save(b"OggS"))
        self.assertIsNotNone(voice_replies.save(b"OggS" + b"\x00" * 400))


class CaseVoiceTests(TestCase):
    def setUp(self):
        import shutil, tempfile
        from django.test import override_settings
        cache.clear()
        media = tempfile.mkdtemp()
        override = override_settings(MEDIA_ROOT=media)
        override.enable()
        self.addCleanup(override.disable)
        self.addCleanup(shutil.rmtree, media, True)
        self.case = make_case(severity=2, pick="3")

    def post(self, data, name="voice.wav", **extra):
        from django.core.files.uploadedfile import SimpleUploadedFile
        body = {"code": self.case.code, "audio": SimpleUploadedFile(name, data, content_type="audio/wav"), **extra}
        return self.client.post("/api/case-voice", body)

    WAV = b"RIFF" + b"\x00" * 4 + b"WAVE" + b"\x00" * 100

    def test_voice_note_joins_the_same_case_and_reopens_it(self):
        self.case.status = Case.Status.CLOSED
        self.case.save(update_fields=["status"])
        r = self.post(self.WAV)
        self.assertEqual(r.status_code, 200)
        case = Case.objects.get(pk=self.case.pk)
        self.assertNotEqual(case.status, Case.Status.CLOSED)
        self.assertEqual(case.evidence.filter(kind="voice_note").count(), 1)
        self.assertTrue(case.messages.filter(direction="in").exists())

    def test_not_a_wav_file_is_refused(self):
        self.assertEqual(self.post(b"not audio" * 30).status_code, 400)

    def test_wrong_secret_word_is_refused(self):
        from channels.gateway import _pin_hash
        owner = self.case.reporter
        owner.pin_hash = _pin_hash(owner, "blue")
        owner.save(update_fields=["pin_hash"])
        self.assertEqual(self.post(self.WAV, word="red").status_code, 403)
        self.assertEqual(self.post(self.WAV, word="blue").status_code, 200)
