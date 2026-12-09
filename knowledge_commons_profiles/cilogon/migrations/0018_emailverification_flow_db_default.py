from django.db import migrations
from django.db import models


class Migration(migrations.Migration):
    """
    Give the flow column a default in the database itself. Without one,
    processes still running code from before the column existed fail every
    insert, because they leave the column out and it cannot be null.
    """

    dependencies = [
        ("cilogon", "0017_emailverification_flow"),
    ]

    operations = [
        migrations.AlterField(
            model_name="emailverification",
            name="flow",
            field=models.CharField(
                choices=[
                    ("registration", "New registration"),
                    ("login_link", "Link a login to an existing account"),
                    ("new_email", "Add a secondary email"),
                ],
                db_default="login_link",
                default="login_link",
                max_length=20,
            ),
        ),
    ]
