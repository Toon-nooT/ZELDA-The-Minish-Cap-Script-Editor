"""
Main window for ZELDA: The Minish Cap Script Editor.

This module implements the primary GUI window using tkinter, providing
the main interface for ROM file operations, script editing, and navigation.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
from typing import Optional, Callable
import threading

from core.zmc_models import (
    ApplicationConfig, ROMType, LocaleType, SearchParameters
)
from utils.zmc_script_manager import ZMCScriptManager
from utils.zmc_search import ZMCSearchEngine
from ui.zmc_editor_panel import ZMCEditorPanel
from ui.zmc_search_dialog import ZMCSearchDialog


class ZMCMainWindow:
    """Main application window for the script editor."""
    
    def __init__(self):
        """Initialize the main window and components."""
        # Initialize data components
        self.config = ApplicationConfig()
        self.script_manager = ZMCScriptManager(self.config)
        self.search_engine = ZMCSearchEngine(self.script_manager.get_editor_state())
        
        # GUI components
        self.root: Optional[tk.Tk] = None
        self.editor_panel: Optional[ZMCEditorPanel] = None
        self.search_dialog: Optional[ZMCSearchDialog] = None
        
        # UI state
        self.is_loading = False
        self.status_text: Optional[tk.StringVar] = None
        self.progress_var: Optional[tk.IntVar] = None
        
        # Create and setup window
        self._create_window()
        self._setup_callbacks()
        self._update_ui_state()

    def _create_window(self) -> None:
        """Create and configure the main window."""
        self.root = tk.Tk()
        self.root.title("ZELDA: The Minish Cap Script Editor - Python Edition")
        
        # Set window geometry from config
        geometry = self.config.get_window_geometry_dict()
        self.root.geometry(f"{geometry['width']}x{geometry['height']}+{geometry['x']}+{geometry['y']}")
        
        # Configure window closing behavior
        self.root.protocol("WM_DELETE_WINDOW", self._on_window_closing)
        
        # Create menu bar
        self._create_menu_bar()
        
        # Create toolbar
        self._create_toolbar()
        
        # Create main content area
        self._create_content_area()
        
        # Create status bar
        self._create_status_bar()

    def _create_menu_bar(self) -> None:
        """Create the application menu bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open ROM...", command=self._open_working_rom, accelerator="Ctrl+O")
        file_menu.add_command(label="Open Reference ROM...", command=self._open_reference_rom)
        file_menu.add_separator()
        file_menu.add_command(label="Save Changes", command=self._save_working_rom, accelerator="Ctrl+S")
        file_menu.add_command(label="Export Scripts...", command=self._export_scripts)
        file_menu.add_command(label="Export CSV...", command=self._export_csv)
        file_menu.add_separator()
        
        # Recent files submenu
        self.recent_menu = tk.Menu(file_menu, tearoff=0)
        file_menu.add_cascade(label="Recent Files", menu=self.recent_menu)
        self._update_recent_files_menu()
        
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self._on_window_closing, accelerator="Alt+F4")
        
        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Edit", menu=edit_menu)
        edit_menu.add_command(label="Find...", command=self._show_find_dialog, accelerator="Ctrl+F")
        edit_menu.add_command(label="Replace...", command=self._show_replace_dialog, accelerator="Ctrl+H")
        edit_menu.add_command(label="Find Next", command=self._find_next, accelerator="F3")
        edit_menu.add_command(label="Find Previous", command=self._find_previous, accelerator="Shift+F3")
        
        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        self.preview_enabled = tk.BooleanVar(value=self.config.preview_enabled)
        view_menu.add_checkbutton(
            label="Show Preview", 
            variable=self.preview_enabled,
            command=self._toggle_preview
        )
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Statistics...", command=self._show_statistics)
        tools_menu.add_command(label="Validate ROM", command=self._validate_current_rom)
        tools_menu.add_separator()
        tools_menu.add_command(label="Translate to Dutch...", command=self._translate_scripts)
        tools_menu.add_command(label="Load Dutch Translation...", command=self._load_dutch_translation)
        tools_menu.add_command(label="Test Translation Connection", command=self._test_translation_connection)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self._show_about_dialog)
        
        # Bind keyboard shortcuts
        self.root.bind('<Control-o>', lambda e: self._open_working_rom())
        self.root.bind('<Control-s>', lambda e: self._save_working_rom())
        self.root.bind('<Control-f>', lambda e: self._show_find_dialog())
        self.root.bind('<Control-h>', lambda e: self._show_replace_dialog())
        self.root.bind('<F3>', lambda e: self._find_next())
        self.root.bind('<Shift-F3>', lambda e: self._find_previous())

    def _create_toolbar(self) -> None:
        """Create the main toolbar."""
        toolbar_frame = ttk.Frame(self.root)
        toolbar_frame.pack(fill=tk.X, padx=2, pady=2)
        
        # File operations
        ttk.Button(
            toolbar_frame, text="Open ROM", 
            command=self._open_working_rom
        ).pack(side=tk.LEFT, padx=2)
        
        self.save_button = ttk.Button(
            toolbar_frame, text="Save Changes", 
            command=self._save_working_rom, state=tk.DISABLED
        )
        self.save_button.pack(side=tk.LEFT, padx=2)
        
        ttk.Separator(toolbar_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # Search operations
        ttk.Button(
            toolbar_frame, text="Find", 
            command=self._show_find_dialog
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(
            toolbar_frame, text="Replace", 
            command=self._show_replace_dialog
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Separator(toolbar_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # Translation operations
        ttk.Button(
            toolbar_frame, text="Load Dutch", 
            command=self._load_dutch_translation
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Separator(toolbar_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # Preview toggle
        self.preview_button = ttk.Checkbutton(
            toolbar_frame, text="Preview", 
            variable=self.preview_enabled,
            command=self._toggle_preview
        )
        self.preview_button.pack(side=tk.LEFT, padx=2)

    def _create_content_area(self) -> None:
        """Create the main content area with editor panel."""
        # Create main paned window
        main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        # Create editor panel
        self.editor_panel = ZMCEditorPanel(main_paned, self.script_manager, self.search_engine)
        main_paned.add(self.editor_panel.get_widget(), weight=1)
        
        # Set up callback for save button updates
        self.editor_panel.set_main_window_callback(self._update_ui_state)
        
        # Initially hide preview (will be shown when enabled)
        self._update_preview_visibility()

    def _create_status_bar(self) -> None:
        """Create the status bar."""
        # Initialize tkinter variables now that root window exists
        self.status_text = tk.StringVar()
        self.progress_var = tk.IntVar()
        
        status_frame = ttk.Frame(self.root)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        # Status text
        self.status_text.set("Ready")
        ttk.Label(status_frame, textvariable=self.status_text).pack(side=tk.LEFT, padx=5)
        
        # Progress bar (initially hidden)
        self.progress_bar = ttk.Progressbar(
            status_frame, 
            variable=self.progress_var,
            maximum=100
        )
        
        # ROM info display
        self.rom_info_label = ttk.Label(status_frame, text="No ROM loaded")
        self.rom_info_label.pack(side=tk.RIGHT, padx=5)

    def _setup_callbacks(self) -> None:
        """Setup callbacks for script manager and search engine."""
        self.script_manager.set_status_callback(self._update_status)
        self.script_manager.set_progress_callback(self._update_progress)

    def _update_status(self, message: str) -> None:
        """Update status bar message."""
        self.status_text.set(message)
        self.root.update_idletasks()

    def _update_progress(self, percentage: int, message: str = "") -> None:
        """Update progress bar."""
        self.progress_var.set(percentage)
        
        if percentage > 0 and percentage < 100:
            if not self.progress_bar.winfo_viewable():
                self.progress_bar.pack(side=tk.LEFT, padx=5, pady=2)
        else:
            if self.progress_bar.winfo_viewable():
                self.progress_bar.pack_forget()
        
        if message:
            self._update_status(message)
        
        self.root.update_idletasks()

    def _update_ui_state(self) -> None:
        """Update UI state based on current loaded ROMs and editor state."""
        working_rom = self.script_manager.get_working_rom_info()
        reference_rom = self.script_manager.get_reference_rom_info()
        has_changes = self.script_manager.has_unsaved_changes()
        
        # Update save button
        self.save_button.config(state=tk.NORMAL if has_changes else tk.DISABLED)
        
        # Update ROM info display
        rom_parts = []
        if working_rom:
            working_text = f"Working: {working_rom.file_path.name} ({working_rom.script_count} scripts)"
            if has_changes:
                working_text += " *"
            rom_parts.append(working_text)
        
        if reference_rom:
            reference_text = f"Reference: {reference_rom.file_path.name} ({reference_rom.script_count} scripts)"
            rom_parts.append(reference_text)
        
        if rom_parts:
            rom_text = " | ".join(rom_parts)
        else:
            rom_text = "No ROM loaded"
        
        self.rom_info_label.config(text=rom_text)
        
        # Update window title
        title = "ZELDA: The Minish Cap Script Editor - Python Edition"
        if working_rom:
            title += f" - {working_rom.file_path.name}"
            if has_changes:
                title += " *"
        self.root.title(title)

    def _open_working_rom(self) -> None:
        """Open a working ROM file."""
        file_path = filedialog.askopenfilename(
            title="Open Working ROM",
            filetypes=[("GBA ROMs", "*.gba"), ("All Files", "*.*")],
            initialdir=self.config.last_rom_directory
        )
        
        if file_path:
            self._load_rom_file(Path(file_path), ROMType.WORKING)

    def _open_reference_rom(self) -> None:
        """Open a reference ROM file."""
        file_path = filedialog.askopenfilename(
            title="Open Reference ROM",
            filetypes=[("GBA ROMs", "*.gba"), ("All Files", "*.*")],
            initialdir=self.config.last_rom_directory
        )
        
        if file_path:
            self._load_rom_file(Path(file_path), ROMType.REFERENCE)

    def _load_rom_file(self, file_path: Path, rom_type: ROMType) -> None:
        """Load ROM file in a separate thread."""
        if self.is_loading:
            messagebox.showwarning("Loading", "Another ROM is currently being loaded.")
            return
        
        self.is_loading = True
        self.config.last_rom_directory = str(file_path.parent)
        
        def load_worker():
            """Worker function for loading ROM in separate thread."""
            try:
                success = self.script_manager.load_rom_file(file_path, rom_type)
                
                # Update UI on main thread
                self.root.after(0, self._on_rom_load_complete, success, rom_type)
            except Exception as e:
                self.root.after(0, self._on_rom_load_error, str(e))
        
        # Start loading in background thread
        thread = threading.Thread(target=load_worker, daemon=True)
        thread.start()

    def _on_rom_load_complete(self, success: bool, rom_type: ROMType) -> None:
        """Handle ROM loading completion."""
        self.is_loading = False
        
        if success:
            self._update_ui_state()
            if self.editor_panel:
                self.editor_panel.refresh_script_list()
                if rom_type == ROMType.WORKING:
                    self.editor_panel.select_first_script()
                elif rom_type == ROMType.REFERENCE:
                    # Show reference column when reference ROM is loaded
                    self.editor_panel.set_reference_visible(True)
        else:
            messagebox.showerror("Error", f"Failed to load {rom_type.value} ROM file.")

    def _on_rom_load_error(self, error_message: str) -> None:
        """Handle ROM loading error."""
        self.is_loading = False
        messagebox.showerror("Error", f"Error loading ROM: {error_message}")

    def _save_working_rom(self) -> None:
        """Save changes to working ROM."""
        if not self.script_manager.get_working_rom_info():
            messagebox.showwarning("No ROM", "No working ROM loaded.")
            return
        
        def save_worker():
            """Worker function for saving ROM in separate thread."""
            try:
                success = self.script_manager.save_working_rom()
                self.root.after(0, self._on_save_complete, success)
            except Exception as e:
                self.root.after(0, self._on_save_error, str(e))
        
        # Start saving in background thread
        thread = threading.Thread(target=save_worker, daemon=True)
        thread.start()

    def _on_save_complete(self, success: bool) -> None:
        """Handle save completion."""
        if success:
            self._update_ui_state()
            if self.editor_panel:
                self.editor_panel.refresh_current_script()
        else:
            messagebox.showerror("Error", "Failed to save ROM file.")

    def _on_save_error(self, error_message: str) -> None:
        """Handle save error."""
        messagebox.showerror("Error", f"Error saving ROM: {error_message}")

    def _export_scripts(self) -> None:
        """Export scripts to text file."""
        if not self.script_manager.get_working_rom_info():
            messagebox.showwarning("No ROM", "No working ROM loaded.")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="Export Scripts",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
            defaultextension=".txt"
        )
        
        if file_path:
            success = self.script_manager.export_scripts_to_text(Path(file_path))
            if success:
                messagebox.showinfo("Export Complete", f"Scripts exported to {Path(file_path).name}")
            else:
                messagebox.showerror("Error", "Failed to export scripts.")

    def _export_csv(self) -> None:
        """Export scripts to CSV file."""
        if not self.script_manager.get_working_rom_info():
            messagebox.showwarning("No ROM", "No working ROM loaded.")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="Export Scripts to CSV",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            defaultextension=".csv"
        )
        
        if file_path:
            success = self.script_manager.export_scripts_to_csv(Path(file_path))
            if success:
                messagebox.showinfo("Export Complete", f"Scripts exported to CSV: {Path(file_path).name}")
            else:
                messagebox.showerror("Error", "Failed to export CSV.")

    def _show_find_dialog(self) -> None:
        """Show find dialog."""
        if not self.search_dialog:
            self.search_dialog = ZMCSearchDialog(self.root, self.search_engine, False)
        else:
            self.search_dialog.set_replace_mode(False)
        
        self.search_dialog.show()

    def _show_replace_dialog(self) -> None:
        """Show replace dialog."""
        if not self.search_dialog:
            self.search_dialog = ZMCSearchDialog(self.root, self.search_engine, True)
        else:
            self.search_dialog.set_replace_mode(True)
        
        self.search_dialog.show()

    def _find_next(self) -> None:
        """Find next occurrence using last search."""
        if self.search_dialog:
            self.search_dialog.find_next()

    def _find_previous(self) -> None:
        """Find previous occurrence using last search."""
        if self.search_dialog:
            self.search_dialog.find_previous()

    def _toggle_preview(self) -> None:
        """Toggle preview panel visibility."""
        self.config.preview_enabled = self.preview_enabled.get()
        self._update_preview_visibility()

    def _update_preview_visibility(self) -> None:
        """Update preview panel visibility."""
        if self.editor_panel:
            self.editor_panel.set_preview_visible(self.preview_enabled.get())

    def _show_statistics(self) -> None:
        """Show script statistics dialog."""
        if not self.script_manager.get_working_rom_info():
            messagebox.showwarning("No ROM", "No working ROM loaded.")
            return
        
        stats = self.script_manager.get_statistics()
        
        message = (
            f"Script Statistics:\n\n"
            f"Total Scripts: {stats['total_scripts']}\n"
            f"Total Dialogs: {stats['total_dialogs']}\n"
            f"Modified Scripts: {stats['modified_scripts']}\n"
            f"Modified Dialogs: {stats['modified_dialogs']}\n"
            f"Total Characters: {stats['total_characters']:,}\n"
            f"Average Dialog Length: {stats['average_dialog_length']:.1f} characters"
        )
        
        messagebox.showinfo("Statistics", message)

    def _validate_current_rom(self) -> None:
        """Validate the currently loaded ROM."""
        working_rom = self.script_manager.get_working_rom_info()
        if not working_rom:
            messagebox.showwarning("No ROM", "No working ROM loaded.")
            return
        
        is_valid = self.script_manager.rom_io.validate_rom_file(working_rom.file_path)
        if is_valid:
            messagebox.showinfo("Validation", "ROM file appears to be valid.")
        else:
            messagebox.showwarning("Validation", "ROM file validation failed.")

    def _translate_scripts(self) -> None:
        """Translate all scripts to Dutch using LLM."""
        if not self.script_manager.get_working_rom_info():
            messagebox.showwarning("No ROM", "No working ROM loaded.")
            return
        
        # Check for unsaved changes
        if self.script_manager.has_unsaved_changes():
            result = messagebox.askyesnocancel(
                "Unsaved Changes",
                "You have unsaved changes. Would you like to save before translating?\n\n"
                "Choose:\n"
                "• Yes: Save changes and continue with translation\n"
                "• No: Continue translation without saving (changes may be lost)\n"
                "• Cancel: Cancel translation"
            )
            
            if result is None:  # Cancel
                return
            elif result:  # Yes - save first
                success = self.script_manager.save_working_rom()
                if not success:
                    messagebox.showerror("Error", "Could not save changes. Translation cancelled.")
                    return
        
        # Show confirmation dialog with warning
        stats = self.script_manager.get_statistics()
        confirm_message = (
            f"This will translate {stats['total_dialogs']} dialogs in {stats['total_scripts']} scripts from English to Dutch using AI.\n\n"
            f"⚠️ IMPORTANT WARNINGS:\n"
            f"• This process may take several minutes\n"
            f"• All current dialog text will be replaced with Dutch translations\n"
            f"• The AI may make translation errors - review results carefully\n"
            f"• Make sure to save your work before and after translation\n"
            f"• Internet connection is required\n\n"
            f"Do you want to continue with the translation?"
        )
        
        if not messagebox.askyesno("Confirm Translation", confirm_message):
            return
        
        # Start translation in background thread
        def translation_worker():
            """Worker function for translation in separate thread."""
            try:
                result = self.script_manager.translate_scripts("English", "Dutch")
                self.root.after(0, self._on_translation_complete, result)
            except Exception as e:
                self.root.after(0, self._on_translation_error, str(e))
        
        # Disable UI elements during translation
        self._set_translation_ui_state(False)
        
        thread = threading.Thread(target=translation_worker, daemon=True)
        thread.start()
    
    def _set_translation_ui_state(self, enabled: bool):
        """Enable or disable UI elements during translation."""
        # This could be expanded to disable more UI elements if needed
        state = tk.NORMAL if enabled else tk.DISABLED
        # For now, we'll just rely on status updates to indicate translation progress
        pass
    
    def _on_translation_complete(self, result):
        """Handle translation completion."""
        self._set_translation_ui_state(True)
        
        # Update UI state to reflect changes
        self._update_ui_state()
        if self.editor_panel:
            self.editor_panel.refresh_script_list()
            self.editor_panel.refresh_current_script()
        
        # Show results dialog
        messagebox.showinfo("Translation Results", result.get_summary())
    
    def _on_translation_error(self, error_message: str):
        """Handle translation error."""
        self._set_translation_ui_state(True)
        messagebox.showerror("Translation Error", f"Translation failed: {error_message}")
    
    def _load_dutch_translation(self) -> None:
        """Load Dutch translation CSV files."""
        if not self.script_manager.get_working_rom_info():
            messagebox.showwarning("No ROM", "No working ROM loaded.")
            return
        
        # Check for unsaved changes first
        if self.script_manager.has_unsaved_changes():
            result = messagebox.askyesnocancel(
                "Unsaved Changes",
                "You have unsaved changes. Would you like to save before loading translation?\n\n"
                "Choose:\n"
                "• Yes: Save changes and continue with translation import\n"
                "• No: Continue without saving (changes may be lost)\n"
                "• Cancel: Cancel translation import"
            )
            
            if result is None:  # Cancel
                return
            elif result:  # Yes - save first
                success = self.script_manager.save_working_rom()
                if not success:
                    messagebox.showerror("Error", "Could not save changes. Translation import cancelled.")
                    return
        
        # Get preview of what will be imported
        preview = self.script_manager.get_translation_import_preview()
        
        if not preview.get("success", False):
            messagebox.showerror("Import Error", preview.get("error", "Unknown error"))
            return
        
        # Show confirmation dialog with preview information
        total_valid = 0
        total_issues = 0
        for file_detail in preview['file_details']:
            total_valid += file_detail['valid_entries']
            total_issues += len(file_detail.get('errors', []))
        
        preview_text = (
            f"Ready to import Dutch translations:\n\n"
            f"• Found {preview['files_found']} CSV translation files\n"
            f"• Total translations to import: {total_valid}\n"
        )
        
        if total_issues > 0:
            preview_text += f"• Warning: {total_issues} entries have issues and will be skipped\n"
        
        preview_text += (
            f"\n⚠️ This will replace the current dialog text with Dutch translations.\n"
            f"Make sure you have saved your work!\n\n"
            f"Do you want to continue?"
        )
        
        if not messagebox.askyesno("Load Dutch Translation", preview_text):
            return
        
        # Start import in background thread
        def import_worker():
            """Worker function for importing CSV files in separate thread."""
            try:
                result = self.script_manager.import_translation_csv_files()
                self.root.after(0, self._on_translation_import_complete, result)
            except Exception as e:
                self.root.after(0, self._on_translation_import_error, str(e))
        
        thread = threading.Thread(target=import_worker, daemon=True)
        thread.start()

    def _on_translation_import_complete(self, result: dict) -> None:
        """Handle translation import completion."""
        if result.get("success", False):
            # Update UI state to reflect changes
            self._update_ui_state()
            if self.editor_panel:
                self.editor_panel.refresh_script_list()
                self.editor_panel.refresh_current_script()
            
            # Show results dialog
            message = (
                f"Dutch translation import completed successfully!\n\n"
                f"• Files processed: {result['files_processed']}\n"
                f"• Dialogs updated: {result['dialogs_updated']}\n"
                f"• Scripts modified: {result['scripts_modified']}\n"
            )
            
            if result.get('errors'):
                message += f"\n⚠️ Warnings/Errors:\n"
                for error in result['errors'][:5]:  # Show first 5 errors
                    message += f"• {error}\n"
                if len(result['errors']) > 5:
                    message += f"• ... and {len(result['errors']) - 5} more\n"
            
            message += "\nRemember to save your changes to preserve the translation!"
            
            messagebox.showinfo("Import Complete", message)
        else:
            error_msg = result.get("error", "Unknown error during import")
            messagebox.showerror("Import Failed", f"Translation import failed:\n\n{error_msg}")

    def _on_translation_import_error(self, error_message: str) -> None:
        """Handle translation import error."""
        messagebox.showerror("Import Error", f"Translation import failed:\n\n{error_message}")

    def _test_translation_connection(self) -> None:
        """Test the connection to the translation service."""
        self._update_status("Testing translation connection...")
        
        def test_worker():
            """Worker function for testing connection."""
            try:
                success, message = self.script_manager.test_translation_connection()
                self.root.after(0, self._on_connection_test_complete, success, message)
            except Exception as e:
                self.root.after(0, self._on_connection_test_complete, False, str(e))
        
        thread = threading.Thread(target=test_worker, daemon=True)
        thread.start()
    
    def _on_connection_test_complete(self, success: bool, message: str):
        """Handle connection test completion."""
        self._update_status("Ready")
        
        if success:
            messagebox.showinfo("Connection Test", f"✅ Translation service is working!\n\n{message}")
        else:
            messagebox.showerror("Connection Test", f"❌ Translation service connection failed!\n\n{message}")

    def _show_about_dialog(self) -> None:
        """Show about dialog."""
        about_text = (
            "ZELDA: The Minish Cap Script Editor\n"
            "Python Edition\n\n"
            "A tool for editing dialog scripts in\n"
            "The Legend of Zelda: The Minish Cap ROM files.\n\n"
            "Converted from Java to Python\n"
            "Using tkinter for the GUI\n\n"
            "Features AI-powered translation to Dutch!"
        )
        messagebox.showinfo("About", about_text)

    def _update_recent_files_menu(self) -> None:
        """Update recent files menu."""
        # Clear existing items
        self.recent_menu.delete(0, tk.END)
        
        if not self.config.recent_files:
            self.recent_menu.add_command(label="(No recent files)", state=tk.DISABLED)
            return
        
        for file_path in self.config.recent_files:
            file_name = Path(file_path).name
            self.recent_menu.add_command(
                label=file_name,
                command=lambda fp=file_path: self._load_rom_file(Path(fp), ROMType.WORKING)
            )

    def _on_window_closing(self) -> None:
        """Handle window closing event."""
        # Check for unsaved changes
        if self.script_manager.has_unsaved_changes():
            result = messagebox.askyesnocancel(
                "Unsaved Changes",
                "You have unsaved changes. Do you want to save before closing?"
            )
            
            if result is None:  # Cancel
                return
            elif result:  # Yes - save first
                success = self.script_manager.save_working_rom()
                if not success:
                    return  # Don't close if save failed
        
        # Save window geometry to config
        geometry = self.root.geometry()
        # Parse geometry string (WxH+X+Y)
        try:
            size_pos = geometry.split('+')
            size = size_pos[0].split('x')
            self.config.window_geometry = {
                'width': int(size[0]),
                'height': int(size[1]),
                'x': int(size_pos[1]),
                'y': int(size_pos[2])
            }
        except (ValueError, IndexError):
            pass
        
        # Close application
        self.root.quit()
        self.root.destroy()

    def run(self) -> None:
        """Start the main application loop."""
        if self.root:
            self.root.mainloop()

    def get_root_window(self) -> tk.Tk:
        """Get the root window for child dialogs."""
        return self.root


def main():
    """Main entry point for the application."""
    app = ZMCMainWindow()
    app.run()


if __name__ == "__main__":
    main()
