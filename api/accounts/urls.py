from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CustomerShopsAPIView,
    NotificationListAPIView,
    NotificationReadAPIView,
    NotificationReadAllAPIView,
    ProfileAPIView,
    SignInAPIView,
    SignUpAPIView,
    SubscriptionAPIView,
    SubscriptionActivateAPIView,
)

urlpatterns = [
    # Authentication
    path('sign-up/', SignUpAPIView.as_view(), name='sign_up'),
    path('sign-in/', SignInAPIView.as_view(), name='sign_in'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Profile
    path('profile/', ProfileAPIView.as_view(), name='profile'),
    
    # Customer shops (for customers to see shops they're linked to)
    path('customer-shops/', CustomerShopsAPIView.as_view(), name='customer_shops'),
    
    # Notifications
    path('notifications/', NotificationListAPIView.as_view(), name='notifications'),
    path('notifications/<int:notification_id>/read/', NotificationReadAPIView.as_view(), name='mark_notification_read'),
    path('notifications/read-all/', NotificationReadAllAPIView.as_view(), name='mark_all_notifications_read'),
    
    # Subscriptions
    path('subscription/', SubscriptionAPIView.as_view(), name='get_subscription'),
    path('subscription/activate/', SubscriptionActivateAPIView.as_view(), name='activate_subscription'),
]
