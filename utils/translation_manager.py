"""
Enhanced Translation Manager for individual script processing.

This module handles granular translation of game scripts with comprehensive
logging, individual CSV files, and session resume capabilities.
"""

import csv
import json
import time
from datetime import datetime
from io import StringIO
from typing import List, Dict, Tuple, Optional, Callable, Any
from pathlib import Path

from utils.llm_client import LLMClient, LLMClientError
from core.zmc_models import ScriptData, DialogData


class TranslationError(Exception):
    """Exception raised for translation-specific errors."""
    pass


class TranslationLogger:
    """Handles comprehensive logging for translation sessions."""
    
    def __init__(self, translation_dir: Path):
        self.translation_dir = translation_dir
        self.log_file = translation_dir / "translation_log.txt"
        self.session_start = datetime.now()
        
        # Initialize log file
        self._write_log(f"=== TRANSLATION SESSION STARTED ===")
        self._write_log(f"Start Time: {self.session_start}")
        self._write_log(f"Translation Directory: {translation_dir}")
        self._write_log("")
    
    def _write_log(self, message: str):
        """Write message to log file with timestamp."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {message}\n")
    
    def log_info(self, message: str):
        """Log an info message."""
        self._write_log(f"INFO: {message}")
    
    def log_warning(self, message: str):
        """Log a warning message."""
        self._write_log(f"WARN: {message}")
    
    def log_error(self, message: str):
        """Log an error message."""
        self._write_log(f"ERROR: {message}")
    
    def log_script_start(self, script_id: int, dialog_count: int):
        """Log the start of script processing."""
        self._write_log(f"--- Processing Script {script_id + 1} ({dialog_count} dialogs) ---")
    
    def log_script_success(self, script_id: int, translated_count: int):
        """Log successful script processing."""
        self._write_log(f"SUCCESS: Script {script_id + 1} - {translated_count} dialogs translated")
    
    def log_script_failure(self, script_id: int, error: str):
        """Log failed script processing."""
        self._write_log(f"FAILED: Script {script_id + 1} - {error}")
    
    def log_api_call(self, script_id: int, success: bool, response_length: int = 0):
        """Log API call details."""
        status = "SUCCESS" if success else "FAILED"
        self._write_log(f"API Call Script {script_id + 1}: {status} (response: {response_length} chars)")
    
    def log_session_end(self, total_scripts: int, successful_scripts: int, total_dialogs: int, translated_dialogs: int):
        """Log session completion."""
        self._write_log("")
        self._write_log("=== TRANSLATION SESSION COMPLETED ===")
        self._write_log(f"End Time: {datetime.now()}")
        duration = datetime.now() - self.session_start
        self._write_log(f"Duration: {duration}")
        self._write_log(f"Scripts Processed: {successful_scripts}/{total_scripts}")
        self._write_log(f"Dialogs Translated: {translated_dialogs}/{total_dialogs}")
        success_rate = (translated_dialogs / total_dialogs * 100) if total_dialogs > 0 else 0
        self._write_log(f"Success Rate: {success_rate:.1f}%")


class TranslationResult:
    """Enhanced result of a translation operation."""
    
    def __init__(self):
        self.success = False
        self.translated_count = 0
        self.total_count = 0
        self.processed_scripts = 0
        self.total_scripts = 0
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.failed_scripts: List[int] = []
        self.successful_scripts: List[int] = []
        self.skipped_scripts: List[int] = []
    
    def add_error(self, message: str):
        """Add an error message."""
        self.errors.append(message)
    
    def add_warning(self, message: str):
        """Add a warning message."""
        self.warnings.append(message)
    
    def mark_script_success(self, script_id: int, dialog_count: int):
        """Mark a script as successfully processed."""
        self.successful_scripts.append(script_id)
        self.processed_scripts += 1
        self.translated_count += dialog_count
    
    def mark_script_failed(self, script_id: int):
        """Mark a script as failed."""
        self.failed_scripts.append(script_id)
        self.processed_scripts += 1
    
    def mark_script_skipped(self, script_id: int, reason: str):
        """Mark a script as skipped."""
        self.skipped_scripts.append(script_id)
        self.add_warning(f"Script {script_id + 1} skipped: {reason}")
    
    def get_summary(self) -> str:
        """Get a detailed summary of the translation results."""
        success_rate = (self.translated_count / self.total_count * 100) if self.total_count > 0 else 0
        
        if success_rate >= 95:
            summary = f"✅ Translation completed successfully!\n"
        elif success_rate >= 80:
            summary = f"⚠️ Translation mostly completed with some issues.\n"
        else:
            summary = f"❌ Translation completed with significant issues.\n"
        
        summary += f"📊 Results: {self.translated_count}/{self.total_count} dialogs ({success_rate:.1f}%)\n"
        summary += f"📄 Scripts: {len(self.successful_scripts)} successful, {len(self.failed_scripts)} failed"
        
        if self.skipped_scripts:
            summary += f", {len(self.skipped_scripts)} skipped"
        
        if self.warnings:
            summary += f"\n\n⚠️ Warnings ({len(self.warnings)}):"
            for warning in self.warnings[:3]:
                summary += f"\n• {warning}"
            if len(self.warnings) > 3:
                summary += f"\n• ... and {len(self.warnings) - 3} more warnings"
        
        if self.errors:
            summary += f"\n\n❌ Errors ({len(self.errors)}):"
            for error in self.errors[:3]:
                summary += f"\n• {error}"
            if len(self.errors) > 3:
                summary += f"\n• ... and {len(self.errors) - 3} more errors"
        
        if self.failed_scripts:
            failed_list = ', '.join([str(s + 1) for s in self.failed_scripts[:10]])
            summary += f"\n\n🔧 Failed Scripts: {failed_list}"
            if len(self.failed_scripts) > 10:
                summary += f" (and {len(self.failed_scripts) - 10} more)"
        
        return summary


class TranslationManager:
    """Enhanced translation manager with granular script processing."""
    
    def __init__(self):
        """Initialize the translation manager."""
        self.llm_client = LLMClient()
        
        # Callbacks for progress updates
        self.progress_callback: Optional[Callable[[int, str], None]] = None
        self.status_callback: Optional[Callable[[str], None]] = None
        
        # Translation directory and logger
        self.translation_dir: Optional[Path] = None
        self.logger: Optional[TranslationLogger] = None
    
    def set_progress_callback(self, callback: Callable[[int, str], None]):
        """Set callback for progress updates."""
        self.progress_callback = callback
    
    def set_status_callback(self, callback: Callable[[str], None]):
        """Set callback for status updates."""
        self.status_callback = callback
    
    def _update_progress(self, percentage: int, message: str = ""):
        """Update progress if callback is set."""
        if self.progress_callback:
            self.progress_callback(percentage, message)
    
    def _update_status(self, message: str):
        """Update status if callback is set."""
        if self.status_callback:
            self.status_callback(message)
        if self.logger:
            self.logger.log_info(message)
    
    def _setup_translation_directory(self) -> Path:
        """Create and setup the translation directory."""
        translation_dir = Path("translation")
        translation_dir.mkdir(exist_ok=True)
        
        self.translation_dir = translation_dir
        self.logger = TranslationLogger(translation_dir)
        
        return translation_dir
    
    def _generate_script_csv(self, script: ScriptData) -> str:
        """Generate CSV content for a single script."""
        output = StringIO()
        writer = csv.writer(output, delimiter=';', quoting=csv.QUOTE_ALL)
        
        # Write header
        writer.writerow(['CHAPTER', 'SUBINDEX', 'TEXT_EN'])
        
        # Write script data
        chapter = script.script_id + 1  # 1-based numbering
        for dialog_index, dialog in enumerate(script.dialogs):
            subindex = dialog_index + 1  # 1-based numbering
            writer.writerow([str(chapter), str(subindex), dialog.text])
        
        return output.getvalue()
    
    def _save_script_csv(self, script: ScriptData, csv_content: str, suffix: str = ""):
        """Save CSV content to file."""
        if not self.translation_dir:
            return
        
        filename = f"Script{script.script_id + 1:02d}{suffix}.csv"
        filepath = self.translation_dir / filename
        
        with open(filepath, 'w', encoding='utf-8', newline='') as f:
            f.write(csv_content)
        
        self.logger.log_info(f"Saved {filename}")
    
    def _parse_csv_response(self, csv_content: str, script_id: int) -> Dict[Tuple[int, int], str]:
        """Parse CSV response from LLM for a specific script."""
        translations = {}
        
        # Clean the CSV content - remove potential markdown formatting
        cleaned_content = csv_content.strip()
        
        # Remove markdown code blocks if present
        if cleaned_content.startswith('```'):
            lines = cleaned_content.split('\n')
            start_idx = 0
            end_idx = len(lines)
            
            for i, line in enumerate(lines):
                if line.strip().startswith('```'):
                    if start_idx == 0:
                        start_idx = i + 1
                    else:
                        end_idx = i
                        break
            
            cleaned_content = '\n'.join(lines[start_idx:end_idx])
        
        try:
            input_stream = StringIO(cleaned_content)
            reader = csv.reader(input_stream, delimiter=';', quoting=csv.QUOTE_ALL)
            
            rows = list(reader)
            if not rows:
                raise TranslationError("Empty CSV response")
            
            # Check if first row is header
            first_row = rows[0]
            header_patterns = ['CHAPTER', 'SUBINDEX', 'TEXT_NL', 'TEXT_DUTCH', 'TEXT_TRANSLATED']
            has_header = any(pattern in str(cell).upper() for cell in first_row for pattern in header_patterns)
            
            start_row = 1 if has_header else 0
            expected_chapter = script_id + 1
            
            for row_idx, row in enumerate(rows[start_row:], start=start_row):
                if len(row) < 3:
                    self.logger.log_warning(f"Script {script_id + 1}: Incomplete row {row_idx + 1}")
                    continue
                
                try:
                    chapter = int(row[0])
                    subindex = int(row[1])
                    translated_text = row[2]
                    
                    # Validate that this translation belongs to the expected script
                    if chapter != expected_chapter:
                        self.logger.log_warning(f"Script {script_id + 1}: Unexpected chapter {chapter} in row {row_idx + 1}")
                        continue
                    
                    if translated_text.strip():
                        translations[(chapter, subindex)] = translated_text
                    # Note: We'll check for empty translations later when we have the original text
                    
                except (ValueError, IndexError) as e:
                    self.logger.log_warning(f"Script {script_id + 1}: Invalid row {row_idx + 1}: {e}")
        
        except csv.Error as e:
            raise TranslationError(f"CSV parsing error: {e}")
        
        return translations
    
    def _apply_translations_to_script(self, script: ScriptData, 
                                    translations: Dict[Tuple[int, int], str]) -> int:
        """Apply translations to a single script with enhanced validation."""
        translated_count = 0
        chapter = script.script_id + 1
        
        for dialog_index, dialog in enumerate(script.dialogs):
            subindex = dialog_index + 1
            key = (chapter, subindex)
            original_text = dialog.text
            
            if key in translations:
                new_text = translations[key]
                
                # Validate translation quality
                self._validate_translation_quality(
                    script.script_id, subindex, original_text, new_text
                )
                
                if new_text != original_text:
                    dialog.text = new_text
                    dialog.is_modified = True
                    script.is_modified = True
                    translated_count += 1
            else:
                # Only warn about missing translations if the original text is not empty
                if original_text.strip():
                    self.logger.log_warning(f"Missing translation for Script {script.script_id + 1}, Dialog {subindex}")
        
        return translated_count
    
    def _validate_translation_quality(self, script_id: int, dialog_index: int, 
                                     original_text: str, translated_text: str) -> None:
        """
        Validate translation quality and log warnings for issues.
        
        Args:
            script_id: Script ID (0-based)
            dialog_index: Dialog index (1-based) 
            original_text: Original text
            translated_text: Translated text
        """
        # Skip validation if original text is empty
        if not original_text.strip():
            # Only warn if translated text is not empty when original is empty
            if translated_text.strip():
                self.logger.log_warning(
                    f"Script {script_id + 1}, Dialog {dialog_index}: "
                    f"Translation provided for empty source text"
                )
            return
        
        # Skip validation if translated text is empty (already handled above)
        if not translated_text.strip():
            return
        
        # Check newline count differences
        original_newlines = original_text.count('\n')
        translated_newlines = translated_text.count('\n')
        
        if original_newlines != translated_newlines:
            self.logger.log_warning(
                f"Script {script_id + 1}, Dialog {dialog_index}: "
                f"Newline count mismatch - Original: {original_newlines}, "
                f"Translated: {translated_newlines}"
            )
        
        # Check character length differences (>15%)
        original_length = len(original_text)
        translated_length = len(translated_text)
        
        if original_length > 0:
            length_diff_percent = abs(translated_length - original_length) / original_length * 100
            
            if length_diff_percent > 15:
                self.logger.log_warning(
                    f"Script {script_id + 1}, Dialog {dialog_index}: "
                    f"Length difference {length_diff_percent:.1f}% - "
                    f"Original: {original_length} chars, Translated: {translated_length} chars"
                )
    
    def _is_script_already_processed(self, script_id: int) -> bool:
        """Check if script was already processed in a previous session."""
        if not self.translation_dir:
            return False
        
        output_file = self.translation_dir / f"Script{script_id + 1:02d}_NL.csv"
        return output_file.exists()
    
    def _translate_single_script(self, script: ScriptData, source_lang: str, target_lang: str) -> Tuple[bool, int]:
        """Translate a single script and return success status and translated count."""
        script_id = script.script_id
        
        try:
            # Generate CSV for this script
            csv_input = self._generate_script_csv(script)
            
            # Save input CSV
            self._save_script_csv(script, csv_input)
            
            # Send to LLM for translation
            self._update_status(f"Translating Script {script_id + 1}...")
            translated_csv = self.llm_client.translate_csv(csv_input, source_lang, target_lang)
            
            # Log API call
            self.logger.log_api_call(script_id, True, len(translated_csv))
            
            # Save output CSV
            self._save_script_csv(script, translated_csv, "_NL")
            
            # Parse response
            translations = self._parse_csv_response(translated_csv, script_id)
            
            # Apply translations
            translated_count = self._apply_translations_to_script(script, translations)
            
            self.logger.log_script_success(script_id, translated_count)
            return True, translated_count
            
        except (LLMClientError, TranslationError) as e:
            error_msg = str(e)
            self.logger.log_script_failure(script_id, error_msg)
            self.logger.log_api_call(script_id, False)
            
            # Save error details to separate file
            error_file = self.translation_dir / f"Script{script_id + 1:02d}_ERROR.txt"
            with open(error_file, 'w', encoding='utf-8') as f:
                f.write(f"Script {script_id + 1} Translation Error\n")
                f.write(f"Timestamp: {datetime.now()}\n")
                f.write(f"Error: {error_msg}\n")
            
            return False, 0
        
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            self.logger.log_script_failure(script_id, error_msg)
            return False, 0
    
    def translate_scripts(self, scripts: List[ScriptData], 
                         source_lang: str = "English", 
                         target_lang: str = "Dutch",
                         resume_session: bool = True) -> TranslationResult:
        """
        Translate scripts one by one with comprehensive logging.
        
        Args:
            scripts: List of scripts to translate
            source_lang: Source language name
            target_lang: Target language name
            resume_session: Whether to skip already processed scripts
            
        Returns:
            TranslationResult with detailed results
        """
        result = TranslationResult()
        result.total_count = sum(len(script.dialogs) for script in scripts)
        result.total_scripts = len(scripts)
        
        if not scripts:
            result.add_error("No scripts provided for translation")
            return result
        
        # Setup translation directory and logging
        self._setup_translation_directory()
        
        # Test LLM connection first
        self._update_status("Testing LLM connection...")
        connection_success, connection_message = self.llm_client.test_connection()
        if not connection_success:
            result.add_error(f"Cannot connect to LLM service: {connection_message}")
            self.logger.log_error(f"Connection failed: {connection_message}")
            return result
        
        self.logger.log_info(f"Connection successful: {connection_message}")
        self._update_status(f"Processing {len(scripts)} scripts individually...")
        
        # Process each script individually
        for script_idx, script in enumerate(scripts):
            script_id = script.script_id
            dialog_count = len(script.dialogs)
            
            # Update progress
            progress = int((script_idx / len(scripts)) * 100)
            self._update_progress(progress, f"Processing Script {script_id + 1} ({dialog_count} dialogs)")
            
            self.logger.log_script_start(script_id, dialog_count)
            
            # Check if already processed
            if resume_session and self._is_script_already_processed(script_id):
                result.mark_script_skipped(script_id, "already processed in previous session")
                self._update_status(f"Skipped Script {script_id + 1} (already processed)")
                continue
            
            # Translate the script
            success, translated_count = self._translate_single_script(script, source_lang, target_lang)
            
            if success:
                result.mark_script_success(script_id, translated_count)
                self._update_status(f"Completed Script {script_id + 1}: {translated_count} dialogs translated")
            else:
                result.mark_script_failed(script_id)
                result.add_error(f"Script {script_id + 1} translation failed")
        
        # Calculate final results
        success_rate = (result.translated_count / result.total_count) * 100 if result.total_count > 0 else 0
        result.success = success_rate >= 90 and len(result.failed_scripts) == 0
        
        # Log session completion
        self.logger.log_session_end(
            result.total_scripts, 
            len(result.successful_scripts), 
            result.total_count, 
            result.translated_count
        )
        
        # Save summary
        self._save_translation_summary(result)
        
        self._update_progress(100, f"Translation complete: {result.translated_count}/{result.total_count} dialogs")
        
        return result
    
    def _save_translation_summary(self, result: TranslationResult):
        """Save a summary of the translation session."""
        if not self.translation_dir:
            return
        
        summary_file = self.translation_dir / "translation_summary.txt"
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write("TRANSLATION SESSION SUMMARY\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Session Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total Scripts: {result.total_scripts}\n")
            f.write(f"Total Dialogs: {result.total_count}\n")
            f.write(f"Successful Scripts: {len(result.successful_scripts)}\n")
            f.write(f"Failed Scripts: {len(result.failed_scripts)}\n")
            f.write(f"Skipped Scripts: {len(result.skipped_scripts)}\n")
            f.write(f"Translated Dialogs: {result.translated_count}\n")
            success_rate = (result.translated_count / result.total_count * 100) if result.total_count > 0 else 0
            f.write(f"Success Rate: {success_rate:.1f}%\n\n")
            
            if result.successful_scripts:
                f.write("SUCCESSFUL SCRIPTS:\n")
                for script_id in result.successful_scripts:
                    f.write(f"- Script {script_id + 1}\n")
                f.write("\n")
            
            if result.failed_scripts:
                f.write("FAILED SCRIPTS:\n")
                for script_id in result.failed_scripts:
                    f.write(f"- Script {script_id + 1}\n")
                f.write("\n")
            
            if result.errors:
                f.write("ERRORS:\n")
                for error in result.errors:
                    f.write(f"- {error}\n")
                f.write("\n")
            
            if result.warnings:
                f.write("WARNINGS:\n")
                for warning in result.warnings:
                    f.write(f"- {warning}\n")
        
        # Also save failed scripts list for easy retry
        if result.failed_scripts:
            failed_file = self.translation_dir / "failed_scripts.txt"
            with open(failed_file, 'w', encoding='utf-8') as f:
                f.write("# Failed Scripts - Use for retry\n")
                for script_id in result.failed_scripts:
                    f.write(f"Script {script_id + 1}\n")
    
    def test_llm_connection(self) -> Tuple[bool, str]:
        """
        Test the LLM connection and return status.
        
        Returns:
            Tuple of (success, detailed_message)
        """
        try:
            info = self.llm_client.get_model_info()
            if not info['has_api_key']:
                return False, "❌ No API key configured in environment variables"
            
            # Test the actual connection
            success, message = self.llm_client.test_connection()
            if success:
                return True, f"{message}\n\nUsing model: {info['model']}\nAPI URL: {info['api_url']}"
            else:
                return False, f"{message}\n\nConfig info:\n- Model: {info['model']}\n- API URL: {info['api_url']}\n- Has API Key: {info['has_api_key']}"
        
        except Exception as e:
            return False, f"❌ Unexpected connection error: {str(e)}"
