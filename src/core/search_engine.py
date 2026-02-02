"""Search engine with ranking for PDF documents."""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import OrderedDict
import re
import math

from ..database.db_manager import DatabaseManager
from ..database.models import SearchResult, PDF
from ..ml.arabic_processor import ArabicTextProcessor

logger = logging.getLogger(__name__)


class SearchEngine:
    """Full-text search engine with advanced ranking."""
    
    def __init__(self, db_manager: DatabaseManager,
                 relevance_weight: float = 0.40,
                 occurrence_weight: float = 0.25,
                 interaction_weight: float = 0.20,
                 recency_weight: float = 0.10,
                 popularity_weight: float = 0.05):
        """Initialize search engine.
        
        Args:
            db_manager: DatabaseManager instance
            relevance_weight: Weight for text relevance score
            occurrence_weight: Weight for word occurrence
            interaction_weight: Weight for user interactions
            recency_weight: Weight for recency boost
            popularity_weight: Weight for click-through rate
        """
        self.db = db_manager
        self.relevance_weight = relevance_weight
        self.occurrence_weight = occurrence_weight
        self.interaction_weight = interaction_weight
        self.recency_weight = recency_weight
        self.popularity_weight = popularity_weight
        self.arabic_processor = ArabicTextProcessor(
            remove_stopwords=False,  # Keep stopwords for search context
            normalize=True
        )
        
        # Query cache for performance
        self.query_cache = OrderedDict()
        self.cache_max_size = 100
        self.cache_ttl = 3600  # 1 hour
    
    def search(self, query: str, 
               filters: Dict[str, Any] = None,
               limit: int = 50,
               offset: int = 0) -> List[Dict[str, Any]]:
        """Search PDFs with ranking.
        
        Args:
            query: Search query
            filters: Optional filters (subject, date_from, date_to, etc.)
            limit: Maximum results
            offset: Number of results to skip
            
        Returns:
            List of search results with ranking
        """
        if not query.strip():
            return []
        
        # Preprocess query for better matching
        processed_query = self._preprocess_query(query)
        
        # Perform FTS5 search
        base_results = self.db.search_pdfs(processed_query, limit=limit * 2)
        
        # Apply filters
        if filters:
            base_results = self._apply_filters(base_results, filters)
        
        # Get usage statistics for ranking
        results_with_stats = []
        for result in base_results:
            pdf_id = result['id']
            stats = self.db.get_pdf_stats(pdf_id)
            
            # Combine result with stats
            result_data = {**result, **stats}
            results_with_stats.append(result_data)
        
        # Rank results
        ranked_results = self._rank_results(results_with_stats, query)
        
        # Log search results as events
        for result in ranked_results[:limit]:
            self.db.log_event(result['id'], 'search_result')
        
        return ranked_results[offset:offset + limit]
    
    def _preprocess_query(self, query: str) -> str:
        """Preprocess search query.
        
        Args:
            query: Raw query
            
        Returns:
            Processed query for FTS5
        """
        # Remove diacritics only (don't normalize as FTS5 has remove_diacritics tokenizer)
        query = self.arabic_processor.remove_diacritics(query)
        
        # Handle special search syntax
        # If query has quotes, keep as phrase search
        if '"' in query:
            return query
        
        # For single words, return as-is
        # For multiple words, join with OR for better recall
        tokens = query.split()
        
        return ' OR '.join(tokens) if len(tokens) > 1 else query
    
    def _apply_filters(self, results: List[Dict[str, Any]], 
                      filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Apply filters to search results.
        
        Args:
            results: Search results
            filters: Filter criteria
            
        Returns:
            Filtered results
        """
        filtered = results
        
        # Subject filter
        if 'subject' in filters and filters['subject']:
            subject = filters['subject']
            filtered = [r for r in filtered if r.get('subject') == subject]
        
        # Date range filter
        if 'date_from' in filters and filters['date_from']:
            date_from = filters['date_from']
            filtered = [r for r in filtered 
                       if r.get('indexed_at') and r['indexed_at'] >= date_from]
        
        if 'date_to' in filters and filters['date_to']:
            date_to = filters['date_to']
            filtered = [r for r in filtered 
                       if r.get('indexed_at') and r['indexed_at'] <= date_to]
        
        # Starred filter
        if filters.get('starred_only'):
            filtered = [r for r in filtered if r.get('is_starred')]
        
        # Page count filter
        if 'min_pages' in filters:
            filtered = [r for r in filtered 
                       if r.get('page_count', 0) >= filters['min_pages']]
        
        if 'max_pages' in filters:
            filtered = [r for r in filtered 
                       if r.get('page_count', 0) <= filters['max_pages']]
        
        return filtered
    
    def _rank_results(self, results: List[Dict[str, Any]], 
                     query: str) -> List[Dict[str, Any]]:
        """Rank search results using multiple factors.
        
        Args:
            results: Search results with statistics
            query: Original query
            
        Returns:
            Ranked results
        """
        if not results:
            return []
        
        # Calculate scores for each result
        scored_results = []
        
        for result in results:
            scores = self._calculate_scores(result, query)
            
            # Combined score
            final_score = (
                self.relevance_weight * scores['relevance'] +
                self.occurrence_weight * scores['frequency'] +
                self.recency_weight * scores['recency']
            )
            
            result['_ranking_score'] = final_score
            result['_score_breakdown'] = scores
            
            scored_results.append(result)
        
        # Sort by final score
        scored_results.sort(key=lambda x: x['_ranking_score'], reverse=True)
        
        return scored_results
    
    def _calculate_scores(self, result: Dict[str, Any], query: str) -> Dict[str, float]:
        """Calculate individual ranking scores.
        
        Args:
            result: Result with statistics
            query: Search query
            
        Returns:
            Dictionary of scores
        """
        scores = {
            'relevance': 0.0,
            'frequency': 0.0,
            'recency': 0.0
        }
        
        # 1. Relevance score (from FTS5)
        # FTS5 rank is negative (closer to 0 is better)
        if 'relevance_score' in result:
            # Normalize FTS5 score to 0-1 range
            scores['relevance'] = min(1.0, abs(result['relevance_score']) / 10.0)
        
        # Boost if query appears in title
        title = (result.get('title') or '').lower()
        if title and any(term.lower() in title for term in query.split()):
            scores['relevance'] = min(1.0, scores['relevance'] * 1.5)
        
        # 2. Frequency score (usage statistics)
        open_count = result.get('open_count', 0)
        read_seconds = result.get('total_read_seconds', 0)
        
        # Combine opens and read time
        frequency_score = (open_count * 0.5) + (read_seconds / 600)  # 10 min = 1 point
        scores['frequency'] = min(1.0, frequency_score / 20.0)  # Normalize to 0-1
        
        # 3. Recency score
        last_accessed = result.get('last_accessed')
        if last_accessed:
            try:
                if isinstance(last_accessed, str):
                    last_accessed_dt = datetime.fromisoformat(last_accessed)
                else:
                    last_accessed_dt = last_accessed
                
                days_ago = (datetime.now() - last_accessed_dt).days
                # Exponential decay: recent access gets high score
                scores['recency'] = max(0.0, 1.0 - (days_ago / 90.0))  # 90 day decay
            except:
                pass
        
        # Boost for starred PDFs
        if result.get('is_starred'):
            scores['relevance'] *= 1.2
            scores['frequency'] *= 1.2
        
        return scores
    
    def suggest_query(self, partial_query: str, limit: int = 5) -> List[str]:
        """Suggest query completions based on search history.
        
        Args:
            partial_query: Partial query string
            limit: Maximum suggestions
            
        Returns:
            List of suggested queries
        """
        if not partial_query:
            return []
        
        # Query search history
        cursor = self.db.execute(
            """
            SELECT DISTINCT query, COUNT(*) as frequency
            FROM search_history
            WHERE query LIKE ? || '%'
            GROUP BY query
            ORDER BY frequency DESC, timestamp DESC
            LIMIT ?
            """,
            (partial_query, limit)
        )
        
        suggestions = [row['query'] for row in cursor.fetchall()]
        return suggestions
    
    def get_popular_searches(self, limit: int = 10) -> List[Tuple[str, int]]:
        """Get most popular search queries.
        
        Args:
            limit: Number of results
            
        Returns:
            List of (query, count) tuples
        """
        cursor = self.db.execute(
            """
            SELECT query, COUNT(*) as count
            FROM search_history
            WHERE timestamp > datetime('now', '-30 days')
            GROUP BY query
            ORDER BY count DESC
            LIMIT ?
            """,
            (limit,)
        )
        
        return [(row['query'], row['count']) for row in cursor.fetchall()]
    
    def find_similar_pdfs(self, pdf_id: int, limit: int = 5) -> List[Dict[str, Any]]:
        """Find PDFs similar to a given PDF.
        
        Args:
            pdf_id: Reference PDF ID
            limit: Number of similar PDFs to return
            
        Returns:
            List of similar PDFs
        """
        # Get reference PDF
        ref_pdf = self.db.get_pdf_by_id(pdf_id)
        if not ref_pdf:
            return []
        
        similar = []
        
        # Strategy 1: Same subject
        subject = ref_pdf.get('subject')
        if subject:
            subject_pdfs = self.db.get_pdfs_by_subject(subject)
            # Filter out the reference PDF
            subject_pdfs = [p for p in subject_pdfs if p['id'] != pdf_id]
            similar.extend(subject_pdfs[:limit])
        
        # Strategy 2: Similar keywords (if we have extracted text)
        # This is a simplified approach - could use TF-IDF similarity
        
        return similar[:limit]
    
    def log_click(self, pdf_id: int, query: str, position: int):
        """Log a click event for ranking improvement.
        
        Args:
            pdf_id: PDF ID that was clicked
            query: Search query used
            position: Position in search results (0-based)
        """
        try:
            # Log search result event
            self.db.log_event(pdf_id, 'search_result')
            
            # Store click metadata for future ranking improvements
            metadata = {
                'query': query,
                'position': position
            }
            import json
            self.db.log_event(pdf_id, 'search_click', metadata=json.dumps(metadata))
            
        except Exception as e:
            logger.error(f"Error logging click: {e}")


class QueryParser:
    """Parse advanced search queries."""
    
    def __init__(self):
        """Initialize query parser."""
        # Patterns for advanced search
        self.field_pattern = re.compile(r'(\w+):(["\']?)([^"\']+)\2')
    
    def parse(self, query: str) -> Dict[str, Any]:
        """Parse search query into components.
        
        Args:
            query: Search query
            
        Returns:
            Dictionary with query and filters
        """
        parsed = {
            'query': query,
            'filters': {}
        }
        
        # Extract field:value patterns
        matches = self.field_pattern.findall(query)
        
        for field, _, value in matches:
            field = field.lower()
            
            if field == 'subject':
                parsed['filters']['subject'] = value
            elif field == 'author':
                parsed['filters']['author'] = value
            elif field == 'title':
                parsed['filters']['title'] = value
            elif field == 'starred':
                parsed['filters']['starred_only'] = value.lower() in ('true', 'yes', '1')
            
            # Remove field:value from main query
            pattern = f'{field}:{value}'
            parsed['query'] = parsed['query'].replace(pattern, '').strip()
        
        return parsed


def create_search_engine(db_manager: DatabaseManager, **kwargs) -> SearchEngine:
    """Factory function to create SearchEngine.
    
    Args:
        db_manager: DatabaseManager instance
        **kwargs: Additional arguments for SearchEngine
        
    Returns:
        SearchEngine instance
    """
    return SearchEngine(db_manager, **kwargs)
