"""
Main Agent class that orchestrates LLM, validation, and execution.
"""

import json
import logging
import os
from typing import Dict, Any, Optional
from datetime import datetime
from llm_client import LLMClient
from campaign_store import CampaignStore
from action_executor import ActionExecutor

# Global agent instance (singleton pattern for Streamlit)
_agent_instance: Optional['Agent'] = None


def get_agent(api_key: str = None) -> 'Agent':
    """
    Get or create the global agent instance.
    Useful for Streamlit apps where we want to reuse the same agent instance.
    
    Args:
        api_key: Google Gemini API key (optional if set in environment)
        
    Returns:
        Agent instance
    """
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = Agent(api_key=api_key)
    return _agent_instance


def run_agent_turn(user_input: str, api_key: str = None, skip_delete_execution: bool = False) -> Dict[str, Any]:
    """
    Run a single agent turn - parse command, validate, and execute.
    Designed for UI integration (e.g., Streamlit).
    
    Args:
        user_input: Natural language request from user
        api_key: Google Gemini API key (optional if set in environment)
        skip_delete_execution: If True, skip execution for DELETE_CAMPAIGN commands
                             (useful for UI confirmation flows)
        
    Returns:
        Dictionary with:
        - user_input: str - The original input
        - parsed_command: dict | None - The parsed JSON command, or None if parsing failed
        - execution_output: str - Formatted output message
        - status: "ok" | "error" - Overall status
        - errors: list[str] - List of error messages (empty if no errors)
        - log_tail: list[str] - Last N lines from agent.log (as JSON strings)
    """
    agent = get_agent(api_key=api_key)
    errors = []
    parsed_command = None
    execution_output = ""
    status = "ok"
    
    try:
        # Step 1: Parse command
        try:
            agent.logger.info(f"Processing request: {user_input}")
            agent._log_action('user_request', {'input': user_input})
            
            parsed_command = agent.llm_client.parse_command(user_input)
            agent._log_action('command_parsed', {'command': parsed_command})
        except Exception as e:
            error_msg = f"Failed to parse command: {str(e)}"
            errors.append(error_msg)
            agent.logger.error(error_msg)
            agent._log_action('error', {'type': 'parsing', 'message': str(e)})
            status = "error"
            execution_output = error_msg
            parsed_command = None
        
        # Step 2: Validate and execute (if parsing succeeded)
        if parsed_command is not None:
            try:
                # Validate
                is_valid, error_message = agent.executor.validate_command(parsed_command)
                
                if not is_valid:
                    error_msg = f"Invalid command: {error_message}"
                    errors.append(error_msg)
                    agent.logger.warning(error_msg)
                    agent._log_action('command_validation_failed', {
                        'command': parsed_command,
                        'error': error_message
                    })
                    status = "error"
                    execution_output = error_msg
                else:
                    # Check if this is a delete command and we should skip execution
                    action = parsed_command.get('action')
                    if skip_delete_execution and action == 'DELETE_CAMPAIGN':
                        # Skip execution, just return parsed command
                        agent._log_action('command_validated', {'command': parsed_command})
                        execution_output = "⚠️ Delete command parsed. Please confirm before execution."
                        status = "ok"
                    else:
                        # Execute
                        agent._log_action('command_validated', {'command': parsed_command})
                        result = agent.executor.execute(parsed_command)
                        agent._log_action('action_executed', {
                            'action': parsed_command.get('action'),
                            'success': result.get('success'),
                            'result': result
                        })
                        
                        # Format execution output
                        if result.get('success'):
                            execution_output = result.get('message', 'Success')
                            # Add data details if available
                            if 'data' in result:
                                data = result['data']
                                if isinstance(data, list) and len(data) > 0:
                                    execution_output += f"\n\nFound {len(data)} item(s)."
                                elif isinstance(data, dict):
                                    if 'id' in data:
                                        execution_output += f"\n\nCampaign ID: {data['id']}"
                                    if 'filename' in data:
                                        execution_output += f"\n\nExported to: {data['filename']}"
                        else:
                            status = "error"
                            error_msg = result.get('message', 'Execution failed')
                            errors.append(error_msg)
                            execution_output = error_msg
                        
            except Exception as e:
                error_msg = f"Execution error: {str(e)}"
                errors.append(error_msg)
                agent.logger.error(error_msg)
                agent._log_action('error', {'type': 'execution', 'message': str(e)})
                status = "error"
                execution_output = error_msg
        
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        errors.append(error_msg)
        agent.logger.error(error_msg)
        status = "error"
        execution_output = error_msg
    
    # Read recent log lines
    log_tail = []
    try:
        log_path = 'agent.log'
        if os.path.exists(log_path):
            with open(log_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                # Get last 20 lines
                log_tail = [line.strip() for line in lines[-20:] if line.strip()]
    except Exception as e:
        agent.logger.warning(f"Failed to read log file: {e}")
    
    return {
        'user_input': user_input,
        'parsed_command': parsed_command,
        'execution_output': execution_output,
        'status': status,
        'errors': errors,
        'log_tail': log_tail
    }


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
