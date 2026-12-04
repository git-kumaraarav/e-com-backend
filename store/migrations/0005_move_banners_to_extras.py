from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("store", "0004_order_remote_payment_id_and_more"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.AlterModelTable(
                    name="CarouselBanner",
                    table="extras_carouselbanner",
                ),
                migrations.AlterModelTable(
                    name="EventSaleBanner",
                    table="extras_eventsalebanner",
                ),
            ],
            state_operations=[
                migrations.DeleteModel(name="CarouselBanner"),
                migrations.DeleteModel(name="EventSaleBanner"),
            ],
        ),
    ]
