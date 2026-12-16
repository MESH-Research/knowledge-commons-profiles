from django.db import migrations
from django.db import models


def mark_pending_new_emails(apps, schema_editor):
    """
    Rows that predate the flow column all take its default. Pick out the
    ones that are really a secondary email waiting to be confirmed: there
    the "sub" is an email address rather than a CI Logon identifier, which
    is always a URL.
    """
    EmailVerification = apps.get_model("cilogon", "EmailVerification")
    EmailVerification.objects.filter(sub__contains="@").exclude(
        sub__contains="://"
    ).update(flow="new_email")


class Migration(migrations.Migration):

    dependencies = [
        ("cilogon", "0016_seed_maintenance_mode"),
    ]

    operations = [
        migrations.AddField(
            model_name="emailverification",
            name="flow",
            field=models.CharField(
                choices=[
                    ("registration", "New registration"),
                    ("login_link", "Link a login to an existing account"),
                    ("new_email", "Add a secondary email"),
                ],
                default="login_link",
                max_length=20,
            ),
        ),
        migrations.RunPython(
            mark_pending_new_emails, migrations.RunPython.noop
        ),
    ]
