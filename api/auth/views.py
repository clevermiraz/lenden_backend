import logging
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction as db_transaction

from django.contrib.auth.models import User
from accounts.models import Notification, Customer, Subscription, ShopOwner, CustomerUser
from shops.models import Shop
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
        phone = data.get('phone')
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
                    # Normalize phone number for matching (remove spaces, dashes, etc.)
                    normalized_phone = phone.strip().replace(' ', '').replace('-', '').replace('+', '')
                    # Try exact match first
                    updated_count = Customer.objects.filter(phone_number=phone, customer_user__isnull=True).update(customer_user=customer_user)
                    # If no matches, try normalized phone number
                    if updated_count == 0:
                        Customer.objects.filter(phone_number=normalized_phone, customer_user__isnull=True).update(customer_user=customer_user)
                    # Also try matching with any variation
                    Customer.objects.filter(phone_number__contains=normalized_phone[-10:], customer_user__isnull=True).update(customer_user=customer_user)
                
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
            logger.warning(f"User {request.user.id} ({request.user.username}) does not have customer_user profile")
            return Response({
                'shops': [],
                'count': 0
            }, status=status.HTTP_200_OK)
        
        customer_user = request.user.customer_user
        customer_records = Customer.objects.filter(customer_user=customer_user).select_related('shop')
        
        # Debug logging
        logger.info(f"Customer user {customer_user.id} - phone: {customer_user.phone_number}")
        logger.info(f"Found {customer_records.count()} customer records linked to this customer_user")
        
        # If no records found, try to find by phone number and link them
        if customer_records.count() == 0:
            phone_number = customer_user.phone_number or request.user.username
            # Try to find unlinked customers with this phone number
            unlinked_customers = Customer.objects.filter(
                phone_number=phone_number,
                customer_user__isnull=True
            ).select_related('shop')
            
            if unlinked_customers.exists():
                logger.info(f"Found {unlinked_customers.count()} unlinked customers with phone {phone_number}, linking them...")
                unlinked_customers.update(customer_user=customer_user)
                # Re-fetch after linking
                customer_records = Customer.objects.filter(customer_user=customer_user).select_related('shop')
        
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
                'customer_id': customer.id,
                'customer_name': customer.name,
                'balance': balance,
            })
        
        return Response({
            'shops': shops_data,
            'count': len(shops_data)
        }, status=status.HTTP_200_OK)
