import logging
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db import transaction

from django.contrib.auth.models import User
from shops.models import Shop
from accounts.models import ShopOwner
from .serializers import ShopSerializer, ShopCreateSerializer

logger = logging.getLogger(__name__)


class ShopAPIView(APIView):
    """
    Endpoint for shop management
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Get shop details
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 404 Not Found:
        """
        from utils.shortcut import get_user_shop
        
        shop = get_user_shop(request.user)
        serializer = ShopSerializer(shop)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        """
        Create shop (one shop per user in MVP)
        Args:
            request (HttpRequest): request contains
             - shopName (str) or name (str)
             - shop_type (str, optional)
             - language (str, optional)
        Returns:
            Response: JSONResponse
                - 201 Created:
                - 400 Bad Request:
        """
        # Ensure user is authenticated
        if not request.user or not request.user.is_authenticated:
            return Response({
                'message': 'Authentication required'
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        # Check if user already has a shop
        if Shop.objects.filter(owner=request.user).exists():
            return Response({
                'message': 'You already have a shop. Only one shop per account is allowed in MVP.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        data = request.data
        shop_name = data.get('shopName') or data.get('name')
        phone_number = data.get('phone') or data.get('phone_number')
        address = data.get('address')
        
        # Validation
        if not shop_name:
            return Response({
                'message': 'Shop name is required.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not shop_name.strip():
            return Response({
                'message': 'Shop name cannot be empty.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            with transaction.atomic():
                user = request.user
                
                # Ensure ShopOwner profile exists
                phone_number = user.username if user.username else None
                
                # Get or create ShopOwner - handle phone_number uniqueness
                try:
                    shop_owner = ShopOwner.objects.get(user=user)
                except ShopOwner.DoesNotExist:
                    # Create new ShopOwner
                    # Check if phone_number is available
                    if phone_number and ShopOwner.objects.filter(phone_number=phone_number).exists():
                        # Phone number already taken by another ShopOwner, create without it
                        shop_owner = ShopOwner.objects.create(user=user, phone_number=None)
                    else:
                        # Phone number available or None, use it
                        shop_owner = ShopOwner.objects.create(
                            user=user,
                            phone_number=phone_number
                        )
                
                # Create the shop
                shop = Shop.objects.create(
                    owner=user,
                    name=shop_name,
                    phone_number=phone_number,
                    address=address
                )
                
                return Response({
                    'message': 'Shop created successfully',
                    'shop': ShopSerializer(shop).data
                }, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Error creating shop: {str(e)}", exc_info=True)
            import traceback
            error_trace = traceback.format_exc()
            logger.error(f"Full traceback: {error_trace}")
            return Response({
                'message': 'Server Error',
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        """
        Update shop details (full update)
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 404 Not Found:
        """
        from utils.shortcut import get_user_shop
        
        shop = get_user_shop(request.user)
        data = request.data.copy()
        
        # Validate shop name (required for PUT)
        shop_name = data.get('shopName') or data.get('name')
        if not shop_name or not shop_name.strip():
            return Response({
                'message': 'Shop name is required.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Update shop fields directly
        shop.name = shop_name.strip()
        shop.address = data.get('address', '') or ''
        
        # Update phone_number if provided (always update if key exists in data)
        if 'phone_number' in data or 'phone' in data:
            phone_number = data.get('phone_number') or data.get('phone')
            if phone_number:
                shop.phone_number = phone_number.strip() if phone_number.strip() else None
            else:
                # Empty string or None means clear the phone number
                shop.phone_number = None
        
        shop.save()
        
        serializer = ShopSerializer(shop)
        return Response({
            'message': 'Shop updated successfully',
            'shop': serializer.data
        }, status=status.HTTP_200_OK)

    def patch(self, request):
        """
        Update shop details (partial update)
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 404 Not Found:
        """
        from utils.shortcut import get_user_shop
        
        shop = get_user_shop(request.user)
        data = request.data.copy()
        
        # Validate shop name if provided
        shop_name = data.get('shopName') or data.get('name')
        if shop_name is not None:
            if not shop_name.strip():
                return Response({
                    'message': 'Shop name cannot be empty.'
                }, status=status.HTTP_400_BAD_REQUEST)
            shop.name = shop_name.strip()
        
        # Update address if provided
        if 'address' in data:
            shop.address = data.get('address', '') or ''
        
        # Update phone_number if provided (always update if key exists in data)
        if 'phone_number' in data or 'phone' in data:
            phone_number = data.get('phone_number') or data.get('phone')
            if phone_number:
                shop.phone_number = phone_number.strip() if phone_number.strip() else None
            else:
                # Empty string or None means clear the phone number
                shop.phone_number = None
        
        shop.save()
        
        serializer = ShopSerializer(shop)
        return Response({
            'message': 'Shop updated successfully',
            'shop': serializer.data
        }, status=status.HTTP_200_OK)
