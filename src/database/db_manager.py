"""Database manager for PDF Organizer application."""

import sqlite3
import os
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages SQLite database connections and operations."""
    
    def __init__(self, db_path: str = "data/database.db"):
        """Initialize database manager.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None
        
        # Create data directory if it doesn't exist
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        # Initialize database
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize database with schema if it doesn't exist."""
        self.connect()
        
        # Read and execute schema
        schema_path = Path(__file__).parent / "schema.sql"
        with open(schema_path, 'r', encoding='utf-8') as f:
            schema = f.read()
        
        self.conn.executescript(schema)
        self.conn.commit()
        logger.info(f"Database initialized at {self.db_path}")
    
    def connect(self):
        """Establish database connection."""
        if self.conn is None:
            self.conn = sqlite3.connect(
                self.db_path,
                check_same_thread=False,
                timeout=30.0
            )
            self.conn.row_factory = sqlite3.Row
            # Enable foreign keys
            self.conn.execute("PRAGMA foreign_keys = ON")
            # Enable WAL mode for better concurrency
            self.conn.execute("PRAGMA journal_mode = WAL")
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            self.conn = None
    
    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a query.
        
        Args:
            query: SQL query
            params: Query parameters
            
        Returns:
            Cursor object
        """
        self.connect()
        return self.conn.execute(query, params)
    
    def executemany(self, query: str, params_list: List[tuple]) -> sqlite3.Cursor:
        """Execute a query multiple times.
        
        Args:
            query: SQL query
            params_list: List of parameter tuples
            
        Returns:
            Cursor object
        """
        self.connect()
        return self.conn.executemany(query, params_list)
    
    def commit(self):
        """Commit current transaction."""
        if self.conn:
            self.conn.commit()
    
    def rollback(self):
        """Rollback current transaction."""
        if self.conn:
            self.conn.rollback()
    
    # PDF operations
    
    def insert_pdf(self, pdf_data: Dict[str, Any]) -> int:
        """Insert a new PDF record.
        
        Args:
            pdf_data: Dictionary containing PDF metadata
            
        Returns:
            ID of inserted PDF
        """
        query = """
            INSERT INTO pdfs (
                path, filename, size_bytes, page_count,
                title, author, subject, keywords,
                creation_date, modification_date,
                extracted_text, text_length,
                thumbnail_path, last_modified,
                extraction_status, error_message
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        params = (
            pdf_data.get('path'),
            pdf_data.get('filename'),
            pdf_data.get('size_bytes'),
            pdf_data.get('page_count'),
            pdf_data.get('title'),
            pdf_data.get('author'),
            pdf_data.get('subject'),
            pdf_data.get('keywords'),
            pdf_data.get('creation_date'),
            pdf_data.get('modification_date'),
            pdf_data.get('extracted_text'),
            pdf_data.get('text_length'),
            pdf_data.get('thumbnail_path'),
            pdf_data.get('last_modified'),
            pdf_data.get('extraction_status', 'pending'),
            pdf_data.get('error_message')
        )
        
        cursor = self.execute(query, params)
        self.commit()
        return cursor.lastrowid
    
    def update_pdf(self, pdf_id: int, pdf_data: Dict[str, Any]):
        """Update PDF record.
        
        Args:
            pdf_id: PDF ID
            pdf_data: Dictionary containing fields to update
        """
        fields = []
        values = []
        
        for key, value in pdf_data.items():
            fields.append(f"{key} = ?")
            values.append(value)
        
        values.append(pdf_id)
        query = f"UPDATE pdfs SET {', '.join(fields)} WHERE id = ?"
        
        self.execute(query, tuple(values))
        self.commit()
    
    def get_pdf_by_id(self, pdf_id: int) -> Optional[Dict[str, Any]]:
        """Get PDF by ID.
        
        Args:
            pdf_id: PDF ID
            
        Returns:
            PDF data dictionary or None
        """
        cursor = self.execute(
            "SELECT * FROM pdfs_with_classification WHERE id = ?",
            (pdf_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_pdf_by_path(self, path: str) -> Optional[Dict[str, Any]]:
        """Get PDF by file path.
        
        Args:
            path: File path
            
        Returns:
            PDF data dictionary or None
        """
        cursor = self.execute(
            "SELECT * FROM pdfs WHERE path = ?",
            (path,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_all_pdfs(self, limit: int = None, offset: int = 0) -> List[Dict[str, Any]]:
        """Get all PDFs.
        
        Args:
            limit: Maximum number of results
            offset: Number of results to skip
            
        Returns:
            List of PDF dictionaries
        """
        query = "SELECT * FROM pdfs_with_classification ORDER BY indexed_at DESC"
        
        if limit:
            query += f" LIMIT {limit} OFFSET {offset}"
        
        cursor = self.execute(query)
        return [dict(row) for row in cursor.fetchall()]
    
    def delete_pdf(self, pdf_id: int):
        """Delete PDF and all related data.
        
        Args:
            pdf_id: PDF ID
        """
        self.execute("DELETE FROM pdfs WHERE id = ?", (pdf_id,))
        self.commit()
    
    # Classification operations
    
    def insert_classification(self, pdf_id: int, subject: str, 
                            confidence: float, method: str = 'tfidf'):
        """Insert classification for a PDF.
        
        Args:
            pdf_id: PDF ID
            subject: Subject/category name
            confidence: Confidence score (0-1)
            method: Classification method used
        """
        self.execute(
            """
            INSERT INTO classifications (pdf_id, subject, confidence, method)
            VALUES (?, ?, ?, ?)
            """,
            (pdf_id, subject, confidence, method)
        )
        self.commit()
    
    def get_pdfs_by_subject(self, subject: str) -> List[Dict[str, Any]]:
        """Get all PDFs in a subject.
        
        Args:
            subject: Subject name
            
        Returns:
            List of PDF dictionaries
        """
        cursor = self.execute(
            """
            SELECT p.*, c.confidence
            FROM pdfs p
            JOIN classifications c ON p.id = c.pdf_id
            WHERE c.subject = ?
            ORDER BY c.confidence DESC
            """,
            (subject,)
        )
        return [dict(row) for row in cursor.fetchall()]
    
    def get_subject_counts(self) -> Dict[str, int]:
        """Get count of PDFs per subject.
        
        Returns:
            Dictionary mapping subject to count
        """
        cursor = self.execute(
            """
            SELECT subject, COUNT(DISTINCT pdf_id) as count
            FROM classifications
            GROUP BY subject
            ORDER BY count DESC
            """
        )
        return {row['subject']: row['count'] for row in cursor.fetchall()}
    
    # Search operations
    
    def search_pdfs(self, query: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Full-text search for PDFs.
        
        Args:
            query: Search query
            limit: Maximum results
            
        Returns:
            List of matching PDF dictionaries with relevance score
        """
        # FTS5 search
        cursor = self.execute(
            """
            SELECT 
                p.*,
                fts.rank AS relevance_score,
                snippet(pdfs_fts, 4, '<mark>', '</mark>', '...', 32) AS snippet
            FROM pdfs_fts fts
            JOIN pdfs p ON fts.pdf_id = p.id
            WHERE pdfs_fts MATCH ?
            ORDER BY fts.rank
            LIMIT ?
            """,
            (query, limit)
        )
        
        results = [dict(row) for row in cursor.fetchall()]
        
        # Log search
        self.execute(
            "INSERT INTO search_history (query, results_count) VALUES (?, ?)",
            (query, len(results))
        )
        self.commit()
        
        return results
    
    # Statistics operations
    
    def log_event(self, pdf_id: int, event_type: str, 
                  duration_seconds: int = None, metadata: str = None):
        """Log a usage event.
        
        Args:
            pdf_id: PDF ID
            event_type: Type of event (open, read, search_result)
            duration_seconds: Duration for read events
            metadata: Additional JSON metadata
        """
        self.execute(
            """
            INSERT INTO usage_stats 
            (pdf_id, event_type, duration_seconds, metadata)
            VALUES (?, ?, ?, ?)
            """,
            (pdf_id, event_type, duration_seconds, metadata)
        )
        self.commit()
    
    def get_pdf_stats(self, pdf_id: int) -> Dict[str, Any]:
        """Get statistics for a PDF.
        
        Args:
            pdf_id: PDF ID
            
        Returns:
            Dictionary with statistics
        """
        cursor = self.execute(
            "SELECT * FROM pdf_stats_summary WHERE id = ?",
            (pdf_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else {}
    
    def get_most_opened_pdfs(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most opened PDFs.
        
        Args:
            limit: Number of results
            
        Returns:
            List of PDF dictionaries with open counts
        """
        cursor = self.execute(
            """
            SELECT * FROM pdf_stats_summary
            WHERE open_count > 0
            ORDER BY open_count DESC
            LIMIT ?
            """,
            (limit,)
        )
        return [dict(row) for row in cursor.fetchall()]
    
    def get_most_read_pdfs(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most read PDFs (by time spent).
        
        Args:
            limit: Number of results
            
        Returns:
            List of PDF dictionaries with read time
        """
        cursor = self.execute(
            """
            SELECT * FROM pdf_stats_summary
            WHERE total_read_seconds > 0
            ORDER BY total_read_seconds DESC
            LIMIT ?
            """,
            (limit,)
        )
        return [dict(row) for row in cursor.fetchall()]
    
    def get_most_referenced_pdfs(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most referenced PDFs (appearing in searches).
        
        Args:
            limit: Number of results
            
        Returns:
            List of PDF dictionaries with reference counts
        """
        cursor = self.execute(
            f"SELECT * FROM most_referenced_pdfs LIMIT ?",
            (limit,)
        )
        return [dict(row) for row in cursor.fetchall()]
    
    # Starred PDFs operations
    
    def star_pdf(self, pdf_id: int, notes: str = None):
        """Star/favorite a PDF.
        
        Args:
            pdf_id: PDF ID
            notes: Optional notes
        """
        self.execute(
            "INSERT OR REPLACE INTO starred_pdfs (pdf_id, notes) VALUES (?, ?)",
            (pdf_id, notes)
        )
        self.commit()
    
    def unstar_pdf(self, pdf_id: int):
        """Remove star from PDF.
        
        Args:
            pdf_id: PDF ID
        """
        self.execute("DELETE FROM starred_pdfs WHERE pdf_id = ?", (pdf_id,))
        self.commit()
    
    def get_starred_pdfs(self) -> List[Dict[str, Any]]:
        """Get all starred PDFs.
        
        Returns:
            List of starred PDF dictionaries
        """
        cursor = self.execute(
            """
            SELECT p.*, sp.notes, sp.starred_at
            FROM starred_pdfs sp
            JOIN pdfs p ON sp.pdf_id = p.id
            ORDER BY sp.starred_at DESC
            """
        )
        return [dict(row) for row in cursor.fetchall()]
    
    def is_starred(self, pdf_id: int) -> bool:
        """Check if PDF is starred.
        
        Args:
            pdf_id: PDF ID
            
        Returns:
            True if starred, False otherwise
        """
        cursor = self.execute(
            "SELECT 1 FROM starred_pdfs WHERE pdf_id = ?",
            (pdf_id,)
        )
        return cursor.fetchone() is not None
    
    # Settings operations
    
    def get_setting(self, key: str) -> Optional[str]:
        """Get application setting.
        
        Args:
            key: Setting key
            
        Returns:
            Setting value or None
        """
        cursor = self.execute(
            "SELECT value FROM app_settings WHERE key = ?",
            (key,)
        )
        row = cursor.fetchone()
        return row['value'] if row else None
    
    def set_setting(self, key: str, value: str):
        """Set application setting.
        
        Args:
            key: Setting key
            value: Setting value
        """
        self.execute(
            """
            INSERT OR REPLACE INTO app_settings (key, value, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            """,
            (key, value)
        )
        self.commit()
    
    # Utility operations
    
    def get_database_stats(self) -> Dict[str, int]:
        """Get database statistics.
        
        Returns:
            Dictionary with counts
        """
        stats = {}
        
        stats['total_pdfs'] = self.execute(
            "SELECT COUNT(*) as count FROM pdfs"
        ).fetchone()['count']
        
        stats['indexed_pdfs'] = self.execute(
            "SELECT COUNT(*) as count FROM pdfs WHERE extraction_status = 'completed'"
        ).fetchone()['count']
        
        stats['total_pages'] = self.execute(
            "SELECT SUM(page_count) as total FROM pdfs"
        ).fetchone()['total'] or 0
        
        stats['total_size_mb'] = round(
            (self.execute(
                "SELECT SUM(size_bytes) as total FROM pdfs"
            ).fetchone()['total'] or 0) / (1024 * 1024),
            2
        )
        
        stats['subjects_count'] = self.execute(
            "SELECT COUNT(DISTINCT subject) as count FROM classifications"
        ).fetchone()['count']
        
        return stats
    
    def vacuum(self):
        """Optimize database (VACUUM)."""
        self.conn.execute("VACUUM")
        logger.info("Database vacuumed")    
    # Page and word position operations
    
    def insert_pdf_page(self, pdf_id: int, page_number: int, 
                       text_content: str, word_count: int):
        """Insert page-level text data.
        
        Args:
            pdf_id: PDF ID
            page_number: Page number (1-indexed)
            text_content: Page text content
            word_count: Number of words
        """
        self.execute(
            """
            INSERT OR REPLACE INTO pdf_pages 
            (pdf_id, page_number, text_content, word_count)
            VALUES (?, ?, ?, ?)
            """,
            (pdf_id, page_number, text_content, word_count)
        )
        self.commit()
    
    def insert_word_position(self, pdf_id: int, page_number: int,
                           word: str, position: int, length: int,
                           normalized_word: str):
        """Insert word position for highlighting.
        
        Args:
            pdf_id: PDF ID
            page_number: Page number (1-indexed)
            word: Original word
            position: Character offset in page
            length: Word length
            normalized_word: Normalized word for searching
        """
        self.execute(
            """
            INSERT INTO word_positions 
            (pdf_id, page_number, word, position, length, normalized_word)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (pdf_id, page_number, word, position, length, normalized_word)
        )
    
    def bulk_insert_word_positions(self, positions: List[Tuple]):
        """Bulk insert word positions for performance.
        
        Args:
            positions: List of (pdf_id, page_number, word, position, length, normalized_word)
        """
        self.executemany(
            """
            INSERT INTO word_positions 
            (pdf_id, page_number, word, position, length, normalized_word)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            positions
        )
        self.commit()
    
    def get_word_positions(self, pdf_id: int, 
                          normalized_words: List[str]) -> Dict[int, List[Dict]]:
        """Get word positions for highlighting.
        
        Args:
            pdf_id: PDF ID
            normalized_words: List of normalized words to find
            
        Returns:
            Dict mapping page_number to list of position dicts
        """
        if not normalized_words:
            return {}
        
        # Build query with IN clause
        placeholders = ','.join('?' * len(normalized_words))
        query = f"""
            SELECT page_number, word, position, length
            FROM word_positions
            WHERE pdf_id = ? AND normalized_word IN ({placeholders})
            ORDER BY page_number, position
        """
        
        params = [pdf_id] + normalized_words
        cursor = self.execute(query, tuple(params))
        
        # Group by page number
        positions_by_page = {}
        for row in cursor.fetchall():
            page = row['page_number']
            if page not in positions_by_page:
                positions_by_page[page] = []
            
            positions_by_page[page].append({
                'word': row['word'],
                'position': row['position'],
                'length': row['length']
            })
        
        return positions_by_page
    
    # Search analytics operations
    
    def log_search_event(self, pdf_id: int, query: str, 
                        position_in_results: int, clicked: bool = False):
        """Log search event for analytics.
        
        Args:
            pdf_id: PDF ID
            query: Search query
            position_in_results: Position in search results (0-indexed)
            clicked: Whether user clicked the result
        """
        self.execute(
            """
            INSERT INTO search_events 
            (pdf_id, query, clicked, position_in_results)
            VALUES (?, ?, ?, ?)
            """,
            (pdf_id, query, clicked, position_in_results)
        )
        self.commit()
    
    def log_pdf_interaction(self, pdf_id: int, event_type: str,
                          duration_seconds: int = None):
        """Log PDF interaction for ranking.
        
        Args:
            pdf_id: PDF ID
            event_type: Type of event ('open', 'read', 'star')
            duration_seconds: Duration for read events
        """
        self.execute(
            """
            INSERT INTO pdf_interactions 
            (pdf_id, event_type, duration_seconds)
            VALUES (?, ?, ?)
            """,
            (pdf_id, event_type, duration_seconds)
        )
        self.commit()
    
    def get_interaction_scores(self, pdf_ids: List[int]) -> Dict[int, float]:
        """Get interaction scores for PDFs.
        
        Args:
            pdf_ids: List of PDF IDs
            
        Returns:
            Dict mapping pdf_id to interaction score [0, 1]
        """
        if not pdf_ids:
            return {}
        
        placeholders = ','.join('?' * len(pdf_ids))
        query = f"""
            SELECT 
                pdf_id,
                COUNT(CASE WHEN event_type = 'open' THEN 1 END) as opens,
                SUM(CASE WHEN event_type = 'read' THEN duration_seconds ELSE 0 END) as read_seconds,
                MAX(CASE WHEN event_type = 'star' THEN 1 ELSE 0 END) as is_starred
            FROM pdf_interactions
            WHERE pdf_id IN ({placeholders})
            GROUP BY pdf_id
        """
        
        cursor = self.execute(query, tuple(pdf_ids))
        scores = {}
        
        for row in cursor.fetchall():
            pdf_id = row['pdf_id']
            opens = row['opens']
            read_seconds = row['read_seconds'] or 0
            is_starred = row['is_starred']
            
            # Calculate interaction score
            open_score = min(1.0, opens / 20.0)
            read_score = min(1.0, read_seconds / 3600.0)
            star_score = 1.0 if is_starred else 0.0
            
            score = (0.3 * open_score + 0.4 * read_score + 0.3 * star_score)
            scores[pdf_id] = score
        
        return scores
    
    def get_search_suggestions(self, partial_query: str, 
                              limit: int = 5) -> List[str]:
        """Get search suggestions based on history.
        
        Args:
            partial_query: Partial search query
            limit: Maximum suggestions
            
        Returns:
            List of suggested queries
        """
        suggestions = []
        
        # Recent searches
        cursor = self.execute(
            """
            SELECT DISTINCT query
            FROM search_history
            WHERE query LIKE ? || '%'
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (partial_query, limit)
        )
        suggestions.extend([row['query'] for row in cursor.fetchall()])
        
        # Popular searches
        if len(suggestions) < limit:
            cursor = self.execute(
                """
                SELECT query, COUNT(*) as freq
                FROM search_events
                WHERE query LIKE ? || '%'
                GROUP BY query
                ORDER BY freq DESC
                LIMIT ?
                """,
                (partial_query, limit - len(suggestions))
            )
            suggestions.extend([row['query'] for row in cursor.fetchall()])
        
        # PDF titles
        if len(suggestions) < limit:
            cursor = self.execute(
                """
                SELECT DISTINCT title
                FROM pdfs
                WHERE title LIKE '%' || ? || '%'
                AND title IS NOT NULL
                LIMIT ?
                """,
                (partial_query, limit - len(suggestions))
            )
            suggestions.extend([row['title'] for row in cursor.fetchall()])
        
        return suggestions[:limit]