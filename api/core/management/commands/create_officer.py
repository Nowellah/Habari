"""Create one officer (or supervisor) account for the dashboard.

    python manage.py create_officer maria --languages lg en --district Kampala --skills cyber
    python manage.py create_officer esther --supervisor

The password is asked for on the screen and never taken from the command line.
"""
from getpass import getpass

from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from core.models import Officer

LANGUAGES = {"en", "lg", "rn", "sw"}


class Command(BaseCommand):
    help = "Create an officer or supervisor account for the dashboard."

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("--languages", nargs="+", default=["en"], help="Languages spoken: en lg rn sw")
        parser.add_argument("--skills", nargs="*", default=[], help="For example cyber child_protection counselling")
        parser.add_argument("--district", default="", help="District the officer covers")
        parser.add_argument("--on-call", action="store_true", help="Page this officer for severity 4 cases")
        parser.add_argument("--supervisor", action="store_true", help="Supervisor who can reassign cases")

    def read_password(self):
        first = getpass("Password: ")
        if first != getpass("Password (again): "):
            raise CommandError("The passwords do not match.")
        try:
            validate_password(first)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages))
        return first

    def handle(self, *args, **opts):
        username = opts["username"].strip()
        if not username:
            raise CommandError("A username is needed.")
        if User.objects.filter(username=username).exists():
            raise CommandError(f"The user {username} already exists.")
        unknown = set(opts["languages"]) - LANGUAGES
        if unknown:
            raise CommandError(f"Unknown language: {', '.join(sorted(unknown))}. Use en, lg, rn or sw.")

        password = self.read_password()
        role = "supervisor" if opts["supervisor"] else "officer"
        group, _ = Group.objects.get_or_create(name=role)
        user = User.objects.create_user(username=username, password=password)
        user.groups.add(group)
        if not opts["supervisor"]:
            Officer.objects.create(user=user, languages=opts["languages"], skills=opts["skills"],
                                   district=opts["district"], on_call=opts["on_call"])
        self.stdout.write(self.style.SUCCESS(f"Created {role} {username}."))
