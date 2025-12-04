"""
Script management utilities for ZELDA: The Minish Cap Script Editor.

This module provides high-level operations for loading, managing, and saving
ROM script data, integrating the core ROM I/O with the editor's data models.
"""

import time
from pathlib import Path
from typing import List, Optional, Callable, Any
import hashlib
import csv

from core.zmc_rom_io import ZMCRomIO
from core.zmc_models import (
    EditorState, ScriptData, DialogData, ROMFileInfo,
    ROMType, LocaleType, ApplicationConfig
)


class ZMCScriptManager:
    """Manages script loading, saving, and editor state operations."""
    
    def __init__(self, config: Optional[ApplicationConfig] = None):
        """
        Initialize script manager.
        
        Args:
            config: Application configuration object
        """
        self.rom_io = ZMCRomIO()
        self.editor_state = EditorState()
        self.config = config or ApplicationConfig()
        
        # Callbacks for UI updates
        self.progress_callback: Optional[Callable[[int, str], None]] = None
        self.status_callback: Optional[Callable[[str], None]] = None

    def set_progress_callback(self, callback: Callable[[int, str], None]) -> None:
        """Set callback for progress updates during long operations."""
        self.progress_callback = callback

    def set_status_callback(self, callback: Callable[[str], None]) -> None:
        """Set callback for status message updates."""
        self.status_callback = callback

    def _update_progress(self, percentage: int, message: str = "") -> None:
        """Update progress if callback is set."""
        if self.progress_callback:
            self.progress_callback(percentage, message)

    def _update_status(self, message: str) -> None:
        """Update status if callback is set."""
        if self.status_callback:
            self.status_callback(message)

    def _calculate_file_checksum(self, file_path: Path) -> str:
        """Calculate MD5 checksum of file for change detection."""
        try:
            hasher = hashlib.md5()
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception:
            return ""

    def load_rom_file(self, file_path: Path, rom_type: ROMType, 
                     locale: Optional[LocaleType] = None) -> bool:
        """
        Load a ROM file and its scripts.
        
        Args:
            file_path: Path to ROM file
            rom_type: Type of ROM (working or reference)
            locale: Locale type (auto-detect if None)
            
        Returns:
            True if loading successful, False otherwise
        """
        try:
            self._update_status(f"Loading {rom_type.value} ROM file...")
            self._update_progress(0, "Validating ROM file")
            
            # Validate ROM file
            if not self.rom_io.validate_rom_file(file_path):
                self._update_status("Invalid ROM file")
                return False
            
            # Get ROM information
            rom_info_dict = self.rom_io.get_rom_info(file_path)
            if not rom_info_dict.get('is_valid', False):
                self._update_status("ROM validation failed")
                return False
            
            # Determine locale
            if locale is None:
                detected_locale = rom_info_dict.get('estimated_locale', ZMCRomIO.EN_LOCALE)
                locale = LocaleType.JAPANESE if detected_locale == ZMCRomIO.JP_LOCALE else LocaleType.ENGLISH
            
            self._update_progress(20, "Reading script data")
            
            # Load scripts from ROM
            locale_int = locale.value
            scripts_data = self.rom_io.read_scripts(
                file_path, 
                ZMCRomIO.START_OFFSET_EN, 
                locale_int
            )
            
            self._update_progress(60, "Processing scripts")
            
            # Create ROM file info
            rom_file_info = ROMFileInfo(
                file_path=file_path,
                file_size=rom_info_dict['file_size'],
                is_valid=True,
                script_count=len(scripts_data),
                locale=locale,
                rom_type=rom_type,
                load_timestamp=time.time(),
                checksum=self._calculate_file_checksum(file_path)
            )
            
            # Update editor state
            if rom_type == ROMType.WORKING:
                self.editor_state.working_rom = rom_file_info
                # Load scripts for working ROM
                self.editor_state.load_scripts_from_text_lists(scripts_data)
                self.editor_state.has_unsaved_changes = False
            else:
                self.editor_state.reference_rom = rom_file_info
                # Load reference scripts for comparison
                self.editor_state.load_reference_scripts_from_text_lists(scripts_data)
            
            self._update_progress(100, "Complete")
            self._update_status(f"Loaded {len(scripts_data)} scripts from {rom_type.value} ROM")
            
            # Add to recent files
            self.config.add_recent_file(str(file_path))
            
            return True
            
        except Exception as e:
            self._update_status(f"Error loading ROM: {str(e)}")
            return False

    def save_working_rom(self) -> bool:
        """
        Save changes back to the working ROM file.
        
        Returns:
            True if save successful, False otherwise
        """
        try:
            if not self.editor_state.working_rom:
                self._update_status("No working ROM loaded")
                return False
            
            if not self.editor_state.has_modifications():
                self._update_status("No changes to save")
                return True
            
            self._update_status("Saving changes to ROM...")
            self._update_progress(0, "Preparing script data")
            
            # Convert scripts back to text lists
            script_text_lists = []
            for script in self.editor_state.scripts:
                script_text_lists.append(script.get_text_list())
            
            self._update_progress(30, "Writing to ROM file")
            
            # Create a progress callback that maps ROM I/O progress to our range (30% to 90%)
            def rom_progress_callback(rom_percentage: int, rom_message: str):
                """Map ROM I/O progress (0-100%) to our progress range (30-90%)"""
                # Map ROM progress to our 60% range (30% to 90%)
                mapped_percentage = 30 + int(rom_percentage * 0.6)
                self._update_progress(mapped_percentage, rom_message)
            
            # Write to ROM file with progress reporting
            self.rom_io.write_scripts(
                script_text_lists,
                self.editor_state.working_rom.file_path,
                ZMCRomIO.START_OFFSET_EN,
                progress_callback=rom_progress_callback
            )
            
            self._update_progress(90, "Updating checksums")
            
            # Update checksum and reset modification flags
            self.editor_state.working_rom.checksum = self._calculate_file_checksum(
                self.editor_state.working_rom.file_path
            )
            
            for script in self.editor_state.scripts:
                script.is_modified = False
                for dialog in script.dialogs:
                    dialog.is_modified = False
            
            self.editor_state.has_unsaved_changes = False
            
            self._update_progress(100, "Save complete")
            self._update_status("Changes saved successfully")
            
            return True
            
        except Exception as e:
            self._update_status(f"Error saving ROM: {str(e)}")
            return False

    def get_script(self, script_index: int) -> Optional[ScriptData]:
        """Get script by index."""
        if 0 <= script_index < len(self.editor_state.scripts):
            return self.editor_state.scripts[script_index]
        return None

    def get_dialog(self, script_index: int, dialog_index: int) -> Optional[DialogData]:
        """Get specific dialog by script and dialog index."""
        script = self.get_script(script_index)
        if script:
            return script.get_dialog(dialog_index)
        return None

    def update_dialog_text(self, script_index: int, dialog_index: int, new_text: str) -> bool:
        """
        Update dialog text and mark as modified.
        
        Args:
            script_index: Index of script
            dialog_index: Index of dialog within script
            new_text: New text content
            
        Returns:
            True if update successful, False otherwise
        """
        dialog = self.get_dialog(script_index, dialog_index)
        if dialog:
            old_text = dialog.text
            dialog.modify_text(new_text)
            
            if old_text != new_text:
                # Mark script and editor state as modified
                script = self.get_script(script_index)
                if script:
                    script.is_modified = True
                self.editor_state.has_unsaved_changes = True
                
                self._update_status(f"Modified script {script_index + 1}, dialog {dialog_index + 1}")
            
            return True
        return False

    def get_current_script(self) -> Optional[ScriptData]:
        """Get currently selected script."""
        return self.editor_state.get_current_script()

    def get_current_dialog(self) -> Optional[DialogData]:
        """Get currently selected dialog."""
        return self.editor_state.get_current_dialog()

    def set_current_selection(self, script_index: int, dialog_index: int = 0) -> bool:
        """Set current script and dialog selection."""
        return self.editor_state.set_current_selection(script_index, dialog_index)

    def get_script_count(self) -> int:
        """Get total number of scripts."""
        return self.editor_state.get_script_count()

    def get_modified_script_count(self) -> int:
        """Get count of modified scripts."""
        return self.editor_state.get_modified_script_count()

    def has_unsaved_changes(self) -> bool:
        """Check if there are unsaved changes."""
        return self.editor_state.has_modifications()

    def get_editor_state(self) -> EditorState:
        """Get the current editor state."""
        return self.editor_state

    def get_working_rom_info(self) -> Optional[ROMFileInfo]:
        """Get working ROM file information."""
        return self.editor_state.working_rom

    def get_reference_rom_info(self) -> Optional[ROMFileInfo]:
        """Get reference ROM file information."""
        return self.editor_state.reference_rom

    def close_rom(self, rom_type: ROMType) -> bool:
        """
        Close a ROM file and clear associated data.
        
        Args:
            rom_type: Type of ROM to close
            
        Returns:
            True if closed successfully
        """
        try:
            if rom_type == ROMType.WORKING:
                # Check for unsaved changes
                if self.editor_state.has_modifications():
                    # In a real GUI application, this would show a dialog
                    # For now, we just clear without saving
                    pass
                
                self.editor_state.working_rom = None
                self.editor_state.clear_scripts()
                self._update_status("Working ROM closed")
            else:
                self.editor_state.reference_rom = None
                self.editor_state.clear_reference_scripts()
                self._update_status("Reference ROM closed")
            
            return True
            
        except Exception as e:
            self._update_status(f"Error closing ROM: {str(e)}")
            return False

    def export_scripts_to_text(self, output_path: Path) -> bool:
        """
        Export all scripts to a text file for external editing.
        
        Args:
            output_path: Path for output text file
            
        Returns:
            True if export successful
        """
        try:
            self._update_status("Exporting scripts to text file...")
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write("# ZELDA: The Minish Cap - Script Export\n")
                f.write(f"# Total Scripts: {len(self.editor_state.scripts)}\n")
                f.write("# Format: [Script ID] Dialog content\n\n")
                
                for script in self.editor_state.scripts:
                    f.write(f"=== Script {script.script_id + 1} ===\n")
                    
                    for i, dialog in enumerate(script.dialogs):
                        f.write(f"[{i + 1}] {dialog.text}\n")
                    
                    f.write("\n")
            
            self._update_status(f"Scripts exported to {output_path.name}")
            return True
            
        except Exception as e:
            self._update_status(f"Error exporting scripts: {str(e)}")
            return False

    def export_scripts_to_csv(self, output_path: Path) -> bool:
        """
        Export all scripts to a CSV file.
        
        Args:
            output_path: Path for output CSV file
            
        Returns:
            True if export successful
        """
        try:
            self._update_status("Exporting scripts to CSV file...")
            
            def escape_csv_field(text: str) -> str:
                """Escape a field for CSV format with semicolon delimiter."""
                # Replace double quotes with double-double quotes
                escaped_text = text.replace('"', '""')
                # Always wrap in quotes since we're using semicolon delimiter
                return f'"{escaped_text}"'
            
            with open(output_path, 'w', encoding='utf-8', newline='') as f:
                # Write header
                f.write('"CHAPTER";"SUBINDEX";"TEXT_ORIGINAL"\n')
                
                # Write dialog data
                for script in self.editor_state.scripts:
                    chapter = script.script_id + 1  # 1-based chapter numbering
                    
                    for dialog_index, dialog in enumerate(script.dialogs):
                        subindex = dialog_index + 1  # 1-based dialog numbering
                        text_original = escape_csv_field(dialog.text)
                        
                        f.write(f'"{chapter}";"{subindex}";{text_original}\n')
            
            self._update_status(f"Scripts exported to CSV: {output_path.name}")
            return True
            
        except Exception as e:
            self._update_status(f"Error exporting CSV: {str(e)}")
            return False

    def translate_scripts(self, source_lang: str = "English", target_lang: str = "Dutch", resume_session: bool = True) -> 'TranslationResult':
        """
        Translate all scripts using enhanced LLM processing.
        
        Args:
            source_lang: Source language name
            target_lang: Target language name
            resume_session: Whether to skip already processed scripts
            
        Returns:
            TranslationResult with detailed results
        """
        from utils.translation_manager import TranslationManager
        
        if not self.editor_state.scripts:
            from utils.translation_manager import TranslationResult
            result = TranslationResult()
            result.add_error("No scripts loaded for translation")
            return result
        
        # Create enhanced translation manager and set up callbacks
        translator = TranslationManager()
        translator.set_progress_callback(self._update_progress)
        translator.set_status_callback(self._update_status)
        
        # Perform granular translation (one script at a time)
        result = translator.translate_scripts(
            self.editor_state.scripts, 
            source_lang, 
            target_lang, 
            resume_session
        )
        
        if result.translated_count > 0:
            # Mark editor state as having unsaved changes
            self.editor_state.has_unsaved_changes = True
            self._update_status(f"Translation completed: {result.translated_count}/{result.total_count} dialogs ({len(result.successful_scripts)} scripts)")
        
        return result
    
    def test_translation_connection(self) -> tuple[bool, str]:
        """
        Test the connection to the translation service.
        
        Returns:
            Tuple of (success, message)
        """
        try:
            from utils.translation_manager import TranslationManager
            translator = TranslationManager()
            return translator.test_llm_connection()
        except Exception as e:
            return False, f"Translation service error: {str(e)}"

    def get_statistics(self) -> dict:
        """Get statistics about the loaded scripts."""
        stats = {
            'total_scripts': 0,
            'total_dialogs': 0,
            'modified_scripts': 0,
            'modified_dialogs': 0,
            'total_characters': 0,
            'average_dialog_length': 0.0
        }
        
        if not self.editor_state.scripts:
            return stats
        
        stats['total_scripts'] = len(self.editor_state.scripts)
        stats['modified_scripts'] = self.editor_state.get_modified_script_count()
        
        total_dialog_length = 0
        
        for script in self.editor_state.scripts:
            stats['total_dialogs'] += len(script.dialogs)
            stats['modified_dialogs'] += script.get_modified_dialog_count()
            
            for dialog in script.dialogs:
                dialog_length = len(dialog.text)
                stats['total_characters'] += dialog_length
                total_dialog_length += dialog_length
        
        if stats['total_dialogs'] > 0:
            stats['average_dialog_length'] = total_dialog_length / stats['total_dialogs']
        
        return stats

    def import_translation_csv_files(self, translation_dir: Optional[Path] = None) -> dict:
        """
        Import translation CSV files and update dialog text.
        
        Args:
            translation_dir: Directory containing CSV files. If None, uses 'translation' subdirectory
            
        Returns:
            Dictionary with import results and statistics
        """
        try:
            if not self.editor_state.working_rom:
                self._update_status("No working ROM loaded")
                return {"success": False, "error": "No working ROM loaded"}
            
            if translation_dir is None:
                # Use translation subdirectory relative to current working directory
                translation_dir = Path.cwd() / "translation"
            
            if not translation_dir.exists():
                self._update_status(f"Translation directory not found: {translation_dir}")
                return {"success": False, "error": f"Translation directory not found: {translation_dir}"}
            
            self._update_status("Loading Dutch translation files...")
            self._update_progress(0, "Scanning for CSV files")
            
            # Find all CSV files ending with _NL.csv
            csv_files = list(translation_dir.glob("*_NL.csv"))
            if not csv_files:
                self._update_status("No Dutch translation CSV files found")
                return {"success": False, "error": "No *_NL.csv files found in translation directory"}
            
            self._update_progress(10, f"Found {len(csv_files)} CSV files")
            
            # Parse and import translations
            results = {
                "success": True,
                "files_processed": 0,
                "dialogs_updated": 0,
                "scripts_modified": 0,
                "errors": []
            }
            
            # Process each CSV file
            for i, csv_file in enumerate(sorted(csv_files)):
                file_progress = 10 + int((i / len(csv_files)) * 80)  # Progress from 10% to 90%
                self._update_progress(file_progress, f"Processing {csv_file.name}")
                
                try:
                    file_result = self._import_single_csv_file(csv_file)
                    results["files_processed"] += 1
                    results["dialogs_updated"] += file_result.get("dialogs_updated", 0)
                    if file_result.get("script_modified", False):
                        results["scripts_modified"] += 1
                    
                except Exception as e:
                    error_msg = f"Error processing {csv_file.name}: {str(e)}"
                    results["errors"].append(error_msg)
                    self._update_status(error_msg)
            
            # Mark editor state as having unsaved changes if any dialogs were updated
            if results["dialogs_updated"] > 0:
                self.editor_state.has_unsaved_changes = True
            
            self._update_progress(100, "Import complete")
            
            # Update status with summary
            if results["dialogs_updated"] > 0:
                self._update_status(
                    f"Import complete: {results['dialogs_updated']} dialogs updated "
                    f"across {results['scripts_modified']} scripts from {results['files_processed']} files"
                )
            else:
                self._update_status("Import complete: No dialogs were updated")
            
            return results
            
        except Exception as e:
            error_msg = f"Error importing translation files: {str(e)}"
            self._update_status(error_msg)
            return {"success": False, "error": error_msg}

    def _import_single_csv_file(self, csv_file_path: Path) -> dict:
        """
        Import a single CSV translation file.
        
        Args:
            csv_file_path: Path to the CSV file to import
            
        Returns:
            Dictionary with import results for this file
        """
        results = {
            "dialogs_updated": 0,
            "script_modified": False
        }
        
        with open(csv_file_path, 'r', encoding='utf-8', newline='') as csvfile:
            reader = csv.DictReader(csvfile, delimiter=';')
            
            for row in reader:
                try:
                    # Extract data from CSV row
                    chapter_str = row.get("CHAPTER", "").strip('"')
                    subindex_str = row.get("SUBINDEX", "").strip('"') 
                    text_nl = row.get("TEXT_NL", "").strip('"')
                    
                    if not chapter_str or not subindex_str or not text_nl:
                        continue  # Skip empty rows
                    
                    # Convert to zero-based indices
                    try:
                        script_index = int(chapter_str) - 1  # Convert to 0-based
                        dialog_index = int(subindex_str) - 1  # Convert to 0-based
                    except ValueError:
                        continue  # Skip rows with invalid indices
                    
                    # Update dialog text if script and dialog exist
                    if self.update_dialog_text(script_index, dialog_index, text_nl):
                        results["dialogs_updated"] += 1
                        results["script_modified"] = True
                    
                except Exception as e:
                    # Log error but continue processing other rows
                    print(f"Error processing row in {csv_file_path.name}: {e}")
                    continue
        
        return results

    def get_translation_import_preview(self, translation_dir: Optional[Path] = None) -> dict:
        """
        Preview what would be imported from translation CSV files without making changes.
        
        Args:
            translation_dir: Directory containing CSV files. If None, uses 'translation' subdirectory
            
        Returns:
            Dictionary with preview information
        """
        try:
            if translation_dir is None:
                translation_dir = Path.cwd() / "translation"
            
            if not translation_dir.exists():
                return {"success": False, "error": f"Translation directory not found: {translation_dir}"}
            
            # Find all CSV files ending with _NL.csv
            csv_files = list(translation_dir.glob("*_NL.csv"))
            if not csv_files:
                return {"success": False, "error": "No *_NL.csv files found"}
            
            preview = {
                "success": True,
                "files_found": len(csv_files),
                "file_details": [],
                "total_translations": 0
            }
            
            # Analyze each file
            for csv_file in sorted(csv_files):
                try:
                    file_info = {
                        "filename": csv_file.name,
                        "dialogs": 0,
                        "valid_entries": 0,
                        "errors": []
                    }
                    
                    with open(csv_file, 'r', encoding='utf-8', newline='') as csvfile:
                        reader = csv.DictReader(csvfile, delimiter=';')
                        
                        for row in reader:
                            file_info["dialogs"] += 1
                            
                            chapter_str = row.get("CHAPTER", "").strip('"')
                            subindex_str = row.get("SUBINDEX", "").strip('"')
                            text_nl = row.get("TEXT_NL", "").strip('"')
                            
                            if chapter_str and subindex_str and text_nl:
                                try:
                                    script_index = int(chapter_str) - 1
                                    dialog_index = int(subindex_str) - 1
                                    
                                    # Check if the script and dialog exist
                                    if (0 <= script_index < len(self.editor_state.scripts) and
                                        0 <= dialog_index < len(self.editor_state.scripts[script_index].dialogs)):
                                        file_info["valid_entries"] += 1
                                    else:
                                        file_info["errors"].append(f"Script {script_index+1}, Dialog {dialog_index+1} not found")
                                        
                                except ValueError:
                                    file_info["errors"].append(f"Invalid indices: {chapter_str}, {subindex_str}")
                    
                    preview["file_details"].append(file_info)
                    preview["total_translations"] += file_info["valid_entries"]
                    
                except Exception as e:
                    preview["file_details"].append({
                        "filename": csv_file.name,
                        "dialogs": 0,
                        "valid_entries": 0,
                        "errors": [f"File read error: {str(e)}"]
                    })
            
            return preview
            
        except Exception as e:
            return {"success": False, "error": f"Error previewing translation files: {str(e)}"}
