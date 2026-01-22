from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from django.contrib.auth.models import User
from accounts.models import Customer, BaseModel
from shops.models import Shop


class BaseTransaction(BaseModel):
    """Base model for transactions"""
    STATUS_CHOICES = (
        ('pending', 'Pending Confirmation'),
        ('confirmed', 'Confirmed'),
        ('rejected', 'Rejected'),
    )
    
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name='%(class)s_transactions')
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='%(class)s_transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    class Meta:
        abstract = True
        ordering = ['-date', '-created_at']


class CreditEntry(BaseTransaction):
    """Credit (Baki) Entry"""
    description = models.TextField(help_text="Item description")
    rejected_reason = models.TextField(blank=True, null=True)
    confirmed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='confirmed_credits')
    confirmed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = 'Credit Entry'
        verbose_name_plural = 'Credit Entries'
        ordering = ['-date', '-created_at']
    
    def __str__(self):
        return f"Credit: {self.customer.name or self.customer.phone_number} - {self.amount} BDT"


class PaymentEntry(BaseTransaction):
    """Payment Entry"""
    PAYMENT_METHODS = (
        ('cash', 'Cash'),
        ('bkash', 'bKash'),
        ('nagad', 'Nagad'),
    )
    
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cash')
    rejected_reason = models.TextField(blank=True, null=True)
    confirmed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='confirmed_payments')
    confirmed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = 'Payment Entry'
        verbose_name_plural = 'Payment Entries'
        ordering = ['-date', '-created_at']
    
    def __str__(self):
        return f"Payment: {self.customer.name or self.customer.phone_number} - {self.amount} BDT"
