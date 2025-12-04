"""
Search and replace engine for ZELDA: The Minish Cap Script Editor.

This module provides comprehensive search and replace functionality across
all loaded scripts, supporting various search options and modes.
"""

import re
from typing import List, Optional, Generator, Tuple
from dataclasses import dataclass

from core.zmc_models import (
    SearchResult, SearchParameters, EditorState,
    ScriptData, DialogData
)


class ZMCSearchEngine:
    """Handles search and replace operations across ROM scripts."""
    
    def __init__(self, editor_state: EditorState):
        """
        Initialize search engine with editor state.
        
        Args:
            editor_state: Current editor state containing scripts
        """
        self.editor_state = editor_state
        self.last_search_params: Optional[SearchParameters] = None
        self.current_position = (0, 0, 0)  # (script_index, dialog_index, text_position)

    def find_next(self, search_params: SearchParameters, 
                  start_script: int = -1, start_dialog: int = -1, 
                  start_pos: int = -1) -> Optional[SearchResult]:
        """
        Find next occurrence of search text.
        
        Args:
            search_params: Search parameters and options
            start_script: Starting script index (-1 for current)
            start_dialog: Starting dialog index (-1 for current)
            start_pos: Starting position in text (-1 for current)
            
        Returns:
            SearchResult if found, None otherwise
        """
        if not search_params.find_text:
            return None
        
        # Use current position if not specified
        if start_script == -1:
            start_script = self.editor_state.current_script_index
        if start_dialog == -1:
            start_dialog = self.editor_state.current_dialog_index
        if start_pos == -1:
            current_dialog = self.editor_state.get_current_dialog()
            start_pos = 0 if not current_dialog else len(current_dialog.text)
        
        # Store search parameters for repeat operations
        self.last_search_params = search_params
        
        # Perform the search
        if search_params.search_direction_forward:
            return self._find_forward(search_params, start_script, start_dialog, start_pos)
        else:
            return self._find_backward(search_params, start_script, start_dialog, start_pos)

    def find_previous(self, search_params: Optional[SearchParameters] = None) -> Optional[SearchResult]:
        """Find previous occurrence using last search parameters."""
        if search_params is None:
            search_params = self.last_search_params
        
        if not search_params:
            return None
        
        # Reverse direction for previous search
        reverse_params = SearchParameters(
            find_text=search_params.find_text,
            replace_text=search_params.replace_text,
            case_sensitive=search_params.case_sensitive,
            whole_word=search_params.whole_word,
            use_regex=search_params.use_regex,
            search_all_scripts=search_params.search_all_scripts,
            search_direction_forward=not search_params.search_direction_forward,
            wrap_around=search_params.wrap_around
        )
        
        return self.find_next(reverse_params)

    def find_all(self, search_params: SearchParameters) -> List[SearchResult]:
        """
        Find all occurrences of search text.
        
        Args:
            search_params: Search parameters and options
            
        Returns:
            List of all search results
        """
        results = []
        
        if not search_params.find_text or not self.editor_state.scripts:
            return results
        
        # Search through all scripts
        for script_idx, script in enumerate(self.editor_state.scripts):
            if not search_params.search_all_scripts and script_idx != self.editor_state.current_script_index:
                continue
                
            for dialog_idx, dialog in enumerate(script.dialogs):
                dialog_results = self._search_in_text(
                    search_params, dialog.text, script_idx, dialog_idx
                )
                results.extend(dialog_results)
        
        return results

    def replace_next(self, search_params: SearchParameters) -> Optional[SearchResult]:
        """
        Find and replace next occurrence.
        
        Args:
            search_params: Search and replace parameters
            
        Returns:
            SearchResult of replaced text, None if not found
        """
        # Find the next occurrence
        result = self.find_next(search_params)
        
        if result:
            # Replace the text
            success = self._replace_at_position(
                result.script_index, result.dialog_index,
                result.match_start, result.match_end,
                search_params.replace_text
            )
            
            if success:
                # Update the result to reflect the replacement
                result.matched_text = search_params.replace_text
                return result
        
        return None

    def replace_all(self, search_params: SearchParameters) -> int:
        """
        Replace all occurrences of search text.
        
        Args:
            search_params: Search and replace parameters
            
        Returns:
            Number of replacements made
        """
        if not search_params.find_text:
            return 0
        
        replace_count = 0
        
        # Get all matches first (to avoid modifying while iterating)
        all_results = self.find_all(search_params)
        
        # Sort by position (reverse order to maintain indices during replacement)
        all_results.sort(key=lambda r: (r.script_index, r.dialog_index, r.match_start), reverse=True)
        
        # Perform replacements
        for result in all_results:
            success = self._replace_at_position(
                result.script_index, result.dialog_index,
                result.match_start, result.match_end,
                search_params.replace_text
            )
            if success:
                replace_count += 1
        
        return replace_count

    def _find_forward(self, search_params: SearchParameters, 
                     start_script: int, start_dialog: int, 
                     start_pos: int) -> Optional[SearchResult]:
        """Find next occurrence searching forward."""
        if not self.editor_state.scripts:
            return None
        
        script_count = len(self.editor_state.scripts)
        wrapped = False
        
        current_script = max(0, min(start_script, script_count - 1))
        
        while True:
            script = self.editor_state.scripts[current_script]
            
            # Determine starting dialog for this script
            if current_script == start_script:
                current_dialog = max(0, min(start_dialog, len(script.dialogs) - 1))
            else:
                current_dialog = 0
            
            # Search through dialogs in current script
            for dialog_idx in range(current_dialog, len(script.dialogs)):
                dialog = script.dialogs[dialog_idx]
                
                # Determine starting position for this dialog
                if current_script == start_script and dialog_idx == start_dialog:
                    search_start_pos = start_pos
                else:
                    search_start_pos = 0
                
                # Search in this dialog
                results = self._search_in_text(
                    search_params, dialog.text, current_script, dialog_idx, search_start_pos
                )
                
                if results:
                    # Update current position
                    result = results[0]
                    self.current_position = (current_script, dialog_idx, result.match_end)
                    return result
            
            # Move to next script
            if search_params.search_all_scripts:
                current_script += 1
                
                # Check for wrap-around
                if current_script >= script_count:
                    if search_params.wrap_around and not wrapped:
                        current_script = 0
                        wrapped = True
                    else:
                        break
                
                # Check if we've completed a full loop
                if wrapped and current_script >= start_script:
                    break
            else:
                # Only search current script
                break
        
        return None

    def _find_backward(self, search_params: SearchParameters,
                      start_script: int, start_dialog: int,
                      start_pos: int) -> Optional[SearchResult]:
        """Find next occurrence searching backward."""
        if not self.editor_state.scripts:
            return None
        
        script_count = len(self.editor_state.scripts)
        wrapped = False
        
        current_script = max(0, min(start_script, script_count - 1))
        
        while True:
            script = self.editor_state.scripts[current_script]
            
            # Determine starting dialog for this script
            if current_script == start_script:
                current_dialog = min(start_dialog, len(script.dialogs) - 1)
            else:
                current_dialog = len(script.dialogs) - 1
            
            # Search through dialogs in current script (backwards)
            for dialog_idx in range(current_dialog, -1, -1):
                dialog = script.dialogs[dialog_idx]
                
                # Determine ending position for this dialog (search backwards from here)
                if current_script == start_script and dialog_idx == start_dialog:
                    search_end_pos = start_pos
                else:
                    search_end_pos = len(dialog.text)
                
                # Search in this dialog (backwards)
                results = self._search_in_text_backward(
                    search_params, dialog.text, current_script, dialog_idx, search_end_pos
                )
                
                if results:
                    # Update current position
                    result = results[-1]  # Last result when searching backward
                    self.current_position = (current_script, dialog_idx, result.match_start)
                    return result
            
            # Move to previous script
            if search_params.search_all_scripts:
                current_script -= 1
                
                # Check for wrap-around
                if current_script < 0:
                    if search_params.wrap_around and not wrapped:
                        current_script = script_count - 1
                        wrapped = True
                    else:
                        break
                
                # Check if we've completed a full loop
                if wrapped and current_script <= start_script:
                    break
            else:
                # Only search current script
                break
        
        return None

    def _search_in_text(self, search_params: SearchParameters, text: str,
                       script_idx: int, dialog_idx: int, 
                       start_pos: int = 0) -> List[SearchResult]:
        """Search for pattern in text and return results."""
        results = []
        
        if not text or start_pos >= len(text):
            return results
        
        search_text = text[start_pos:]
        pattern = self._build_search_pattern(search_params)
        
        if not pattern:
            return results
        
        try:
            flags = search_params.get_search_flags()
            regex = re.compile(pattern, flags)
            
            for match in regex.finditer(search_text):
                # Adjust positions for the start_pos offset
                match_start = match.start() + start_pos
                match_end = match.end() + start_pos
                
                # Get context around the match
                context_size = 20
                context_start = max(0, match_start - context_size)
                context_end = min(len(text), match_end + context_size)
                
                result = SearchResult(
                    script_index=script_idx,
                    dialog_index=dialog_idx,
                    match_start=match_start,
                    match_end=match_end,
                    matched_text=match.group(),
                    context_before=text[context_start:match_start],
                    context_after=text[match_end:context_end]
                )
                
                results.append(result)
                
        except re.error:
            # Invalid regex pattern
            pass
        
        return results

    def _search_in_text_backward(self, search_params: SearchParameters, text: str,
                                script_idx: int, dialog_idx: int,
                                end_pos: int) -> List[SearchResult]:
        """Search for pattern in text backwards and return results."""
        if end_pos <= 0:
            return []
        
        # Search from beginning to end_pos, then reverse the results
        search_text = text[:end_pos]
        results = self._search_in_text(search_params, search_text, script_idx, dialog_idx, 0)
        
        # Return results in reverse order for backward search
        return list(reversed(results))

    def _build_search_pattern(self, search_params: SearchParameters) -> str:
        """Build regex pattern from search parameters."""
        pattern = search_params.find_text
        
        if not search_params.use_regex:
            # Escape regex special characters for literal search
            pattern = re.escape(pattern)
        
        if search_params.whole_word:
            # Add word boundaries
            pattern = r'\b' + pattern + r'\b'
        
        return pattern

    def _replace_at_position(self, script_idx: int, dialog_idx: int,
                            start_pos: int, end_pos: int,
                            replacement_text: str) -> bool:
        """Replace text at specific position in dialog."""
        try:
            script = self.editor_state.scripts[script_idx]
            dialog = script.dialogs[dialog_idx]
            
            # Perform the replacement
            new_text = (
                dialog.text[:start_pos] + 
                replacement_text + 
                dialog.text[end_pos:]
            )
            
            # Update the dialog
            dialog.modify_text(new_text)
            script.is_modified = True
            self.editor_state.has_unsaved_changes = True
            
            return True
            
        except (IndexError, AttributeError):
            return False

    def get_current_position(self) -> Tuple[int, int, int]:
        """Get current search position (script, dialog, text position)."""
        return self.current_position

    def set_current_position(self, script_idx: int, dialog_idx: int, text_pos: int) -> None:
        """Set current search position."""
        self.current_position = (script_idx, dialog_idx, text_pos)

    def count_occurrences(self, search_params: SearchParameters) -> int:
        """Count total occurrences of search text."""
        return len(self.find_all(search_params))

    def get_search_statistics(self, search_params: SearchParameters) -> dict:
        """Get detailed statistics about search results."""
        results = self.find_all(search_params)
        
        stats = {
            'total_matches': len(results),
            'scripts_with_matches': 0,
            'dialogs_with_matches': 0,
            'matches_per_script': {},
            'matches_per_dialog': {}
        }
        
        scripts_with_matches = set()
        dialogs_with_matches = set()
        
        for result in results:
            script_key = result.script_index
            dialog_key = (result.script_index, result.dialog_index)
            
            scripts_with_matches.add(script_key)
            dialogs_with_matches.add(dialog_key)
            
            # Count matches per script
            if script_key not in stats['matches_per_script']:
                stats['matches_per_script'][script_key] = 0
            stats['matches_per_script'][script_key] += 1
            
            # Count matches per dialog
            if dialog_key not in stats['matches_per_dialog']:
                stats['matches_per_dialog'][dialog_key] = 0
            stats['matches_per_dialog'][dialog_key] += 1
        
        stats['scripts_with_matches'] = len(scripts_with_matches)
        stats['dialogs_with_matches'] = len(dialogs_with_matches)
        
        return stats
