from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0032_alter_enquiryfgdetail_fg_part_no_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="OfficialHoliday",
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
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=255)),
                ("date", models.DateField(db_index=True, unique=True)),
            ],
            options={
                "verbose_name": "Official Holiday",
                "verbose_name_plural": "Official Holidays",
                "db_table": "official_holidays",
                "ordering": ["date"],
            },
        ),
        migrations.AlterField(
            model_name="enquiry",
            name="project_name",
            field=models.CharField(
                blank=True, db_index=True, default="", max_length=255
            ),
        ),
    ]
