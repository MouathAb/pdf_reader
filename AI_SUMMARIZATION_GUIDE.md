# AI PDF Summarization Feature - User Guide

## 🤖 Overview

Your PDF Reader now includes a powerful **local AI summarization** feature that automatically generates concise summaries of your PDF documents - completely offline, with no cloud connectivity required.

## 🔒 Privacy First

- **100% Local Processing**: All AI processing happens on your computer
- **No Internet Required**: Works completely offline
- **Zero Data Transmission**: Your documents never leave your device
- **No Telemetry**: We don't track what you read or summarize

## ✨ Features

### Automatic Summarization
When you open a PDF, the AI:
- Extracts and analyzes the document text
- Identifies key points and main themes
- Generates a concise overview (max 120 words)
- Detects document type (research paper, report, legal, medical, etc.)
- Auto-detects language (Arabic or English)

### Smart Caching
- Summaries are saved locally after first generation
- Instant loading on subsequent opens
- User permission required before saving
- Cache cleared when document changes

### Summary Panel UI
The right-side panel shows:
- **🤖 AI Summary** header
- **Document Type** badge (research paper, report, etc.)
- **Key Points** (3-5 bullet points)
- **Overview** paragraph
- **Action Buttons**:
  - 🔄 Regenerate: Create new summary
  - 📋 Copy: Copy summary to clipboard

## 🚀 Getting Started

### Step 1: Install LLM Dependencies

The AI feature requires `llama-cpp-python`:

```bash
# Activate virtual environment
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate  # Windows

# Install llama-cpp-python
pip install llama-cpp-python
```

### Step 2: Download an LLM Model

You need a GGUF format model. Recommended options:

#### Small & Fast (Recommended)
- **TinyLlama 1.1B** (~600MB)
  - Download: [TinyLlama-1.1B-Chat-v1.0.Q4_K_M.gguf](https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF)
  - Good balance of speed and quality
  - Works on most hardware

#### Better Quality
- **Llama-3.2-1B-Instruct** (~800MB)
  - Download: [Llama-3.2-1B-Instruct.Q4_K_M.gguf](https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF)
  - Higher quality summaries
  - Slightly slower

#### Larger (Better Arabic Support)
- **Llama-3.2-3B-Instruct** (~2GB)
  - Download: [Llama-3.2-3B-Instruct.Q4_K_M.gguf](https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF)
  - Best quality
  - Requires more RAM

### Step 3: Place Model File

Put the downloaded `.gguf` file in:
```
~/.pdf_reader/models/
```

Or any location and specify in config:
```yaml
# config.yaml
ai:
  llm_model_path: "/path/to/your/model.gguf"
  auto_summarize: true
```

### Step 4: Open a PDF

1. Open any PDF in the reader
2. The AI summary panel appears on the right
3. Click **"✨ إنشاء ملخص"** (Generate Summary)
4. Choose to save or generate once
5. Wait 5-10 seconds for processing
6. View your AI-generated summary!

## 📖 Usage Guide

### First-Time Generation

When opening a PDF for the first time:

1. **Permission Prompt** appears:
   ```
   لم يتم العثور على ملخص محفوظ
   هل تريد إنشاء ملخص جديد؟
   (سيتم حفظه محليًا لإعادة الاستخدام)
   ```

2. **Two Options**:
   - **إنشاء ملخص** (Generate & Save): Creates summary and saves for reuse
   - **إنشاء بدون حفظ** (Generate Once): Creates but doesn't save

3. **Progress Indicator** shows:
   - جاري تحميل النموذج... (Loading model)
   - تحليل المستند... (Analyzing document)
   - معالجة الجزء X/Y... (Processing chunk X/Y)
   - دمج الملخصات... (Merging summaries)
   - اكتمل! (Complete!)

### Using the Summary

Once generated, you can:

- **Read Key Points**: Quick bullet-point overview
- **Read Full Overview**: Detailed paragraph summary
- **Regenerate**: Click 🔄 to create a new summary with different phrasing
- **Copy**: Click 📋 to copy summary to clipboard for use elsewhere

### Document Type Detection

The AI automatically detects:
- 📄 **Research Paper**: Academic papers with abstract, methodology, results
- 📊 **Report**: Business or technical reports
- ⚖️ **Legal Document**: Contracts, agreements, legal texts
- 🏥 **Medical**: Medical records, diagnoses, prescriptions
- 📑 **General**: Other document types

## ⚙️ Configuration

### Model Settings

Edit `config.yaml`:

```yaml
ai:
  # Path to GGUF model file
  llm_model_path: "~/.pdf_reader/models/TinyLlama-1.1B-Chat-v1.0.Q4_K_M.gguf"
  
  # Auto-generate summary on PDF open
  auto_summarize: true
  
  # Context window size (tokens)
  context_size: 2048
  
  # CPU threads for inference
  num_threads: 4
  
  # Chunk size for long documents
  chunk_size: 2000
  
  # Chunk overlap
  chunk_overlap: 200
```

### Disable Auto-Summary

If you prefer manual summarization:

```yaml
ai:
  auto_summarize: false
```

Then click a button in the panel to generate on demand.

## 🔧 Troubleshooting

### "ميزة الذكاء الاصطناعي غير متوفرة"

**Cause**: `llama-cpp-python` not installed

**Solution**:
```bash
pip install llama-cpp-python
```

### "لم يتم العثور على نموذج الذكاء الاصطناعي"

**Cause**: No GGUF model file found

**Solution**:
1. Download a model (see Step 2 above)
2. Place in `~/.pdf_reader/models/`
3. Or set path in `config.yaml`

### Summary Generation is Slow

**Causes & Solutions**:

1. **Large PDF**: 
   - Normal for 100+ page documents
   - Uses chunking (processes 10 chunks max)
   - Wait time: ~30-60 seconds

2. **Large Model**:
   - Switch to smaller model (TinyLlama)
   - Reduce `context_size` in config

3. **Low RAM**:
   - Close other applications
   - Use Q4 quantization models (smaller)

### Summary Quality is Poor

**Solutions**:
1. **Use Larger Model**: Switch to Llama-3.2-3B
2. **Regenerate**: Click 🔄 for different result
3. **Check Language**: Works best with English and Arabic
4. **Document Quality**: OCR text may have errors

### Application Freezes During Generation

**Cause**: Model loading or inference blocking UI

**Solution**:
- Wait for initial model load (30-60 seconds first time)
- Subsequent generations are faster
- Progress bar shows it's working
- Don't close the application

## 💡 Tips & Best Practices

### Performance Optimization

1. **First Run**: Initial model load takes 30-60 seconds
2. **Keep Model Loaded**: Don't close app between PDFs
3. **Use Smaller Models**: TinyLlama is fastest
4. **Limit Document Size**: Best for <100 pages
5. **Close Other Apps**: Free up RAM for AI processing

### Best Results

1. **Clear Text**: PDFs with good text extraction work best
2. **Language Match**: Best with English or Arabic documents
3. **Document Structure**: Works better with structured documents (reports, papers)
4. **Save Summaries**: Enable saving to avoid regenerating

### Privacy & Security

1. **Offline Only**: Disconnect internet if paranoid - still works!
2. **Local Storage**: All data in `data/pdf_library.db`
3. **No Logging**: Document content never logged
4. **Delete Summaries**: Remove from `ai_summaries` table if needed

## 📊 Performance Benchmarks

### Hardware Requirements

**Minimum**:
- CPU: Dual-core processor
- RAM: 4GB available
- Storage: 1GB for model

**Recommended**:
- CPU: Quad-core processor
- RAM: 8GB available
- Storage: 2GB for larger models

### Speed Expectations

| Document Size | Model Size | Time |
|--------------|------------|------|
| 1-10 pages   | TinyLlama  | 5-10s |
| 10-50 pages  | TinyLlama  | 10-30s |
| 50-100 pages | TinyLlama  | 30-60s |
| 1-10 pages   | Llama-3.2-3B | 10-20s |
| 10-50 pages  | Llama-3.2-3B | 30-90s |

### Model Comparison

| Model | Size | RAM | Speed | Quality | Arabic |
|-------|------|-----|-------|---------|--------|
| TinyLlama 1.1B | 600MB | 2GB | ⚡⚡⚡ | ⭐⭐⭐ | ⭐⭐ |
| Llama-3.2-1B | 800MB | 3GB | ⚡⚡ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| Llama-3.2-3B | 2GB | 6GB | ⚡ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |

## 🗄️ Data Storage

### Database Schema

Summaries are cached in SQLite:

```sql
CREATE TABLE ai_summaries (
    id INTEGER PRIMARY KEY,
    pdf_id INTEGER,
    text_hash TEXT,        -- SHA256 of document text
    overview TEXT,         -- Main summary paragraph
    key_points TEXT,       -- JSON array of bullet points
    language TEXT,         -- 'ar' or 'en'
    document_type TEXT,    -- 'research_paper', 'report', etc.
    chunks_processed INT,  -- Number of chunks processed
    generated_at TIMESTAMP,
    user_approved BOOLEAN  -- User gave permission to save
);
```

### Cache Management

**View Cached Summaries**:
```sql
SELECT COUNT(*) FROM ai_summaries WHERE user_approved = 1;
```

**Clear Cache**:
```sql
DELETE FROM ai_summaries;
```

**Storage Size**: ~1-5KB per summary

## 🔄 Updates & Maintenance

### Updating Models

1. Download new model version
2. Replace old `.gguf` file
3. Update `config.yaml` if path changed
4. Restart application

### Updating llama-cpp-python

```bash
pip install --upgrade llama-cpp-python
```

## 🆘 Support

### Getting Help

1. **Check Logs**: Look in console for error messages
2. **Model Issues**: Verify GGUF file is valid
3. **Memory Issues**: Try smaller model
4. **Quality Issues**: Try larger model or regenerate

### Reporting Issues

Include:
- Model name and size
- Document size (pages)
- Error messages from console
- Hardware specs (CPU, RAM)

## 🌟 Future Enhancements

Planned features:
- [ ] GPU acceleration support
- [ ] Multiple summary lengths (short/medium/long)
- [ ] Custom prompts for specific document types
- [ ] Multi-language support beyond English/Arabic
- [ ] Export summaries to markdown/text files
- [ ] Compare summaries from different models

## 📚 Technical Details

### How It Works

1. **Text Extraction**: PyMuPDF extracts text from all pages
2. **Chunking**: Long documents split into ~2000 char chunks
3. **Map Phase**: Each chunk summarized independently
4. **Reduce Phase**: Chunk summaries combined into final summary
5. **Post-Processing**: Extract key points and detect document type
6. **Caching**: Save to database with text hash

### LLM Technology

- **Engine**: llama.cpp (C++ backend)
- **Binding**: llama-cpp-python
- **Models**: GGUF quantized models
- **Quantization**: Q4_K_M (4-bit with K-means)
- **Context**: 2048 tokens default
- **Generation**: Greedy decoding, low temperature

### Privacy Implementation

- No network calls in LLM service
- No telemetry or analytics
- Text not logged or stored except in cache
- Cache opt-in with user permission
- All processing in-memory, cleared after generation

---

**Version**: 2.0.0  
**Last Updated**: December 2025  
**Feature Status**: ✅ Stable - Production Ready
