"""
Weather notification evaluator and Web Push dispatch service.
Provides real-time and background weather alerts for user's current location.
"""

import json
import logging
from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from .models import TripNotification, WebPushSubscription

logger = logging.getLogger(__name__)


def evaluate_weather_for_alerts(weather_data, user_profile=None):
    """
    Evaluates meteorological conditions and forecasts for significant events.
    Respects user preferences and prevents duplicate notifications.

    Returns dict with alert details if condition met and not suppressed, else None.
    """
    if not weather_data:
        return None

    current = weather_data.get("current") or {}
    hourly = weather_data.get("hourly") or {}
    city_name = weather_data.get("cityName") or (user_profile.current_city if user_profile else None) or "your area"

    # Read values safely
    temp = current.get("temperature_2m")
    feels_like = current.get("apparent_temperature") or temp
    code = current.get("weather_code")
    wind_speed = current.get("wind_speed_10m") or 0.0
    precip = current.get("precipitation") or 0.0

    # Hourly predictions for the next 3 hours
    next_hours_pop = 0
    next_hours_precip = 0.0
    if hourly.get("time") and hourly.get("precipitation_probability"):
        # Take the next 3 hours
        pops = [p for p in hourly.get("precipitation_probability", [])[:3] if p is not None]
        next_hours_pop = max(pops) if pops else 0
    if hourly.get("precipitation"):
        precips = [p for p in hourly.get("precipitation", [])[:3] if p is not None]
        next_hours_precip = max(precips) if precips else 0.0

    # Check preference flags if user_profile provided
    if user_profile and not user_profile.weather_alerts_enabled:
        return None

    notify_rain = user_profile.notify_rain if user_profile else True
    notify_storms = user_profile.notify_storms if user_profile else True
    notify_temp_extremes = user_profile.notify_temp_extremes if user_profile else True
    notify_wind = user_profile.notify_wind if user_profile else True
    alert_frequency = user_profile.alert_frequency if user_profile else "immediate"

    alert_candidate = None

    # 1. Severe Weather / Thunderstorms / Heavy Rain
    is_storm = (code is not None and code >= 95) or (code in (65, 67, 82) and precip >= 3.0)
    if is_storm and notify_storms:
        alert_candidate = {
            "type": "storm",
            "title": f"🌩️ Severe Weather Alert: {city_name}",
            "message": f"Thunderstorms or heavy rainfall may affect {city_name}. Please stay in sheltered areas.",
            "icon": "🌩️",
            "city": city_name,
        }

    # 2. Rain Expected Soon
    elif notify_rain and (
        (next_hours_pop >= 55 or next_hours_precip >= 1.5)
        or (code is not None and 51 <= code <= 82)
    ):
        prob_str = f" ({next_hours_pop}% chance)" if next_hours_pop else ""
        alert_candidate = {
            "type": "rain",
            "title": f"🌧️ Rain Alert: {city_name}",
            "message": f"Rain is expected soon in {city_name}{prob_str}. Don't forget your umbrella!",
            "icon": "🌧️",
            "city": city_name,
        }

    # 3. Unusually High Temperatures / Extreme Heat
    elif notify_temp_extremes and temp is not None and (temp >= 38.0 or (feels_like is not None and feels_like >= 41.0)):
        alert_candidate = {
            "type": "heat",
            "title": f"☀️ Extreme Heat Advisory: {city_name}",
            "message": f"Temperatures are expected to reach {round(temp)}°C in {city_name}. Stay hydrated and limit direct midday sun exposure.",
            "icon": "☀️",
            "city": city_name,
        }

    # 4. Severe Cold / Freeze
    elif notify_temp_extremes and temp is not None and temp <= -5.0:
        alert_candidate = {
            "type": "cold",
            "title": f"❄️ Freeze Warning: {city_name}",
            "message": f"Severe cold conditions ({round(temp)}°C) reported in {city_name}. Dress in warm layers.",
            "icon": "❄️",
            "city": city_name,
        }

    # 5. Strong Winds
    elif notify_wind and wind_speed >= 38.0:
        alert_candidate = {
            "type": "wind",
            "title": f"💨 Strong Wind Advisory: {city_name}",
            "message": f"Brisk wind velocity reaching {round(wind_speed)} km/h in {city_name}. Secure loose outdoor objects.",
            "icon": "💨",
            "city": city_name,
        }

    # 6. Significant Atmospheric Change
    elif alert_frequency == "all" and hourly.get("temperature_2m") and len(hourly["temperature_2m"]) >= 4:
        temps_next = [t for t in hourly["temperature_2m"][:4] if t is not None]
        if temps_next and temp is not None:
            max_diff = max(abs(t - temp) for t in temps_next)
            if max_diff >= 7.0:
                alert_candidate = {
                    "type": "change",
                    "title": f"🌤️ Significant Weather Change: {city_name}",
                    "message": f"A sharp temperature shift of {round(max_diff)}°C is expected over the next few hours in {city_name}.",
                    "icon": "🌤️",
                    "city": city_name,
                }

    if not alert_candidate:
        return None

    # Check duplicate suppression and cooldown
    if user_profile and user_profile.last_weather_alert_at:
        now = timezone.now()
        cooldown_hours = 18 if alert_frequency == "daily" else (2 if alert_frequency == "all" else 4)
        time_since_last = now - user_profile.last_weather_alert_at

        # Same alert type suppression
        if user_profile.last_alert_type == alert_candidate["type"] and time_since_last < timedelta(hours=cooldown_hours):
            return None
        # General flood-protection cooldown (min 45 mins between any alerts)
        if time_since_last < timedelta(minutes=45):
            return None

    return alert_candidate


def record_and_dispatch_weather_alert(user, alert_data):
    """
    Saves alert to in-app TripNotification and dispatches Web Push notifications
    to user's active push subscriptions.
    """
    if not user or not alert_data:
        return False

    title = alert_data.get("title", "Weather Alert")
    message = alert_data.get("message", "")
    city = alert_data.get("city", "")
    alert_type = alert_data.get("type", "general")

    # 1. In-app notification record
    notif = TripNotification.objects.create(
        user=user,
        city=city,
        title=title,
        message=message,
        notification_type=f"weather_{alert_type}",
        is_read=False,
    )

    # 2. Update user profile tracking
    if hasattr(user, "profile"):
        profile = user.profile
        profile.last_alert_type = alert_type
        profile.last_weather_alert_at = timezone.now()
        profile.save(update_fields=["last_alert_type", "last_weather_alert_at"])

    # 3. Dispatch Web Push
    subscriptions = WebPushSubscription.objects.filter(user=user)
    payload = {
        "title": title,
        "body": message,
        "icon": "/static/Weather/icons/weather-icon.png",
        "badge": "/static/Weather/icons/weather-icon.png",
        "tag": f"weather_alert_{alert_type}",
        "url": f"/Weather/?city={city}" if city else "/Weather/",
        "notification_id": notif.id,
    }
    sent_count = 0
    for sub in subscriptions:
        success = send_web_push(sub, payload)
        if success:
            sent_count += 1

    return True


def send_web_push(subscription, payload_dict):
    """
    Sends Web Push notification using pywebpush and configured VAPID credentials.
    Deletes expired or invalid subscriptions automatically (404/410 Gone).
    """
    try:
        from pywebpush import webpush, WebPushException
    except ImportError:
        logger.warning("pywebpush not installed. Web push notification skipped.")
        return False

    wp_settings = getattr(settings, "WEBPUSH_SETTINGS", {})
    private_key = wp_settings.get("VAPID_PRIVATE_KEY")
    admin_email = wp_settings.get("VAPID_ADMIN_EMAIL", "admin@skycast.local")

    if not private_key:
        logger.warning("VAPID_PRIVATE_KEY not configured in settings.")
        return False

    sub_info = {
        "endpoint": subscription.endpoint,
        "keys": {
            "p256dh": subscription.p256dh,
            "auth": subscription.auth,
        },
    }

    try:
        response = webpush(
            subscription_info=sub_info,
            data=json.dumps(payload_dict),
            vapid_private_key=private_key,
            vapid_claims={"sub": f"mailto:{admin_email}"},
            ttl=86400,
        )
        return True
    except WebPushException as ex:
        # Check if the subscription has expired or unsubscribed
        if ex.response and ex.response.status_code in (404, 410):
            logger.info("Push subscription expired. Deleting endpoint: %s", subscription.endpoint)
            subscription.delete()
        else:
            logger.warning("WebPushException occurred: %s", str(ex))
        return False
    except Exception as ex:
        logger.warning("Failed to send web push: %s", str(ex))
        return False
