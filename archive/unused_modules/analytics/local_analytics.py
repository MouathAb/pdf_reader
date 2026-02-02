"""
Local Analytics API

Main interface for tracking and querying PDF usage analytics.
Fully offline, no cloud dependencies.
"""

import json
import logging
from typing import List, Dict, Optional
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from .analytics_algorithms import AnalyticsAlgorithms

logger = logging.getLogger(__name__)


class LocalAnalytics:
    """Main analytics interface for PDF tracking and analysis."""
    
    def __init__(self, db_manager, background_workers: int = 2):
        """
        Initialize local analytics system.
        
        Args:
            db_manager: DatabaseManager instance
            background_workers: Number of background processing threads
        """
        self.db = db_manager
        self.algorithms = AnalyticsAlgorithms(db_manager)
        self.executor = ThreadPoolExecutor(max_workers=background_workers)
        
        # Cache for frequently accessed data
        self._cache = {}
        self._cache_ttl = {}
    
    # ===== Tracking Methods =====
    
    def track_open(self, pdf_id: int) -> int:
        """
        Track PDF open event.
        
        Args:
            pdf_id: PDF ID
        
        Returns:
            open_id for tracking session
        """
        cursor = self.db.execute(
            "INSERT INTO pdf_opens (pdf_id) VALUES (?)",
            (pdf_id,)
        )
        self.db.commit()
        
        open_id = cursor.lastrowid
        
        # Invalidate cache
        self._invalidate_cache(['most_opened', 'dashboard'])
        
        logger.info(f"Tracked open for PDF {pdf_id}, open_id={open_id}")
        return open_id
    
    def track_close(self, open_id: int, duration_seconds: int, close_method: str = 'user_close'):
        """
        Track PDF close event.
        
        Args:
            open_id: Open session ID
            duration_seconds: Session duration
            close_method: 'user_close', 'app_close', 'crash'
        """
        self.db.execute(
            """
            UPDATE pdf_opens
            SET session_duration_seconds = ?, close_method = ?
            WHERE id = ?
            """,
            (duration_seconds, close_method, open_id)
        )
        self.db.commit()
        
        logger.info(f"Tracked close for open_id={open_id}, duration={duration_seconds}s")
    
    def track_star(self, pdf_id: int, importance: int = 3, notes: str = ""):
        """
        Star/favorite a PDF.
        
        Args:
            pdf_id: PDF ID
            importance: 1-5 star rating (default 3)
            notes: Optional notes
        """
        self.db.execute(
            """
            INSERT OR REPLACE INTO starred_pdfs
            (pdf_id, importance, notes)
            VALUES (?, ?, ?)
            """,
            (pdf_id, importance, notes)
        )
        self.db.commit()
        
        # Invalidate cache
        self._invalidate_cache(['starred', 'dashboard'])
        
        logger.info(f"Starred PDF {pdf_id} with importance={importance}")
    
    def track_unstar(self, pdf_id: int):
        """
        Remove star from PDF.
        
        Args:
            pdf_id: PDF ID
        """
        self.db.execute(
            "DELETE FROM starred_pdfs WHERE pdf_id = ?",
            (pdf_id,)
        )
        self.db.commit()
        
        # Invalidate cache
        self._invalidate_cache(['starred', 'dashboard'])
        
        logger.info(f"Unstarred PDF {pdf_id}")
    
    def track_reference(self, 
                       source_id: int,
                       target_id: int,
                       ref_type: str,
                       ref_text: str = "",
                       confidence: float = 1.0):
        """
        Manually add a reference between PDFs.
        
        Args:
            source_id: Source PDF ID
            target_id: Target PDF ID
            ref_type: 'citation', 'link', 'keyword', 'manual'
            ref_text: Reference text
            confidence: Confidence score (0.0-1.0)
        """
        self.db.execute(
            """
            INSERT OR IGNORE INTO pdf_references
            (source_pdf_id, target_pdf_id, reference_type, reference_text, confidence)
            VALUES (?, ?, ?, ?, ?)
            """,
            (source_id, target_id, ref_type, ref_text, confidence)
        )
        self.db.commit()
        
        # Invalidate cache
        self._invalidate_cache(['most_referenced', 'dashboard'])
        
        logger.info(f"Added reference: PDF {source_id} -> PDF {target_id} ({ref_type})")
    
    def start_reading_session(self, pdf_id: int) -> int:
        """
        Start a reading session with detailed tracking.
        
        Args:
            pdf_id: PDF ID
        
        Returns:
            session_id for tracking
        """
        cursor = self.db.execute(
            "INSERT INTO reading_sessions (pdf_id) VALUES (?)",
            (pdf_id,)
        )
        self.db.commit()
        
        session_id = cursor.lastrowid
        logger.info(f"Started reading session {session_id} for PDF {pdf_id}")
        return session_id
    
    def end_reading_session(self,
                           session_id: int,
                           duration_seconds: int,
                           pages_viewed: List[int],
                           max_page_reached: int,
                           total_pages: int):
        """
        End reading session with detailed metrics.
        
        Args:
            session_id: Session ID
            duration_seconds: Total duration
            pages_viewed: List of page numbers viewed
            max_page_reached: Highest page number reached
            total_pages: Total pages in PDF
        """
        completion = (max_page_reached / total_pages * 100) if total_pages > 0 else 0
        
        self.db.execute(
            """
            UPDATE reading_sessions
            SET ended_at = CURRENT_TIMESTAMP,
                duration_seconds = ?,
                pages_viewed = ?,
                max_page_reached = ?,
                completion_percentage = ?
            WHERE id = ?
            """,
            (
                duration_seconds,
                json.dumps(pages_viewed),
                max_page_reached,
                completion,
                session_id
            )
        )
        self.db.commit()
        
        logger.info(f"Ended reading session {session_id}, completion={completion:.1f}%")
    
    # ===== Query Methods =====
    
    def get_most_opened(self, 
                       limit: int = 10,
                       time_range: str = 'all',
                       use_cache: bool = True) -> List[Dict]:
        """
        Get most opened PDFs.
        
        Args:
            limit: Number of results
            time_range: 'day', 'week', 'month', 'year', 'all'
            use_cache: Use cached results if available
        
        Returns:
            List of PDFs with open counts
        """
        cache_key = f'most_opened_{time_range}_{limit}'
        
        if use_cache:
            cached = self._get_cached(cache_key, ttl_seconds=300)
            if cached is not None:
                return cached
        
        result = self.algorithms.get_most_opened_pdfs(limit, time_range)
        
        if use_cache:
            self._set_cached(cache_key, result, ttl_seconds=300)
        
        return result
    
    def get_most_referenced(self, 
                           limit: int = 10,
                           reference_type: Optional[str] = None,
                           use_cache: bool = True) -> List[Dict]:
        """
        Get most referenced PDFs.
        
        Args:
            limit: Number of results
            reference_type: Filter by type or None
            use_cache: Use cached results
        
        Returns:
            List of PDFs with reference counts
        """
        cache_key = f'most_referenced_{limit}_{reference_type}'
        
        if use_cache:
            cached = self._get_cached(cache_key, ttl_seconds=600)
            if cached is not None:
                return cached
        
        result = self.algorithms.get_most_referenced_pdfs(limit, reference_type)
        
        if use_cache:
            self._set_cached(cache_key, result, ttl_seconds=600)
        
        return result
    
    def get_starred_pdfs(self) -> List[Dict]:
        """
        Get all starred/favorite PDFs.
        
        Returns:
            List of starred PDFs with metadata
        """
        cursor = self.db.execute("""
            SELECT 
                p.id, p.filename, p.title, p.path,
                sp.starred_at, sp.importance, sp.notes
            FROM starred_pdfs sp
            JOIN pdfs p ON sp.pdf_id = p.id
            ORDER BY sp.importance DESC, sp.starred_at DESC
        """)
        return [dict(row) for row in cursor.fetchall()]
    
    def is_starred(self, pdf_id: int) -> bool:
        """
        Check if PDF is starred.
        
        Args:
            pdf_id: PDF ID
        
        Returns:
            True if starred
        """
        cursor = self.db.execute(
            "SELECT 1 FROM starred_pdfs WHERE pdf_id = ?",
            (pdf_id,)
        )
        return cursor.fetchone() is not None
    
    def get_pdf_analytics(self, pdf_id: int) -> Dict:
        """
        Get complete analytics for a single PDF.
        
        Args:
            pdf_id: PDF ID
        
        Returns:
            Dict with opens, references, similar PDFs, keywords
        """
        return {
            'pdf_id': pdf_id,
            'open_stats': self._get_pdf_open_stats(pdf_id),
            'reference_stats': self._get_pdf_reference_stats(pdf_id),
            'similar_pdfs': self.algorithms.find_similar_pdfs(pdf_id, limit=5),
            'keywords': self._get_pdf_keywords(pdf_id, limit=10),
            'is_starred': self.is_starred(pdf_id),
            'reading_sessions': self._get_reading_sessions(pdf_id)
        }
    
    def get_similar_pdfs(self, pdf_id: int, limit: int = 10) -> List[Dict]:
        """
        Get PDFs similar to given PDF.
        
        Args:
            pdf_id: Reference PDF ID
            limit: Number of results
        
        Returns:
            List of similar PDFs with scores
        """
        return self.algorithms.find_similar_pdfs(pdf_id, limit)
    
    def get_dashboard_data(self, use_cache: bool = True) -> Dict:
        """
        Get all data for analytics dashboard.
        
        Args:
            use_cache: Use cached results
        
        Returns:
            Dict with overview and key metrics
        """
        cache_key = 'dashboard_data'
        
        if use_cache:
            cached = self._get_cached(cache_key, ttl_seconds=180)
            if cached is not None:
                return cached
        
        result = self.algorithms.get_dashboard_data()
        
        if use_cache:
            self._set_cached(cache_key, result, ttl_seconds=180)
        
        return result
    
    # ===== Background Indexing =====
    
    def index_pdf_analytics(self, pdf_id: int, async_mode: bool = True):
        """
        Index PDF for analytics (keywords and references).
        Call this after adding a new PDF.
        
        Args:
            pdf_id: PDF ID
            async_mode: Run in background if True
        """
        if async_mode:
            self.executor.submit(self._index_pdf_task, pdf_id)
            logger.info(f"Scheduled analytics indexing for PDF {pdf_id}")
        else:
            self._index_pdf_task(pdf_id)
    
    def _index_pdf_task(self, pdf_id: int):
        """Background task for PDF indexing."""
        try:
            # Extract keywords
            self.algorithms.extract_and_store_keywords(pdf_id)
            
            # Detect references
            self.algorithms.index_pdf_references(pdf_id)
            
            logger.info(f"Completed analytics indexing for PDF {pdf_id}")
        except Exception as e:
            logger.error(f"Analytics indexing failed for PDF {pdf_id}: {e}")
    
    def reindex_all_pdfs(self, progress_callback=None):
        """
        Re-index all PDFs for analytics.
        
        Args:
            progress_callback: Optional callback(current, total)
        """
        cursor = self.db.execute("SELECT id FROM pdfs")
        pdf_ids = [row['id'] for row in cursor.fetchall()]
        total = len(pdf_ids)
        
        logger.info(f"Starting re-indexing of {total} PDFs...")
        
        for i, pdf_id in enumerate(pdf_ids, 1):
            self._index_pdf_task(pdf_id)
            
            if progress_callback:
                progress_callback(i, total)
        
        logger.info(f"Completed re-indexing of {total} PDFs")
    
    # ===== Cache Management =====
    
    def _get_cached(self, key: str, ttl_seconds: int) -> Optional[any]:
        """Get cached value if not expired."""
        if key not in self._cache:
            return None
        
        cached_at = self._cache_ttl.get(key, 0)
        age = (datetime.now().timestamp() - cached_at)
        
        if age < ttl_seconds:
            return self._cache[key]
        
        # Expired
        del self._cache[key]
        del self._cache_ttl[key]
        return None
    
    def _set_cached(self, key: str, value: any, ttl_seconds: int):
        """Set cached value."""
        self._cache[key] = value
        self._cache_ttl[key] = datetime.now().timestamp()
    
    def _invalidate_cache(self, patterns: List[str] = None):
        """Invalidate cache entries matching patterns."""
        if patterns is None:
            # Clear all
            self._cache.clear()
            self._cache_ttl.clear()
        else:
            # Clear matching patterns
            keys_to_delete = []
            for key in list(self._cache.keys()):
                for pattern in patterns:
                    if pattern in key:
                        keys_to_delete.append(key)
                        break
            
            for key in keys_to_delete:
                del self._cache[key]
                if key in self._cache_ttl:
                    del self._cache_ttl[key]
    
    # ===== Helper Methods =====
    
    def _get_pdf_open_stats(self, pdf_id: int) -> Dict:
        """Get open statistics for PDF."""
        cursor = self.db.execute("""
            SELECT 
                COUNT(*) as open_count,
                SUM(session_duration_seconds) as total_seconds,
                AVG(session_duration_seconds) as avg_seconds,
                MAX(opened_at) as last_opened,
                MIN(opened_at) as first_opened
            FROM pdf_opens
            WHERE pdf_id = ?
        """, (pdf_id,))
        
        row = cursor.fetchone()
        return dict(row) if row else {}
    
    def _get_pdf_reference_stats(self, pdf_id: int) -> Dict:
        """Get reference statistics for PDF."""
        cursor = self.db.execute("""
            SELECT 
                COUNT(DISTINCT CASE WHEN target_pdf_id = ? THEN id END) as incoming_refs,
                COUNT(DISTINCT CASE WHEN source_pdf_id = ? THEN id END) as outgoing_refs
            FROM pdf_references
            WHERE source_pdf_id = ? OR target_pdf_id = ?
        """, (pdf_id, pdf_id, pdf_id, pdf_id))
        
        row = cursor.fetchone()
        return dict(row) if row else {}
    
    def _get_pdf_keywords(self, pdf_id: int, limit: int = 10) -> List[Dict]:
        """Get top keywords for PDF."""
        cursor = self.db.execute("""
            SELECT keyword, frequency, tf_idf_score
            FROM pdf_keywords
            WHERE pdf_id = ?
            ORDER BY tf_idf_score DESC
            LIMIT ?
        """, (pdf_id, limit))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def _get_reading_sessions(self, pdf_id: int, limit: int = 5) -> List[Dict]:
        """Get recent reading sessions for PDF."""
        cursor = self.db.execute("""
            SELECT 
                id, started_at, ended_at, duration_seconds,
                max_page_reached, completion_percentage
            FROM reading_sessions
            WHERE pdf_id = ?
            ORDER BY started_at DESC
            LIMIT ?
        """, (pdf_id, limit))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def shutdown(self):
        """Shutdown background workers."""
        self.executor.shutdown(wait=True)
        logger.info("Analytics system shut down")
