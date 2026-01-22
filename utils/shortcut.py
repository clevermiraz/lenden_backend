from django.http import Http404
from rest_framework.response import Response
from rest_framework import status


def handle_404(klass, **kwargs):
    """
    Generic function to handle 404 errors with consistent message format
    """
    try:
        obj = klass.objects.get(**kwargs)
        return obj
    except klass.DoesNotExist:
        raise Http404({'message': f'No {klass.__name__} matches the given query.'})


def get_user_shop(user):
    """
    Get shop for a user, raising 404 if not found
    """
    from shops.models import Shop
    try:
        return Shop.objects.get(owner=user)
    except Shop.DoesNotExist:
        raise Http404({'message': 'Shop not found. Please create a shop first.'})
