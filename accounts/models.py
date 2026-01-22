from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from datetime import timedelta
from lenden.settings import FREE_TRIAL_DAYS


class BaseModel(models.Model):
    """Base model with common fields"""
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class ShopOwner(BaseModel):
    """Shop Owner Profile - OneToOne with User (like Teacher in amal-backend)"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='shop_owner')
    phone_number = models.CharField(max_length=20, unique=True, null=True, blank=True,
                                    help_text="Phone number in E.164 format without '+', e.g. 01641055311")
    
    class Meta:
        verbose_name = 'Shop Owner'
        verbose_name_plural = 'Shop Owners'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Shop Owner - {self.user.username}"


class CustomerUser(BaseModel):
    """Customer User Profile - OneToOne with User"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_user')
    phone_number = models.CharField(max_length=20, unique=True, null=True, blank=True,
                                    help_text="Phone number in E.164 format without '+', e.g. 01641055311")
    
    class Meta:
        verbose_name = 'Customer User'
        verbose_name_plural = 'Customer Users'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Customer - {self.user.username}"


class Customer(BaseModel):
    """Customer model - shop's customer record (not individual, belongs to shop)"""
    shop = models.ForeignKey('shops.Shop', on_delete=models.CASCADE, related_name='customers')
    phone_number = models.CharField(max_length=20)
    name = models.CharField(max_length=200, blank=True, null=True)
    customer_user = models.ForeignKey('CustomerUser', on_delete=models.SET_NULL, null=True, blank=True, 
                                     related_name='customer_records',
                                     help_text="Optional link to CustomerUser if customer has registered")
    
    class Meta:
        unique_together = ['shop', 'phone_number']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name or self.phone_number} - {self.shop.name}"
    
    @property
    def user(self):
        """Get User from CustomerUser for backward compatibility"""
        return self.customer_user.user if self.customer_user else None


class Subscription(models.Model):
    """Subscription model for shops"""
    STATUS_CHOICES = (
        ('trial', 'Free Trial'),
        ('active', 'Active'),
        ('expired', 'Expired'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='subscription')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='trial')
    trial_start_date = models.DateTimeField(auto_now_add=True)
    trial_end_date = models.DateTimeField()
    subscription_start_date = models.DateTimeField(null=True, blank=True)
    subscription_end_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Subscription'
        verbose_name_plural = 'Subscriptions'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.status}"
    
    def save(self, *args, **kwargs):
        if not self.trial_end_date:
            self.trial_end_date = timezone.now() + timedelta(days=FREE_TRIAL_DAYS)
        super().save(*args, **kwargs)
    
    @property
    def is_active(self):
        """Check if subscription is currently active"""
        now = timezone.now()
        if self.status == 'trial':
            return now <= self.trial_end_date
        elif self.status == 'active':
            return self.subscription_end_date and now <= self.subscription_end_date
        return False
    
    @property
    def days_remaining(self):
        """Get days remaining in trial or subscription"""
        now = timezone.now()
        if self.status == 'trial':
            if now > self.trial_end_date:
                return 0
            return (self.trial_end_date - now).days
        elif self.status == 'active' and self.subscription_end_date:
            if now > self.subscription_end_date:
                return 0
            return (self.subscription_end_date - now).days
        return 0


class Notification(models.Model):
    """In-app notifications"""
    NOTIFICATION_TYPES = (
        ('credit_entry', 'Credit Entry'),
        ('payment_entry', 'Payment Entry'),
        ('credit_confirmed', 'Credit Confirmed'),
        ('credit_rejected', 'Credit Rejected'),
        ('payment_confirmed', 'Payment Confirmed'),
        ('payment_rejected', 'Payment Rejected'),
        ('general', 'General'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES, default='general')
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"
