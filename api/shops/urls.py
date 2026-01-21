from django.urls import path

from .views import ShopAPIView

urlpatterns = [
    # Shop endpoints (matching frontend expectations)
    path('', ShopAPIView.as_view(), name='shop'),
    path('create/', ShopAPIView.as_view(), name='shop_create'),  # Frontend expects this
    path('update/', ShopAPIView.as_view(), name='shop_update'),  # Frontend expects this
]
