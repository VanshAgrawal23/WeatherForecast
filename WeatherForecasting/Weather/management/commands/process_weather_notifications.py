"""
Management command to evaluate and dispatch background weather notifications.
Fetches real forecast data for users with saved locations and dispatches
Web Push notifications even when the website is closed.
"""

import time
import requests
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from Weather.models import UserProfile, WebPushSubscription
from Weather.weather_notifications import evaluate_weather_for_alerts, record_and_dispatch_weather_alert


class Command(BaseCommand):
    help = "Check current weather for users' saved locations and dispatch background push notifications."

    def add_arguments(self, parser):
        parser.add_argument(
            "--user",
            type=str,
            help="Username to check specifically",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Evaluate weather and print decisions without dispatching push or modifying DB",
        )
        parser.add_argument(
            "--daemon",
            action="store_true",
            help="Run in standing loop checking every interval seconds",
        )
        parser.add_argument(
            "--interval",
            type=int,
            default=300,
            help="Interval in seconds between cycles when running in daemon mode (default 300)",
        )

    def handle(self, *args, **options):
        single_user = options.get("user")
        dry_run = options.get("dry_run", False)
        daemon_mode = options.get("daemon", False)
        interval = options.get("interval", 300)

        self.stdout.write(self.style.SUCCESS("Starting Weather Notifications background processor..."))
        if dry_run:
            self.stdout.write(self.style.WARNING("Running in [DRY-RUN] mode (no notifications dispatched)"))

        while True:
            self._run_cycle(single_user=single_user, dry_run=dry_run)
            if not daemon_mode:
                break
            self.stdout.write(f"Sleeping for {interval}s before next notification cycle...")
            time.sleep(interval)

    def _run_cycle(self, single_user=None, dry_run=False):
        users_qs = User.objects.filter(profile__weather_alerts_enabled=True)
        if single_user:
            users_qs = users_qs.filter(username=single_user)

        processed = 0
        dispatched = 0

        for user in users_qs.select_related("profile"):
            profile = getattr(user, "profile", None)
            if not profile:
                continue

            lat = profile.latitude
            lon = profile.longitude
            city = profile.current_city or profile.saved_city or "your area"

            # Must have either coordinates or a city to query
            if lat is None or lon is None:
                # If city exists, geocode via Open-Meteo
                if not profile.saved_city:
                    continue
                try:
                    geo_res = requests.get(
                        f"https://geocoding-api.open-meteo.com/v1/search?name={profile.saved_city}&count=1&language=en&format=json",
                        timeout=8,
                    )
                    geo_data = geo_res.json()
                    if geo_data.get("results"):
                        lat = geo_data["results"][0]["latitude"]
                        lon = geo_data["results"][0]["longitude"]
                        city = geo_data["results"][0]["name"]
                    else:
                        continue
                except Exception as e:
                    self.stderr.write(f"Geocoding error for {profile.saved_city}: {e}")
                    continue

            # Fetch live weather and forecast
            try:
                forecast_url = (
                    f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
                    "&current=temperature_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m"
                    "&hourly=temperature_2m,precipitation,precipitation_probability,weather_code"
                    "&timezone=auto"
                )
                w_res = requests.get(forecast_url, timeout=10)
                if w_res.status_code != 200:
                    continue
                weather_data = w_res.json()
                weather_data["cityName"] = city
            except Exception as e:
                self.stderr.write(f"Weather API error for {city}: {e}")
                continue

            processed += 1
            alert = evaluate_weather_for_alerts(weather_data, profile)

            if alert:
                if dry_run:
                    self.stdout.write(
                        self.style.WARNING(
                            f"[DRY-RUN] Alert for {user.username} in {city}: {alert['title']} - {alert['message']}"
                        )
                    )
                else:
                    success = record_and_dispatch_weather_alert(user, alert)
                    if success:
                        dispatched += 1
                        self.stdout.write(
                            self.style.SUCCESS(
                                f"[SENT] Weather Alert to {user.username} ({city}): {alert['title']}"
                            )
                        )
            else:
                self.stdout.write(f"No active or new alert condition for {user.username} ({city}).")

        self.stdout.write(
            self.style.NOTICE(f"Cycle completed. Processed {processed} user(s), dispatched {dispatched} alert(s).")
        )
