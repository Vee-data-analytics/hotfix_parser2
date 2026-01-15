from import_export import resources, fields
from import_export.results import RowResult
from cfe_registration_data.models import Client
from .models import PPESession, PPEParticipant, PPEEvaluationBugdetingBasics
from django.db import transaction
import pandas as pd
from datetime import datetime


class PPEDataResource(resources.ModelResource):
    """
    Comprehensive resource for importing PPE Excel data
    Handles PPESession, PPEParticipant, and PPEEvaluation in one go
    """
    
    # Define the fields we expect from Excel
    session_number = fields.Field(column_name='Session Number')
    client_name = fields.Field(column_name='Client Name')
    date = fields.Field(column_name='Date')
    trainer_name = fields.Field(column_name='Trainer Name')
    

    
    # Participant fields
    first_name = fields.Field(column_name='First Name')
    surname = fields.Field(column_name='Surname')
    email = fields.Field(column_name='Email2')
    contact_number = fields.Field(column_name='Contact Number ')
    dob = fields.Field(column_name='DOB')
    age = fields.Field(column_name='Age')
    ethnicity = fields.Field(column_name='Ethnicity')
    gender = fields.Field(column_name='Gender')
    province = fields.Field(column_name='Province')
    monthly_income = fields.Field(column_name='Monthly income')
    employment_status = fields.Field(column_name='Employment status')
    sa_citizen = fields.Field(column_name='South African citizen')
    
    # Evaluation fields
    pre_budgeting = fields.Field(column_name='Pre-Do you budget?')
    pre_need_definition = fields.Field(column_name='Pre-A need is?')
    pre_snowball_method = fields.Field(column_name='Pre-The snowball method is a way to:')
    pre_50_30_20_rule = fields.Field(column_name='Pre-The 50/30/20 Rule represents:')
    pre_saving = fields.Field(column_name='Pre-Are you currently saving each month for a goal?')
    
    post_will_budget = fields.Field(column_name='Now that you have attended the training, will you begin Budgeting?')
    post_need_definition = fields.Field(column_name='Post-A need is?')
    post_snowball_method = fields.Field(column_name='Post-The snowball method is a way to?')
    post_50_30_20_rule = fields.Field(column_name='Post-The 50/30/20 Rule represents')
    post_will_save = fields.Field(column_name='Post-Now that you have attended the training will you begin saving each month for a goal?')
    post_saving_goal = fields.Field(column_name='Post-What will you be saving for?')
    
    course_informative = fields.Field(column_name='Course eval-Did you find it informative?')
    course_new_skills = fields.Field(column_name='Course eval-Did you learn new skills?')
    course_enjoyed_activities = fields.Field(column_name='Course eval-Did you enjoy the activities?')
    course_relevant = fields.Field(column_name='Course eval-Did you learn anything that will be important in your daily life?')
    course_recommendation = fields.Field(column_name='Trainer eval-How likely are you to recommend this training to your family and friends?')
    
    trainer_explanation = fields.Field(column_name='Trainer eval-Did they explain things well?')
    trainer_interesting = fields.Field(column_name='Trainer eval-Did they make the course interesting?')
    trainer_knowledge = fields.Field(column_name='Trainer eval-Did they know a lot about finance?')
    trainer_timekeeping = fields.Field(column_name='Trainer eval-Did they keep to time?')
    trainer_language = fields.Field(column_name='Trainer eval-Did you understand the language they used?')
    
    comments = fields.Field(column_name='Do you have any other comments you would like to share?')
    advisor_topics = fields.Field(column_name='Tick any topics that you would like to speak to a CORONATION Advisor about:')
    advisor_contact = fields.Field(column_name='Please can a CORONATION Advisor Call me on this Number:')
    advisor_best_time = fields.Field(column_name='The best time of day to contact me would be:')

    class Meta:
        model = PPEParticipant
        skip_unchanged = True
        report_skipped = True
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.import_stats = {
            'sessions_created': 0,
            'sessions_updated': 0,
            'participants_created': 0,
            'participants_updated': 0,
            'evaluations_created': 0,
            'evaluations_updated': 0,
            'errors': []
        }

    def get_rating_mapping(self):
        """
        Map text responses to numeric ratings
        """
        return {
            'Strongly Disagree': '1',
            'Disagree': '2',
            'Agree': '3',
            'Strongly Agree': '4',
            'strongly disagree': '1',
            'disagree': '2',
            'agree': '3',
            'strongly agree': '4',
            # Add any other variations you might encounter
            '1': '1',
            '2': '2',
            '3': '3',
            '4': '4',
            '5': '5',
        }

    def get_evaluation_field_mapping(self):
        """
        Define the mapping between CSV columns and PPEEvaluation model fields
        Updated to match your actual PPEEvaluation model fields
        """
        return {
            # Pre-training questions
            'Pre-Do you budget?': 'pre_do_budget',
            'Pre-A need is?': 'pre_need_is', 
            'Pre-The snowball method is a way to:': 'pre_snowball_method',
            'Pre-The 50/30/20 Rule represents:': 'pre_rule_5030_20',
            'Pre-Are you currently saving each month for a goal?': 'pre_currently_saving',
            
            # Post-training questions
            'Now that you have attended the training, will you begin Budgeting?': 'will_begin_budgeting',
            'Post-A need is?': 'need_is',
            'Post-The snowball method is a way to?': 'snowball_method',
            'Post-The 50/30/20 Rule represents': 'rule_5030_20',
            'Post-Now that you have attended the training will you begin saving each month for a goal?': 'will_begin_saving',
            'Post-What will you be saving for?': 'saving_goal',
            
            # Course evaluation (these need rating conversion)
            'Course eval-Did you find it informative?': 'informative',
            'Course eval-Did you learn new skills?': 'learned_new_skills',
            'Course eval-Did you enjoy the activities?': 'enjoyed_activities',
            'Course eval-Did you learn anything that will be important in your daily life?': 'learned_important',
            'Trainer eval-How likely are you to recommend this training to your family and friends?': 'recommend_likelihood',
            
            # Trainer evaluation (these need rating conversion)
            'Trainer eval-Did they explain things well?': 'explained_well',
            'Trainer eval-Did they make the course interesting?': 'made_interesting',
            'Trainer eval-Did they know a lot about finance?': 'finance_knowledge',
            'Trainer eval-Did they keep to time?': 'kept_time',
            'Trainer eval-Did you understand the language they used?': 'understandable_language',
            
            # Additional fields
            'Do you have any other comments you would like to share?': 'comments',
            'Tick any topics that you would like to speak to a CORONATION Advisor about:': 'advisor_topics',
            'Please can a CORONATION Advisor Call me on this Number:': 'contact_for_advisor',
            'The best time of day to contact me would be:': 'best_contact_time',
        }

    def get_rating_fields(self):
        """
        Return list of fields that need rating conversion
        """
        return [
            'informative',
            'learned_new_skills', 
            'enjoyed_activities',
            'learned_important',
            'recommend_likelihood',
            'explained_well',
            'made_interesting',
            'finance_knowledge',
            'kept_time',
            'understandable_language'
        ]

    def before_import(self, dataset, **kwargs):
        """Initialize import statistics"""
        using_transactions = kwargs.pop('using_transactions', False)
        dry_run = kwargs.pop('dry_run', False)
    
        self.import_stats = {
            'sessions_created': 0,
            'sessions_updated': 0,
            'participants_created': 0,
            'participants_updated': 0,
            'evaluations_created': 0,
            'evaluations_updated': 0,
            'errors': []
        }
        print(f"Starting PPE import of {len(dataset)} rows (dry_run: {dry_run}, using_transactions: {using_transactions})")
        
        # Debug: Print first few rows to see what we're working with
        print("\n=== DEBUG: First 3 rows of dataset ===")
        for i, row in enumerate(dataset.dict[:3]):
            print(f"Row {i}: {dict(row)}")
        print("=" * 50)

    def before_import_row(self, row, row_number=None, **kwargs):
        """Clean and validate row data before processing"""
        
        # Debug: Print row being processed
        print(f"\n--- Processing Row {row_number} ---")
        print(f"Session Number: {row.get('Session Number')}")
        print(f"First Name: {row.get('First Name')}")
        print(f"Surname: {row.get('Surname')}")
        
        # Clean string fields - handle NaN and empty values
        for key, value in row.items():
            if pd.isna(value) or value == 'nan':
                row[key] = ''
            elif isinstance(value, str):
                row[key] = value.strip()
            else:
                row[key] = str(value).strip() if value else ''
        
        # Validate required fields
        if not row.get('Session Number'):
            raise ValueError(f"Row {row_number}: Session Number is required")
        
        if not row.get('First Name') or not row.get('Surname'):
            raise ValueError(f"Row {row_number}: First Name and Surname are required")
        
        return row

    def get_instance(self, instance_loader, row):
        """
        Get or create instance based on unique fields
        """
        try:
            session_number = row.get('Session Number', '')
            first_name = row.get('First Name', '').strip()
            surname = row.get('Surname', '').strip()
            
            print(f"Looking for existing participant: {first_name} {surname} in session {session_number}")
            
            # Parse DOB
            dob = None
            dob_value = row.get('DOB')
            if dob_value and dob_value != '':
                try:
                    if isinstance(dob_value, str):
                        dob = pd.to_datetime(dob_value).date()
                    else:
                        dob = dob_value
                except:
                    pass
            
            # Try to find existing participant
            if session_number and first_name and surname:
                try:
                    ppe_session = PPESession.objects.get(session_number=session_number)
                    instance = PPEParticipant.objects.get(
                        ppe_session=ppe_session,
                        first_name=first_name,
                        surname=surname,
                        dob=dob
                    )
                    print(f"Found existing participant: {instance.id}")
                    return instance
                except (PPESession.DoesNotExist, PPEParticipant.DoesNotExist):
                    print(f"No existing participant found, will create new one")
                    pass
            
            # Return None to create new instance
            return None
            
        except Exception as e:
            print(f"Error in get_instance: {e}")
            return None

    def before_save_instance(self, instance, row, **kwargs):
        """
        Handle session and evaluation creation before saving participant
        """
        try:
            print(f"Before save instance for: {row.get('First Name')} {row.get('Surname')}")
            
            # 1. Handle PPE Session
            ppe_session = self.get_or_create_ppe_session(row)
            
            # Set the session on the instance
            instance.ppe_session = ppe_session
            
            # Parse and set DOB
            dob_value = row.get('DOB')
            if dob_value and dob_value != '':
                try:
                    if isinstance(dob_value, str):
                        instance.dob = pd.to_datetime(dob_value).date()
                    else:
                        instance.dob = dob_value
                except:
                    print(f"Warning: Could not parse DOB: {dob_value}")
                    instance.dob = None
            
            # Set other participant fields
            instance.first_name = row.get('First Name', '').strip()
            instance.surname = row.get('Surname', '').strip()
            instance.email = row.get('Email2', '')
            instance.contact_number = row.get('Contact Number ', '')
            instance.age = row.get('Age', '')
            instance.ethnicity = row.get('Ethnicity', '')
            instance.gender = row.get('Gender', '')
            instance.province = row.get('Province', '')
            instance.monthly_income = row.get('Monthly income', '')
            instance.employment_status = row.get('Employment status', '')
            instance.sa_citizen = row.get('South African citizen', '')
            
            print(f"Set participant fields: {instance.first_name} {instance.surname}")
            
            # Store evaluation data for after_save_instance using field mapping
            field_mapping = self.get_evaluation_field_mapping()
            rating_mapping = self.get_rating_mapping()
            rating_fields = self.get_rating_fields()
            evaluation_data = {}
            
            for csv_column, model_field in field_mapping.items():
                value = row.get(csv_column, '')
                
                # Convert text responses to numeric ratings for rating fields
                if model_field in rating_fields and value:
                    # Clean the value and try to map it
                    cleaned_value = str(value).strip()
                    mapped_value = rating_mapping.get(cleaned_value, cleaned_value)
                    evaluation_data[model_field] = mapped_value
                    if mapped_value != cleaned_value:
                        print(f"Converted rating: '{cleaned_value}' -> '{mapped_value}' for {model_field}")
                else:
                    evaluation_data[model_field] = value
                
                if value:  # Only print non-empty values for debugging
                    print(f"Mapped {csv_column} -> {model_field}: {evaluation_data[model_field]}")
            
            instance._evaluation_data = evaluation_data
            
        except Exception as e:
            error_msg = f"Error in before_save_instance: {str(e)}"
            self.import_stats['errors'].append(error_msg)
            print(f"ERROR: {error_msg}")
            raise

    def after_save_instance(self, instance, row, **kwargs):
        """
        Handle evaluation creation after saving participant
        """
        try:
            print(f"After save instance for: {instance.first_name} {instance.surname}")
            
            # Check if this is a new or updated participant
            if kwargs.get('created', False):
                self.import_stats['participants_created'] += 1
                print(f"✅ Created participant: {instance.first_name} {instance.surname}")
            else:
                self.import_stats['participants_updated'] += 1
                print(f"🔄 Updated participant: {instance.first_name} {instance.surname}")
            
            # Check if we have evaluation data stored
            if hasattr(instance, '_evaluation_data'):
                evaluation_data = instance._evaluation_data
                evaluation_data['participant'] = instance
                
                print(f"Creating evaluation with data: {evaluation_data}")
                
                # Create or update evaluation
                evaluation, created = PPEEvaluationBugdetingBasics.objects.update_or_create(
                    participant=instance,
                    defaults=evaluation_data
                )
                
                if created:
                    self.import_stats['evaluations_created'] += 1
                    print(f"✅ Created evaluation for: {instance.first_name} {instance.surname}")
                else:
                    self.import_stats['evaluations_updated'] += 1
                    print(f"🔄 Updated evaluation for: {instance.first_name} {instance.surname}")
                
                # Clean up temporary data
                delattr(instance, '_evaluation_data')
                
        except Exception as e:
            error_msg = f"Error creating evaluation: {str(e)}"
            self.import_stats['errors'].append(error_msg)
            print(f"ERROR: {error_msg}")

    def get_or_create_ppe_session(self, row):
        """Create or update PPE session"""
        session_number = row.get('Session Number', '')
        client_name = row.get('Client Name', '')
        
        print(f"Getting/creating session: {session_number} for client: {client_name}")
        
        # Get or create client
        client = None
        if client_name:
            client, created = Client.objects.get_or_create(name=client_name)
            if created:
                print(f"Created new client: {client_name}")
        
        # Prepare session data
        session_data = {
            'programe_name': '',  # Default program name
            'client': client,
            'trainer_name': row.get('Trainer Name', ''),
        }
        
        # Handle date conversion
        date_value = row.get('Date')
        if date_value and date_value != '':
            try:
                if isinstance(date_value, str):
                    session_data['date'] = pd.to_datetime(date_value).date()
                else:
                    session_data['date'] = date_value
            except:
                print(f"Warning: Could not parse date: {date_value}")
                session_data['date'] = None
        
        # Create or update session
        session, created = PPESession.objects.update_or_create(
            session_number=session_number,
            defaults=session_data
        )
        
        if created:
            self.import_stats['sessions_created'] += 1
            print(f"✅ Created PPE session: {session_number}")
        else:
            self.import_stats['sessions_updated'] += 1
            print(f"🔄 Updated PPE session: {session_number}")
            
        return session

    def after_import(self, dataset, result, using_transactions, dry_run, **kwargs):
        """Report import statistics"""
        print("\n=== PPE IMPORT STATISTICS ===")
        print(f"✅ PPE Sessions created: {self.import_stats['sessions_created']}")
        print(f"🔄 PPE Sessions updated: {self.import_stats['sessions_updated']}")
        print(f"✅ PPE Participants created: {self.import_stats['participants_created']}")
        print(f"🔄 PPE Participants updated: {self.import_stats['participants_updated']}")
        print(f"✅ PPE Evaluations created: {self.import_stats['evaluations_created']}")
        print(f"🔄 PPE Evaluations updated: {self.import_stats['evaluations_updated']}")
        
        if self.import_stats['errors']:
            print(f"\n❌ Errors: {len(self.import_stats['errors'])}")
            for error in self.import_stats['errors']:
                print(f"  - {error}")
        
        print(f"\n📊 Total rows processed: {len(dataset)}")
        print("=" * 50)

    def skip_row(self, instance, original, row, import_validation_errors=None):
        """Don't skip rows - handle everything in save methods"""
        return False

    def get_import_id_fields(self):
        """Return the fields used for identifying existing records"""
        return []