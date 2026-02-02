"""
Analytics Background Processor

Handles heavy analytics tasks in background threads
to avoid blocking the UI.
"""

import logging
import queue
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

logger = logging.getLogger(__name__)


class AnalyticsProcessor:
    """Background processor for heavy analytics tasks."""
    
    def __init__(self, db_manager, analytics_algorithms, workers: int = 2):
        """
        Initialize analytics processor.
        
        Args:
            db_manager: DatabaseManager instance
            analytics_algorithms: AnalyticsAlgorithms instance
            workers: Number of worker threads
        """
        self.db = db_manager
        self.algorithms = analytics_algorithms
        self.executor = ThreadPoolExecutor(max_workers=workers)
        self.task_queue = queue.Queue()
    
    def schedule_reference_detection(self, pdf_id: int):
        """
        Schedule reference detection in background.
        
        Args:
            pdf_id: PDF ID
        """
        future = self.executor.submit(self._detect_references_task, pdf_id)
        future.add_done_callback(self._task_complete_callback)
        logger.info(f"Scheduled reference detection for PDF {pdf_id}")
    
    def schedule_keyword_extraction(self, pdf_id: int, top_n: int = 50):
        """
        Schedule keyword extraction in background.
        
        Args:
            pdf_id: PDF ID
            top_n: Number of keywords to extract
        """
        future = self.executor.submit(
            self._extract_keywords_task,
            pdf_id,
            top_n
        )
        future.add_done_callback(self._task_complete_callback)
        logger.info(f"Scheduled keyword extraction for PDF {pdf_id}")
    
    def schedule_pagerank_calculation(self):
        """Schedule PageRank calculation in background."""
        future = self.executor.submit(self._calculate_pagerank_task)
        future.add_done_callback(self._task_complete_callback)
        logger.info("Scheduled PageRank calculation")
    
    def schedule_batch_indexing(self, pdf_ids: list, progress_callback=None):
        """
        Schedule batch indexing for multiple PDFs.
        
        Args:
            pdf_ids: List of PDF IDs
            progress_callback: Optional callback(current, total)
        """
        future = self.executor.submit(
            self._batch_indexing_task,
            pdf_ids,
            progress_callback
        )
        future.add_done_callback(self._task_complete_callback)
        logger.info(f"Scheduled batch indexing for {len(pdf_ids)} PDFs")
    
    # ===== Background Tasks =====
    
    def _detect_references_task(self, pdf_id: int):
        """Background task for reference detection."""
        try:
            self.algorithms.index_pdf_references(pdf_id)
            logger.info(f"✓ Reference detection completed for PDF {pdf_id}")
        except Exception as e:
            logger.error(f"✗ Reference detection failed for PDF {pdf_id}: {e}")
            raise
    
    def _extract_keywords_task(self, pdf_id: int, top_n: int):
        """Background task for keyword extraction."""
        try:
            self.algorithms.extract_and_store_keywords(pdf_id, top_n)
            logger.info(f"✓ Keyword extraction completed for PDF {pdf_id}")
        except Exception as e:
            logger.error(f"✗ Keyword extraction failed for PDF {pdf_id}: {e}")
            raise
    
    def _calculate_pagerank_task(self):
        """Background task for PageRank calculation."""
        try:
            scores = self.algorithms.calculate_pagerank()
            
            # Store in cache
            import json
            self.db.execute(
                """
                INSERT OR REPLACE INTO analytics_cache
                (metric_name, metric_value, ttl_seconds)
                VALUES ('pagerank_scores', ?, 3600)
                """,
                (json.dumps(scores),)
            )
            self.db.commit()
            
            logger.info(f"✓ PageRank calculation completed ({len(scores)} PDFs)")
        except Exception as e:
            logger.error(f"✗ PageRank calculation failed: {e}")
            raise
    
    def _batch_indexing_task(self, pdf_ids: list, progress_callback=None):
        """Background task for batch indexing."""
        total = len(pdf_ids)
        
        for i, pdf_id in enumerate(pdf_ids, 1):
            try:
                # Extract keywords
                self.algorithms.extract_and_store_keywords(pdf_id)
                
                # Detect references
                self.algorithms.index_pdf_references(pdf_id)
                
                logger.info(f"✓ Indexed PDF {pdf_id} ({i}/{total})")
                
                if progress_callback:
                    progress_callback(i, total)
                    
            except Exception as e:
                logger.error(f"✗ Indexing failed for PDF {pdf_id}: {e}")
                continue
        
        logger.info(f"✓ Batch indexing completed ({total} PDFs)")
    
    # ===== Callbacks =====
    
    def _task_complete_callback(self, future):
        """Callback when task completes."""
        try:
            # Check for exceptions
            future.result()
        except Exception as e:
            logger.error(f"Background task failed: {e}")
    
    # ===== Lifecycle =====
    
    def shutdown(self, wait: bool = True):
        """
        Shutdown background workers.
        
        Args:
            wait: Wait for pending tasks to complete
        """
        logger.info("Shutting down analytics processor...")
        self.executor.shutdown(wait=wait)
        logger.info("Analytics processor shut down")
