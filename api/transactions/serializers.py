from rest_framework import serializers
from transactions.models import CreditEntry, PaymentEntry
from api.customers.serializers import CustomerSerializer


class CreditEntrySerializer(serializers.ModelSerializer):
    """Credit entry serializer"""
    customer = CustomerSerializer(read_only=True)
    customerId = serializers.IntegerField(source='customer_id', write_only=True, required=False)
    customer_id = serializers.IntegerField(write_only=True, required=False)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    confirmedAt = serializers.DateTimeField(source='confirmed_at', read_only=True)
    
    class Meta:
        model = CreditEntry
        fields = [
            'id', 'customer', 'customerId', 'customer_id', 'amount', 'date', 'description',
            'status', 'rejected_reason', 'confirmed_by', 'confirmedAt', 'confirmed_at',
            'createdAt', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'customer', 'status', 'rejected_reason', 'confirmed_by',
            'confirmed_at', 'confirmedAt', 'created_at', 'createdAt', 'updated_at'
        ]


class CreditEntryCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating credit entry - mainly for response representation"""
    customerId = serializers.IntegerField(source='customer_id', read_only=True)
    
    class Meta:
        model = CreditEntry
        fields = ['id', 'customer', 'customerId', 'amount', 'date', 'description', 'status', 'created_at']
        read_only_fields = ['id', 'status', 'created_at']


class CreditEntryConfirmSerializer(serializers.Serializer):
    """Serializer for confirming/rejecting credit entry"""
    action = serializers.ChoiceField(choices=['confirm', 'reject'])
    rejected_reason = serializers.CharField(required=False, allow_blank=True)


class PaymentEntrySerializer(serializers.ModelSerializer):
    """Payment entry serializer"""
    customer = CustomerSerializer(read_only=True)
    customerId = serializers.IntegerField(source='customer_id', write_only=True, required=False)
    customer_id = serializers.IntegerField(write_only=True, required=False)
    method = serializers.CharField(source='payment_method')
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    confirmedAt = serializers.DateTimeField(source='confirmed_at', read_only=True)
    
    class Meta:
        model = PaymentEntry
        fields = [
            'id', 'customer', 'customerId', 'customer_id', 'amount', 'date', 'method', 'payment_method',
            'status', 'rejected_reason', 'confirmed_by', 'confirmedAt', 'confirmed_at',
            'createdAt', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'customer', 'status', 'rejected_reason', 'confirmed_by',
            'confirmed_at', 'confirmedAt', 'created_at', 'createdAt', 'updated_at'
        ]


class PaymentEntryCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating payment entry - mainly for response representation"""
    customerId = serializers.IntegerField(source='customer_id', read_only=True)
    method = serializers.CharField(source='payment_method', read_only=True)
    
    class Meta:
        model = PaymentEntry
        fields = ['id', 'customer', 'customerId', 'amount', 'date', 'payment_method', 'method', 'status', 'created_at']
        read_only_fields = ['id', 'status', 'created_at']


class PaymentEntryConfirmSerializer(serializers.Serializer):
    """Serializer for confirming/rejecting payment entry"""
    action = serializers.ChoiceField(choices=['confirm', 'reject'])
    rejected_reason = serializers.CharField(required=False, allow_blank=True)


class LedgerEntrySerializer(serializers.Serializer):
    """Serializer for ledger entries"""
    id = serializers.IntegerField()
    type = serializers.CharField()  # 'credit' or 'payment'
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    date = serializers.DateField()
    description = serializers.CharField(allow_null=True)
    payment_method = serializers.CharField(allow_null=True)
    status = serializers.CharField()
    created_at = serializers.DateTimeField()
