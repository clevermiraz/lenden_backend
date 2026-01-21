import logging
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from shops.models import Shop
from accounts.models import Customer, Notification, User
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
        try:
            shop = Shop.objects.get(owner=request.user)
        except Shop.DoesNotExist:
            return Response({
                'message': 'Shop not found. Please create a shop first.'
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
             - phone (str) or phone_number (str)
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
        try:
            shop = Shop.objects.get(owner=request.user)
            customer = Customer.objects.get(id=customer_id, shop=shop)
            serializer = CustomerSerializer(customer)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Shop.DoesNotExist:
            return Response({
                'message': 'Shop not found'
            }, status=status.HTTP_404_NOT_FOUND)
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
