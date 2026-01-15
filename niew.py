import csv


with open("cfe_registration_data_participant_worked_on.csv", newline='') as f:
    reader = csv.DictReader(f)
    print(reader.fieldnames)  # <-- Add this



save_path = "cfe_registration_data_participant_worked_on.csv"


# Question 5: Did you harvest any produce today
harvested_today = models.BooleanField(default=False, help_text="Did you harvest any produce today?")
# Question 8: Were there any pests or diseases observed
pests_observed = models.BooleanField(default=False, help_text="Were any pests observed?")
 # Question 12: Did you sell or distribute any produce today
sold_produce_today = models.BooleanField(default=False, help_text="Did you sell any produce today?")
