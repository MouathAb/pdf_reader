"""Statistics tracking for PDF usage."""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json

from ..database.db_manager import DatabaseManager

logger = logging.getLogger(__name__)


class StatsTracker:
    """Track and analyze PDF usage statistics."""
    
    def __init__(self, db_manager: DatabaseManager,
                 session_timeout_minutes: int = 30):
        """Initialize statistics tracker.
        
        Args:
            db_manager: DatabaseManager instance
            session_timeout_minutes: Minutes before a read session times out
        """
        self.db = db_manager
        self.session_timeout = session_timeout_minutes
        self.active_sessions = {}  # pdf_id -> start_time
    
    def track_open(self, pdf_id: int):
        """Track PDF open event.
        
        Args:
            pdf_id: PDF ID
        """
        self.db.log_event(pdf_id, 'open')
        logger.debug(f"Tracked open for PDF {pdf_id}")
    
    def start_read_session(self, pdf_id: int):
        """Start tracking a read session.
        
        Args:
            pdf_id: PDF ID
        """
        self.active_sessions[pdf_id] = datetime.now()
        logger.debug(f"Started read session for PDF {pdf_id}")
    
    def end_read_session(self, pdf_id: int):
        """End a read session and log duration.
        
        Args:
            pdf_id: PDF ID
        """
        if pdf_id not in self.active_sessions:
            return
        
        start_time = self.active_sessions[pdf_id]
        duration = int((datetime.now() - start_time).total_seconds())
        
        # Only log if duration is reasonable (> 5 seconds, < 8 hours)
        if 5 < duration < 28800:
            self.db.log_event(pdf_id, 'read', duration_seconds=duration)
            logger.debug(f"Tracked read for PDF {pdf_id}: {duration}s")
        
        del self.active_sessions[pdf_id]
    
    def get_most_opened(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most opened PDFs.
        
        Args:
            limit: Number of results
            
        Returns:
            List of PDFs with open counts
        """
        return self.db.get_most_opened_pdfs(limit)
    
    def get_most_read(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most read PDFs by time spent.
        
        Args:
            limit: Number of results
            
        Returns:
            List of PDFs with read time
        """
        return self.db.get_most_read_pdfs(limit)
    
    def get_most_referenced(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most referenced PDFs (appearing in searches).
        
        Args:
            limit: Number of results
            
        Returns:
            List of PDFs with reference counts
        """
        return self.db.get_most_referenced_pdfs(limit)
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get comprehensive dashboard data.
        
        Returns:
            Dictionary with various statistics
        """
        dashboard = {
            'overview': self.get_overview_stats(),
            'most_opened': self.get_most_opened(10),
            'most_read': self.get_most_read(10),
            'most_referenced': self.get_most_referenced(10),
            'recent_activity': self.get_recent_activity(20),
            'subject_distribution': self.get_subject_distribution(),
            'reading_trends': self.get_reading_trends(days=30)
        }
        
        return dashboard
    
    def get_overview_stats(self) -> Dict[str, Any]:
        """Get overview statistics.
        
        Returns:
            Dictionary with basic stats
        """
        stats = self.db.get_database_stats()
        
        # Add additional computed stats
        # Total reads in last 30 days
        cursor = self.db.execute(
            """
            SELECT COUNT(*) as count
            FROM usage_stats
            WHERE event_type = 'open'
            AND timestamp > datetime('now', '-30 days')
            """
        )
        stats['opens_last_30_days'] = cursor.fetchone()['count']
        
        # Total reading time (last 30 days)
        cursor = self.db.execute(
            """
            SELECT SUM(duration_seconds) as total
            FROM usage_stats
            WHERE event_type = 'read'
            AND timestamp > datetime('now', '-30 days')
            """
        )
        total_seconds = cursor.fetchone()['total'] or 0
        stats['reading_hours_last_30_days'] = round(total_seconds / 3600, 1)
        
        # Starred count
        cursor = self.db.execute("SELECT COUNT(*) as count FROM starred_pdfs")
        stats['starred_count'] = cursor.fetchone()['count']
        
        return stats
    
    def get_recent_activity(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent activity log.
        
        Args:
            limit: Number of events
            
        Returns:
            List of recent events
        """
        cursor = self.db.execute(
            """
            SELECT 
                us.event_type,
                us.timestamp,
                us.duration_seconds,
                p.filename,
                p.id as pdf_id
            FROM usage_stats us
            JOIN pdfs p ON us.pdf_id = p.id
            ORDER BY us.timestamp DESC
            LIMIT ?
            """,
            (limit,)
        )
        
        return [dict(row) for row in cursor.fetchall()]
    
    def get_subject_distribution(self) -> Dict[str, int]:
        """Get distribution of PDFs across subjects.
        
        Returns:
            Dictionary mapping subjects to counts
        """
        return self.db.get_subject_counts()
    
    def get_reading_trends(self, days: int = 30) -> List[Dict[str, Any]]:
        """Get reading trends over time.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            List of daily reading statistics
        """
        cursor = self.db.execute(
            """
            SELECT 
                DATE(timestamp) as date,
                COUNT(CASE WHEN event_type = 'open' THEN 1 END) as opens,
                COUNT(CASE WHEN event_type = 'read' THEN 1 END) as reads,
                SUM(CASE WHEN event_type = 'read' THEN duration_seconds ELSE 0 END) as total_seconds
            FROM usage_stats
            WHERE timestamp > datetime('now', ? || ' days')
            GROUP BY DATE(timestamp)
            ORDER BY date DESC
            """,
            (f'-{days}',)
        )
        
        trends = []
        for row in cursor.fetchall():
            trends.append({
                'date': row['date'],
                'opens': row['opens'],
                'reads': row['reads'],
                'reading_minutes': round((row['total_seconds'] or 0) / 60, 1)
            })
        
        return trends
    
    def get_pdf_usage_summary(self, pdf_id: int) -> Dict[str, Any]:
        """Get detailed usage summary for a specific PDF.
        
        Args:
            pdf_id: PDF ID
            
        Returns:
            Usage summary dictionary
        """
        stats = self.db.get_pdf_stats(pdf_id)
        
        # Get read time distribution
        cursor = self.db.execute(
            """
            SELECT 
                DATE(timestamp) as date,
                SUM(duration_seconds) as seconds
            FROM usage_stats
            WHERE pdf_id = ? AND event_type = 'read'
            GROUP BY DATE(timestamp)
            ORDER BY date DESC
            LIMIT 30
            """,
            (pdf_id,)
        )
        
        stats['read_history'] = [
            {
                'date': row['date'],
                'minutes': round((row['seconds'] or 0) / 60, 1)
            }
            for row in cursor.fetchall()
        ]
        
        return stats
    
    def export_statistics(self, output_file: str):
        """Export statistics to JSON file.
        
        Args:
            output_file: Path to output file
        """
        dashboard_data = self.get_dashboard_data()
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(dashboard_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Statistics exported to {output_file}")


def create_stats_tracker(db_manager: DatabaseManager, **kwargs) -> StatsTracker:
    """Factory function to create StatsTracker.
    
    Args:
        db_manager: DatabaseManager instance
        **kwargs: Additional arguments
        
    Returns:
        StatsTracker instance
    """
    return StatsTracker(db_manager, **kwargs)
