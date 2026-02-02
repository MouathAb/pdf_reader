"""
Large Library Optimizer

Optimizes performance for libraries with 100,000+ PDFs through partitioning
and efficient pagination.
"""

import sqlite3
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class LargeLibraryOptimizer:
    """Optimizes database operations for large PDF libraries."""
    
    def __init__(self, db_manager):
        """
        Initialize optimizer.
        
        Args:
            db_manager: DatabaseManager instance
        """
        self.db = db_manager
        self.page_size = 50  # Items per page
        self.cache_size = 10000  # SQLite cache size in pages
    
    def optimize_database(self):
        """Apply optimization settings for large libraries."""
        try:
            # Increase cache size for better performance
            self.db.execute(f"PRAGMA cache_size = -{self.cache_size}")
            
            # Use WAL mode for better concurrency
            self.db.execute("PRAGMA journal_mode = WAL")
            
            # Optimize temp store
            self.db.execute("PRAGMA temp_store = MEMORY")
            
            # Increase mmap size for faster reads
            self.db.execute("PRAGMA mmap_size = 268435456")  # 256MB
            
            # Synchronous mode for better performance
            self.db.execute("PRAGMA synchronous = NORMAL")
            
            logger.info("Database optimizations applied")
            
        except Exception as e:
            logger.error(f"Failed to apply optimizations: {e}")
    
    def create_partitioning_indexes(self):
        """Create indexes optimized for partitioning and pagination."""
        indexes = [
            # Composite index for date-based partitioning
            """CREATE INDEX IF NOT EXISTS idx_pdfs_date_partition 
               ON pdfs(strftime('%Y-%m', created_at), id)""",
            
            # Composite index for subject-based partitioning
            """CREATE INDEX IF NOT EXISTS idx_pdfs_subject_partition 
               ON pdfs(subject, created_at DESC)""",
            
            # Index for file size-based queries
            """CREATE INDEX IF NOT EXISTS idx_pdfs_filesize 
               ON pdfs(file_size)""",
            
            # Covering index for list views
            """CREATE INDEX IF NOT EXISTS idx_pdfs_list_view 
               ON pdfs(created_at DESC, id, filename, file_size, page_count)""",
            
            # Index for pagination cursors
            """CREATE INDEX IF NOT EXISTS idx_pdfs_pagination 
               ON pdfs(id, created_at)""",
        ]
        
        try:
            for index_sql in indexes:
                self.db.execute(index_sql)
            self.db.commit()
            logger.info("Partitioning indexes created successfully")
        except Exception as e:
            logger.error(f"Failed to create indexes: {e}")
    
    def get_paginated_pdfs(self, page: int = 1, page_size: Optional[int] = None,
                          subject: Optional[str] = None,
                          sort_by: str = "created_at",
                          sort_order: str = "DESC") -> Dict:
        """
        Get paginated PDF list with efficient cursor-based pagination.
        
        Args:
            page: Page number (1-indexed)
            page_size: Items per page (uses default if None)
            subject: Filter by subject (optional)
            sort_by: Column to sort by
            sort_order: ASC or DESC
            
        Returns:
            Dictionary with items, pagination info, and cursor
        """
        if page_size is None:
            page_size = self.page_size
        
        offset = (page - 1) * page_size
        
        # Build query with filters
        where_clauses = []
        params = []
        
        if subject:
            where_clauses.append("subject = ?")
            params.append(subject)
        
        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        
        # Get total count (cached query)
        count_sql = f"SELECT COUNT(*) FROM pdfs {where_sql}"
        cursor = self.db.execute(count_sql, tuple(params))
        total_items = cursor.fetchone()[0]
        
        # Calculate pagination info
        total_pages = (total_items + page_size - 1) // page_size
        
        # Get items for current page
        query_sql = f"""
            SELECT 
                id, filename, file_path, file_size, page_count,
                subject, created_at, last_opened
            FROM pdfs
            {where_sql}
            ORDER BY {sort_by} {sort_order}
            LIMIT ? OFFSET ?
        """
        
        cursor = self.db.execute(query_sql, tuple(params + [page_size, offset]))
        items = [dict(row) for row in cursor.fetchall()]
        
        # Get cursor for next page (for cursor-based pagination)
        next_cursor = None
        if items and page < total_pages:
            last_item = items[-1]
            next_cursor = {
                'id': last_item['id'],
                'sort_value': last_item[sort_by]
            }
        
        return {
            'items': items,
            'page': page,
            'page_size': page_size,
            'total_items': total_items,
            'total_pages': total_pages,
            'has_next': page < total_pages,
            'has_prev': page > 1,
            'next_cursor': next_cursor
        }
    
    def get_cursor_paginated_pdfs(self, cursor: Optional[Dict] = None,
                                 limit: int = 50,
                                 subject: Optional[str] = None) -> Dict:
        """
        Get PDFs using cursor-based pagination (more efficient for large datasets).
        
        Args:
            cursor: Pagination cursor from previous response
            limit: Number of items to fetch
            subject: Filter by subject (optional)
            
        Returns:
            Dictionary with items and next cursor
        """
        where_clauses = []
        params = []
        
        if subject:
            where_clauses.append("subject = ?")
            params.append(subject)
        
        # Add cursor condition for pagination
        if cursor:
            where_clauses.append("(created_at < ? OR (created_at = ? AND id < ?))")
            params.extend([
                cursor['sort_value'],
                cursor['sort_value'],
                cursor['id']
            ])
        
        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        
        query_sql = f"""
            SELECT 
                id, filename, file_path, file_size, page_count,
                subject, created_at, last_opened
            FROM pdfs
            {where_sql}
            ORDER BY created_at DESC, id DESC
            LIMIT ?
        """
        
        params.append(limit + 1)  # Fetch one extra to check if more exist
        
        cursor_obj = self.db.execute(query_sql, tuple(params))
        items = [dict(row) for row in cursor_obj.fetchall()]
        
        # Check if more items exist
        has_next = len(items) > limit
        if has_next:
            items = items[:limit]
        
        # Generate next cursor
        next_cursor = None
        if has_next and items:
            last_item = items[-1]
            next_cursor = {
                'id': last_item['id'],
                'sort_value': last_item['created_at']
            }
        
        return {
            'items': items,
            'limit': limit,
            'has_next': has_next,
            'next_cursor': next_cursor
        }
    
    def get_library_partitions(self) -> List[Dict]:
        """
        Get library partitions for efficient browsing.
        
        Returns:
            List of partition information (by month)
        """
        query = """
            SELECT 
                strftime('%Y-%m', created_at) as month,
                COUNT(*) as pdf_count,
                MIN(created_at) as first_date,
                MAX(created_at) as last_date,
                SUM(file_size) as total_size
            FROM pdfs
            GROUP BY month
            ORDER BY month DESC
        """
        
        cursor = self.db.execute(query)
        partitions = []
        
        for row in cursor.fetchall():
            partitions.append({
                'month': row[0],
                'pdf_count': row[1],
                'first_date': row[2],
                'last_date': row[3],
                'total_size': row[4],
                'total_size_mb': round(row[4] / 1024 / 1024, 2) if row[4] else 0
            })
        
        return partitions
    
    def get_subject_partitions(self) -> List[Dict]:
        """
        Get subject-based partitions.
        
        Returns:
            List of subjects with counts
        """
        query = """
            SELECT 
                subject,
                COUNT(*) as pdf_count,
                MIN(created_at) as first_date,
                MAX(created_at) as last_date,
                SUM(file_size) as total_size
            FROM pdfs
            WHERE subject IS NOT NULL
            GROUP BY subject
            ORDER BY pdf_count DESC
        """
        
        cursor = self.db.execute(query)
        partitions = []
        
        for row in cursor.fetchall():
            partitions.append({
                'subject': row[0],
                'pdf_count': row[1],
                'first_date': row[2],
                'last_date': row[3],
                'total_size': row[4],
                'total_size_mb': round(row[4] / 1024 / 1024, 2) if row[4] else 0
            })
        
        return partitions
    
    def analyze_library_size(self) -> Dict:
        """
        Analyze library size and provide recommendations.
        
        Returns:
            Dictionary with analysis and recommendations
        """
        # Get basic stats
        stats_query = """
            SELECT 
                COUNT(*) as total_pdfs,
                SUM(file_size) as total_size,
                AVG(file_size) as avg_size,
                SUM(page_count) as total_pages
            FROM pdfs
        """
        
        cursor = self.db.execute(stats_query)
        row = cursor.fetchone()
        
        total_pdfs = row[0] or 0
        total_size = row[1] or 0
        avg_size = row[2] or 0
        total_pages = row[3] or 0
        
        # Determine optimization level needed
        if total_pdfs < 1000:
            optimization_level = "minimal"
            recommendations = [
                "Library size is small, standard indexes sufficient"
            ]
        elif total_pdfs < 10000:
            optimization_level = "standard"
            recommendations = [
                "Enable pagination for all list views",
                "Consider subject-based partitioning"
            ]
        elif total_pdfs < 100000:
            optimization_level = "advanced"
            recommendations = [
                "Use cursor-based pagination",
                "Enable date and subject partitioning",
                "Consider archiving old PDFs"
            ]
        else:
            optimization_level = "extreme"
            recommendations = [
                "CRITICAL: Use cursor-based pagination only",
                "Mandatory date-based partitioning",
                "Archive PDFs older than 2 years",
                "Consider sharding database",
                "Implement lazy loading for all views"
            ]
        
        # Check index usage
        index_count_query = """
            SELECT COUNT(*) FROM sqlite_master 
            WHERE type='index' AND tbl_name='pdfs'
        """
        cursor = self.db.execute(index_count_query)
        index_count = cursor.fetchone()[0]
        
        return {
            'total_pdfs': total_pdfs,
            'total_size_gb': round(total_size / 1024 / 1024 / 1024, 2),
            'avg_size_mb': round(avg_size / 1024 / 1024, 2),
            'total_pages': total_pages,
            'index_count': index_count,
            'optimization_level': optimization_level,
            'recommendations': recommendations,
            'estimated_query_time_ms': self._estimate_query_time(total_pdfs)
        }
    
    def _estimate_query_time(self, total_pdfs: int) -> int:
        """
        Estimate query time based on library size.
        
        Args:
            total_pdfs: Total number of PDFs
            
        Returns:
            Estimated query time in milliseconds
        """
        # Rough estimation based on logarithmic growth
        if total_pdfs < 1000:
            return 10
        elif total_pdfs < 10000:
            return 50
        elif total_pdfs < 100000:
            return 200
        else:
            return 500
    
    def vacuum_analyze(self):
        """Run VACUUM and ANALYZE to optimize database."""
        try:
            logger.info("Running VACUUM...")
            self.db.execute("VACUUM")
            
            logger.info("Running ANALYZE...")
            self.db.execute("ANALYZE")
            
            logger.info("Database optimization complete")
            
        except Exception as e:
            logger.error(f"Failed to vacuum/analyze: {e}")
    
    def get_unused_indexes(self) -> List[Dict]:
        """
        Identify potentially unused indexes.
        
        Returns:
            List of index information
        """
        query = """
            SELECT 
                name,
                tbl_name,
                sql
            FROM sqlite_master
            WHERE type = 'index' 
            AND tbl_name = 'pdfs'
            AND name NOT LIKE 'sqlite_%'
        """
        
        cursor = self.db.execute(query)
        indexes = []
        
        for row in cursor.fetchall():
            indexes.append({
                'name': row[0],
                'table': row[1],
                'sql': row[2]
            })
        
        return indexes
    
    def estimate_memory_usage(self) -> Dict:
        """
        Estimate memory usage of database.
        
        Returns:
            Dictionary with memory estimates
        """
        # Get page count and page size
        cursor = self.db.execute("PRAGMA page_count")
        page_count = cursor.fetchone()[0]
        
        cursor = self.db.execute("PRAGMA page_size")
        page_size = cursor.fetchone()[0]
        
        # Calculate sizes
        db_size = page_count * page_size
        cache_size_mb = (self.cache_size * page_size) / 1024 / 1024
        
        return {
            'db_size_mb': round(db_size / 1024 / 1024, 2),
            'page_count': page_count,
            'page_size': page_size,
            'cache_size_mb': round(cache_size_mb, 2),
            'estimated_ram_usage_mb': round(cache_size_mb * 1.5, 2)  # Cache + overhead
        }
    
    def get_fragmentation_info(self) -> Dict:
        """
        Get database fragmentation information.
        
        Returns:
            Dictionary with fragmentation stats
        """
        cursor = self.db.execute("PRAGMA freelist_count")
        freelist_count = cursor.fetchone()[0]
        
        cursor = self.db.execute("PRAGMA page_count")
        page_count = cursor.fetchone()[0]
        
        fragmentation_percent = (freelist_count / page_count * 100) if page_count > 0 else 0
        
        return {
            'freelist_pages': freelist_count,
            'total_pages': page_count,
            'fragmentation_percent': round(fragmentation_percent, 2),
            'needs_vacuum': fragmentation_percent > 10
        }
