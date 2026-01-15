"""
Management command to reset passwords for Business user accounts.
"""

import csv
from pathlib import Path
from django.core.management.base import BaseCommand
from django.utils import timezone
from GBVC_database.models import Business


class Command(BaseCommand):
    help = 'Reset passwords for Business user accounts'

    def add_arguments(self, parser):
        parser.add_argument(
            '--all',
            action='store_true',
            help='Reset passwords for ALL businesses (default: only those without passwords)',
        )
        parser.add_argument(
            '--password',
            type=str,
            default='Avovision2025!',
            help='Generic password to set (default: Avovision2025!)',
        )
        parser.add_argument(
            '--export',
            type=str,
            help='Export credentials to CSV file (e.g., credentials.csv)',
        )
        parser.add_argument(
            '--cohort',
            type=str,
            choices=['matatiele_incubation', 'limpopo', 'north_west', 'mpumalanga', 'nedbank_green_ventures'],
            help='Only reset passwords for specific cohort',
        )

    def handle(self, *args, **options):
        reset_all = options['all']
        password = options['password']
        export_path = options['export']
        cohort_filter = options['cohort']
        
        self.stdout.write(self.style.WARNING(
            '\n' + '='*70 + '\n'
            'PASSWORD RESET UTILITY\n'
            '='*70
        ))
        
        # Build query
        if cohort_filter:
            businesses = Business.objects.filter(cohort_name=cohort_filter)
            self.stdout.write(f"Filtering by cohort: {cohort_filter}")
        else:
            businesses = Business.objects.all()
        
        # Filter by password status if not resetting all
        if not reset_all:
            businesses_without_password = []
            for business in businesses:
                if not business.has_usable_password():
                    businesses_without_password.append(business)
            businesses = businesses_without_password
            self.stdout.write(
                self.style.NOTICE(
                    f"\nFound {len(businesses)} businesses WITHOUT passwords"
                )
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    f"\nResetting passwords for ALL {businesses.count()} businesses"
                )
            )
        
        if not businesses:
            self.stdout.write(self.style.SUCCESS("\n✓ All businesses already have passwords!"))
            return
        
        # Confirm before proceeding
        self.stdout.write(
            self.style.WARNING(
                f"\nAbout to set password '{password}' for {len(businesses)} businesses"
            )
        )
        
        if not options.get('no_input', False):
            confirm = input("\nProceed? (yes/no): ")
            if confirm.lower() != 'yes':
                self.stdout.write(self.style.ERROR("\n✗ Cancelled"))
                return
        
        # Reset passwords
        credentials = []
        updated_count = 0
        
        self.stdout.write("\n" + "="*70)
        self.stdout.write("RESETTING PASSWORDS...")
        self.stdout.write("="*70 + "\n")
        
        for business in businesses:
            try:
                business.set_password(password)
                business.save()
                
                credentials.append({
                    'name': business.name,
                    'email': business.email,
                    'cohort': business.get_cohort_name_display() if business.cohort_name else 'None',
                    'province': business.get_province_display(),
                    'password': password,
                })
                
                updated_count += 1
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f"✓ {business.name:40} | {business.get_cohort_name_display() or 'No Cohort':25}"
                    )
                )
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"✗ Failed for {business.name}: {str(e)}")
                )
        
        # Export to CSV if requested
        if export_path:
            self._export_credentials(credentials, export_path)
        
        # Summary
        self.stdout.write("\n" + "="*70)
        self.stdout.write(self.style.SUCCESS(
            f"\n✓ Successfully reset {updated_count} passwords"
        ))
        self.stdout.write("="*70 + "\n")
        
        # Important reminders
        self.stdout.write(self.style.WARNING(
            "\n⚠️  IMPORTANT REMINDERS:\n"
            "   1. Distribute credentials securely (not via email)\n"
            "   2. Users should change password on first login\n"
            f"   3. Generic password: {password}\n"
        ))
        
        if export_path:
            self.stdout.write(
                self.style.SUCCESS(
                    f"   4. Credentials exported to: {export_path}\n"
                )
            )

    def _export_credentials(self, credentials, export_path):
        """Export credentials to CSV file."""
        try:
            filepath = Path(export_path)
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['name', 'email', 'cohort', 'province', 'password']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                writer.writeheader()
                writer.writerows(credentials)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f"\n✓ Credentials exported to: {filepath.absolute()}"
                )
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(
                    f"\n✗ Failed to export credentials: {str(e)}"
                )
            )