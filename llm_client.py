"""
LLM Client for interacting with Google's Gemini API.
Handles command interpretation and marketing content generation.
"""

import json
import logging
from typing import Dict, Optional, Any
import google.generativeai as genai


class LLMClient:
    """Client for interacting with Gemini API to parse commands and generate content."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the LLM client.
        
        Args:
            api_key: Google Gemini API key. If None, will try to use environment variable.
        """
        if api_key:
            genai.configure(api_key=api_key)
        else:
            # Try to configure from environment
            try:
                genai.configure()
            except Exception as e:
                raise ValueError(
                    "API key not provided. Set GOOGLE_API_KEY environment variable "
                    "or pass api_key parameter."
                ) from e
        
        # Initialize logger
        self.logger = logging.getLogger(__name__)
        
        # Use Gemini 2.5 models (free tier) first, then fallback to 1.5 models
        # Try multiple model names for compatibility
        model_names = [
            'gemini-2.5-flash',           # Gemini 2.5 free tier (fast)
            'gemini-2.5-pro-exp-03-25',   # Gemini 2.5 Pro experimental
            'gemini-2.0-flash-exp',       # Latest experimental
            'gemini-1.5-flash',           # Fallback to 1.5 flash
            'gemini-1.5-pro',             # Fallback to 1.5 pro
            'gemini-pro'                  # Legacy fallback
        ]
        self.model = None
        
        for model_name in model_names:
            try:
                self.model = genai.GenerativeModel(model_name)
                self.logger.info(f"Using model: {model_name}")
                break
            except Exception as e:
                self.logger.warning(f"Model {model_name} not available: {e}")
                continue
        
        if self.model is None:
            raise RuntimeError(
                "No available Gemini models found. Please check your API key and model availability."
            )
    
    def parse_command(self, user_input: str) -> Dict[str, Any]:
        """
        Convert natural language user input into structured JSON command.
        
        Args:
            user_input: Natural language request from user
            
        Returns:
            Dictionary containing action, campaign_name, and parameters
        """
        prompt = f"""You are an AI assistant that converts user requests into structured JSON commands for a marketing campaign agent.

The user said: "{user_input}"

Convert this into a JSON command following this EXACT schema:
{{
  "action": "CREATE_CAMPAIGN" | "LIST_CAMPAIGNS" | "GET_CAMPAIGN" | "EXPORT_CAMPAIGN" | "DELETE_CAMPAIGN" | "HELP",
  "campaign_name": string or null,
  "parameters": object or {{}}
}}

Rules:
- action must be one of: CREATE_CAMPAIGN, LIST_CAMPAIGNS, GET_CAMPAIGN, EXPORT_CAMPAIGN, DELETE_CAMPAIGN, HELP
- For CREATE_CAMPAIGN: include campaign_name and any relevant parameters (product_name, target_audience, etc.)
- For GET_CAMPAIGN, EXPORT_CAMPAIGN, DELETE_CAMPAIGN: include campaign_name
- For LIST_CAMPAIGNS, HELP: campaign_name should be null
- Return ONLY valid JSON, no additional text

Return the JSON command:"""
        
        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Extract JSON from response (in case LLM adds extra text)
            # Try to find JSON object in the response
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx == -1 or end_idx == 0:
                raise ValueError("No JSON object found in LLM response")
            
            json_str = response_text[start_idx:end_idx]
            command = json.loads(json_str)
            
            self.logger.info(f"Parsed command: {command}")
            return command
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON from LLM response: {e}")
            raise ValueError(f"Invalid JSON response from LLM: {e}") from e
        except Exception as e:
            self.logger.error(f"Error calling LLM: {e}")
            raise RuntimeError(f"Failed to parse command: {e}") from e
    
    def generate_marketing_content(
        self, 
        content_type: str, 
        product_name: str,
        target_audience: Optional[str] = None,
        additional_context: Optional[str] = None
    ) -> str:
        """
        Generate marketing content using LLM.
        
        Args:
            content_type: Type of content (tagline, description, caption, persona, hashtags)
            product_name: Name of the product/service
            target_audience: Target audience description
            additional_context: Any additional context for generation
            
        Returns:
            Generated marketing content string
        """
        prompt = f"""Generate marketing {content_type} for the following product:

Product: {product_name}
Target Audience: {target_audience or "General audience"}
Additional Context: {additional_context or "None"}

Generate a compelling {content_type} that is:
- Engaging and persuasive
- Appropriate for the target audience
- Professional and brand-appropriate
- Concise and impactful

Return only the {content_type} text, no additional explanation:"""
        
        try:
            response = self.model.generate_content(prompt)
            content = response.text.strip()
            self.logger.info(f"Generated {content_type} for {product_name}")
            return content
            
        except Exception as e:
            self.logger.error(f"Error generating {content_type}: {e}")
            raise RuntimeError(f"Failed to generate {content_type}: {e}") from e
    
    def generate_campaign_content(
        self,
        product_name: str,
        target_audience: Optional[str] = None,
        campaign_type: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Generate comprehensive marketing campaign content.
        
        Args:
            product_name: Name of the product/service
            target_audience: Target audience description
            campaign_type: Type of campaign (social media, email, etc.)
            
        Returns:
            Dictionary with various marketing content types
        """
        content = {}
        
        try:
            # Generate multiple content types
            content['tagline'] = self.generate_marketing_content(
                'tagline', product_name, target_audience
            )
            content['product_description'] = self.generate_marketing_content(
                'product description', product_name, target_audience
            )
            content['social_caption'] = self.generate_marketing_content(
                'social media caption', product_name, target_audience
            )
            content['target_persona'] = self.generate_marketing_content(
                'target persona description', product_name, target_audience
            )
            content['hashtags'] = self.generate_marketing_content(
                'relevant hashtags (comma-separated)', product_name, target_audience
            )
            
            return content
            
        except Exception as e:
            self.logger.error(f"Error generating campaign content: {e}")
            raise RuntimeError(f"Failed to generate campaign content: {e}") from e

