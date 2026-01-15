"""
Django management command to sync Nedbank businesses from CSV
Checks existing accounts and creates missing ones

Place this in: GBVC_database/management/commands/sync_nedbank_businesses.py

Usage: 
    python manage.py sync_nedbank_businesses --dry-run
    python manage.py sync_nedbank_businesses
"""

import pandas as pd
from django.core.management.base import BaseCommand
from django.db import transaction
from GBVC_database.models import Business


class Command(BaseCommand):
    help = 'Sync Nedbank businesses from CSV - create missing accounts'

    def add_arguments(self, parser):
        parser.add_argument(
            '--csv-file',
            type=str,
            default='Nedbank.csv',
            help='Path to the Nedbank CSV file'
        )
        parser.add_argument(
            '--survey-file',
            type=str,
            default='NEDBANK DATA(Responses).xlsx',
            help='Path to survey file for emails'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview what would be created'
        )
        parser.add_argument(
            '--default-password',
            type=str,
            default='GreenBusiness2024!',
            help='Default password for new accounts'
        )

    def handle(self, *args, **options):
        csv_file = options['csv_file']
        survey_file = options['survey_file']
        dry_run = options['dry_run']
        default_password = options['default_password']
        
        self.stdout.write(self.style.SUCCESS('='*80))
        self.stdout.write(self.style.SUCCESS('NEDBANK BUSINESS ACCOUNT SYNC'))
        self.stdout.write(self.style.SUCCESS('='*80))
        
        if dry_run:
            self.stdout.write(self.style.WARNING('\n🔍 DRY RUN MODE\n'))
        
        try:
            # Load survey data for emails
            survey_emails = {}
            try:
                self.stdout.write('\n📥 Loading survey data for emails...')
                survey_df = pd.read_excel(survey_file)
                
                for _, row in survey_df.iterrows():
                    business_name = row.iloc[2]
                    email = row.iloc[1]
                    if pd.notna(business_name) and pd.notna(email):
                        # Clean up business name (handle extra spaces)
                        business_name = ' '.join(str(business_name).split())
                        survey_emails[business_name] = str(email).strip()
                
                self.stdout.write(f'   ✓ Loaded {len(survey_emails)} survey emails')
            except Exception as e:
                self.stdout.write(f'   ⚠ Could not load survey: {e}')
            
            # Load Nedbank CSV
            self.stdout.write('\n📄 Reading Nedbank.csv...')
            df = pd.read_csv(csv_file)
            
            # Get unique producers
            unique_producers = df['Producer'].dropna().unique()
            self.stdout.write(f'   ✓ Found {len(unique_producers)} unique producers in CSV')
            
            # Check which ones exist
            self.stdout.write('\n🔍 Checking existing accounts...')
            existing_names = set(Business.objects.filter(
                name__in=unique_producers
            ).values_list('name', flat=True))
            
            self.stdout.write(f'   ✓ {len(existing_names)} already exist in database')
            
            # Find missing businesses
            missing_businesses = [p for p in unique_producers if p not in existing_names]
            
            if not missing_businesses:
                self.stdout.write(self.style.SUCCESS('\n✅ All Nedbank businesses already exist!'))
                return
            
            self.stdout.write(f'\n📋 Found {len(missing_businesses)} missing businesses:\n')
            
            businesses_to_create = []
            for business_name in sorted(missing_businesses):
                # Clean up name (handle double spaces like "Rebenya Lebenya  Green")
                clean_name = ' '.join(business_name.split())
                
                # Try to find email
                email = survey_emails.get(clean_name) or survey_emails.get(business_name)
                
                if not email or '@' not in str(email):
                    email = f"{clean_name.replace(' ', '').lower()}@gbvc.placeholder"
                    has_real_email = False
                    status = '○'
                else:
                    has_real_email = True
                    status = '✓'
                
                businesses_to_create.append({
                    'name': business_name,  # Keep original name from CSV
                    'email': email,
                    'has_real_email': has_real_email
                })
                
                self.stdout.write(f'   {status} {business_name[:45]:45s} | {email[:40]:40s}')
            
            if dry_run:
                self.stdout.write(self.style.WARNING('\n🔍 DRY RUN - No accounts created'))
                self.stdout.write(f'\nWould create {len(businesses_to_create)} accounts')
                return
            
            # Create missing accounts
            self.stdout.write(f'\n\n💾 Creating {len(businesses_to_create)} missing accounts...')
            
            created_count = 0
            error_count = 0
            
            for account_data in businesses_to_create:
                try:
                    # Create in individual transaction to avoid locks
                    with transaction.atomic():
                        business = Business.objects.create_user(
                            email=account_data['email'],
                            name=account_data['name'],
                            province='EC',  # Nedbank is Eastern Cape
                            password=default_password,
                        )
                        
                        # Set Nedbank cohort
                        business.cohort_name = 'nedbank_green_ventures'
                        business.category = 'other'  # Default, can update later
                        business.save()
                    
                    created_count += 1
                    status = '✓' if account_data['has_real_email'] else '○'
                    self.stdout.write(f'   {status} Created: {account_data["name"]}')
                    
                except Exception as e:
                    error_count += 1
                    self.stdout.write(
                        self.style.ERROR(f'   ✗ Error: {account_data["name"]}: {str(e)}')
                    )
            
            # Summary
            self.stdout.write(self.style.SUCCESS('\n' + '='*80))
            self.stdout.write(self.style.SUCCESS('✅ SYNC COMPLETE'))
            self.stdout.write(self.style.SUCCESS('='*80))
            self.stdout.write(f'\n   • Created: {created_count}')
            self.stdout.write(f'   • Errors: {error_count}')
            self.stdout.write(f'   • Already existed: {len(existing_names)}')
            self.stdout.write(f'   • Total Nedbank businesses: {len(unique_producers)}')
            
            self.stdout.write(f'\n   🔑 Default password: {default_password}')
            self.stdout.write(f'   🏢 Cohort: Nedbank Green Ventures')
            self.stdout.write(f'   📍 Province: Eastern Cape\n')
            
            # Verify
            total_nedbank = Business.objects.filter(cohort_name='nedbank_green_ventures').count()
            self.stdout.write(f'   ✅ Total Nedbank accounts in database: {total_nedbank}\n')
            
        except FileNotFoundError as e:
            self.stdout.write(self.style.ERROR(f'\n❌ FILE NOT FOUND: {e}'))
            self.stdout.write(f'\nMake sure {csv_file} exists in project root')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'\n❌ ERROR: {str(e)}'))
            import traceback
            traceback.print_exc()