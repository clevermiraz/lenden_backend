import logging
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db import transaction as db_transaction
from django.db.models import Q, Sum
from django.utils import timezone
from datetime import date

from shops.models import Shop
from accounts.models import Customer, Notification
from transactions.models import CreditEntry, PaymentEntry
from .serializers import (
    CreditEntrySerializer, CreditEntryCreateSerializer, CreditEntryConfirmSerializer,
    PaymentEntrySerializer, PaymentEntryCreateSerializer, PaymentEntryConfirmSerializer,
    LedgerEntrySerializer
)

logger = logging.getLogger(__name__)


class CreditEntryAPIView(APIView):
    """
    Endpoint for credit entry management
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        List all credit entries for the shop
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
        
        # Optional filters
        customer_id = request.query_params.get('customer_id')
        status_filter = request.query_params.get('status', 'all')
        
        credits = CreditEntry.objects.filter(shop=shop)
        
        if customer_id:
            try:
                customer = Customer.objects.get(id=customer_id, shop=shop)
                credits = credits.filter(customer=customer)
            except Customer.DoesNotExist:
                return Response({
                    'message': 'Customer not found'
                }, status=status.HTTP_404_NOT_FOUND)
        
        if status_filter != 'all':
            credits = credits.filter(status=status_filter)
        
        credits = credits.order_by('-date', '-created_at')
        serializer = CreditEntrySerializer(credits, many=True)
        return Response({
            'credit_entries': serializer.data
        }, status=status.HTTP_200_OK)

    def post(self, request):
        """
        Create a credit entry
        Args:
            request (HttpRequest): request contains
             - customerId (int)
             - amount (decimal)
             - description (str)
             - date (date, optional)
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
        if 'customerId' in data:
            try:
                customer = Customer.objects.get(id=data['customerId'], shop=shop)
                data['customer'] = customer.id
            except Customer.DoesNotExist:
                return Response({
                    'message': 'Customer not found'
                }, status=status.HTTP_404_NOT_FOUND)
        
        serializer = CreditEntryCreateSerializer(data=data)
        if serializer.is_valid():
            customer_id = serializer.validated_data['customer'].id
            try:
                customer = Customer.objects.get(id=customer_id, shop=shop)
            except Customer.DoesNotExist:
                return Response({
                    'message': 'Customer not found'
                }, status=status.HTTP_404_NOT_FOUND)
            
            try:
                with db_transaction.atomic():
                    credit_entry = CreditEntry.objects.create(
                        shop=shop,
                        customer=customer,
                        amount=serializer.validated_data['amount'],
                        date=serializer.validated_data.get('date', date.today()),
                        description=serializer.validated_data['description']
                    )
                    
                    # Create notification for customer
                    if customer.user:
                        Notification.objects.create(
                            user=customer.user,
                            notification_type='credit_entry',
                            title='New Credit Entry',
                            message=f'A new credit entry of {credit_entry.amount} BDT has been added. Please confirm.'
                        )
                    
                    return Response({
                        'message': 'Credit entry created successfully',
                        'credit_entry': CreditEntrySerializer(credit_entry).data
                    }, status=status.HTTP_201_CREATED)
            except Exception as e:
                logger.error(f"Error creating credit entry: {str(e)}", exc_info=True)
                return Response({
                    'message': 'Server Error',
                    'error': str(e)
                }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'message': 'Failed to create credit entry',
            'error': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class CreditEntryConfirmAPIView(APIView):
    """
    Endpoint for confirming/rejecting credit entry (customer action)
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, credit_id):
        """
        Confirm or reject credit entry
        Args:
            request (HttpRequest): request contains
             - action (str): 'confirm' or 'reject'
             - rejected_reason (str, optional)
            credit_id (int):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 400 Bad Request:
                - 403 Forbidden:
        """
        serializer = CreditEntryConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'message': 'Invalid request',
                'error': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        action = serializer.validated_data['action']
        rejected_reason = serializer.validated_data.get('rejected_reason', '')
        
        try:
            credit_entry = CreditEntry.objects.get(id=credit_id)
            # Check if user is the customer
            if credit_entry.customer.user != request.user:
                return Response({
                    'message': 'You are not authorized to confirm this entry'
                }, status=status.HTTP_403_FORBIDDEN)
            
            if credit_entry.status != 'pending':
                return Response({
                    'message': 'This entry has already been processed'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                with db_transaction.atomic():
                    if action == 'confirm':
                        credit_entry.status = 'confirmed'
                        credit_entry.confirmed_by = request.user
                        credit_entry.confirmed_at = timezone.now()
                        credit_entry.save()
                        
                        # Notify shop owner
                        Notification.objects.create(
                            user=credit_entry.shop.owner,
                            notification_type='credit_confirmed',
                            title='Credit Entry Confirmed',
                            message=f'Customer {credit_entry.customer.name or credit_entry.customer.phone_number} confirmed credit entry of {credit_entry.amount} BDT.'
                        )
                        
                        return Response({
                            'message': 'Credit entry confirmed successfully',
                            'credit_entry': CreditEntrySerializer(credit_entry).data
                        }, status=status.HTTP_200_OK)
                    else:  # reject
                        credit_entry.status = 'rejected'
                        credit_entry.rejected_reason = rejected_reason
                        credit_entry.save()
                        
                        # Notify shop owner
                        Notification.objects.create(
                            user=credit_entry.shop.owner,
                            notification_type='credit_rejected',
                            title='Credit Entry Rejected',
                            message=f'Customer {credit_entry.customer.name or credit_entry.customer.phone_number} rejected credit entry of {credit_entry.amount} BDT.'
                        )
                        
                        return Response({
                            'message': 'Credit entry rejected',
                            'credit_entry': CreditEntrySerializer(credit_entry).data
                        }, status=status.HTTP_200_OK)
            except Exception as e:
                logger.error(f"Error confirming credit entry: {str(e)}", exc_info=True)
                return Response({
                    'message': 'Server Error',
                    'error': str(e)
                }, status=status.HTTP_400_BAD_REQUEST)
        
        except CreditEntry.DoesNotExist:
            return Response({
                'message': 'Credit entry not found'
            }, status=status.HTTP_404_NOT_FOUND)


class PaymentEntryAPIView(APIView):
    """
    Endpoint for payment entry management
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        List all payment entries for the shop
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
        
        # Optional filters
        customer_id = request.query_params.get('customer_id')
        status_filter = request.query_params.get('status', 'all')
        
        payments = PaymentEntry.objects.filter(shop=shop)
        
        if customer_id:
            try:
                customer = Customer.objects.get(id=customer_id, shop=shop)
                payments = payments.filter(customer=customer)
            except Customer.DoesNotExist:
                return Response({
                    'message': 'Customer not found'
                }, status=status.HTTP_404_NOT_FOUND)
        
        if status_filter != 'all':
            payments = payments.filter(status=status_filter)
        
        payments = payments.order_by('-date', '-created_at')
        serializer = PaymentEntrySerializer(payments, many=True)
        return Response({
            'payment_entries': serializer.data
        }, status=status.HTTP_200_OK)

    def post(self, request):
        """
        Create a payment entry
        Args:
            request (HttpRequest): request contains
             - customerId (int)
             - amount (decimal)
             - method (str): 'cash', 'bkash', 'nagad'
             - date (date, optional)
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
        if 'customerId' in data:
            try:
                customer = Customer.objects.get(id=data['customerId'], shop=shop)
                data['customer'] = customer.id
            except Customer.DoesNotExist:
                return Response({
                    'message': 'Customer not found'
                }, status=status.HTTP_404_NOT_FOUND)
        
        if 'method' in data:
            data['payment_method'] = data.pop('method')
        
        serializer = PaymentEntryCreateSerializer(data=data)
        if serializer.is_valid():
            customer_id = serializer.validated_data['customer'].id
            try:
                customer = Customer.objects.get(id=customer_id, shop=shop)
            except Customer.DoesNotExist:
                return Response({
                    'message': 'Customer not found'
                }, status=status.HTTP_404_NOT_FOUND)
            
            try:
                with db_transaction.atomic():
                    payment_entry = PaymentEntry.objects.create(
                        shop=shop,
                        customer=customer,
                        amount=serializer.validated_data['amount'],
                        date=serializer.validated_data.get('date', date.today()),
                        payment_method=serializer.validated_data.get('payment_method', 'cash')
                    )
                    
                    # Create notification for customer
                    if customer.user:
                        Notification.objects.create(
                            user=customer.user,
                            notification_type='payment_entry',
                            title='New Payment Entry',
                            message=f'A new payment entry of {payment_entry.amount} BDT has been recorded. Please confirm.'
                        )
                    
                    return Response({
                        'message': 'Payment entry created successfully',
                        'payment_entry': PaymentEntrySerializer(payment_entry).data
                    }, status=status.HTTP_201_CREATED)
            except Exception as e:
                logger.error(f"Error creating payment entry: {str(e)}", exc_info=True)
                return Response({
                    'message': 'Server Error',
                    'error': str(e)
                }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'message': 'Failed to create payment entry',
            'error': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class PaymentEntryConfirmAPIView(APIView):
    """
    Endpoint for confirming/rejecting payment entry (customer action)
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, payment_id):
        """
        Confirm or reject payment entry
        Args:
            request (HttpRequest): request contains
             - action (str): 'confirm' or 'reject'
             - rejected_reason (str, optional)
            payment_id (int):
        Returns:
            Response: JSONResponse
                - 200 OK:
                - 400 Bad Request:
                - 403 Forbidden:
        """
        serializer = PaymentEntryConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'message': 'Invalid request',
                'error': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        action = serializer.validated_data['action']
        rejected_reason = serializer.validated_data.get('rejected_reason', '')
        
        try:
            payment_entry = PaymentEntry.objects.get(id=payment_id)
            # Check if user is the customer
            if payment_entry.customer.user != request.user:
                return Response({
                    'message': 'You are not authorized to confirm this entry'
                }, status=status.HTTP_403_FORBIDDEN)
            
            if payment_entry.status != 'pending':
                return Response({
                    'message': 'This entry has already been processed'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                with db_transaction.atomic():
                    if action == 'confirm':
                        payment_entry.status = 'confirmed'
                        payment_entry.confirmed_by = request.user
                        payment_entry.confirmed_at = timezone.now()
                        payment_entry.save()
                        
                        # Notify shop owner
                        Notification.objects.create(
                            user=payment_entry.shop.owner,
                            notification_type='payment_confirmed',
                            title='Payment Entry Confirmed',
                            message=f'Customer {payment_entry.customer.name or payment_entry.customer.phone_number} confirmed payment entry of {payment_entry.amount} BDT.'
                        )
                        
                        return Response({
                            'message': 'Payment entry confirmed successfully',
                            'payment_entry': PaymentEntrySerializer(payment_entry).data
                        }, status=status.HTTP_200_OK)
                    else:  # reject
                        payment_entry.status = 'rejected'
                        payment_entry.rejected_reason = rejected_reason
                        payment_entry.save()
                        
                        # Notify shop owner
                        Notification.objects.create(
                            user=payment_entry.shop.owner,
                            notification_type='payment_rejected',
                            title='Payment Entry Rejected',
                            message=f'Customer {payment_entry.customer.name or payment_entry.customer.phone_number} rejected payment entry of {payment_entry.amount} BDT.'
                        )
                        
                        return Response({
                            'message': 'Payment entry rejected',
                            'payment_entry': PaymentEntrySerializer(payment_entry).data
                        }, status=status.HTTP_200_OK)
            except Exception as e:
                logger.error(f"Error confirming payment entry: {str(e)}", exc_info=True)
                return Response({
                    'message': 'Server Error',
                    'error': str(e)
                }, status=status.HTTP_400_BAD_REQUEST)
        
        except PaymentEntry.DoesNotExist:
            return Response({
                'message': 'Payment entry not found'
            }, status=status.HTTP_404_NOT_FOUND)


class CustomerLedgerAPIView(APIView):
    """
    Endpoint for customer ledger (shop owner view)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, customer_id):
        """
        Get customer ledger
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
        except Shop.DoesNotExist:
            return Response({
                'message': 'Shop not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Customer.DoesNotExist:
            return Response({
                'message': 'Customer not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Get all confirmed credit entries
        credits = CreditEntry.objects.filter(
            customer=customer,
            status='confirmed'
        ).order_by('-date', '-created_at')
        
        # Get all confirmed payment entries
        payments = PaymentEntry.objects.filter(
            customer=customer,
            status='confirmed'
        ).order_by('-date', '-created_at')
        
        # Calculate balance
        total_credits = credits.aggregate(Sum('amount'))['amount__sum'] or 0
        total_payments = payments.aggregate(Sum('amount'))['amount__sum'] or 0
        balance = total_credits - total_payments
        
        # Combine entries
        ledger_entries = []
        for credit in credits:
            ledger_entries.append({
                'id': credit.id,
                'type': 'credit',
                'amount': credit.amount,
                'date': credit.date,
                'description': credit.description,
                'payment_method': None,
                'status': credit.status,
                'created_at': credit.created_at
            })
        
        for payment in payments:
            ledger_entries.append({
                'id': payment.id,
                'type': 'payment',
                'amount': payment.amount,
                'date': payment.date,
                'description': None,
                'payment_method': payment.payment_method,
                'status': payment.status,
                'created_at': payment.created_at
            })
        
        # Sort by date (newest first)
        ledger_entries.sort(key=lambda x: (x['date'], x['created_at']), reverse=True)
        
        serializer = LedgerEntrySerializer(ledger_entries, many=True)
        
        return Response({
            'customer': {
                'id': customer.id,
                'name': customer.name,
                'phone_number': customer.phone_number
            },
            'ledger': serializer.data,
            'balance': {
                'total_credits': total_credits,
                'total_payments': total_payments,
                'outstanding_balance': balance
            }
        }, status=status.HTTP_200_OK)


class ShopLedgerAPIView(APIView):
    """
    Endpoint for shop ledger with all customers (shop owner view)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Get shop ledger with all customers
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
                'message': 'Shop not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        customers = Customer.objects.filter(shop=shop)
        customer_ledgers = []
        
        for customer in customers:
            credits = CreditEntry.objects.filter(
                customer=customer,
                status='confirmed'
            )
            payments = PaymentEntry.objects.filter(
                customer=customer,
                status='confirmed'
            )
            
            total_credits = credits.aggregate(Sum('amount'))['amount__sum'] or 0
            total_payments = payments.aggregate(Sum('amount'))['amount__sum'] or 0
            balance = total_credits - total_payments
            
            customer_ledgers.append({
                'customer': {
                    'id': customer.id,
                    'name': customer.name,
                    'phone_number': customer.phone_number
                },
                'total_credits': total_credits,
                'total_payments': total_payments,
                'outstanding_balance': balance
            })
        
        # Calculate total outstanding balance
        total_outstanding = sum(ledger['outstanding_balance'] for ledger in customer_ledgers)
        
        return Response({
            'shop': {
                'id': shop.id,
                'name': shop.name
            },
            'customers': customer_ledgers,
            'total_outstanding_balance': total_outstanding
        }, status=status.HTTP_200_OK)


class MyLedgerAPIView(APIView):
    """
    Endpoint for customer's own ledger (customer view)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Get customer's own ledger
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
        """
        # Get all shops where user is a customer
        customers = Customer.objects.filter(user=request.user)
        
        shop_ledgers = []
        for customer in customers:
            shop = customer.shop
            
            credits = CreditEntry.objects.filter(
                customer=customer,
                status='confirmed'
            ).order_by('-date', '-created_at')
            
            payments = PaymentEntry.objects.filter(
                customer=customer,
                status='confirmed'
            ).order_by('-date', '-created_at')
            
            total_credits = credits.aggregate(Sum('amount'))['amount__sum'] or 0
            total_payments = payments.aggregate(Sum('amount'))['amount__sum'] or 0
            balance = total_credits - total_payments
            
            # Combine entries
            ledger_entries = []
            for credit in credits:
                ledger_entries.append({
                    'id': credit.id,
                    'type': 'credit',
                    'amount': credit.amount,
                    'date': credit.date,
                    'description': credit.description,
                    'payment_method': None,
                    'status': credit.status,
                    'created_at': credit.created_at
                })
            
            for payment in payments:
                ledger_entries.append({
                    'id': payment.id,
                    'type': 'payment',
                    'amount': payment.amount,
                    'date': payment.date,
                    'description': None,
                    'payment_method': payment.payment_method,
                    'status': payment.status,
                    'created_at': payment.created_at
                })
            
            ledger_entries.sort(key=lambda x: (x['date'], x['created_at']), reverse=True)
            serializer = LedgerEntrySerializer(ledger_entries, many=True)
            
            shop_ledgers.append({
                'shop': {
                    'id': shop.id,
                    'name': shop.name,
                    'shop_type': shop.shop_type
                },
                'ledger': serializer.data,
                'balance': {
                    'total_credits': total_credits,
                    'total_payments': total_payments,
                    'current_due': balance
                }
            })
        
        return Response({
            'shops': shop_ledgers
        }, status=status.HTTP_200_OK)


class PendingEntriesAPIView(APIView):
    """
    Endpoint for pending entries for confirmation (customer view)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Get pending entries for confirmation
        Args:
            request (HttpRequest):
        Returns:
            Response: JSONResponse
                - 200 OK:
        """
        customers = Customer.objects.filter(user=request.user)
        
        pending_credits = CreditEntry.objects.filter(
            customer__in=customers,
            status='pending'
        ).order_by('-created_at')
        
        pending_payments = PaymentEntry.objects.filter(
            customer__in=customers,
            status='pending'
        ).order_by('-created_at')
        
        credit_serializer = CreditEntrySerializer(pending_credits, many=True)
        payment_serializer = PaymentEntrySerializer(pending_payments, many=True)
        
        return Response({
            'pending_credits': credit_serializer.data,
            'pending_payments': payment_serializer.data
        }, status=status.HTTP_200_OK)
