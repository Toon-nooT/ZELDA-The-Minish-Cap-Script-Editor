"""
Preview panel for ZELDA: The Minish Cap Script Editor.

This module provides a basic text preview system for ROM scripts.
The preview shows processed text with game tags and formatting in a readable format.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
from typing import Optional
import re

from utils.zmc_script_manager import ZMCScriptManager
from core.zmc_tables import ZMCTables


class ZMCPreviewPanel:
    """Basic preview panel for script text."""
    
    def __init__(self, parent, script_manager: ZMCScriptManager):
        """
        Initialize preview panel.
        
        Args:
            parent: Parent widget
            script_manager: Script manager instance
        """
        self.script_manager = script_manager
        self.tables = ZMCTables()
        
        # Create main widget
        self.main_widget = ttk.LabelFrame(parent, text="Preview", padding="5")
        
        # Create preview text widget
        self._create_preview_widget()
        
        # Track visibility
        self._is_visible = False

    def _create_preview_widget(self) -> None:
        """Create the preview text widget."""
        # Preview text area
        self.preview_text = scrolledtext.ScrolledText(
            self.main_widget,
            width=30, height=15,
            font=('Consolas', 9),
            wrap=tk.WORD,
            state=tk.DISABLED,
            bg='#f8f8f8'
        )
        self.preview_text.pack(fill=tk.BOTH, expand=True)
        
        # Configure text tags for styling
        self._configure_text_tags()

    def _configure_text_tags(self) -> None:
        """Configure text tags for different types of content."""
        # Game tags (commands, colors, etc.)
        self.preview_text.tag_configure('game_tag', foreground='#0066cc', font=('Consolas', 8))
        
        # Color tags
        self.preview_text.tag_configure('color_white', foreground='black')
        self.preview_text.tag_configure('color_red', foreground='red')
        self.preview_text.tag_configure('color_green', foreground='green')
        self.preview_text.tag_configure('color_blue', foreground='blue')
        self.preview_text.tag_configure('color_black', foreground='gray')
        
        # Button symbols
        self.preview_text.tag_configure('button_symbol', foreground='#ff6600', font=('Consolas', 9, 'bold'))
        
        # Special characters
        self.preview_text.tag_configure('special_char', foreground='#9900cc')
        
        # Regular text
        self.preview_text.tag_configure('regular_text', foreground='black')

    def update_preview_text(self, text: str) -> None:
        """
        Update the preview with new text.
        
        Args:
            text: Script text to preview
        """
        if not self._is_visible:
            return
        
        # Enable text widget for editing
        self.preview_text.config(state=tk.NORMAL)
        
        # Clear existing content
        self.preview_text.delete('1.0', tk.END)
        
        if not text:
            self.preview_text.insert('1.0', "(No text to preview)")
            self.preview_text.config(state=tk.DISABLED)
            return
        
        # Process and insert text with formatting
        self._insert_formatted_text(text)
        
        # Disable text widget
        self.preview_text.config(state=tk.DISABLED)

    def _insert_formatted_text(self, text: str) -> None:
        """Insert text with formatting tags."""
        i = 0
        current_color = 'white'
        
        while i < len(text):
            if text[i] == '[':
                # Handle game tags
                tag_end = text.find(']', i)
                if tag_end != -1:
                    tag_content = text[i:tag_end + 1]
                    tag_inner = tag_content[1:-1]  # Remove brackets
                    
                    # Determine tag type and styling
                    tag_type, display_text, new_color = self._process_game_tag(tag_inner, current_color)
                    
                    # Insert with appropriate formatting
                    start_pos = self.preview_text.index(tk.INSERT)
                    self.preview_text.insert(tk.INSERT, display_text)
                    end_pos = self.preview_text.index(tk.INSERT)
                    
                    if tag_type:
                        self.preview_text.tag_add(tag_type, start_pos, end_pos)
                    
                    # Update current color if changed
                    if new_color:
                        current_color = new_color
                    
                    i = tag_end + 1
                    continue
            
            # Handle newlines
            if text[i] == '\n':
                self.preview_text.insert(tk.INSERT, '\n')
                i += 1
                continue
            
            # Handle regular characters
            char = text[i]
            
            # Check for special characters
            if char in ['Ⓐ', 'Ⓑ', 'Ⓛ', 'Ⓡ', '⬉', '⬈', '⬋', '⬊', '✚']:
                # Button symbols
                start_pos = self.preview_text.index(tk.INSERT)
                self.preview_text.insert(tk.INSERT, char)
                end_pos = self.preview_text.index(tk.INSERT)
                self.preview_text.tag_add('button_symbol', start_pos, end_pos)
            elif char in ['♪', '❤', '▶', '「', '」', '×', '↑', '↓', '←', '→']:
                # Special symbols
                start_pos = self.preview_text.index(tk.INSERT)
                self.preview_text.insert(tk.INSERT, char)
                end_pos = self.preview_text.index(tk.INSERT)
                self.preview_text.tag_add('special_char', start_pos, end_pos)
            else:
                # Regular character with current color
                start_pos = self.preview_text.index(tk.INSERT)
                self.preview_text.insert(tk.INSERT, char)
                end_pos = self.preview_text.index(tk.INSERT)
                self.preview_text.tag_add(f'color_{current_color}', start_pos, end_pos)
            
            i += 1

    def _process_game_tag(self, tag_content: str, current_color: str) -> tuple:
        """
        Process a game tag and return formatting information.
        
        Args:
            tag_content: Content inside the brackets
            current_color: Current text color
            
        Returns:
            Tuple of (tag_type, display_text, new_color)
        """
        # Handle color tags
        if tag_content in ['white', 'red', 'green', 'blue', 'black']:
            return 'game_tag', f'[{tag_content.upper()}]', tag_content
        
        # Handle other color variants
        color_map = {
            'white_nobg': 'white',
            'white_redbg': 'white', 
            'red_bgred': 'red'
        }
        
        if tag_content in color_map:
            new_color = color_map[tag_content]
            return 'game_tag', f'[{tag_content.upper()}]', new_color
        
        # Handle command tags (format: command:value)
        if ':' in tag_content:
            parts = tag_content.split(':', 1)
            command = parts[0]
            
            command_names = {
                'end': 'END',
                'unk': 'UNKNOWN',
                'clr': 'CLEAR',
                'snd': 'SOUND',
                'msc': 'MUSIC',
                'opt': 'OPTION',
                'var': 'VARIABLE',
                'ptr': 'POINTER',
                'dly': 'DELAY',
                'dld': 'DIALOG'
            }
            
            display_name = command_names.get(command, command.upper())
            return 'game_tag', f'[{display_name}]', None
        
        # Handle hex values
        if tag_content.startswith('0x'):
            return 'game_tag', f'[HEX:{tag_content}]', None
        
        # Default - show as-is
        return 'game_tag', f'[{tag_content}]', None

    def clear_preview(self) -> None:
        """Clear the preview text."""
        if self._is_visible:
            self.preview_text.config(state=tk.NORMAL)
            self.preview_text.delete('1.0', tk.END)
            self.preview_text.config(state=tk.DISABLED)

    def get_widget(self) -> ttk.LabelFrame:
        """Get the main widget for this panel."""
        return self.main_widget

    def is_visible(self) -> bool:
        """Check if the preview panel is visible."""
        return self._is_visible

    def set_visible(self, visible: bool) -> None:
        """Set the visibility state of the preview panel."""
        self._is_visible = visible


class ZMCAdvancedPreview:
    """Advanced preview with potential for graphics rendering (future enhancement)."""
    
    def __init__(self, parent, script_manager: ZMCScriptManager):
        """
        Initialize advanced preview panel.
        
        Args:
            parent: Parent widget
            script_manager: Script manager instance
        """
        self.script_manager = script_manager
        
        # Create main widget
        self.main_widget = ttk.LabelFrame(parent, text="Advanced Preview", padding="5")
        
        # For now, this is just a placeholder
        self._create_placeholder()

    def _create_placeholder(self) -> None:
        """Create placeholder content for future graphics preview."""
        placeholder_frame = ttk.Frame(self.main_widget)
        placeholder_frame.pack(fill=tk.BOTH, expand=True)
        
        # Placeholder message
        ttk.Label(
            placeholder_frame,
            text="Advanced Graphics Preview\n(Coming Soon)",
            justify=tk.CENTER,
            font=('TkDefaultFont', 10)
        ).pack(expand=True)
        
        # Information about what this could contain
        info_text = (
            "This panel will eventually support:\n"
            "• Game-accurate text rendering\n"
            "• Tile-based graphics display\n"
            "• Dialog window previews\n"
            "• Character portraits\n"
            "• Text formatting visualization"
        )
        
        ttk.Label(
            placeholder_frame,
            text=info_text,
            justify=tk.LEFT,
            font=('TkDefaultFont', 8),
            foreground='gray'
        ).pack(pady=(20, 0))

    def update_preview_text(self, text: str) -> None:
        """Update preview (placeholder implementation)."""
        # This would be implemented when graphics support is added
        pass

    def get_widget(self) -> ttk.LabelFrame:
        """Get the main widget for this panel."""
        return self.main_widget

    def is_visible(self) -> bool:
        """Check if the preview panel is visible."""
        return True  # Placeholder

    def set_visible(self, visible: bool) -> None:
        """Set the visibility state of the preview panel."""
        pass  # Placeholder


def create_preview_panel(parent, script_manager: ZMCScriptManager, 
                        advanced: bool = False) -> ZMCPreviewPanel:
    """
    Factory function to create appropriate preview panel.
    
    Args:
        parent: Parent widget
        script_manager: Script manager instance
        advanced: Whether to create advanced graphics preview
        
    Returns:
        Preview panel instance
    """
    if advanced:
        # Future: return ZMCAdvancedPreview when graphics support is ready
        return ZMCPreviewPanel(parent, script_manager)
    else:
        return ZMCPreviewPanel(parent, script_manager)
