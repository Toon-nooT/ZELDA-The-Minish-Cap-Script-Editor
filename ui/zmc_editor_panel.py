"""
Editor panel for ZELDA: The Minish Cap Script Editor.

This module implements the main editing interface with script list navigation,
dual-pane text editing (working vs reference), and preview functionality.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from typing import Optional, List, Callable
import threading

from core.zmc_models import ScriptData, DialogData, SearchResult
from utils.zmc_script_manager import ZMCScriptManager
from utils.zmc_search import ZMCSearchEngine
from ui.zmc_preview import ZMCPreviewPanel


class ScriptListFrame(ttk.Frame):
    """Frame containing the script list and navigation controls."""
    
    def __init__(self, parent, script_manager: ZMCScriptManager, selection_callback: Callable):
        """
        Initialize script list frame.
        
        Args:
            parent: Parent widget
            script_manager: Script manager instance
            selection_callback: Callback for script selection changes
        """
        super().__init__(parent)
        
        self.script_manager = script_manager
        self.selection_callback = selection_callback
        
        self._create_widgets()
        self._setup_bindings()

    def _create_widgets(self) -> None:
        """Create the script list widgets."""
        # Title label
        ttk.Label(self, text="Scripts", font=('TkDefaultFont', 10, 'bold')).pack(pady=5)
        
        # Search entry for script filtering
        self.filter_var = tk.StringVar()
        self.filter_var.trace('w', self._on_filter_changed)
        
        filter_frame = ttk.Frame(self)
        filter_frame.pack(fill=tk.X, padx=5, pady=2)
        ttk.Label(filter_frame, text="Filter:").pack(side=tk.LEFT)
        self.filter_entry = ttk.Entry(filter_frame, textvariable=self.filter_var, width=15)
        self.filter_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
        
        # Script listbox with scrollbar
        list_frame = ttk.Frame(self)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create listbox and scrollbar
        self.script_listbox = tk.Listbox(
            list_frame,
            font=('Consolas', 9),
            selectmode=tk.SINGLE,
            activestyle='none'
        )
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.script_listbox.yview)
        self.script_listbox.configure(yscrollcommand=scrollbar.set)
        
        self.script_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Navigation buttons
        nav_frame = ttk.Frame(self)
        nav_frame.pack(fill=tk.X, padx=5, pady=2)
        
        self.prev_button = ttk.Button(
            nav_frame, text="← Prev", command=self._select_previous_script, width=8
        )
        self.prev_button.pack(side=tk.LEFT, padx=(0, 2))
        
        self.next_button = ttk.Button(
            nav_frame, text="Next →", command=self._select_next_script, width=8
        )
        self.next_button.pack(side=tk.RIGHT, padx=(2, 0))

    def _setup_bindings(self) -> None:
        """Setup event bindings."""
        self.script_listbox.bind('<<ListboxSelect>>', self._on_script_selected)
        self.script_listbox.bind('<Double-Button-1>', self._on_script_double_clicked)
        self.script_listbox.bind('<KeyPress>', self._on_key_press)

    def _on_filter_changed(self, *args) -> None:
        """Handle filter text changes."""
        self.refresh_script_list()

    def _on_script_selected(self, event) -> None:
        """Handle script selection change."""
        selection = self.script_listbox.curselection()
        if selection and self.selection_callback:
            # Get the actual script index (considering filtering)
            display_index = selection[0]
            script_index = self._get_actual_script_index(display_index)
            if script_index >= 0:
                self.selection_callback(script_index, 0)

    def _on_script_double_clicked(self, event) -> None:
        """Handle double-click on script item."""
        # Could be used for additional actions like jumping to specific dialog
        pass

    def _on_key_press(self, event) -> None:
        """Handle key press events."""
        if event.keysym == 'Up' and self.script_listbox.curselection():
            if self.script_listbox.curselection()[0] == 0:
                self._select_previous_script()
                return 'break'
        elif event.keysym == 'Down':
            current = self.script_listbox.curselection()
            if current and current[0] == self.script_listbox.size() - 1:
                self._select_next_script()
                return 'break'

    def _select_previous_script(self) -> None:
        """Select previous script in the list."""
        current_selection = self.script_listbox.curselection()
        if current_selection:
            new_index = max(0, current_selection[0] - 1)
            self.script_listbox.selection_clear(0, tk.END)
            self.script_listbox.selection_set(new_index)
            self.script_listbox.see(new_index)
            self._on_script_selected(None)

    def _select_next_script(self) -> None:
        """Select next script in the list."""
        current_selection = self.script_listbox.curselection()
        max_index = self.script_listbox.size() - 1
        
        if current_selection:
            new_index = min(max_index, current_selection[0] + 1)
        else:
            new_index = 0
        
        self.script_listbox.selection_clear(0, tk.END)
        self.script_listbox.selection_set(new_index)
        self.script_listbox.see(new_index)
        self._on_script_selected(None)

    def _get_actual_script_index(self, display_index: int) -> int:
        """Get actual script index from display index (considering filtering)."""
        if hasattr(self, '_filtered_indices'):
            if 0 <= display_index < len(self._filtered_indices):
                return self._filtered_indices[display_index]
        return display_index

    def refresh_script_list(self) -> None:
        """Refresh the script list display."""
        self.script_listbox.delete(0, tk.END)
        self._filtered_indices = []
        
        editor_state = self.script_manager.get_editor_state()
        if not editor_state.scripts:
            return
        
        filter_text = self.filter_var.get().lower()
        
        for i, script in enumerate(editor_state.scripts):
            # Create display text for script
            dialog_count = len(script.dialogs)
            modified_mark = " *" if script.has_modifications() else ""
            display_text = f"Script {i + 1:3d} ({dialog_count:2d} dialogs){modified_mark}"
            
            # Apply filter
            if not filter_text or filter_text in display_text.lower():
                self.script_listbox.insert(tk.END, display_text)
                self._filtered_indices.append(i)
        
        # Update navigation button states
        self._update_navigation_buttons()

    def _update_navigation_buttons(self) -> None:
        """Update the state of navigation buttons."""
        has_items = self.script_listbox.size() > 0
        current_selection = self.script_listbox.curselection()
        
        if has_items and current_selection:
            current_index = current_selection[0]
            self.prev_button.config(state=tk.NORMAL if current_index > 0 else tk.DISABLED)
            self.next_button.config(state=tk.NORMAL if current_index < self.script_listbox.size() - 1 else tk.DISABLED)
        else:
            self.prev_button.config(state=tk.DISABLED)
            self.next_button.config(state=tk.DISABLED)

    def select_script(self, script_index: int) -> None:
        """Programmatically select a script."""
        # Find the display index for this script index
        try:
            display_index = self._filtered_indices.index(script_index)
            self.script_listbox.selection_clear(0, tk.END)
            self.script_listbox.selection_set(display_index)
            self.script_listbox.see(display_index)
            self._update_navigation_buttons()
        except (ValueError, AttributeError):
            # Script not found in filtered list or no filtering applied
            pass


class DialogEditorFrame(ttk.Frame):
    """Frame containing the table-based dialog editor."""
    
    def __init__(self, parent, script_manager: ZMCScriptManager):
        """
        Initialize dialog editor frame.
        
        Args:
            parent: Parent widget
            script_manager: Script manager instance
        """
        super().__init__(parent)
        
        self.script_manager = script_manager
        self.current_script: Optional[ScriptData] = None
        self.selected_text_widget: Optional[tk.Text] = None
        
        # Dialog widgets storage
        self.dialog_rows: List['DialogRow'] = []
        self.reference_visible = False
        
        # Text change tracking
        self._text_change_pending = False
        self._text_change_timer = None
        
        # Callback for notifying about changes
        self.modification_callback: Optional[Callable] = None
        
        self._create_widgets()
    
    def set_modification_callback(self, callback: Callable) -> None:
        """Set callback for modification notifications."""
        self.modification_callback = callback
    
    def _on_dialog_modification_changed(self) -> None:
        """Handle dialog modification changes."""
        if self.modification_callback:
            self.modification_callback()

    def _create_widgets(self) -> None:
        """Create the dialog editor widgets."""
        # Title label
        self.title_var = tk.StringVar(value="No script selected")
        title_label = ttk.Label(self, textvariable=self.title_var, font=('TkDefaultFont', 10, 'bold'))
        title_label.pack(pady=5)
        
        # Main scrollable area
        self.canvas = tk.Canvas(self, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0), pady=5)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 5), pady=5)
        
        # Bind mouse wheel scrolling
        self._bind_mousewheel()

    def _bind_mousewheel(self) -> None:
        """Bind mouse wheel scrolling to the canvas."""
        def _on_mousewheel(event):
            self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def _bind_to_mousewheel(event):
            self.canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        def _unbind_from_mousewheel(event):
            self.canvas.unbind_all("<MouseWheel>")
        
        self.canvas.bind('<Enter>', _bind_to_mousewheel)
        self.canvas.bind('<Leave>', _unbind_from_mousewheel)

    def _update_title(self) -> None:
        """Update the title label."""
        if not self.current_script:
            self.title_var.set("No script selected")
            return
        
        script_id = self.current_script.script_id + 1
        dialog_count = len(self.current_script.dialogs)
        modified_mark = " *" if self.current_script.has_modifications() else ""
        
        self.title_var.set(f"Script {script_id} ({dialog_count} dialogs){modified_mark}")

    def _update_title_with_dialog(self, dialog_index: int) -> None:
        """Update the title with current dialog info."""
        if not self.current_script:
            self.title_var.set("No script selected")
            return
        
        script_id = self.current_script.script_id + 1
        dialog_count = len(self.current_script.dialogs)
        modified_mark = " *" if self.current_script.has_modifications() else ""
        
        self.title_var.set(f"Script {script_id} ({dialog_count} dialogs){modified_mark} - Dialog {dialog_index + 1}")

    def load_script(self, script: ScriptData, dialog_index: int = 0) -> None:
        """
        Load a script for editing in table format.
        
        Args:
            script: Script data to load
            dialog_index: Initial dialog index to focus on
        """
        self.current_script = script
        
        # Clear existing dialog rows
        for row in self.dialog_rows:
            row.row_frame.destroy()
        self.dialog_rows.clear()
        
        # Create dialog rows
        if script and script.dialogs:
            for i, dialog in enumerate(script.dialogs):
                dialog_row = DialogRow(self.scrollable_frame, i, dialog, self)
                self.dialog_rows.append(dialog_row)
                
                # Show reference column if needed
                if self.reference_visible:
                    dialog_row.show_reference(True)
        
        # Focus on the specified dialog
        if 0 <= dialog_index < len(self.dialog_rows):
            self.dialog_rows[dialog_index].working_text.focus_set()
        
        self._update_title()

    def load_dialog(self, script: ScriptData, dialog_index: int) -> None:
        """
        Load a specific dialog for editing (compatibility method).
        
        Args:
            script: Script containing the dialog
            dialog_index: Index of dialog to focus on
        """
        self.load_script(script, dialog_index)

    def clear_editor(self) -> None:
        """Clear the editor when no script is selected."""
        self.current_script = None
        
        # Clear dialog rows
        for row in self.dialog_rows:
            row.row_frame.destroy()
        self.dialog_rows.clear()
        
        self._update_title()

    def get_current_text(self) -> str:
        """Get current text from the selected text widget."""
        if self.selected_text_widget:
            return self.selected_text_widget.get('1.0', tk.END).rstrip('\n')
        return ""

    def set_reference_visible(self, visible: bool) -> None:
        """Show or hide the reference column."""
        self.reference_visible = visible
        
        # Update all dialog rows
        for row in self.dialog_rows:
            row.show_reference(visible)

    def highlight_search_result(self, result: SearchResult) -> None:
        """Highlight a search result in the appropriate dialog row."""
        if 0 <= result.dialog_index < len(self.dialog_rows):
            dialog_row = self.dialog_rows[result.dialog_index]
            dialog_row.highlight_search_match(result.match_start, result.match_end)
            
            # Scroll to show the dialog row
            row_y = dialog_row.row_frame.winfo_y()
            self.canvas.yview_moveto(row_y / self.scrollable_frame.winfo_reqheight())


class DialogRow:
    """Represents a single row in the dialog table."""
    
    def __init__(self, parent_frame, row_number: int, dialog: DialogData, editor_frame: 'DialogEditorFrame'):
        """Initialize a dialog row."""
        self.parent_frame = parent_frame
        self.row_number = row_number
        self.dialog = dialog
        self.editor_frame = editor_frame
        
        # Visual state tracking
        self.is_focused = False
        self.is_modified = False
        self.original_text = dialog.text  # Store original text for modification tracking
        
        # Create row frame
        self.row_frame = ttk.Frame(parent_frame)
        self.row_frame.grid(row=row_number, column=0, sticky='ew', padx=2, pady=1)
        
        # Configure grid weights
        parent_frame.grid_columnconfigure(0, weight=1)
        self.row_frame.grid_columnconfigure(1, weight=1)  # Working text column
        self.row_frame.grid_columnconfigure(2, weight=1)  # Reference text column
        
        self._create_widgets()
        self._setup_bindings()
    
    def _create_widgets(self) -> None:
        """Create widgets for this row."""
        # Row number label
        self.number_label = ttk.Label(
            self.row_frame, 
            text=f"{self.row_number + 1:03d}",
            font=('Consolas', 9),
            width=4,
            relief='ridge',
            anchor='center'
        )
        self.number_label.grid(row=0, column=0, sticky='nsew', padx=(0, 2))
        
        # Working dialog text (editable)
        self.working_text = tk.Text(
            self.row_frame,
            height=3,
            width=40,
            font=('Consolas', 9),
            wrap=tk.WORD,
            undo=True,
            relief='sunken',
            bd=1
        )
        self.working_text.insert('1.0', self.dialog.text)
        self.working_text.grid(row=0, column=1, sticky='nsew', padx=2)
        
        # Reference dialog text (read-only, initially hidden)
        self.reference_text = tk.Text(
            self.row_frame,
            height=3,
            width=40,
            font=('Consolas', 9),
            wrap=tk.WORD,
            state=tk.DISABLED,
            bg='#f0f0f0',
            relief='sunken',
            bd=1
        )
        
        # Get reference text from reference ROM if available
        reference_text_content = self._get_reference_text()
        self.reference_text.config(state=tk.NORMAL)
        self.reference_text.insert('1.0', reference_text_content)
        self.reference_text.config(state=tk.DISABLED)
        # Initially hidden - will be shown when reference ROM is loaded
    
    def _setup_bindings(self) -> None:
        """Setup event bindings."""
        # Focus handling
        self.working_text.bind('<FocusIn>', self._on_focus_in)
        self.working_text.bind('<FocusOut>', self._on_focus_out)
        
        # Text change detection
        self.working_text.bind('<KeyRelease>', self._on_text_changed)
        self.working_text.bind('<ButtonRelease>', self._on_text_changed)
        
        # Navigation shortcuts
        self.working_text.bind('<Control-Up>', self._navigate_up)
        self.working_text.bind('<Control-Down>', self._navigate_down)
        
        # Expand/contract text area based on content
        self.working_text.bind('<Configure>', self._adjust_height)
    
    def _on_focus_in(self, event) -> None:
        """Handle text widget gaining focus."""
        # Clear focus from other rows
        for row in self.editor_frame.dialog_rows:
            if row != self:
                row.set_focused(False)
        
        # Set focus for this row
        self.set_focused(True)
        
        self.editor_frame.selected_text_widget = self.working_text
        self.editor_frame._update_title_with_dialog(self.row_number)
        
        # Update preview if visible
        if hasattr(self.editor_frame, 'preview_panel') and self.editor_frame.preview_panel:
            text = self.working_text.get('1.0', tk.END).rstrip('\n')
            if hasattr(self.editor_frame.preview_panel, 'update_preview_text'):
                self.editor_frame.preview_panel.update_preview_text(text)
    
    def _on_focus_out(self, event) -> None:
        """Handle text widget losing focus."""
        self._save_changes()
        # Note: Don't clear focus here - let the new focused widget handle it
    
    def _on_text_changed(self, event=None) -> None:
        """Handle text change events with debouncing."""
        if self.editor_frame._text_change_timer:
            self.editor_frame.after_cancel(self.editor_frame._text_change_timer)
        
        self.editor_frame._text_change_timer = self.editor_frame.after(500, self._save_changes)
        
        # Update preview in real-time if focused
        if self.working_text == self.editor_frame.selected_text_widget:
            if hasattr(self.editor_frame, 'preview_panel') and self.editor_frame.preview_panel:
                text = self.working_text.get('1.0', tk.END).rstrip('\n')
                if hasattr(self.editor_frame.preview_panel, 'update_preview_text'):
                    self.editor_frame.preview_panel.update_preview_text(text)
    
    def _navigate_up(self, event) -> None:
        """Navigate to previous dialog."""
        if self.row_number > 0:
            prev_row = self.editor_frame.dialog_rows[self.row_number - 1]
            prev_row.working_text.focus_set()
        return 'break'
    
    def _navigate_down(self, event) -> None:
        """Navigate to next dialog."""
        if self.row_number < len(self.editor_frame.dialog_rows) - 1:
            next_row = self.editor_frame.dialog_rows[self.row_number + 1]
            next_row.working_text.focus_set()
        return 'break'
    
    def _adjust_height(self, event=None) -> None:
        """Adjust text widget height based on content."""
        content = self.working_text.get('1.0', tk.END)
        lines = content.count('\n') + 1
        new_height = max(2, min(lines + 1, 8))  # Between 2 and 8 lines
        
        if new_height != self.working_text.cget('height'):
            self.working_text.config(height=new_height)
            if self.editor_frame.reference_visible:
                self.reference_text.config(height=new_height)
    
    def _save_changes(self) -> None:
        """Save text changes to the script manager."""
        if self.editor_frame.current_script:
            new_text = self.working_text.get('1.0', tk.END).rstrip('\n')
            
            # Update dialog in script manager
            success = self.editor_frame.script_manager.update_dialog_text(
                self.editor_frame.current_script.script_id,
                self.row_number,
                new_text
            )
            
            if success:
                self.dialog.text = new_text  # Update local dialog data
                self.check_modifications()  # Update visual state
                self.editor_frame._update_title()  # Update title to show modifications
                
                # Notify main window about changes for save button update
                if hasattr(self.editor_frame, '_on_dialog_modification_changed'):
                    self.editor_frame._on_dialog_modification_changed()
    
    def show_reference(self, visible: bool) -> None:
        """Show or hide the reference text column."""
        if visible:
            self.reference_text.grid(row=0, column=2, sticky='nsew', padx=(2, 0))
            self.row_frame.grid_columnconfigure(2, weight=1)
        else:
            self.reference_text.grid_forget()
            self.row_frame.grid_columnconfigure(2, weight=0)
    
    def highlight_search_match(self, match_start: int, match_end: int) -> None:
        """Highlight a search match in the working text."""
        # Clear previous highlights
        self.working_text.tag_delete('search_highlight')
        
        # Convert string position to line.char format
        content = self.working_text.get('1.0', tk.END)
        
        # Find line and character position
        lines = content[:match_start].split('\n')
        line_num = len(lines)
        char_pos = len(lines[-1]) if lines else 0
        
        start_pos = f"{line_num}.{char_pos}"
        
        # Calculate end position
        match_content = content[match_start:match_end]
        end_lines = match_content.split('\n')
        if len(end_lines) == 1:
            end_pos = f"{line_num}.{char_pos + len(match_content)}"
        else:
            end_line = line_num + len(end_lines) - 1
            end_char = len(end_lines[-1])
            end_pos = f"{end_line}.{end_char}"
        
        # Add highlight
        self.working_text.tag_add('search_highlight', start_pos, end_pos)
        self.working_text.tag_config('search_highlight', background='yellow', foreground='black')
        
        # Scroll to show the highlight
        self.working_text.see(start_pos)
        self.working_text.focus_set()
    
    def set_focused(self, focused: bool) -> None:
        """Set the focused state of this dialog row."""
        self.is_focused = focused
        self._update_visual_state()
    
    def set_modified(self, modified: bool) -> None:
        """Set the modified state of this dialog row."""
        self.is_modified = modified
        self._update_visual_state()
    
    def _update_visual_state(self) -> None:
        """Update visual appearance based on current state."""
        # Define colors
        normal_bg = 'white'
        focused_bg = '#e6f3ff'  # Light blue
        modified_bg = '#fff4e6'  # Light orange
        focused_modified_bg = '#e6f7ff'  # Light blue-orange blend
        
        # Determine background color
        if self.is_focused and self.is_modified:
            bg_color = focused_modified_bg
        elif self.is_focused:
            bg_color = focused_bg
        elif self.is_modified:
            bg_color = modified_bg
        else:
            bg_color = normal_bg
        
        # Update working text background
        self.working_text.config(bg=bg_color)
        
        # Update row number label
        if self.is_modified:
            self.number_label.config(text=f"{self.row_number + 1:03d}*", foreground='#ff6600')
        else:
            self.number_label.config(text=f"{self.row_number + 1:03d}", foreground='black')
    
    def _get_reference_text(self) -> str:
        """Get reference text from reference ROM if available."""
        # Try to get reference text from loaded reference ROM data
        editor_state = self.editor_frame.script_manager.get_editor_state()
        if (editor_state.reference_rom and 
            editor_state.reference_scripts and 
            self.editor_frame.current_script):
            
            script_id = self.editor_frame.current_script.script_id
            reference_script = editor_state.get_reference_script(script_id)
            
            if reference_script and self.row_number < len(reference_script.dialogs):
                return reference_script.dialogs[self.row_number].text
        
        # Fallback to original text if no reference ROM loaded
        return self.dialog.original_text
    
    def check_modifications(self) -> None:
        """Check if this dialog has been modified and update visual state."""
        current_text = self.working_text.get('1.0', tk.END).rstrip('\n')
        is_modified = current_text != self.original_text
        
        if is_modified != self.is_modified:
            self.set_modified(is_modified)
            
            # Notify editor frame about modification changes
            if hasattr(self.editor_frame, '_on_dialog_modification_changed'):
                self.editor_frame._on_dialog_modification_changed()


class ZMCEditorPanel:
    """Main editor panel combining script list and dialog editor."""
    
    def __init__(self, parent, script_manager: ZMCScriptManager, search_engine: ZMCSearchEngine):
        """
        Initialize editor panel.
        
        Args:
            parent: Parent widget
            script_manager: Script manager instance
            search_engine: Search engine instance
        """
        self.script_manager = script_manager
        self.search_engine = search_engine
        
        # Callback for main window notifications
        self.main_window_callback: Optional[Callable] = None
        
        # Create main widget with increased width - 20% wider
        self.main_widget = ttk.PanedWindow(parent, orient=tk.HORIZONTAL)
        
        # Create sub-panels
        self.script_list_frame = ScriptListFrame(
            self.main_widget, script_manager, self._on_script_selected
        )
        self.dialog_editor_frame = DialogEditorFrame(self.main_widget, script_manager)
        
        # Add to paned window with increased weights for 20% more width
        self.main_widget.add(self.script_list_frame, weight=1)  # Increased from 0 to 1
        self.main_widget.add(self.dialog_editor_frame, weight=3)  # Increased weight ratio
        
        # Preview panel (initially hidden)
        self.preview_panel: Optional[ZMCPreviewPanel] = None
        
        # Set up callback for modification notifications
        self.dialog_editor_frame.set_modification_callback(self._on_modification_changed)
        
        self.refresh_script_list()
    
    def _on_modification_changed(self) -> None:
        """Handle modification changes from the dialog editor."""
        # Refresh the script list to show modification indicators
        self.refresh_script_list()
    
    def set_main_window_callback(self, callback: Callable) -> None:
        """Set callback to notify main window of changes."""
        def combined_callback():
            self._on_modification_changed()
            callback()
        
        self.dialog_editor_frame.set_modification_callback(combined_callback)

    def _on_script_selected(self, script_index: int, dialog_index: int) -> None:
        """Handle script selection change."""
        self.script_manager.set_current_selection(script_index, dialog_index)
        
        script = self.script_manager.get_script(script_index)
        if script:
            self.dialog_editor_frame.load_script(script, dialog_index)
            
            # Update preview if visible
            if self.preview_panel and self.preview_panel.is_visible():
                current_dialog = script.dialogs[dialog_index] if dialog_index < len(script.dialogs) else None
                if current_dialog:
                    self.preview_panel.update_preview_text(current_dialog.text)

    def get_widget(self) -> ttk.PanedWindow:
        """Get the main widget for this panel."""
        return self.main_widget

    def refresh_script_list(self) -> None:
        """Refresh the script list display."""
        self.script_list_frame.refresh_script_list()

    def refresh_current_script(self) -> None:
        """Refresh the currently displayed script."""
        current_script = self.script_manager.get_current_script()
        if current_script:
            current_dialog_index = self.script_manager.get_editor_state().current_dialog_index
            self.dialog_editor_frame.load_script(current_script, current_dialog_index)

    def select_first_script(self) -> None:
        """Select the first script in the list."""
        if self.script_manager.get_script_count() > 0:
            self._on_script_selected(0, 0)
            self.script_list_frame.select_script(0)

    def set_reference_visible(self, visible: bool) -> None:
        """Show or hide the reference column in dialog editor."""
        self.dialog_editor_frame.set_reference_visible(visible)
    
    def set_preview_visible(self, visible: bool) -> None:
        """Show or hide the preview panel."""
        if visible:
            if not self.preview_panel:
                self.preview_panel = ZMCPreviewPanel(self.main_widget, self.script_manager)
                
            if not self.preview_panel.is_visible():
                self.main_widget.add(self.preview_panel.get_widget(), weight=0)
                
                # Update with current dialog
                current_dialog = self.script_manager.get_current_dialog()
                if current_dialog:
                    self.preview_panel.update_preview_text(current_dialog.text)
        else:
            if self.preview_panel and self.preview_panel.is_visible():
                self.main_widget.forget(self.preview_panel.get_widget())

    def highlight_search_result(self, result: SearchResult) -> None:
        """Highlight a search result and navigate to it."""
        # Navigate to the script/dialog containing the result
        if result.script_index != self.script_manager.get_editor_state().current_script_index:
            self._on_script_selected(result.script_index, result.dialog_index)
            self.script_list_frame.select_script(result.script_index)
        elif result.dialog_index != self.script_manager.get_editor_state().current_dialog_index:
            script = self.script_manager.get_script(result.script_index)
            if script:
                self.dialog_editor_frame.load_dialog(script, result.dialog_index)
        
        # Highlight the result
        self.dialog_editor_frame.highlight_search_result(result)
