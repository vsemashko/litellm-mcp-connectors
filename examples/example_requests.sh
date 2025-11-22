#!/bin/bash
# Example requests to demonstrate MCP connector functionality

# Configuration
MASTER_KEY="${LITELLM_MASTER_KEY:-sk-1234567890abcdef}"
JIRA_MCP="http://localhost:8001"
NOTION_MCP="http://localhost:8002"
GITLAB_MCP="http://localhost:8003"
SLACK_MCP="http://localhost:8004"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== LiteLLM MCP Connectors - Example Requests ===${NC}\n"

# Jira Examples
echo -e "${GREEN}1. Jira - List Tools${NC}"
curl -s -X POST "${JIRA_MCP}/mcp" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${MASTER_KEY}" \
  -d '{"method": "tools/list"}' | jq '.'

echo -e "\n${GREEN}2. Jira - Search Issues${NC}"
curl -s -X POST "${JIRA_MCP}/mcp" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${MASTER_KEY}" \
  -d '{
    "method": "tools/call",
    "params": {
      "name": "search_issues",
      "arguments": {
        "jql": "project = PROJ AND status = Open",
        "max_results": 10
      }
    }
  }' | jq '.'

# Notion Examples
echo -e "\n${GREEN}3. Notion - List Tools${NC}"
curl -s -X POST "${NOTION_MCP}/mcp" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${MASTER_KEY}" \
  -d '{"method": "tools/list"}' | jq '.'

echo -e "\n${GREEN}4. Notion - Search Pages${NC}"
curl -s -X POST "${NOTION_MCP}/mcp" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${MASTER_KEY}" \
  -d '{
    "method": "tools/call",
    "params": {
      "name": "search_pages",
      "arguments": {
        "query": "meeting notes"
      }
    }
  }' | jq '.'

# GitLab Examples
echo -e "\n${GREEN}5. GitLab - List Tools${NC}"
curl -s -X POST "${GITLAB_MCP}/mcp" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${MASTER_KEY}" \
  -d '{"method": "tools/list"}' | jq '.'

echo -e "\n${GREEN}6. GitLab - List Projects${NC}"
curl -s -X POST "${GITLAB_MCP}/mcp" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${MASTER_KEY}" \
  -d '{
    "method": "tools/call",
    "params": {
      "name": "list_projects",
      "arguments": {
        "search": "backend"
      }
    }
  }' | jq '.'

# Slack Examples
echo -e "\n${GREEN}7. Slack - List Tools${NC}"
curl -s -X POST "${SLACK_MCP}/mcp" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${MASTER_KEY}" \
  -d '{"method": "tools/list"}' | jq '.'

echo -e "\n${GREEN}8. Slack - List Channels${NC}"
curl -s -X POST "${SLACK_MCP}/mcp" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${MASTER_KEY}" \
  -d '{
    "method": "tools/call",
    "params": {
      "name": "list_channels",
      "arguments": {}
    }
  }' | jq '.'

echo -e "\n${BLUE}=== All examples completed ===${NC}"
