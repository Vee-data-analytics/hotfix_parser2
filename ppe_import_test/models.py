from django.db import models


class Participant(models.Model):
    """
    Model for storing participant information
    """
    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
        ('P', 'Prefer not to say'),
    )
    
    EMPLOYMENT_STATUS_CHOICES = (
        ('employed', 'Employed'),
        ('self_employed', 'Self-employed'),
        ('unemployed', 'Unemployed'),
        ('student', 'Student'),
        ('retired', 'Retired'),
        ('other', 'Other'),
    )

    PROVINCE_CHOICES = (
        ('gauteng', 'Gauteng'),
        ('western_cape', 'Western Cape'),
        ('eastern_cape', 'Eastern Cape'),
        ('northern_cape', 'Northern Cape'),
        ('kwazulu_natal', 'KwaZulu-Natal'),
        ('free_state', 'Free State'),
        ('north_west', 'North West'),
        ('mpumalanga', 'Mpumalanga'),
        ('limpopo', 'Limpopo'),
    )

    CITIZEN_CHOICES = (
        ('yes', 'Yes'),
        ('no', 'No'),
    )

    first_name = models.CharField(max_length=100)
    surname = models.CharField(max_length=100)
    email = models.EmailField(blank=True, null=True)
    contact_number = models.CharField(max_length=20, blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    age = models.PositiveIntegerField(blank=True, null=True)
    ethnicity = models.CharField(max_length=100, blank=True, null=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True, null=True)
    province = models.CharField(max_length=50, choices=PROVINCE_CHOICES, blank=True, null=True)
    monthly_income = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    employment_status = models.CharField(max_length=20, choices=EMPLOYMENT_STATUS_CHOICES, blank=True, null=True)
    south_african_citizen = models.CharField(max_length=3, choices=CITIZEN_CHOICES, blank=True, null=True)
    
    def __str__(self):
        return f"{self.first_name} {self.surname}"

    class Meta:
        verbose_name = "Participant"
        verbose_name_plural = "Participants"


class TrainingSession(models.Model):
    """
    Model for storing training session details
    """
    session_number = models.CharField(max_length=50)
    session_date = models.DateField()
    client_name = models.CharField(max_length=100)
    trainer_name = models.CharField(max_length=100)
    
    def __str__(self):
        return f"Session {self.session_number} on {self.session_date}"
    
    class Meta:
        verbose_name = "Training Session"
        verbose_name_plural = "Training Sessions"


class TrainingResponse(models.Model):
    """
    Model for storing participant responses to training questions and evaluations
    """
    YES_NO_CHOICES = (
        ('yes', 'Yes'),
        ('no', 'No'),
        ('maybe', 'Maybe'),
    )
    
    RATING_CHOICES = (
        (1, '1 - Poor'),
        (2, '2 - Fair'),
        (3, '3 - Good'),
        (4, '4 - Very Good'),
        (5, '5 - Excellent'),
    )

    BUDGET_METHOD_CHOICES = (
        ('pay_off_debt', 'Pay off debt'),
        ('save_money', 'Save money'),
        ('track_expenses', 'Track expenses'),
        ('not_sure', 'Not sure'),
    )

    NEEDS_CHOICES = (
        ('something_you_want', 'Something you want'),
        ('something_you_require', 'Something you require'),
        ('something_you_desire', 'Something you desire'),
        ('not_sure', 'Not sure'),
    )
    
    RULE_CHOICES = (
        ('50_30_20', '50% Needs, 30% Wants, 20% Savings'),
        ('30_50_20', '30% Needs, 50% Wants, 20% Savings'),
        ('20_30_50', '20% Needs, 30% Wants, 50% Savings'),
        ('not_sure', 'Not sure'),
    )
    
    # Foreign Keys
    participant = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name='training_responses')
    session = models.ForeignKey(TrainingSession, on_delete=models.CASCADE, related_name='responses')
    
    # Timestamps
    start_time = models.DateTimeField(blank=True, null=True)
    completion_time = models.DateTimeField(blank=True, null=True)
    
    # Highlighted/Requested Fields
    pre_saving_for_goal = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True, 
                                          verbose_name="Pre-Are you currently saving each month for a goal?")
    
    post_need_definition = models.CharField(max_length=50, choices=NEEDS_CHOICES, blank=True, null=True,
                                         verbose_name="Post-A need is?")
    
    post_snowball_method = models.CharField(max_length=50, choices=BUDGET_METHOD_CHOICES, blank=True, null=True,
                                         verbose_name="Post-The snowball method is a way to?")
    
    post_50_30_20_rule = models.CharField(max_length=50, choices=RULE_CHOICES, blank=True, null=True,
                                       verbose_name="Post-The 50/30/20 Rule represents")
    
    post_begin_saving = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True,
                                      verbose_name="Post-Now that you have attended the training will you begin saving each month for a goal?")
    
    post_saving_purpose = models.TextField(blank=True, null=True,
                                        verbose_name="Post-What will you be saving for?")
    
    # Course Evaluations
    course_informative = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True,
                                        verbose_name="Course eval-Did you find it informative?")
    
    course_new_skills = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True,
                                       verbose_name="Course eval-Did you learn new skills?")
    
    course_enjoyed_activities = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True,
                                              verbose_name="Course eval-Did you enjoy the activities?")
    
    course_important_for_daily_life = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True,
                                                    verbose_name="Course eval-Did you learn anything that will be important in your daily life?")
    
    # Trainer Evaluations
    trainer_recommendation_likelihood = models.PositiveSmallIntegerField(choices=RATING_CHOICES, blank=True, null=True,
                                                                       verbose_name="Trainer eval-How likely are you to recommend this training to your family and friends?")
    
    trainer_explained_well = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True,
                                            verbose_name="Trainer eval-Did they explain things well?")
    
    trainer_made_interesting = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True,
                                              verbose_name="Trainer eval-Did they make the course interesting?")
    
    trainer_knowledge = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True,
                                       verbose_name="Trainer eval-Did they know a lot about finance?")
    
    trainer_punctuality = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True,
                                         verbose_name="Trainer eval-Did they keep to time?")
    
    trainer_language_clarity = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True,
                                              verbose_name="Trainer eval-Did you understand the language they used?")
    
    # Additional Fields that appear in the dataset
    pre_budgeting = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True)
    post_begin_budgeting = models.CharField(max_length=5, choices=YES_NO_CHOICES, blank=True, null=True)
    pre_need_definition = models.CharField(max_length=50, choices=NEEDS_CHOICES, blank=True, null=True)
    pre_snowball_method = models.CharField(max_length=50, choices=BUDGET_METHOD_CHOICES, blank=True, null=True)
    pre_50_30_20_rule = models.CharField(max_length=50, choices=RULE_CHOICES, blank=True, null=True)
    additional_comments = models.TextField(blank=True, null=True)
    advisor_topics = models.TextField(blank=True, null=True)
    advisor_contact_number = models.CharField(max_length=20, blank=True, null=True)
    advisor_contact_time = models.CharField(max_length=100, blank=True, null=True)
    
    def __str__(self):
        return f"Response from {self.participant} - Session {self.session.session_number}"
    
    class Meta:
        verbose_name = "Training Response"
        verbose_name_plural = "Training Responses"