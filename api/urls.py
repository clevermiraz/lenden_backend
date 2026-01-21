from django.urls import include, path

# API URL routing
# Following REST best practices with clear resource naming:
# - /api/auth/ - Authentication and user profile endpoints
# - /api/shops/ - Shop management endpoints
# - /api/customers/ - Customer management endpoints
# - /api/transactions/ - Transaction (credit/payment) endpoints
# - /api/subscriptions/ - Subscription management endpoints
#
# Backward compatibility:
# - /api/accounts/ - Legacy alias for auth endpoints (still supported)

urlpatterns = [
    # Primary API endpoints (matching frontend expectations)
    path('auth/', include('api.auth.urls')),
    path('shops/', include('api.shops.urls')),
    path('customers/', include('api.customers.urls')),
    path('transactions/', include('api.transactions.urls')),
    path('subscriptions/', include('api.subscriptions.urls')),
    
    # Legacy alias for backward compatibility
    path('accounts/', include('api.accounts.urls')),
]
