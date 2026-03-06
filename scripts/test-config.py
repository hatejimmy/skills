#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script to verify Jira configuration
Supports both Jira Cloud and Data Center

Usage:
    python test-config.py
"""

import sys
import json
from pathlib import Path

# Fix Windows encoding issue
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


def test_config():
    """Test Jira configuration."""
    config_path = Path.home() / ".claude" / "settings.json"

    print(f"Reading config from: {config_path}")
    print("-" * 50)

    if not config_path.exists():
        print("❌ Config file not found!")
        print(f"Expected location: {config_path}")
        return False

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON in config file: {e}")
        return False

    jira_config = config.get('jira', {})

    if not jira_config:
        print("❌ No 'jira' section found in config!")
        print("\nPlease add one of the following to your settings.json:")
        print("\nFor Jira Cloud:")
        cloud_example = {
            "jira": {
                "deploymentType": "cloud",
                "baseUrl": "https://your-domain.atlassian.net",
                "email": "your-email@company.com",
                "apiToken": "your-api-token-here",
                "apiVersion": "3"
            }
        }
        print(json.dumps(cloud_example, indent=2))
        print("\nFor Jira Data Center / Server:")
        dc_example = {
            "jira": {
                "deploymentType": "dataCenter",
                "baseUrl": "https://jira.your-company.com",
                "username": "your-username",
                "password": "your-password-or-pat",
                "apiVersion": "2"
            }
        }
        print(json.dumps(dc_example, indent=2))
        return False

    print("✅ Found 'jira' section")

    # Detect deployment type
    deployment_type = jira_config.get('deploymentType', 'cloud' if 'email' in jira_config else 'dataCenter')
    print(f"✅ Deployment Type: {deployment_type}")

    # Check baseUrl
    base_url = jira_config.get('baseUrl')
    if not base_url:
        print("❌ 'baseUrl' is not configured")
        return False
    if not base_url.startswith('https://') and not base_url.startswith('http://'):
        print(f"⚠️  'baseUrl' should start with https:// or http:// (got: {base_url})")
    else:
        print(f"✅ baseUrl: {base_url}")

    # Check authentication based on deployment type
    if deployment_type == 'cloud':
        email = jira_config.get('email')
        if not email:
            print("❌ 'email' is not configured (required for Cloud)")
            return False
        if '@' not in email:
            print(f"⚠️  'email' doesn't look like a valid email (got: {email})")
        else:
            print(f"✅ email: {email}")

        api_token = jira_config.get('apiToken')
        if not api_token:
            print("❌ 'apiToken' is not configured (required for Cloud)")
            return False
        if len(api_token) < 10:
            print(f"⚠️  'apiToken' seems too short (length: {len(api_token)})")
        else:
            print(f"✅ apiToken: {'*' * 20}{api_token[-4:]}")

    else:  # dataCenter or server
        username = jira_config.get('username')
        if not username:
            print("❌ 'username' is not configured (required for Data Center)")
            return False
        print(f"✅ username: {username}")

        password = jira_config.get('password')
        if not password:
            print("❌ 'password' is not configured (required for Data Center)")
            return False
        if len(password) < 4:
            print(f"⚠️  'password' seems too short")
        else:
            print(f"✅ password: {'*' * 20}{password[-2:]}")

    # Check apiVersion
    api_version = jira_config.get('apiVersion')
    if api_version:
        print(f"✅ apiVersion: {api_version}")
    else:
        print(f"ℹ️  apiVersion: Not specified (will use default: {'3' if deployment_type == 'cloud' else '2'})")

    print("-" * 50)
    print("✅ Configuration looks good!")
    print("\nNext steps:")
    print("1. Test with a real issue:")
    print("   python fetch-jira-story.py PROJ-123")
    print("\n2. Or just mention a Jira issue in Claude Code:")
    print("   'Read Jira story PROJ-123'")

    return True


def main():
    """Main entry point."""
    try:
        success = test_config()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
