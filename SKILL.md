---
name: jira-story
description: This skill should be used when users ask to "fetch Jira story", "read Jira ticket", "get Jira user story", "pull requirements from Jira", mentions "Jira issue key", or needs to work with Jira user stories/tickets.
---

# Jira User Story Reader

This skill fetches and processes Jira user stories and tickets using Jira REST API.

## Purpose

Extract user story details, requirements, acceptance criteria, and technical specifications from Jira tickets to guide code implementation.

## When to Use

Use this skill when users ask to:
- Fetch a Jira story or ticket
- Read requirements from Jira
- Get user story details
- Pull task specifications from Jira
- Reference a Jira issue key (e.g., PROJ-123)

## How to Use

### Configuration

First, ensure Jira credentials are configured in `~/.claude/settings.json`:

**For Jira Cloud:**
```json
{
  "jira": {
    "deploymentType": "cloud",
    "baseUrl": "https://your-domain.atlassian.net",
    "email": "your-email@company.com",
    "apiToken": "your-api-token",
    "apiVersion": "3"
  }
}
```

To get a Jira Cloud API token:
1. Go to https://id.atlassian.com/manage-profile/security/api-tokens
2. Create a new API token
3. Copy and paste it into the config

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

For Data Center, you can use:
- Your regular login password
- A Personal Access Token (PAT) if your organization has enabled them
- API token if configured (similar to Cloud)

### Fetching a Jira Story

Use the helper script to fetch user story details:

```bash
# Fetch by issue key
~/.claude/skills/jira-story/scripts/fetch-jira-story.sh PROJ-123

# Or with custom config location
~/.claude/skills/jira-story/scripts/fetch-jira-story.sh PROJ-123 /path/to/config.json
```

### Available Information

The script extracts:
- **Summary**: Issue title/description
- **Description**: Full issue description
- **Issue Type**: Story, Bug, Task, etc.
- **Priority**: Issue priority level
- **Status**: Current workflow status
- **Assignee**: Assigned person
- **Reporter**: Person who created the issue
- **Acceptance Criteria**: Custom field (if configured)
- **Story Points**: Estimate (if configured)
- **Attachments**: List of attached files
- **Comments**: Discussion thread

### Common Workflows

1. **Fetch requirements for implementation**:
   ```bash
   ~/.claude/skills/jira-story/scripts/fetch-jira-story.sh PROJ-123
   ```
   Then use the output to guide code development.

2. **Get context for debugging**:
   Fetch the original story to understand intended behavior.

3. **Review acceptance criteria**:
   Extract acceptance criteria to verify implementation completeness.

### Example Usage

When a user says "Read Jira story PROJ-123 and implement it":

1. Call the fetch script:
   ```bash
   ~/.claude/skills/jira-story/scripts/fetch-jira-story.sh PROJ-123
   ```

2. Parse the JSON output to extract requirements

3. Generate implementation code based on:
   - Story description
   - Acceptance criteria
   - Technical specifications
   - Attached design documents

## Jira API Reference

The script uses Jira REST API endpoints:

**Jira Cloud (API v3):**
- `GET /rest/api/3/issue/{issueKey}` - Fetch issue details
- Description returned in Atlassian Document Format (ADF)

**Jira Data Center (API v2):**
- `GET /rest/api/2/issue/{issueKey}` - Fetch issue details
- Description returned as plain text or wiki markup

The script automatically detects deployment type and uses the appropriate API version.

## Error Handling

Common errors:
- **401 Unauthorized**: Check email and API token
- **404 Not Found**: Verify issue key and base URL
- **403 Forbidden**: Check API token permissions

## Tips

- Store API tokens securely in settings.json
- The script caches results for 5 minutes to reduce API calls
- Use issue keys with proper format (PROJECT-123)
- For large descriptions, the script formats markdown for readability
