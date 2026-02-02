-- PDF Organizer Database Schema
-- SQLite version 3.35+

-- Main PDFs table
CREATE TABLE IF NOT EXISTS pdfs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    path TEXT NOT NULL UNIQUE,
    filename TEXT NOT NULL,
    size_bytes INTEGER,
    page_count INTEGER,
    
    -- Metadata
    title TEXT,
    author TEXT,
    subject TEXT,
    keywords TEXT,
    creation_date TEXT,
    modification_date TEXT,
    
    -- Extracted content
    extracted_text TEXT,
    text_length INTEGER,
    
    -- Processing info
    thumbnail_path TEXT,
    indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_modified TIMESTAMP,
    
    -- Status
    extraction_status TEXT DEFAULT 'pending', -- pending, completed, failed
    error_message TEXT
);

-- Full-text search virtual table using FTS5
CREATE VIRTUAL TABLE IF NOT EXISTS pdfs_fts USING fts5(
    pdf_id UNINDEXED,
    filename,
    title,
    author,
    content,
    tokenize = 'unicode61 remove_diacritics 2'
);

-- Classifications table
CREATE TABLE IF NOT EXISTS classifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf_id INTEGER NOT NULL,
    subject TEXT NOT NULL,
    confidence REAL DEFAULT 0.0,
    method TEXT, -- tfidf, embeddings, manual
    classified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE
);

-- Usage statistics table
CREATE TABLE IF NOT EXISTS usage_stats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf_id INTEGER NOT NULL,
    event_type TEXT NOT NULL, -- open, read, search_result
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    duration_seconds INTEGER, -- For read events
    metadata TEXT, -- JSON for additional info
    
    FOREIGN KEY (pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE
);

-- Starred/Favorite PDFs
CREATE TABLE IF NOT EXISTS starred_pdfs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf_id INTEGER NOT NULL UNIQUE,
    starred_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT,
    
    FOREIGN KEY (pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE
);

-- AI-generated summaries cache
CREATE TABLE IF NOT EXISTS ai_summaries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf_id INTEGER NOT NULL UNIQUE,
    text_hash TEXT NOT NULL,
    overview TEXT,
    key_points TEXT, -- JSON array
    language TEXT,
    document_type TEXT,
    chunks_processed INTEGER,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    user_approved BOOLEAN DEFAULT 0, -- User permission to save
    
    FOREIGN KEY (pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE
);

-- Search history
CREATE TABLE IF NOT EXISTS search_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query TEXT NOT NULL,
    results_count INTEGER,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Page-level index for precise highlighting
CREATE TABLE IF NOT EXISTS pdf_pages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf_id INTEGER NOT NULL,
    page_number INTEGER NOT NULL,
    text_content TEXT,
    word_count INTEGER,
    char_offsets TEXT,  -- JSON: word positions
    
    FOREIGN KEY (pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE,
    UNIQUE(pdf_id, page_number)
);

-- Word position index for highlighting
CREATE TABLE IF NOT EXISTS word_positions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf_id INTEGER NOT NULL,
    page_number INTEGER NOT NULL,
    word TEXT NOT NULL,
    position INTEGER NOT NULL,  -- Character offset in page
    length INTEGER NOT NULL,     -- Word length
    normalized_word TEXT NOT NULL,  -- Without diacritics
    
    FOREIGN KEY (pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE
);

-- Search events for analytics and ranking
CREATE TABLE IF NOT EXISTS search_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf_id INTEGER NOT NULL,
    query TEXT NOT NULL,
    clicked BOOLEAN DEFAULT 0,
    position_in_results INTEGER,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE
);

-- PDF interactions for ranking
CREATE TABLE IF NOT EXISTS pdf_interactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf_id INTEGER NOT NULL,
    event_type TEXT NOT NULL,  -- 'open', 'read', 'star'
    duration_seconds INTEGER,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE
);

-- Application settings/preferences
CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_pdfs_path ON pdfs(path);
CREATE INDEX IF NOT EXISTS idx_pdfs_filename ON pdfs(filename);
CREATE INDEX IF NOT EXISTS idx_pdfs_indexed_at ON pdfs(indexed_at);
CREATE INDEX IF NOT EXISTS idx_classifications_pdf_id ON classifications(pdf_id);
CREATE INDEX IF NOT EXISTS idx_classifications_subject ON classifications(subject);
CREATE INDEX IF NOT EXISTS idx_usage_stats_pdf_id ON usage_stats(pdf_id);
CREATE INDEX IF NOT EXISTS idx_usage_stats_event_type ON usage_stats(event_type);
CREATE INDEX IF NOT EXISTS idx_usage_stats_timestamp ON usage_stats(timestamp);
CREATE INDEX IF NOT EXISTS idx_starred_pdfs_pdf_id ON starred_pdfs(pdf_id);
CREATE INDEX IF NOT EXISTS idx_word_positions_word ON word_positions(normalized_word);
CREATE INDEX IF NOT EXISTS idx_word_positions_pdf ON word_positions(pdf_id, page_number);
CREATE INDEX IF NOT EXISTS idx_search_events_query ON search_events(query);
CREATE INDEX IF NOT EXISTS idx_search_events_pdf ON search_events(pdf_id);
CREATE INDEX IF NOT EXISTS idx_pdf_interactions_pdf ON pdf_interactions(pdf_id, event_type);
CREATE INDEX IF NOT EXISTS idx_pdf_pages_pdf ON pdf_pages(pdf_id);

-- Views for common queries

-- View: PDFs with their primary classification
CREATE VIEW IF NOT EXISTS pdfs_with_classification AS
SELECT 
    p.*,
    c.subject,
    c.confidence,
    c.method AS classification_method
FROM pdfs p
LEFT JOIN (
    -- Get the classification with highest confidence for each PDF
    SELECT pdf_id, subject, confidence, method
    FROM classifications c1
    WHERE confidence = (
        SELECT MAX(confidence)
        FROM classifications c2
        WHERE c1.pdf_id = c2.pdf_id
    )
) c ON p.id = c.pdf_id;

-- View: PDF statistics summary
CREATE VIEW IF NOT EXISTS pdf_stats_summary AS
SELECT 
    p.id,
    p.filename,
    p.path,
    COUNT(DISTINCT CASE WHEN us.event_type = 'open' THEN us.id END) AS open_count,
    COUNT(DISTINCT CASE WHEN us.event_type = 'read' THEN us.id END) AS read_count,
    SUM(CASE WHEN us.event_type = 'read' THEN COALESCE(us.duration_seconds, 0) ELSE 0 END) AS total_read_seconds,
    MAX(us.timestamp) AS last_accessed,
    CASE WHEN sp.pdf_id IS NOT NULL THEN 1 ELSE 0 END AS is_starred
FROM pdfs p
LEFT JOIN usage_stats us ON p.id = us.pdf_id
LEFT JOIN starred_pdfs sp ON p.id = sp.pdf_id
GROUP BY p.id;

-- View: Most referenced PDFs (appearing in search results)
CREATE VIEW IF NOT EXISTS most_referenced_pdfs AS
SELECT 
    p.id,
    p.filename,
    p.path,
    COUNT(us.id) AS reference_count
FROM pdfs p
JOIN usage_stats us ON p.id = us.pdf_id
WHERE us.event_type = 'search_result'
GROUP BY p.id
ORDER BY reference_count DESC;

-- Triggers to maintain FTS index

-- Trigger: Insert into FTS when PDF is added
CREATE TRIGGER IF NOT EXISTS pdfs_ai AFTER INSERT ON pdfs
BEGIN
    INSERT INTO pdfs_fts(pdf_id, filename, title, author, content)
    VALUES (NEW.id, NEW.filename, NEW.title, NEW.author, NEW.extracted_text);
END;

-- Trigger: Update FTS when PDF is updated
CREATE TRIGGER IF NOT EXISTS pdfs_au AFTER UPDATE ON pdfs
BEGIN
    UPDATE pdfs_fts
    SET filename = NEW.filename,
        title = NEW.title,
        author = NEW.author,
        content = NEW.extracted_text
    WHERE pdf_id = NEW.id;
END;

-- Trigger: Delete from FTS when PDF is deleted
CREATE TRIGGER IF NOT EXISTS pdfs_ad AFTER DELETE ON pdfs
BEGIN
    DELETE FROM pdfs_fts WHERE pdf_id = OLD.id;
END;

-- ============================================
-- Analytics Tables
-- ============================================

-- PDF Opens Tracking
CREATE TABLE IF NOT EXISTS pdf_opens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf_id INTEGER NOT NULL,
    opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    session_duration_seconds INTEGER,
    close_method TEXT,
    
    FOREIGN KEY (pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_pdf_opens_pdf_id ON pdf_opens(pdf_id);
CREATE INDEX IF NOT EXISTS idx_pdf_opens_timestamp ON pdf_opens(opened_at);
CREATE INDEX IF NOT EXISTS idx_opens_pdf_time ON pdf_opens(pdf_id, opened_at DESC);

-- PDF References (Citations, Links, Keywords)
CREATE TABLE IF NOT EXISTS pdf_references (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_pdf_id INTEGER NOT NULL,
    target_pdf_id INTEGER NOT NULL,
    reference_type TEXT NOT NULL,
    reference_text TEXT,
    confidence REAL DEFAULT 1.0,
    page_number INTEGER,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (source_pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE,
    FOREIGN KEY (target_pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE,
    
    UNIQUE(source_pdf_id, target_pdf_id, reference_type, reference_text)
);

CREATE INDEX IF NOT EXISTS idx_references_source ON pdf_references(source_pdf_id);
CREATE INDEX IF NOT EXISTS idx_references_target ON pdf_references(target_pdf_id);
CREATE INDEX IF NOT EXISTS idx_references_type ON pdf_references(reference_type);
CREATE INDEX IF NOT EXISTS idx_refs_target_type ON pdf_references(target_pdf_id, reference_type);

-- PDF Keywords (for similarity analysis)
CREATE TABLE IF NOT EXISTS pdf_keywords (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf_id INTEGER NOT NULL,
    keyword TEXT NOT NULL,
    frequency INTEGER DEFAULT 1,
    tf_idf_score REAL,
    
    FOREIGN KEY (pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE,
    UNIQUE(pdf_id, keyword)
);

CREATE INDEX IF NOT EXISTS idx_keywords_pdf ON pdf_keywords(pdf_id);
CREATE INDEX IF NOT EXISTS idx_keywords_keyword ON pdf_keywords(keyword);
CREATE INDEX IF NOT EXISTS idx_keywords_tfidf ON pdf_keywords(tf_idf_score DESC);
CREATE INDEX IF NOT EXISTS idx_keywords_pdf_tfidf ON pdf_keywords(pdf_id, tf_idf_score DESC);

-- Keyword Co-occurrence (for PDF similarity)
CREATE TABLE IF NOT EXISTS keyword_cooccurrence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    keyword1 TEXT NOT NULL,
    keyword2 TEXT NOT NULL,
    cooccurrence_count INTEGER DEFAULT 1,
    
    CHECK(keyword1 < keyword2),
    UNIQUE(keyword1, keyword2)
);

CREATE INDEX IF NOT EXISTS idx_cooccur_k1 ON keyword_cooccurrence(keyword1);
CREATE INDEX IF NOT EXISTS idx_cooccur_k2 ON keyword_cooccurrence(keyword2);

-- Reading Sessions (detailed tracking)
CREATE TABLE IF NOT EXISTS reading_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf_id INTEGER NOT NULL,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP,
    duration_seconds INTEGER,
    pages_viewed TEXT,
    max_page_reached INTEGER,
    completion_percentage REAL,
    
    FOREIGN KEY (pdf_id) REFERENCES pdfs(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sessions_pdf ON reading_sessions(pdf_id);
CREATE INDEX IF NOT EXISTS idx_sessions_duration ON reading_sessions(duration_seconds DESC);

-- Analytics Cache (pre-computed metrics)
CREATE TABLE IF NOT EXISTS analytics_cache (
    metric_name TEXT PRIMARY KEY,
    metric_value TEXT,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ttl_seconds INTEGER DEFAULT 3600
);

-- ============================================
-- Analytics Views
-- ============================================

-- View: PDF Open Stats
CREATE VIEW IF NOT EXISTS v_pdf_open_stats AS
SELECT 
    p.id,
    p.filename,
    p.title,
    p.path,
    COUNT(po.id) as open_count,
    SUM(po.session_duration_seconds) as total_read_seconds,
    AVG(po.session_duration_seconds) as avg_session_seconds,
    MAX(po.opened_at) as last_opened,
    MIN(po.opened_at) as first_opened
FROM pdfs p
LEFT JOIN pdf_opens po ON p.id = po.pdf_id
GROUP BY p.id;

-- View: PDF Reference Stats
CREATE VIEW IF NOT EXISTS v_pdf_reference_stats AS
SELECT 
    p.id,
    p.filename,
    p.title,
    p.path,
    COUNT(DISTINCT pr_in.id) as incoming_references,
    COUNT(DISTINCT pr_out.id) as outgoing_references,
    COUNT(DISTINCT pr_in.source_pdf_id) as cited_by_count,
    COUNT(DISTINCT pr_out.target_pdf_id) as cites_count
FROM pdfs p
LEFT JOIN pdf_references pr_in ON p.id = pr_in.target_pdf_id
LEFT JOIN pdf_references pr_out ON p.id = pr_out.source_pdf_id
GROUP BY p.id;

-- View: PDF Popularity Score
CREATE VIEW IF NOT EXISTS v_pdf_popularity AS
SELECT 
    p.id,
    p.filename,
    p.title,
    COALESCE(os.open_count, 0) as open_count,
    COALESCE(os.total_read_seconds, 0) as total_read_seconds,
    COALESCE(rs.incoming_references, 0) as incoming_references,
    COALESCE(rs.outgoing_references, 0) as outgoing_references,
    CASE WHEN sp.pdf_id IS NOT NULL THEN 1 ELSE 0 END as is_starred,
    COALESCE(sp.importance, 0) as star_importance,
    (
        COALESCE(os.open_count, 0) * 1.0 +
        COALESCE(os.total_read_seconds, 0) / 60.0 +
        COALESCE(rs.incoming_references, 0) * 5.0 +
        CASE WHEN sp.pdf_id IS NOT NULL THEN 10.0 ELSE 0 END +
        COALESCE(sp.importance, 0) * 2.0
    ) as popularity_score
FROM pdfs p
LEFT JOIN v_pdf_open_stats os ON p.id = os.id
LEFT JOIN v_pdf_reference_stats rs ON p.id = rs.id
LEFT JOIN starred_pdfs sp ON p.id = sp.pdf_id;

-- View: Related PDFs (shared keywords)
CREATE VIEW IF NOT EXISTS v_related_pdfs AS
SELECT 
    k1.pdf_id as pdf1_id,
    k2.pdf_id as pdf2_id,
    COUNT(*) as shared_keywords,
    GROUP_CONCAT(k1.keyword, ', ') as common_keywords
FROM pdf_keywords k1
JOIN pdf_keywords k2 ON k1.keyword = k2.keyword AND k1.pdf_id < k2.pdf_id
GROUP BY k1.pdf_id, k2.pdf_id
HAVING shared_keywords >= 3
ORDER BY shared_keywords DESC;

-- Initial data

-- Insert default subjects
INSERT OR IGNORE INTO app_settings (key, value) VALUES 
    ('last_indexed_folder', NULL),
    ('app_version', '1.0.0'),
    ('database_version', '1'),
    ('first_run', '1');
