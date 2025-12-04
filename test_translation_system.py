#!/usr/bin/env python3
"""
Test script for the enhanced granular translation system.
"""

import os
import sys
from pathlib import Path

# Add the current directory to path to import our modules
sys.path.insert(0, str(Path(__file__).parent))

from utils.translation_manager import TranslationManager, TranslationResult
from core.zmc_models import ScriptData, DialogData
from dotenv import load_dotenv

def create_test_scripts():
    """Create test scripts for translation testing."""
    test_scripts = []
    
    # Create 3 test scripts with different dialog counts
    for script_id in range(3):
        script = ScriptData(script_id=script_id)
        
        # Add different numbers of dialogs to each script
        dialog_count = 2 + script_id  # Script 0: 2 dialogs, Script 1: 3 dialogs, Script 2: 4 dialogs
        
        for dialog_idx in range(dialog_count):
            dialog = DialogData(
                text=f"Hello world! This is dialog {dialog_idx + 1} in script {script_id + 1}.",
                dialog_index=dialog_idx
            )
            script.dialogs.append(dialog)
        
        test_scripts.append(script)
    
    return test_scripts

def test_csv_generation():
    """Test CSV generation for individual scripts."""
    print("=== CSV GENERATION TEST ===")
    
    translator = TranslationManager()
    test_scripts = create_test_scripts()
    
    print(f"Created {len(test_scripts)} test scripts")
    
    for script in test_scripts:
        csv_content = translator._generate_script_csv(script)
        print(f"\nScript {script.script_id + 1} CSV:")
        print(csv_content[:200] + "..." if len(csv_content) > 200 else csv_content)
    
    print()

def test_translation_directory():
    """Test translation directory setup."""
    print("=== TRANSLATION DIRECTORY TEST ===")
    
    translator = TranslationManager()
    
    # Setup directory
    translation_dir = translator._setup_translation_directory()
    print(f"Translation directory created: {translation_dir}")
    print(f"Directory exists: {translation_dir.exists()}")
    
    # Check if logger was created
    print(f"Logger initialized: {translator.logger is not None}")
    if translator.logger:
        translator.logger.log_info("Test log message")
        print(f"Log file exists: {translator.logger.log_file.exists()}")
    
    print()

def test_connection():
    """Test LLM connection."""
    print("=== CONNECTION TEST ===")
    
    translator = TranslationManager()
    success, message = translator.test_llm_connection()
    
    print(f"Connection successful: {success}")
    print(f"Message: {message}")
    print()

def test_session_resume():
    """Test session resume functionality."""
    print("=== SESSION RESUME TEST ===")
    
    translator = TranslationManager()
    translator._setup_translation_directory()
    
    # Create a fake processed file
    translation_dir = Path("translation")
    if translation_dir.exists():
        fake_file = translation_dir / "Script01_NL.csv"
        fake_file.write_text("Test content")
        
        # Test if script is detected as already processed
        is_processed = translator._is_script_already_processed(0)  # Script ID 0 = Script01
        print(f"Script 1 detected as already processed: {is_processed}")
        
        # Clean up
        fake_file.unlink()
    
    print()

def run_full_test():
    """Run a full test with mock data (no actual API calls)."""
    print("=== FULL SYSTEM TEST (NO API CALLS) ===")
    
    # Test all components
    test_csv_generation()
    test_translation_directory()
    test_connection()
    test_session_resume()
    
    print("✅ All tests completed!")

if __name__ == "__main__":
    print("Enhanced Translation System Test")
    print("=" * 50)
    
    # Load environment
    load_dotenv()
    
    # Run tests
    run_full_test()
    
    print("\nTest complete!")
    print("\nTo test with actual API calls:")
    print("1. Load a ROM in the main application")
    print("2. Use Tools -> Translate to Dutch...")
    print("3. Check the 'translation' folder for results")
