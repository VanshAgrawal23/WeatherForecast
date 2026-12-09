from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    saved_city = models.CharField(max_length=100, default="Ahmedabad")
    notifications_enabled = models.BooleanField(default=True)
    last_searched_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Current Location & Coordinates
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    current_city = models.CharField(max_length=150, blank=True, default="")
    location_updated_at = models.DateTimeField(null=True, blank=True)

    # Weather Notification Preferences
    weather_alerts_enabled = models.BooleanField(default=True, verbose_name="Weather Alerts Enabled")
    alert_frequency = models.CharField(
        max_length=20,
        default="immediate",
        choices=[
            ("immediate", "Real-Time Severe Alerts"),
            ("daily", "Daily Morning Briefing"),
            ("all", "All Significant Changes"),
        ],
    )
    notify_rain = models.BooleanField(default=True, verbose_name="Rain Alerts")
    notify_storms = models.BooleanField(default=True, verbose_name="Thunderstorm Alerts")
    notify_temp_extremes = models.BooleanField(default=True, verbose_name="Extreme Temperature Alerts")
    notify_wind = models.BooleanField(default=True, verbose_name="Strong Wind Alerts")
    last_weather_alert_at = models.DateTimeField(null=True, blank=True)
    last_alert_type = models.CharField(max_length=50, blank=True, default="")

    def __str__(self):
        loc = self.current_city or self.saved_city
        return f"{self.user.username}'s Profile ({loc})"


class WeatherSearchHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="search_history", null=True, blank=True, verbose_name="User")
    city = models.CharField(max_length=100, verbose_name="City Name")
    searched_at = models.DateTimeField(auto_now_add=True, verbose_name="Search Timestamp")
    temperature_c = models.FloatField(null=True, blank=True, verbose_name="Temperature (°C)")
    weather_description = models.CharField(max_length=120, blank=True, default="", verbose_name="Weather Condition")
    weather_code = models.IntegerField(null=True, blank=True, verbose_name="Weather Code (WMO)")

    class Meta:
        verbose_name = "Weather Search History"
        verbose_name_plural = "Weather Search Histories"
        ordering = ["-searched_at"]
        indexes = [models.Index(fields=["user", "-searched_at"])]

    def __str__(self):
        return f"{self.user.username if self.user else 'Guest'} searched {self.city}"


class TripPlan(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="trip_plans")
    destination_city = models.CharField(max_length=100)
    trip_date = models.DateField()
    notes = models.CharField(max_length=255, blank=True, default="")
    notifications_enabled = models.BooleanField(default=True, verbose_name="Trip Notifications Enabled (Yes/No)")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["trip_date"]

    def __str__(self):
        return f"{self.user.username} - {self.destination_city} ({self.trip_date})"


class TripNotification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="trip_notifications")
    trip = models.ForeignKey(TripPlan, on_delete=models.CASCADE, related_name="notifications", null=True, blank=True)
    title = models.CharField(max_length=200)
    message = models.TextField()
    city = models.CharField(max_length=100, default="")
    notification_type = models.CharField(max_length=50, default="planned")
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username}: {self.title}"


class WebPushSubscription(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="push_subscriptions", null=True, blank=True)
    endpoint = models.TextField(unique=True)
    p256dh = models.CharField(max_length=255)
    auth = models.CharField(max_length=255)
    user_agent = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Web Push Subscription"
        verbose_name_plural = "Web Push Subscriptions"
        ordering = ["-created_at"]

    def __str__(self):
        username = self.user.username if self.user else "Guest"
        return f"PushSubscription for {username} ({self.created_at.strftime('%Y-%m-%d %H:%M')})"
