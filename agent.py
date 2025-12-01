"""
Main Agent class that orchestrates LLM, validation, and execution.
"""

import json
import logging
from typing import Dict, Any
from datetime import datetime
from llm_client import LLMClient
from campaign_store import CampaignStore
from action_executor import ActionExecutor


class Agent:
    """Main agent that processes user requests and executes commands."""
    
    def __init__(self, api_key: str = None):
        """
        Initialize the agent with all required components.
        
        Args:
            api_key: Google Gemini API key (optional if set in environment)
        """
        # Set up logging
        self._setup_logging()
        
        # Initialize components
        self.llm_client = LLMClient(api_key=api_key)
        self.campaign_store = CampaignStore()
        self.executor = ActionExecutor(self.campaign_store, self.llm_client)
        
        self.logger = logging.getLogger(__name__)
        self.logger.info("Agent initialized")
    
    def _setup_logging(self):
        """Configure logging to both console and file."""
        # Create logger
        logger = logging.getLogger()
        logger.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_format = logging.Formatter('%(levelname)s - %(message)s')
        console_handler.setFormatter(console_format)
        
        # File handler (JSON lines format)
        file_handler = logging.FileHandler('agent.log', encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        # File handler will write JSON manually, so use simple format
        file_format = logging.Formatter('%(message)s')
        file_handler.setFormatter(file_format)
        
        logger.addHandler(console_handler)
        logger.addHandler(file_handler)
    
    def _log_action(self, action_type: str, details: Dict[str, Any]):
        """
        Log an action to agent.log in JSON lines format.
        
        Args:
            action_type: Type of action (command_parsed, command_validated, action_executed, etc.)
            details: Additional details to log
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'action_type': action_type,
            **details
        }
        
        # Write JSON line to file
        try:
            with open('agent.log', 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
        except IOError as e:
            self.logger.warning(f"Failed to write to log file: {e}")
    
    def process_command(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a pre-parsed command (validate and execute).
        
        Args:
            command: Pre-parsed command dictionary
            
        Returns:
            Result dictionary with success status and message/data
        """
        try:
            # Validate command
            is_valid, error_message = self.executor.validate_command(command)
            
            if not is_valid:
                self.logger.warning(f"Command validation failed: {error_message}")
                self._log_action('command_validation_failed', {
                    'command': command,
                    'error': error_message
                })
                return {
                    'success': False,
                    'message': f"Invalid command: {error_message}"
                }
            
            self._log_action('command_validated', {'command': command})
            
            # Execute command
            result = self.executor.execute(command)
            self._log_action('action_executed', {
                'action': command.get('action'),
                'success': result.get('success'),
                'result': result
            })
            
            return result
            
        except ValueError as e:
            self.logger.error(f"Validation error: {e}")
            self._log_action('error', {'type': 'validation', 'message': str(e)})
            return {
                'success': False,
                'message': f"Validation error: {str(e)}"
            }
        except RuntimeError as e:
            self.logger.error(f"Runtime error: {e}")
            self._log_action('error', {'type': 'runtime', 'message': str(e)})
            return {
                'success': False,
                'message': f"Error: {str(e)}"
            }
        except Exception as e:
            self.logger.error(f"Unexpected error: {e}")
            self._log_action('error', {'type': 'unexpected', 'message': str(e)})
            return {
                'success': False,
                'message': f"Unexpected error: {str(e)}"
            }
    
    def process_request(self, user_input: str) -> Dict[str, Any]:
        """
        Process a user request end-to-end (parse, validate, execute).
        
        Args:
            user_input: Natural language request from user
            
        Returns:
            Result dictionary with success status and message/data
        """
        try:
            # Step 1: Parse command from natural language
            self.logger.info(f"Processing request: {user_input}")
            self._log_action('user_request', {'input': user_input})
            
            command = self.llm_client.parse_command(user_input)
            self._log_action('command_parsed', {'command': command})
            
            # Step 2 & 3: Validate and execute
            return self.process_command(command)
            
        except ValueError as e:
            self.logger.error(f"Validation error: {e}")
            self._log_action('error', {'type': 'validation', 'message': str(e)})
            return {
                'success': False,
                'message': f"Validation error: {str(e)}"
            }
        except RuntimeError as e:
            self.logger.error(f"Runtime error: {e}")
            self._log_action('error', {'type': 'runtime', 'message': str(e)})
            return {
                'success': False,
                'message': f"Error: {str(e)}"
            }
        except Exception as e:
            self.logger.error(f"Unexpected error: {e}")
            self._log_action('error', {'type': 'unexpected', 'message': str(e)})
            return {
                'success': False,
                'message': f"Unexpected error: {str(e)}"
            }

