from io import StringIO
from unittest import mock

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from core.models import Officer

PASSWORD = "a-long-test-passphrase-91"


def run(*args, passwords=(PASSWORD, PASSWORD)):
    out = StringIO()
    with mock.patch("core.management.commands.create_officer.getpass", side_effect=list(passwords)):
        call_command("create_officer", *args, stdout=out)
    return out.getvalue()


class CreateOfficerTests(TestCase):
    def test_creates_an_officer_in_the_officer_group(self):
        run("maria", "--languages", "lg", "en", "--district", "Kampala", "--skills", "cyber")
        user = User.objects.get(username="maria")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertTrue(user.groups.filter(name="officer").exists())
        officer = Officer.objects.get(user=user)
        self.assertEqual(officer.languages, ["lg", "en"])
        self.assertEqual(officer.district, "Kampala")

    def test_supervisor_has_no_officer_record(self):
        run("lead", "--supervisor")
        self.assertTrue(User.objects.get(username="lead").groups.filter(name="supervisor").exists())
        self.assertFalse(Officer.objects.filter(user__username="lead").exists())

    def test_existing_user_is_refused(self):
        User.objects.create_user("maria", password="x")
        with self.assertRaises(CommandError):
            run("maria")

    def test_mismatched_or_weak_passwords_are_refused(self):
        with self.assertRaises(CommandError):
            run("a1", passwords=(PASSWORD, "different-pass-123"))
        with self.assertRaises(CommandError):
            run("a2", passwords=("12345678", "12345678"))
        self.assertFalse(User.objects.filter(username__in=["a1", "a2"]).exists())

    def test_unknown_language_is_refused(self):
        with self.assertRaises(CommandError):
            run("a3", "--languages", "xx")
