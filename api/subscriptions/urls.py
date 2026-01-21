from django.urls import path

from .views import (
    SubscriptionAPIView,
    SubscriptionActivateAPIView,
)

urlpatterns = [
    # Subscription endpoints (matching frontend expectations)
    path('', SubscriptionAPIView.as_view(), name='get_subscription'),
    path('activate/', SubscriptionActivateAPIView.as_view(), name='activate_subscription'),
]
