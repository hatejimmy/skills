#!/bin/bash

# Jira Story Fetcher
# Fetches user story details from Jira REST API
# Usage: fetch-jira-story.sh <ISSUE_KEY> [CONFIG_PATH]

set -e

ISSUE_KEY="${1:-}"
CONFIG_PATH="${2:-$HOME/.claude/settings.json}"
CACHE_DIR="$HOME/.claude/skills/jira-story/cache"
CACHE_TTL=300  # 5 minutes cache

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Show usage
usage() {
    echo "Usage: $0 <ISSUE_KEY> [CONFIG_PATH]"
    echo ""
    echo "Example:"
    echo "  $0 PROJ-123"
    echo "  $0 PROJ-123 /path/to/custom-config.json"
    exit 1
}

# Print error message
error() {
    echo -e "${RED}Error: $1${NC}" >&2
    exit 1
}

# Print warning
warn() {
    echo -e "${YELLOW}Warning: $1${NC}" >&2
}

# Print success
success() {
    echo -e "${GREEN}$1${NC}"
}

# Check if issue key is provided
if [ -z "$ISSUE_KEY" ]; then
    usage
fi

# Validate issue key format (PROJECT-123)
if ! echo "$ISSUE_KEY" | grep -qE '^[A-Z]+-[0-9]+$'; then
    error "Invalid issue key format. Expected format: PROJECT-123 (e.g., PROJ-123)"
fi

# Check if config file exists
if [ ! -f "$CONFIG_PATH" ]; then
    error "Config file not found: $CONFIG_PATH"
fi

# Parse config from settings.json
if command -v jq >/dev/null 2>&1; then
    BASE_URL=$(jq -r '.jira.baseUrl // empty' "$CONFIG_PATH" 2>/dev/null)
    DEPLOYMENT_TYPE=$(jq -r '.jira.deploymentType // "cloud"' "$CONFIG_PATH" 2>/dev/null)
    API_VERSION=$(jq -r '.jira.apiVersion // "3"' "$CONFIG_PATH" 2>/dev/null)

    # Cloud credentials
    EMAIL=$(jq -r '.jira.email // empty' "$CONFIG_PATH" 2>/dev/null)
    API_TOKEN=$(jq -r '.jira.apiToken // empty' "$CONFIG_PATH" 2>/dev/null)

    # Data Center credentials
    USERNAME=$(jq -r '.jira.username // empty' "$CONFIG_PATH" 2>/dev/null)
    PASSWORD=$(jq -r '.jira.password // empty' "$CONFIG_PATH" 2>/dev/null)
else
    error "jq is required. Install it with: apt install jq / brew install jq / choco install jq"
fi

# Validate config
if [ -z "$BASE_URL" ]; then
    error "jira.baseUrl not configured in $CONFIG_PATH"
fi

# Determine authentication based on deployment type
if [ "$DEPLOYMENT_TYPE" = "dataCenter" ] || [ -n "$USERNAME" ]; then
    # Data Center / Server
    if [ -z "$USERNAME" ]; then
        error "jira.username not configured in $CONFIG_PATH (required for Data Center)"
    fi
    if [ -z "$PASSWORD" ]; then
        error "jira.password not configured in $CONFIG_PATH (required for Data Center)"
    fi
    AUTH_USER="$USERNAME"
    AUTH_PASS="$PASSWORD"
    # Default to API v2 for Data Center
    API_VERSION="${API_VERSION:-2}"
else
    # Cloud (default)
    if [ -z "$EMAIL" ]; then
        error "jira.email not configured in $CONFIG_PATH (required for Cloud)"
    fi
    if [ -z "$API_TOKEN" ]; then
        error "jira.apiToken not configured in $CONFIG_PATH (required for Cloud)"
    fi
    AUTH_USER="$EMAIL"
    AUTH_PASS="$API_TOKEN"
    # Default to API v3 for Cloud
    API_VERSION="${API_VERSION:-3}"
fi

# Remove trailing slash from base URL
BASE_URL="${BASE_URL%/}"

# Create cache directory
mkdir -p "$CACHE_DIR"

# Check cache
CACHE_FILE="$CACHE_DIR/${ISSUE_KEY}.json"
if [ -f "$CACHE_FILE" ]; then
    CACHE_AGE=$(($(date +%s) - $(stat -c %Y "$CACHE_FILE" 2>/dev/null || stat -f %m "$CACHE_FILE" 2>/dev/null)))
    if [ $CACHE_AGE -lt $CACHE_TTL ]; then
        success "Using cached result (age: ${CACHE_AGE}s)"
        cat "$CACHE_FILE"
        exit 0
    fi
fi

# Fetch issue from Jira
success "Fetching Jira issue: $ISSUE_KEY (deployment: $DEPLOYMENT_TYPE, API v${API_VERSION})"

ISSUE_URL="${BASE_URL}/rest/api/${API_VERSION}/issue/${ISSUE_KEY}"

RESPONSE=$(curl -s -w "\n%{http_code}" "$ISSUE_URL" \
    -u "${AUTH_USER}:${AUTH_PASS}" \
    -H "Accept: application/json" \
    -L 2>&1)

HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | head -n-1)

if [ "$HTTP_CODE" = "404" ]; then
    error "Issue not found: $ISSUE_KEY. Check the issue key and base URL."
elif [ "$HTTP_CODE" = "401" ]; then
    error "Unauthorized. Check your email and API token."
elif [ "$HTTP_CODE" = "403" ]; then
    error "Forbidden. Your API token may not have permission to access this issue."
elif [ "$HTTP_CODE" != "200" ]; then
    error "Failed to fetch issue. HTTP $HTTP_CODE: $BODY"
fi

# Parse response using jq
if ! command -v jq >/dev/null 2>&1; then
    error "jq is required to parse the response"
fi

# Extract fields
SUMMARY=$(echo "$BODY" | jq -r '.fields.summary // "No summary"')
DESCRIPTION=$(echo "$BODY" | jq -r '.fields.description // "No description"')
ISSUE_TYPE=$(echo "$BODY" | jq -r '.fields.issuetype.name // "Unknown"')
PRIORITY=$(echo "$BODY" | jq -r '.fields.priority.name // "Unknown"')
STATUS=$(echo "$BODY" | jq -r '.fields.status.name // "Unknown"')
ASSIGNEE=$(echo "$BODY" | jq -r '.fields.assignee.displayName // "Unassigned"')
REPORTER=$(echo "$BODY" | jq -r '.fields.reporter.displayName // "Unknown"')
CREATED=$(echo "$BODY" | jq -r '.fields.created // "Unknown"')
UPDATED=$(echo "$BODY" | jq -r '.fields.updated // "Unknown"')

# Try to get story points (common field names)
STORY_POINTS=$(echo "$BODY" | jq -r '.fields.customfield_10006 // .fields.customfield_10002 // .fields."Story Points" // "N/A"' 2>/dev/null)

# Get acceptance criteria from description (if in structured format)
ACCEPTANCE_CRITERIA=$(echo "$DESCRIPTION" | grep -A 20 "Acceptance Criteria" 2>/dev/null || echo "Not specified")

# Get attachment count
ATTACHMENT_COUNT=$(echo "$BODY" | jq -r '.fields.attachment | length' 2>/dev/null || echo "0")

# Build output
OUTPUT=$(jq -n \
    --arg issueKey "$ISSUE_KEY" \
    --arg summary "$SUMMARY" \
    --arg description "$DESCRIPTION" \
    --arg issueType "$ISSUE_TYPE" \
    --arg priority "$PRIORITY" \
    --arg status "$STATUS" \
    --arg assignee "$ASSIGNEE" \
    --arg reporter "$REPORTER" \
    --arg created "$CREATED" \
    --arg updated "$UPDATED" \
    --arg storyPoints "$STORY_POINTS" \
    --arg acceptanceCriteria "$ACCEPTANCE_CRITERIA" \
    --arg attachmentCount "$ATTACHMENT_COUNT" \
    '{
        issueKey: $issueKey,
        summary: $summary,
        description: $description,
        issueType: $issueType,
        priority: $priority,
        status: $status,
        assignee: $assignee,
        reporter: $reporter,
        created: $created,
        updated: $updated,
        storyPoints: $storyPoints,
        acceptanceCriteria: $acceptanceCriteria,
        attachmentCount: $attachmentCount
    }')

# Cache the result
echo "$OUTPUT" > "$CACHE_FILE"

success "Successfully fetched issue: $SUMMARY"

# Output as JSON
echo "$OUTPUT"

# Print human-readable summary
echo "" >&2
echo "=== Issue Summary ===" >&2
echo "Key: $ISSUE_KEY" >&2
echo "Type: $ISSUE_TYPE" >&2
echo "Status: $STATUS | Priority: $PRIORITY" >&2
echo "Assignee: $ASSIGNEE" >&2
echo "Story Points: $STORY_POINTS" >&2
if [ "$ATTACHMENT_COUNT" -gt 0 ]; then
    echo "Attachments: $ATTACHMENT_COUNT" >&2
fi
