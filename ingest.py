import csv
import sqlite3
import uuid
import sys
import os

# Determine database path from CLI argument or environment, default to 'db.sqlite3'
db_path = sys.argv[2] if len(sys.argv) > 2 else os.getenv('DB_PATH', 'db.sqlite3')
conn = sqlite3.connect(db_path)
cur = conn.cursor()

# First, clean up any header rows that may have been imported as data
cur.execute("""
    DELETE FROM cfe_registration_data_participant 
    WHERE learner_no = 'learner_no' OR name = 'name' OR surname = 'surname'
""")

with open("cfe_registration_data_participant_worked_on.csv", newline="") as f:
    reader = csv.DictReader(f, delimiter=';') 
    for row in reader:
        try:
            # Skip if this looks like a header row
            if row['learner_no'] == 'learner_no' or row['name'] == 'name':
                print("Skipping header row")
                continue
                
            # Generate a UUID for each row
            row_uuid = str(uuid.uuid4())
            
            cur.execute("""
                INSERT INTO cfe_registration_data_participant 
                (id, learner_no, name, surname, dob, age, age_group, gender, ethnic_group, income, employment_status, education_level, contact_number)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                row_uuid,  # UUID as first parameter
                row['learner_no'], row['name'], row['surname'], row['dob'], 
                row['age'], row['age_group'], row['gender'], row['ethnic_group'], 
                row['income'], row['employment_status'], row['education_level'], row['contact_number']
            ))
            print(f"Inserted: {row['name']} {row['surname']} with UUID: {row_uuid}")
            
        except sqlite3.IntegrityError as e:
            print(f"Skipping duplicate learner_no: {row['learner_no']} - {e}")
            continue
        except Exception as e:
            print(f"Error inserting row {row['learner_no']}: {e}")
            continue

conn.commit()
conn.close()
print("Import completed successfully!")



fieldsets = (
        ('Pre-training Questions', {
            'fields': ('pre_do_budget', 'pre_need_is', 'pre_snowball_method', 'pre_rule_5030_20', 'pre_currently_saving')
        }),
        ('Post-training Questions', {
            'fields': ('will_begin_budgeting', 'need_is', 'snowball_method', 'rule_5030_20', 'will_begin_saving', 'saving_goal')
        }),
        ('Training Feedback', {
            'fields': ('informative', 'learned_new_skills', 'enjoyed_activities', 'learned_important', 'recommend_likelihood')
        }),
        ('Trainer Feedback', {
            'fields': ('explained_well', 'made_interesting', 'finance_knowledge', 'kept_time', 'understandable_language')
        }),
        ('Additional Comments', {
            'fields': ('comments', 'advisor_topics', 'contact_for_advisor', 'best_contact_time')
        }),
    )