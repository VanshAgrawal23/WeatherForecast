"""
Context processors for SkyCast Weather Application.
Provides global access to user profile, notifications, and unread counts across all templates.
"""

from .models import UserProfile, TripNotification


def skycast_global_context(request):
    """
    Supplies consistent user profile and notification data to every template,
    ensuring navigation bells, badges, and dropdowns work seamlessly on all pages.
    """
    if not request.user.is_authenticated:
        return {
            "notifications": [],
            "latest_notification": None,
            "unread_notifications_count": 0,
            "profile": None,
        }

    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    notifications = TripNotification.objects.filter(user=request.user).order_by("-created_at")[:10]
    unread_notifications_count = TripNotification.objects.filter(user=request.user, is_read=False).count()

    return {
        "profile": profile,
        "notifications": notifications,
        "latest_notification": notifications.first() if notifications.exists() else None,
        "unread_notifications_count": unread_notifications_count,
    }
