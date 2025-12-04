"""
ROM Input/Output operations for ZELDA: The Minish Cap Script Editor.

This module handles reading script data from ROM files and writing modified scripts back,
preserving the complex pointer structure and memory management of the original ROM format.
"""

import struct
from typing import List, BinaryIO, Optional, Callable
from pathlib import Path
import io

from core.zmc_tables import ZMCTables


class ZMCRomIO:
    """Handles ROM file reading and writing operations for Minish Cap scripts."""
    
    # ROM constants
    JP_LOCALE = 0
    EN_LOCALE = 1
    START_OFFSET_EN = 10165648
    REALOC_OFFSET_EN = 14581156
    END_OFFSET_EN = 10467184
    JP_OFFSET = 1

    def __init__(self):
        """Initialize ROM I/O handler with character encoding tables."""
        self.tables = ZMCTables()

    @staticmethod
    def _read_little_endian_int(file: BinaryIO, size: int) -> int:
        """Read a little-endian integer of specified byte size from file."""
        data = file.read(size)
        if len(data) != size:
            raise IOError(f"Expected {size} bytes, got {len(data)}")
        
        result = 0
        for i in range(size):
            result |= data[i] << (i * 8)
        return result

    @staticmethod
    def _write_little_endian_int(file: BinaryIO, value: int, size: int) -> None:
        """Write a little-endian integer of specified byte size to file."""
        data = bytearray()
        for i in range(size):
            data.append((value >> (i * 8)) & 0xFF)
        file.write(data)

    def _read_pointers(self, file: BinaryIO, file_offset: int, ptr_size: int, ptr_len: int) -> List[int]:
        """
        Read pointer table from ROM file.
        
        Args:
            file: Open file handle
            file_offset: Offset to start reading pointers
            ptr_size: Size of each pointer in bytes (typically 4)
            ptr_len: Number of pointers to read (-1 for auto-detect)
            
        Returns:
            List of absolute pointers
        """
        pointers = []
        file.seek(file_offset)
        
        # Read first pointer to determine table size if needed
        first_pointer = self._read_little_endian_int(file, ptr_size)
        pointers.append(first_pointer + file_offset)
        
        if ptr_len <= 0:
            ptr_len = first_pointer // ptr_size
            
        # Read remaining pointers
        for i in range(ptr_len - 1):
            pointer = self._read_little_endian_int(file, ptr_size)
            pointers.append(pointer + file_offset)
            
        return pointers

    def read_scripts(self, rom_file_path: Path, offset: int, locale: int) -> List[List[str]]:
        """
        Read all scripts from ROM file.
        
        Args:
            rom_file_path: Path to ROM file
            offset: Starting offset for script data
            locale: Locale constant (JP_LOCALE or EN_LOCALE)
            
        Returns:
            List of scripts, each containing a list of dialog strings
        """
        scripts = []
        
        with open(rom_file_path, 'rb') as file:
            # Read script pointers (80 scripts)
            script_pointers = self._read_pointers(file, offset, 4, 80)
            
            for script_ptr in script_pointers:
                # Read dialog pointers for this script
                dialog_pointers = self._read_pointers(file, script_ptr, 4, -1)
                dialog_list = []
                
                for dialog_ptr in dialog_pointers:
                    # Read dialog data until null terminator
                    file.seek(dialog_ptr)
                    dialog_bytes = []
                    
                    while True:
                        byte_val = file.read(1)
                        if not byte_val:
                            break
                        byte_int = byte_val[0]
                        dialog_bytes.append(byte_int)
                        if byte_int == 0:  # Null terminator
                            break
                    
                    # Convert bytes to text using character tables
                    if dialog_bytes:
                        dialog_text = self.tables.decode_script_data(dialog_bytes, locale)
                        dialog_list.append(dialog_text)
                
                scripts.append(dialog_list)
        
        return scripts

    def _encode_script_to_binary(self, script_dialogs: List[str]) -> bytes:
        """
        Convert a script (list of dialogs) to binary data with pointer table.
        
        Args:
            script_dialogs: List of dialog strings
            
        Returns:
            Binary data for the script including pointer table
        """
        # Encode all dialogs to byte arrays
        encoded_dialogs = []
        for dialog in script_dialogs:
            encoded_bytes = self.tables.encode_script_text(dialog)
            encoded_dialogs.append(encoded_bytes)
        
        # Calculate pointer positions
        ptr_size = 4
        pointer_table_size = len(encoded_dialogs) * ptr_size
        current_offset = pointer_table_size
        
        # Build pointer table and calculate total size
        pointers = []
        for dialog_bytes in encoded_dialogs:
            pointers.append(current_offset)
            current_offset += len(dialog_bytes)
        
        # Create binary output
        output = io.BytesIO()
        
        # Write pointer table
        for ptr in pointers:
            self._write_little_endian_int(output, ptr, ptr_size)
        
        # Write dialog data
        for dialog_bytes in encoded_dialogs:
            output.write(bytes(dialog_bytes))
        
        # Align to 4-byte boundary with padding
        align = 4
        size = output.tell()
        padding_needed = (align - (size % align)) % align
        
        if padding_needed > 0:
            output.write(bytes([0xFF] * padding_needed))
        
        return output.getvalue()

    def write_scripts(self, scripts: List[List[str]], rom_file_path: Path, offset: int, 
                     progress_callback: Optional[Callable[[int, str], None]] = None) -> None:
        """
        Write modified scripts back to ROM file with batched processing for better performance.
        
        Args:
            scripts: List of scripts to write
            rom_file_path: Path to ROM file
            offset: Starting offset for script data
            progress_callback: Optional callback for progress updates (percentage, message)
        """
        def _report_progress(percentage: int, message: str = ""):
            """Helper to report progress if callback is available."""
            if progress_callback:
                progress_callback(percentage, message)
        
        total_scripts = len(scripts)
        batch_size = 10  # Process scripts in batches of 10 for better memory management
        _report_progress(5, "Starting batched script processing...")
        
        # Pre-allocate lists for all scripts to maintain pointer structure
        binary_scripts = [None] * total_scripts
        script_pointers = [0] * total_scripts
        
        # Phase 1: Convert scripts to binary format in batches (5% to 30%)
        for batch_start in range(0, total_scripts, batch_size):
            batch_end = min(batch_start + batch_size, total_scripts)
            batch_scripts = scripts[batch_start:batch_end]
            
            # Convert batch to binary format
            for i, script in enumerate(batch_scripts):
                script_index = batch_start + i
                binary_data = self._encode_script_to_binary(script)
                binary_scripts[script_index] = binary_data
                
                # Report progress for conversion (5% to 30%)
                conversion_progress = 5 + int((script_index + 1) / total_scripts * 25)
                _report_progress(conversion_progress, f"Converting script {script_index + 1} of {total_scripts}")
        
        _report_progress(30, "Calculating memory layout...")
        
        # Phase 2: Calculate memory requirements and pointer positions
        memory_available = 301536  # Available space in original ROM area  
        use_relocation = False
        current_pointer = total_scripts * 4  # Space for script pointers
        
        for i, binary_script in enumerate(binary_scripts):
            if not use_relocation and memory_available < len(binary_script):
                use_relocation = True
                current_pointer = 4415508  # Relocation area offset
            
            script_pointers[i] = current_pointer
            current_pointer += len(binary_script)
            memory_available -= len(binary_script)
        
        _report_progress(35, "Writing pointer table to ROM...")
        
        # Phase 3: Write to ROM file with batched I/O operations
        with open(rom_file_path, 'r+b') as file:
            # Write script pointer table
            file.seek(offset)
            for i in range(0, total_scripts, batch_size):
                batch_end = min(i + batch_size, total_scripts)
                
                # Write batch of pointers
                for j in range(i, batch_end):
                    self._write_little_endian_int(file, script_pointers[j], 4)
                
                # Report progress for pointer table writing (35% to 45%)
                pointer_progress = 35 + int((batch_end) / total_scripts * 10)
                _report_progress(pointer_progress, f"Writing pointers {i + 1} to {batch_end} of {total_scripts}")
            
            _report_progress(45, "Writing script data to ROM...")
            
            # Phase 4: Write script data in batches
            use_relocation = False
            memory_available = 301536
            
            for batch_start in range(0, total_scripts, batch_size):
                batch_end = min(batch_start + batch_size, total_scripts)
                
                # Write batch of script data
                for i in range(batch_start, batch_end):
                    binary_script = binary_scripts[i]
                    
                    if not use_relocation and memory_available < len(binary_script):
                        use_relocation = True
                        file.seek(self.REALOC_OFFSET_EN)
                        _report_progress(45 + int(i / total_scripts * 50), f"Switching to relocation area for script {i + 1}")
                    
                    file.write(binary_script)
                    memory_available -= len(binary_script)
                
                # Report progress for script data writing (45% to 95%)
                write_progress = 45 + int(batch_end / total_scripts * 50)
                _report_progress(write_progress, f"Writing scripts {batch_start + 1} to {batch_end} of {total_scripts}")
                
                # Force file flush after each batch to ensure data is written
                file.flush()
        
        _report_progress(100, "ROM writing complete")

    def validate_rom_file(self, rom_file_path: Path) -> bool:
        """
        Validate that the ROM file appears to be a valid Minish Cap ROM.
        
        Args:
            rom_file_path: Path to ROM file to validate
            
        Returns:
            True if ROM appears valid, False otherwise
        """
        try:
            if not rom_file_path.exists() or rom_file_path.stat().st_size < self.START_OFFSET_EN + 1000:
                return False
            
            with open(rom_file_path, 'rb') as file:
                # Try to read some script pointers to validate structure
                file.seek(self.START_OFFSET_EN)
                first_ptr = self._read_little_endian_int(file, 4)
                
                # Basic validation - first pointer should be reasonable
                if first_ptr < 100 or first_ptr > 50000:
                    return False
                
                # Try to read a few more pointers
                for _ in range(5):
                    try:
                        ptr = self._read_little_endian_int(file, 4)
                        if ptr < 0 or ptr > 100000:
                            return False
                    except IOError:
                        return False
                
                return True
                
        except Exception:
            return False

    def get_rom_info(self, rom_file_path: Path) -> dict:
        """
        Get basic information about the ROM file.
        
        Args:
            rom_file_path: Path to ROM file
            
        Returns:
            Dictionary with ROM information
        """
        info = {
            'file_size': 0,
            'is_valid': False,
            'script_count': 0,
            'estimated_locale': self.EN_LOCALE
        }
        
        try:
            info['file_size'] = rom_file_path.stat().st_size
            info['is_valid'] = self.validate_rom_file(rom_file_path)
            
            if info['is_valid']:
                with open(rom_file_path, 'rb') as file:
                    # Count scripts by reading pointer table
                    script_pointers = self._read_pointers(file, self.START_OFFSET_EN, 4, 80)
                    info['script_count'] = len(script_pointers)
                    
                    # Try to detect locale by looking at character data
                    # This is a simple heuristic - could be improved
                    file.seek(script_pointers[0])
                    sample_data = file.read(100)
                    jp_char_count = sum(1 for b in sample_data if b >= 128)
                    if jp_char_count > 20:  # Arbitrary threshold
                        info['estimated_locale'] = self.JP_LOCALE
        
        except Exception as e:
            info['error'] = str(e)
        
        return info
