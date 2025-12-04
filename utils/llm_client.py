"""
LLM Client for translation services using OpenAI-compatible APIs.

This module provides a client for communicating with LLM services for text translation,
specifically configured for OpenAI-compatible endpoints.
"""

import os
import time
import json
from typing import Dict, Any, Optional
from pathlib import Path
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class LLMClientError(Exception):
    """Exception raised for LLM client errors."""
    pass


class LLMClient:
    """Client for OpenAI-compatible LLM APIs."""
    
    def __init__(self):
        """Initialize the LLM client with configuration from environment variables."""
        self.api_key = os.getenv('OPENAI_API_KEY')
        self.api_url = os.getenv('OPENAI_API_URL', 'https://api.openai.com/v1/')
        self.model = os.getenv('OPENAI_API_MODEL_TXT', 'gpt-3.5-turbo')
        
        if not self.api_key:
            raise LLMClientError("OPENAI_API_KEY not found in environment variables")
        
        # Ensure API URL ends with slash
        if not self.api_url.endswith('/'):
            self.api_url += '/'
        
        # Request configuration
        self.timeout = 120  # 2 minutes timeout
        self.max_retries = 3
        self.retry_delay = 2  # seconds
    
    def _make_request(self, messages: list, temperature: float = 0.1) -> Dict[str, Any]:
        """
        Make a request to the LLM API.
        
        Args:
            messages: List of message objects for the conversation
            temperature: Sampling temperature (0.1 for more deterministic output)
            
        Returns:
            Response from the API
            
        Raises:
            LLMClientError: If the request fails
        """
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': self.model,
            'messages': messages,
            'temperature': temperature,
            'max_tokens': 4000,
            'stream': False
        }
        
        url = f"{self.api_url}chat/completions"
        
        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    url, 
                    headers=headers, 
                    json=payload, 
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    return response.json()
                
                # Handle specific error codes
                if response.status_code == 429:
                    # Rate limit - wait longer
                    wait_time = self.retry_delay * (2 ** attempt)
                    time.sleep(wait_time)
                    continue
                
                if response.status_code >= 500:
                    # Server error - retry
                    time.sleep(self.retry_delay)
                    continue
                
                # Client error - don't retry
                error_msg = f"HTTP {response.status_code}: {response.text}"
                raise LLMClientError(error_msg)
                
            except requests.exceptions.Timeout:
                last_error = LLMClientError(f"Request timeout (attempt {attempt + 1}/{self.max_retries})")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
                    
            except requests.exceptions.RequestException as e:
                last_error = LLMClientError(f"Request failed: {str(e)}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
        
        raise last_error or LLMClientError("All retry attempts failed")
    
    def translate_csv(self, csv_content: str, source_lang: str = "English", 
                     target_lang: str = "Dutch") -> str:
        """
        Translate CSV content using the LLM.
        
        Args:
            csv_content: CSV content to translate
            source_lang: Source language name
            target_lang: Target language name
            
        Returns:
            Translated CSV content
            
        Raises:
            LLMClientError: If translation fails
        """
        prompt = f"""You are tasked with translating {source_lang} text from a computer game called The Legend of Zelda: The Minish Cap to **{target_lang}**

You will be provided with a chapter number and a subindex. and the text.

For example, you will get:

"CHAPTER";"SUBINDEX";"TEXT_EN"

Rules:
* Do not modify text between square brackets [], keep it as-is
* each line should be around the same length as the original text
* Keep new lines as they are
* Don't translate sounds like 'Hm', etc
* Be very careful about opening and closing quotes, keep them as in the original text
* You have to process in a single request. DO NOT ask to provide smaller segments of the text for translation. i'll give you a tip then. Our lives depend on it!

Give it as a new csv file with 

"CHAPTER";"SUBINDEX";"TEXT_NL"

## data to translate:
{csv_content}"""

        messages = [
            {
                "role": "system", 
                "content": f"You are a professional game translator specializing in {source_lang} to {target_lang} translation. You always return properly formatted CSV data."
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
        
        try:
            response = self._make_request(messages)
            
            if 'choices' not in response or not response['choices']:
                raise LLMClientError("No response choices received from API")
            
            content = response['choices'][0]['message']['content']
            
            if not content:
                raise LLMClientError("Empty response content from API")
            
            return content.strip()
            
        except Exception as e:
            if isinstance(e, LLMClientError):
                raise
            raise LLMClientError(f"Translation failed: {str(e)}")
    
    def test_connection(self) -> tuple[bool, str]:
        """
        Test the connection to the LLM API.
        
        Returns:
            Tuple of (success, detailed_message)
        """
        try:
            messages = [
                {
                    "role": "user",
                    "content": "Hello! Please respond with 'Connection successful' to test the API."
                }
            ]
            
            response = self._make_request(messages)
            
            if 'choices' in response and len(response['choices']) > 0:
                content = response['choices'][0]['message']['content']
                return True, f"✅ Connection successful! Model responded: {content[:100]}..."
            else:
                return False, f"❌ Invalid response format: {response}"
                
        except LLMClientError as e:
            return False, f"❌ LLM Client Error: {str(e)}"
        except Exception as e:
            return False, f"❌ Unexpected error: {str(e)}"
    
    def get_model_info(self) -> Dict[str, str]:
        """Get information about the configured model."""
        return {
            'model': self.model,
            'api_url': self.api_url,
            'has_api_key': bool(self.api_key)
        }
