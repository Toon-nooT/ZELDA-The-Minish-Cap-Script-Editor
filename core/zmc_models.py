"""
Data models for ZELDA: The Minish Cap Script Editor.

This module contains data structures for representing ROM scripts, dialogs,
and editor state information.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from pathlib import Path
from enum import Enum


class ROMType(Enum):
    """ROM type enumeration for different ROM modes."""
    WORKING = "working"
    REFERENCE = "reference"


class LocaleType(Enum):
    """Locale type enumeration."""
    JAPANESE = 0
    ENGLISH = 1


@dataclass
class DialogData:
    """Represents a single dialog entry within a script."""
    
    text: str
    original_text: str = ""
    is_modified: bool = False
    dialog_index: int = 0
    
    def __post_init__(self):
        """Set original text if not provided."""
        if not self.original_text:
            self.original_text = self.text
    
    def modify_text(self, new_text: str) -> None:
        """Update dialog text and mark as modified."""
        if new_text != self.text:
            self.text = new_text
            self.is_modified = True
    
    def reset_to_original(self) -> None:
        """Reset dialog to original text."""
        self.text = self.original_text
        self.is_modified = False


@dataclass 
class ScriptData:
    """Represents a complete script containing multiple dialogs."""
    
    script_id: int
    dialogs: List[DialogData] = field(default_factory=list)
    is_modified: bool = False
    
    def add_dialog(self, text: str, dialog_index: Optional[int] = None) -> DialogData:
        """Add a new dialog to the script."""
        if dialog_index is None:
            dialog_index = len(self.dialogs)
        
        dialog = DialogData(text=text, dialog_index=dialog_index)
        self.dialogs.append(dialog)
        return dialog
    
    def get_dialog(self, index: int) -> Optional[DialogData]:
        """Get dialog by index."""
        if 0 <= index < len(self.dialogs):
            return self.dialogs[index]
        return None
    
    def get_dialog_count(self) -> int:
        """Get total number of dialogs in script."""
        return len(self.dialogs)
    
    def get_text_list(self) -> List[str]:
        """Get list of dialog texts."""
        return [dialog.text for dialog in self.dialogs]
    
    def set_text_list(self, texts: List[str]) -> None:
        """Set dialog texts from list of strings."""
        # Clear existing dialogs
        self.dialogs.clear()
        
        # Add new dialogs
        for i, text in enumerate(texts):
            self.add_dialog(text, i)
        
        self.is_modified = True
    
    def has_modifications(self) -> bool:
        """Check if script has any modified dialogs."""
        return self.is_modified or any(dialog.is_modified for dialog in self.dialogs)
    
    def get_modified_dialog_count(self) -> int:
        """Get count of modified dialogs."""
        return sum(1 for dialog in self.dialogs if dialog.is_modified)


@dataclass
class ROMFileInfo:
    """Information about a loaded ROM file."""
    
    file_path: Path
    file_size: int
    is_valid: bool
    script_count: int
    locale: LocaleType
    rom_type: ROMType
    load_timestamp: float = 0.0
    checksum: str = ""
    
    def get_display_name(self) -> str:
        """Get display name for the ROM file."""
        return f"{self.file_path.name} ({self.rom_type.value})"


@dataclass
class EditorState:
    """Represents the current state of the script editor."""
    
    working_rom: Optional[ROMFileInfo] = None
    reference_rom: Optional[ROMFileInfo] = None
    scripts: List[ScriptData] = field(default_factory=list)
    reference_scripts: List[ScriptData] = field(default_factory=list)
    current_script_index: int = -1
    current_dialog_index: int = -1
    is_loading: bool = False
    has_unsaved_changes: bool = False
    
    def get_current_script(self) -> Optional[ScriptData]:
        """Get currently selected script."""
        if 0 <= self.current_script_index < len(self.scripts):
            return self.scripts[self.current_script_index]
        return None
    
    def get_current_dialog(self) -> Optional[DialogData]:
        """Get currently selected dialog."""
        current_script = self.get_current_script()
        if current_script and 0 <= self.current_dialog_index < len(current_script.dialogs):
            return current_script.dialogs[self.current_dialog_index]
        return None
    
    def set_current_selection(self, script_index: int, dialog_index: int = 0) -> bool:
        """Set current script and dialog selection."""
        if 0 <= script_index < len(self.scripts):
            self.current_script_index = script_index
            script = self.scripts[script_index]
            
            if 0 <= dialog_index < len(script.dialogs):
                self.current_dialog_index = dialog_index
            else:
                self.current_dialog_index = 0 if script.dialogs else -1
            
            return True
        return False
    
    def get_script_count(self) -> int:
        """Get total number of loaded scripts."""
        return len(self.scripts)
    
    def get_modified_script_count(self) -> int:
        """Get count of scripts with modifications."""
        return sum(1 for script in self.scripts if script.has_modifications())
    
    def has_modifications(self) -> bool:
        """Check if any scripts have modifications."""
        return any(script.has_modifications() for script in self.scripts)
    
    def clear_scripts(self) -> None:
        """Clear all loaded scripts."""
        self.scripts.clear()
        self.current_script_index = -1
        self.current_dialog_index = -1
        self.has_unsaved_changes = False
    
    def clear_reference_scripts(self) -> None:
        """Clear all reference scripts."""
        self.reference_scripts.clear()
    
    def add_script(self, script_data: ScriptData) -> None:
        """Add a script to the editor state."""
        self.scripts.append(script_data)
    
    def load_scripts_from_text_lists(self, script_text_lists: List[List[str]]) -> None:
        """Load scripts from nested lists of text strings."""
        self.clear_scripts()
        
        for script_id, text_list in enumerate(script_text_lists):
            script = ScriptData(script_id=script_id)
            script.set_text_list(text_list)
            script.is_modified = False  # Reset modification flag after loading
            self.add_script(script)
        
        # Set initial selection if scripts were loaded
        if self.scripts:
            self.set_current_selection(0, 0)
    
    def load_reference_scripts_from_text_lists(self, script_text_lists: List[List[str]]) -> None:
        """Load reference scripts from nested lists of text strings."""
        self.clear_reference_scripts()
        
        for script_id, text_list in enumerate(script_text_lists):
            script = ScriptData(script_id=script_id)
            script.set_text_list(text_list)
            script.is_modified = False  # Reference scripts are never modified
            self.reference_scripts.append(script)
    
    def get_reference_script(self, script_index: int) -> Optional[ScriptData]:
        """Get reference script by index."""
        if 0 <= script_index < len(self.reference_scripts):
            return self.reference_scripts[script_index]
        return None


@dataclass
class SearchResult:
    """Represents a search result within the scripts."""
    
    script_index: int
    dialog_index: int
    match_start: int
    match_end: int
    matched_text: str
    context_before: str = ""
    context_after: str = ""
    
    def get_display_text(self) -> str:
        """Get formatted display text for search result."""
        return f"Script {self.script_index + 1}, Dialog {self.dialog_index + 1}: {self.matched_text}"


@dataclass 
class SearchParameters:
    """Parameters for search operations."""
    
    find_text: str
    replace_text: str = ""
    case_sensitive: bool = False
    whole_word: bool = False
    use_regex: bool = False
    search_all_scripts: bool = True
    search_direction_forward: bool = True
    wrap_around: bool = True
    
    def get_search_flags(self) -> int:
        """Get regex flags based on parameters."""
        import re
        flags = 0
        
        if not self.case_sensitive:
            flags |= re.IGNORECASE
        
        if self.use_regex:
            flags |= re.MULTILINE
        
        return flags


@dataclass
class ApplicationConfig:
    """Application configuration and settings."""
    
    last_rom_directory: str = ""
    window_geometry: Dict[str, int] = field(default_factory=dict)
    recent_files: List[str] = field(default_factory=list)
    preview_enabled: bool = True
    auto_save_enabled: bool = False
    auto_save_interval: int = 300  # seconds
    font_family: str = "Segoe UI"
    font_size: int = 12
    theme: str = "default"
    
    def add_recent_file(self, file_path: str, max_recent: int = 10) -> None:
        """Add file to recent files list."""
        # Remove if already in list
        if file_path in self.recent_files:
            self.recent_files.remove(file_path)
        
        # Add to beginning
        self.recent_files.insert(0, file_path)
        
        # Limit list size
        self.recent_files = self.recent_files[:max_recent]
    
    def get_window_geometry_dict(self) -> Dict[str, int]:
        """Get window geometry as dictionary with defaults."""
        defaults = {
            'width': 800,
            'height': 600,
            'x': 100,
            'y': 100
        }
        return {**defaults, **self.window_geometry}
