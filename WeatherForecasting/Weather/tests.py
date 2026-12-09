import json
from django.contrib import admin
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import WeatherSearchHistory
from .recommendations import get_activity_recommendations


class SearchHistoryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="alice", password="test-password-123")
        self.other = User.objects.create_user(username="bob", password="test-password-123")

    def test_search_history_is_private(self):
        """User Alice can only see her own searches; Bob's searches are strictly hidden."""
        WeatherSearchHistory.objects.create(user=self.user, city="Ahmedabad", temperature_c=36.5, weather_description="Sunny")
        WeatherSearchHistory.objects.create(user=self.other, city="Delhi", temperature_c=28.0, weather_description="Foggy")
        self.client.login(username="alice", password="test-password-123")
        response = self.client.get(reverse("search_history"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<h2 class="city-title">Ahmedabad</h2>')
        self.assertNotContains(response, '<h2 class="city-title">Delhi</h2>')
        history_cities = [h.city for h in response.context["history"]]
        self.assertIn("Ahmedabad", history_cities)
        self.assertNotIn("Delhi", history_cities)

    def test_other_user_sees_only_own_searches(self):
        """User Bob can only see his own searches, never Alice's."""
        WeatherSearchHistory.objects.create(user=self.user, city="Ahmedabad")
        WeatherSearchHistory.objects.create(user=self.other, city="Delhi")
        self.client.login(username="bob", password="test-password-123")
        response = self.client.get(reverse("search_history"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<h2 class="city-title">Delhi</h2>')
        self.assertNotContains(response, '<h2 class="city-title">Ahmedabad</h2>')
        history_cities = [h.city for h in response.context["history"]]
        self.assertIn("Delhi", history_cities)
        self.assertNotIn("Ahmedabad", history_cities)

    def test_successful_search_recorded_and_duplicate_suppressed(self):
        """Submitting weather search records the entry, and rapid duplicate calls within 2 min update rather than replicate."""
        self.client.login(username="alice", password="test-password-123")
        url = reverse("record_weather_search")
        payload = {
            "city": "Ahmedabad",
            "temperature_c": 39.0,
            "weather_code": 0,
            "weather_description": "Clear sky",
            "apparent_temperature": 42.0,
            "wind_speed": 12.0,
            "humidity": 30,
        }
        res1 = self.client.post(url, data=json.dumps(payload), content_type="application/json")
        self.assertEqual(res1.status_code, 200)
        data1 = res1.json()
        self.assertTrue(data1["ok"])
        self.assertIn("recommendations", data1)
        self.assertEqual(len(data1["recommendations"]), 4)

        # Immediate repeat search for the same city
        res2 = self.client.post(url, data=json.dumps(payload), content_type="application/json")
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(WeatherSearchHistory.objects.filter(user=self.user, city="Ahmedabad").count(), 1)

    def test_clear_history_only_deletes_current_users_records(self):
        """Clearing history only affects current user's records; other users' records remain untouched."""
        WeatherSearchHistory.objects.create(user=self.user, city="Ahmedabad")
        WeatherSearchHistory.objects.create(user=self.other, city="Delhi")
        self.client.login(username="alice", password="test-password-123")
        response = self.client.post(reverse("clear_search_history"))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(WeatherSearchHistory.objects.filter(user=self.user).exists())
        self.assertTrue(WeatherSearchHistory.objects.filter(user=self.other).exists())

    def test_record_endpoint_requires_login(self):
        """Unauthenticated requests cannot access the search recording endpoint."""
        response = self.client.post(reverse("record_weather_search"), data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 302)

    def test_record_endpoint_rejects_empty_city(self):
        """Recording endpoint requires a valid non-empty city name."""
        self.client.login(username="alice", password="test-password-123")
        res = self.client.post(reverse("record_weather_search"), data=json.dumps({"city": "   "}), content_type="application/json")
        self.assertEqual(res.status_code, 400)


class AdminSearchHistoryTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(username="admin_boss", password="super-password-123", email="admin@example.com")
        self.regular_user = User.objects.create_user(username="charlie", password="charlie-pass-123")
        self.record1 = WeatherSearchHistory.objects.create(
            user=self.regular_user,
            city="Ahmedabad",
            temperature_c=41.5,
            weather_description="Heatwave Clear",
            weather_code=0,
        )
        self.record2 = WeatherSearchHistory.objects.create(
            user=self.admin_user,
            city="London",
            temperature_c=18.0,
            weather_description="Partly Cloudy",
            weather_code=2,
        )

    def test_admin_model_registration_and_configuration(self):
        """ModelAdmin is properly configured following Django best practices."""
        model_admin = admin.site._registry[WeatherSearchHistory]
        self.assertIn("username_display", model_admin.list_display)
        self.assertIn("city", model_admin.list_display)
        self.assertIn("searched_at", model_admin.list_display)
        self.assertIn("formatted_temperature", model_admin.list_display)
        self.assertIn("weather_description", model_admin.list_display)
        self.assertIn("city", model_admin.search_fields)
        self.assertIn("user__username", model_admin.search_fields)
        self.assertEqual(model_admin.ordering, ("-searched_at",))
        self.assertIn("searched_at", model_admin.readonly_fields)
        self.assertIn("searched_at", model_admin.list_filter)
        self.assertIn("user", model_admin.list_filter)
        self.assertIn("city", model_admin.list_filter)

    def test_admin_can_view_all_users_search_history(self):
        """Superuser in Django Admin sees search records from all users."""
        self.client.login(username="admin_boss", password="super-password-123")
        url = reverse("admin:Weather_weathersearchhistory_changelist")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ahmedabad")
        self.assertContains(response, "London")
        self.assertContains(response, "charlie")
        self.assertContains(response, "admin_boss")

    def test_admin_search_and_filter(self):
        """Admin changelist search filters by username and city correctly."""
        self.client.login(username="admin_boss", password="super-password-123")
        url = reverse("admin:Weather_weathersearchhistory_changelist")
        # Search by city
        response = self.client.get(url, {"q": "Ahmedabad"})
        self.assertEqual(response.status_code, 200)
        results = list(response.context["cl"].result_list)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].city, "Ahmedabad")

        # Search by username
        response2 = self.client.get(url, {"q": "charlie"})
        self.assertEqual(response2.status_code, 200)
        results2 = list(response2.context["cl"].result_list)
        self.assertEqual(len(results2), 1)
        self.assertEqual(results2[0].user.username, "charlie")

    def test_regular_user_cannot_access_admin_history(self):
        """Non-staff users are denied access to the Django Admin panel."""
        self.client.login(username="charlie", password="charlie-pass-123")
        url = reverse("admin:Weather_weathersearchhistory_changelist")
        response = self.client.get(url)
        # Should redirect to admin login
        self.assertEqual(response.status_code, 302)


class ActivityRecommendationEngineTests(TestCase):
    """
    Test suite verifying the dynamic and location-aware recommendation engine
    across multiple climates, geographies, and weather scenarios.
    """

    def test_antarctica_polar_recommendations(self):
        """
        Antarctica must NEVER recommend cycling or ordinary park walking.
        Must recommend station research, supervised expedition, and safe indoor conditioning.
        """
        # Test 1: By latitude < -60
        res = get_activity_recommendations(
            city_name="Amundsen-Scott Base",
            temperature=-28.0,
            weather_code=71,
            lat=-89.9,
            lon=0.0,
            country="Antarctica"
        )
        self.assertEqual(res["environment_type"], "polar")
        self.assertEqual(res["overall_state"], "unsafe")
        all_titles = " ".join([r["title"] for r in res["recommendations"]]).lower()
        self.assertNotIn("cycling", all_titles)
        self.assertNotIn("running & outdoor sports", all_titles)
        self.assertIn("station research", all_titles)
        self.assertIn("polar expedition", all_titles)

        # Test 2: By city name "Antarctica"
        res2 = get_activity_recommendations(city_name="Antarctica", temperature=-15.0)
        self.assertEqual(res2["environment_type"], "polar")
        all_titles2 = " ".join([r["title"] for r in res2["recommendations"]]).lower()
        self.assertNotIn("cycling", all_titles2)

    def test_ahmedabad_extreme_heat_recommendations(self):
        """
        Extremely hot weather (e.g. Ahmedabad in 42°C summer) must prioritize
        air-conditioned indoor venues and cooler-hours walking, avoiding midday aerobic cardio.
        """
        res = get_activity_recommendations(
            city_name="Ahmedabad",
            temperature=42.0,
            apparent_temperature=44.0,
            weather_code=0,
            wind_speed=10.0,
            humidity=25.0,
            lat=23.02,
            lon=72.57,
            country="India"
        )
        self.assertEqual(res["environment_type"], "extreme_heat")
        self.assertEqual(res["overall_state"], "unsafe")
        titles = [r["title"] for r in res["recommendations"]]
        self.assertTrue(any("Air-Conditioned" in t or "Indoor" in t for t in titles))
        self.assertTrue(any("Early Dawn" in t or "Cooler Hours" in t for t in titles))
        # Ensure running or midday cardio is marked to avoid
        running_rec = next((r for r in res["recommendations"] if "Running" in r["title"] or "Outdoor" in r["title"]), None)
        self.assertIsNotNone(running_rec)
        self.assertEqual(running_rec["status"], "avoid")

    def test_pleasant_weather_recommendations(self):
        """
        Pleasant, mild weather (e.g. 22°C, calm, clear) should recommend
        park walking, cycling, running, and outdoor yoga.
        """
        res = get_activity_recommendations(
            city_name="Bengaluru",
            temperature=22.0,
            weather_code=1,
            wind_speed=8.0,
            humidity=55.0,
            precipitation=0.0,
            lat=12.97,
            lon=77.59,
        )
        self.assertEqual(res["environment_type"], "pleasant")
        self.assertEqual(res["overall_state"], "safe")
        statuses = [r["status"] for r in res["recommendations"]]
        self.assertTrue(all(s == "recommended" for s in statuses))
        titles = " ".join([r["title"] for r in res["recommendations"]])
        self.assertIn("Walking", titles)
        self.assertIn("Cycling", titles)
        self.assertIn("Running", titles)

    def test_rainy_city_recommendations(self):
        """
        Rainy conditions (e.g. Mumbai in monsoon or London rain) should recommend
        indoor cultural venues and gym/yoga, with caution/avoidance on road cycling.
        """
        res = get_activity_recommendations(
            city_name="Mumbai",
            temperature=26.0,
            weather_code=61,  # Moderate rain
            precipitation=8.5,
            precipitation_probability=85,
        )
        self.assertEqual(res["environment_type"], "rain")
        self.assertEqual(res["overall_state"], "caution")
        titles = " ".join([r["title"] for r in res["recommendations"]])
        self.assertIn("Museums", titles)
        self.assertIn("Covered Walk", titles)
        cycle_rec = next(r for r in res["recommendations"] if "Cycling" in r["title"])
        self.assertIn(cycle_rec["status"], ["caution", "avoid"])

    def test_snowy_cold_city_recommendations(self):
        """
        Snowy / sub-zero conditions (e.g. Manali or Oslo) should recommend
        warm indoor wellness, supervised winter sports, and cleared path walking with traction shoes.
        """
        res = get_activity_recommendations(
            city_name="Manali",
            temperature=-2.0,
            weather_code=71,  # Snowfall
            precipitation=2.0,
        )
        self.assertEqual(res["environment_type"], "snow")
        self.assertEqual(res["overall_state"], "caution")
        titles = " ".join([r["title"] for r in res["recommendations"]])
        self.assertIn("Winter Sports", titles)
        self.assertIn("Cleared Path", titles)
        self.assertIn("Warm Indoor", titles)
        cycle_rec = next(r for r in res["recommendations"] if "Cycling" in r["title"])
        self.assertEqual(cycle_rec["status"], "avoid")

    def test_thunderstorm_severe_weather_recommendations(self):
        """
        Thunderstorm (code >= 95) must strictly advise staying indoors away from open grounds.
        """
        res = get_activity_recommendations(
            city_name="Kolkata",
            temperature=27.0,
            weather_code=95,  # Thunderstorm
            wind_speed=45.0,
        )
        self.assertEqual(res["environment_type"], "storm")
        self.assertEqual(res["overall_state"], "unsafe")
        cycle_rec = next(r for r in res["recommendations"] if "Cycling" in r["title"])
        self.assertEqual(cycle_rec["status"], "avoid")
        run_rec = next(r for r in res["recommendations"] if "Running" in r["title"])
        self.assertEqual(run_rec["status"], "avoid")

    def test_poor_air_quality_recommendations(self):
        """
        Elevated AQI (> 120) should advise indoor filtered workouts and avoiding open-air cardio.
        """
        res = get_activity_recommendations(
            city_name="Delhi",
            temperature=24.0,
            weather_code=0,
            aqi=180.0,
        )
        self.assertEqual(res["environment_type"], "poor_air")
        self.assertEqual(res["overall_state"], "unsafe")
        cardio_rec = next(r for r in res["recommendations"] if "Running" in r["title"])
        self.assertEqual(cardio_rec["status"], "avoid")
        indoor_rec = next(r for r in res["recommendations"] if "Air-Filtered" in r["title"])
        self.assertEqual(indoor_rec["status"], "recommended")

    def test_missing_data_safe_fallback(self):
        """
        When weather metrics are missing or None, conservative advice is returned without error.
        """
        res = get_activity_recommendations(city_name="Unknown Place")
        self.assertEqual(res["environment_type"], "unknown")
        self.assertEqual(len(res["recommendations"]), 4)
        self.assertIn("overall_badge", res)


class ActivityRecommendationsAPITests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="david", password="test-password-123")
        self.client.login(username="david", password="test-password-123")

    def test_api_recommendations_endpoint_get(self):
        """GET request to /api/recommendations/ returns valid structured JSON."""
        url = reverse("activity_recommendations")
        response = self.client.get(url, {"city": "Ahmedabad", "temperature": 40.0, "weather_code": 0})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["environment_type"], "extreme_heat")
        self.assertEqual(len(data["recommendations"]), 4)

    def test_api_recommendations_endpoint_post(self):
        """POST request to /api/recommendations/ returns valid structured JSON."""
        url = reverse("activity_recommendations")
        payload = {"city": "Antarctica", "lat": -75.0, "temperature": -20.0}
        response = self.client.post(url, data=json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["environment_type"], "polar")


class LocationAndNotificationTests(TestCase):
    def setUp(self):
        from .models import UserProfile
        self.user = User.objects.create_user(username="elena", password="test-password-123")
        self.profile, _ = UserProfile.objects.get_or_create(user=self.user, saved_city="Ahmedabad")
        self.client.login(username="elena", password="test-password-123")

    def test_update_user_location(self):
        """User can update their geographical coordinates and city name."""
        url = reverse("update_user_location")
        payload = {"latitude": 23.0225, "longitude": 72.5714, "city": "Ahmedabad"}
        response = self.client.post(url, data=json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["city"], "Ahmedabad")

        profile = self.user.profile
        profile.refresh_from_db()
        self.assertAlmostEqual(profile.latitude, 23.0225)
        self.assertAlmostEqual(profile.longitude, 72.5714)
        self.assertEqual(profile.current_city, "Ahmedabad")

    def test_push_vapid_key_endpoint(self):
        """VAPID public key endpoint returns a valid key string."""
        url = reverse("get_vapid_public_key")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("publicKey", data)
        self.assertTrue(len(data["publicKey"]) > 20)

    def test_push_subscribe_and_unsubscribe(self):
        """Web push subscription can be registered and subsequently removed."""
        from .models import WebPushSubscription

        sub_url = reverse("push_subscribe")
        payload = {
            "endpoint": "https://fcm.googleapis.com/fcm/send/fake-test-token-123",
            "keys": {
                "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QT9EgVKA",
                "auth": "tBHItJI5svbpez7KI4CCXg",
            },
        }
        res = self.client.post(sub_url, data=json.dumps(payload), content_type="application/json")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["ok"])
        self.assertTrue(WebPushSubscription.objects.filter(user=self.user, endpoint=payload["endpoint"]).exists())

        unsub_url = reverse("push_unsubscribe")
        res2 = self.client.post(unsub_url, data=json.dumps({"endpoint": payload["endpoint"]}), content_type="application/json")
        self.assertEqual(res2.status_code, 200)
        self.assertTrue(res2.json()["ok"])
        self.assertFalse(WebPushSubscription.objects.filter(user=self.user, endpoint=payload["endpoint"]).exists())

    def test_notification_preferences_get_and_post(self):
        """User can retrieve and customize weather alert preferences and frequencies."""
        url = reverse("notification_preferences")
        res_get = self.client.get(url)
        self.assertEqual(res_get.status_code, 200)
        prefs = res_get.json()["preferences"]
        self.assertTrue(prefs["weather_alerts_enabled"])
        self.assertEqual(prefs["alert_frequency"], "immediate")

        update_payload = {
            "weather_alerts_enabled": True,
            "alert_frequency": "daily",
            "notify_rain": False,
            "notify_storms": True,
            "notify_temp_extremes": True,
            "notify_wind": False,
        }
        res_post = self.client.post(url, data=json.dumps(update_payload), content_type="application/json")
        self.assertEqual(res_post.status_code, 200)

        profile = self.user.profile
        profile.refresh_from_db()
        self.assertEqual(profile.alert_frequency, "daily")
        self.assertFalse(profile.notify_rain)
        self.assertTrue(profile.notify_storms)
        self.assertFalse(profile.notify_wind)

    def test_sw_js_served(self):
        """Root-scoped service worker is served with javascript content type."""
        url = reverse("service_worker")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("application/javascript", response["Content-Type"])
        self.assertIn("addEventListener", response.content.decode("utf-8"))

    def test_evaluate_weather_for_alerts(self):
        """Meteorological evaluation engine detects severe weather, rain, heat, and cold accurately."""
        from .weather_notifications import evaluate_weather_for_alerts

        profile = self.user.profile

        # Thunderstorm (code 95)
        storm_data = {
            "cityName": "Ahmedabad",
            "current": {"weather_code": 95, "temperature_2m": 29.0},
        }
        alert = evaluate_weather_for_alerts(storm_data, profile)
        self.assertIsNotNone(alert)
        self.assertEqual(alert["type"], "storm")

        # Rain (code 61)
        rain_data = {
            "cityName": "Mumbai",
            "current": {"weather_code": 61, "temperature_2m": 26.0},
        }
        alert = evaluate_weather_for_alerts(rain_data, profile)
        self.assertIsNotNone(alert)
        self.assertEqual(alert["type"], "rain")

        # Extreme Heat (42°C)
        heat_data = {
            "cityName": "Delhi",
            "current": {"weather_code": 0, "temperature_2m": 42.0},
        }
        alert = evaluate_weather_for_alerts(heat_data, profile)
        self.assertIsNotNone(alert)
        self.assertEqual(alert["type"], "heat")

        # Severe Cold (-8°C)
        cold_data = {
            "cityName": "Ladakh",
            "current": {"weather_code": 0, "temperature_2m": -8.0},
        }
        alert = evaluate_weather_for_alerts(cold_data, profile)
        self.assertIsNotNone(alert)
        self.assertEqual(alert["type"], "cold")

        # High Wind (45 km/h)
        wind_data = {
            "cityName": "Chennai",
            "current": {"weather_code": 1, "temperature_2m": 28.0, "wind_speed_10m": 45.0},
        }
        alert = evaluate_weather_for_alerts(wind_data, profile)
        self.assertIsNotNone(alert)
        self.assertEqual(alert["type"], "wind")

    def test_trip_planner_view_contains_notifications(self):
        """Trip Planner tab renders the notification bell and notifications panel."""
        from .models import TripNotification

        TripNotification.objects.create(
            user=self.user,
            city="Goa",
            title="Trip Alert",
            message="Check weather updates",
            notification_type="day1_test",
            is_read=False,
        )

        response = self.client.get(reverse("trip_planner"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "notificationsListPanel")
        self.assertContains(response, "toggleNotificationsList()")
        self.assertContains(response, "Trip Alert")
        self.assertEqual(response.context["unread_notifications_count"], 1)

    def test_home_view_contains_notifications(self):
        """Home page renders the notification bell for authenticated users."""
        from .models import TripNotification

        TripNotification.objects.create(
            user=self.user,
            city="Goa",
            title="Trip Update",
            message="Weather tracker active",
            notification_type="day1_test",
            is_read=False,
        )

        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "notificationsListPanel")
        self.assertContains(response, "toggleNotificationsList()")
        self.assertContains(response, "Trip Update")

    def test_mark_notification_read_and_read_all(self):
        """User can mark a single or all notifications as read."""
        from .models import TripNotification

        n1 = TripNotification.objects.create(user=self.user, city="Goa", title="N1", message="M1", is_read=False)
        n2 = TripNotification.objects.create(user=self.user, city="Goa", title="N2", message="M2", is_read=False)

        # Mark single
        res1 = self.client.get(reverse("mark_notification_read", args=[n1.id]))
        self.assertEqual(res1.status_code, 302)
        n1.refresh_from_db()
        self.assertTrue(n1.is_read)
        n2.refresh_from_db()
        self.assertFalse(n2.is_read)

        # Mark all
        res2 = self.client.get(reverse("mark_all_notifications_read"))
        self.assertEqual(res2.status_code, 302)
        n2.refresh_from_db()
        self.assertTrue(n2.is_read)

    def test_process_weather_notifications_command_dry_run(self):
        """Management command executes cleanly in dry-run mode without errors."""
        from django.core.management import call_command
        from io import StringIO

        out = StringIO()
        call_command("process_weather_notifications", dry_run=True, stdout=out)
        output = out.getvalue()
        self.assertIn("[DRY-RUN]", output)
