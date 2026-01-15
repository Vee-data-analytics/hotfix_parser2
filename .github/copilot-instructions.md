# Data Ingestion Engine - AI Agent Instructions

## Project Overview

This Django application is a **data ingestion pipeline** for importing training session data from Excel/CSV files into multiple interconnected databases. It handles clients, trainers, participants, sessions, and evaluation responses across several apps: `cfe_registration_data`, `cfe_ppe_data`, `GBVC_database`, and `trainers`.

**Key Philosophy**: Data imports are sequenced (Clients → Trainers → Sessions → Participants → Relationships) to respect database constraints and enable intelligent duplicate detection.

---

## Architecture & Data Flow

### Multi-App Structure
- **`cfe_registration_data`**: Core training session + participant management
- **`cfe_ppe_data`**: Personal Financial Education (budgeting) course data
- **`GBVC_database`**: Production activity tracking (charcoal, biomass, farming)
- **`trainers`**: Trainer profile management
- **`ed_database`, `ed_ppe_database`**: Separate ED program data

### Import Patterns
All imports use **`django-import-export`** with custom `resources.py` that:
1. Override `before_import_row()` for row-level validation/transformation
2. Override `before_save_instance()` to create/match related objects (e.g., auto-creating Clients)
3. Use custom **Widgets** (`ForeignKeyWidget`, `DateWidget`) to handle complex field mappings
4. Implement custom column name mappings (e.g., "FACILITATOR NAME" → `facilitator_name`)

**Key Resource Classes**:
- `CombinedSessionParticipantResource` (cfe_registration_data): Unified resource handling Sessions + Participants in one CSV
- `PPEDataResource` (cfe_ppe_data): Complex multi-model import with evaluation form responses
- `ProductionDataResource` (GBVC_database): Auto-creates Business instances if missing

---

## Critical Developer Workflows

### Running Imports

**Via Django Admin**: 
1. Navigate to any model's admin page
2. Click "Import" button
3. Upload Excel/CSV file
4. Resource's `before_import_row()` validates + transforms data
5. Preview shows parsed rows or is empty if validation fails

**Via Management Command** (preferred for large files):
```bash
python manage.py import_data /path/to/file.xlsx --dry-run --verbose
```
- `--dry-run`: Test without saving
- `--sheet N`: Specify Excel sheet (default: 0)
- `--skip-errors`: Continue on validation failures
- `--optimize-db`: Optimize SQLite for bulk operations (PBIX import tuning)

**SQLite Optimization Settings** (in `main/settings.py`):
- `IMPORT_EXPORT_CHUNK_SIZE = 100`: Batch processing to prevent locks
- `PRAGMA synchronous=NORMAL`: Balance speed/safety for production
- During imports: Disable synchronous, use WAL journal, increase cache to 128MB
- **Important**: Always restore normal settings after bulk import

### Testing Strategy
- Use `--dry-run` before any actual import
- Enable `--verbose` to see column parsing and validation details
- Check admin preview pane—empty preview = validation failures in `before_import_row()`
- If admin preview fails but CLI works: try `DebugParticipantResource` to inspect raw data

---

## Project-Specific Patterns & Conventions

### 1. **Duplicate Detection via Participant Matching**
```python
# In CombinedSessionParticipantResource.before_import_row():
participant = Participant.objects.filter(
    name=row['NAME'], 
    surname=row['SURNAME'], 
    dob=row['DOB']
).first()  # Match by name+surname+DOB if learner_no not available
```
- **Learner Number** (`learner_no`) is the primary key but NOT unique across all participants
- Falls back to matching by **name + surname + DOB**
- If no match found, creates new Participant
- See: `cfe_registration_data/resources.py` line 177+ `before_import_row()`

### 2. **Custom Widget for ForeignKey Auto-Creation**
```python
class BusinessForeignKeyWidget(ForeignKeyWidget):
    def clean(self, value, row=None):
        try:
            return self.get_queryset(value, row).get(**{self.field: value})
        except self.model.DoesNotExist:
            # Auto-create if missing
            return self.model.objects.create(name=value, province=row.get('province'))
```
Used in `GBVC_database/resource.py` and `cfe_registration_data/resources.py`:
- Looks up existing object first
- **Creates missing objects** (e.g., Clients) instead of failing
- Extracts related fields from import row (e.g., province from row)
- **Implication**: Imports can be idempotent and self-healing

### 3. **Column Name Mapping & Standardization**
Resources explicitly map CSV columns to Django fields:
```python
session_number = fields.Field(column_name='SESSIONNUMBER', widget=CharRequiredWidget())
client_name = fields.Field(column_name='CLIENT_NAME', readonly=True)
```
- **Case-insensitive** mapping handled by `column_name` parameter
- **Whitespace handling**: `df.columns = df.columns.str.strip()` in import command
- **Required fields** use `CharRequiredWidget()` to raise ValueError on missing
- See: `cfe_ppe_data/import_ppe_data.py` line 76+ DataFrame column cleaning

### 4. **Complex Multi-Model Imports with Relationships**
`PPEDataResource` in `cfe_ppe_data/resources.py`:
- Single CSV contains Session, Participant, **and** Evaluation data
- Lifecycle:
  1. `before_import()`: Initialize session/participant lookups
  2. `before_import_row()`: Parse and create PPESession + PPEParticipant
  3. `before_save_instance()`: Link Participant to Session via PPEParticipant model
  4. `after_import()`: Print detailed stats (created/updated/errors)
- **Key insight**: Relationships created in `before_save_instance()`, not in model save

### 5. **Transaction Management & Rollback**
```python
with transaction.atomic():
    # Import happens here - auto-rollback on error
    import_result = resource.import_data(dataset, dry_run=dry_run)
```
- `IMPORT_EXPORT_USE_TRANSACTIONS = True` in settings
- All-or-nothing import: one row error = entire import fails
- Use `--skip-errors` to continue, but most workflows use atomic

### 6. **Database Optimization for Imports**
`main/settings.py` includes SQLite tuning:
```python
DATABASES = {
    'default': {
        'OPTIONS': {
            'timeout': 60,
            'init_command': 'PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; ...'
        }
    }
}
```
- **WAL mode**: Enables concurrent reads during writes
- **NORMAL synchronous**: Faster than FULL, acceptable for dev
- **128MB cache**: Reduces disk I/O during bulk operations
- **Timeout 60s**: Handles long lock waits

---

## Critical Integration Points

### Admin Interface Integration
All models use `ImportExportModelAdmin` from `django-import-export`:
- Admin forms display column mappings in import dialog
- Preview uses resource's `get_display_name()` for readable headers
- Import/export buttons in admin list view
- See: `cfe_registration_data/admin.py`

### Date/DateTime Handling
```python
dob = fields.Field(column_name='DOB', widget=DateWidget(format='%Y-%m-%d'))
```
- Explicit format specification prevents ambiguous date parsing
- Widget handles common formats: YYYY-MM-DD, DD/MM/YYYY, etc.
- Validation fails if date unparseable → empty preview

### Phone Number Fields
```python
contact_number = PhoneNumberField(null=True, blank=True)
```
Uses `django-phonenumber-field`:
- Validates international format (includes country code detection)
- Stored in E.164 format in DB
- Import widgets handle various phone formats

### Unique Constraints & Conflict Resolution
**Participant unique constraint** (tricky!):
```python
models.UniqueConstraint(
    fields=['name', 'surname', 'dob', 'contact_number'],
    name='unique_participant_identity',
    condition=Q(learner_no__isnull=True) & Q(dob__isnull=True)  # Only apply if these are null
)
```
- Constraint is **conditional** (only enforced under specific conditions)
- Allows duplicate name+surname if `dob` is missing
- Before modifying, check `cfe_registration_data/migrations/0003_*` for migration history

---

## Common Commands & Patterns

### Command Line Import (Safe)
```bash
# Test import - no data changes
python manage.py import_excel data.xlsx --model combined_session_participant --dry-run --verbose

# Actual import
python manage.py import_excel data.xlsx --model combined_session_participant

# With database optimization
python manage.py import_excel data.xlsx --model ppedata --optimize-db --batch-size=50
```

### Django Shell for Debugging Imports
```python
from cfe_registration_data.resources import CombinedSessionParticipantResource
from tablib import Dataset

resource = CombinedSessionParticipantResource()
dataset = Dataset().load(open('file.csv'), 'csv')
result = resource.import_data(dataset, dry_run=True)
print(result.has_errors())  # Check for validation failures
```

### Checking Import Status
```python
from import_export.models import ImportJob
ImportJob.objects.all().order_by('-created_at')  # Recent imports + errors
```

---

## Common Pitfalls & Solutions

| Issue | Root Cause | Solution |
|-------|-----------|----------|
| Empty preview in admin | Validation errors in `before_import_row()` | Use `--verbose` + CLI import to see actual error messages |
| "InvalidDimensions" error | Column mismatch or data type issue | Check column names in resource match CSV headers exactly; use `--verbose` to inspect parsed data |
| Duplicate imports | Missing learner_no causes re-creation | Populate learner_no or ensure name+surname+dob uniqueness |
| Slow imports (SQLite) | Default synchronous=FULL, no batching | Use `--optimize-db` flag; increase `IMPORT_EXPORT_CHUNK_SIZE` |
| Foreign key errors | Client/Trainer doesn't exist | Ensure auto-creation widget or pre-import those objects |
| Date parsing fails | Ambiguous format or locale issues | Specify explicit format in `DateWidget(format='%d/%m/%Y')` |

---

## File Structure Reference

**Key files for modifications**:
- `cfe_registration_data/resources.py`: Main import logic + column mappings
- `cfe_ppe_data/resources.py`: Complex multi-model import example
- `GBVC_database/resource.py`: Auto-creation widgets example
- `main/settings.py`: Database + import configuration
- `cfe_registration_data/admin.py`: Admin interface setup (ImportExportModelAdmin)

**Less frequently changed**:
- `*/models.py`: Core schema (changes require migrations)
- `cfe_registration_data/import_excel.py`: Management command (relatively stable)

---

## When Adding New Import Features

1. **Add new field to model**: Create Django migration, update resource `fields.Field` mapping
2. **Change column name in CSV**: Update `column_name` parameter in resource (don't rename DB field)
3. **Add validation**: Override `before_import_row()` in resource, raise `ValueError` to skip row
4. **Add auto-creation**: Create custom Widget subclass (see `BusinessForeignKeyWidget`)
5. **Multi-model relationship**: Follow `PPEDataResource` pattern—create related objects in `before_save_instance()`

All changes require updating **both** model AND resource class.
