import secrets
import string

from django.db import migrations, models
import orders.models


def generate_token():
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(8))


def populate_qr_tokens(apps, schema_editor):
    del schema_editor
    Order = apps.get_model("orders", "Order")
    used_tokens = set(
        Order.objects.exclude(qr_token="").values_list("qr_token", flat=True)
    )
    for order in Order.objects.all():
        if order.qr_token:
            continue
        token = generate_token()
        while token in used_tokens:
            token = generate_token()
        order.qr_token = token
        order.save(update_fields=["qr_token"])
        used_tokens.add(token)


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="qr_token",
            field=models.CharField(
                default="",
                editable=False,
                max_length=8,
            ),
        ),
        migrations.RunPython(populate_qr_tokens, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="order",
            name="qr_token",
            field=models.CharField(
                default=orders.models.generate_order_token,
                editable=False,
                max_length=8,
                unique=True,
            ),
        ),
    ]
