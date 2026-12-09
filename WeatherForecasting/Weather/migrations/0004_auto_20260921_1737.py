from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        ('Weather', '0003_userprofile_travel_city_userprofile_travel_date'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RenameField(
            model_name='userprofile',
            old_name='last_searched_at',
            new_name='last_login_date',
        ),
        migrations.CreateModel(
            name='WeatherData',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('city_name', models.CharField(max_length=100)),
                ('temperature', models.FloatField(default=0.0)),
                ('weather_condition', models.CharField(default='Clear', max_length=100)),
                ('humidity', models.IntegerField(default=50)),
                ('wind_speed', models.FloatField(default=10.0)),
                ('visit_count', models.IntegerField(default=1)),
                ('last_updated', models.DateTimeField(auto_now=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='weather_records', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-visit_count', '-last_updated'],
            },
        ),
    ]
