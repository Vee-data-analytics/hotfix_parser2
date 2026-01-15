from django.db import models
from phonenumber_field.modelfields import PhoneNumberField
from import_export import resources, fields
import uuid
import numpy as np
import pandas as pd
from django.db import models




class Client(models.Model):
    name = models.CharField(max_length=100, unique=True)
    
    def __str__(self):
        return self.name



class Participant(models.Model):
    # Using UUID as internal identifier that's always available
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    learner_no = models.CharField(max_length=50, null=True, blank=True) 
    name = models.CharField(max_length=50, null=True, blank=True)
    surname = models.CharField(max_length=50, null=True, blank=True)
    dob = models.DateField(null=True, blank=True)
    age = models.CharField(max_length=10, null=True, blank=True)  
    age_group = models.CharField(max_length=20, null=True, blank=True)
    MALE = 'Male'
    FEMALE = 'Female'
    GENDER_CHOICES = [
        (MALE, MALE),
        (FEMALE, FEMALE),
    ]
    nationality = models.CharField(max_length = 25, blank = True, null = True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True, blank=True)
    ethnic_group = models.CharField(max_length=50, null=True, blank=True)
    income = models.CharField(max_length=50, null=True, blank=True)
    employment_status = models.CharField(max_length=50, null=True, blank=True)
    education_level = models.CharField(max_length=50, null=True, blank=True)
    contact_number = PhoneNumberField(null=True, blank=True)
    
    DISABILITY_CHOICE = [
    ('yes', 'Yes'),
    ('no', 'No'),
    ('not specified', 'Not Specified'),
    ]

    
    living_with_disabilities = models.CharField(max_length=20, choices=DISABILITY_CHOICE, null=True, blank=True)

    class Meta:
        constraints = [
            
            models.UniqueConstraint(
                fields=['name', 'surname', 'dob','contact_number'], 
                name='unique_participant_identity',
                condition=models.Q(learner_no__isnull=True) & models.Q(dob__isnull=True) & models.Q(contact_number__isnull=True)
            ),
            # REMOVED: The unique learner_no constraint since values are not unique
            # If you want to keep some constraint on learner_no, you could add:
            # models.UniqueConstraint(
            #     fields=['learner_no', 'name', 'surname'],
            #     name='unique_learner_with_name',
            #     condition=models.Q(learner_no__isnull=False)
            # )
        ]
    
    def __str__(self):
        identifier = self.learner_no if self.learner_no else f"{self.name} {self.surname}"
        return f"{identifier} ({self.id})"


class Session(models.Model):
    session_number = models.CharField(max_length=50, unique=True)
    date = models.DateField(null=True, blank=True)
    worksite_community = models.CharField(max_length=20, null=True, blank=True)
    programe_name = models.CharField(max_length=50, blank=True, null=True)
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True)
    facilitator_name = models.CharField(max_length=100, null=True, blank=True)
    facilitator_signature = models.CharField(max_length=100, null=True, blank=True)
    province = models.CharField(max_length=50, null=True, blank=True)
    municipality = models.CharField(max_length=100, null=True, blank=True)
    worksite_name = models.CharField(max_length=100, null=True, blank=True)
    venue = models.CharField(max_length=100, null=True, blank=True)
    u_r = models.CharField(max_length=10, null=True, blank=True)  # Urban/Rural
    module_name = models.CharField(max_length=100, null=True, blank=True)
    module_number = models.CharField(max_length=50, null=True, blank=True)
    activity_type = models.CharField(max_length=50, null=True, blank=True)
    
    def __str__(self):
        client_name = self.client.name if self.client else "Unknown Client"
        return f"{self.session_number} - {client_name} - {self.date}"


class SessionParticipant(models.Model):
    session = models.ForeignKey(Session, on_delete=models.CASCADE)
    participant = models.ForeignKey(Participant, on_delete=models.CASCADE)
    signature = models.CharField(max_length=100, blank=True, null=True)
    module_name = models.CharField(max_length=200, blank=True, null=True)
    module_number = models.CharField(max_length=50, blank=True, null=True)
    
    
    def __str__(self):
        module_info = f" - {self.module_name}" if self.module_name else ""
        return f"{self.session.session_number} - {self.participant.name} {self.participant.surname}{module_info}"