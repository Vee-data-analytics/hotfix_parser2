"""
Django management command to backup SQLite database to Box.

Usage:
    python manage.py backup_to_box
    python manage.py backup_to_box --include-media
    python manage.py backup_to_box --dry-run

Setup:
    1. pip install boxsdk
    2. Create a Box App at https://developer.box.com/
    3. Add credentials to .env or settings.py:
       - BOX_CLIENT_ID
       - BOX_CLIENT_SECRET
       - BOX_DEVELOPER_TOKEN (for testing) or
       - BOX_JWT_CONFIG_PATH (for production)
"""

import os
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings


class Command(BaseCommand):
    help = 'Backup SQLite database to Box cloud storage'

    def add_arguments(self, parser):
        parser.add_argument(
            '--include-media',
            action='store_true',
            help='Include media files in backup',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be backed up without uploading',
        )
        parser.add_argument(
            '--local-only',
            action='store_true',
            help='Create local backup only, skip Box upload',
        )
        parser.add_argument(
            '--folder-id',
            type=str,
            default=None,
            help='Box folder ID to upload to (overrides settings)',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('\n' + '='*60))
        self.stdout.write(self.style.NOTICE('📦 GBVC Database Backup'))
        self.stdout.write(self.style.NOTICE('='*60 + '\n'))

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Create backup directory
        backup_dir = Path(settings.BASE_DIR) / 'backups'
        backup_dir.mkdir(exist_ok=True)
        
        # Database backup
        db_path = self._get_db_path()
        if not db_path:
            raise CommandError('Could not find SQLite database path')
        
        backup_filename = f'gbvc_backup_{timestamp}.sqlite3'
        backup_path = backup_dir / backup_filename
        
        self.stdout.write(f'📂 Source database: {db_path}')
        self.stdout.write(f'📁 Backup location: {backup_path}')
        
        if options['dry_run']:
            self.stdout.write(self.style.WARNING('\n🔍 DRY RUN - No files will be created or uploaded\n'))
            self._show_backup_info(db_path, options['include_media'])
            return
        
        # Create safe backup using SQLite backup API
        self.stdout.write('\n⏳ Creating database backup...')
        self._create_sqlite_backup(db_path, backup_path)
        
        backup_size = backup_path.stat().st_size / (1024 * 1024)  # MB
        self.stdout.write(self.style.SUCCESS(f'✅ Database backup created: {backup_size:.2f} MB'))
        
        # Optional: Create media backup
        media_backup_path = None
        if options['include_media']:
            media_backup_path = self._backup_media(backup_dir, timestamp)
        
        # Upload to Box
        if not options['local_only']:
            self._upload_to_box(
                backup_path, 
                media_backup_path,
                options.get('folder_id')
            )
        else:
            self.stdout.write(self.style.WARNING('\n⚠️  Local only mode - skipping Box upload'))
        
        # Summary
        self.stdout.write(self.style.SUCCESS('\n' + '='*60))
        self.stdout.write(self.style.SUCCESS('✅ BACKUP COMPLETE'))
        self.stdout.write(self.style.SUCCESS('='*60))
        self.stdout.write(f'\n📄 Database backup: {backup_path}')
        if media_backup_path:
            self.stdout.write(f'📁 Media backup: {media_backup_path}')
        self.stdout.write('')

    def _get_db_path(self):
        """Get the SQLite database path from settings."""
        db_settings = settings.DATABASES.get('default', {})
        if db_settings.get('ENGINE', '').endswith('sqlite3'):
            return Path(db_settings.get('NAME', ''))
        return None

    def _create_sqlite_backup(self, source_path, backup_path):
        """Create a safe backup using SQLite's backup API."""
        source_conn = sqlite3.connect(source_path)
        backup_conn = sqlite3.connect(backup_path)
        
        try:
            source_conn.backup(backup_conn)
            self.stdout.write('   Using SQLite backup API (safe for concurrent access)')
        finally:
            backup_conn.close()
            source_conn.close()

    def _backup_media(self, backup_dir, timestamp):
        """Create a zip archive of media files."""
        media_root = Path(settings.MEDIA_ROOT)
        
        if not media_root.exists():
            self.stdout.write(self.style.WARNING('⚠️  Media directory not found, skipping'))
            return None
        
        self.stdout.write('\n⏳ Creating media backup...')
        
        media_backup_name = f'gbvc_media_{timestamp}'
        media_backup_path = backup_dir / media_backup_name
        
        shutil.make_archive(
            str(media_backup_path),
            'zip',
            media_root
        )
        
        media_zip_path = Path(f'{media_backup_path}.zip')
        media_size = media_zip_path.stat().st_size / (1024 * 1024)
        self.stdout.write(self.style.SUCCESS(f'✅ Media backup created: {media_size:.2f} MB'))
        
        return media_zip_path

    def _upload_to_box(self, db_backup_path, media_backup_path=None, folder_id=None):
        """Upload backups to Box using REST API directly (no SDK required)."""
        import requests
        
        # Get Box credentials
        developer_token = getattr(settings, 'BOX_DEVELOPER_TOKEN', None) or os.environ.get('BOX_DEVELOPER_TOKEN')
        target_folder_id = folder_id or getattr(settings, 'BOX_BACKUP_FOLDER_ID', None) or os.environ.get('BOX_BACKUP_FOLDER_ID', '0')
        
        if not developer_token:
            self.stdout.write(self.style.ERROR('\n❌ Box credentials not configured.'))
            self.stdout.write('   Set BOX_DEVELOPER_TOKEN in environment or settings.py')
            self.stdout.write('   Example: export BOX_DEVELOPER_TOKEN="your_token_here"')
            self.stdout.write('   Backup files saved locally only.')
            return
        
        headers = {
            'Authorization': f'Bearer {developer_token}',
        }
        
        self.stdout.write('\n⏳ Connecting to Box...')
        
        try:
            # Verify connection by getting current user
            user_response = requests.get(
                'https://api.box.com/2.0/users/me',
                headers=headers
            )
            
            if user_response.status_code == 401:
                self.stdout.write(self.style.ERROR('\n❌ Invalid or expired Box token.'))
                self.stdout.write('   Generate a new token at: https://developer.box.com/')
                self.stdout.write('   Backup files saved locally only.')
                return
            
            user_response.raise_for_status()
            user_data = user_response.json()
            self.stdout.write(f'   Connected as: {user_data.get("name")} ({user_data.get("login")})')
            
            # Get folder info
            folder_response = requests.get(
                f'https://api.box.com/2.0/folders/{target_folder_id}',
                headers=headers
            )
            
            if folder_response.status_code == 404:
                self.stdout.write(self.style.ERROR(f'\n❌ Folder ID "{target_folder_id}" not found.'))
                self.stdout.write('   Use --folder-id 0 for root folder, or check your folder ID.')
                self.stdout.write('   Backup files saved locally only.')
                return
            
            folder_response.raise_for_status()
            folder_data = folder_response.json()
            self.stdout.write(f'   Target folder: {folder_data.get("name")}')
            
            # Upload database backup
            self.stdout.write(f'\n⏳ Uploading database backup ({db_backup_path.stat().st_size / (1024*1024):.1f} MB)...')
            
            uploaded_db = self._upload_file_to_box(db_backup_path, target_folder_id, headers)
            if uploaded_db:
                self.stdout.write(self.style.SUCCESS(
                    f'   ✅ Uploaded: {uploaded_db.get("name")} (ID: {uploaded_db.get("id")})'
                ))
            
            # Upload media backup if exists
            if media_backup_path and media_backup_path.exists():
                self.stdout.write(f'\n⏳ Uploading media backup ({media_backup_path.stat().st_size / (1024*1024):.1f} MB)...')
                
                uploaded_media = self._upload_file_to_box(media_backup_path, target_folder_id, headers)
                if uploaded_media:
                    self.stdout.write(self.style.SUCCESS(
                        f'   ✅ Uploaded: {uploaded_media.get("name")} (ID: {uploaded_media.get("id")})'
                    ))
            
            self.stdout.write(self.style.SUCCESS('\n✅ Box upload complete!'))
            
        except requests.exceptions.RequestException as e:
            self.stdout.write(self.style.ERROR(f'\n❌ Box upload failed: {str(e)}'))
            self.stdout.write('   Backup files saved locally.')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'\n❌ Unexpected error: {str(e)}'))
            self.stdout.write('   Backup files saved locally.')

    def _upload_file_to_box(self, file_path, folder_id, headers):
        """Upload a single file to Box using the upload API."""
        import requests
        
        upload_url = 'https://upload.box.com/api/2.0/files/content'
        
        # Prepare the multipart form data
        attributes = {
            'name': file_path.name,
            'parent': {'id': folder_id}
        }
        
        with open(file_path, 'rb') as f:
            files = {
                'attributes': (None, str(attributes).replace("'", '"')),
                'file': (file_path.name, f)
            }
            
            response = requests.post(
                upload_url,
                headers=headers,
                files=files
            )
        
        if response.status_code == 409:
            # File already exists - try to upload new version
            self.stdout.write('   File exists, uploading new version...')
            return self._upload_new_version(file_path, response.json(), headers)
        
        response.raise_for_status()
        return response.json().get('entries', [{}])[0]

    def _upload_new_version(self, file_path, conflict_response, headers):
        """Upload a new version of an existing file."""
        import requests
        
        # Get the existing file ID from conflict response
        context_info = conflict_response.get('context_info', {})
        conflicts = context_info.get('conflicts', {})
        existing_file_id = conflicts.get('id')
        
        if not existing_file_id:
            self.stdout.write(self.style.WARNING('   Could not get existing file ID, skipping...'))
            return None
        
        upload_url = f'https://upload.box.com/api/2.0/files/{existing_file_id}/content'
        
        with open(file_path, 'rb') as f:
            files = {
                'file': (file_path.name, f)
            }
            
            response = requests.post(
                upload_url,
                headers=headers,
                files=files
            )
        
        response.raise_for_status()
        return response.json().get('entries', [{}])[0]

    def _show_backup_info(self, db_path, include_media):
        """Show what would be backed up (for dry run)."""
        db_size = Path(db_path).stat().st_size / (1024 * 1024)
        self.stdout.write(f'\n📊 Database: {db_path}')
        self.stdout.write(f'   Size: {db_size:.2f} MB')
        
        # Count records
        from GBVC_database.models import Business, ProductionData
        self.stdout.write(f'\n📈 Database Statistics:')
        self.stdout.write(f'   Businesses: {Business.objects.count()}')
        self.stdout.write(f'   Production Records: {ProductionData.objects.count()}')
        
        if include_media:
            media_root = Path(settings.MEDIA_ROOT)
            if media_root.exists():
                total_size = sum(f.stat().st_size for f in media_root.rglob('*') if f.is_file())
                file_count = sum(1 for f in media_root.rglob('*') if f.is_file())
                self.stdout.write(f'\n📁 Media Files:')
                self.stdout.write(f'   Files: {file_count}')
                self.stdout.write(f'   Size: {total_size / (1024*1024):.2f} MB')