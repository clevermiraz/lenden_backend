from rest_framework import serializers
from shops.models import Shop
from api.accounts.serializers import UserSerializer


class ShopSerializer(serializers.ModelSerializer):
    """Shop serializer"""
    owner = UserSerializer(read_only=True)
    shopName = serializers.CharField(source='name', read_only=True)
    
    class Meta:
        model = Shop
        fields = ['id', 'name', 'shopName', 'shop_type', 'language', 'owner', 'created_at', 'updated_at']
        read_only_fields = ['id', 'owner', 'created_at', 'updated_at']


class ShopCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating shop"""
    class Meta:
        model = Shop
        fields = ['name', 'shop_type', 'language']
    
    def validate(self, attrs):
        # Ensure language defaults to Bangla
        if 'language' not in attrs:
            attrs['language'] = 'bn'
        return attrs
