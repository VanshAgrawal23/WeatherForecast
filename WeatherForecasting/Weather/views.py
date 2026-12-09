import os
import json
from datetime import timedelta
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import UserProfile, WeatherSearchHistory, TripPlan, TripNotification, WebPushSubscription
from .recommendations import get_activity_recommendations
from .weather_notifications import evaluate_weather_for_alerts, record_and_dispatch_weather_alert, send_web_push


def check_and_generate_trip_notifications(user):
    """
    Checks active trips and creates automatic periodic notifications:
    1. Day-1 alert: The day after planning the trip.
    2. Weekly alerts: Every 7 days from creation until the trip date.
    """
    today = timezone.now().date()
    trips = TripPlan.objects.filter(user=user)

    for trip in trips:
        created_date = trip.created_at.date()
        days_since_created = (today - created_date).days
        days_until_trip = (trip.trip_date - today).days

        # Only process if trip date hasn't passed
        if days_until_trip >= 0:
            # Day-1 notification (The day after planning)
            if days_since_created >= 1:
                notif_key = f"day1_{trip.id}"
                if not TripNotification.objects.filter(user=user, trip=trip, notification_type=notif_key).exists():
                    TripNotification.objects.create(
                        user=user,
                        trip=trip,
                        city=trip.destination_city,
                        title=f"📍 Day-1 Update: Trip to {trip.destination_city}",
                        message=f"Your trip to {trip.destination_city} is in {days_until_trip} days ({trip.trip_date}). Today's weather tracking is live so you can pack accordingly!",
                        notification_type=notif_key,
                    )

            # Weekly notifications (every 7 days)
            if days_since_created >= 7:
                total_weeks = days_since_created // 7
                for week in range(1, total_weeks + 1):
                    week_key = f"week_{week}_{trip.id}"
                    if not TripNotification.objects.filter(user=user, trip=trip, notification_type=week_key).exists():
                        TripNotification.objects.create(
                            user=user,
                            trip=trip,
                            city=trip.destination_city,
                            title=f"📅 Weekly Trip Update: {trip.destination_city} (Week {week})",
                            message=f"Week {week} check: Your trip to {trip.destination_city} is approaching on {trip.trip_date} ({days_until_trip} days left). Monitor current weather to prepare your travel gear!",
                            notification_type=week_key,
                        )


@login_required(login_url="login")
def home(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    upcoming_trip = TripPlan.objects.filter(user=request.user).order_by("trip_date").first()
    check_and_generate_trip_notifications(request.user)
    notifications = TripNotification.objects.filter(user=request.user).order_by("-created_at")[:10]
    unread_notifications_count = TripNotification.objects.filter(user=request.user, is_read=False).count()
    return render(
        request,
        "Weather/Home.html",
        {
            "profile": profile,
            "upcoming_trip": upcoming_trip,
            "notifications": notifications,
            "latest_notification": notifications.first(),
            "unread_notifications_count": unread_notifications_count,
        },
    )


@login_required(login_url="login")
def Weather(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    city = request.GET.get("city")

    if city:
        city = city.strip()
        profile.saved_city = city
        profile.save()
    else:
        city = profile.saved_city or "Ahmedabad"

    # Generate and fetch notifications
    check_and_generate_trip_notifications(request.user)
    notifications = TripNotification.objects.filter(user=request.user).order_by("-created_at")[:10]
    unread_notifications_count = TripNotification.objects.filter(user=request.user, is_read=False).count()

    trip_plans = TripPlan.objects.filter(user=request.user).order_by("trip_date")
    upcoming_trip = trip_plans.first()
    newly_planned_trip = request.session.pop("newly_planned_trip", None)

    return render(
        request,
        "Weather/Weather.html",
        {
            "city": city,
            "profile": profile,
            "upcoming_trip": upcoming_trip,
            "notifications": notifications,
            "latest_notification": notifications.first(),
            "unread_notifications_count": unread_notifications_count,
        },
    )


@login_required(login_url="login")
def search_history(request):
    """Display the logged-in user's private search history, newest first."""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    history = WeatherSearchHistory.objects.filter(user=request.user).order_by("-searched_at")[:100]
    return render(
        request,
        "Weather/search_history.html",
        {
            "history": history,
            "profile": profile,
        },
    )


@login_required(login_url="login")
@require_POST
def record_weather_search(request):
    """
    Record only a successfully loaded weather search for the authenticated user.
    Suppresses rapid refresh / duplicate entries within a 2-minute cutoff window.
    Also returns real-time dynamic activity recommendations.
    """
    try:
        payload = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Invalid JSON request."}, status=400)

    city = str(payload.get("city", "")).strip()[:100]
    if not city:
        return JsonResponse({"ok": False, "error": "City name is required."}, status=400)

    temp = payload.get("temperature_c")
    if temp is None:
        temp = payload.get("temperature")
    code = payload.get("weather_code")
    try:
        temp = float(temp) if temp is not None else None
        code = int(code) if code is not None else None
    except (TypeError, ValueError):
        return JsonResponse({"ok": False, "error": "Invalid weather details."}, status=400)

    description = str(payload.get("weather_description", ""))[:120]

    # Debounce / refresh duplicate prevention:
    cutoff = timezone.now() - timedelta(minutes=2)
    recent = WeatherSearchHistory.objects.filter(user=request.user, city__iexact=city, searched_at__gte=cutoff).first()
    if recent:
        recent.temperature_c = temp
        recent.weather_code = code
        recent.weather_description = description
        recent.save(update_fields=["temperature_c", "weather_code", "weather_description"])
    else:
        WeatherSearchHistory.objects.create(
            user=request.user,
            city=city,
            temperature_c=temp,
            weather_code=code,
            weather_description=description,
        )

    # Compute context-aware recommendations for the weather dashboard
    recs = get_activity_recommendations(
        city_name=city,
        temperature=temp,
        apparent_temperature=payload.get("apparent_temperature"),
        weather_code=code,
        wind_speed=payload.get("wind_speed"),
        humidity=payload.get("humidity"),
        precipitation=payload.get("precipitation"),
        precipitation_probability=payload.get("precipitation_probability"),
        aqi=payload.get("aqi"),
        uv_index=payload.get("uv_index"),
        is_day=payload.get("is_day", 1),
        lat=payload.get("lat"),
        lon=payload.get("lon"),
        country=payload.get("country"),
    )

    return JsonResponse({"ok": True, **recs})


@login_required(login_url="login")
@require_POST
def clear_search_history(request):
    """Safely clear only the currently logged-in user's search history."""
    deleted_count, _ = WeatherSearchHistory.objects.filter(user=request.user).delete()
    if deleted_count > 0:
        messages.success(request, f"Cleared {deleted_count} search history record(s).")
    else:
        messages.info(request, "Your search history is already empty.")
    return redirect("search_history")


@login_required(login_url="login")
def activity_recommendations(request):
    """
    Dedicated endpoint returning intelligent, location-aware activity recommendations
    based on live meteorological variables and geographical coordinates.
    """
    if request.method == "POST":
        try:
            payload = json.loads(request.body or "{}")
        except (json.JSONDecodeError, UnicodeDecodeError):
            payload = {}
    else:
        payload = request.GET.dict()

    city = payload.get("city") or ""
    temp = payload.get("temperature") or payload.get("temperature_c")
    feels = payload.get("apparent_temperature") or payload.get("feels_like")
    code = payload.get("weather_code")
    wind = payload.get("wind_speed")
    humidity = payload.get("humidity")
    precip = payload.get("precipitation")
    pop = payload.get("precipitation_probability") or payload.get("pop")
    aqi = payload.get("aqi") or payload.get("aqiVal")
    uv = payload.get("uv_index")
    is_day = payload.get("is_day", 1)
    lat = payload.get("lat") or payload.get("latitude")
    lon = payload.get("lon") or payload.get("longitude")
    country = payload.get("country")

    result = get_activity_recommendations(
        city_name=city,
        temperature=temp,
        apparent_temperature=feels,
        weather_code=code,
        wind_speed=wind,
        humidity=humidity,
        precipitation=precip,
        precipitation_probability=pop,
        aqi=aqi,
        uv_index=uv,
        is_day=is_day,
        lat=lat,
        lon=lon,
        country=country,
    )
    return JsonResponse({"ok": True, **result})


@login_required(login_url="login")
def trip_planner_view(request):
    """
    Dedicated view for Trip Planner & Travel Weather Advisor.
    Fetches user's saved trips and notifications history.
    """
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    check_and_generate_trip_notifications(request.user)

    trip_plans = TripPlan.objects.filter(user=request.user).order_by("trip_date")
    notifications = TripNotification.objects.filter(user=request.user).order_by("-created_at")[:10]
    unread_notifications_count = TripNotification.objects.filter(user=request.user, is_read=False).count()
    newly_planned_trip = request.session.pop("newly_planned_trip", None)

    return render(
        request,
        "Weather/trip_planner.html",
        {
            "profile": profile,
            "trip_plans": trip_plans,
            "notifications": notifications,
            "latest_notification": notifications.first(),
            "unread_notifications_count": unread_notifications_count,
            "newly_planned_trip": newly_planned_trip,
        },
    )


@login_required(login_url="login")
def add_trip(request):
    if request.method == "POST":
        destination = request.POST.get("destination_city", "").strip()
        trip_date = request.POST.get("trip_date", "").strip()
        notes = request.POST.get("notes", "").strip()
        notif_pref = request.POST.get("notifications_enabled")
        notifications_enabled = True if notif_pref in ["on", "true", "1", None] else False

        if not destination or not trip_date:
            messages.error(request, "Please enter both destination city and trip date.")
        else:
            trip = TripPlan.objects.create(
                user=request.user,
                destination_city=destination,
                trip_date=trip_date,
                notes=notes,
                notifications_enabled=notifications_enabled,
            )
            if notifications_enabled:
                TripNotification.objects.create(
                    user=request.user,
                    trip=trip,
                    city=destination,
                    title=f"🎉 You Planned a Trip to {destination}!",
                    message=f"Your trip to {destination} on {trip_date} has been planned successfully. Weather updates and weekly check-ins are enabled!",
                    notification_type="planned",
                )
            request.session["newly_planned_trip"] = {
                "city": destination,
                "date": trip_date,
                "notes": notes,
                "notifications_enabled": notifications_enabled,
            }
            messages.success(request, f"Trip to {destination} planned successfully! Notification active.")

    return redirect("trip_planner")


@login_required(login_url="login")
def delete_trip(request, trip_id):
    trip = TripPlan.objects.filter(id=trip_id, user=request.user).first()
    if trip:
        city = trip.destination_city
        trip.delete()
        messages.info(request, f"Trip to {city} removed.")
    return redirect("trip_planner")


@login_required(login_url="login")
def mark_notification_read(request, notif_id):
    TripNotification.objects.filter(id=notif_id, user=request.user).update(is_read=True)
    referer = request.META.get("HTTP_REFERER")
    if referer:
        return redirect(referer)
    return redirect("Weather")


@login_required(login_url="login")
def mark_all_notifications_read(request):
    TripNotification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    referer = request.META.get("HTTP_REFERER")
    if referer:
        return redirect(referer)
    return redirect("Weather")


@login_required(login_url="login")
def notifications_view(request):
    """
    Dedicated view for SkyCast notifications management.
    Displays all weather alerts and trip notifications with status filtering.
    """
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    check_and_generate_trip_notifications(request.user)

    filter_type = request.GET.get("type", "all")
    qs = TripNotification.objects.filter(user=request.user)

    if filter_type == "unread":
        qs = qs.filter(is_read=False)
    elif filter_type == "weather":
        qs = qs.filter(notification_type__startswith="weather_")
    elif filter_type == "trip":
        qs = qs.exclude(notification_type__startswith="weather_")

    all_notifications = qs.order_by("-created_at")
    unread_count = TripNotification.objects.filter(user=request.user, is_read=False).count()

    return render(
        request,
        "Weather/notifications.html",
        {
            "profile": profile,
            "all_notifications": all_notifications,
            "filter_type": filter_type,
            "unread_count": unread_count,
            "total_count": TripNotification.objects.filter(user=request.user).count(),
        },
    )


@login_required(login_url="login")
@require_POST
def clear_read_notifications(request):
    """Delete all read notifications for the current user."""
    deleted_count, _ = TripNotification.objects.filter(user=request.user, is_read=True).delete()
    if deleted_count > 0:
        messages.success(request, f"Cleared {deleted_count} read notification(s).")
    else:
        messages.info(request, "No read notifications to clear.")
    referer = request.META.get("HTTP_REFERER")
    if referer:
        return redirect(referer)
    return redirect("notifications")


def service_worker(request):
    """Serve the root-scoped service worker for Web Push background notifications."""
    sw_path = os.path.join(settings.BASE_DIR, "Weather", "static", "Weather", "sw.js")
    if os.path.exists(sw_path):
        with open(sw_path, "r", encoding="utf-8") as f:
            content = f.read()
    else:
        content = "/* sw.js */ self.addEventListener('push', e => {});"
    return HttpResponse(content, content_type="application/javascript")


def get_vapid_public_key(request):
    """Return the VAPID public key needed for browser PushManager.subscribe()."""
    wp_settings = getattr(settings, "WEBPUSH_SETTINGS", {})
    public_key = wp_settings.get("VAPID_PUBLIC_KEY", "")
    return JsonResponse({"publicKey": public_key})


@require_POST
def push_subscribe(request):
    """Register or refresh browser Web Push subscription."""
    try:
        data = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Invalid JSON"}, status=400)

    endpoint = data.get("endpoint")
    keys = data.get("keys") or {}
    p256dh = keys.get("p256dh")
    auth = keys.get("auth")

    if not endpoint or not p256dh or not auth:
        return JsonResponse({"ok": False, "error": "Incomplete subscription keys"}, status=400)

    user = request.user if request.user.is_authenticated else None
    user_agent = request.META.get("HTTP_USER_AGENT", "")[:255]

    sub, _ = WebPushSubscription.objects.update_or_create(
        endpoint=endpoint,
        defaults={
            "user": user,
            "p256dh": p256dh,
            "auth": auth,
            "user_agent": user_agent,
        },
    )
    return JsonResponse({"ok": True, "id": sub.id})


@require_POST
def push_unsubscribe(request):
    """Remove browser Web Push subscription."""
    try:
        data = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Invalid JSON"}, status=400)

    endpoint = data.get("endpoint")
    if endpoint:
        WebPushSubscription.objects.filter(endpoint=endpoint).delete()
    return JsonResponse({"ok": True})


@login_required(login_url="login")
@require_POST
def update_user_location(request):
    """Save user's permitted current geolocation coordinates and locality."""
    try:
        data = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Invalid JSON"}, status=400)

    lat = data.get("latitude")
    lon = data.get("longitude")
    city = str(data.get("city") or "").strip()[:150]

    try:
        lat = float(lat) if lat is not None else None
        lon = float(lon) if lon is not None else None
    except (ValueError, TypeError):
        return JsonResponse({"ok": False, "error": "Invalid coordinates"}, status=400)

    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if lat is not None and lon is not None:
        profile.latitude = lat
        profile.longitude = lon
    if city:
        profile.current_city = city
    profile.location_updated_at = timezone.now()
    profile.save(update_fields=["latitude", "longitude", "current_city", "location_updated_at"])

    return JsonResponse({
        "ok": True,
        "city": profile.current_city,
        "latitude": profile.latitude,
        "longitude": profile.longitude,
    })


@login_required(login_url="login")
def notification_preferences(request):
    """View and update user's weather alert preferences and frequencies."""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        try:
            data = json.loads(request.body or "{}")
        except (json.JSONDecodeError, UnicodeDecodeError):
            data = request.POST

        if "weather_alerts_enabled" in data:
            val = data.get("weather_alerts_enabled")
            profile.weather_alerts_enabled = val in (True, "true", "True", "1", 1, "on")

        if "alert_frequency" in data:
            freq = str(data.get("alert_frequency", "immediate")).lower()
            if freq in ("immediate", "daily", "all"):
                profile.alert_frequency = freq

        for bool_field in ["notify_rain", "notify_storms", "notify_temp_extremes", "notify_wind"]:
            if bool_field in data:
                val = data.get(bool_field)
                setattr(profile, bool_field, val in (True, "true", "True", "1", 1, "on"))

        profile.save()
        messages.success(request, "Weather notification preferences updated successfully.")
        if request.headers.get("x-requested-with") == "XMLHttpRequest" or request.content_type == "application/json":
            return JsonResponse({
                "ok": True,
                "preferences": {
                    "weather_alerts_enabled": profile.weather_alerts_enabled,
                    "alert_frequency": profile.alert_frequency,
                    "notify_rain": profile.notify_rain,
                    "notify_storms": profile.notify_storms,
                    "notify_temp_extremes": profile.notify_temp_extremes,
                    "notify_wind": profile.notify_wind,
                },
            })
        return redirect("Weather")

    return JsonResponse({
        "ok": True,
        "preferences": {
            "weather_alerts_enabled": profile.weather_alerts_enabled,
            "alert_frequency": profile.alert_frequency,
            "notify_rain": profile.notify_rain,
            "notify_storms": profile.notify_storms,
            "notify_temp_extremes": profile.notify_temp_extremes,
            "notify_wind": profile.notify_wind,
        },
    })


@require_POST
def check_weather_alert(request):
    """
    Accepts live weather data from client or checks weather for alert triggering.
    Dispatches in-app notification & push if alert conditions match.
    """
    try:
        payload = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Invalid JSON"}, status=400)

    user = request.user if request.user.is_authenticated else None
    profile = getattr(user, "profile", None) if user else None

    alert = evaluate_weather_for_alerts(payload, profile)
    dispatched = False

    if alert and user:
        dispatched = record_and_dispatch_weather_alert(user, alert)

    return JsonResponse({
        "ok": True,
        "alert": alert,
        "dispatched": dispatched,
    })


def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        username_or_email = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(request, username=username_or_email, password=password)
        if user is None and "@" in username_or_email:
            try:
                user_obj = User.objects.get(email__iexact=username_or_email)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None

        if user is not None:
            login(request, user)
            UserProfile.objects.get_or_create(user=user)
            messages.success(request, f"Welcome back, {user.username}!")
            next_url = request.GET.get("next") or "home"
            return redirect(next_url)
        else:
            messages.error(request, "Invalid username/email or password. Please try again.")

    return render(request, "Weather/Login.html")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not username or not password:
            messages.error(request, "Username and password are required.")
        elif password != confirm_password:
            messages.error(request, "Passwords do not match. Please re-enter.")
        elif len(password) < 6:
            messages.error(request, "Password must be at least 6 characters long.")
        elif User.objects.filter(username__iexact=username).exists():
            messages.error(request, f"Username '{username}' is already taken.")
        elif email and User.objects.filter(email__iexact=email).exists():
            messages.error(request, f"Email '{email}' is already registered.")
        else:
            user = User.objects.create_user(username=username, email=email, password=password)
            UserProfile.objects.create(user=user, saved_city="Ahmedabad")
            login(request, user)
            messages.success(request, f"Account created! Welcome to SkyCast Weather, {user.username}!")
            return redirect("home")

    return render(request, "Weather/Register.html")


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("login")
