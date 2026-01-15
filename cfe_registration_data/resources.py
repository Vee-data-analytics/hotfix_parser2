from import_export import resources, fields, widgets
from import_export.widgets import ForeignKeyWidget, DateWidget
from .models import Client, Session, Participant, SessionParticipant
from django.db import transaction
from import_export import resources, fields
from import_export.widgets import DateWidget
from .models import Client, Session, Participant, SessionParticipant
from django.db import transaction
from datetime import datetime
import uuid


class CharRequiredWidget(widgets.CharWidget):    
    def clean(self, value, row=None, *args, **kwargs):
        val = super().clean(value)
        if val:
            return val
        else:
            raise ValueError('this field is required')


class ForeignKeyRequiredWidget(widgets.ForeignKeyWidget):
    def clean(self, value, row=None, *args, **kwargs):
        if value:
            print(self.field, value)
            return self.get_queryset(value, row, *args, **kwargs).get(**{self.field: value})
        else:
            raise ValueError(self.field + " required")



class CombinedSessionParticipantResource(resources.ModelResource):
    """
    Enhanced combined resource to handle CSV with both session and participant data
    Now includes module-specific attendance tracking
    """
    
    # Define virtual fields that map to CSV columns
    session_number = fields.Field(
        column_name='SESSIONNUMBER', 
        readonly=True,
        widget=CharRequiredWidget()
    )
    date = fields.Field(
        column_name='DATE', 
        readonly=True,
        widget=DateWidget()
    )
    facilitator_name = fields.Field(column_name='FACILITATOR NAME', readonly=True)
    facilitator_signature = fields.Field(column_name='FACILITATOR SIGNATURE', readonly=True)
    province = fields.Field(column_name='PROVINCE', readonly=True)
    municipality = fields.Field(column_name='MUNICIPALITY', readonly=True)
    worksite_community = fields.Field(column_name='WORKSITE/COMMUNITY', readonly=True)
    worksite_name = fields.Field(column_name='WORKSITE NAME', readonly=True)
    venue = fields.Field(column_name='VENUE', readonly=True)
    u_r = fields.Field(column_name='U/R', readonly=True)
    activity_type = fields.Field(column_name='ACTIVITY TYPE', readonly=True)
    programe_name = fields.Field(column_name='PROGRAME NAME', readonly=True)
    client_name = fields.Field(column_name='CLIENT_NAME', readonly=True)
    nationality = fields.Field(column_name='NATIONALITY', readonly=True)
    
    # Participant fields
    learner_no = fields.Field(column_name='LEARNER NO', readonly=True)
    name = fields.Field(
        column_name='NAME', 
        readonly=True,
        widget=CharRequiredWidget()
    )
    surname = fields.Field(
        column_name='SURNAME', 
        readonly=True,
        widget=CharRequiredWidget()
    )
    dob = fields.Field(
        column_name='DOB', 
        readonly=True,
        widget=DateWidget()
    )
    nationality = fields.Field(column_name='NATIONALITY', readonly=True)
    age = fields.Field(column_name='AGE', readonly=True)
    age_group = fields.Field(column_name='AGE GROUP', readonly=True)
    gender = fields.Field(column_name='GENDER', readonly=True)
    ethnic_group = fields.Field(column_name='ETHNIC GROUP', readonly=True)
    income = fields.Field(column_name='INCOME', readonly=True)
    employment_status = fields.Field(column_name='EMPLOYMENT STATUS', readonly=True)
    education_level = fields.Field(column_name='EDUCATION LEVEL', readonly=True)
    contact_number = fields.Field(column_name='CONTACT NUMBER', readonly=True)
    living_with_disabilities =  fields.Field(column_name='LIVING WITH DISABILITIES', readonly=True)
    # SessionParticipant fields
    session = fields.Field(
        attribute='session',
        widget=widgets.ForeignKeyWidget(Session, 'id')
    )
    participant = fields.Field(
        attribute='participant',
        widget=widgets.ForeignKeyWidget(Participant, 'id')
    )
    signature = fields.Field(
        column_name='SIGNATURE',
        attribute='signature'
    )
    
    
    # NEW: Module-specific fields for SessionParticipant
    module_name = fields.Field(
        column_name='MODULE NAME',
        attribute='module_name'
    )
    module_number = fields.Field(
        column_name='MODULE NUMBER',
        attribute='module_number'
    )

    class Meta:
        model = SessionParticipant    
        # Include the new module fields
        fields = (
            'session', 'participant', 'signature', 'module_name', 'module_number',
            'session_number', 'date', 'facilitator_name', 'facilitator_signature',
            'province', 'worksite_community','municipality', 'worksite_name', 'venue', 'u_r', 
            'activity_type','living_with_disabilities', 'programe_name', 'client_name', 'learner_no',
            'name', 'surname', 'dob', 'age', 'age_group', 'gender', 
            'ethnic_group', 'income', 'employment_status', 'education_level',
            'contact_number'
        )
        exclude = ('id',)
        import_id_fields = []
        skip_unchanged = False
        report_skipped = False
        use_bulk = False
        clean_model_instances = True

    def get_import_id(self, instance, row):
        """
        Create unique identifier including module information
        """
        session_number = row.get('SESSIONNUMBER', '')
        name = row.get('NAME', '')
        surname = row.get('SURNAME', '')
        dob = row.get('DOB', '')
        module_name = row.get('MODULE NAME', '')
        module_number = row.get('MODULE NUMBER', '')
        
        # Include module info to handle multiple modules per session
        if dob:
            return f"{session_number}_{name}_{surname}_{dob}_{module_name}_{module_number}"
        else:
            return f"{session_number}_{name}_{surname}_{module_name}_{module_number}"
    
    def get_instance(self, instance_loader, row):
        """
        Always return None to force all records to be treated as new
        This prevents any updates and ensures all records are created
        """
        try:
            # Get or create the related objects first
            session_obj, participant_obj = self._create_or_get_related_objects(row)

            # Log what we're creating
            session_number = row.get('SESSIONNUMBER', '')
            name = row.get('NAME', '')
            surname = row.get('SURNAME', '')
            module_name = row.get('MODULE NAME', '')
            module_number = row.get('MODULE NUMBER', '')
            
            print(f"✅ CREATING NEW RECORD:")
            print(f"✅   Session: {session_obj.session_number} (ID: {session_obj.id})")
            print(f"✅   Participant: {participant_obj.name} {participant_obj.surname} (ID: {participant_obj.id})")    
            print(f"✅   Module: {module_name} ({module_number})")
            print(f"✅   Processing: {session_number} - {name} {surname} - {module_name}")
            print("=" * 100)

            return None
        except Exception as e:
            print(f"Error in get_instance: {e}")
            return None
    
    def before_import_row(self, row, **kwargs):
        """
        Clean and validate row data before import
        """
        # Clean all string fields
        string_fields = [
            'SESSIONNUMBER', 'FACILITATOR NAME', 'FACILITATOR SIGNATURE',
            'PROVINCE', 'MUNICIPALITY', 'LIVING WITH DISABILITIES','WORKSITE/COMMUNITY',
            'WORKSITE NAME', 'VENUE', 'U/R',
            'MODULE NAME', 'MODULE NUMBER', 'ACTIVITY TYPE', 'PROGRAME NAME',
            'CLIENT_NAME', 'LEARNER NO', 'NAME', 'SURNAME', 'GENDER', 
            'ETHNIC GROUP', 'INCOME', 'EMPLOYMENT STATUS', 'EDUCATION LEVEL', 
            'CONTACT NUMBER', 'SIGNATURE', 'AGE GROUP'
        ]
        
        for field in string_fields:
            if field in row:
                row[field] = self._clean_string(row[field])
        
        # Parse dates
        if 'DATE' in row:
            row['DATE'] = self._parse_date(row['DATE'])
        if 'DOB' in row:
            row['DOB'] = self._parse_date(row['DOB'])
        
        # Parse age
        if 'AGE' in row:
            row['AGE'] = self._parse_age(row['AGE'])
        
        # Validate required fields
        required_fields = ['SESSIONNUMBER', 'NAME', 'SURNAME', 'MODULE NAME', 'MODULE NUMBER']
        missing_fields = [field for field in required_fields if not row.get(field)]
        if missing_fields:
            raise ValueError(f"Required fields missing: {', '.join(missing_fields)}")
    
        # Create the related objects and add them to the row
        try:
            session_obj, participant_obj = self._create_or_get_related_objects(row)
            row['session'] = session_obj.pk
            row['participant'] = participant_obj.pk
        except Exception as e:
            raise ValueError(f"Error creating related objects: {str(e)}")

    def import_obj(self, obj, data, dry_run, **kwargs):
        """
        Set all relationships and fields on the SessionParticipant object
        """
        try:
            # Get the related objects
            session_obj, participant_obj = self._create_or_get_related_objects(data)
            
            # Set the relationships
            obj.session = session_obj
            obj.participant = participant_obj
            
            # Set all the fields
            obj.signature = data.get('SIGNATURE', '')
            obj.module_name = data.get('MODULE NAME', '')
            obj.module_number = data.get('MODULE NUMBER', '')
            
            return obj
            
        except Exception as e:
            raise ValueError(f"Error in import_obj: {str(e)}")
    
    def _create_or_get_related_objects(self, row):
        """
        Create or get the Session and Participant objects
        """
        # 1. Create or get Client
        client = None
        client_name = row.get('CLIENT_NAME')
        if client_name:
            client, created = Client.objects.get_or_create(name=client_name)
            if created:
                print(f"Created new client: {client_name}")
        
        # 2. Create or update Session
        session_number = row.get('SESSIONNUMBER')
        if not session_number:
            raise ValueError("SESSIONNUMBER is required")
            
        session_data = {
            'date': row.get('DATE'),
            'programe_name': row.get('PROGRAME NAME'),
            'facilitator_name': row.get('FACILITATOR NAME'),
            'worksite_community': row.get('WORKSITE/COMMUNITY'),
            'facilitator_signature': row.get('FACILITATOR SIGNATURE'),
            'province': row.get('PROVINCE'),
            'municipality': row.get('MUNICIPALITY'),
            'worksite_name': row.get('WORKSITE NAME'),
            'venue': row.get('VENUE'),
            'u_r': row.get('U/R'),
            'module_name': row.get('MODULE NAME'),
            'module_number': row.get('MODULE NUMBER'),
            'activity_type': row.get('ACTIVITY TYPE'),
            'client': client
        }
        
        # Remove None values
        session_data = {k: v for k, v in session_data.items() if v is not None}
        session, session_created = Session.objects.update_or_create(
            session_number=session_number,
            defaults=session_data
        )
        
        if session_created:
            print(f"Created new session: {session_number}")
        
        # 3. Create or update Participant
        name = row.get('NAME')
        surname = row.get('SURNAME')
        
        if not name or not surname:
            raise ValueError("NAME and SURNAME are required")
            
        participant = self._create_or_get_participant(row)
        
        return session, participant
    
    def _create_or_get_participant(self, row):
        """
        Create or get participant
        """
        name = row.get('NAME')
        surname = row.get('SURNAME')
        dob = row.get('DOB')
        learner_no = row.get('LEARNER NO')
        
        participant_data = {
            'name': name,
            'surname': surname,
            'dob': dob,
            'age': row.get('AGE'),
            'living_with_disabilities': row.get('LIVING WITH DISABILITIES'),
            'age_group': row.get('AGE GROUP'),
            'gender': row.get('GENDER'),
            'ethnic_group': row.get('ETHNIC GROUP'),
            'income': row.get('INCOME'),
            'employment_status': row.get('EMPLOYMENT STATUS'),
            'education_level': row.get('EDUCATION LEVEL'),
            'contact_number': row.get('CONTACT NUMBER'),
            'learner_no': learner_no
        }
        
        # Remove None values
        participant_data = {k: v for k, v in participant_data.items() if v is not None}
        
        # Find existing participant
        participant = self._find_participant_by_name(name, surname, dob)
        
        if participant:
            # Update existing participant
            for key, value in participant_data.items():
                if key == 'learner_no' and value and not participant.learner_no:
                    try:
                        participant.learner_no = value
                    except Exception as e:
                        print(f"Warning: Could not set learner_no {value}: {e}")
                elif key != 'learner_no':
                    setattr(participant, key, value)
            
            try:
                participant.save()
            except Exception as e:
                print(f"Warning: Could not save participant: {e}")
        else:
            # Create new participant
            try:
                participant = Participant.objects.create(**participant_data)
                print(f"Created new participant: {participant}")
            except Exception as e:
                if 'learner_no' in str(e) and learner_no:
                    print(f"Warning: learner_no {learner_no} already exists, creating without it")
                    participant_data['learner_no'] = None
                    participant = Participant.objects.create(**participant_data)
                else:
                    raise ValueError(f"Could not create participant: {e}")
        
        return participant
    
    def _find_participant_by_name(self, name, surname, dob=None):
        """
        Helper method to find participant by name
        """
        # Try with DOB first
        if dob:
            try:
                return Participant.objects.get(name=name, surname=surname, dob=dob)
            except Participant.DoesNotExist:
                pass
            except Participant.MultipleObjectsReturned:
                return Participant.objects.filter(name=name, surname=surname, dob=dob).first()
        
        # Try without DOB
        try:
            return Participant.objects.get(name=name, surname=surname)
        except Participant.DoesNotExist:
            pass
        except Participant.MultipleObjectsReturned:
            return Participant.objects.filter(name=name, surname=surname).first()
        
        return None
    
    def _clean_string(self, value):
        """Clean and normalize string values"""
        if value is None or value == '':
            return None
        cleaned = str(value).strip()
        return cleaned if cleaned else None
    
    def _parse_date(self, value):
        """Parse date from various formats"""
        if not value:
            return None
            
        value = str(value).strip()
        if not value or value.lower() in ['', 'nan', 'none', 'null']:
            return None
            
        date_formats = [
            '%Y-%m-%d',
            '%Y/%m/%d', 
            '%d/%m/%Y',
            '%m/%d/%Y',
            '%d-%m-%Y',
            '%m-%d-%Y',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M:%S.%f'
        ]
        
        for fmt in date_formats:
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue
        
        print(f"Warning: Could not parse date '{value}'")
        return None
    
    def _parse_age(self, value):
        """Parse age to integer"""
        if not value:
            return None
        
        try:
            age_str = str(value).strip()
            if not age_str or age_str.lower() in ['', 'nan', 'none', 'null']:
                return None
            
            import re
            age_match = re.search(r'\d+', age_str)
            if age_match:
                return age_match.group()
            
            return None
        except Exception:
            return None

# Alternative simplified resource for debugging admin preview issues
class SimpleParticipantResource(resources.ModelResource):
    """Simplified participant resource for testing admin preview"""
    
    class Meta:
        model = Participant
        fields = ('learner_no', 'name', 'surname', 'dob', 'gender')
        #import_id_fields = ('learner_no',)
        skip_unchanged = True


# Debug resource that shows what data is being received
class DebugCombinedResource(CombinedSessionParticipantResource):
    def before_import_row(self, row, **kwargs):
        print(f"DEBUG: Available columns: {list(row.keys())}")
        print(f"DEBUG: First few values: {dict(list(row.items())[:5])}")
        return super().before_import_row(row, **kwargs)