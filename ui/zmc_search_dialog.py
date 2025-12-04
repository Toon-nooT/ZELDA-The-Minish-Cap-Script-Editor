"""
Search dialog for ZELDA: The Minish Cap Script Editor.

This module implements the find and replace dialog window with various
search options and result navigation capabilities.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, List
import re

from core.zmc_models import SearchParameters, SearchResult
from utils.zmc_search import ZMCSearchEngine


class ZMCSearchDialog:
    """Search and replace dialog window."""
    
    def __init__(self, parent: tk.Tk, search_engine: ZMCSearchEngine, replace_mode: bool = False):
        """
        Initialize search dialog.
        
        Args:
            parent: Parent window
            search_engine: Search engine instance
            replace_mode: Whether to show replace functionality
        """
        self.parent = parent
        self.search_engine = search_engine
        self.replace_mode = replace_mode
        
        # Dialog window
        self.dialog: Optional[tk.Toplevel] = None
        
        # Search state
        self.last_search_params: Optional[SearchParameters] = None
        self.search_results: List[SearchResult] = []
        self.current_result_index = -1
        
        # UI variables
        self.find_text_var = tk.StringVar()
        self.replace_text_var = tk.StringVar()
        self.case_sensitive_var = tk.BooleanVar()
        self.whole_word_var = tk.BooleanVar()
        self.use_regex_var = tk.BooleanVar()
        self.search_all_scripts_var = tk.BooleanVar(value=True)
        self.wrap_around_var = tk.BooleanVar(value=True)
        
        # Result display
        self.status_var = tk.StringVar(value="Ready")
        self.result_count_var = tk.StringVar(value="")
        
        self._create_dialog()

    def _create_dialog(self) -> None:
        """Create the search dialog window."""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Find and Replace" if self.replace_mode else "Find")
        self.dialog.resizable(False, False)
        self.dialog.transient(self.parent)
        
        # Position dialog relative to parent
        self.dialog.geometry("400x300+{}+{}".format(
            self.parent.winfo_x() + 50,
            self.parent.winfo_y() + 50
        ))
        
        # Create main frame
        main_frame = ttk.Frame(self.dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        self._create_search_fields(main_frame)
        self._create_options_frame(main_frame)
        self._create_buttons_frame(main_frame)
        self._create_status_frame(main_frame)
        
        # Setup bindings
        self._setup_bindings()
        
        # Initially hide dialog
        self.dialog.withdraw()

    def _create_search_fields(self, parent: ttk.Frame) -> None:
        """Create search and replace text fields."""
        fields_frame = ttk.LabelFrame(parent, text="Search", padding="5")
        fields_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Find field
        ttk.Label(fields_frame, text="Find:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.find_entry = ttk.Entry(
            fields_frame, textvariable=self.find_text_var, width=40
        )
        self.find_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(5, 0), pady=2)
        
        # Replace field (shown only in replace mode)
        if self.replace_mode:
            ttk.Label(fields_frame, text="Replace:").grid(row=1, column=0, sticky=tk.W, pady=2)
            self.replace_entry = ttk.Entry(
                fields_frame, textvariable=self.replace_text_var, width=40
            )
            self.replace_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(5, 0), pady=2)
        
        fields_frame.columnconfigure(1, weight=1)

    def _create_options_frame(self, parent: ttk.Frame) -> None:
        """Create search options checkboxes."""
        options_frame = ttk.LabelFrame(parent, text="Options", padding="5")
        options_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Left column options
        left_frame = ttk.Frame(options_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        ttk.Checkbutton(
            left_frame, text="Case sensitive", variable=self.case_sensitive_var
        ).pack(anchor=tk.W, pady=1)
        
        ttk.Checkbutton(
            left_frame, text="Whole word", variable=self.whole_word_var
        ).pack(anchor=tk.W, pady=1)
        
        ttk.Checkbutton(
            left_frame, text="Regular expression", variable=self.use_regex_var
        ).pack(anchor=tk.W, pady=1)
        
        # Right column options
        right_frame = ttk.Frame(options_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        ttk.Checkbutton(
            right_frame, text="Search all scripts", variable=self.search_all_scripts_var
        ).pack(anchor=tk.W, pady=1)
        
        ttk.Checkbutton(
            right_frame, text="Wrap around", variable=self.wrap_around_var
        ).pack(anchor=tk.W, pady=1)

    def _create_buttons_frame(self, parent: ttk.Frame) -> None:
        """Create action buttons."""
        buttons_frame = ttk.Frame(parent)
        buttons_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Find buttons
        self.find_next_button = ttk.Button(
            buttons_frame, text="Find Next", command=self.find_next, width=12
        )
        self.find_next_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.find_previous_button = ttk.Button(
            buttons_frame, text="Find Previous", command=self.find_previous, width=12
        )
        self.find_previous_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.find_all_button = ttk.Button(
            buttons_frame, text="Find All", command=self.find_all, width=12
        )
        self.find_all_button.pack(side=tk.LEFT, padx=(0, 5))
        
        # Replace buttons (shown only in replace mode)
        if self.replace_mode:
            self.replace_button = ttk.Button(
                buttons_frame, text="Replace", command=self.replace_next, width=12
            )
            self.replace_button.pack(side=tk.LEFT, padx=(0, 5))
            
            self.replace_all_button = ttk.Button(
                buttons_frame, text="Replace All", command=self.replace_all, width=12
            )
            self.replace_all_button.pack(side=tk.LEFT, padx=(0, 5))
        
        # Close button
        ttk.Button(
            buttons_frame, text="Close", command=self.hide, width=12
        ).pack(side=tk.RIGHT)

    def _create_status_frame(self, parent: ttk.Frame) -> None:
        """Create status and results display."""
        status_frame = ttk.LabelFrame(parent, text="Status", padding="5")
        status_frame.pack(fill=tk.BOTH, expand=True)
        
        # Status message
        ttk.Label(status_frame, textvariable=self.status_var).pack(anchor=tk.W, pady=2)
        
        # Result count
        ttk.Label(status_frame, textvariable=self.result_count_var).pack(anchor=tk.W, pady=2)

    def _setup_bindings(self) -> None:
        """Setup keyboard bindings and events."""
        if self.dialog:
            # Enter key to find next
            self.dialog.bind('<Return>', lambda e: self.find_next())
            self.dialog.bind('<KP_Enter>', lambda e: self.find_next())
            
            # Escape to close
            self.dialog.bind('<Escape>', lambda e: self.hide())
            
            # F3 for find next, Shift+F3 for find previous
            self.dialog.bind('<F3>', lambda e: self.find_next())
            self.dialog.bind('<Shift-F3>', lambda e: self.find_previous())
            
            # Text change events
            self.find_text_var.trace('w', self._on_search_text_changed)
            
            # Dialog close event
            self.dialog.protocol("WM_DELETE_WINDOW", self.hide)

    def _on_search_text_changed(self, *args) -> None:
        """Handle search text changes."""
        # Clear previous results when search text changes
        self.search_results.clear()
        self.current_result_index = -1
        self.result_count_var.set("")

    def _create_search_params(self) -> SearchParameters:
        """Create search parameters from current UI state."""
        return SearchParameters(
            find_text=self.find_text_var.get(),
            replace_text=self.replace_text_var.get() if self.replace_mode else "",
            case_sensitive=self.case_sensitive_var.get(),
            whole_word=self.whole_word_var.get(),
            use_regex=self.use_regex_var.get(),
            search_all_scripts=self.search_all_scripts_var.get(),
            search_direction_forward=True,
            wrap_around=self.wrap_around_var.get()
        )

    def _update_status(self, message: str, is_error: bool = False) -> None:
        """Update status message."""
        self.status_var.set(message)
        
        # Could add color coding for errors in the future
        if is_error:
            # For now, just set the message
            pass

    def _update_result_count(self, current: int = -1, total: int = 0) -> None:
        """Update result count display."""
        if total == 0:
            self.result_count_var.set("")
        elif current >= 0:
            self.result_count_var.set(f"Result {current + 1} of {total}")
        else:
            self.result_count_var.set(f"Found {total} matches")

    def find_next(self) -> None:
        """Find next occurrence."""
        find_text = self.find_text_var.get()
        if not find_text:
            self._update_status("Please enter search text", True)
            return
        
        try:
            search_params = self._create_search_params()
            result = self.search_engine.find_next(search_params)
            
            if result:
                self._update_status(f"Found: {result.matched_text}")
                # Navigate to result (this would be handled by the main window)
                self._navigate_to_result(result)
            else:
                if self.search_results:
                    self._update_status("No more matches found")
                else:
                    self._update_status("Text not found")
                
        except Exception as e:
            self._update_status(f"Search error: {str(e)}", True)

    def find_previous(self) -> None:
        """Find previous occurrence."""
        find_text = self.find_text_var.get()
        if not find_text:
            self._update_status("Please enter search text", True)
            return
        
        try:
            result = self.search_engine.find_previous()
            
            if result:
                self._update_status(f"Found: {result.matched_text}")
                self._navigate_to_result(result)
            else:
                self._update_status("No previous matches found")
                
        except Exception as e:
            self._update_status(f"Search error: {str(e)}", True)

    def find_all(self) -> None:
        """Find all occurrences."""
        find_text = self.find_text_var.get()
        if not find_text:
            self._update_status("Please enter search text", True)
            return
        
        try:
            search_params = self._create_search_params()
            self.search_results = self.search_engine.find_all(search_params)
            
            if self.search_results:
                self._update_status(f"Search complete")
                self._update_result_count(total=len(self.search_results))
                
                # Navigate to first result
                if self.search_results:
                    self.current_result_index = 0
                    self._navigate_to_result(self.search_results[0])
                    self._update_result_count(0, len(self.search_results))
            else:
                self._update_status("Text not found")
                self._update_result_count()
                
        except Exception as e:
            self._update_status(f"Search error: {str(e)}", True)

    def replace_next(self) -> None:
        """Replace next occurrence."""
        if not self.replace_mode:
            return
        
        find_text = self.find_text_var.get()
        if not find_text:
            self._update_status("Please enter search text", True)
            return
        
        try:
            search_params = self._create_search_params()
            result = self.search_engine.replace_next(search_params)
            
            if result:
                self._update_status(f"Replaced: {find_text} → {search_params.replace_text}")
                self._navigate_to_result(result)
            else:
                self._update_status("Text not found")
                
        except Exception as e:
            self._update_status(f"Replace error: {str(e)}", True)

    def replace_all(self) -> None:
        """Replace all occurrences."""
        if not self.replace_mode:
            return
        
        find_text = self.find_text_var.get()
        if not find_text:
            self._update_status("Please enter search text", True)
            return
        
        try:
            search_params = self._create_search_params()
            
            # Confirm with user for replace all
            count = self.search_engine.count_occurrences(search_params)
            if count == 0:
                self._update_status("Text not found")
                return
            
            response = messagebox.askyesno(
                "Replace All",
                f"Replace {count} occurrence(s) of '{find_text}' with '{search_params.replace_text}'?"
            )
            
            if response:
                replaced_count = self.search_engine.replace_all(search_params)
                self._update_status(f"Replaced {replaced_count} occurrence(s)")
            else:
                self._update_status("Replace all cancelled")
                
        except Exception as e:
            self._update_status(f"Replace error: {str(e)}", True)

    def _navigate_to_result(self, result: SearchResult) -> None:
        """Navigate to a search result."""
        # This should be implemented by the main window
        # For now, we'll just store the result
        pass

    def show(self) -> None:
        """Show the search dialog."""
        if self.dialog:
            self.dialog.deiconify()
            self.dialog.lift()
            self.dialog.focus_set()
            
            # Focus on find entry and select all text
            self.find_entry.focus_set()
            self.find_entry.select_range(0, tk.END)

    def hide(self) -> None:
        """Hide the search dialog."""
        if self.dialog:
            self.dialog.withdraw()

    def set_replace_mode(self, replace_mode: bool) -> None:
        """Set replace mode and recreate dialog if necessary."""
        if self.replace_mode != replace_mode:
            self.replace_mode = replace_mode
            
            # Recreate dialog with new mode
            if self.dialog:
                self.dialog.destroy()
            self._create_dialog()

    def set_find_text(self, text: str) -> None:
        """Set the find text."""
        self.find_text_var.set(text)

    def get_find_text(self) -> str:
        """Get the current find text."""
        return self.find_text_var.get()

    def destroy(self) -> None:
        """Destroy the dialog."""
        if self.dialog:
            self.dialog.destroy()
            self.dialog = None


class ZMCSearchResultsWindow:
    """Window for displaying search results in a list."""
    
    def __init__(self, parent: tk.Tk, search_results: List[SearchResult]):
        """
        Initialize search results window.
        
        Args:
            parent: Parent window
            search_results: List of search results to display
        """
        self.parent = parent
        self.search_results = search_results
        
        self.window: Optional[tk.Toplevel] = None
        self._create_window()

    def _create_window(self) -> None:
        """Create the results window."""
        self.window = tk.Toplevel(self.parent)
        self.window.title(f"Search Results - {len(self.search_results)} matches")
        self.window.geometry("600x400")
        self.window.transient(self.parent)
        
        # Create results list
        main_frame = ttk.Frame(self.window, padding="5")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Results treeview
        columns = ("Script", "Dialog", "Match", "Context")
        self.results_tree = ttk.Treeview(main_frame, columns=columns, show="tree headings", height=15)
        
        # Configure columns
        self.results_tree.heading("#0", text="", anchor=tk.W)
        self.results_tree.column("#0", width=0, stretch=False)
        
        for col in columns:
            self.results_tree.heading(col, text=col, anchor=tk.W)
        
        self.results_tree.column("Script", width=80, anchor=tk.CENTER)
        self.results_tree.column("Dialog", width=80, anchor=tk.CENTER)
        self.results_tree.column("Match", width=150)
        self.results_tree.column("Context", width=250)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=v_scrollbar.set)
        
        h_scrollbar = ttk.Scrollbar(main_frame, orient=tk.HORIZONTAL, command=self.results_tree.xview)
        self.results_tree.configure(xscrollcommand=h_scrollbar.set)
        
        # Pack widgets
        self.results_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(0, weight=1)
        
        # Populate results
        self._populate_results()
        
        # Button frame
        button_frame = ttk.Frame(self.window, padding="5")
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="Close", command=self.close).pack(side=tk.RIGHT)
        
        # Bindings
        self.results_tree.bind('<Double-1>', self._on_result_double_click)

    def _populate_results(self) -> None:
        """Populate the results tree with search results."""
        for i, result in enumerate(self.search_results):
            # Create context text (truncated)
            context = f"{result.context_before}{result.matched_text}{result.context_after}"
            context = context.replace('\n', ' ').replace('\t', ' ')
            if len(context) > 100:
                context = context[:97] + "..."
            
            self.results_tree.insert(
                "", tk.END,
                values=(
                    f"{result.script_index + 1}",
                    f"{result.dialog_index + 1}",
                    result.matched_text,
                    context
                )
            )

    def _on_result_double_click(self, event) -> None:
        """Handle double-click on result item."""
        selection = self.results_tree.selection()
        if selection:
            item_index = self.results_tree.index(selection[0])
            if 0 <= item_index < len(self.search_results):
                result = self.search_results[item_index]
                # Navigate to result (would be implemented by main window)
                pass

    def show(self) -> None:
        """Show the results window."""
        if self.window:
            self.window.deiconify()
            self.window.lift()

    def close(self) -> None:
        """Close the results window."""
        if self.window:
            self.window.destroy()
            self.window = None
