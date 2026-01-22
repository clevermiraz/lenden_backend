import logging
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from django.contrib.auth.models import User
from shops.models import Shop
from accounts.models import Customer, Notification, CustomerUser
from .serializers import CustomerSerializer, CustomerCreateSerializer

logger = logging.getLogger(__name__)


class CustomerListCreateAPIView(APIView):
    """
    Endpoint for listing and creating customers
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        List all customers for the shop
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 404 Not Found:
        """
        from utils.shortcut import get_user_shop
        
        shop = get_user_shop(request.user)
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
             - phone (str) or phoneNumber (str)
             - name (str, optional)
        Returns:
            Response: JSONResponse
                - 201 Created:
                - 400 Bad Request:
        """
        from utils.shortcut import get_user_shop
        from django.db import transaction as db_transaction
        
        shop = get_user_shop(request.user)
        
        data = request.data
        phone_number = data.get('phone') or data.get('phoneNumber')
        name = data.get('name', '')
        
        # Validation
        if not phone_number:
            return Response({
                'message': 'Phone number is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if len(phone_number) < 10:
            return Response({
                'message': 'Invalid phone number.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            with db_transaction.atomic():
                # Check if customer already exists for this shop
                customer, created = Customer.objects.get_or_create(
                    shop=shop,
                    phone_number=phone_number,
                    defaults={'name': name}
                )
                
                if not created:
                    # Update existing customer
                    if name:
                        customer.name = name
                    customer.save()
                
                # Optionally link to CustomerUser if customer has registered
                try:
                    user = User.objects.get(username=phone_number)
                    if hasattr(user, 'customer_user'):
                        customer.customer_user = user.customer_user
                        customer.save()
                except User.DoesNotExist:
                    pass  # Customer not registered yet, that's fine
                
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


class CustomerDetailUpdateAPIView(APIView):
    """
    Endpoint for retrieving and updating customer details
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, customer_id):
        """
        Get specific customer details
        Args:
            request (HttpRequest):
            customer_id (int):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 404 Not Found:
        """
        from utils.shortcut import get_user_shop
        
        shop = get_user_shop(request.user)
        try:
            customer = Customer.objects.get(id=customer_id, shop=shop)
            serializer = CustomerSerializer(customer)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Customer.DoesNotExist:
            return Response({
                'message': 'Customer not found'
            }, status=status.HTTP_404_NOT_FOUND)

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
        from utils.shortcut import get_user_shop
        
        shop = get_user_shop(request.user)
        try:
            customer = Customer.objects.get(id=customer_id, shop=shop)
        except Customer.DoesNotExist:
            return Response({
                'message': 'Customer not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        data = request.data
        name = data.get('name')
        
        # Update customer
        if name is not None:
            customer.name = name
        customer.save()
        
        return Response({
            'message': 'Customer updated successfully',
            'customer': CustomerSerializer(customer).data
        }, status=status.HTTP_200_OK)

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
        from utils.shortcut import get_user_shop
        
        shop = get_user_shop(request.user)
        try:
            customer = Customer.objects.get(id=customer_id, shop=shop)
        except Customer.DoesNotExist:
            return Response({
                'message': 'Customer not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        data = request.data
        name = data.get('name')
        
        # Update customer
        if name is not None:
            customer.name = name
        customer.save()
        
        return Response({
            'message': 'Customer updated successfully',
            'customer': CustomerSerializer(customer).data
        }, status=status.HTTP_200_OK)
