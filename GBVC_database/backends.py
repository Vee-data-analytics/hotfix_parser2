"""
Custom authentication backend to allow login with email OR name
"""
from django.contrib.auth.backends import ModelBackend
from GBVC_database.models import Business


class EmailOrNameBackend(ModelBackend):
    """
    Authenticate using email OR name with password
    """
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None:
            return None
        
        # Try to find user by email first
        if '@' in username:
            # Looks like an email
            try:
                user = Business.objects.get(email=username)
            except Business.DoesNotExist:
                # Email not found, try as name
                try:
                    user = Business.objects.get(name=username)
                except Business.DoesNotExist:
                    return None
        else:
            # Doesn't look like email, try as name first
            try:
                user = Business.objects.get(name=username)
            except Business.DoesNotExist:
                # Name not found, try as email anyway
                try:
                    user = Business.objects.get(email=username)
                except Business.DoesNotExist:
                    return None
        
        # Check password
        if user.check_password(password):
            return user
        
        return None
    
    def get_user(self, user_id):
        try:
            return Business.objects.get(pk=user_id)
        except Business.DoesNotExist:
            return None