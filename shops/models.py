from django.db import models
from django.contrib.auth.models import User
from accounts.models import BaseModel


class Shop(BaseModel):
    """Shop model - one shop per Dokandar (MVP limitation)"""
    
    owner = models.OneToOneField(User, on_delete=models.CASCADE, related_name='shop')
    name = models.CharField(max_length=200)
    phone_number = models.CharField(max_length=20, blank=True, null=True, help_text="Shop contact phone number")
    address = models.TextField(blank=True, null=True, help_text="Shop address")
    
    class Meta:
        verbose_name = 'Shop'
        verbose_name_plural = 'Shops'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.owner.username}"
