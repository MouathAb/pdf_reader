"""Advanced search engine implementation with comprehensive ranking."""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from collections import OrderedDict
import re
import math
import json

from ..database.db_manager import DatabaseManager
from ..ml.arabic_processor import ArabicTextProcessor

logger = logging.getLogger(__name__)


class AdvancedSearchEngine:
    """Google-like search engine for Arabic PDFs with multi-factor ranking."""
    
    def __init__(self, db_manager: DatabaseManager):
        """Initialize advanced search engine.
        
        Args:
            db_manager: DatabaseManager instance
        """
        self.db = db_manager
        self.arabic_processor = ArabicTextProcessor(
            remove_stopwords=False,
            normalize=True
        )
        
        # Query cache
        self.query_cache = OrderedDict()
        self.cache_max_size = 100
        self.cache_ttl = 3600  # 1 hour in seconds
        
        # Ranking weights
        self.weights = {
            'relevance': 0.40,
            'occurrence': 0.25,
            'interaction': 0.20,
            'recency': 0.10,
            'popularity': 0.05
        }
    
    def search(self, query: str, 
               filters: Dict[str, Any] = None,
               limit: int = 50,
               offset: int = 0) -> List[Dict[str, Any]]:
        """Execute search with advanced ranking.
        
        Args:
            query: Search query
            filters: Optional filters (subject, date, etc.)
            limit: Maximum results
            offset: Pagination offset
            
        Returns:
            List of ranked search results with snippets and highlights
        """
        if not query.strip():
            return []
        
        # Check cache
        cache_key = f"{query}:{json.dumps(filters, sort_keys=True)}"
        cached_result = self._get_from_cache(cache_key)
        if cached_result:
            logger.info(f"Cache hit for query: {query}")
            return cached_result[offset:offset + limit]
        
        # 1. Preprocess query
        processed_query = self.preprocess_query(query)
        query_terms = self._get_query_terms(processed_query)
        
        # 2. Execute FTS5 search
        base_results = self.db.search_pdfs(processed_query, limit=limit * 2)
        
        if not base_results:
            return []
        
        # 3. Apply filters
        if filters:
            base_results = self._apply_filters(base_results, filters)
        
        # 4. Get interaction scores in batch
        pdf_ids = [r['id'] for r in base_results]
        interaction_scores = self.db.get_interaction_scores(pdf_ids)
        
        # 5. Calculate ranking scores
        ranked_results = self.rank_results(
            base_results,
            query,
            processed_query,
            interaction_scores
        )
        
        # 6. Generate snippets and highlight positions for top results
        for result in ranked_results[:limit]:
            result['snippet'] = self.generate_snippet(
                result.get('content', result.get('extracted_text', '')),
                query_terms,
                max_length=200
            )
            result['highlight_positions'] = self.get_highlight_positions(
                result['id'],
                query_terms
            )
        
        # 7. Log search events
        for idx, result in enumerate(ranked_results[:limit]):
            self.db.log_search_event(
                result['id'],
                query,
                idx,
                clicked=False
            )
        
        # 8. Log to search history
        self.db.execute(
            "INSERT INTO search_history (query, results_count) VALUES (?, ?)",
            (query, len(ranked_results))
        )
        self.db.commit()
        
        # Cache results
        self._add_to_cache(cache_key, ranked_results)
        
        return ranked_results[offset:offset + limit]
    
    def preprocess_query(self, query: str) -> str:
        """Preprocess query for Arabic search.
        
        Args:
            query: Raw query
            
        Returns:
            Processed query for FTS5
        """
        # Handle phrase search (quoted text)
        if '"' in query:
            return self._normalize_phrase_query(query)
        
        # Remove diacritics
        query = self.arabic_processor.remove_diacritics(query)
        
        # Normalize characters
        query = self.arabic_processor.normalize_arabic(query)
        
        # Tokenize
        tokens = query.split()
        
        # Build FTS5 query (OR for better recall)
        if len(tokens) > 1:
            return ' OR '.join(tokens)
        
        return query
    
    def _normalize_phrase_query(self, query: str) -> str:
        """Normalize phrase query."""
        parts = []
        in_quote = False
        current = []
        
        for char in query:
            if char == '"':
                if in_quote:
                    # End of phrase
                    phrase = ''.join(current)
                    phrase = self.arabic_processor.remove_diacritics(phrase)
                    phrase = self.arabic_processor.normalize_arabic(phrase)
                    parts.append(f'"{phrase}"')
                    current = []
                in_quote = not in_quote
            else:
                current.append(char)
        
        # Add remaining text
        if current:
            text = ''.join(current).strip()
            if text:
                text = self.arabic_processor.remove_diacritics(text)
                text = self.arabic_processor.normalize_arabic(text)
                parts.append(text)
        
        return ' '.join(parts)
    
    def _get_query_terms(self, query: str) -> List[str]:
        """Extract individual query terms."""
        # Remove quotes and operators
        clean_query = query.replace('"', '').replace(' OR ', ' ').replace(' AND ', ' ')
        terms = clean_query.split()
        
        # Normalize each term
        normalized = []
        for term in terms:
            term = self.arabic_processor.remove_diacritics(term)
            term = self.arabic_processor.normalize_arabic(term)
            normalized.append(term.strip())
        
        return [t for t in normalized if t]
    
    def rank_results(self, results: List[Dict[str, Any]], 
                    original_query: str,
                    processed_query: str,
                    interaction_scores: Dict[int, float]) -> List[Dict[str, Any]]:
        """Rank results using multi-factor algorithm.
        
        Args:
            results: Base search results
            original_query: Original user query
            processed_query: Processed query
            interaction_scores: Pre-computed interaction scores
            
        Returns:
            Ranked results
        """
        scored_results = []
        query_terms = self._get_query_terms(processed_query)
        
        for result in results:
            scores = {}
            
            # 1. Relevance Score (FTS5 + manual boosts)
            scores['relevance'] = self.calculate_relevance_score(
                result,
                original_query,
                query_terms
            )
            
            # 2. Occurrence Score (word frequency)
            scores['occurrence'] = self.calculate_occurrence_score(
                result,
                query_terms
            )
            
            # 3. Interaction Score (from database)
            scores['interaction'] = interaction_scores.get(result['id'], 0.0)
            
            # 4. Recency Score
            scores['recency'] = self.calculate_recency_score(result['id'])
            
            # 5. Popularity Score (CTR)
            scores['popularity'] = self.calculate_popularity_score(
                result['id'],
                original_query
            )
            
            # Weighted combination
            final_score = sum(
                self.weights[key] * scores[key]
                for key in self.weights
            )
            
            result['final_score'] = final_score
            result['score_breakdown'] = scores
            
            scored_results.append(result)
        
        # Sort by final score
        scored_results.sort(key=lambda x: x['final_score'], reverse=True)
        
        return scored_results
    
    def calculate_relevance_score(self, result: Dict[str, Any],
                                 original_query: str,
                                 query_terms: List[str]) -> float:
        """Calculate relevance score.
        
        Factors:
        - FTS5 BM25 rank
        - Title match boost
        - Filename match boost
        - Exact phrase match boost
        """
        # Base score from FTS5 (negative, normalize to [0,1])
        base_score = 0.5
        if 'relevance_score' in result:
            base_score = min(1.0, abs(result['relevance_score']) / 10.0)
        
        # Title match boost
        title = result.get('title', '').lower()
        title_boost = 0.0
        if title:
            matches = sum(1 for term in query_terms if term.lower() in title)
            title_boost = min(0.5, matches * 0.2)
        
        # Filename match boost
        filename = result.get('filename', '').lower()
        filename_matches = sum(1 for term in query_terms if term.lower() in filename)
        filename_boost = min(0.2, filename_matches * 0.1)
        
        # Exact phrase match boost
        phrase_boost = 0.0
        content = result.get('content', result.get('extracted_text', '')).lower()
        if original_query.lower() in content:
            phrase_boost = 0.3
        
        # Combine
        relevance = base_score + title_boost + filename_boost + phrase_boost
        return min(1.0, relevance)
    
    def calculate_occurrence_score(self, result: Dict[str, Any],
                                  query_terms: List[str]) -> float:
        """Calculate occurrence score based on term frequency."""
        content = result.get('content', result.get('extracted_text', '')).lower()
        
        if not content:
            return 0.0
        
        total_occurrences = 0
        for term in query_terms:
            count = content.count(term.lower())
            total_occurrences += count
        
        # Normalize by document length
        doc_length = len(content.split())
        if doc_length == 0:
            return 0.0
        
        # TF score
        tf = total_occurrences / doc_length
        
        # Logarithmic scaling to [0,1]
        occurrence_score = min(1.0, math.log(1 + tf * 100))
        
        return occurrence_score
    
    def calculate_recency_score(self, pdf_id: int) -> float:
        """Calculate recency score based on last access."""
        cursor = self.db.execute(
            """
            SELECT MAX(timestamp) as last_access
            FROM pdf_interactions
            WHERE pdf_id = ?
            """,
            (pdf_id,)
        )
        
        row = cursor.fetchone()
        if not row or not row['last_access']:
            return 0.0
        
        try:
            last_access_dt = datetime.fromisoformat(row['last_access'])
            days_ago = (datetime.now() - last_access_dt).days
            
            # Exponential decay over 30 days
            recency_score = math.exp(-days_ago / 30.0)
            return recency_score
        except:
            return 0.0
    
    def calculate_popularity_score(self, pdf_id: int, query: str) -> float:
        """Calculate popularity score based on click-through rate."""
        cursor = self.db.execute(
            """
            SELECT 
                COUNT(*) as impressions,
                SUM(CASE WHEN clicked THEN 1 ELSE 0 END) as clicks
            FROM search_events
            WHERE pdf_id = ?
            AND query LIKE ?
            """,
            (pdf_id, f'%{query.split()[0] if query.split() else query}%')
        )
        
        row = cursor.fetchone()
        impressions = row['impressions']
        clicks = row['clicks'] or 0
        
        if impressions == 0:
            return 0.5  # Neutral for new documents
        
        ctr = clicks / impressions
        return ctr
    
    def generate_snippet(self, content: str, query_terms: List[str],
                        max_length: int = 200) -> str:
        """Generate context snippet with highlighted terms.
        
        Args:
            content: Full text content
            query_terms: List of query terms
            max_length: Maximum snippet length
            
        Returns:
            Snippet with <mark> tags around query terms
        """
        if not content:
            return ""
        
        # Split into sentences
        sentences = re.split(r'[.؟!]\s+', content)
        
        # Score each sentence by term matches
        best_sentence = None
        best_score = 0
        best_idx = 0
        
        for idx, sentence in enumerate(sentences):
            sentence_lower = sentence.lower()
            score = sum(1 for term in query_terms if term.lower() in sentence_lower)
            
            if score > best_score:
                best_score = score
                best_sentence = sentence
                best_idx = idx
        
        if not best_sentence:
            snippet = sentences[0][:max_length] if sentences else content[:max_length]
        else:
            # Get context (prev + best + next sentence)
            start_idx = max(0, best_idx - 1)
            end_idx = min(len(sentences), best_idx + 2)
            snippet = '. '.join(sentences[start_idx:end_idx])
            
            # Truncate if too long
            if len(snippet) > max_length:
                snippet = snippet[:max_length]
                last_space = snippet.rfind(' ')
                if last_space > max_length * 0.8:
                    snippet = snippet[:last_space]
                snippet += '...'
        
        # Highlight query terms
        for term in query_terms:
            pattern = re.compile(re.escape(term), re.IGNORECASE)
            snippet = pattern.sub(lambda m: f'<mark>{m.group()}</mark>', snippet)
        
        return snippet
    
    def get_highlight_positions(self, pdf_id: int,
                               query_terms: List[str]) -> Dict[int, List[Dict]]:
        """Get word positions for in-PDF highlighting.
        
        Args:
            pdf_id: PDF ID
            query_terms: List of query terms
            
        Returns:
            Dict mapping page_number to list of position dicts
        """
        return self.db.get_word_positions(pdf_id, query_terms)
    
    def _apply_filters(self, results: List[Dict[str, Any]],
                      filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Apply filters to results."""
        filtered = results
        
        if 'subject' in filters and filters['subject']:
            filtered = [r for r in filtered if r.get('subject') == filters['subject']]
        
        if 'date_from' in filters and filters['date_from']:
            filtered = [r for r in filtered 
                       if r.get('indexed_at') and r['indexed_at'] >= filters['date_from']]
        
        if 'date_to' in filters and filters['date_to']:
            filtered = [r for r in filtered 
                       if r.get('indexed_at') and r['indexed_at'] <= filters['date_to']]
        
        if filters.get('starred_only'):
            filtered = [r for r in filtered if r.get('is_starred')]
        
        if 'min_pages' in filters:
            filtered = [r for r in filtered 
                       if r.get('page_count', 0) >= filters['min_pages']]
        
        if 'max_pages' in filters:
            filtered = [r for r in filtered 
                       if r.get('page_count', 0) <= filters['max_pages']]
        
        return filtered
    
    def _get_from_cache(self, key: str) -> Optional[List]:
        """Get results from cache."""
        if key in self.query_cache:
            result, timestamp = self.query_cache[key]
            
            # Check TTL
            if (datetime.now() - timestamp).seconds < self.cache_ttl:
                # Move to end (LRU)
                self.query_cache.move_to_end(key)
                return result
            else:
                # Expired
                del self.query_cache[key]
        
        return None
    
    def _add_to_cache(self, key: str, value: List):
        """Add results to cache."""
        self.query_cache[key] = (value, datetime.now())
        
        # Enforce cache size limit
        if len(self.query_cache) > self.cache_max_size:
            self.query_cache.popitem(last=False)  # Remove oldest
    
    def log_click(self, pdf_id: int, query: str, position: int):
        """Log when user clicks a search result.
        
        Args:
            pdf_id: PDF ID that was clicked
            query: Search query
            position: Position in search results (0-indexed)
        """
        # Update the search event to mark as clicked
        self.db.execute(
            """
            UPDATE search_events
            SET clicked = 1
            WHERE pdf_id = ? AND query = ? AND position_in_results = ?
            AND timestamp = (
                SELECT MAX(timestamp) FROM search_events
                WHERE pdf_id = ? AND query = ?
            )
            """,
            (pdf_id, query, position, pdf_id, query)
        )
        self.db.commit()
        
        logger.info(f"Logged click: PDF {pdf_id}, query '{query}', position {position}")
    
    def get_search_suggestions(self, partial_query: str, 
                              limit: int = 5) -> List[str]:
        """Get search suggestions as user types.
        
        Args:
            partial_query: Partial query
            limit: Maximum suggestions
            
        Returns:
            List of suggested queries
        """
        return self.db.get_search_suggestions(partial_query, limit)
