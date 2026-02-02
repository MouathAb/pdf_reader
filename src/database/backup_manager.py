"""
Backup Manager for Database

Implements automated 3-2-1 backup strategy with compression and verification.
"""

import sqlite3
import gzip
import hashlib
import shutil
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import logging

logger = logging.getLogger(__name__)


class BackupManager:
    """Manages database backup operations."""
    
    def __init__(self, db_path: str, backup_dir: str = "backups"):
        """
        Initialize backup manager.
        
        Args:
            db_path: Path to SQLite database file
            backup_dir: Directory to store backups
        """
        self.db_path = db_path
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Backup configuration
        self.max_daily_backups = 7
        self.max_weekly_backups = 4
        self.max_monthly_backups = 6
        self.compression_enabled = True
    
    def create_backup(self, backup_type: str = "manual") -> Optional[str]:
        """
        Create a new database backup.
        
        Args:
            backup_type: Type of backup ('manual', 'daily', 'weekly', 'monthly')
            
        Returns:
            Path to created backup file or None on failure
        """
        try:
            # Generate backup filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"backup_{backup_type}_{timestamp}.db"
            
            if self.compression_enabled:
                backup_name += ".gz"
            
            backup_path = self.backup_dir / backup_name
            
            # Create backup using SQLite backup API
            logger.info(f"Creating backup: {backup_name}")
            
            source_conn = sqlite3.connect(self.db_path)
            
            if self.compression_enabled:
                # Backup to temporary file, then compress
                temp_path = backup_path.with_suffix('')
                dest_conn = sqlite3.connect(str(temp_path))
                
                source_conn.backup(dest_conn)
                dest_conn.close()
                
                # Compress the backup
                with open(temp_path, 'rb') as f_in:
                    with gzip.open(backup_path, 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
                
                # Remove temporary file
                temp_path.unlink()
            else:
                # Direct backup
                dest_conn = sqlite3.connect(str(backup_path))
                source_conn.backup(dest_conn)
                dest_conn.close()
            
            source_conn.close()
            
            # Calculate checksum
            checksum = self._calculate_checksum(backup_path)
            
            # Create checksum file
            checksum_path = backup_path.with_suffix(backup_path.suffix + '.sha256')
            checksum_path.write_text(f"{checksum}  {backup_path.name}\n")
            
            logger.info(f"Backup created successfully: {backup_path}")
            logger.info(f"Checksum: {checksum}")
            
            # Clean up old backups of this type
            self._cleanup_old_backups(backup_type)
            
            return str(backup_path)
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            return None
    
    def restore_backup(self, backup_path: str, verify: bool = True) -> bool:
        """
        Restore database from backup.
        
        Args:
            backup_path: Path to backup file
            verify: Whether to verify checksum before restore
            
        Returns:
            True if restore successful, False otherwise
        """
        try:
            backup_path = Path(backup_path)
            
            if not backup_path.exists():
                logger.error(f"Backup file not found: {backup_path}")
                return False
            
            # Verify checksum if requested
            if verify:
                if not self.verify_backup(str(backup_path)):
                    logger.error("Backup verification failed")
                    return False
            
            # Create backup of current database before restore
            logger.info("Creating safety backup of current database...")
            safety_backup = self.create_backup("pre_restore")
            
            # Decompress if needed
            is_compressed = backup_path.suffix == '.gz'
            
            if is_compressed:
                # Decompress to temporary file
                temp_path = backup_path.with_suffix('')
                with gzip.open(backup_path, 'rb') as f_in:
                    with open(temp_path, 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
                restore_source = temp_path
            else:
                restore_source = backup_path
            
            # Restore database
            logger.info(f"Restoring database from {backup_path}")
            
            # Close any existing connections
            source_conn = sqlite3.connect(str(restore_source))
            dest_conn = sqlite3.connect(self.db_path)
            
            # Backup from restore source to actual database
            source_conn.backup(dest_conn)
            
            dest_conn.close()
            source_conn.close()
            
            # Clean up temporary file if created
            if is_compressed:
                temp_path.unlink()
            
            logger.info("Database restored successfully")
            return True
            
        except Exception as e:
            logger.error(f"Restore failed: {e}")
            return False
    
    def verify_backup(self, backup_path: str) -> bool:
        """
        Verify backup integrity using checksum.
        
        Args:
            backup_path: Path to backup file
            
        Returns:
            True if verification successful, False otherwise
        """
        try:
            backup_path = Path(backup_path)
            checksum_path = backup_path.with_suffix(backup_path.suffix + '.sha256')
            
            if not checksum_path.exists():
                logger.warning(f"Checksum file not found: {checksum_path}")
                return False
            
            # Read stored checksum
            checksum_line = checksum_path.read_text().strip()
            stored_checksum = checksum_line.split()[0]
            
            # Calculate current checksum
            current_checksum = self._calculate_checksum(backup_path)
            
            if stored_checksum == current_checksum:
                logger.info("Backup verification successful")
                return True
            else:
                logger.error("Checksum mismatch - backup may be corrupted")
                logger.error(f"Expected: {stored_checksum}")
                logger.error(f"Got: {current_checksum}")
                return False
                
        except Exception as e:
            logger.error(f"Verification failed: {e}")
            return False
    
    def list_backups(self, backup_type: Optional[str] = None) -> List[Dict]:
        """
        List available backups.
        
        Args:
            backup_type: Filter by backup type (optional)
            
        Returns:
            List of backup information dictionaries
        """
        backups = []
        
        pattern = "backup_*.db*"
        if backup_type:
            pattern = f"backup_{backup_type}_*.db*"
        
        for backup_file in self.backup_dir.glob(pattern):
            if backup_file.suffix in ['.db', '.gz']:
                # Get file info
                stat = backup_file.stat()
                size = stat.st_size
                created = datetime.fromtimestamp(stat.st_mtime)
                
                # Extract backup type from filename
                parts = backup_file.stem.replace('.db', '').split('_')
                if len(parts) >= 2:
                    btype = parts[1]
                else:
                    btype = "unknown"
                
                # Check if checksum exists
                checksum_path = backup_file.with_suffix(backup_file.suffix + '.sha256')
                has_checksum = checksum_path.exists()
                
                backups.append({
                    'path': str(backup_file),
                    'filename': backup_file.name,
                    'type': btype,
                    'size': size,
                    'size_mb': round(size / 1024 / 1024, 2),
                    'created': created,
                    'compressed': backup_file.suffix == '.gz',
                    'has_checksum': has_checksum
                })
        
        # Sort by creation time (newest first)
        backups.sort(key=lambda x: x['created'], reverse=True)
        
        return backups
    
    def _calculate_checksum(self, file_path: Path) -> str:
        """
        Calculate SHA256 checksum of file.
        
        Args:
            file_path: Path to file
            
        Returns:
            Hex string of checksum
        """
        sha256 = hashlib.sha256()
        
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                sha256.update(chunk)
        
        return sha256.hexdigest()
    
    def _cleanup_old_backups(self, backup_type: str):
        """
        Remove old backups based on retention policy.
        
        Args:
            backup_type: Type of backup to clean up
        """
        # Determine max backups for this type
        if backup_type == "daily":
            max_backups = self.max_daily_backups
        elif backup_type == "weekly":
            max_backups = self.max_weekly_backups
        elif backup_type == "monthly":
            max_backups = self.max_monthly_backups
        else:
            # Don't clean up manual backups automatically
            return
        
        # Get backups of this type
        backups = self.list_backups(backup_type)
        
        # Remove oldest backups if over limit
        if len(backups) > max_backups:
            backups_to_remove = backups[max_backups:]
            
            for backup in backups_to_remove:
                try:
                    backup_path = Path(backup['path'])
                    
                    # Remove backup file
                    backup_path.unlink()
                    logger.info(f"Removed old backup: {backup_path.name}")
                    
                    # Remove checksum file if exists
                    checksum_path = backup_path.with_suffix(backup_path.suffix + '.sha256')
                    if checksum_path.exists():
                        checksum_path.unlink()
                        
                except Exception as e:
                    logger.error(f"Failed to remove old backup {backup['filename']}: {e}")
    
    def get_backup_stats(self) -> Dict:
        """
        Get backup statistics.
        
        Returns:
            Dictionary with backup statistics
        """
        backups = self.list_backups()
        
        if not backups:
            return {
                'total_backups': 0,
                'total_size_mb': 0,
                'oldest_backup': None,
                'newest_backup': None,
                'by_type': {}
            }
        
        total_size = sum(b['size'] for b in backups)
        
        by_type = {}
        for backup in backups:
            btype = backup['type']
            if btype not in by_type:
                by_type[btype] = {'count': 0, 'size_mb': 0}
            by_type[btype]['count'] += 1
            by_type[btype]['size_mb'] += backup['size_mb']
        
        return {
            'total_backups': len(backups),
            'total_size_mb': round(total_size / 1024 / 1024, 2),
            'oldest_backup': backups[-1]['created'],
            'newest_backup': backups[0]['created'],
            'by_type': by_type
        }
    
    def auto_backup(self) -> Optional[str]:
        """
        Create automatic backup based on last backup time.
        
        Returns:
            Path to created backup or None
        """
        backups = self.list_backups()
        
        if not backups:
            # No backups exist, create daily
            return self.create_backup("daily")
        
        last_backup = backups[0]
        last_backup_time = last_backup['created']
        now = datetime.now()
        
        time_diff = now - last_backup_time
        
        # Determine backup type based on time elapsed
        if time_diff >= timedelta(days=30):
            return self.create_backup("monthly")
        elif time_diff >= timedelta(days=7):
            return self.create_backup("weekly")
        elif time_diff >= timedelta(days=1):
            return self.create_backup("daily")
        
        # No backup needed yet
        logger.info(f"No backup needed. Last backup: {last_backup_time}")
        return None
    
    def export_backup(self, backup_path: str, destination: str) -> bool:
        """
        Export backup to external location (3-2-1 strategy).
        
        Args:
            backup_path: Path to backup file
            destination: Destination path
            
        Returns:
            True if export successful
        """
        try:
            backup_path = Path(backup_path)
            destination = Path(destination)
            
            if not backup_path.exists():
                logger.error(f"Backup not found: {backup_path}")
                return False
            
            # Create destination directory if needed
            destination.parent.mkdir(parents=True, exist_ok=True)
            
            # Copy backup file
            shutil.copy2(backup_path, destination)
            
            # Copy checksum file if exists
            checksum_path = backup_path.with_suffix(backup_path.suffix + '.sha256')
            if checksum_path.exists():
                checksum_dest = destination.with_suffix(destination.suffix + '.sha256')
                shutil.copy2(checksum_path, checksum_dest)
            
            logger.info(f"Backup exported to {destination}")
            return True
            
        except Exception as e:
            logger.error(f"Export failed: {e}")
            return False
