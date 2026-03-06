#!/usr/bin/env python3
"""
Jira Story Fetcher
Fetches user story details from Jira REST API

Usage:
    python fetch-jira-story.py PROJ-123
    python fetch-jira-story.py PROJ-123 C:/path/to/config.json
"""

import sys
import os
import json
import base64
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urljoin

try:
    import requests
except ImportError:
    print("Error: requests library is required.")
    print("Install it with: pip install requests")
    sys.exit(1)


class JiraFetcher:
    """Fetches and parses Jira issue data.

    Supports both Jira Cloud and Data Center versions.
    """

    CACHE_DIR = Path.home() / ".claude" / "skills" / "jira-story" / "cache"
    CACHE_TTL = timedelta(minutes=5)

    def __init__(self, config_path=None):
        """Initialize with config from settings.json."""
        self.config_path = Path(config_path or Path.home() / ".claude" / "settings.json")
        self.config = self._load_config()
        self.cache_dir = self.CACHE_DIR
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        # Determine API version (default to api/2 for Data Center)
        self.api_version = self.config.get('apiVersion', '2')

    def _load_config(self):
        """Load Jira configuration from settings.json."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)

        jira_config = config.get('jira', {})

        # Check for required fields based on deployment type
        if jira_config.get('deploymentType') == 'cloud':
            required_fields = ['baseUrl', 'email', 'apiToken']
        else:
            # Data Center / Server
            required_fields = ['baseUrl', 'username', 'password']

        for field in required_fields:
            if not jira_config.get(field):
                raise ValueError(f"jira.{field} not configured in {self.config_path}")

        return jira_config

    def _get_auth_header(self):
        """Generate Basic Auth header.

        For Cloud: uses email + apiToken
        For Data Center: uses username + password
        """
        if self.config.get('deploymentType') == 'cloud':
            credentials = f"{self.config['email']}:{self.config['apiToken']}"
        else:
            # Data Center / Server
            credentials = f"{self.config['username']}:{self.config['password']}"
        encoded = base64.b64encode(credentials.encode()).decode()
        return f"Basic {encoded}"

    def _get_cache_path(self, issue_key):
        """Get cache file path for an issue."""
        return self.cache_dir / f"{issue_key}.json"

    def _is_cache_valid(self, cache_path):
        """Check if cache is still valid."""
        if not cache_path.exists():
            return False

        cache_time = datetime.fromtimestamp(cache_path.stat().st_mtime)
        return datetime.now() - cache_time < self.CACHE_TTL

    def fetch_issue(self, issue_key):
        """Fetch issue from Jira API."""
        # Check cache
        cache_path = self._get_cache_path(issue_key)
        if self._is_cache_valid(cache_path):
            print(f"Using cached result (age: {datetime.now().timestamp() - cache_path.stat().st_mtime:.0f}s)", file=sys.stderr)
            with open(cache_path, 'r', encoding='utf-8') as f:
                return json.load(f)

        # Fetch from Jira
        base_url = self.config['baseUrl'].rstrip('/')
        # Use configured API version (default: 2 for Data Center, 3 for Cloud)
        api_version = self.config.get('apiVersion', '3' if self.config.get('deploymentType') == 'cloud' else '2')
        issue_url = urljoin(base_url, f"/rest/api/{api_version}/issue/{issue_key}")

        headers = {
            "Authorization": self._get_auth_header(),
            "Accept": "application/json"
        }

        response = requests.get(issue_url, headers=headers, timeout=30)

        if response.status_code == 404:
            raise ValueError(f"Issue not found: {issue_key}. Check the issue key and base URL.")
        elif response.status_code == 401:
            raise ValueError("Unauthorized. Check your email and API token.")
        elif response.status_code == 403:
            raise ValueError("Forbidden. Your API token may not have permission to access this issue.")
        elif response.status_code != 200:
            raise ValueError(f"Failed to fetch issue. HTTP {response.status_code}: {response.text}")

        data = response.json()
        result = self._parse_issue(data, issue_key)

        # Cache the result
        with open(cache_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        return result

    def _parse_issue(self, data, issue_key):
        """Parse Jira API response into structured format."""
        fields = data.get('fields', {})

        # Handle description (can be dict in Cloud API v3, plain text in Data Center API v2)
        description = fields.get('description')
        if isinstance(description, dict):
            description = self._extract_text_from_adf(description)
        elif isinstance(description, str):
            # Data Center returns plain text or wiki markup
            description = description
        elif not description:
            description = "No description"

        # Try to get story points (common field names - may vary by instance)
        story_points = (
            fields.get('customfield_10006') or
            fields.get('customfield_10002') or
            fields.get('customfield_10004') or
            fields.get('customfield_10106') or  # Another common field
            "N/A"
        )

        # Extract acceptance criteria from description
        acceptance_criteria = self._extract_acceptance_criteria(str(description))

        return {
            "issueKey": issue_key,
            "summary": fields.get('summary', 'No summary'),
            "description": description,
            "issueType": fields.get('issuetype', {}).get('name', 'Unknown'),
            "priority": fields.get('priority', {}).get('name', 'Unknown'),
            "status": fields.get('status', {}).get('name', 'Unknown'),
            "assignee": fields.get('assignee', {}).get('displayName', 'Unassigned'),
            "reporter": fields.get('reporter', {}).get('displayName', 'Unknown'),
            "created": fields.get('created', 'Unknown'),
            "updated": fields.get('updated', 'Unknown'),
            "storyPoints": story_points,
            "acceptanceCriteria": acceptance_criteria,
            "attachmentCount": len(fields.get('attachment', [])),
            "url": f"{self.config['baseUrl'].rstrip('/')}/browse/{issue_key}"
        }

    def _extract_text_from_adf(self, adf):
        """Extract text from Atlassian Document Format."""
        if not adf:
            return "No description"

        content = adf.get('content', [])
        texts = []

        def extract_paragraph(node):
            if node.get('type') == 'text':
                return node.get('text', '')
            elif node.get('type') == 'hardBreak':
                return '\n'
            elif 'content' in node:
                return ''.join(extract_paragraph(child) for child in node['content'])
            return ''

        for paragraph in content:
            texts.append(extract_paragraph(paragraph))

        return '\n\n'.join(filter(None, texts))

    def _extract_acceptance_criteria(self, description):
        """Extract acceptance criteria from description."""
        if "Acceptance Criteria" in description:
            parts = description.split("Acceptance Criteria")
            if len(parts) > 1:
                return parts[1].strip()
        return "Not specified"


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python fetch-jira-story.py <ISSUE_KEY> [CONFIG_PATH]")
        print("")
        print("Example:")
        print("  python fetch-jira-story.py PROJ-123")
        print("  python fetch-jira-story.py PROJ-123 C:/path/to/config.json")
        sys.exit(1)

    issue_key = sys.argv[1]
    config_path = sys.argv[2] if len(sys.argv) > 2 else None

    # Validate issue key format
    import re
    if not re.match(r'^[A-Z]+-\d+$', issue_key):
        print(f"Error: Invalid issue key format: {issue_key}")
        print("Expected format: PROJECT-123 (e.g., PROJ-123)")
        sys.exit(1)

    try:
        fetcher = JiraFetcher(config_path)
        print(f"Fetching Jira issue: {issue_key}", file=sys.stderr)

        result = fetcher.fetch_issue(issue_key)

        # Print human-readable summary to stderr
        print(f"\nSuccessfully fetched issue: {result['summary']}", file=sys.stderr)
        print("=== Issue Summary ===", file=sys.stderr)
        print(f"Key: {result['issueKey']}", file=sys.stderr)
        print(f"Type: {result['issueType']}", file=sys.stderr)
        print(f"Status: {result['status']} | Priority: {result['priority']}", file=sys.stderr)
        print(f"Assignee: {result['assignee']}", file=sys.stderr)
        print(f"Story Points: {result['storyPoints']}", file=sys.stderr)
        if result['attachmentCount'] > 0:
            print(f"Attachments: {result['attachmentCount']}", file=sys.stderr)

        # Output JSON to stdout
        print(json.dumps(result, indent=2, ensure_ascii=False))

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
