# Granular Translation System

## Overview
The ZELDA: The Minish Cap Script Editor features an enhanced translation system that processes scripts individually for better reliability, traceability, and error recovery. (optimising happens outside the editor GUI however)

### ✅ **Individual Script Processing**
- Each script is translated separately
- One API call per script
- Error isolation - one failed script doesn't affect others

### ✅ **Comprehensive File Management**
- **Translation Folder**: All files stored in `\translation\` subfolder
- **Input CSVs**: `Script01.csv`, `Script02.csv`, etc. (original text)  
- **Output CSVs**: `Script01_NL.csv`, `Script02_NL.csv`, etc. (translated text)
- **Error Files**: `Script01_ERROR.txt` for failed translations
- **Log Files**: `translation_log.txt` with detailed session information
- **Summary Files**: `translation_summary.txt` and `failed_scripts.txt`

### ✅ **Session Resume Capability**
- Automatically detects previously processed scripts
- Skips already translated scripts (resume interrupted sessions)
- Option to force re-translate if needed

### ✅ **Enhanced Error Handling**
- Detailed logging of every translation attempt
- Separate error files for each failed script
- API call tracking with response lengths
- Comprehensive warning and error reporting

## File Structure

```
/translation/
├── translation_log.txt          # Detailed session log
├── translation_summary.txt      # Final results summary  
├── failed_scripts.txt          # List of failed scripts for retry
├── Script01.csv                 # Input: Script 1 original text
├── Script01_NL.csv             # Output: Script 1 translated text
├── Script01_ERROR.txt          # Error details if translation failed
├── Script02.csv                 # Input: Script 2 original text
├── Script02_NL.csv             # Output: Script 2 translated text
└── ...                         # And so on for each script
```

## Usage Instructions

### 1. **Basic Translation**
1. Load your working ROM file
2. Go to **Tools** → **Translate to Dutch...**
3. Confirm the translation dialog (shows total scripts/dialogs)
4. Monitor progress in status bar
5. Review results in the completion dialog
6. Check the `translation` folder for detailed files

### 2. **Connection Testing**
- Use **Tools** → **Test Translation Connection**
- Verify API key, model, and connectivity before translation

### 3. **Session Resume**
- If translation is interrupted, simply restart
- System automatically skips already processed scripts
- Shows "skipped" message for previously completed scripts

### 4. **Error Recovery**
- Check `failed_scripts.txt` for list of failed scripts
- Review individual `ScriptXX_ERROR.txt` files for error details
- Fix issues and re-run translation (will only retry failed scripts)

## Translation Process

### **Step-by-Step Workflow:**
1. **Preparation**: Create translation folder, initialize logging
2. **Connection Test**: Verify LLM API connectivity  
3. **Script Processing**: For each script:
   - Check if already processed (resume capability)
   - Generate individual CSV file (`ScriptXX.csv`)
   - Send to LLM API with translation prompt
   - Save response to output CSV (`ScriptXX_NL.csv`)
   - Parse and apply translations to script data
   - Log success/failure with details
4. **Completion**: Generate summary files and final statistics

### **CSV Format:**
- **Input**: `"CHAPTER";"SUBINDEX";"TEXT_EN"`
- **Output**: `"CHAPTER";"SUBINDEX";"TEXT_NL"`
- Semicolon delimiters, quoted fields, proper CSV escaping

## Configuration

The system uses your existing `.env` configuration:
- `OPENAI_API_KEY`: Your OpenRouter API key
- `OPENAI_API_URL`: https://openrouter.ai/api/v1
- `OPENAI_API_MODEL_TXT`: Qwen/Qwen3-235B-A22B-Instruct-2507