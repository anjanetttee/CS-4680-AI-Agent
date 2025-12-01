# AI Marketing Campaign Agent

An intelligent agent that helps you create, manage, and export marketing campaigns using AI-generated content.

## Features

- **Natural Language Interface**: Simply describe what you want in plain English
- **AI-Powered Content Generation**: Automatically generates taglines, descriptions, captions, personas, and hashtags
- **Campaign Management**: Create, list, retrieve, export, and delete marketing campaigns
- **Safe Command Validation**: All commands are validated before execution
- **Audit Logging**: Every action is logged to `agent.log` in JSON format
- **SQLite Storage**: Campaigns are persisted in a local database

## Setup

### Prerequisites

- Python 3.8 or higher
- Google Gemini API key (free tier available)

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set your Google Gemini API key:
```bash
# Windows PowerShell
$env:GOOGLE_API_KEY="your-api-key-here"

# Windows CMD
set GOOGLE_API_KEY=your-api-key-here

# Linux/Mac
export GOOGLE_API_KEY="your-api-key-here"
```

Or you can enter it when prompted when running the application.

### Getting a Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the key and set it as an environment variable

## Usage

Run the agent:
```bash
python main.py
```

### Example Commands

- **Create a campaign**: 
  - "Create a campaign for my new product called Summer Sale"
  - "Make a marketing campaign for TechCorp targeting young professionals"

- **List campaigns**: 
  - "Show me all campaigns"
  - "List campaigns"

- **Get campaign details**: 
  - "Get the Summer Sale campaign"
  - "Show me details about TechCorp campaign"

- **Export campaign**: 
  - "Export the Summer Sale campaign"
  - "Save TechCorp campaign to a file"

- **Delete campaign**: 
  - "Delete the Summer Sale campaign" (requires confirmation)

- **Get help**: 
  - "Help"
  - "What can you do?"

- **Exit**: 
  - "quit" or "exit"

## Project Structure

```
.
├── main.py              # Entry point with terminal UI
├── agent.py             # Main agent orchestrator
├── llm_client.py        # Gemini API integration
├── campaign_store.py    # SQLite database operations
├── action_executor.py   # Command validation and execution
├── requirements.txt     # Python dependencies
├── README.md           # This file
├── campaigns.db        # SQLite database (created automatically)
└── agent.log           # Action log file (created automatically)
```

## Architecture

The agent follows a modular architecture:

1. **LLMClient**: Handles communication with Gemini API for command parsing and content generation
2. **CampaignStore**: Manages SQLite database operations for campaign persistence
3. **ActionExecutor**: Validates commands and executes actions safely
4. **Agent**: Orchestrates the entire workflow and logging

## Safety Features

- **Command Whitelist**: Only predefined actions are allowed
- **Input Validation**: All commands are validated before execution
- **Confirmation Required**: Destructive operations (delete) require explicit confirmation
- **Error Handling**: Graceful error handling with helpful messages
- **Audit Logging**: All actions are logged with timestamps

## Database Schema

The `campaigns` table structure:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `name`: TEXT NOT NULL UNIQUE
- `content`: TEXT NOT NULL (JSON string)
- `created_at`: TEXT NOT NULL (ISO format timestamp)

## Logging

All actions are logged to `agent.log` in JSON Lines format. Each entry includes:
- `timestamp`: ISO format timestamp
- `action_type`: Type of action (user_request, command_parsed, action_executed, etc.)
- Additional context-specific fields

## Error Handling

The agent handles various error scenarios:
- Invalid JSON from LLM
- Database connection errors
- File I/O errors
- API failures
- Missing required fields
- Unknown actions

All errors are logged and displayed to the user with helpful messages.

## License

This project is provided as-is for educational purposes.

