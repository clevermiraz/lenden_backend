import logging
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction as db_transaction

from accounts.models import User, Notification
from api.accounts.serializers import (
    UserSerializer, UserRegistrationSerializer, UserLoginSerializer,
    NotificationSerializer
)

logger = logging.getLogger(__name__)


class SignUpAPIView(APIView):
    """
    Endpoint for registering a new user
    """
    permission_classes = [AllowAny]

    def post(self, request):
        """
        Validate and register a new user
        Args:
            request (HttpRequest): request contains
             - phone (str) or phone_number (str)
             - password (str)
             - first_name (str, optional)
             - last_name (str, optional)
        Returns:
            Response: JSONResponse
                - 201 Created:
                - 400 Bad Request:
        """
        # Handle both camelCase and snake_case
        data = request.data.copy()
        if 'phone' in data:
            data['phone_number'] = data.pop('phone')
        
        serializer = UserRegistrationSerializer(data=data)
        if serializer.is_valid():
            try:
                with db_transaction.atomic():
                    from accounts.models import Subscription
                    user = serializer.save()
                    # Create subscription with free trial
                    Subscription.objects.create(user=user)
                    # Generate tokens
                    refresh = RefreshToken.for_user(user)
                    return Response({
                        'message': 'Registration successful',
                        'user': UserSerializer(user).data,
                        'tokens': {
                            'refresh': str(refresh),
                            'access': str(refresh.access_token),
                        }
                    }, status=status.HTTP_201_CREATED)
            except Exception as e:
                logger.error(f"Error during user registration: {str(e)}", exc_info=True)
                return Response({
                    'message': 'Server Error. Please try again later.',
                    'error': str(e)
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        return Response({
            'message': 'Registration failed',
            'error': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class SignInAPIView(APIView):
    """
    Endpoint for user login
    """
    permission_classes = [AllowAny]

    def post(self, request):
        """
        Authenticate user and return JWT tokens
        Args:
            request (HttpRequest): request contains
             - phone (str) or phone_number (str)
             - password (str)
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 400 Bad Request:
        """
        # Handle both camelCase and snake_case
        data = request.data.copy()
        if 'phone' in data:
            data['phone'] = data['phone']
        elif 'phone_number' in data:
            data['phone'] = data.pop('phone_number')
        
        serializer = UserLoginSerializer(data=data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            refresh = RefreshToken.for_user(user)
            return Response({
                'message': 'Login successful',
                'user': UserSerializer(user).data,
                'tokens': {
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                }
            }, status=status.HTTP_200_OK)
        return Response({
            'message': 'Login failed',
            'error': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class ProfileAPIView(APIView):
    """
    Endpoint for retrieving and updating user profile
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Get user profile
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
        """
        serializer = UserSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request):
        """
        Update user profile (full update)
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 400 Bad Request:
        """
        serializer = UserSerializer(request.user, data=request.data, partial=False)
        if serializer.is_valid():
            serializer.save()
            return Response({
                'message': 'Profile updated successfully',
                'user': serializer.data
            }, status=status.HTTP_200_OK)
        return Response({
            'message': 'Failed to update profile',
            'error': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request):
        """
        Update user profile (partial update)
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 400 Bad Request:
        """
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                'message': 'Profile updated successfully',
                'user': serializer.data
            }, status=status.HTTP_200_OK)
        return Response({
            'message': 'Failed to update profile',
            'error': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class NotificationListAPIView(APIView):
    """
    Endpoint for listing user notifications
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Get user notifications
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
        """
        notifications = Notification.objects.filter(user=request.user)
        serializer = NotificationSerializer(notifications, many=True)
        return Response({
            'notifications': serializer.data
        }, status=status.HTTP_200_OK)


class NotificationReadAPIView(APIView):
    """
    Endpoint for marking notification as read
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, notification_id):
        """
        Mark notification as read
        Args:
            request (HttpRequest):
            notification_id (int):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 404 Not Found:
        """
        try:
            notification = Notification.objects.get(id=notification_id, user=request.user)
            notification.is_read = True
            notification.save()
            return Response({
                'message': 'Notification marked as read'
            }, status=status.HTTP_200_OK)
        except Notification.DoesNotExist:
            return Response({
                'error': 'Notification not found'
            }, status=status.HTTP_404_NOT_FOUND)


class NotificationReadAllAPIView(APIView):
    """
    Endpoint for marking all notifications as read
    """
    permission_classes = [IsAuthenticated]

    def put(self, request):
        """
        Mark all notifications as read
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
        """
        updated_count = Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({
            'message': f'All notifications marked as read ({updated_count} updated)'
        }, status=status.HTTP_200_OK)
