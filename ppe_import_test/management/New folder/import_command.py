from django.core.management.base import BaseCommand
import csv
import os
from django.conf import settings
from datetime import datetime
from ...models import Participant, TrainingSession, TrainingResponse

class Command(BaseCommand):
    help = 'Import training data from CSV file'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Path to the CSV file')

    def handle(self, *args, **options):
        csv_file_path = options['csv_file']
        
        if not os.path.exists(csv_file_path):
            self.stdout.write(self.style.ERROR(f'File does not exist: {csv_file_path}'))
            return
        
        imported_count = 0
        errors = []
        
        with open(csv_file_path, 'r', encoding='utf-8') as csv_file:
            reader = csv.DictReader(csv_file)
            
            for row_num, row in enumerate(reader, start=2):  # Start from 2 to account for header
                try:
                    # Process participant data
                    participant, p_created = self._process_participant(row)
                    if p_created:
                        self.stdout.write(self.style.SUCCESS(f'Created new participant: {participant}'))
                    
                    # Process session data
                    session, s_created = self._process_session(row)
                    if s_created:
                        self.stdout.write(self.style.SUCCESS(f'Created new session: {session}'))
                    
                    # Process training response data
                    response, r_created = self._process_training_response(row, participant, session)
                    if r_created:
                        self.stdout.write(self.style.SUCCESS(f'Created new training response for {participant} in session {session}'))
                        imported_count += 1
                    else:
                        self.stdout.write(self.style.WARNING(f'Updated existing training response for {participant} in session {session}'))
                        
                except Exception as e:
                    error_msg = f'Error in row {row_num}: {str(e)}'
                    self.stdout.write(self.style.ERROR(error_msg))
                    errors.append(error_msg)
        
        self.stdout.write(self.style.SUCCESS(f'Successfully imported {imported_count} training responses'))
        
        if errors:
            self.stdout.write(self.style.WARNING(f'Encountered {len(errors)} errors during import:'))
            for error in errors:
                self.stdout.write(self.style.ERROR(f'  - {error}'))
    
    def _process_participant(self, row):
        """Process participant data from CSV row"""
        participant_data = {
            'first_name': row.get('First Name', '').strip(),
            'surname': row.get('Surname', '').strip(),
            'email': row.get('Email2', '').strip(),
            'contact_number': row.get('Contact Number', '').strip(),
            'age': int(row.get('Age', 0)) if row.get('Age', '').strip().isdigit() else None,
            'ethnicity': row.get('Ethnicity', '').strip(),
            'gender': self._map_gender(row.get('Gender', '')),
            'province': self._map_province(row.get('Province', '')),
            'monthly_income': self._parse_decimal(row.get('Monthly income', '')),
            'employment_status': self._map_employment_status(row.get('Employment status', '')),
            'south_african_citizen': self._map_yes_no(row.get('South African citizen', '')),
        }
        
        # Handle DOB
        dob_str = row.get('DOB', '').strip()
        if dob_str:
            try:
                # Try multiple date formats
                for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%d-%m-%Y'):
                    try:
                        participant_data['date_of_birth'] = datetime.strptime(dob_str, fmt).date()
                        break
                    except ValueError:
                        continue
            except Exception:
                participant_data['date_of_birth'] = None
        
        # Try to find existing participant or create new one
        if participant_data['first_name'] and participant_data['surname']:
            participant, created = Participant.objects.get_or_create(
                first_name=participant_data['first_name'],
                surname=participant_data['surname'],
                defaults=participant_data
            )
            return participant, created
        else:
            raise ValueError("Missing required participant fields: first_name and surname")
    
    def _process_session(self, row):
        """Process session data from CSV row"""
        session_number = row.get('Session Number', '').strip()
        date_str = row.get('Date', '').strip()
        client_name = row.get('Client Name', '').strip()
        trainer_name = row.get('Trainer Name', '').strip()
        
        if not session_number:
            raise ValueError("Missing required field: Session Number")
        
        session_date = None
        if date_str:
            try:
                # Try multiple date formats
                for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%d-%m-%Y'):
                    try:
                        session_date = datetime.strptime(date_str, fmt).date()
                        break
                    except ValueError:
                        continue
            except Exception:
                pass
        
        session_data = {
            'session_date': session_date,
            'client_name': client_name,
            'trainer_name': trainer_name,
        }
        
        # Try to find existing session or create new one
        session, created = TrainingSession.objects.get_or_create(
            session_number=session_number,
            defaults=session_data
        )
        
        return session, created
    
    def _process_training_response(self, row, participant, session):
        """Process training response data from CSV row"""
        # Parse timestamps
        start_time = self._parse_datetime(row.get('Start time', ''))
        completion_time = self._parse_datetime(row.get('Completion time', ''))
        
        response_data = {
            'start_time': start_time,
            'completion_time': completion_time,
            
            # Specially requested fields
            'pre_saving_for_goal': self._map_yes_no(row.get('Pre-Are you currently saving each month for a goal?', '')),
            'post_need_definition': row.get('Post-A need is?', ''),
            'post_snowball_method': row.get('Post-The snowball method is a way to?', ''),
            'post_50_30_20_rule': row.get('Post-The 50/30/20 Rule represents', ''),
            'post_begin_saving': self._map_yes_no(row.get('Post-Now that you have attended the training will you begin saving each month for a goal?', '')),
            'post_saving_purpose': row.get('Post-What will you be saving for?', ''),
            
            # Course evaluations
            'course_informative': self._map_yes_no(row.get('Course eval-Did you find it informative?', '')),
            'course_new_skills': self._map_yes_no(row.get('Course eval-Did you learn new skills?', '')),
            'course_enjoyed_activities': self._map_yes_no(row.get('Course eval-Did you enjoy the activities?', '')),
            'course_important_for_daily_life': self._map_yes_no(row.get('Course eval-Did you learn anything that will be important in your daily life?', '')),
            
            # Trainer evaluations
            'trainer_recommendation_likelihood': self._parse_rating(row.get('Trainer eval-How likely are you to recommend this training to your family and friends?', '')),
            'trainer_explained_well': self._map_yes_no(row.get('Trainer eval-Did they explain things well?', '')),
            'trainer_made_interesting': self._map_yes_no(row.get('Trainer eval-Did they make the course interesting?', '')),
            'trainer_knowledge': self._map_yes_no(row.get('Trainer eval-Did they know a lot about finance?', '')),
            'trainer_punctuality': self._map_yes_no(row.get('Trainer eval-Did they keep to time?', '')),
            'trainer_language_clarity': self._map_yes_no(row.get('Trainer eval-Did you understand the language they used?', '')),
            
            # Additional fields
            'pre_budgeting': self._map_yes_no(row.get('Pre-Do you budget?', '')),
            'post_begin_budgeting': self._map_yes_no(row.get('Now that you have attended the training, will you begin Budgeting?', '')),
            'pre_need_definition': row.get('Pre-A need is?', ''),
            'pre_snowball_method': row.get('Pre-The snowball method is a way to:', ''),
            'pre_50_30_20_rule': row.get('Pre-The 50/30/20 Rule represents:', ''),
            'additional_comments': row.get('Do you have any other comments you would like to share?', ''),
            'advisor_topics': row.get('Tick any topics that you would like to speak to a CORONATION Advisor about:', ''),
            'advisor_contact_number': row.get('Please can a CORONATION Advisor Call me on this Number:', ''),
            'advisor_contact_time': row.get('The best time of day to contact me would be:', ''),
        }
        
        # Try to find existing response or create new one
        response, created = TrainingResponse.objects.update_or_create(
            participant=participant,
            session=session,
            defaults=response_data
        )
        
        return response, created
    
    def _map_gender(self, value):
        """Map gender values to model choices"""
        value = value.strip().lower()
        gender_mapping = {
            'male': 'M',
            'm': 'M',
            'female': 'F', 
            'f': 'F',
            'other': 'O',
            'prefer not to say': 'P',
        }
        return gender_mapping.get(value, '')
    
    def _map_province(self, value):
        """Map province values to model choices"""
        value = value.strip().lower()
        province_mapping = {
            'gauteng': 'gauteng',
            'western cape': 'western_cape',
            'eastern cape': 'eastern_cape',
            'northern cape': 'northern_cape',
            'kwazulu-natal': 'kwazulu_natal',
            'kwazulu natal': 'kwazulu_natal',
            'free state': 'free_state',
            'north west': 'north_west',
            'mpumalanga': 'mpumalanga',
            'limpopo': 'limpopo',
        }
        return province_mapping.get(value, '')
    
    def _map_employment_status(self, value):
        """Map employment status values to model choices"""
        value = value.strip().lower()
        status_mapping = {
            'employed': 'employed',
            'self-employed': 'self_employed',
            'self employed': 'self_employed',
            'unemployed': 'unemployed',
            'student': 'student',
            'retired': 'retired',
        }
        return status_mapping.get(value, 'other')
    
    def _map_yes_no(self, value):
        """Map yes/no values to model choices"""
        value = value.strip().lower()
        if value in ['yes', 'y', 'true', '1']:
            return 'yes'
        elif value in ['no', 'n', 'false', '0']:
            return 'no'
        elif value in ['maybe', 'm', 'possibly']:
            return 'maybe'
        return ''
    
    def _parse_decimal(self, value):
        """Parse decimal value from string"""
        if not value:
            return None
            
        try:
            # Remove currency symbols and commas
            clean_value = value.strip().replace('$', '').replace('R', '').replace(',', '')
            return float(clean_value) if clean_value else None
        except (ValueError, TypeError):
            return None
    
    def _parse_datetime(self, value):
        """Parse datetime value from string"""
        if not value:
            return None
            
        try:
            # Try multiple datetime formats
            for fmt in ('%Y-%m-%d %H:%M:%S', '%d/%m/%Y %H:%M:%S', '%m/%d/%Y %H:%M:%S'):
                try:
                    return datetime.strptime(value.strip(), fmt)
                except ValueError:
                    continue
            return None
        except Exception:
            return None
    
    def _parse_rating(self, value):
        """Parse rating value (1-5) from string"""
        if not value:
            return None
            
        try:
            rating = int(value.strip())
            return rating if 1 <= rating <= 5 else None
        except (ValueError, TypeError):
            return None
