"""
Main entry point for the AI Marketing Campaign Agent.
Provides terminal-based user interface.
"""

import os
import sys
from agent import Agent


def print_result(result: dict):
    """Pretty print execution results."""
    if result.get('success'):
        print(f"\n✓ {result.get('message', 'Success')}")
        
        # Print data if available
        if 'data' in result:
            data = result['data']
            
            if isinstance(data, list):
                if len(data) == 0:
                    print("  No campaigns found.")
                else:
                    print(f"\n  Found {len(data)} campaign(s):")
                    for item in data:
                        if isinstance(item, dict):
                            if 'name' in item:
                                print(f"    - {item['name']} (ID: {item.get('id', 'N/A')}, Created: {item.get('created_at', 'N/A')})")
                            else:
                                print(f"    - {item}")
                        else:
                            print(f"    - {item}")
            
            elif isinstance(data, dict):
                # For GET_CAMPAIGN, show content
                if 'content' in data:
                    print(f"\n  Campaign: {data.get('name', 'Unknown')}")
                    print(f"  ID: {data.get('id', 'N/A')}")
                    print(f"  Created: {data.get('created_at', 'N/A')}")
                    print(f"\n  Content:")
                    content = data['content']
                    for key, value in content.items():
                        if key != 'metadata' and value:
                            print(f"    {key.replace('_', ' ').title()}:")
                            # Print with indentation
                            for line in str(value).split('\n'):
                                print(f"      {line}")
                
                # For EXPORT_CAMPAIGN, show filename
                elif 'filename' in data:
                    print(f"  File: {data['filename']}")
                
                # For other cases, print key-value pairs
                else:
                    for key, value in data.items():
                        print(f"    {key}: {value}")
            
            else:
                print(f"  {data}")
    else:
        print(f"\n✗ {result.get('message', 'Failed')}")


def get_confirmation(prompt: str) -> bool:
    """Get user confirmation for destructive operations."""
    while True:
        response = input(f"{prompt} (yes/no): ").strip().lower()
        if response in ['yes', 'y']:
            return True
        elif response in ['no', 'n']:
            return False
        else:
            print("Please enter 'yes' or 'no'")


def main():
    """Main application loop."""
    print("=" * 60)
    print("AI Marketing Campaign Agent")
    print("=" * 60)
    print("\nType 'help' for available commands, or 'quit' to exit.\n")
    
    # Get API key
    api_key = os.getenv('GOOGLE_API_KEY')
    if not api_key:
        print("Warning: GOOGLE_API_KEY environment variable not set.")
        api_key = input("Enter your Google Gemini API key (or press Enter to skip): ").strip()
        if not api_key:
            print("Error: API key is required. Set GOOGLE_API_KEY environment variable or enter it now.")
            sys.exit(1)
    
    # Initialize agent
    try:
        agent = Agent(api_key=api_key)
        print("Agent initialized successfully.\n")
    except Exception as e:
        print(f"Error initializing agent: {e}")
        sys.exit(1)
    
    # Main loop
    while True:
        try:
            # Get user input
            user_input = input("> ").strip()
            
            if not user_input:
                continue
            
            # Handle quit
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\nGoodbye!")
                break
            
            # Check if this is a DELETE action - need confirmation before execution
            try:
                # Log user request
                agent._log_action('user_request', {'input': user_input})
                
                # Parse command first
                command = agent.llm_client.parse_command(user_input)
                agent._log_action('command_parsed', {'command': command})
                
                # Validate command
                is_valid, error_message = agent.executor.validate_command(command)
                if not is_valid:
                    print(f"\n✗ Invalid command: {error_message}\n")
                    continue
                
                # Special handling for DELETE_CAMPAIGN - request confirmation first
                if command.get('action') == 'DELETE_CAMPAIGN':
                    campaign_name = command.get('campaign_name')
                    if campaign_name:
                        # Check if campaign exists
                        campaign = agent.campaign_store.get_campaign(campaign_name)
                        if campaign:
                            if not get_confirmation(f"\nAre you sure you want to delete campaign '{campaign_name}'?"):
                                print("Deletion cancelled.\n")
                                continue
                            # Execute deletion using process_command (already parsed and validated)
                            result = agent.process_command(command)
                        else:
                            result = {
                                'success': False,
                                'message': f"Campaign '{campaign_name}' not found"
                            }
                    else:
                        result = {
                            'success': False,
                            'message': "Campaign name is required for deletion"
                        }
                else:
                    # For non-delete actions, use process_command (already parsed and validated)
                    result = agent.process_command(command)
                    
            except Exception as e:
                # If parsing fails, try processing normally (will handle error and parse again)
                result = agent.process_request(user_input)
            
            # Print result
            print_result(result)
            print()  # Empty line for readability
            
        except KeyboardInterrupt:
            print("\n\nInterrupted. Type 'quit' to exit.")
        except EOFError:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\n✗ Unexpected error: {e}")
            print()


if __name__ == "__main__":
    main()

