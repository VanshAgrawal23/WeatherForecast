from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("Weather/", views.Weather, name="Weather"),
    path("search-history/", views.search_history, name="search_history"),
    path("search-history/record/", views.record_weather_search, name="record_weather_search"),
    path("search-history/clear/", views.clear_search_history, name="clear_search_history"),
    path("api/recommendations/", views.activity_recommendations, name="activity_recommendations"),
    path("trip-planner/", views.trip_planner_view, name="trip_planner"),
    path("add-trip/", views.add_trip, name="add_trip"),
    path("delete-trip/<int:trip_id>/", views.delete_trip, name="delete_trip"),
    path("notifications/", views.notifications_view, name="notifications"),
    path("clear-notifications/", views.clear_read_notifications, name="clear_read_notifications"),
    path("read-notification/<int:notif_id>/", views.mark_notification_read, name="mark_notification_read"),
    path("read-all-notifications/", views.mark_all_notifications_read, name="mark_all_notifications_read"),
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),

    # Location & Background Notification Endpoints
    path("sw.js", views.service_worker, name="service_worker"),
    path("api/push-vapid-key/", views.get_vapid_public_key, name="get_vapid_public_key"),
    path("api/push-subscribe/", views.push_subscribe, name="push_subscribe"),
    path("api/push-unsubscribe/", views.push_unsubscribe, name="push_unsubscribe"),
    path("api/update-location/", views.update_user_location, name="update_user_location"),
    path("api/notification-preferences/", views.notification_preferences, name="notification_preferences"),
    path("api/check-weather-alert/", views.check_weather_alert, name="check_weather_alert"),
]
