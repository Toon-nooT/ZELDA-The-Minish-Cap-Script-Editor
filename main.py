"""
Main entry point for ZELDA: The Minish Cap Script Editor - Python Edition.

This module provides the main function to launch the application and handles
basic initialization, error handling, and cleanup.
"""

import sys
import os
import traceback
import tkinter as tk
from tkinter import messagebox
from pathlib import Path

# Add the parent directory to Python path to enable proper imports
project_path = Path(__file__).parent.parent
sys.path.insert(0, str(project_path))

try:
    from ui.zmc_main_window import ZMCMainWindow
except ImportError as e:
    print(f"Failed to import required modules: {e}")
    print("Make sure you're running this from the correct directory and all dependencies are installed.")
    sys.exit(1)


def show_error_dialog(title: str, message: str, details: str = "") -> None:
    """
    Show an error dialog to the user.
    
    Args:
        title: Error dialog title
        message: Main error message
        details: Detailed error information
    """
    try:
        root = tk.Tk()
        root.withdraw()  # Hide the main window
        
        if details:
            full_message = f"{message}\n\nDetails:\n{details}"
        else:
            full_message = message
            
        messagebox.showerror(title, full_message)
        root.destroy()
    except Exception:
        # Fallback to console output if GUI error dialog fails
        print(f"ERROR: {title}")
        print(f"Message: {message}")
        if details:
            print(f"Details: {details}")


def check_python_version() -> bool:
    """
    Check if the Python version is compatible.
    
    Returns:
        True if version is compatible, False otherwise
    """
    if sys.version_info < (3, 8):
        show_error_dialog(
            "Python Version Error",
            "This application requires Python 3.8 or later.\n"
            f"You are running Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}.\n\n"
            "Please upgrade your Python installation."
        )
        return False
    return True


def check_dependencies() -> bool:
    """
    Check if required dependencies are available.
    
    Returns:
        True if all dependencies are available, False otherwise
    """
    missing_modules = []
    
    # Check tkinter (usually included with Python)
    try:
        import tkinter
        import tkinter.ttk
        import tkinter.messagebox
        import tkinter.filedialog
        import tkinter.scrolledtext
        import tkinter.simpledialog
    except ImportError:
        missing_modules.append("tkinter (GUI library)")
    
    # Check standard library modules we use
    required_stdlib = [
        'pathlib', 'typing', 'dataclasses', 'enum', 're', 'struct', 
        'io', 'time', 'hashlib', 'threading'
    ]
    
    for module in required_stdlib:
        try:
            __import__(module)
        except ImportError:
            missing_modules.append(f"{module} (standard library)")
    
    if missing_modules:
        show_error_dialog(
            "Missing Dependencies",
            "The following required modules are missing:\n\n" + 
            "\n".join(f"• {module}" for module in missing_modules) +
            "\n\nPlease check your Python installation."
        )
        return False
    
    return True


def setup_application_environment() -> bool:
    """
    Set up the application environment.
    
    Returns:
        True if setup successful, False otherwise
    """
    try:
        # Set up high DPI awareness on Windows
        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                # DPI awareness is optional, continue without it
                pass
        
        # Configure tkinter for better fonts on different platforms
        if hasattr(tk, 'TkVersion') and tk.TkVersion >= 8.5:
            # Enable themed widgets
            pass
        
        return True
        
    except Exception as e:
        show_error_dialog(
            "Environment Setup Error",
            "Failed to set up application environment.",
            str(e)
        )
        return False


def main() -> int:
    """
    Main entry point for the application.
    
    Returns:
        Exit code (0 for success, non-zero for error)
    """
    try:
        # Check system requirements
        if not check_python_version():
            return 1
            
        if not check_dependencies():
            return 1
        
        # Set up application environment
        if not setup_application_environment():
            return 1
        
        # Create and run the main application
        print("Starting ZELDA: The Minish Cap Script Editor - Python Edition...")
        app = ZMCMainWindow()
        app.run()
        
        print("Application closed successfully.")
        return 0
        
    except KeyboardInterrupt:
        print("\nApplication interrupted by user.")
        return 1
        
    except Exception as e:
        error_details = traceback.format_exc()
        print(f"Unexpected error: {e}")
        print("Traceback:")
        print(error_details)
        
        show_error_dialog(
            "Unexpected Error",
            "An unexpected error occurred while running the application.\n\n"
            "Please check the console output for more details.",
            str(e)
        )
        return 1


def run_with_console() -> None:
    """
    Run the application with console output visible.
    This is useful for debugging and development.
    """
    print("=" * 60)
    print("ZELDA: The Minish Cap Script Editor - Python Edition")
    print("=" * 60)
    print(f"Python version: {sys.version}")
    print(f"Platform: {sys.platform}")
    print(f"Working directory: {os.getcwd()}")
    print("-" * 60)
    
    exit_code = main()
    
    print("-" * 60)
    print(f"Application exited with code: {exit_code}")
    
    # On Windows, pause before closing console window
    if sys.platform == "win32" and len(sys.argv) == 1:
        try:
            input("\nPress Enter to continue...")
        except (EOFError, KeyboardInterrupt):
            pass


if __name__ == "__main__":
    # If running directly, show console output
    if len(sys.argv) > 1 and sys.argv[1] == "--no-console":
        # Silent mode - don't show console output
        sys.exit(main())
    else:
        # Normal mode - show console output
        run_with_console()
