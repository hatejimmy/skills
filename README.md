# Jira User Story Skill

A custom skill for Claude Code to fetch Jira user stories and tickets, enabling AI-assisted code implementation based on Jira requirements.

## Features

- Fetch Jira issues by issue key (e.g., PROJ-123)
- Extract user story details, acceptance criteria, and requirements
- Parse story points, priority, and assignee information
- Built-in caching to reduce API calls
- Support for both bash and Python scripts
- **Support for both Jira Cloud and Data Center / Server**

## Installation

1. **Install dependencies**:

   For Python (recommended on Windows):
   ```bash
   pip install requests
   ```

   For Bash (Linux/macOS):
   ```bash
   # Install jq for JSON parsing
   # Ubuntu/Debian:
   sudo apt install jq

   # macOS:
   brew install jq

   # Windows:
   choco install jq
   ```

2. **Configure Jira credentials**:

   Edit `~/.claude/settings.json` and add Jira configuration.

   **For Jira Cloud:**
   ```json
   {
     "jira": {
       "deploymentType": "cloud",
       "baseUrl": "https://your-domain.atlassian.net",
       "email": "your-email@company.com",
       "apiToken": "your-api-token-here",
       "apiVersion": "3"
     }
   }
   ```

   **For Jira Data Center / Server:**
   ```json
   {
     "jira": {
       "deploymentType": "dataCenter",
       "baseUrl": "https://jira.your-company.com",
       "username": "your-username",
       "password": "your-password-or-pat",
       "apiVersion": "2"
     }
   }
   ```

3. **Get Authentication**:

   **Jira Cloud:**
   - Go to https://id.atlassian.com/manage-profile/security/api-tokens
   - Click "Create API token"
   - Give it a name (e.g., "Claude Code")
   - Copy and paste the token into your settings.json

   **Jira Data Center / Server:**
   - Use your regular login password
   - Or create a Personal Access Token (PAT) if your organization has enabled them
   - Some installations may require API tokens similar to Cloud

## Usage

### Using the Skill Directly

Simply mention a Jira issue in conversation:

```
Read Jira story PROJ-123 and implement it
Fetch requirements from Jira ticket DEV-456
```

### Running Scripts Manually

**Python (Windows/Linux/macOS):**
```bash
python ~/.claude/skills/jira-story/scripts/fetch-jira-story.py PROJ-123
```

**Bash (Linux/macOS):**
```bash
~/.claude/skills/jira-story/scripts/fetch-jira-story.sh PROJ-123
```

### Output Format

The scripts output JSON with the following fields:

```json
{
  "issueKey": "PROJ-123",
  "summary": "User login feature",
  "description": "As a user, I want to...",
  "issueType": "Story",
  "priority": "High",
  "status": "In Progress",
  "assignee": "John Doe",
  "reporter": "Jane Smith",
  "created": "2024-01-15T10:30:00.000Z",
  "updated": "2024-01-16T14:20:00.000Z",
  "storyPoints": 5,
  "acceptanceCriteria": "Given... When... Then...",
  "attachmentCount": 2,
  "url": "https://your-domain.atlassian.net/browse/PROJ-123"
}
```

## Example Workflow

1. **Fetch the story**:
   ```
   "Read Jira story PROJ-123"
   ```

2. **Claude analyzes the requirements**:
   - Parses description and acceptance criteria
   - Identifies technical requirements
   - Reviews any attachments or linked documents

3. **Implement the code**:
   Claude will generate code based on the story requirements

## Troubleshooting

### "jq is required" error

Install jq JSON processor:
- **Windows**: `choco install jq`
- **macOS**: `brew install jq`
- **Linux**: `sudo apt install jq`

### 401 Unauthorized error

- Verify your email is correct in settings.json
- Generate a new API token from Atlassian
- Ensure the API token doesn't have extra spaces

### 404 Not Found error

- Check that the issue key is correct (e.g., PROJ-123)
- Verify the baseUrl is correct for your Jira instance
- Ensure you have access to the project

### "requests library is required" error (Python script)

```bash
pip install requests
```

## Cache

Results are cached for 5 minutes to reduce API calls. Cache files are stored in:
```
~/.claude/skills/jira-story/cache/
```

Clear cache:
```bash
rm -rf ~/.claude/skills/jira-story/cache/*
```

## Security Notes

- API tokens are stored in plain text in settings.json
- Ensure your settings.json has appropriate permissions (chmod 600 on Unix)
- Never commit settings.json to version control
- Use dedicated API tokens that can be revoked if needed
- Consider using environment variables for additional security

## License

This skill is provided as-is for use with Claude Code.
