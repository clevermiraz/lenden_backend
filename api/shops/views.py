import logging
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db import transaction

from shops.models import Shop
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
        try:
            shop = Shop.objects.get(owner=request.user)
            serializer = ShopSerializer(shop)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Shop.DoesNotExist:
            return Response({
                'message': 'Shop not found. Please create a shop first.'
            }, status=status.HTTP_404_NOT_FOUND)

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
        # Check if user already has a shop
        if Shop.objects.filter(owner=request.user).exists():
            return Response({
                'message': 'You already have a shop. Only one shop per account is allowed in MVP.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Handle camelCase from frontend
        data = request.data.copy()
        if 'shopName' in data:
            data['name'] = data.pop('shopName')
        
        serializer = ShopCreateSerializer(data=data)
        if serializer.is_valid():
            try:
                with transaction.atomic():
                    shop = serializer.save(owner=request.user)
                    return Response({
                        'message': 'Shop created successfully',
                        'shop': ShopSerializer(shop).data
                    }, status=status.HTTP_201_CREATED)
            except Exception as e:
                logger.error(f"Error creating shop: {str(e)}", exc_info=True)
                return Response({
                    'message': 'Server Error',
                    'error': str(e)
                }, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            'message': 'Failed to create shop',
            'error': serializer.errors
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
        try:
            shop = Shop.objects.get(owner=request.user)
            serializer = ShopSerializer(shop, data=request.data, partial=False)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'message': 'Shop updated successfully',
                    'shop': serializer.data
                }, status=status.HTTP_200_OK)
            return Response({
                'message': 'Failed to update shop',
                'error': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        except Shop.DoesNotExist:
            return Response({
                'message': 'Shop not found'
            }, status=status.HTTP_404_NOT_FOUND)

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
        try:
            shop = Shop.objects.get(owner=request.user)
            serializer = ShopSerializer(shop, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'message': 'Shop updated successfully',
                    'shop': serializer.data
                }, status=status.HTTP_200_OK)
            return Response({
                'message': 'Failed to update shop',
                'error': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        except Shop.DoesNotExist:
            return Response({
                'message': 'Shop not found'
            }, status=status.HTTP_404_NOT_FOUND)
