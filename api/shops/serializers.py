from rest_framework import serializers
from shops.models import Shop
from api.accounts.serializers import UserSerializer


class ShopSerializer(serializers.ModelSerializer):
    """Shop serializer"""
    owner = UserSerializer(read_only=True)
    shopName = serializers.CharField(source='name', read_only=True)
    phone_number = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    
    class Meta:
        model = Shop
        fields = ['id', 'name', 'shopName', 'phone_number', 'address', 'owner', 'created_at', 'updated_at']
        read_only_fields = ['id', 'owner', 'created_at', 'updated_at']


class ShopCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating shop - mainly for response representation"""
    shopName = serializers.CharField(source='name', read_only=True)
    
    class Meta:
        model = Shop
        fields = ['id', 'name', 'shopName', 'shop_type', 'language', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']
