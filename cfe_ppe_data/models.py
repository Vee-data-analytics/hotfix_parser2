from django.db import models
from phonenumber_field.modelfields import PhoneNumberField
from cfe_registration_data.models import Participant as RegistrationParticipant
from cfe_registration_data.models import Session as RegistrationSession
from cfe_registration_data.models import Client
from django.utils import timezone


class PPESession(models.Model):
    """
    Model to store PPE session information, linked to the registration app's Session and Client models
    """
    session_number = models.CharField(max_length=50, unique=True)
    programe_name = models.CharField(max_length=50, null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True)
    trainer_name = models.CharField(max_length=100, null=True, blank=True)
    
    # Optional connection to a registration session if it exists
    registration_session = models.OneToOneField(
        RegistrationSession, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='ppe_session'
    )
    
    def __str__(self):
        client_name = self.client.name if self.client else "Unknown Client"
        return f"PPE Session: {self.session_number} - {client_name} - {self.date}"
    
    def save(self, *args, **kwargs):
        """
        Before saving, try to find and link to a matching registration session
        """
        if not self.registration_session and self.session_number:
            try:
                # Try to find a matching session in the registration app
                registration_session = RegistrationSession.objects.filter(
                    session_number=self.session_number
                ).first()
                
                if registration_session:
                    self.registration_session = registration_session
                    
                    # Copy over relevant fields if they're empty
                    if not self.date and registration_session.date:
                        self.date = registration_session.date
                    if not self.client and registration_session.client:
                        self.client = registration_session.client
            except Exception as e:
                # If any error occurs, proceed without linking
                print(f"Warning: Could not link PPE session to registration session: {e}")
        
        super().save(*args, **kwargs)


class PPEParticipant(models.Model):
    """
    Model to store PPE participant information with links to the PPE session 
    and optionally to a registration participant
    """
    ppe_session = models.ForeignKey(PPESession, on_delete=models.CASCADE, null=True, blank=True, related_name='participants')
    first_name = models.CharField(blank=True, null=True, max_length=50)
    surname = models.CharField(blank=True, null=True, max_length=50)
    email = models.EmailField(null=True, blank=True)
    contact_number = PhoneNumberField(null=True, blank=True)
    dob = models.DateField(null=True, blank=True)
    age = models.CharField(max_length=10, null=True, blank=True)
    
    # Demographic information
    MALE = 'Male'
    FEMALE = 'Female'
    GENDER_CHOICES = [
        (MALE, MALE),
        (FEMALE, FEMALE),
    ]
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True, blank=True)
    ethnicity = models.CharField(max_length=50, null=True, blank=True)
    province = models.CharField(max_length=50, null=True, blank=True)
    monthly_income = models.CharField(max_length=50, null=True, blank=True)
    employment_status = models.CharField(max_length=50, null=True, blank=True)
    sa_citizen = models.CharField(max_length=3, null=True, blank=True)  # Yes/No field
    
    # Link to registration participant if it exists
    registration_participant = models.ForeignKey(
        RegistrationParticipant, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='ppe_participants'
    )
    
    
    def __str__(self):
        return f"{self.first_name} {self.surname} - {self.ppe_session.session_number if self.ppe_session else 'No Session'}"
    
    def save(self, *args, **kwargs):
        """
        Before saving, try to find and link to a matching registration participant
        """
        if not self.registration_participant:
            try:
                # Try to find by name, surname and DOB first
                if self.first_name and self.surname and self.dob:
                    participant = RegistrationParticipant.objects.filter(
                        name__iexact=self.first_name.strip(),
                        surname__iexact=self.surname.strip(),
                        dob=self.dob
                    ).first()
                    
                    if participant:
                        self.registration_participant = participant
                        print(f"Linked PPE participant {self.first_name} {self.surname} to registration participant")
                
                # If not found and contact number is available, try with that
                if not self.registration_participant and self.contact_number:
                    participant = RegistrationParticipant.objects.filter(
                        contact_number=self.contact_number
                    ).first()
                    
                    if participant:
                        self.registration_participant = participant
                        print(f"Linked PPE participant {self.first_name} {self.surname} via contact number")
                        
            except Exception as e:
                # If any error occurs, proceed without linking
                print(f"Warning: Could not link PPE participant to registration participant: {e}")
        
        super().save(*args, **kwargs)


class PPEEvaluationBugdetingBasics(models.Model):
    """
    Model to store PPE evaluation data for each participant
    """
    participant = models.OneToOneField(
        PPEParticipant, 
        on_delete=models.CASCADE,
        related_name='evaluation'
    )
    
    # Pre-training assessment# Pre-training questions
    pre_do_budget = models.CharField("Do you budget?", max_length=50, null=True, blank=True)
    pre_need_is = models.CharField("A need is?", max_length=200, null=True, blank=True)
    pre_snowball_method = models.CharField("The snowball method is", max_length=200, null=True, blank=True)
    pre_rule_5030_20 = models.CharField("The 50/30/20 Rule", max_length=200, null=True, blank=True)
    pre_currently_saving = models.CharField("Currently saving for goal", max_length=50, null=True, blank=True)
    
    # Post-training questions
    will_begin_budgeting = models.CharField("Will begin budgeting", max_length=50, null=True, blank=True)
    need_is = models.CharField("A need is (post)", max_length=200, null=True, blank=True)
    snowball_method = models.CharField("The snowball method is (post)", max_length=200, null=True, blank=True)
    rule_5030_20 = models.CharField("The 50/30/20 Rule (post)", max_length=200, null=True, blank=True)
    will_begin_saving = models.CharField("Will begin saving for goal", max_length=50, null=True, blank=True)
    saving_goal = models.CharField("Saving goal", max_length=200, null=True, blank=True)
    
    # Training feedback
    RATING_CHOICES = [
        ('1', '1'),
        ('2', '2'),
        ('3', '3'),
        ('4', '4'),
        ('5', '5'),
    ]
    
    informative = models.CharField("Found it informative", max_length=50, null=True, blank=True, choices=RATING_CHOICES)
    learned_new_skills = models.CharField("Learned new skills", max_length=50, null=True, blank=True, choices=RATING_CHOICES)
    enjoyed_activities = models.CharField("Enjoyed activities", max_length=50, null=True, blank=True, choices=RATING_CHOICES)
    learned_important = models.CharField("Learned something important", max_length=50, null=True, blank=True, choices=RATING_CHOICES)
    recommend_likelihood = models.CharField("Likely to recommend", max_length=50, null=True, blank=True, choices=RATING_CHOICES)
    
    # Trainer feedback
    explained_well = models.CharField("Explained well", max_length=50, null=True, blank=True, choices=RATING_CHOICES)
    made_interesting = models.CharField("Made course interesting", max_length=50, null=True, blank=True, choices=RATING_CHOICES)
    finance_knowledge = models.CharField("Knew a lot about finance", max_length=50, null=True, blank=True, choices=RATING_CHOICES)
    kept_time = models.CharField("Kept to time", max_length=50, null=True, blank=True, choices=RATING_CHOICES)
    understandable_language = models.CharField("Used understandable language", max_length=50, null=True, blank=True, choices=RATING_CHOICES)
    
    # Additional comments
    comments = models.TextField("Other comments", null=True, blank=True)
    advisor_topics = models.TextField("Topics to speak to advisor about", null=True, blank=True)
    contact_for_advisor = models.CharField("Contact number for advisor", max_length=50, null=True, blank=True)
    best_contact_time = models.CharField("Best time to contact", max_length=50, null=True, blank=True)
    
    created_at = models.DateTimeField(default=timezone.now)
    
    def __str__(self):
        return f"Evaluation for {self.participant}"



'''
class PPEEvaluationMoneyforSho(models.Model):

    participant = models.OneToOneField(
        PPEParticipant, 
        on_delete=models.CASCADE,
        related_name='evaluation'
       )
    
    '''