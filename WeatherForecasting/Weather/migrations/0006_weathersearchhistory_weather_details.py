from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("Weather", "0005_tripplan_notifications_enabled")]

    operations = [
        migrations.AddField(
            model_name="weathersearchhistory",
            name="temperature_c",
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="weathersearchhistory",
            name="weather_description",
            field=models.CharField(blank=True, default="", max_length=120),
        ),
        migrations.AddField(
            model_name="weathersearchhistory",
            name="weather_code",
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AlterModelOptions(
            name="weathersearchhistory",
            options={"ordering": ["-searched_at"]},
        ),
        migrations.AddIndex(
            model_name="weathersearchhistory",
            index=models.Index(fields=["user", "-searched_at"], name="Weather_wsh_user_searched_idx"),
        ),
    ]
