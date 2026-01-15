from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.contrib import messages
from .models import ServiceProviderAgreement


@receiver(user_logged_in)
def check_agreements_on_login(sender, user, request, **kwargs):
    """
    Signal to check agreements when user logs in
    Sets a session flag if agreements are pending
    """
    agreement, created = ServiceProviderAgreement.objects.get_or_create(user=user)
    
    if not agreement.all_agreements_signed:
        request.session['show_agreement_modal'] = True
        request.session['pending_agreements'] = agreement.pending_agreements
        messages.info(
            request, 
            f"Please review and accept our agreements to continue using the service."
        )