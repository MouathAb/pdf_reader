"""
Export/Import Manager

Handles data portability through JSON/CSV export and import operations.
"""

import sqlite3
import json
import csv
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Set
import logging

logger = logging.getLogger(__name__)


class ExportImportManager:
    """Manages data export and import operations."""
    
    def __init__(self, db_manager):
        """
        Initialize export/import manager.
        
        Args:
            db_manager: DatabaseManager instance
        """
        self.db = db_manager
    
    def export_to_json(self, output_path: str, 
                      include_analytics: bool = True,
                      include_starred: bool = True) -> bool:
        """
        Export database to JSON format.
        
        Args:
            output_path: Path to output JSON file
            include_analytics: Include analytics data
            include_starred: Include starred PDFs
            
        Returns:
            True if successful, False otherwise
        """
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            logger.info(f"Exporting to JSON: {output_path}")
            
            export_data = {
                'export_date': datetime.now().isoformat(),
                'version': '1.0',
                'pdfs': self._export_pdfs(),
            }
            
            if include_starred:
                export_data['starred'] = self._export_starred()
            
            if include_analytics:
                export_data['analytics'] = self._export_analytics()
            
            # Write JSON file
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Export completed: {len(export_data['pdfs'])} PDFs")
            return True
            
        except Exception as e:
            logger.error(f"Export failed: {e}")
            return False
    
    def import_from_json(self, input_path: str, 
                        merge: bool = False,
                        skip_duplicates: bool = True) -> bool:
        """
        Import data from JSON file.
        
        Args:
            input_path: Path to input JSON file
            merge: If True, merge with existing data; if False, clear first
            skip_duplicates: Skip PDFs that already exist
            
        Returns:
            True if successful, False otherwise
        """
        try:
            input_path = Path(input_path)
            
            if not input_path.exists():
                logger.error(f"Import file not found: {input_path}")
                return False
            
            logger.info(f"Importing from JSON: {input_path}")
            
            # Read JSON file
            with open(input_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            # Validate format
            if 'version' not in import_data or 'pdfs' not in import_data:
                logger.error("Invalid JSON format")
                return False
            
            # Clear existing data if not merging
            if not merge:
                logger.warning("Clearing existing data (merge=False)")
                self._clear_all_data()
            
            # Import PDFs
            imported_count = self._import_pdfs(
                import_data['pdfs'], 
                skip_duplicates=skip_duplicates
            )
            
            # Import starred
            if 'starred' in import_data:
                self._import_starred(import_data['starred'])
            
            # Import analytics
            if 'analytics' in import_data:
                self._import_analytics(import_data['analytics'])
            
            logger.info(f"Import completed: {imported_count} PDFs imported")
            return True
            
        except Exception as e:
            logger.error(f"Import failed: {e}")
            return False
    
    def export_to_csv(self, output_path: str, 
                     fields: Optional[List[str]] = None) -> bool:
        """
        Export PDFs to CSV format.
        
        Args:
            output_path: Path to output CSV file
            fields: List of fields to export (None = all basic fields)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            logger.info(f"Exporting to CSV: {output_path}")
            
            # Default fields
            if fields is None:
                fields = [
                    'id', 'filename', 'file_path', 'file_size',
                    'page_count', 'subject', 'created_at', 'last_opened'
                ]
            
            # Get PDF data
            query = f"SELECT {', '.join(fields)} FROM pdfs ORDER BY id"
            cursor = self.db.execute(query)
            
            # Write CSV
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                
                count = 0
                for row in cursor.fetchall():
                    writer.writerow(dict(zip(fields, row)))
                    count += 1
            
            logger.info(f"CSV export completed: {count} rows")
            return True
            
        except Exception as e:
            logger.error(f"CSV export failed: {e}")
            return False
    
    def import_from_csv(self, input_path: str,
                       skip_duplicates: bool = True) -> bool:
        """
        Import PDFs from CSV format.
        
        Args:
            input_path: Path to input CSV file
            skip_duplicates: Skip PDFs that already exist
            
        Returns:
            True if successful, False otherwise
        """
        try:
            input_path = Path(input_path)
            
            if not input_path.exists():
                logger.error(f"Import file not found: {input_path}")
                return False
            
            logger.info(f"Importing from CSV: {input_path}")
            
            # Get existing file paths if checking duplicates
            existing_paths: Set[str] = set()
            if skip_duplicates:
                cursor = self.db.execute("SELECT file_path FROM pdfs")
                existing_paths = {row[0] for row in cursor.fetchall()}
            
            # Read CSV
            imported_count = 0
            skipped_count = 0
            
            with open(input_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    file_path = row.get('file_path')
                    
                    if skip_duplicates and file_path in existing_paths:
                        skipped_count += 1
                        continue
                    
                    # Insert PDF
                    self.db.execute("""
                        INSERT INTO pdfs 
                        (filename, file_path, file_size, page_count, subject, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        row.get('filename'),
                        file_path,
                        int(row.get('file_size', 0)),
                        int(row.get('page_count', 0)),
                        row.get('subject'),
                        row.get('created_at', datetime.now().isoformat())
                    ))
                    
                    imported_count += 1
            
            self.db.commit()
            
            logger.info(f"CSV import completed: {imported_count} imported, "
                       f"{skipped_count} skipped")
            return True
            
        except Exception as e:
            logger.error(f"CSV import failed: {e}")
            self.db.conn.rollback()
            return False
    
    def _export_pdfs(self) -> List[Dict]:
        """Export all PDFs."""
        query = """
            SELECT 
                id, filename, file_path, file_size, page_count,
                subject, created_at, last_opened
            FROM pdfs
            ORDER BY id
        """
        
        cursor = self.db.execute(query)
        pdfs = []
        
        for row in cursor.fetchall():
            pdfs.append({
                'id': row[0],
                'filename': row[1],
                'file_path': row[2],
                'file_size': row[3],
                'page_count': row[4],
                'subject': row[5],
                'created_at': row[6],
                'last_opened': row[7]
            })
        
        return pdfs
    
    def _export_starred(self) -> List[Dict]:
        """Export starred PDFs."""
        query = """
            SELECT 
                pdf_id, importance, starred_at
            FROM starred_pdfs
            ORDER BY pdf_id
        """
        
        cursor = self.db.execute(query)
        starred = []
        
        for row in cursor.fetchall():
            starred.append({
                'pdf_id': row[0],
                'importance': row[1],
                'starred_at': row[2]
            })
        
        return starred
    
    def _export_analytics(self) -> Dict:
        """Export analytics data."""
        analytics = {}
        
        # Export reading sessions
        cursor = self.db.execute("""
            SELECT pdf_id, start_time, end_time, duration_seconds
            FROM reading_sessions
            ORDER BY start_time DESC
            LIMIT 1000
        """)
        
        analytics['reading_sessions'] = [
            {
                'pdf_id': row[0],
                'start_time': row[1],
                'end_time': row[2],
                'duration_seconds': row[3]
            }
            for row in cursor.fetchall()
        ]
        
        # Export usage stats
        cursor = self.db.execute("""
            SELECT pdf_id, open_count, total_time_seconds, last_opened
            FROM usage_stats
            ORDER BY pdf_id
        """)
        
        analytics['usage_stats'] = [
            {
                'pdf_id': row[0],
                'open_count': row[1],
                'total_time_seconds': row[2],
                'last_opened': row[3]
            }
            for row in cursor.fetchall()
        ]
        
        return analytics
    
    def _import_pdfs(self, pdfs: List[Dict], 
                    skip_duplicates: bool = True) -> int:
        """Import PDFs."""
        # Get existing file paths
        existing_paths: Set[str] = set()
        if skip_duplicates:
            cursor = self.db.execute("SELECT file_path FROM pdfs")
            existing_paths = {row[0] for row in cursor.fetchall()}
        
        imported_count = 0
        
        for pdf in pdfs:
            file_path = pdf.get('file_path')
            
            if skip_duplicates and file_path in existing_paths:
                continue
            
            try:
                self.db.execute("""
                    INSERT INTO pdfs 
                    (filename, file_path, file_size, page_count, subject, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    pdf.get('filename'),
                    file_path,
                    pdf.get('file_size', 0),
                    pdf.get('page_count', 0),
                    pdf.get('subject'),
                    pdf.get('created_at', datetime.now().isoformat())
                ))
                
                imported_count += 1
                
            except Exception as e:
                logger.warning(f"Failed to import PDF {pdf.get('filename')}: {e}")
        
        self.db.commit()
        return imported_count
    
    def _import_starred(self, starred: List[Dict]):
        """Import starred PDFs."""
        for star in starred:
            try:
                self.db.execute("""
                    INSERT OR REPLACE INTO starred_pdfs 
                    (pdf_id, importance, starred_at)
                    VALUES (?, ?, ?)
                """, (
                    star.get('pdf_id'),
                    star.get('importance', 3),
                    star.get('starred_at', datetime.now().isoformat())
                ))
            except Exception as e:
                logger.warning(f"Failed to import starred PDF: {e}")
        
        self.db.commit()
    
    def _import_analytics(self, analytics: Dict):
        """Import analytics data."""
        # Import usage stats
        if 'usage_stats' in analytics:
            for stat in analytics['usage_stats']:
                try:
                    self.db.execute("""
                        INSERT OR REPLACE INTO usage_stats 
                        (pdf_id, open_count, total_time_seconds, last_opened)
                        VALUES (?, ?, ?, ?)
                    """, (
                        stat.get('pdf_id'),
                        stat.get('open_count', 0),
                        stat.get('total_time_seconds', 0),
                        stat.get('last_opened')
                    ))
                except Exception as e:
                    logger.warning(f"Failed to import usage stat: {e}")
        
        self.db.commit()
    
    def _clear_all_data(self):
        """Clear all data from tables."""
        tables = [
            'reading_sessions',
            'usage_stats',
            'starred_pdfs',
            'pdfs_fts',
            'pdfs'
        ]
        
        for table in tables:
            try:
                self.db.execute(f"DELETE FROM {table}")
            except Exception as e:
                logger.warning(f"Failed to clear table {table}: {e}")
        
        self.db.commit()
    
    def export_library_metadata(self, output_path: str) -> bool:
        """
        Export library metadata summary.
        
        Args:
            output_path: Path to output JSON file
            
        Returns:
            True if successful
        """
        try:
            # Collect metadata
            metadata = {
                'export_date': datetime.now().isoformat(),
                'statistics': self._get_library_statistics(),
                'subjects': self._get_subjects_summary(),
                'top_pdfs': self._get_top_pdfs()
            }
            
            # Write to file
            output_path = Path(output_path)
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Metadata exported to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Metadata export failed: {e}")
            return False
    
    def _get_library_statistics(self) -> Dict:
        """Get library statistics."""
        cursor = self.db.execute("""
            SELECT 
                COUNT(*) as total_pdfs,
                SUM(file_size) as total_size,
                SUM(page_count) as total_pages,
                COUNT(DISTINCT subject) as total_subjects
            FROM pdfs
        """)
        
        row = cursor.fetchone()
        
        return {
            'total_pdfs': row[0] or 0,
            'total_size_mb': round((row[1] or 0) / 1024 / 1024, 2),
            'total_pages': row[2] or 0,
            'total_subjects': row[3] or 0
        }
    
    def _get_subjects_summary(self) -> List[Dict]:
        """Get subjects summary."""
        cursor = self.db.execute("""
            SELECT 
                subject,
                COUNT(*) as pdf_count
            FROM pdfs
            WHERE subject IS NOT NULL
            GROUP BY subject
            ORDER BY pdf_count DESC
        """)
        
        return [
            {'subject': row[0], 'pdf_count': row[1]}
            for row in cursor.fetchall()
        ]
    
    def _get_top_pdfs(self) -> List[Dict]:
        """Get top PDFs by usage."""
        cursor = self.db.execute("""
            SELECT 
                p.id,
                p.filename,
                p.subject,
                COALESCE(u.open_count, 0) as open_count
            FROM pdfs p
            LEFT JOIN usage_stats u ON p.id = u.pdf_id
            ORDER BY open_count DESC
            LIMIT 10
        """)
        
        return [
            {
                'id': row[0],
                'filename': row[1],
                'subject': row[2],
                'open_count': row[3]
            }
            for row in cursor.fetchall()
        ]
    
    def create_archive(self, output_path: str, 
                      older_than_days: Optional[int] = None) -> bool:
        """
        Create an archive of PDFs for backup or removal.
        
        Args:
            output_path: Path to output archive JSON
            older_than_days: Only archive PDFs older than N days
            
        Returns:
            True if successful
        """
        try:
            query = "SELECT * FROM pdfs"
            params = []
            
            if older_than_days:
                query += " WHERE julianday('now') - julianday(created_at) > ?"
                params.append(older_than_days)
            
            cursor = self.db.execute(query, tuple(params))
            
            archive_data = {
                'archive_date': datetime.now().isoformat(),
                'filter': f'older_than_{older_than_days}_days' if older_than_days else 'all',
                'pdfs': [dict(row) for row in cursor.fetchall()]
            }
            
            output_path = Path(output_path)
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(archive_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Archive created: {len(archive_data['pdfs'])} PDFs")
            return True
            
        except Exception as e:
            logger.error(f"Archive creation failed: {e}")
            return False
