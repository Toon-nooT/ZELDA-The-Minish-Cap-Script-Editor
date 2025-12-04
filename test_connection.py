#!/usr/bin/env python3
"""
Quick test script to debug LLM connection issues.
"""

import os
import sys
from pathlib import Path

# Add the current directory to path to import our modules
sys.path.insert(0, str(Path(__file__).parent))

from utils.llm_client import LLMClient, LLMClientError
from dotenv import load_dotenv

def test_environment():
    """Test environment variables."""
    print("=== ENVIRONMENT TEST ===")
    load_dotenv()
    
    api_key = os.getenv('OPENAI_API_KEY')
    api_url = os.getenv('OPENAI_API_URL')
    model = os.getenv('OPENAI_API_MODEL_TXT')
    
    print(f"API Key present: {'Yes' if api_key else 'No'}")
    if api_key:
        print(f"API Key length: {len(api_key)}")
        print(f"API Key starts with: {api_key[:20]}...")
    
    print(f"API URL: {api_url}")
    print(f"Model: {model}")
    print()

def test_basic_connection():
    """Test basic HTTP connection."""
    print("=== BASIC CONNECTION TEST ===")
    try:
        import requests
        
        load_dotenv()
        api_url = os.getenv('OPENAI_API_URL', 'https://api.openai.com/v1/')
        if not api_url.endswith('/'):
            api_url += '/'
        
        # Test basic connectivity
        test_url = api_url.replace('/v1/', '').rstrip('/')
        print(f"Testing basic connectivity to: {test_url}")
        
        response = requests.get(test_url, timeout=10)
        print(f"Basic connectivity: HTTP {response.status_code}")
        
    except Exception as e:
        print(f"Basic connectivity failed: {e}")
    print()

def test_llm_client():
    """Test LLM client directly."""
    print("=== LLM CLIENT TEST ===")
    try:
        client = LLMClient()
        print(f"LLM Client initialized successfully")
        
        info = client.get_model_info()
        print(f"Model info: {info}")
        
        print("Testing connection...")
        success, message = client.test_connection()
        
        print(f"Connection test result: {'SUCCESS' if success else 'FAILED'}")
        print(f"Message: {message}")
        
    except Exception as e:
        print(f"LLM Client test failed: {e}")
        import traceback
        traceback.print_exc()
    print()

def main():
    """Run all tests."""
    print("ZELDA Editor Translation Connection Test")
    print("=" * 50)
    
    test_environment()
    test_basic_connection()
    test_llm_client()
    
    print("Test complete!")

if __name__ == "__main__":
    main()
