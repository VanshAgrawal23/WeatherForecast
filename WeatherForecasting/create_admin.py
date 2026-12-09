import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WeatherForecasting.settings')
django.setup()

from django.contrib.auth.models import User

if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin')
    print("SUCCESS: Admin superuser created! Username: admin | Password: admin")
else:
    print("NOTICE: Admin user already exists. Username: admin | Password: admin (or reset using manage.py changepassword admin)")
