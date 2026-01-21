import logging
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from datetime import timedelta

from accounts.models import Subscription
from .serializers import SubscriptionSerializer

logger = logging.getLogger(__name__)


class SubscriptionAPIView(APIView):
    """
    Endpoint for subscription management
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Get user subscription details
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 404 Not Found:
        """
        try:
            subscription = Subscription.objects.get(user=request.user)
            serializer = SubscriptionSerializer(subscription)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Subscription.DoesNotExist:
            return Response({
                'message': 'Subscription not found'
            }, status=status.HTTP_404_NOT_FOUND)


class SubscriptionActivateAPIView(APIView):
    """
    Endpoint for activating subscription after trial
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Activate subscription after trial (payment would be handled by payment gateway)
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 400 Bad Request:
                - 404 Not Found:
        """
        try:
            subscription = Subscription.objects.get(user=request.user)
            
            if subscription.status == 'active':
                return Response({
                    'message': 'Subscription is already active'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # In MVP, we'll just activate the subscription
            # In production, this would verify payment first
            subscription.status = 'active'
            subscription.subscription_start_date = timezone.now()
            subscription.subscription_end_date = timezone.now() + timedelta(days=30)  # 1 month
            subscription.save()
            
            serializer = SubscriptionSerializer(subscription)
            return Response({
                'message': 'Subscription activated successfully',
                'subscription': serializer.data
            }, status=status.HTTP_200_OK)
        
        except Subscription.DoesNotExist:
            return Response({
                'message': 'Subscription not found'
            }, status=status.HTTP_404_NOT_FOUND)
