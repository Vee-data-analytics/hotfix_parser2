from django.core.management.base import BaseCommand
import pandas as pd
import numpy as np
from cfe_registration_data.models import Participant, Session
from cfe_ppe_data.models import PPEParticipant

class Command(BaseCommand):
    help = 'Import and standardize PPE data from Excel file'
    
    def add_arguments(self, parser):
        parser.add_argument('file_path', type=str, help='Path to Excel file')
    
    def handle(self, *args, **options):
        file_path = options['file_path']
        self.stdout.write(f"Processing PPE file: {file_path}")
        
        # Read data
        df = pd.read_excel(file_path)
        
        # Validation and pre-processing
        processed_count = 0
        skipped_count = 0
        
        for _, row in df.iterrows():
            try:
                # Find participant by learner number or name
                learner_no = str(row.get('NO S', '')).strip()
                name = str(row.get('First Name', '')).strip()
                surname = str(row.get('Surname', '')).strip()
                
                participant = None
                
                # First try to find by learner number
                if learner_no:
                    try:
                        participant = Participant.objects.get(learner_no=learner_no)
                    except Participant.DoesNotExist:
                        self.stdout.write(self.style.WARNING(f"No participant found with learner number: {learner_no}"))
                
                # If not found by learner number, try by name and surname
                if not participant and name and surname:
                    try:
                        participant = Participant.objects.get(
                            name=name, 
                            surname=surname
                        )
                    except Participant.MultipleObjectsReturned:
                        self.stdout.write(self.style.WARNING(f"Multiple participants found for {name} {surname}"))
                        continue
                    except Participant.DoesNotExist:
                        self.stdout.write(self.style.WARNING(f"No participant found for {name} {surname}"))
                        continue
                
                # Skip if no participant found
                if not participant:
                    skipped_count += 1
                    continue
                
                # Create or update PPE Participant
                ppe_participant, created = PPEParticipant.objects.update_or_create(
                    participant=participant,
                    defaults={
                        # Timestamps
                        'start_time': pd.to_datetime(row.get('Start time')) if pd.notna(row.get('Start time')) else None,
                        'completion_time': pd.to_datetime(row.get('Completion time')) if pd.notna(row.get('Completion time')) else None,
                        
                        # Contact details
                        'email': str(row.get('Email', '')).strip() or None,
                        'email2': str(row.get('Email2', '')).strip() or None,
                        
                        # Demographic details
                        'monthly_income': str(row.get('Monthly income', '')).strip() or None,
                        'south_african_citizen': self._parse_boolean(row.get('South African citizen')),
                        
                        # Pre-training financial status
                        'pre_budgeting': self._parse_boolean(row.get('Pre-Do you budget?')),
                        'pre_saving_goal': self._parse_boolean(row.get('Pre-Are you currently saving each month for a goal?')),
                        'pre_need_understanding': str(row.get('Pre-A need is?', '')).strip() or None,
                        'pre_snowball_understanding': str(row.get('Pre-The snowball method is a way to:', '')).strip() or None,
                        'pre_budget_rule_understanding': str(row.get('Pre-The 50/30/20 Rule represents:', '')).strip() or None,
                        
                        # Post-training intentions
                        'post_budgeting_intention': self._parse_boolean(row.get('Now that you have attended the training, will you begin Budgeting?')),
                        'post_saving_intention': self._parse_boolean(row.get('Now that you have attended the training will you begin saving each month for a goal?')),
                        'saving_purpose': str(row.get('What will you be saving for?', '')).strip() or None,
                        
                        # Training evaluation
                        'informative_rating': self._parse_rating(row.get('Did you find it informative?')),
                        'new_skills_rating': self._parse_rating(row.get('Did you learn new skills?')),
                        'activities_enjoyment_rating': self._parse_rating(row.get('Did you enjoy the activities?')),
                        'daily_life_importance_rating': self._parse_rating(row.get('Did you learn anything that will be important in your daily life?')),
                        'recommendation_likelihood': self._parse_rating(row.get('How likely are you to recommend this training to your family and friends?')),
                        
                        # Trainer evaluation
                        'trainer_explanation_rating': self._parse_rating(row.get('Did they explain things well?')),
                        'trainer_interest_rating': self._parse_rating(row.get('Did they make the course interesting?')),
                        'trainer_knowledge_rating': self._parse_rating(row.get('Did they know a lot about finance?')),
                        'trainer_time_management_rating': self._parse_rating(row.get('Did they keep to time?')),
                        'language_understanding_rating': self._parse_rating(row.get('Did you understand the language they used?')),
                        
                        # Advisor contact preferences
                        'advisor_contact_number': str(row.get('Please can a CORONATION Advisor Call me on this Number:', '')).strip() or None,
                        'preferred_contact_time': str(row.get('The best time of day to contact me would be:', '')).strip() or None,
                        
                        # Additional details
                        'additional_comments': str(row.get('Do you have any other comments you would like to share?', '')).strip() or None,
                        'advisor_consult_topics': self._parse_topics(row.get('Tick any topics that you would like to speak to a CORONATION Advisor about:', ''))
                    }
                )
                
                processed_count += 1
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error processing row: {e}"))
                skipped_count += 1
        
        # Report results
        self.stdout.write(self.style.SUCCESS(f"Processed {processed_count} PPE records"))
        self.stdout.write(self.style.WARNING(f"Skipped {skipped_count} records"))
    
    def _parse_boolean(self, value):
        """
        Parse boolean values from various input formats
        """
        if pd.isna(value):
            return None
        
        value = str(value).lower().strip()
        if value in ['yes', 'true', '1']:
            return True
        elif value in ['no', 'false', '0']:
            return False
        return None
    
    def _parse_rating(self, value):
        """
        Parse rating values, ensuring they are between 1-5
        """
        if pd.isna(value):
            return None
        
        try:
            rating = int(float(value))
            return max(1, min(rating, 5))
        except (ValueError, TypeError):
            return None
    
    def _parse_topics(self, value):
        """
        Parse multi-select topics into a list
        """
        if pd.isna(value):
            return []
        
        # Split by comma and strip whitespace
        topics = [topic.strip() for topic in str(value).split(',') if topic.strip()]
        return topics