"""
Action Executor for validating and executing commands.
Implements safety checks and action handlers.
"""

import json
import logging
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
from campaign_store import CampaignStore
from llm_client import LLMClient


class ActionExecutor:
    """Validates and executes commands safely."""
    
    # Whitelist of allowed actions
    ALLOWED_ACTIONS = {
        "CREATE_CAMPAIGN",
        "LIST_CAMPAIGNS",
        "GET_CAMPAIGN",
        "EXPORT_CAMPAIGN",
        "DELETE_CAMPAIGN",
        "HELP"
    }
    
    def __init__(self, campaign_store: CampaignStore, llm_client: LLMClient):
        """
        Initialize the action executor.
        
        Args:
            campaign_store: CampaignStore instance for database operations
            llm_client: LLMClient instance for content generation
        """
        self.store = campaign_store
        self.llm_client = llm_client
        self.logger = logging.getLogger(__name__)
    
    def validate_command(self, command: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Validate a command for safety and correctness.
        
        Args:
            command: Command dictionary to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check if action exists
        if 'action' not in command:
            return False, "Missing required field: action"
        
        action = command.get('action')
        
        # Check if action is in whitelist
        if action not in self.ALLOWED_ACTIONS:
            return False, f"Unknown action: {action}. Allowed actions: {', '.join(self.ALLOWED_ACTIONS)}"
        
        # Validate required fields based on action
        if action in ['GET_CAMPAIGN', 'EXPORT_CAMPAIGN', 'DELETE_CAMPAIGN']:
            if not command.get('campaign_name'):
                return False, f"Action {action} requires 'campaign_name' field"
        
        if action == 'CREATE_CAMPAIGN':
            if not command.get('campaign_name'):
                return False, "Action CREATE_CAMPAIGN requires 'campaign_name' field"
        
        # Ensure parameters is a dict
        if 'parameters' not in command:
            command['parameters'] = {}
        elif not isinstance(command['parameters'], dict):
            return False, "Field 'parameters' must be a dictionary"
        
        return True, None
    
    def execute(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a validated command.
        
        Args:
            command: Validated command dictionary
            
        Returns:
            Result dictionary with success status and data/message
        """
        action = command.get('action')
        
        try:
            if action == 'CREATE_CAMPAIGN':
                return self._execute_create_campaign(command)
            elif action == 'LIST_CAMPAIGNS':
                return self._execute_list_campaigns()
            elif action == 'GET_CAMPAIGN':
                return self._execute_get_campaign(command)
            elif action == 'EXPORT_CAMPAIGN':
                return self._execute_export_campaign(command)
            elif action == 'DELETE_CAMPAIGN':
                return self._execute_delete_campaign(command)
            elif action == 'HELP':
                return self._execute_help()
            else:
                return {
                    'success': False,
                    'message': f"Unhandled action: {action}"
                }
                
        except Exception as e:
            self.logger.error(f"Error executing {action}: {e}")
            return {
                'success': False,
                'message': f"Execution error: {str(e)}"
            }
    
    def _execute_create_campaign(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Execute CREATE_CAMPAIGN action."""
        campaign_name = command.get('campaign_name')
        parameters = command.get('parameters', {})
        
        # Extract parameters
        product_name = parameters.get('product_name', campaign_name)
        target_audience = parameters.get('target_audience')
        campaign_type = parameters.get('campaign_type')
        
        # Generate marketing content using LLM
        try:
            content = self.llm_client.generate_campaign_content(
                product_name=product_name,
                target_audience=target_audience,
                campaign_type=campaign_type
            )
            
            # Add metadata
            content['metadata'] = {
                'product_name': product_name,
                'target_audience': target_audience,
                'campaign_type': campaign_type,
                'generated_at': datetime.now().isoformat()
            }
            
            # Save to database
            campaign_id = self.store.create_campaign(campaign_name, content)
            
            return {
                'success': True,
                'message': f"Campaign '{campaign_name}' created successfully (ID: {campaign_id})",
                'data': {
                    'id': campaign_id,
                    'name': campaign_name,
                    'content': content
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f"Failed to create campaign: {str(e)}"
            }
    
    def _execute_list_campaigns(self) -> Dict[str, Any]:
        """Execute LIST_CAMPAIGNS action."""
        campaigns = self.store.list_campaigns()
        
        return {
            'success': True,
            'message': f"Found {len(campaigns)} campaign(s)",
            'data': campaigns
        }
    
    def _execute_get_campaign(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Execute GET_CAMPAIGN action."""
        campaign_name = command.get('campaign_name')
        campaign = self.store.get_campaign(campaign_name)
        
        if campaign:
            return {
                'success': True,
                'message': f"Retrieved campaign '{campaign_name}'",
                'data': campaign
            }
        else:
            return {
                'success': False,
                'message': f"Campaign '{campaign_name}' not found"
            }
    
    def _execute_export_campaign(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Execute EXPORT_CAMPAIGN action."""
        campaign_name = command.get('campaign_name')
        campaign = self.store.get_campaign(campaign_name)
        
        if not campaign:
            return {
                'success': False,
                'message': f"Campaign '{campaign_name}' not found"
            }
        
        # Generate Markdown content
        content = campaign['content']
        markdown = f"""# {campaign_name}

**Created:** {campaign['created_at']}  
**Campaign ID:** {campaign['id']}

## Metadata
"""
        
        if 'metadata' in content:
            metadata = content['metadata']
            for key, value in metadata.items():
                if value:
                    markdown += f"- **{key.replace('_', ' ').title()}:** {value}\n"
        
        markdown += "\n## Marketing Content\n\n"
        
        # Add all content sections
        for key, value in content.items():
            if key != 'metadata' and value:
                markdown += f"### {key.replace('_', ' ').title()}\n\n{value}\n\n"
        
        # Write to file
        filename = f"{campaign_name.replace(' ', '_').replace('/', '_')}.md"
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(markdown)
            
            return {
                'success': True,
                'message': f"Campaign exported to '{filename}'",
                'data': {'filename': filename}
            }
            
        except IOError as e:
            return {
                'success': False,
                'message': f"Failed to export campaign: {str(e)}"
            }
    
    def _execute_delete_campaign(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Execute DELETE_CAMPAIGN action (requires confirmation)."""
        campaign_name = command.get('campaign_name')
        
        # Check if campaign exists
        campaign = self.store.get_campaign(campaign_name)
        if not campaign:
            return {
                'success': False,
                'message': f"Campaign '{campaign_name}' not found"
            }
        
        # Note: Actual deletion should be confirmed by the UI layer
        # This method just performs the deletion
        deleted = self.store.delete_campaign(campaign_name)
        
        if deleted:
            return {
                'success': True,
                'message': f"Campaign '{campaign_name}' deleted successfully"
            }
        else:
            return {
                'success': False,
                'message': f"Failed to delete campaign '{campaign_name}'"
            }
    
    def _execute_help(self) -> Dict[str, Any]:
        """Execute HELP action."""
        help_text = """
Available Actions:
- CREATE_CAMPAIGN: Create a new marketing campaign with AI-generated content
  Example: "Create a campaign for my new product called Summer Sale"
  
- LIST_CAMPAIGNS: List all existing campaigns
  Example: "Show me all campaigns" or "List campaigns"
  
- GET_CAMPAIGN: Retrieve details of a specific campaign
  Example: "Get the Summer Sale campaign"
  
- EXPORT_CAMPAIGN: Export a campaign to a Markdown file
  Example: "Export the Summer Sale campaign"
  
- DELETE_CAMPAIGN: Delete a campaign (requires confirmation)
  Example: "Delete the Summer Sale campaign"
  
- HELP: Show this help message
  Example: "Help" or "What can you do?"
"""
        
        return {
            'success': True,
            'message': help_text,
            'data': {'help_text': help_text}
        }

