from django.db import models
from accounts.models import User, BaseModel


class Shop(BaseModel):
    """Shop model - one shop per Dokandar (MVP limitation)"""
    SHOP_TYPES = (
        ('grocery', 'Grocery'),
        ('pharmacy', 'Pharmacy'),
        ('other', 'Other'),
    )
    
    owner = models.OneToOneField(User, on_delete=models.CASCADE, related_name='shop')
    name = models.CharField(max_length=200)
    shop_type = models.CharField(max_length=50, choices=SHOP_TYPES, default='other')
    language = models.CharField(max_length=10, default='bn')  # Default Bangla
    
    class Meta:
        verbose_name = 'Shop'
        verbose_name_plural = 'Shops'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.owner.phone_number}"
