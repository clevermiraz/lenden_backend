import logging
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction as db_transaction
from django.utils import timezone
from datetime import timedelta

from accounts.models import User, Notification, Customer, Subscription
from shops.models import Shop

from .serializers import (
    UserSerializer, UserRegistrationSerializer, UserLoginSerializer,
    NotificationSerializer, SubscriptionSerializer
)
from api.customers.serializers import CustomerSerializer, CustomerCreateSerializer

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
             - phone (str)
             - password (str)
             - first_name (str, optional)
             - last_name (str, optional)
        Returns:
            Response: JSONResponse
                - 201 Created:
                - 400 Bad Request:
        """
        # The serializer expects 'phone' field and maps it to 'phone_number' via source parameter
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            try:
                with db_transaction.atomic():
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
             - phone (str)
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


class CustomerAPIView(APIView):
    """
    Endpoint for customer management
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, customer_id=None):
        """
        List all customers or get specific customer
        Args:
            request (HttpRequest):
            customer_id (int, optional):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 404 Not Found:
        """
        try:
            shop = Shop.objects.get(owner=request.user)
        except Shop.DoesNotExist:
            return Response({
                'message': 'Shop not found. Please create a shop first.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        if customer_id:
            try:
                customer = Customer.objects.get(id=customer_id, shop=shop)
                serializer = CustomerSerializer(customer)
                return Response(serializer.data, status=status.HTTP_200_OK)
            except Customer.DoesNotExist:
                return Response({
                    'message': 'Customer not found'
                }, status=status.HTTP_404_NOT_FOUND)
        
        customers = Customer.objects.filter(shop=shop)
        serializer = CustomerSerializer(customers, many=True)
        return Response({
            'customers': serializer.data
        }, status=status.HTTP_200_OK)

    def post(self, request):
        """
        Create a new customer
        Args:
            request (HttpRequest): request contains
             - phone (str)
             - name (str, optional)
        Returns:
            Response: JSONResponse
                - 201 Created:
                - 400 Bad Request:
        """
        try:
            shop = Shop.objects.get(owner=request.user)
        except Shop.DoesNotExist:
            return Response({
                'message': 'Shop not found. Please create a shop first.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Handle camelCase from frontend
        data = request.data.copy()
        if 'phone' in data:
            data['phone_number'] = data.pop('phone')
        
        serializer = CustomerCreateSerializer(data=data)
        if serializer.is_valid():
            try:
                phone_number = serializer.validated_data['phone_number']
                
                # Check if customer already exists
                customer, created = Customer.objects.get_or_create(
                    shop=shop,
                    phone_number=phone_number,
                    defaults=serializer.validated_data
                )
                
                if not created:
                    # Update existing customer
                    for key, value in serializer.validated_data.items():
                        setattr(customer, key, value)
                    customer.save()
                
                # Try to find or create user account for customer
                user, user_created = User.objects.get_or_create(
                    phone_number=phone_number,
                    defaults={'username': phone_number, 'is_active': True}
                )
                customer.user = user
                customer.save()
                
                # Send notification to customer (if they have an account)
                if user_created or not user.is_active:
                    Notification.objects.create(
                        user=user,
                        notification_type='general',
                        title='Welcome to Lenden',
                        message=f'You have been added as a customer to {shop.name}. You can now view your ledger.'
                    )
                
                return Response({
                    'message': 'Customer created/updated successfully',
                    'customer': CustomerSerializer(customer).data
                }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
            except Exception as e:
                logger.error(f"Error creating customer: {str(e)}", exc_info=True)
                return Response({
                    'message': 'Server Error',
                    'error': str(e)
                }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'message': 'Failed to create customer',
            'error': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, customer_id):
        """
        Update customer details (full update)
        Args:
            request (HttpRequest):
            customer_id (int):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 404 Not Found:
        """
        try:
            shop = Shop.objects.get(owner=request.user)
            customer = Customer.objects.get(id=customer_id, shop=shop)
            serializer = CustomerSerializer(customer, data=request.data, partial=False)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'message': 'Customer updated successfully',
                    'customer': serializer.data
                }, status=status.HTTP_200_OK)
            return Response({
                'message': 'Failed to update customer',
                'error': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        except Shop.DoesNotExist:
            return Response({
                'message': 'Shop not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Customer.DoesNotExist:
            return Response({
                'message': 'Customer not found'
            }, status=status.HTTP_404_NOT_FOUND)

    def patch(self, request, customer_id):
        """
        Update customer details (partial update)
        Args:
            request (HttpRequest):
            customer_id (int):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 404 Not Found:
        """
        try:
            shop = Shop.objects.get(owner=request.user)
            customer = Customer.objects.get(id=customer_id, shop=shop)
            serializer = CustomerSerializer(customer, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'message': 'Customer updated successfully',
                    'customer': serializer.data
                }, status=status.HTTP_200_OK)
            return Response({
                'message': 'Failed to update customer',
                'error': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        except Shop.DoesNotExist:
            return Response({
                'message': 'Shop not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Customer.DoesNotExist:
            return Response({
                'message': 'Customer not found'
            }, status=status.HTTP_404_NOT_FOUND)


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
