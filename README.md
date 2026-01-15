# Data Ingestion Pipeline for Training Session Data

This Django application provides a robust data ingestion pipeline for processing and importing training session data from Excel/CSV files into a structured database.

## Models

The system uses the following data models:

* **Client** : Organizations/companies that conduct training sessions
* **Trainer** : Individuals who facilitate training sessions
* **Participant** : Attendees of training sessions with demographic information
* **Session** : A specific training event with session details
* **SessionResponse** : Captures participant responses and feedback for each session

## Data Import Process

The system handles data in the following sequence:

1. Read Excel/CSV files using pandas
2. Standardize column names to handle variations in input files
3. Import data sequentially:
   * Clients
   * Trainers
   * Sessions
   * Participants
   * Session Responses (linking participants to sessions with their answers)

## Key Features

* Robust error handling with transaction management
* Column name standardization to handle variations in input files
* Intelligent participant matching to avoid duplicates
* Date format handling for various input formats
* Django admin integration with ImportExportModelAdmin
* Dry run option to test imports without modifying data

## Usage

### Command Line

```bash
python manage.py import_data /path/to/your/file.xlsx --dry-run
```

Remove the `--dry-run` flag to actually import the data.

### Programmatically

```python
from your_app.import_data import run_import

# Test run without saving
run_import('/path/to/your/file.xlsx', dry_run=True)

# Actual import
run_import('/path/to/your/file.xlsx')
```

### Django Admin

1. Navigate to the Django admin interface
2. Select the model you want to import data for
3. Use the Import button to upload your file
4. Preview the data and confirm the import

## Required Dependencies

* Django
* django-import-export
* pandas
* django-phonenumber-field
* tablib
* openpyxl (for Excel file handling)

## Installation

1. Add the application to your Django project
2. Run migrations: `python manage.py makemigrations` followed by `python manage.py migrate`
3. Install dependencies: `pip install django-import-export pandas openpyxl tablib django-phonenumber-field`

## Best Practices

* 
* 

# data_ingestion_engin
