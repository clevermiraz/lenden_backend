from django.urls import path

from .views import (
    CustomerListCreateAPIView,
    CustomerDetailUpdateAPIView,
)

urlpatterns = [
    # Customer endpoints (matching frontend expectations)
    path('', CustomerListCreateAPIView.as_view(), name='customer_list_create'),
    path('create/', CustomerListCreateAPIView.as_view(), name='customer_create'),  # Frontend expects this
    path('<int:customer_id>/', CustomerDetailUpdateAPIView.as_view(), name='customer_detail'),
    path('<int:customer_id>/update/', CustomerDetailUpdateAPIView.as_view(), name='customer_update'),  # Frontend expects this
]
