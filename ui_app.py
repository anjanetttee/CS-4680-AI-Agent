"""
Streamlit UI for AI Marketing Campaign Agent

This UI provides a clean, modern interface for interacting with the agent.
The backend exposes a `run_agent_turn` function that:
- Takes natural language input
- Returns parsed_command, execution_output, status, errors, and log_tail

Run with: streamlit run ui_app.py
"""

import streamlit as st
import json
from datetime import datetime
from typing import Dict, Any, Optional

# Import the backend function
# Adjust this import path if needed
from agent import run_agent_turn

# Page configuration
st.set_page_config(
    page_title="AI Marketing Campaign Agent",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
        .main-header {
            font-size: 2.5rem;
            font-weight: 700;
            color: #1f77b4;
            margin-bottom: 0.5rem;
        }
        .subtitle {
            font-size: 1.1rem;
            color: #666;
            margin-bottom: 2rem;
        }
        .result-card {
            padding: 1rem;
            border-radius: 0.5rem;
            border: 2px solid #e0e0e0;
            margin-bottom: 1rem;
            background-color: #fafafa;
        }
        .result-card-success {
            border-color: #4caf50;
            background-color: #f1f8f4;
        }
        .result-card-error {
            border-color: #f44336;
            background-color: #ffebee;
        }
        .status-badge {
            display: inline-block;
            padding: 0.25rem 0.75rem;
            border-radius: 1rem;
            font-size: 0.875rem;
            font-weight: 600;
        }
        .status-ok {
            background-color: #4caf50;
            color: white;
        }
        .status-error {
            background-color: #f44336;
            color: white;
        }
        .log-entry {
            font-family: 'Courier New', monospace;
            font-size: 0.85rem;
            padding: 0.5rem;
            background-color: #f5f5f5;
            border-left: 3px solid #1f77b4;
            margin-bottom: 0.25rem;
        }
        .warning-box {
            padding: 1rem;
            border-radius: 0.5rem;
            background-color: #fff3cd;
            border: 2px solid #ffc107;
            margin: 1rem 0;
        }
    </style>
""", unsafe_allow_html=True)


def render_header():
    """Render the header section."""
    st.markdown('<p class="main-header">AI Marketing Campaign Agent</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Create, manage, and export marketing campaigns with AI-powered content generation</p>', unsafe_allow_html=True)


def render_input_area():
    """Render the main input area with text area, tone selector, and buttons."""
    st.markdown("### Input")
    
    # Initialize session state for input
    if 'user_input' not in st.session_state:
        st.session_state.user_input = ""
    if 'tone' not in st.session_state:
        st.session_state.tone = "Neutral"
    
    # Text area for user input
    user_input = st.text_area(
        "What do you want the agent to do?",
        value=st.session_state.user_input,
        height=120,
        placeholder="Example: Create a marketing campaign for my coffee shop called Morning Brew targeting coffee lovers",
        key="input_text_area"
    )
    
    # Tone selector and Run button in columns
    col1, col2 = st.columns([1, 4])
    
    with col1:
        tone = st.selectbox(
            "Tone (optional)",
            ["Neutral", "Playful", "Professional", "Luxury", "Gen Z"],
            index=["Neutral", "Playful", "Professional", "Luxury", "Gen Z"].index(st.session_state.tone),
            key="tone_selector"
        )
    
    with col2:
        st.write("")  # Spacing
        run_button = st.button("🚀 Run Agent", type="primary", use_container_width=True)
    
    # Quick action buttons
    st.markdown("**Quick Actions:**")
    quick_col1, quick_col2, quick_col3, quick_col4 = st.columns(4)
    
    with quick_col1:
        if st.button(
            "📋 List Campaigns",
            use_container_width=True,
            help="Prefill the text box with \"List all campaigns\" then click Run Agent",
        ):
            st.session_state.user_input = "List all campaigns"
            st.rerun()
    
    with quick_col2:
        if st.button(
            "❓ Help",
            use_container_width=True,
            help="Prefill with \"Help\" so the agent explains available commands",
        ):
            st.session_state.user_input = "Help"
            st.rerun()
    
    with quick_col3:
        if st.button(
            "📊 Get Campaign",
            use_container_width=True,
            help="Prefill a template like \"Get the <campaign name> campaign\"",
        ):
            st.session_state.user_input = "Get campaign"
            st.rerun()
    
    with quick_col4:
        if st.button(
            "📤 Export Campaign",
            use_container_width=True,
            help="Prefill a template like \"Export the <campaign name> campaign\"",
        ):
            st.session_state.user_input = "Export campaign"
            st.rerun()
    
    return user_input, tone, run_button


def format_json_for_display(data: Any) -> str:
    """Format JSON data for pretty display."""
    if data is None:
        return "None"
    try:
        return json.dumps(data, indent=2, ensure_ascii=False)
    except Exception:
        return str(data)


def render_results(result: Dict[str, Any]):
    """Render the results area with parsed command, execution output, and status."""
    st.markdown("---")
    st.markdown("### Results")
    
    # Three-column layout
    col1, col2, col3 = st.columns([1, 1, 1])
    
    # Left panel: Parsed Command
    with col1:
        st.markdown("**📝 Parsed Command**")
        
        parsed_command = result.get('parsed_command')
        
        if parsed_command is None:
            st.warning("Could not interpret this request")
            st.info("The agent could not parse your input into a valid command. Try rephrasing your request.")
        else:
            # Pretty print JSON with syntax highlighting
            st.code(format_json_for_display(parsed_command), language='json')
            
            # Show action type badge
            action = parsed_command.get('action', 'UNKNOWN')
            st.markdown(f"**Action:** `{action}`")
    
    # Middle panel: Execution Output
    with col2:
        st.markdown("**💬 Execution Output**")
        
        execution_output = result.get('execution_output', '')
        status = result.get('status', 'error')
        
        # Determine card style based on status
        card_class = "result-card-success" if status == "ok" else "result-card-error"
        
        st.markdown(f'<div class="{card_class}">', unsafe_allow_html=True)
        
        if execution_output:
            # Format output with line breaks
            formatted_output = execution_output.replace('\n', '<br>')
            st.markdown(formatted_output, unsafe_allow_html=True)
        else:
            st.markdown("*No output*")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    # Right panel: Status & Metadata
    with col3:
        st.markdown("**ℹ️ Status & Metadata**")
        
        status = result.get('status', 'error')
        status_class = "status-ok" if status == "ok" else "status-error"
        status_text = "✓ OK" if status == "ok" else "✗ ERROR"
        
        st.markdown(f'<span class="status-badge {status_class}">{status_text}</span>', unsafe_allow_html=True)
        
        # Show errors if any
        errors = result.get('errors', [])
        if errors:
            st.markdown("**Errors:**")
            for error in errors:
                st.error(error)
        
        # Show timestamp
        if 'last_run_time' in result:
            st.markdown(f"**Last Run:** {result['last_run_time']}")
        else:
            st.markdown(f"**Last Run:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


def render_delete_confirmation(parsed_command: Dict[str, Any], result: Dict[str, Any]):
    """Render delete confirmation UI if action is DELETE_CAMPAIGN."""
    if parsed_command and parsed_command.get('action') == 'DELETE_CAMPAIGN':
        campaign_name = parsed_command.get('campaign_name', 'Unknown')
        
        st.markdown("---")
        st.markdown('<div class="warning-box">', unsafe_allow_html=True)
        st.markdown(f"### ⚠️ Delete Campaign Confirmation")
        st.markdown(f"**Campaign to delete:** `{campaign_name}`")
        st.markdown("This action cannot be undone.")
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Confirmation checkbox
        confirmed = st.checkbox("I understand this will delete the campaign.", key="delete_confirm_checkbox")
        
        # Confirm delete button
        if confirmed:
            if st.button("🗑️ Confirm Delete", type="primary", use_container_width=True, key="confirm_delete_button"):
                # Re-run with confirmation flag
                st.session_state.delete_confirmed = True
                st.session_state.pending_delete_command = parsed_command
                st.rerun()
        else:
            st.info("Please check the confirmation box to enable delete button.")


def render_logs(result: Dict[str, Any]):
    """Render the logs panel at the bottom."""
    with st.expander("📋 Recent Logs", expanded=False):
        log_tail = result.get('log_tail', [])
        
        if not log_tail:
            st.info("No log entries available.")
        else:
            # Display logs in a scrollable container
            log_container = st.container()
            with log_container:
                for log_line in log_tail:
                    try:
                        # Try to parse and format JSON log entries
                        log_data = json.loads(log_line)
                        timestamp = log_data.get('timestamp', 'N/A')
                        action_type = log_data.get('action_type', 'unknown')
                        
                        st.markdown(f'<div class="log-entry">', unsafe_allow_html=True)
                        st.markdown(f"**{timestamp}** | `{action_type}`")
                        # Show additional details if available
                        details = {k: v for k, v in log_data.items() if k not in ['timestamp', 'action_type']}
                        if details:
                            st.json(details)
                        st.markdown('</div>', unsafe_allow_html=True)
                    except json.JSONDecodeError:
                        # If not JSON, display as plain text
                        st.markdown(f'<div class="log-entry">{log_line}</div>', unsafe_allow_html=True)


def render_sidebar():
    """Render sidebar with history."""
    with st.sidebar:
        st.markdown("### 📚 History")
        
        # Initialize history in session state
        if 'history' not in st.session_state:
            st.session_state.history = []
        
        # Show history (last 10 entries)
        if st.session_state.history:
            for i, entry in enumerate(reversed(st.session_state.history[-10:])):
                with st.expander(f"{entry['timestamp']} - {entry['input'][:50]}..."):
                    status_icon = "✓" if entry['status'] == "ok" else "✗"
                    st.markdown(f"**Status:** {status_icon} {entry['status']}")
                    st.markdown(f"**Input:** {entry['input']}")
                    if entry['action']:
                        st.markdown(f"**Action:** `{entry['action']}`")
        else:
            st.info("No history yet. Run some commands to see them here.")
        
        # Clear history button
        if st.button("Clear History", use_container_width=True):
            st.session_state.history = []
            st.rerun()
        
        st.markdown("---")
        st.markdown("### ⚙️ Settings")
        
        # API key input (if needed)
        api_key = st.text_input(
            "API Key (optional)",
            type="password",
            help="Leave empty if set in environment variable",
            key="api_key_input"
        )
        
        if api_key:
            st.session_state.api_key = api_key
        elif 'api_key' in st.session_state:
            # Use environment variable or existing key
            pass


def main():
    """Main application function."""
    # Initialize session state
    if 'last_result' not in st.session_state:
        st.session_state.last_result = None
    if 'delete_confirmed' not in st.session_state:
        st.session_state.delete_confirmed = False
    if 'pending_delete_command' not in st.session_state:
        st.session_state.pending_delete_command = None
    
    # Render header
    render_header()
    
    # Render sidebar
    render_sidebar()
    
    # Render input area
    user_input, tone, run_button = render_input_area()
    
    # Handle delete confirmation - if confirmed, execute the delete
    if st.session_state.get('delete_confirmed') and st.session_state.get('pending_delete_command'):
        # Execute the delete command directly using the agent
        with st.spinner("Executing delete command..."):
            try:
                api_key = st.session_state.get('api_key') or None
                # Get the agent instance to execute the command directly
                from agent import get_agent
                agent = get_agent(api_key=api_key)
                
                # Execute the delete command
                result = agent.process_command(st.session_state.pending_delete_command)
                
                # Format result for display
                execution_result = {
                    'user_input': f"Delete campaign {st.session_state.pending_delete_command.get('campaign_name')}",
                    'parsed_command': st.session_state.pending_delete_command,
                    'execution_output': result.get('message', 'Delete executed'),
                    'status': 'ok' if result.get('success') else 'error',
                    'errors': [] if result.get('success') else [result.get('message', 'Delete failed')],
                    'log_tail': [],
                    'last_run_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
                
                # Read log tail
                import os
                try:
                    if os.path.exists('agent.log'):
                        with open('agent.log', 'r', encoding='utf-8') as f:
                            lines = f.readlines()
                            execution_result['log_tail'] = [line.strip() for line in lines[-20:] if line.strip()]
                except Exception:
                    pass
                
                st.session_state.last_result = execution_result
                
                # Add to history
                if 'history' not in st.session_state:
                    st.session_state.history = []
                st.session_state.history.append({
                    'timestamp': execution_result['last_run_time'],
                    'input': execution_result['user_input'],
                    'status': execution_result['status'],
                    'action': 'DELETE_CAMPAIGN'
                })
                
                # Clear delete confirmation state
                st.session_state.delete_confirmed = False
                st.session_state.pending_delete_command = None
                st.rerun()
                
            except Exception as e:
                st.error(f"Error executing delete: {str(e)}")
                st.session_state.delete_confirmed = False
                st.session_state.pending_delete_command = None
    
    # Process input when Run button is clicked
    if run_button and user_input.strip():
        with st.spinner("Processing your request..."):
            try:
                # Get API key from session state or environment
                api_key = st.session_state.get('api_key') or None
                
                # Run agent turn (skip execution for delete commands to show confirmation first)
                result = run_agent_turn(user_input, api_key=api_key, skip_delete_execution=True)
                
                # Add timestamp
                result['last_run_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                # Check if this is a delete command - if so, store for confirmation
                parsed_command = result.get('parsed_command')
                if parsed_command and parsed_command.get('action') == 'DELETE_CAMPAIGN':
                    # Store the parsed command for confirmation
                    st.session_state.pending_delete_command = parsed_command
                    st.session_state.delete_confirmed = False
                
                # Store result in session state
                st.session_state.last_result = result
                
                # Add to history (only if not a delete that needs confirmation)
                if not (parsed_command and parsed_command.get('action') == 'DELETE_CAMPAIGN'):
                    if 'history' not in st.session_state:
                        st.session_state.history = []
                    
                    st.session_state.history.append({
                        'timestamp': result['last_run_time'],
                        'input': user_input,
                        'status': result.get('status', 'error'),
                        'action': parsed_command.get('action') if parsed_command else None
                    })
                
            except Exception as e:
                # Handle exceptions gracefully
                st.error(f"Error running agent: {str(e)}")
                st.session_state.last_result = {
                    'user_input': user_input,
                    'parsed_command': None,
                    'execution_output': f"Error: {str(e)}",
                    'status': 'error',
                    'errors': [str(e)],
                    'log_tail': [],
                    'last_run_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
    
    # Render results if available
    if st.session_state.last_result:
        result = st.session_state.last_result
        
        # Check if this is a delete command that needs confirmation
        parsed_command = result.get('parsed_command')
        if parsed_command and parsed_command.get('action') == 'DELETE_CAMPAIGN':
            # Check if we already have a pending delete command
            if not st.session_state.get('pending_delete_command'):
                # Store the command for confirmation
                st.session_state.pending_delete_command = parsed_command
                st.session_state.delete_confirmed = False
            
            # Show delete confirmation UI
            render_delete_confirmation(parsed_command, result)
            
            # Don't show execution output until confirmed
            if not st.session_state.get('delete_confirmed', False):
                st.info("⚠️ Please confirm the deletion above before the command will be executed.")
            else:
                # If confirmed, show results
                render_results(result)
        else:
            # Render normal results
            render_results(result)
    
    # Render logs
    if st.session_state.last_result:
        render_logs(st.session_state.last_result)


if __name__ == "__main__":
    main()

