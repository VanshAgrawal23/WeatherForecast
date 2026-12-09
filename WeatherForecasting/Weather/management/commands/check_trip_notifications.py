import datetime
from django.core.management.base import BaseCommand
from django.utils import timezone
from Weather.models import TripPlan, UserProfile, WeatherNotification


class Command(BaseCommand):
    help = "Checks upcoming and active trips and generates daily notifications for users without duplicates."

    def handle(self, *args, **options):
        today = timezone.localdate()
        created_count = 0

        self.stdout.write(self.style.NOTICE(f"Running SkyCast Daily Trip Notification Engine for {today}..."))

        # 1. Process structured TripPlan records
        active_trips = TripPlan.objects.filter(is_active=True, end_date__gte=today)

        for trip in active_trips:
            # Check for duplicate notification created today for this user and trip
            already_notified = WeatherNotification.objects.filter(
                user=trip.user,
                notification_type='trip',
                city__iexact=trip.destination_city,
                created_at__date=today
            ).exists()

            if already_notified:
                continue

            city = trip.destination_city
            start_date = trip.start_date
            end_date = trip.end_date

            if today < start_date:
                days_left = (start_date - today).days
                title = f"🧳 Upcoming Trip to {city} (in {days_left} day{'s' if days_left > 1 else ''})"
                message = f"Your scheduled trip to {city} begins on {start_date.strftime('%b %d, %Y')}. Open SkyCast Trip Planner to inspect live packing advisories!"
            elif start_date <= today <= end_date:
                title = f"✈️ Ongoing Trip Day: Today in {city}"
                message = f"You are currently on your trip to {city} ({start_date.strftime('%b %d')} to {end_date.strftime('%b %d, %Y')}). Daily travel advisory is active."
            else:
                continue

            WeatherNotification.objects.create(
                user=trip.user,
                notification_type='trip',
                title=title,
                message=message,
                city=city,
                target_date=start_date if today < start_date else today
            )
            created_count += 1
            self.stdout.write(self.style.SUCCESS(f"Generated notification for {trip.user.username}: {title}"))

        # 2. Check UserProfile legacy single-trip fields for backwards compatibility
        profiles = UserProfile.objects.filter(notifications_enabled=True, travel_city__isnull=False, travel_date__gte=today)
        for profile in profiles:
            if not profile.travel_city or not profile.travel_date:
                continue

            city = profile.travel_city
            travel_date = profile.travel_date

            # Skip if already notified today
            already_notified = WeatherNotification.objects.filter(
                user=profile.user,
                notification_type='trip',
                city__iexact=city,
                created_at__date=today
            ).exists()

            if already_notified:
                continue

            days_left = (travel_date - today).days
            if days_left == 0:
                title = f"✈️ Travel Day: Today in {city}!"
                message = f"Your trip to {city} is scheduled for today! Stay updated with live weather alerts in SkyCast."
            elif 0 < days_left <= 7:
                title = f"🧳 Trip Reminder: {city} in {days_left} day(s)"
                message = f"Your upcoming trip to {city} on {travel_date.strftime('%b %d, %Y')} is coming up soon. Check your 7-day forecast."
            else:
                continue

            WeatherNotification.objects.create(
                user=profile.user,
                notification_type='trip',
                title=title,
                message=message,
                city=city,
                target_date=travel_date
            )
            created_count += 1

        self.stdout.write(self.style.SUCCESS(f"Finished: {created_count} new notification(s) created."))
