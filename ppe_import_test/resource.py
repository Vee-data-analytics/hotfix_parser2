from import_export import resources, fields
from import_export.widgets import ForeignKeyWidget, DateWidget, DateTimeWidget
from .models import Participant, TrainingSession, TrainingResponse

class ParticipantResource(resources.ModelResource):

    # Explicitly define field mappings to match your Excel file headers
    id = fields.Field(column_name='ID', attribute='id')
    first_name = fields.Field(column_name='First Name', attribute='first_name')
    surname = fields.Field(column_name='Surname', attribute='surname')
    email = fields.Field(column_name='Email2', attribute='email')  # Adjust if column name is different
    contact_number = fields.Field(column_name='Contact Number', attribute='contact_number')
    date_of_birth = fields.Field(column_name='DOB', attribute='date_of_birth')
    age = fields.Field(column_name='Age', attribute='age')
    ethnicity = fields.Field(column_name='Ethnicity', attribute='ethnicity')
    gender = fields.Field(column_name='Gender', attribute='gender')
    province = fields.Field(column_name='Province', attribute='province')
    monthly_income = fields.Field(column_name='Monthly income', attribute='monthly_income')
    employment_status = fields.Field(column_name='Employment status', attribute='employment_status')
    south_african_citizen = fields.Field(column_name='South African citizen', attribute='south_african_citizen')
    
    

    class Meta:
        model = Participant
        import_id_fields = ('id',)
        skip_unchanged = True
        report_skipped = True
        fields = (
            'id', 'first_name', 'surname', 'email', 'contact_number', 'date_of_birth', 
            'age', 'ethnicity', 'gender', 'province', 'monthly_income', 
            'employment_status', 'south_african_citizen'
        )
        
    def dehydrate_gender(self, participant):
        return participant.get_gender_display() if participant.gender else None
        
    def dehydrate_province(self, participant):
        return participant.get_province_display() if participant.province else None
        
    def dehydrate_employment_status(self, participant):
        return participant.get_employment_status_display() if participant.employment_status else None
        
    def dehydrate_south_african_citizen(self, participant):
        return participant.get_south_african_citizen_display() if participant.south_african_citizen else None


class TrainingSessionResource(resources.ModelResource):
    class Meta:
        model = TrainingSession
        import_id_fields = ('id',)
        skip_unchanged = True
        report_skipped = True
        fields = ('id', 'session_number', 'session_date', 'client_name', 'trainer_name')


class TrainingResponseResource(resources.ModelResource):
    # Explicitly map ID field to handle case sensitivity
    id = fields.Field(column_name='ID', attribute='id')
    
    # Mapping the CSV column names to model fields
    participant = fields.Field(
        column_name='NO S',  # From CSV column
        attribute='participant',
        widget=ForeignKeyWidget(Participant, 'id')
    )
    
    session = fields.Field(
        column_name='Session Number',  # From CSV column
        attribute='session',
        widget=ForeignKeyWidget(TrainingSession, 'session_number')
    )
    
    date = fields.Field(
        column_name='Date',  # From CSV column
        attribute='session__session_date',
        widget=DateWidget(format='%Y-%m-%d')
    )
    
    start_time = fields.Field(
        column_name='Start time',  # From CSV column
        attribute='start_time',
        widget=DateTimeWidget(format='%Y-%m-%d %H:%M:%S')
    )
    
    completion_time = fields.Field(
        column_name='Completion time',  # From CSV column
        attribute='completion_time',
        widget=DateTimeWidget(format='%Y-%m-%d %H:%M:%S')
    )
    
    # Specially requested fields
    pre_saving_for_goal = fields.Field(
        column_name='Pre-Are you currently saving each month for a goal?',
        attribute='pre_saving_for_goal'
    )
    
    post_need_definition = fields.Field(
        column_name='Post-A need is?',
        attribute='post_need_definition'
    )
    
    post_snowball_method = fields.Field(
        column_name='Post-The snowball method is a way to?',
        attribute='post_snowball_method'
    )
    
    post_50_30_20_rule = fields.Field(
        column_name='Post-The 50/30/20 Rule represents',
        attribute='post_50_30_20_rule'
    )
    
    post_begin_saving = fields.Field(
        column_name='Post-Now that you have attended the training will you begin saving each month for a goal?',
        attribute='post_begin_saving'
    )
    
    post_saving_purpose = fields.Field(
        column_name='Post-What will you be saving for?',
        attribute='post_saving_purpose'
    )
    
    course_informative = fields.Field(
        column_name='Course eval-Did you find it informative?',
        attribute='course_informative'
    )
    
    course_new_skills = fields.Field(
        column_name='Course eval-Did you learn new skills?',
        attribute='course_new_skills'
    )
    
    course_enjoyed_activities = fields.Field(
        column_name='Course eval-Did you enjoy the activities?',
        attribute='course_enjoyed_activities'
    )
    
    course_important_for_daily_life = fields.Field(
        column_name='Course eval-Did you learn anything that will be important in your daily life?',
        attribute='course_important_for_daily_life'
    )
    
    trainer_recommendation_likelihood = fields.Field(
        column_name='Trainer eval-How likely are you to recommend this training to your family and friends?',
        attribute='trainer_recommendation_likelihood'
    )
    
    trainer_explained_well = fields.Field(
        column_name='Trainer eval-Did they explain things well?',
        attribute='trainer_explained_well'
    )
    
    trainer_made_interesting = fields.Field(
        column_name='Trainer eval-Did they make the course interesting?',
        attribute='trainer_made_interesting'
    )
    
    trainer_knowledge = fields.Field(
        column_name='Trainer eval-Did they know a lot about finance?',
        attribute='trainer_knowledge'
    )
    
    trainer_punctuality = fields.Field(
        column_name='Trainer eval-Did they keep to time?',
        attribute='trainer_punctuality'
    )
    
    trainer_language_clarity = fields.Field(
        column_name='Trainer eval-Did you understand the language they used?',
        attribute='trainer_language_clarity'
    )
    
    # Additional fields from CSV
    pre_budgeting = fields.Field(
        column_name='Pre-Do you budget?',
        attribute='pre_budgeting'
    )
    
    post_begin_budgeting = fields.Field(
        column_name='Now that you have attended the training, will you begin Budgeting?',
        attribute='post_begin_budgeting'
    )
    
    pre_need_definition = fields.Field(
        column_name='Pre-A need is?',
        attribute='pre_need_definition'
    )
    
    pre_snowball_method = fields.Field(
        column_name='Pre-The snowball method is a way to:',
        attribute='pre_snowball_method'
    )
    
    pre_50_30_20_rule = fields.Field(
        column_name='Pre-The 50/30/20 Rule represents:',
        attribute='pre_50_30_20_rule'
    )
    
    additional_comments = fields.Field(
        column_name='Do you have any other comments you would like to share?',
        attribute='additional_comments'
    )
    
    advisor_topics = fields.Field(
        column_name='Tick any topics that you would like to speak to a CORONATION Advisor about:',
        attribute='advisor_topics'
    )
    
    advisor_contact_number = fields.Field(
        column_name='Please can a CORONATION Advisor Call me on this Number:',
        attribute='advisor_contact_number'
    )
    
    advisor_contact_time = fields.Field(
        column_name='The best time of day to contact me would be:',
        attribute='advisor_contact_time'
    )
    
    class Meta:
        model = TrainingResponse
        import_id_fields = ('id',)
        skip_unchanged = True
        report_skipped = True
        
        # Define field mapping for import
        fields = (
            'id', 'participant', 'session', 'date', 'start_time', 'completion_time',
            'pre_saving_for_goal', 'post_need_definition', 'post_snowball_method',
            'post_50_30_20_rule', 'post_begin_saving', 'post_saving_purpose',
            'course_informative', 'course_new_skills', 'course_enjoyed_activities', 
            'course_important_for_daily_life', 'trainer_recommendation_likelihood',
            'trainer_explained_well', 'trainer_made_interesting', 'trainer_knowledge',
            'trainer_punctuality', 'trainer_language_clarity',
            'pre_budgeting', 'post_begin_budgeting', 'pre_need_definition',
            'pre_snowball_method', 'pre_50_30_20_rule', 'additional_comments',
            'advisor_topics', 'advisor_contact_number', 'advisor_contact_time',
        )
    
    def before_import_row(self, row, **kwargs):
        """
        Process CSV row before importing
        """
        # Handle participant creation during import
        if 'First Name' in row and 'Surname' in row:
            participant_data = {
                'first_name': row.get('First Name', ''),
                'surname': row.get('Surname', ''),
                'email': row.get('Email2', ''),
                'contact_number': row.get('Contact Number', ''),
                'date_of_birth': row.get('DOB', None),
                'age': row.get('Age', None),
                'ethnicity': row.get('Ethnicity', ''),
                'gender': self._map_gender(row.get('Gender', '')),
                'province': self._map_province(row.get('Province', '')),
                'monthly_income': row.get('Monthly income', None),
                'employment_status': self._map_employment_status(row.get('Employment status', '')),
                'south_african_citizen': self._map_yes_no(row.get('South African citizen', '')),
            }
            
            # Try to find existing participant or create new one
            participant, created = Participant.objects.get_or_create(
                first_name=participant_data['first_name'],
                surname=participant_data['surname'],
                defaults=participant_data
            )
            
            # Set NO S (participant ID) in the row
            row['NO S'] = participant.id
            
        # Handle session creation during import
        if 'Session Number' in row and 'Date' in row:
            session_data = {
                'session_number': row.get('Session Number', ''),
                'session_date': row.get('Date', None),
                'client_name': row.get('Client Name', ''),
                'trainer_name': row.get('Trainer Name', ''),
            }
            
            # Try to find existing session or create new one
            session, created = TrainingSession.objects.get_or_create(
                session_number=session_data['session_number'],
                defaults=session_data
            )
    
    def _map_gender(self, value):
        """Map gender values to model choices"""
        gender_mapping = {
            'male': 'M',
            'female': 'F',
            'other': 'O',
            'prefer not to say': 'P',
        }
        return gender_mapping.get(value.lower(), '')
    
    def _map_province(self, value):
        """Map province values to model choices"""
        province_mapping = {
            'gauteng': 'gauteng',
            'western cape': 'western_cape',
            'eastern cape': 'eastern_cape',
            'northern cape': 'northern_cape',
            'kwazulu-natal': 'kwazulu_natal',
            'free state': 'free_state',
            'north west': 'north_west',
            'mpumalanga': 'mpumalanga',
            'limpopo': 'limpopo',
        }
        return province_mapping.get(value.lower(), '')
    
    def _map_employment_status(self, value):
        """Map employment status values to model choices"""
        status_mapping = {
            'employed': 'employed',
            'self-employed': 'self_employed',
            'unemployed': 'unemployed',
            'student': 'student',
            'retired': 'retired',
        }
        return status_mapping.get(value.lower(), 'other')
    
    def _map_yes_no(self, value):
        """Map yes/no values to model choices"""
        if value.lower() in ['yes', 'y', 'true']:
            return 'yes'
        elif value.lower() in ['no', 'n', 'false']:
            return 'no'
        return ''