# for each file in this folder ending with _NL.csv, load the csv, look into column "TEXT_NL"
# split that text into lines, and for each line, count the number of characters
# if it is more than 41 characters, print the "CHAPTER";"SUBINDEX";"TEXT_NL"

"""Zelda Minish Cap Script Editor (ZMCSEditor) - Translation Optimisation Tool
This module provides functionality to analyse and optimise translated script files
for The Legend of Zelda: The Minish Cap. It checks for text length issues in the
translated CSV files to ensure they fit within the game's constraints.
"""
import os
import csv
from pathlib import Path
import re
def analyse_translation_files(directory: Path) -> None:
    """
    Analyse translation CSV files in the specified directory for text length issues.
    
    Args:
        directory: Path to the directory containing translation CSV files.
    """
    max_length = 41  # Maximum allowed characters per line
    total_lines = 0
    exceeding_lines = 0
    lengths = []
    
    # Iterate over all CSV files ending with _NL.csv in the current directory
    for file_path in directory.glob("*_NL.csv"):
        
        with file_path.open(newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile, delimiter=';')
            
            for row in reader:
                text_nl = row.get("TEXT_NL", "") # or ""
                try:
                    lines = text_nl.splitlines()
                except Exception as e:
                    print(f"FATAL Error splitting lines in file {file_path.name}, row {row}: {e}")
                    return
                
                for line in lines:
                    total_lines += 1
                    # since directions in square brackets don't count toward the limit, eg [green]Business Scrub[white]
                    # remove those before counting
                    line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
                    line_length = len(line_cleaned)
                    lengths.append(line_length)
                    if line_length > max_length:
                        exceeding_lines += 1
                        chapter = row.get("CHAPTER", "Unknown")
                        subindex = row.get("SUBINDEX", "Unknown")
                        print(f"Exceeded length in {file_path.name} - Chapter: {chapter}, Subindex: {subindex}, Length: {line_length}")
                        print(f"Text: {line_cleaned}\n")
    if lengths:
        average_length = sum(lengths) / total_lines
        max_length_found = max(lengths)
        
        print(f"\n***Summary of translated files analysis:***")
        print(f"Total lines analysed: {total_lines}")
        print(f"Lines exceeding {max_length} characters: {exceeding_lines}")
        print(f"Average line length: {average_length:.2f}")
        print(f"Maximum line length found: {max_length_found}")
    else:
        print("No lines found in the analysed files.")

# for each file in this folder not containing a "_" in its name, load the csv, look into column "TEXT_EN"
# split that text into lines, and for each line, count the number of characters
# create statistics about how many lines are longer than 41 characters, and what the maximum length is
# print a summary at the end, including average, mean, maximum length, and number of lines exceeding 41 characters
def analyse_original_files(directory: Path) -> None:
    """
    Analyse original CSV files in the specified directory for text length statistics.
    
    Args:
        directory: Path to the directory containing original CSV files.
    """
    max_length = 41  # Maximum allowed characters per line
    total_lines = 0
    exceeding_lines = 0
    lengths = []
    
    # Iterate over all CSV files not containing "_" in their name
    for file_path in directory.glob("*.csv"):
        if "_" in file_path.name:
            continue
        
        with file_path.open(newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile, delimiter=';')
            
            for row in reader:
                text_en = row.get("TEXT_EN", "") or ""
                lines = text_en.splitlines()
                
                for line in lines:
                    # since directions in square brackets don't count toward the limit, eg [green]Business Scrub[white]
                    # remove those before counting
                    line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
                    line_length = len(line_cleaned)
                    lengths.append(line_length)
                    total_lines += 1
                    
                    if line_length > max_length:
                        exceeding_lines += 1
                        chapter = row.get("CHAPTER", "Unknown")
                        subindex = row.get("SUBINDEX", "Unknown")
                        print(f"Exceeded length in {file_path.name} - Chapter: {chapter}, Subindex: {subindex}, Length: {len(line)}")
                        print(f"Text: {line}\n")
    
    if lengths:
        average_length = sum(lengths) / total_lines
        max_length_found = max(lengths)
        
        print(f"\n***Summary of original files analysis:***")
        print(f"Total lines analysed: {total_lines}")
        print(f"Lines exceeding {max_length} characters: {exceeding_lines}")
        print(f"Average line length: {average_length:.2f}")
        print(f"Maximum line length found: {max_length_found}")
    else:
        print("No lines found in the analysed files.")



# Cleanup function: if there is a one liner translation value that exceeds the limit, move words to a second line, so that all lines are less than the limit.

def optimize_text_lines(text: str, max_length: int = 38) -> str:
    """
    Optimize text by redistributing words across lines to ensure no line exceeds max_length.
    
    For single-line text: Split into multiple lines at word boundaries.
    For multi-line text: Redistribute words between existing lines, preserve empty lines.
    
    Args:
        text: The text to optimize (may contain multiple lines)
        max_length: Maximum allowed characters per line (excluding formatting codes)
    
    Returns:
        Optimized text with lines under the character limit
    """
    if not text.strip():
        return text
    
    lines = text.splitlines()
    
    # Check if any lines need optimization
    lines_need_optimization = []
    for i, line in enumerate(lines):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        if len(line_cleaned) > max_length:
            lines_need_optimization.append(i)
    
    if not lines_need_optimization:
        return text  # No optimization needed
    
    # Handle single line case
    if len(lines) == 1:
        return _split_long_line(lines[0], max_length)
    
    # Handle multi-line case: redistribute words between lines while preserving empty lines
    return _optimize_multiline_text(lines, max_length)


def _split_long_line(line: str, max_length: int) -> str:
    """
    Split a single long line into multiple lines at word boundaries.
    Preserves formatting codes in their correct semantic positions.
    """
    # Parse the line into segments: words and formatting codes
    segments = _parse_text_with_codes(line)
    
    if not segments:
        return line
    
    # Build lines while preserving code relationships
    result_lines = []
    current_line_segments = []
    current_line_length = 0
    
    for segment in segments:
        if segment['type'] == 'code':
            # Codes don't count toward length, just add them
            current_line_segments.append(segment)
        else:  # word
            word = segment['text']
            # Skip if this is just a space segment
            if word.strip() == '':
                if current_line_length > 0:  # Only add space if we have content
                    current_line_segments.append(segment)
                    current_line_length += len(word)
                continue
                
            # Check if adding this word would exceed the limit
            test_length = current_line_length + (1 if current_line_length > 0 and current_line_segments and current_line_segments[-1]['text'].strip() != '' else 0) + len(word)
            
            if test_length <= max_length:
                # Add space before word if needed
                if current_line_length > 0 and current_line_segments and current_line_segments[-1]['text'].strip() != '':
                    current_line_segments.append({'type': 'word', 'text': ' '})
                    current_line_length += 1
                current_line_segments.append(segment)
                current_line_length += len(word)
            else:
                # Start a new line
                if current_line_segments:
                    result_lines.append(_segments_to_text(current_line_segments))
                current_line_segments = [segment]
                current_line_length = len(word)
                
                # If even a single word is too long, we'll have to keep it as is
                if len(word) > max_length:
                    result_lines.append(_segments_to_text(current_line_segments))
                    current_line_segments = []
                    current_line_length = 0
    
    if current_line_segments:
        result_lines.append(_segments_to_text(current_line_segments))
    
    return '\n'.join(result_lines) if result_lines else line


def _parse_text_with_codes(text: str) -> list:
    """
    Parse text into segments of words and formatting codes.
    Returns a list of dictionaries with 'type' and 'text' keys.
    """
    segments = []
    current_pos = 0
    
    # Find all formatting codes
    for match in re.finditer(r'\[[^\]]*\]', text):
        start, end = match.span()
        
        # Add text before the code as words
        if start > current_pos:
            text_before = text[current_pos:start]
            words = text_before.split()
            for i, word in enumerate(words):
                if i > 0:  # Add space before each word except the first
                    segments.append({'type': 'word', 'text': ' '})
                segments.append({'type': 'word', 'text': word})
        
        # Add the formatting code
        segments.append({'type': 'code', 'text': match.group()})
        current_pos = end
    
    # Add remaining text after the last code
    if current_pos < len(text):
        remaining_text = text[current_pos:]
        words = remaining_text.split()
        for i, word in enumerate(words):
            if i > 0 or (segments and segments[-1]['type'] == 'word'):  # Add space if needed
                segments.append({'type': 'word', 'text': ' '})
            segments.append({'type': 'word', 'text': word})
    
    return segments


def _segments_to_text(segments: list) -> str:
    """
    Convert a list of segments back to text.
    """
    return ''.join(segment['text'] for segment in segments)


def _optimize_multiline_text(lines: list, max_length: int) -> str:
    """
    Optimize multi-line text by redistributing words between lines.
    Preserves empty lines and their positions.
    """
    optimized_lines = []
    
    i = 0
    while i < len(lines):
        line = lines[i]
        
        # Preserve empty lines
        if not line.strip():
            optimized_lines.append(line)
            i += 1
            continue
        
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        
        # If line is OK, keep it as is
        if len(line_cleaned) <= max_length:
            optimized_lines.append(line)
            i += 1
            continue
        
        # Line needs optimization - look ahead for adjacent non-empty lines to redistribute with
        block_start = i
        block_lines = [line]
        
        # Collect adjacent non-empty lines
        j = i + 1
        while j < len(lines) and lines[j].strip() and re.sub(r'\[[^\]]*\]', '', lines[j]):
            block_lines.append(lines[j])
            j += 1
        
        # Optimize this block of lines
        optimized_block = _redistribute_words_in_block(block_lines, max_length)
        optimized_lines.extend(optimized_block)
        
        i = j  # Move past the processed block
    
    return '\n'.join(optimized_lines)


def _redistribute_words_in_block(lines: list, max_length: int) -> list:
    """
    Redistribute words within a block of consecutive non-empty lines.
    Uses segment-based approach to preserve formatting code relationships.
    """
    if len(lines) == 1:
        return _split_long_line(lines[0], max_length).split('\n')
    
    # Parse all lines into segments (words and codes combined)
    all_segments = []
    for line in lines:
        line_segments = _parse_text_with_codes(line)
        all_segments.extend(line_segments)
        # Add line break marker between lines (but not after the last line)
        if line != lines[-1]:
            all_segments.append({'type': 'line_break', 'text': ''})
    
    # Redistribute segments across lines while preserving code relationships
    result_lines = []
    current_line_segments = []
    current_line_length = 0
    
    for segment in all_segments:
        if segment['type'] == 'line_break':
            # Force a line break - finish current line and start new one
            if current_line_segments:
                result_lines.append(_segments_to_text(current_line_segments))
            current_line_segments = []
            current_line_length = 0
            continue
            
        elif segment['type'] == 'code':
            # Codes don't count toward length, just add them
            current_line_segments.append(segment)
            
        else:  # word or space
            word = segment['text']
            
            # Skip if this is just a space segment
            if word.strip() == '':
                if current_line_length > 0:  # Only add space if we have content
                    current_line_segments.append(segment)
                    current_line_length += len(word)
                continue
                
            # Check if adding this word would exceed the limit
            test_length = current_line_length + (1 if current_line_length > 0 and current_line_segments and current_line_segments[-1]['text'].strip() != '' else 0) + len(word)
            
            if test_length <= max_length:
                # Add space before word if needed
                if current_line_length > 0 and current_line_segments and current_line_segments[-1]['text'].strip() != '':
                    current_line_segments.append({'type': 'word', 'text': ' '})
                    current_line_length += 1
                current_line_segments.append(segment)
                current_line_length += len(word)
            else:
                # Start a new line
                if current_line_segments:
                    result_lines.append(_segments_to_text(current_line_segments))
                current_line_segments = [segment]
                current_line_length = len(word)
                
                # If even a single word is too long, we'll have to keep it as is
                if len(word) > max_length:
                    result_lines.append(_segments_to_text(current_line_segments))
                    current_line_segments = []
                    current_line_length = 0
    
    # Add the last line if there are remaining segments
    if current_line_segments:
        result_lines.append(_segments_to_text(current_line_segments))
    
    return result_lines if result_lines else [""]


def _distribute_words_across_lines(words: list, max_length: int, target_lines: int) -> list:
    """
    Distribute words across target number of lines, trying to balance lengths.
    """
    if not words:
        return [""]
    
    # Try to fit into target_lines first
    lines = [""] * target_lines
    line_idx = 0
    
    for word in words:
        # Try to add to current line
        test_line = lines[line_idx] + (" " if lines[line_idx] else "") + word
        
        if len(test_line) <= max_length:
            lines[line_idx] = test_line
        else:
            # Move to next line
            line_idx += 1
            if line_idx >= target_lines:
                # Need more lines
                lines.append("")
                target_lines += 1
            lines[line_idx] = word
    
    # Remove empty lines at the end
    while lines and not lines[-1]:
        lines.pop()
    
    return lines if lines else [""]


def _place_codes_in_line(line_text: str, original_codes: list) -> str:
    """
    Place formatting codes back into a line of text.
    This is a simplified placement - codes are distributed proportionally.
    """
    if not original_codes or not line_text:
        return line_text
    
    result = line_text
    
    # Sort codes by their original position
    sorted_codes = sorted(original_codes, key=lambda x: x[1])
    
    # Place codes at proportional positions in the new text
    for code, original_pos in sorted_codes:
        # Simple strategy: place at beginning if original was near beginning
        if original_pos <= 5:  # Near start
            result = code + result
        else:
            # Place at end or middle based on original position
            result = result + code
    
    return result


def _reinsert_formatting_codes(result_lines: list, formatting_codes: list, original_text: str) -> list:
    """
    Reinsert formatting codes into the split lines.
    This is a simplified version - codes are placed based on word proximity.
    """
    if not formatting_codes:
        return result_lines
    
    # For now, add codes to the first line (simplified approach)
    # In a more sophisticated version, you'd track word positions
    modified_lines = result_lines.copy()
    
    for code, _ in formatting_codes:
        if modified_lines:
            modified_lines[0] = code + modified_lines[0]
    
    return modified_lines



def optimize_translation_files(directory: Path, dry_run: bool = True) -> None:
    """
    Apply text optimization to all translation CSV files in the directory.
    
    Args:
        directory: Path to the directory containing translation CSV files
        dry_run: If True, only show what would be changed without modifying files
    """
    max_length = 41
    files_modified = 0
    total_optimizations = 0
    
    # Iterate over all CSV files ending with _NL.csv
    for file_path in directory.glob("*_NL.csv"):
        print(f"\nProcessing {file_path.name}...")
        
        rows_to_update = []
        file_needs_update = False
        
        # Read the file and identify rows that need optimization
        with file_path.open(newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile, delimiter=';')
            
            for row in reader:
                text_nl = row.get("TEXT_NL", "")
                if not text_nl:
                    continue
                
                # Check if this text needs optimization
                lines = text_nl.splitlines()
                needs_optimization = False
                for line in lines:
                    line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
                    if len(line_cleaned) > max_length:
                        needs_optimization = True
                        break
                
                if needs_optimization:
                    optimized_text = optimize_text_lines(text_nl, max_length)
                    if optimized_text != text_nl:
                        file_needs_update = True
                        chapter = row.get("CHAPTER", "Unknown")
                        subindex = row.get("SUBINDEX", "Unknown")
                        
                        if dry_run:
                            print(f"  Would optimize Chapter {chapter}, Subindex {subindex}:")
                            print(f"    Before: {repr(text_nl)}")
                            print(f"    After:  {repr(optimized_text)}")
                        else:
                            row["TEXT_NL"] = optimized_text
                            print(f"  Optimized Chapter {chapter}, Subindex {subindex}")
                        
                        total_optimizations += 1
                
                rows_to_update.append(row)
        
        # Write back the optimized file if not in dry run mode
        if file_needs_update and not dry_run:
            with file_path.open('w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ["CHAPTER", "SUBINDEX", "TEXT_NL"]
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames, delimiter=';', quoting=csv.QUOTE_ALL)
                writer.writeheader()
                writer.writerows(rows_to_update)
            
            files_modified += 1
            print(f"  ✓ File saved with optimizations")
    
    print(f"\n=== Optimization Summary ===")
    if dry_run:
        print(f"DRY RUN - No files were modified")
        print(f"Would optimize {total_optimizations} text entries across {len(list(directory.glob('*_NL.csv')))} files")
    else:
        print(f"Modified {files_modified} files")
        print(f"Optimized {total_optimizations} text entries")


def test_optimization_function():
    """
    Test the optimize_text_lines function with various examples.
    """
    print("=== Testing Text Optimization Function ===\n")
    
    # Test case 1: Single line that needs splitting
    test1 = "Ik wist niet dat het zo'n gevolgen zou hebben als ik geen avondeten maakte!"
    print("Test 1 - Single long line:")
    print(f"Original ({len(re.sub(r'\\[[^\\]]*\\]', '', test1))} chars): {test1}")
    optimized1 = optimize_text_lines(test1)
    print("Optimized:")
    for i, line in enumerate(optimized1.split('\n'), 1):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        print(f"  Line {i} ({len(line_cleaned)} chars): {line}")
    print()
    
    # Test case 2: Multi-line with one line too long
    test2 = "Ik wist niet dat het zo'n gevolgen zou hebben\nals ik geen avondeten maakte!"
    print("Test 2 - Multi-line with redistribution:")
    print("Original:")
    for i, line in enumerate(test2.split('\n'), 1):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        print(f"  Line {i} ({len(line_cleaned)} chars): {line}")
    optimized2 = optimize_text_lines(test2)
    print("Optimized:")
    for i, line in enumerate(optimized2.split('\n'), 1):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        print(f"  Line {i} ({len(line_cleaned)} chars): {line}")
    print()
    
    # Test case 3: Text with empty line that should be preserved
    test3 = "Die plek is zelfs overdag pikke en pikke en pikkedonker.\n\nEn je weet hoe spoken van de duisternis houden! Hohohoho..."
    print("Test 3 - Text with empty line:")
    print("Original:")
    for i, line in enumerate(test3.split('\n'), 1):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        if line.strip():
            print(f"  Line {i} ({len(line_cleaned)} chars): {line}")
        else:
            print(f"  Line {i} (empty): [empty line]")
    optimized3 = optimize_text_lines(test3)
    print("Optimized:")
    for i, line in enumerate(optimized3.split('\n'), 1):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        if line.strip():
            print(f"  Line {i} ({len(line_cleaned)} chars): {line}")
        else:
            print(f"  Line {i} (empty): [empty line]")
    print()
    
    # Test case 4: Text with formatting codes
    test4 = "Probeer [blue]verschillende dingen te duwen en trekken[white] om verborgen passages te vinden."
    print("Test 4 - Text with formatting codes:")
    print(f"Original ({len(re.sub(r'\\[[^\\]]*\\]', '', test4))} chars): {test4}")
    optimized4 = optimize_text_lines(test4)
    print("Optimized:")
    for i, line in enumerate(optimized4.split('\n'), 1):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        print(f"  Line {i} ({len(line_cleaned)} chars): {line}")
    print()
    
    # Test case 5: Already optimal text (should not change)
    test5 = "Dit is een korte lijn.\nEn dit ook."
    print("Test 5 - Already optimal text:")
    print("Original:")
    for i, line in enumerate(test5.split('\n'), 1):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        print(f"  Line {i} ({len(line_cleaned)} chars): {line}")
    optimized5 = optimize_text_lines(test5)
    print("Optimized:")
    for i, line in enumerate(optimized5.split('\n'), 1):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        print(f"  Line {i} ({len(line_cleaned)} chars): {line}")
    print("Should be identical:", test5 == optimized5)
    print()
    
    # Test case 6: Multi-line with variable placeholder
    test6 = "Maar zeker, dit is niet het einde van Zelda\nen [var:00]"
    print("Test 6 - Multi-line with variable placeholder:")
    print("Original:")
    for i, line in enumerate(test6.split('\n'), 1):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        print(f"  Line {i} ({len(line_cleaned)} chars): {line}")
    optimized6 = optimize_text_lines(test6)
    print("Optimized:")
    for i, line in enumerate(optimized6.split('\n'), 1):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        print(f"  Line {i} ({len(line_cleaned)} chars): {line}")
    print()
    
    # Test case 7: Multi-line with color codes around specific words
    test7 = "[snd:F901]Wat is jouw probleem?\n\nMmmm! Je staart naar mijn verbazingwekkend\nzeldzame [red]Kinstone-stuk[white]"
    print("Test 7 - Multi-line with color codes:")
    print("Original:")
    for i, line in enumerate(test7.split('\n'), 1):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        if line.strip():
            print(f"  Line {i} ({len(line_cleaned)} chars): {line}")
        else:
            print(f"  Line {i} (empty): [empty line]")
    optimized7 = optimize_text_lines(test7)
    print("Optimized:")
    for i, line in enumerate(optimized7.split('\n'), 1):
        line_cleaned = re.sub(r'\[[^\]]*\]', '', line)
        if line.strip():
            print(f"  Line {i} ({len(line_cleaned)} chars): {line}")
        else:
            print(f"  Line {i} (empty): [empty line]")
    print()


if __name__ == "__main__":
    # Set UTF-8 encoding for output
    import sys
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    script_dir = Path(__file__).parent
    
    # Check command line arguments for optimization mode
    if len(sys.argv) > 1:
        if sys.argv[1] == "test":
            # Test the optimization function
            test_optimization_function()
        elif sys.argv[1] == "optimize":
            # Apply optimizations to files
            dry_run = "--dry-run" in sys.argv or "-d" in sys.argv
            print(f"{'DRY RUN: ' if dry_run else ''}Optimizing translation files in: {script_dir}")
            optimize_translation_files(script_dir, dry_run=dry_run)
        elif sys.argv[1] == "help":
            print("Zelda Minish Cap Script Editor - Translation Optimization Tool")
            print()
            print("Usage:")
            print("  python optimise.py                    - Run analysis on translation files")
            print("  python optimise.py test               - Test optimization function with examples")
            print("  python optimise.py optimize           - Apply optimizations to translation files")
            print("  python optimise.py optimize --dry-run - Preview optimizations without applying them")
            print("  python optimise.py optimize -d        - Short form for dry-run")
            print("  python optimise.py help               - Show this help message")
            print()
            print("The optimization function will:")
            print("- Split long single lines at word boundaries")
            print("- Redistribute words between existing lines in multi-line text")
            print("- Preserve empty lines and formatting codes")
            print("- Ensure all lines are ≤ 41 characters (excluding formatting codes)")
        else:
            print(f"Unknown command: {sys.argv[1]}")
            print("Use 'python optimise.py help' for usage information")
    else:
        # Default behavior - run analysis
        print("=== Translation Files Analysis ===")
        print(f"Analyzing translation files in: {script_dir}")
        analyse_translation_files(script_dir)
        print(f"\nAnalyzing original files in: {script_dir}")
        analyse_original_files(script_dir)
        
        print("\n=== Next Steps ===")
        print("To test the optimization function:")
        print("  python optimise.py test")
        print()
        print("To preview optimizations (dry run):")
        print("  python optimise.py optimize --dry-run")
        print()
        print("To apply optimizations to files:")
        print("  python optimise.py optimize")
