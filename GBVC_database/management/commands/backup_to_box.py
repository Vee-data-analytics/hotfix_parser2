"""
Django management command to backup SQLite database to Box.
Uses requests directly - no boxsdk required.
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
        parser.add_argument('--include-media', action='store_true', help='Include media files')
        parser.add_argument('--dry-run', action='store_true', help='Show what would be backed up')
        parser.add_argument('--local-only', action='store_true', help='Skip Box upload')
        parser.add_argument('--folder-id', type=str, default=None, help='Box folder ID')

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('\n' + '='*60))
        self.stdout.write(self.style.NOTICE('📦 GBVC Database Backup'))
        self.stdout.write(self.style.NOTICE('='*60 + '\n'))

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_dir = Path(settings.BASE_DIR) / 'backups'
        backup_dir.mkdir(exist_ok=True)
        
        db_path = self._get_db_path()
        if not db_path:
            raise CommandError('Could not find SQLite database path')
        
        backup_filename = f'gbvc_backup_{timestamp}.sqlite3'
        backup_path = backup_dir / backup_filename
        
        self.stdout.write(f'📂 Source database: {db_path}')
        self.stdout.write(f'📁 Backup location: {backup_path}')
        
        if options['dry_run']:
            self.stdout.write(self.style.WARNING('\n🔍 DRY RUN\n'))
            return
        
        self.stdout.write('\n⏳ Creating database backup...')
        self._create_sqlite_backup(db_path, backup_path)
        
        backup_size = backup_path.stat().st_size / (1024 * 1024)
        self.stdout.write(self.style.SUCCESS(f'✅ Database backup created: {backup_size:.2f} MB'))
        
        media_backup_path = None
        if options['include_media']:
            media_backup_path = self._backup_media(backup_dir, timestamp)
        
        if not options['local_only']:
            self._upload_to_box(backup_path, media_backup_path, options.get('folder_id'))
        
        self.stdout.write(self.style.SUCCESS('\n' + '='*60))
        self.stdout.write(self.style.SUCCESS('✅ BACKUP COMPLETE'))
        self.stdout.write(self.style.SUCCESS('='*60))
        self.stdout.write(f'\n📄 Database backup: {backup_path}\n')

    def _get_db_path(self):
        db_settings = settings.DATABASES.get('default', {})
        if db_settings.get('ENGINE', '').endswith('sqlite3'):
            return Path(db_settings.get('NAME', ''))
        return None

    def _create_sqlite_backup(self, source_path, backup_path):
        source_conn = sqlite3.connect(source_path)
        backup_conn = sqlite3.connect(backup_path)
        try:
            source_conn.backup(backup_conn)
            self.stdout.write('   Using SQLite backup API (safe for concurrent access)')
        finally:
            backup_conn.close()
            source_conn.close()

    def _backup_media(self, backup_dir, timestamp):
        media_root = Path(settings.MEDIA_ROOT)
        if not media_root.exists():
            return None
        self.stdout.write('\n⏳ Creating media backup...')
        media_backup_path = backup_dir / f'gbvc_media_{timestamp}'
        shutil.make_archive(str(media_backup_path), 'zip', media_root)
        return Path(f'{media_backup_path}.zip')

    def _upload_to_box(self, db_backup_path, media_backup_path=None, folder_id=None):
        import requests
        
        developer_token = getattr(settings, 'BOX_DEVELOPER_TOKEN', None) or os.environ.get('BOX_DEVELOPER_TOKEN')
        target_folder_id = folder_id or getattr(settings, 'BOX_BACKUP_FOLDER_ID', None) or os.environ.get('BOX_BACKUP_FOLDER_ID', '0')
        
        if not developer_token:
            self.stdout.write(self.style.ERROR('\n❌ Box token not set.'))
            self.stdout.write('   Run: export BOX_DEVELOPER_TOKEN="your_token"')
            return
        
        headers = {'Authorization': f'Bearer {developer_token}'}
        self.stdout.write('\n⏳ Connecting to Box...')
        
        try:
            # Verify connection
            user_resp = requests.get('https://api.box.com/2.0/users/me', headers=headers)
            if user_resp.status_code == 401:
                self.stdout.write(self.style.ERROR('\n❌ Invalid/expired token.'))
                return
            user_resp.raise_for_status()
            user = user_resp.json()
            self.stdout.write(f'   Connected as: {user.get("name")} ({user.get("login")})')
            
            # Check folder
            folder_resp = requests.get(f'https://api.box.com/2.0/folders/{target_folder_id}', headers=headers)
            if folder_resp.status_code == 404:
                self.stdout.write(self.style.ERROR(f'\n❌ Folder {target_folder_id} not found.'))
                return
            folder_resp.raise_for_status()
            self.stdout.write(f'   Target folder: {folder_resp.json().get("name")}')
            
            # Upload DB backup
            self.stdout.write(f'\n⏳ Uploading database backup...')
            uploaded = self._upload_file(db_backup_path, target_folder_id, headers)
            if uploaded:
                self.stdout.write(self.style.SUCCESS(f'   ✅ Uploaded: {uploaded.get("name")}'))
            
            # Upload media if exists
            if media_backup_path and media_backup_path.exists():
                self.stdout.write(f'\n⏳ Uploading media backup...')
                uploaded_media = self._upload_file(media_backup_path, target_folder_id, headers)
                if uploaded_media:
                    self.stdout.write(self.style.SUCCESS(f'   ✅ Uploaded: {uploaded_media.get("name")}'))
            
            self.stdout.write(self.style.SUCCESS('\n✅ Box upload complete!'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'\n❌ Upload failed: {str(e)}'))

    def _upload_file(self, file_path, folder_id, headers):
        import requests
        import json
        
        attributes = json.dumps({'name': file_path.name, 'parent': {'id': folder_id}})
        
        with open(file_path, 'rb') as f:
            resp = requests.post(
                'https://upload.box.com/api/2.0/files/content',
                headers=headers,
                files={'attributes': (None, attributes), 'file': (file_path.name, f)}
            )
        
        if resp.status_code == 409:
            # File exists - upload new version
            conflict = resp.json().get('context_info', {}).get('conflicts', {})
            file_id = conflict.get('id')
            if file_id:
                with open(file_path, 'rb') as f:
                    resp = requests.post(
                        f'https://upload.box.com/api/2.0/files/{file_id}/content',
                        headers=headers,
                        files={'file': (file_path.name, f)}
                    )
        
        resp.raise_for_status()
        entries = resp.json().get('entries', [])
        return entries[0] if entries else None
