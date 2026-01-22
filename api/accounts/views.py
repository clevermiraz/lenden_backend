import logging
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction as db_transaction
from django.utils import timezone
from datetime import timedelta

from django.contrib.auth.models import User
from accounts.models import Notification, Customer, Subscription, ShopOwner, CustomerUser
from shops.models import Shop

from .serializers import (
    UserSerializer, UserRegistrationSerializer, UserLoginSerializer,
    NotificationSerializer, SubscriptionSerializer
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
             - phone (str) or phoneNumber (str)
             - password (str)
             - firstName (str, optional)
             - lastName (str, optional)
             - userType (str, optional): 'dokandar' or 'customer'
        Returns:
            Response: JSONResponse
                - 201 Created:
                - 400 Bad Request:
        """
        data = request.data
        phone = data.get('phone') or data.get('phoneNumber')
        password = data.get('password')
        first_name = data.get('firstName') or data.get('first_name', '')
        last_name = data.get('lastName') or data.get('last_name', '')
        user_type = data.get('userType') or data.get('user_type', 'shop_owner')  # Default to shop owner
        
        # Normalize user_type (handle 'dokandar' as 'shop_owner')
        if user_type == 'dokandar':
            user_type = 'shop_owner'
        
        # Validation
        if not phone:
            return Response({
                'message': 'Phone number is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not password:
            return Response({
                'message': 'Password is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if len(password) < 6:
            return Response({
                'message': 'Password must be at least 6 characters long'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if user already exists (phone is stored as username)
        if User.objects.filter(username=phone).exists():
            return Response({
                'message': 'User with this phone number already exists'
            }, status=status.HTTP_409_CONFLICT)
        
        try:
            with db_transaction.atomic():
                # Normalize user_type
                if user_type not in ['shop_owner', 'customer']:
                    user_type = 'shop_owner'  # Default to shop owner
                
                # Create user with phone_number as username (like amal-backend pattern)
                user = User.objects.create_user(
                    username=phone,  # Use phone_number as username
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    email=''  # Empty email by default
                )
                
                # Create appropriate profile based on user_type
                if user_type == 'shop_owner':
                    # Create ShopOwner profile
                    shop_owner = ShopOwner.objects.create(
                        user=user,
                        phone_number=phone
                    )
                    # Create subscription with free trial (only for shop owners)
                    Subscription.objects.create(user=user)
                elif user_type == 'customer':
                    # Create CustomerUser profile
                    customer_user = CustomerUser.objects.create(
                        user=user,
                        phone_number=phone
                    )
                    # Link existing Customer records (from all shops) with this phone number
                    Customer.objects.filter(phone_number=phone, customer_user__isnull=True).update(customer_user=customer_user)
                
                # Generate tokens
                refresh = RefreshToken.for_user(user)
                
                return Response({
                    'message': 'Registration successful',
                    'user': UserSerializer(user).data,
                    'userType': user_type,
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
             - phone (str) or phoneNumber (str)
             - password (str)
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 400 Bad Request:
        """
        data = request.data
        phone_number = data.get('phone') or data.get('phoneNumber')
        password = data.get('password')
        
        # Validation
        if not phone_number or not password:
            return Response({
                'message': 'Must include phone and password.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        from django.contrib.auth import authenticate
        user = authenticate(username=phone_number, password=password)
        
        if not user:
            return Response({
                'message': 'Invalid phone number or password.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not user.is_active:
            return Response({
                'message': 'User account is disabled.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Intelligently determine user type from profile models
        user_type = None
        
        # Check if user has ShopOwner profile
        if hasattr(user, 'shop_owner'):
            user_type = 'shop_owner'
        # Check if user has CustomerUser profile
        elif hasattr(user, 'customer_user'):
            user_type = 'customer'
        # Fallback: determine from relationships
        else:
            # Check if user has a shop (shop owner)
            if Shop.objects.filter(owner=user).exists():
                user_type = 'shop_owner'
                # Create ShopOwner profile if missing
                shop_owner, _ = ShopOwner.objects.get_or_create(
                    user=user,
                    defaults={'phone_number': user.username}
                )
            # Check if user has customer records (customer)
            elif hasattr(user, 'customer_user') and Customer.objects.filter(customer_user=user.customer_user).exists():
                user_type = 'customer'
                # Create CustomerUser profile if missing
                customer_user, _ = CustomerUser.objects.get_or_create(
                    user=user,
                    defaults={'phone_number': user.username}
                )
            else:
                # Default to shop_owner if nothing found
                user_type = 'shop_owner'
                ShopOwner.objects.get_or_create(
                    user=user,
                    defaults={'phone_number': user.username}
                )
        
        refresh = RefreshToken.for_user(user)
        return Response({
            'message': 'Login successful',
            'user': UserSerializer(user).data,
            'userType': user_type,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_200_OK)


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
        user = request.user
        data = request.data
        first_name = data.get('firstName') or data.get('first_name')
        last_name = data.get('lastName') or data.get('last_name')
        email = data.get('email')
        
        # Update user fields
        if first_name is not None:
            user.first_name = first_name
        if last_name is not None:
            user.last_name = last_name
        if email is not None:
            user.email = email
        
        user.save()
        
        return Response({
            'message': 'Profile updated successfully',
            'user': UserSerializer(user).data
        }, status=status.HTTP_200_OK)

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
        user = request.user
        data = request.data
        first_name = data.get('firstName') or data.get('first_name')
        last_name = data.get('lastName') or data.get('last_name')
        email = data.get('email')
        
        # Update user fields
        if first_name is not None:
            user.first_name = first_name
        if last_name is not None:
            user.last_name = last_name
        if email is not None:
            user.email = email
        
        user.save()
        
        return Response({
            'message': 'Profile updated successfully',
            'user': UserSerializer(user).data
        }, status=status.HTTP_200_OK)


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


class CustomerShopsAPIView(APIView):
    """
    Endpoint for customers to see shops they are linked to
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Get all shops where the user is registered as a customer
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
        """
        from transactions.models import CreditEntry, PaymentEntry
        from django.db.models import Sum
        
        # Get all Customer records linked to this user's CustomerUser profile
        if not hasattr(request.user, 'customer_user'):
            return Response({
                'shops': [],
                'count': 0
            }, status=status.HTTP_200_OK)
        
        customer_records = Customer.objects.filter(customer_user=request.user.customer_user).select_related('shop')
        
        shops_data = []
        for customer in customer_records:
            shop = customer.shop
            # Calculate balance from confirmed transactions
            credits = CreditEntry.objects.filter(customer=customer, status='confirmed').aggregate(Sum('amount'))['amount__sum'] or 0
            payments = PaymentEntry.objects.filter(customer=customer, status='confirmed').aggregate(Sum('amount'))['amount__sum'] or 0
            balance = float(credits - payments)
            
            shops_data.append({
                'shop_id': shop.id,
                'shop_name': shop.name,
                'shop_type': shop.shop_type,
                'customer_id': customer.id,
                'customer_name': customer.name,
                'balance': balance,
            })
        
        return Response({
            'shops': shops_data,
            'count': len(shops_data)
        }, status=status.HTTP_200_OK)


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
