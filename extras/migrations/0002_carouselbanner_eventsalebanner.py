from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("extras", "0001_initial"),
        ("store", "0005_move_banners_to_extras"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="CarouselBanner",
                    fields=[
                        (
                            "id",
                            models.BigAutoField(
                                auto_created=True,
                                primary_key=True,
                                serialize=False,
                                verbose_name="ID",
                            ),
                        ),
                        ("title", models.CharField(max_length=200)),
                        ("altText", models.CharField(blank=True, max_length=300)),
                        ("imageUrl", models.ImageField(upload_to="banners/")),
                        ("url", models.URLField(blank=True)),
                        ("is_active", models.BooleanField(default=True)),
                        ("starts_at", models.DateTimeField()),
                        ("ends_at", models.DateTimeField()),
                        ("created_at", models.DateTimeField(auto_now_add=True)),
                    ],
                    options={
                        "ordering": ("-starts_at",),
                    },
                ),
                migrations.CreateModel(
                    name="EventSaleBanner",
                    fields=[
                        (
                            "id",
                            models.BigAutoField(
                                auto_created=True,
                                primary_key=True,
                                serialize=False,
                                verbose_name="ID",
                            ),
                        ),
                        ("title", models.CharField(max_length=200)),
                        ("altText", models.CharField(blank=True, max_length=300)),
                        ("imageUrl", models.ImageField(upload_to="event_banners/")),
                        ("url", models.URLField(blank=True)),
                        ("description", models.TextField(blank=True)),
                        ("is_active", models.BooleanField(default=True)),
                        ("starts_at", models.DateTimeField()),
                        ("ends_at", models.DateTimeField()),
                        ("created_at", models.DateTimeField(auto_now_add=True)),
                    ],
                    options={
                        "ordering": ("-starts_at",),
                    },
                ),
            ],
        ),
    ]
