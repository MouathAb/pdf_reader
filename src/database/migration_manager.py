"""
Migration Manager for Database Schema

Handles database schema migrations and versioning.
"""

import sqlite3
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Callable
import logging
import hashlib

logger = logging.getLogger(__name__)


class Migration:
    """Represents a single database migration."""
    
    def __init__(self, version: int, description: str, 
                 up_sql: str, down_sql: Optional[str] = None):
        """
        Initialize migration.
        
        Args:
            version: Migration version number
            description: Human-readable description
            up_sql: SQL to apply migration
            down_sql: SQL to rollback migration (optional)
        """
        self.version = version
        self.description = description
        self.up_sql = up_sql
        self.down_sql = down_sql
        self.checksum = self._calculate_checksum()
    
    def _calculate_checksum(self) -> str:
        """Calculate checksum of migration SQL."""
        content = f"{self.version}:{self.description}:{self.up_sql}"
        return hashlib.md5(content.encode()).hexdigest()


class MigrationManager:
    """Manages database schema migrations."""
    
    def __init__(self, db_path: str, migrations_dir: Optional[str] = None):
        """
        Initialize migration manager.
        
        Args:
            db_path: Path to SQLite database
            migrations_dir: Directory containing migration files (optional)
        """
        self.db_path = db_path
        self.migrations_dir = Path(migrations_dir) if migrations_dir else None
        self.migrations: List[Migration] = []
        
        # Initialize migrations table
        self._init_migrations_table()
    
    def _init_migrations_table(self):
        """Create migrations tracking table if it doesn't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                description TEXT NOT NULL,
                checksum TEXT NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                execution_time_ms INTEGER
            )
        """)
        
        conn.commit()
        conn.close()
    
    def register_migration(self, migration: Migration):
        """
        Register a migration.
        
        Args:
            migration: Migration to register
        """
        self.migrations.append(migration)
        self.migrations.sort(key=lambda m: m.version)
    
    def load_migrations_from_directory(self):
        """Load migration files from migrations directory."""
        if not self.migrations_dir or not self.migrations_dir.exists():
            logger.warning("Migrations directory not found or not specified")
            return
        
        for migration_file in sorted(self.migrations_dir.glob("*.sql")):
            try:
                # Parse filename: 001_description.sql
                filename = migration_file.stem
                parts = filename.split('_', 1)
                
                if len(parts) != 2:
                    logger.warning(f"Skipping invalid migration filename: {migration_file.name}")
                    continue
                
                version = int(parts[0])
                description = parts[1].replace('_', ' ')
                
                # Read SQL content
                sql_content = migration_file.read_text(encoding='utf-8')
                
                # Split up and down migrations if present
                if '-- DOWN' in sql_content or '-- ROLLBACK' in sql_content:
                    up_sql, down_sql = self._split_up_down(sql_content)
                else:
                    up_sql = sql_content
                    down_sql = None
                
                migration = Migration(version, description, up_sql, down_sql)
                self.register_migration(migration)
                
                logger.info(f"Loaded migration: {version} - {description}")
                
            except Exception as e:
                logger.error(f"Failed to load migration {migration_file.name}: {e}")
    
    def _split_up_down(self, sql_content: str) -> tuple:
        """
        Split SQL content into up and down migrations.
        
        Args:
            sql_content: Full SQL content
            
        Returns:
            Tuple of (up_sql, down_sql)
        """
        if '-- DOWN' in sql_content:
            parts = sql_content.split('-- DOWN', 1)
        elif '-- ROLLBACK' in sql_content:
            parts = sql_content.split('-- ROLLBACK', 1)
        else:
            return sql_content, None
        
        up_sql = parts[0].strip()
        down_sql = parts[1].strip() if len(parts) > 1 else None
        
        return up_sql, down_sql
    
    def get_current_version(self) -> int:
        """
        Get current database schema version.
        
        Returns:
            Current version number (0 if no migrations applied)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT MAX(version) FROM schema_migrations")
        result = cursor.fetchone()
        
        conn.close()
        
        return result[0] if result[0] is not None else 0
    
    def get_pending_migrations(self) -> List[Migration]:
        """
        Get list of pending migrations.
        
        Returns:
            List of migrations not yet applied
        """
        current_version = self.get_current_version()
        
        pending = [m for m in self.migrations if m.version > current_version]
        return pending
    
    def get_applied_migrations(self) -> List[Dict]:
        """
        Get list of applied migrations.
        
        Returns:
            List of migration records from database
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT version, description, checksum, applied_at, execution_time_ms
            FROM schema_migrations
            ORDER BY version
        """)
        
        migrations = [dict(row) for row in cursor.fetchall()]
        
        conn.close()
        
        return migrations
    
    def migrate(self, target_version: Optional[int] = None, 
                dry_run: bool = False) -> bool:
        """
        Apply pending migrations.
        
        Args:
            target_version: Migrate to specific version (None = latest)
            dry_run: If True, don't actually apply migrations
            
        Returns:
            True if successful, False otherwise
        """
        current_version = self.get_current_version()
        
        # Determine target version
        if target_version is None:
            if not self.migrations:
                logger.info("No migrations to apply")
                return True
            target_version = max(m.version for m in self.migrations)
        
        # Get migrations to apply
        migrations_to_apply = [
            m for m in self.migrations 
            if current_version < m.version <= target_version
        ]
        
        if not migrations_to_apply:
            logger.info(f"Database already at version {current_version}")
            return True
        
        logger.info(f"Migrating from version {current_version} to {target_version}")
        logger.info(f"Will apply {len(migrations_to_apply)} migrations")
        
        if dry_run:
            logger.info("DRY RUN - No changes will be made")
            for migration in migrations_to_apply:
                logger.info(f"  Would apply: {migration.version} - {migration.description}")
            return True
        
        # Apply migrations
        conn = sqlite3.connect(self.db_path)
        
        for migration in migrations_to_apply:
            try:
                start_time = datetime.now()
                
                logger.info(f"Applying migration {migration.version}: {migration.description}")
                
                # Execute migration SQL
                conn.executescript(migration.up_sql)
                
                # Calculate execution time
                execution_time = int((datetime.now() - start_time).total_seconds() * 1000)
                
                # Record migration
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO schema_migrations 
                    (version, description, checksum, execution_time_ms)
                    VALUES (?, ?, ?, ?)
                """, (migration.version, migration.description, 
                      migration.checksum, execution_time))
                
                conn.commit()
                
                logger.info(f"Migration {migration.version} applied successfully "
                          f"({execution_time}ms)")
                
            except Exception as e:
                logger.error(f"Migration {migration.version} failed: {e}")
                conn.rollback()
                conn.close()
                return False
        
        conn.close()
        
        logger.info(f"Successfully migrated to version {target_version}")
        return True
    
    def rollback(self, target_version: Optional[int] = None,
                 steps: int = 1) -> bool:
        """
        Rollback migrations.
        
        Args:
            target_version: Rollback to specific version
            steps: Number of migrations to rollback (if target_version not specified)
            
        Returns:
            True if successful, False otherwise
        """
        current_version = self.get_current_version()
        
        if current_version == 0:
            logger.info("No migrations to rollback")
            return True
        
        # Determine target version
        if target_version is None:
            target_version = max(0, current_version - steps)
        
        if target_version >= current_version:
            logger.error("Target version must be less than current version")
            return False
        
        # Get migrations to rollback (in reverse order)
        migrations_to_rollback = [
            m for m in reversed(self.migrations)
            if target_version < m.version <= current_version
        ]
        
        if not migrations_to_rollback:
            logger.info(f"Already at version {current_version}")
            return True
        
        logger.info(f"Rolling back from version {current_version} to {target_version}")
        
        # Check all migrations have down SQL
        for migration in migrations_to_rollback:
            if not migration.down_sql:
                logger.error(f"Migration {migration.version} has no rollback SQL")
                return False
        
        # Rollback migrations
        conn = sqlite3.connect(self.db_path)
        
        for migration in migrations_to_rollback:
            try:
                logger.info(f"Rolling back migration {migration.version}: {migration.description}")
                
                # Execute rollback SQL
                conn.executescript(migration.down_sql)
                
                # Remove migration record
                cursor = conn.cursor()
                cursor.execute(
                    "DELETE FROM schema_migrations WHERE version = ?",
                    (migration.version,)
                )
                
                conn.commit()
                
                logger.info(f"Migration {migration.version} rolled back successfully")
                
            except Exception as e:
                logger.error(f"Rollback of migration {migration.version} failed: {e}")
                conn.rollback()
                conn.close()
                return False
        
        conn.close()
        
        logger.info(f"Successfully rolled back to version {target_version}")
        return True
    
    def verify_migrations(self) -> bool:
        """
        Verify applied migrations match expected checksums.
        
        Returns:
            True if all migrations verify successfully
        """
        logger.info("Verifying migrations...")
        
        applied = self.get_applied_migrations()
        all_valid = True
        
        for applied_migration in applied:
            version = applied_migration['version']
            stored_checksum = applied_migration['checksum']
            
            # Find corresponding migration
            migration = next((m for m in self.migrations if m.version == version), None)
            
            if not migration:
                logger.warning(f"Migration {version} applied but not found in codebase")
                all_valid = False
                continue
            
            if migration.checksum != stored_checksum:
                logger.error(f"Migration {version} checksum mismatch!")
                logger.error(f"  Expected: {migration.checksum}")
                logger.error(f"  Got: {stored_checksum}")
                all_valid = False
            else:
                logger.debug(f"Migration {version} verified")
        
        if all_valid:
            logger.info("All migrations verified successfully")
        else:
            logger.error("Migration verification failed")
        
        return all_valid
    
    def get_migration_status(self) -> Dict:
        """
        Get detailed migration status.
        
        Returns:
            Dictionary with migration status information
        """
        current_version = self.get_current_version()
        pending = self.get_pending_migrations()
        applied = self.get_applied_migrations()
        
        return {
            'current_version': current_version,
            'latest_version': max((m.version for m in self.migrations), default=0),
            'pending_count': len(pending),
            'applied_count': len(applied),
            'pending_migrations': [
                {'version': m.version, 'description': m.description}
                for m in pending
            ],
            'applied_migrations': applied,
            'is_up_to_date': len(pending) == 0
        }
    
    def create_migration_file(self, description: str, 
                             up_sql: str, down_sql: Optional[str] = None) -> Path:
        """
        Create a new migration file.
        
        Args:
            description: Migration description
            up_sql: SQL to apply migration
            down_sql: SQL to rollback migration (optional)
            
        Returns:
            Path to created migration file
        """
        if not self.migrations_dir:
            raise ValueError("Migrations directory not configured")
        
        self.migrations_dir.mkdir(parents=True, exist_ok=True)
        
        # Determine next version number
        current_version = self.get_current_version()
        next_version = current_version + 1
        
        # Create filename
        clean_description = description.lower().replace(' ', '_')
        filename = f"{next_version:03d}_{clean_description}.sql"
        filepath = self.migrations_dir / filename
        
        # Create file content
        content = f"""-- Migration: {description}
-- Version: {next_version}
-- Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

-- UP
{up_sql}
"""
        
        if down_sql:
            content += f"""
-- DOWN
{down_sql}
"""
        
        filepath.write_text(content, encoding='utf-8')
        
        logger.info(f"Created migration file: {filename}")
        
        return filepath
