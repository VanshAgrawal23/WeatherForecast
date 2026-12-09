from django.contrib import admin
from .models import UserProfile, WeatherSearchHistory, TripPlan, TripNotification, WebPushSubscription


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "current_city",
        "saved_city",
        "weather_alerts_enabled",
        "alert_frequency",
        "last_weather_alert_at",
        "last_searched_at",
        "created_at",
    )
    search_fields = ("user__username", "user__email", "saved_city", "current_city")
    list_filter = ("weather_alerts_enabled", "alert_frequency", "notify_rain", "notify_storms", "created_at")
    fieldsets = (
        (
            "User Details",
            {"fields": ("user", "saved_city", "notifications_enabled")},
        ),
        (
            "Current Location Data",
            {"fields": ("latitude", "longitude", "current_city", "location_updated_at")},
        ),
        (
            "Weather Alerts & Preferences",
            {
                "fields": (
                    "weather_alerts_enabled",
                    "alert_frequency",
                    "notify_rain",
                    "notify_storms",
                    "notify_temp_extremes",
                    "notify_wind",
                    "last_weather_alert_at",
                    "last_alert_type",
                )
            },
        ),
    )


@admin.register(WeatherSearchHistory)
class WeatherSearchHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "username_display",
        "city",
        "searched_at",
        "formatted_temperature",
        "weather_description",
        "weather_code",
    )
    list_display_links = ("id", "city")
    list_select_related = ("user",)
    search_fields = ("user__username", "user__email", "city", "weather_description")
    list_filter = ("searched_at", "user", "city")
    ordering = ("-searched_at",)
    date_hierarchy = "searched_at"
    readonly_fields = ("searched_at",)
    list_per_page = 25

    fieldsets = (
        (
            "Search Information",
            {
                "fields": ("user", "city", "searched_at"),
            },
        ),
        (
            "Weather Snapshot at Search Time",
            {
                "fields": ("temperature_c", "weather_description", "weather_code"),
                "description": "Meteorological conditions recorded when the user viewed this location.",
            },
        ),
    )

    @admin.display(description="User", ordering="user__username")
    def username_display(self, obj):
        if obj.user:
            return obj.user.username
        return "Anonymous / Guest"

    @admin.display(description="Temperature", ordering="temperature_c")
    def formatted_temperature(self, obj):
        if obj.temperature_c is not None:
            return f"{obj.temperature_c:.1f}°C"
        return "—"


@admin.register(TripPlan)
class TripPlanAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "destination_city",
        "trip_date",
        "notifications_enabled",
        "website_notifications_status",
        "notes",
        "created_at",
    )
    list_editable = ("notifications_enabled",)
    search_fields = ("user__username", "user__email", "destination_city", "notes")
    list_filter = ("notifications_enabled", "trip_date", "created_at")
    ordering = ("-created_at",)

    @admin.display(boolean=True, description="Website Notifications (User Profile)")
    def website_notifications_status(self, obj):
        if hasattr(obj.user, "profile"):
            return obj.user.profile.notifications_enabled
        return False


@admin.register(TripNotification)
class TripNotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "title", "city", "notification_type", "is_read", "created_at")
    search_fields = ("user__username", "title", "city")
    list_filter = ("notification_type", "is_read", "created_at")


@admin.register(WebPushSubscription)
class WebPushSubscriptionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "endpoint_short", "created_at", "updated_at")
    search_fields = ("user__username", "user__email", "endpoint")
    list_filter = ("created_at",)

    @admin.display(description="Push Endpoint")
    def endpoint_short(self, obj):
        if len(obj.endpoint) > 60:
            return obj.endpoint[:57] + "..."
        return obj.endpoint
