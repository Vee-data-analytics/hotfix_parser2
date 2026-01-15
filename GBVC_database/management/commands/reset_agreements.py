from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from GBVC_database.models import ServiceProviderAgreement

class Command(BaseCommand):
    help = 'Reset user agreements for testing'
    
    def add_arguments(self, parser):
        parser.add_argument('username', type=str, help='Username to reset')
    
    def handle(self, *args, **options):
        username = options['username']
        try:
            user = User.objects.get(username=username)
            agreement, created = ServiceProviderAgreement.objects.get_or_create(user=user)
            
            agreement.user_agreement = False
            agreement.privacy_policy = False
            agreement.terms_of_service = False
            agreement.user_agreement_date = None
            agreement.privacy_policy_date = None
            agreement.terms_of_service_date = None
            agreement.save()
            
            self.stdout.write(
                self.style.SUCCESS(f'Reset agreements for user: {username}')
            )
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'User not found: {username}')
            )