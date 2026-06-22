from .models import Cart
from django.conf import settings
def cart_count(request):
    """Add cart count to all templates"""
    if request.user.is_authenticated:
        try:
            cart = Cart.objects.get(user=request.user)
            cart_count = cart.get_total_items()
        except Cart.DoesNotExist:
            cart_count = 0
    else:
        cart_count = 0 
    
    return {'cart_count': cart_count}


def google_maps_key(request):
    # This function makes the key available to all templates
    return {'google_maps_api_key': settings.GOOGLE_MAPS_API_KEY}