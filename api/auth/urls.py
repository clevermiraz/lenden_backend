from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    SignUpAPIView,
    SignInAPIView,
    ProfileAPIView,
    NotificationListAPIView,
    NotificationReadAPIView,
    NotificationReadAllAPIView,
)

urlpatterns = [
    # Authentication endpoints (matching frontend expectations)
    path('register/', SignUpAPIView.as_view(), name='register'),
    path('login/', SignInAPIView.as_view(), name='login'),
    path('sign-up/', SignUpAPIView.as_view(), name='sign_up'),  # Backward compatibility
    path('sign-in/', SignInAPIView.as_view(), name='sign_in'),  # Backward compatibility
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Profile endpoints
    path('profile/', ProfileAPIView.as_view(), name='profile'),
    path('profile/update/', ProfileAPIView.as_view(), name='profile_update'),  # Frontend expects this
    
    # Notifications
    path('notifications/', NotificationListAPIView.as_view(), name='notifications'),
    path('notifications/<int:notification_id>/read/', NotificationReadAPIView.as_view(), name='mark_notification_read'),
    path('notifications/read-all/', NotificationReadAllAPIView.as_view(), name='mark_all_notifications_read'),
]
