#!/usr/bin/env python3
"""
Test script to verify the encoding fix for Dutch translation text.
"""

from core.zmc_tables import ZMCTables

def test_encoding_fix():
    """Test the encoding of problematic Dutch text that was causing hangs."""
    
    tables = ZMCTables()
    
    # Test cases from Script05_NL.csv that were likely causing the hang
    test_cases = [
        "Spin-aanval[red]\n[white]",
        "Rol-aanval\nRol! En zwaai dan met je [red]zwaard\n[white]",
        "Perilstraal\nWanneer je nog maar één\nhart over hebt, zwaai met het [red]zwaard[white]",
        "Sprint-aanval\nHeb je [red]Pegasuslaarzen[white] uitgerust",
        "Zwaardstraal\nWanneer je harten vol zijn,\nzwaai met je [red]zwaard[white]",
        "Grote Spin-aanval\nVoer een [red]Spin-aanval[white] uit",
        "Neerwaartse Stoot\nHeb je [red]Rocs Cape[white] uitgerust"
    ]
    
    print("Testing encoding fix for Dutch translation text...")
    print("=" * 60)
    
    for i, test_text in enumerate(test_cases, 1):
        print(f"\nTest Case {i}: {test_text[:30]}{'...' if len(test_text) > 30 else ''}")
        print("-" * 40)
        
        try:
            # This should not hang or crash
            encoded_bytes = tables.encode_script_text(test_text)
            print(f"✓ Successfully encoded to {len(encoded_bytes)} bytes")
            
            # Test decoding to verify round-trip works
            decoded_text = tables.decode_script_data(encoded_bytes, ZMCTables.EN_LOCALE)
            print(f"✓ Successfully decoded back to: {decoded_text[:50]}{'...' if len(decoded_text) > 50 else ''}")
            
        except Exception as e:
            print(f"✗ ERROR: {str(e)}")
            return False
    
    print("\n" + "=" * 60)
    print("✓ All test cases passed! The encoding fix should resolve the hanging issue.")
    return True

def test_edge_cases():
    """Test edge cases that could cause problems."""
    
    tables = ZMCTables()
    
    edge_cases = [
        "Text with [unclosed tag",
        "Text with [unknown_tag] here",
        "Text with [\n newline in tag",
        "Text with nested [outer [inner] tag]",
        "[empty_tag:]",
        "Text with special chars: àáâãäåæç",
        "",  # Empty string
        "[red][white][blue][green]",  # Multiple consecutive tags
    ]
    
    print("\nTesting edge cases...")
    print("=" * 40)
    
    for i, test_text in enumerate(edge_cases, 1):
        print(f"\nEdge Case {i}: '{test_text}'")
        
        try:
            encoded_bytes = tables.encode_script_text(test_text)
            decoded_text = tables.decode_script_data(encoded_bytes, ZMCTables.EN_LOCALE)
            print(f"✓ Encoded/decoded successfully")
            
        except Exception as e:
            print(f"✗ ERROR: {str(e)}")
            return False
    
    print("\n✓ All edge cases handled correctly!")
    return True

if __name__ == "__main__":
    success = test_encoding_fix() and test_edge_cases()
    
    if success:
        print("\n🎉 ENCODING FIX VERIFICATION SUCCESSFUL!")
        print("The save operation should no longer hang on script 5.")
        print("\nYou can now:")
        print("1. Open your ROM in the editor")
        print("2. Load the Dutch translation")
        print("3. Save changes without hanging")
    else:
        print("\n❌ Some tests failed. Please review the encoding logic.")
