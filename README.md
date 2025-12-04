# ZELDA: The Minish Cap Script Editor - Python Edition

A Python-based tool for translating and editing dialog scripts in The Legend of Zelda: The Minish Cap Game Boy Advance ROM file (CRC32 of ABCEBBB1). This is build on reverse engineering of a Java application "ZELDA: The Minish Cap Script Editor (ZMCSEditor) - Beta 0.2" to Python using tkinter for the GUI. It is not 100% perfect. I am fine with following the pareto principle, i spent 20% of the time for about 80% of the results. My aim was to have a playable Dutch version. I provide the code and tools here in the hopes it may prove useful to others, for example translating to other languages. Note: i do not provide the rom, be sure to make edits on your owned copy.

## Screenshots

<div align="center">
<td align="center"><img src="graphics/screenshot6.png" alt="GUI" width="800"></td>
<table>
<tr>
<td align="center"><img src="graphics/screenshot1.png" alt="Screenshot 1" width="400"></td>
<td align="center"><img src="graphics/screenshot2.png" alt="Screenshot 2" width="400"></td>
<td align="center"><img src="graphics/screenshot3.png" alt="Screenshot 3" width="400"></td>
</tr>
<tr>
<td align="center"><img src="graphics/screenshot4.png" alt="Screenshot 4" width="400"></td>
<td align="center"><img src="graphics/screenshot5.png" alt="Screenshot 5" width="400"></td>
</tr>
</table>
</div>

## Features

- **ROM File Support**: Read and write Minish Cap ROM file with script data preservation
- **AI-Powered Translation**: Automated translation system with LLM integration for Dutch localization
- **Translation optimization tools**: optimal placement of words sticking to the character limit
- **Dual-Pane Editing**: Side-by-side comparison of working and reference ROM scripts
- **Script Navigation**: Browse through all 80 script files
- **Character Encoding**: Full support for game-specific character tables and formatting codes
- **Translation Management**: Granular translation system with session resume and error recovery
- **Cross-Platform**: Runs on Windows, macOS, and Linux

## Requirements

### Basic Usage
- **Python 3.8 or later**
- **tkinter** (included with most Python installations)

### AI Translation System (Optional)
- **requests** - For LLM API communication
- **python-dotenv** - For environment variable management
- **API Key** - OpenAI-compatible API key

Install translation dependencies:
```bash
pip install requests python-dotenv
```

Or install all dependencies:
```bash
pip install -r requirements.txt
```

## Installation

1. **Clone or download the project files**
2. **Ensure Python 3.8+ is installed**
3. **Run the application**:

### Windows
```bash
cd ZMCSEditor
python src\main.py
```

### macOS/Linux
```bash
cd ZMCSEditor
python3 src/main.py
```

## Usage

### Getting Started

1. **Launch the application**
2. **Open a ROM file**: Click "Open ROM" or use File → Open ROM...
3. **Select a script** from the list on the left
4. **Edit dialog text** in the main editor panel
5. **Save changes** when ready

### Game-Specific Features

#### Character Encoding
The editor supports all Minish Cap character tables:
- **Basic characters** (ASCII, Japanese kana/kanji)
- **Button symbols** (Ⓐ, Ⓑ, Ⓛ, Ⓡ, directional arrows)
- **Special characters** (♪, ❤, various symbols)
- **Game tags** (colors, commands, formatting)

#### Game Tags
Common game tags you'll encounter:
- **Colors**: `[white]`, `[red]`, `[green]`, `[blue]`, `[black]`
- **Commands**: `[end:XX]`, `[snd:XX]`, `[dly:XX]` (where XX is hex value)
- **Raw hex**: `[0xXX]` for unknown or special bytes

## AI Translation System

The editor now includes an advanced AI-powered translation system for automated Dutch localization of game scripts. This system uses LLM (Large Language Model) APIs to provide high-quality translations while preserving game formatting and tags.

### Translation Features

#### **🤖 LLM Integration**
- OpenAI-compatible API support
- Individual script processing for better reliability
- Automatic session resume capability
- Comprehensive error handling and recovery

#### **📁 File Management**
- Organized translation folder structure (`/translation/`)
- Input CSVs: `Script01.csv`, `Script02.csv`, etc. (original English text)
- Output CSVs: `Script01_NL.csv`, `Script02_NL.csv`, etc. (translated Dutch text)
- Error tracking: Individual error files for failed translations
- Detailed logging: Complete session logs and summaries

#### **🔄 Smart Processing**
- Granular script-by-script translation (no batch failures)
- Resume interrupted translation sessions automatically
- Skip previously completed scripts
- Force re-translation option available

### Getting Started with Translation

#### **1. Environment Setup**
Create a `.env` file in the project root:
```env
OPENAI_API_KEY=your_openrouter_api_key
OPENAI_API_URL=https://openrouter.ai/api/v1
OPENAI_API_MODEL_TXT=Qwen/Qwen3-235B-A22B-Instruct-2507
```

#### **2. Translation Workflow**
1. **Load ROM**: Open your Minish Cap ROM file
2. **Test Connection**: Go to **Tools** → **Test Translation Connection**
3. **Start Translation**: Go to **Tools** → **Translate to Dutch...**
4. **Monitor Progress**: Watch the status bar for real-time updates
5. **Review Results**: Check the completion dialog for statistics
6. **Apply Translations**: Use **Load Dutch Translation** to apply results to ROM

#### **3. File Structure After Translation**
```
/translation/
├── translation_log.txt          # Detailed session log
├── translation_summary.txt      # Final results summary  
├── failed_scripts.txt          # List of failed scripts for retry
├── Script01.csv                 # Input: Script 1 original text
├── Script01_NL.csv             # Output: Script 1 translated text
├── Script01_ERROR.txt          # Error details (if translation failed)
├── Script02.csv                 # Input: Script 2 original text
├── Script02_NL.csv             # Output: Script 2 translated text
└── ...                         # Continues for all 80 scripts
```

#### Translation optimization tools

**Run optimise.py**: under ./translation for optimal word placement and creation of new lines, adhering to the character limit

### Translation Troubleshooting

#### **Connection Issues**
- Verify your API key in the `.env` file
- Test internet connectivity
- Use **Tools** → **Test Translation Connection** to diagnose

#### **Partial Translation Results**
- Check `failed_scripts.txt` for list of failed scripts
- Review individual `ScriptXX_ERROR.txt` files for error details
- Re-run translation to retry only failed scripts

## Project Structure

```
ZMCSEditor/
├── core/                        # Core ROM handling
│   ├── zmc_rom_io.py           # ROM file I/O operations
│   ├── zmc_tables.py           # Character encoding tables (with encoding fixes)
│   └── zmc_models.py           # Data structures
├── utils/                       # Utility modules
│   ├── zmc_script_manager.py   # Script management
│   ├── zmc_search.py           # Search engine
│   ├── llm_client.py           # LLM API client for translation
│   └── translation_manager.py  # Translation workflow management
├── ui/                         # User interface
│   ├── zmc_main_window.py      # Main application window
│   ├── zmc_editor_panel.py     # Script editor interface
│   ├── zmc_search_dialog.py    # Find/replace dialogs
│   └── zmc_preview.py          # Text preview panel
├── translation/                 # Translation system files
│   ├── Script01.csv            # Input scripts (English text)
│   ├── Script01_NL.csv         # Output scripts (Dutch text)
│   ├── ScriptXX_ERROR.txt      # Error files for failed translations
│   ├── translation_log.txt     # Detailed session logs
│   ├── translation_summary.txt # Final translation results
│   ├── failed_scripts.txt      # List of scripts that need retry
│   └── optimise.py             # Translation optimization tools
├── main.py                     # Application entry point
├── .env                        # Environment configuration (API keys)
├── .env.example                # Environment template
├── requirements.txt            # Python dependencies
├── test_connection.py          # Translation connection testing
├── test_encoding_fix.py        # Encoding fix verification
├── test_translation_system.py  # Translation system testing
├── TRANSLATION_SYSTEM.md       # Translation system documentation
└── README.md                   # This file
```

## ROM Compatibility

This editor is specifically designed for:
- **The Legend of Zelda: The Minish Cap (USA)**
- **GBA ROM format (.gba files)**
- **CRC32 of ABCEBBB1**

⚠️ **Important**: Always backup your ROM files before editing!

## Technical Details

### Character Encoding
The application uses multiple character tables to handle the game's custom text encoding:
- **Table 10**: Basic ASCII and Japanese characters
- **Table 80**: Extended Japanese characters  
- **Table 0CXX**: Button symbols
- **Table 0DXX**: Japanese kanji
- **Table 0FXX**: Special symbols and formatting

### ROM Structure
- **Script Offset**: 10165648 (English ROM)
- **Script Count**: 80 scripts total
- **Pointer Tables**: 4-byte little-endian pointers
- **Memory Management**: Automatic relocation for larger scripts

## Troubleshooting

### Common Issues

**"Invalid ROM file"**
- Ensure you're using a Minish Cap GBA ROM
- File must be uncompressed (.gba format)
- Try a different ROM dump if problems persist

**"Failed to load ROM"**
- Check file permissions (must be readable/writable)
- Ensure ROM file is not corrupted
- Close other applications that might be using the file

**"Python version error"**
- Upgrade to Python 3.8 or later
- Check that Python is properly installed

**GUI Issues**
- On Linux: Install tkinter package (`sudo apt-get install python3-tk`)
- On macOS: Use Python from python.org (not Homebrew) for better tkinter support

**Translation System Issues**

**"Translation hangs during save"**
- This was a known encoding bug (now fixed)
- Update to the latest version with encoding fixes
- Run `python test_encoding_fix.py` to verify the fix

**"API connection failed"**
- Check your `.env` file configuration (.env.example is provided)
- Verify your API key is valid and has credits
- Test connection using **Tools** → **Test Translation Connection**
- Check internet connectivity and firewall settings

**"Translation incomplete/partial results"**
- Check `failed_scripts.txt` for list of failed scripts
- Review `translation_log.txt` for detailed error information
- Re-run translation to retry only failed scripts
- Manually edit problematic CSV files if needed

**"Environment variables not found"**
- Ensure `.env` file exists in the project root directory
- Copy `.env.example` to `.env` and fill in your API details
- Install `python-dotenv`: `pip install python-dotenv`

### Performance Tips

- **Translation Speed**: Individual script processing is more reliable but takes longer
- **API Limits**: Respect rate limits; the system includes automatic retry with backoff

## Development

### Architecture
The application follows a modular design:
- **Core**: Low-level ROM and character handling
- **Utils**: High-level business logic
- **UI**: User interface components
- **Main**: Application entry point and error handling

### Adding Features
The codebase is structured to support extensions:
- **New character tables**: Add to `zmc_tables.py`
- **ROM formats**: Extend `zmc_rom_io.py`
- **UI components**: Create new modules in `ui/`
- **Search features**: Extend `zmc_search.py`

## License

This project is provided as-is for educational and preservation purposes. 
Please respect copyright laws regarding ROM files.

## Credits

- **Original Java version**: Created by the ROM hacking community: Joapeer (joapeer@gmail.com) & Solid_One (thesolidone@gmail.com)
- **The Legend of Zelda: The Minish Cap**: © Nintendo/Capcom

## Contributing

Contributions are welcome! Areas for improvement:
- **Graphics preview**: Tile-based rendering system
- **Additional ROM formats**: Support for other regions
- **Search**: More sophisticated pattern matching
- **Export formats**: Additional text export options
- **Testing**: Automated test suite

---

**Note**: This tool is for educational purposes. Always backup your ROM files and respect copyright laws.
