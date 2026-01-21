from django.urls import path

from .views import (
    CreditEntryAPIView,
    CreditEntryConfirmAPIView,
    CustomerLedgerAPIView,
    MyLedgerAPIView,
    PaymentEntryAPIView,
    PaymentEntryConfirmAPIView,
    PendingEntriesAPIView,
    ShopLedgerAPIView,
)

urlpatterns = [
    # Credit entries
    path('credits/', CreditEntryAPIView.as_view(), name='list_credit_entries'),  # GET: list, POST: create
    path('credits/create/', CreditEntryAPIView.as_view(), name='create_credit_entry'),  # Alias for POST
    path('credits/<int:credit_id>/confirm/', CreditEntryConfirmAPIView.as_view(), name='confirm_credit_entry'),
    
    # Payment entries
    path('payments/', PaymentEntryAPIView.as_view(), name='list_payment_entries'),  # GET: list, POST: create
    path('payments/create/', PaymentEntryAPIView.as_view(), name='create_payment_entry'),  # Alias for POST
    path('payments/<int:payment_id>/confirm/', PaymentEntryConfirmAPIView.as_view(), name='confirm_payment_entry'),
    
    # Ledger views
    path('ledger/customer/<int:customer_id>/', CustomerLedgerAPIView.as_view(), name='customer_ledger'),
    path('ledger/shop/', ShopLedgerAPIView.as_view(), name='shop_ledger'),
    path('ledger/my/', MyLedgerAPIView.as_view(), name='my_ledger'),
    path('ledger/pending/', PendingEntriesAPIView.as_view(), name='pending_entries'),
]
