"""
Analytics Algorithms Module

Provides algorithms for PDF analytics:
- Most opened PDFs
- Most referenced PDFs
- PDF similarity (Jaccard)
- PageRank for influence
- Auto-reference detection
"""

import re
import json
import numpy as np
from typing import List, Dict, Tuple, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class AnalyticsAlgorithms:
    """Collection of analytics algorithms."""
    
    def __init__(self, db_manager):
        """
        Initialize analytics algorithms.
        
        Args:
            db_manager: DatabaseManager instance
        """
        self.db = db_manager
    
    # ===== Most Opened PDFs =====
    
    def get_most_opened_pdfs(self, 
                            limit: int = 10, 
                            time_range: Optional[str] = None) -> List[Dict]:
        """
        Get most opened PDFs with optional time filtering.
        
        Args:
            limit: Number of results
            time_range: 'day', 'week', 'month', 'year', 'all' or None
        
        Returns:
            List of PDFs with open counts
        """
        # Build time filter
        time_filter = ""
        if time_range == 'day':
            time_filter = "AND po.opened_at >= datetime('now', '-1 day')"
        elif time_range == 'week':
            time_filter = "AND po.opened_at >= datetime('now', '-7 days')"
        elif time_range == 'month':
            time_filter = "AND po.opened_at >= datetime('now', '-1 month')"
        elif time_range == 'year':
            time_filter = "AND po.opened_at >= datetime('now', '-1 year')"
        
        query = f"""
            SELECT 
                p.id,
                p.filename,
                p.title,
                p.path,
                COUNT(po.id) as open_count,
                SUM(po.session_duration_seconds) as total_read_seconds,
                AVG(po.session_duration_seconds) as avg_session_seconds,
                MAX(po.opened_at) as last_opened
            FROM pdfs p
            JOIN pdf_opens po ON p.id = po.pdf_id
            WHERE 1=1 {time_filter}
            GROUP BY p.id
            ORDER BY open_count DESC, total_read_seconds DESC
            LIMIT ?
        """
        
        cursor = self.db.execute(query, (limit,))
        return [dict(row) for row in cursor.fetchall()]
    
    # ===== Most Referenced PDFs =====
    
    def get_most_referenced_pdfs(self, 
                                limit: int = 10,
                                reference_type: Optional[str] = None) -> List[Dict]:
        """
        Get PDFs with most incoming references (citations).
        
        Args:
            limit: Number of results
            reference_type: Filter by 'citation', 'link', 'keyword', or None for all
        
        Returns:
            List of PDFs with reference counts
        """
        type_filter = ""
        params = []
        
        if reference_type:
            type_filter = "AND pr.reference_type = ?"
            params.append(reference_type)
        
        params.append(limit)
        
        query = f"""
            SELECT 
                p.id,
                p.filename,
                p.title,
                p.path,
                COUNT(DISTINCT pr.id) as reference_count,
                COUNT(DISTINCT pr.source_pdf_id) as cited_by_count,
                GROUP_CONCAT(DISTINCT pr.reference_type) as reference_types,
                
                (
                    SELECT GROUP_CONCAT(p2.filename, ', ')
                    FROM (
                        SELECT DISTINCT p2.filename
                        FROM pdf_references pr2
                        JOIN pdfs p2 ON pr2.source_pdf_id = p2.id
                        WHERE pr2.target_pdf_id = p.id
                        LIMIT 5
                    ) as p2
                ) as top_citing_pdfs
                
            FROM pdfs p
            JOIN pdf_references pr ON p.id = pr.target_pdf_id
            WHERE 1=1 {type_filter}
            GROUP BY p.id
            ORDER BY reference_count DESC, cited_by_count DESC
            LIMIT ?
        """
        
        cursor = self.db.execute(query, tuple(params))
        return [dict(row) for row in cursor.fetchall()]
    
    # ===== PDF Similarity =====
    
    def find_similar_pdfs(self, pdf_id: int, limit: int = 10) -> List[Dict]:
        """
        Find PDFs similar to given PDF based on shared keywords.
        
        Uses Jaccard similarity: |A ∩ B| / |A ∪ B|
        
        Args:
            pdf_id: Reference PDF ID
            limit: Number of similar PDFs to return
        
        Returns:
            List of similar PDFs with similarity scores
        """
        query = """
            WITH target_keywords AS (
                SELECT keyword FROM pdf_keywords WHERE pdf_id = ?
            ),
            candidate_pdfs AS (
                SELECT DISTINCT k.pdf_id
                FROM pdf_keywords k
                JOIN target_keywords tk ON k.keyword = tk.keyword
                WHERE k.pdf_id != ?
            )
            
            SELECT 
                p.id,
                p.filename,
                p.title,
                
                -- Count shared keywords
                (
                    SELECT COUNT(*)
                    FROM pdf_keywords k1
                    JOIN target_keywords tk ON k1.keyword = tk.keyword
                    WHERE k1.pdf_id = p.id
                ) as shared_keywords,
                
                -- Total unique keywords (union)
                (
                    SELECT COUNT(DISTINCT keyword)
                    FROM pdf_keywords
                    WHERE pdf_id IN (?, p.id)
                ) as total_keywords,
                
                -- Jaccard similarity
                CAST((
                    SELECT COUNT(*)
                    FROM pdf_keywords k1
                    JOIN target_keywords tk ON k1.keyword = tk.keyword
                    WHERE k1.pdf_id = p.id
                ) AS REAL) / (
                    SELECT COUNT(DISTINCT keyword)
                    FROM pdf_keywords
                    WHERE pdf_id IN (?, p.id)
                ) as similarity_score,
                
                -- Top shared keywords
                (
                    SELECT GROUP_CONCAT(keyword, ', ')
                    FROM (
                        SELECT k1.keyword
                        FROM pdf_keywords k1
                        JOIN target_keywords tk ON k1.keyword = tk.keyword
                        WHERE k1.pdf_id = p.id
                        ORDER BY k1.tf_idf_score DESC
                        LIMIT 5
                    )
                ) as top_shared_keywords
                
            FROM pdfs p
            JOIN candidate_pdfs cp ON p.id = cp.pdf_id
            WHERE p.id != ?
            ORDER BY similarity_score DESC
            LIMIT ?
        """
        
        cursor = self.db.execute(query, (pdf_id, pdf_id, pdf_id, pdf_id, pdf_id, limit))
        return [dict(row) for row in cursor.fetchall()]
    
    # ===== PageRank Algorithm =====
    
    def calculate_pagerank(self, 
                          damping_factor: float = 0.85,
                          max_iterations: int = 100,
                          tolerance: float = 1e-6) -> Dict[int, float]:
        """
        Calculate PageRank for PDFs based on reference graph.
        
        PDFs that are cited by many important PDFs get higher scores.
        
        Args:
            damping_factor: Probability of following a link (0.85 standard)
            max_iterations: Maximum iterations
            tolerance: Convergence threshold
        
        Returns:
            Dict mapping pdf_id to PageRank score
        """
        # Get all PDFs
        cursor = self.db.execute("SELECT id FROM pdfs ORDER BY id")
        pdf_ids = [row['id'] for row in cursor.fetchall()]
        n = len(pdf_ids)
        
        if n == 0:
            return {}
        
        # Create ID to index mapping
        id_to_idx = {pdf_id: idx for idx, pdf_id in enumerate(pdf_ids)}
        
        # Build adjacency matrix (who cites whom)
        adjacency = np.zeros((n, n))
        
        cursor = self.db.execute("""
            SELECT source_pdf_id, target_pdf_id
            FROM pdf_references
            WHERE reference_type IN ('citation', 'link')
        """)
        
        for row in cursor:
            source_id = row['source_pdf_id']
            target_id = row['target_pdf_id']
            
            if source_id in id_to_idx and target_id in id_to_idx:
                source_idx = id_to_idx[source_id]
                target_idx = id_to_idx[target_id]
                adjacency[source_idx, target_idx] = 1
        
        # Calculate out-degree (number of outgoing links)
        out_degree = adjacency.sum(axis=1)
        
        # Create transition matrix
        transition = np.zeros((n, n))
        for i in range(n):
            if out_degree[i] > 0:
                transition[i, :] = adjacency[i, :] / out_degree[i]
            else:
                # Dangling node: distribute equally
                transition[i, :] = 1.0 / n
        
        # Initialize PageRank scores
        pagerank = np.ones(n) / n
        
        # Power iteration
        for iteration in range(max_iterations):
            prev_pagerank = pagerank.copy()
            
            # PageRank formula: PR = (1-d)/N + d * (transition^T * PR)
            pagerank = (1 - damping_factor) / n + damping_factor * transition.T.dot(pagerank)
            
            # Check convergence
            diff = np.abs(pagerank - prev_pagerank).sum()
            if diff < tolerance:
                logger.info(f"PageRank converged after {iteration + 1} iterations")
                break
        
        # Convert to dictionary
        scores = {pdf_ids[idx]: float(pagerank[idx]) for idx in range(n)}
        
        return scores
    
    def get_most_influential_pdfs(self, limit: int = 10) -> List[Dict]:
        """
        Get most influential PDFs using PageRank.
        
        Args:
            limit: Number of results
        
        Returns:
            List of PDFs with PageRank scores
        """
        scores = self.calculate_pagerank()
        
        # Sort by score
        sorted_pdfs = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:limit]
        
        # Get PDF details
        results = []
        for pdf_id, score in sorted_pdfs:
            cursor = self.db.execute(
                "SELECT id, filename, title, path FROM pdfs WHERE id = ?",
                (pdf_id,)
            )
            row = cursor.fetchone()
            if row:
                pdf = dict(row)
                pdf['pagerank_score'] = score
                results.append(pdf)
        
        return results
    
    # ===== Auto-Detect References =====
    
    def auto_detect_references(self, pdf_id: int) -> List[Tuple[int, str, float]]:
        """
        Auto-detect references to other PDFs in the collection.
        
        Detection methods:
        1. File path mentions (high confidence)
        2. Filename mentions (high confidence)
        3. Title mentions (medium-high confidence)
        4. Author mentions (medium confidence)
        5. Shared rare keywords (medium-low confidence)
        
        Args:
            pdf_id: PDF to analyze
        
        Returns:
            List of (target_pdf_id, reference_text, confidence)
        """
        # Get source PDF content
        cursor = self.db.execute(
            "SELECT extracted_text FROM pdfs WHERE id = ?",
            (pdf_id,)
        )
        row = cursor.fetchone()
        if not row or not row['extracted_text']:
            return []
        
        source_text = row['extracted_text'].lower()
        references = []
        
        # Get all other PDFs
        cursor = self.db.execute(
            """
            SELECT id, filename, title, author, path
            FROM pdfs
            WHERE id != ?
            """,
            (pdf_id,)
        )
        
        for row in cursor:
            target_id = row['id']
            filename = row['filename'] or ""
            title = row['title'] or ""
            author = row['author'] or ""
            path = row['path'] or ""
            
            confidence = 0.0
            reference_text = None
            
            # Method 1: File path mention (high confidence)
            if path and len(path) > 10 and path.lower() in source_text:
                confidence = 0.95
                reference_text = path
            
            # Method 2: Filename mention (high confidence)
            elif filename and len(filename) > 5 and filename.lower() in source_text:
                confidence = 0.90
                reference_text = filename
            
            # Method 3: Title mention (medium-high confidence)
            elif title and len(title) > 10 and title.lower() in source_text:
                confidence = 0.80
                reference_text = title
            
            # Method 4: Author mention (medium confidence)
            elif author and len(author) > 5 and author.lower() in source_text:
                confidence = 0.60
                reference_text = f"Author: {author}"
            
            # Method 5: Shared rare keywords (medium-low confidence)
            if confidence == 0.0:
                cursor2 = self.db.execute(
                    """
                    SELECT COUNT(*) as shared_rare_keywords
                    FROM pdf_keywords k1
                    JOIN pdf_keywords k2 ON k1.keyword = k2.keyword
                    WHERE k1.pdf_id = ? AND k2.pdf_id = ?
                    AND k1.tf_idf_score > 0.5
                    """,
                    (pdf_id, target_id)
                )
                
                row2 = cursor2.fetchone()
                shared_count = row2['shared_rare_keywords'] if row2 else 0
                
                if shared_count >= 5:
                    confidence = 0.40
                    reference_text = f"Shared {shared_count} important keywords"
            
            # Add reference if confidence above threshold
            if confidence >= 0.40:
                references.append((target_id, reference_text, confidence))
        
        return references
    
    def index_pdf_references(self, pdf_id: int):
        """
        Detect and store all references for a PDF.
        
        Args:
            pdf_id: PDF to analyze
        """
        references = self.auto_detect_references(pdf_id)
        
        for target_id, ref_text, confidence in references:
            try:
                self.db.execute(
                    """
                    INSERT OR IGNORE INTO pdf_references
                    (source_pdf_id, target_pdf_id, reference_type, reference_text, confidence)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (pdf_id, target_id, 'auto_detected', ref_text, confidence)
                )
            except Exception as e:
                logger.error(f"Failed to insert reference: {e}")
        
        self.db.commit()
        logger.info(f"Indexed {len(references)} references for PDF {pdf_id}")
    
    # ===== Keyword Extraction =====
    
    def extract_and_store_keywords(self, 
                                  pdf_id: int,
                                  top_n: int = 50,
                                  min_word_length: int = 3) -> List[Dict]:
        """
        Extract and store important keywords from PDF using TF-IDF.
        
        Args:
            pdf_id: PDF to analyze
            top_n: Number of top keywords to keep
            min_word_length: Minimum keyword length
        
        Returns:
            List of extracted keywords with scores
        """
        from sklearn.feature_extraction.text import TfidfVectorizer
        from ..core.arabic_text_processor import ArabicTextProcessor
        
        # Get PDF text
        cursor = self.db.execute(
            "SELECT extracted_text FROM pdfs WHERE id = ?",
            (pdf_id,)
        )
        row = cursor.fetchone()
        if not row or not row['extracted_text']:
            return []
        
        text = row['extracted_text']
        
        # Preprocess text
        processor = ArabicTextProcessor()
        cleaned_text = processor.preprocess(text)
        
        # Get all PDFs for IDF calculation
        cursor = self.db.execute("SELECT extracted_text FROM pdfs")
        all_texts = [r['extracted_text'] for r in cursor if r['extracted_text']]
        
        if len(all_texts) < 2:
            # Not enough documents for TF-IDF, use simple frequency
            words = cleaned_text.split()
            word_freq = {}
            for word in words:
                if len(word) >= min_word_length:
                    word_freq[word] = word_freq.get(word, 0) + 1
            
            # Normalize by max frequency
            max_freq = max(word_freq.values()) if word_freq else 1
            keywords = [
                {
                    'keyword': word,
                    'frequency': freq,
                    'tf_idf_score': freq / max_freq
                }
                for word, freq in sorted(word_freq.items(), 
                                        key=lambda x: x[1], 
                                        reverse=True)[:top_n]
            ]
        else:
            # Use TF-IDF
            vectorizer = TfidfVectorizer(
                max_features=top_n,
                min_df=1,
                ngram_range=(1, 2)
            )
            
            try:
                tfidf_matrix = vectorizer.fit_transform(all_texts)
                feature_names = vectorizer.get_feature_names_out()
                
                # Get scores for this PDF
                pdf_idx = all_texts.index(text)
                scores = tfidf_matrix[pdf_idx].toarray()[0]
                
                # Get top keywords
                top_indices = scores.argsort()[-top_n:][::-1]
                
                keywords = [
                    {
                        'keyword': feature_names[idx],
                        'frequency': int(scores[idx] * 100),  # Approximate
                        'tf_idf_score': float(scores[idx])
                    }
                    for idx in top_indices
                    if scores[idx] > 0
                ]
            except Exception as e:
                logger.error(f"TF-IDF failed: {e}")
                return []
        
        # Store in database
        for kw in keywords:
            try:
                self.db.execute(
                    """
                    INSERT OR REPLACE INTO pdf_keywords
                    (pdf_id, keyword, frequency, tf_idf_score)
                    VALUES (?, ?, ?, ?)
                    """,
                    (pdf_id, kw['keyword'], kw['frequency'], kw['tf_idf_score'])
                )
            except Exception as e:
                logger.error(f"Failed to insert keyword: {e}")
        
        self.db.commit()
        logger.info(f"Extracted {len(keywords)} keywords for PDF {pdf_id}")
        
        return keywords
    
    # ===== Dashboard Data =====
    
    def get_dashboard_data(self) -> Dict:
        """
        Get all data for analytics dashboard.
        
        Returns:
            Dict with overview, most opened, most referenced, recent activity
        """
        dashboard = {}
        
        # Overview stats
        cursor = self.db.execute("""
            SELECT 
                COUNT(*) as total_pdfs,
                SUM(CASE WHEN EXISTS(
                    SELECT 1 FROM pdf_opens WHERE pdf_id = pdfs.id
                ) THEN 1 ELSE 0 END) as opened_pdfs,
                (SELECT COUNT(*) FROM starred_pdfs) as starred_count,
                (SELECT COUNT(*) FROM pdf_opens) as total_opens,
                (SELECT COUNT(*) FROM pdf_references) as total_references
            FROM pdfs
        """)
        dashboard['overview'] = dict(cursor.fetchone())
        
        # Top 10 most opened
        dashboard['most_opened'] = self.get_most_opened_pdfs(10, 'all')
        
        # Top 10 most referenced
        dashboard['most_referenced'] = self.get_most_referenced_pdfs(10)
        
        # Recent activity (last 24 hours)
        cursor = self.db.execute("""
            SELECT 
                p.id, p.filename, p.title,
                po.opened_at
            FROM pdf_opens po
            JOIN pdfs p ON po.pdf_id = p.id
            WHERE po.opened_at >= datetime('now', '-1 day')
            ORDER BY po.opened_at DESC
            LIMIT 20
        """)
        dashboard['recent_activity'] = [dict(row) for row in cursor.fetchall()]
        
        # Starred PDFs
        cursor = self.db.execute("""
            SELECT 
                p.id, p.filename, p.title, p.path,
                sp.starred_at, sp.importance, sp.notes
            FROM starred_pdfs sp
            JOIN pdfs p ON sp.pdf_id = p.id
            ORDER BY sp.importance DESC, sp.starred_at DESC
            LIMIT 10
        """)
        dashboard['starred'] = [dict(row) for row in cursor.fetchall()]
        
        return dashboard
