# LiteLLM MCP Connectors

A comprehensive integration of LiteLLM proxy with Model Context Protocol (MCP) connectors for **Jira**, **Notion**, **GitLab**, and **Slack**.

## 🌟 Features

- **LiteLLM AI Gateway**: Unified interface to 100+ LLM APIs with cost tracking, rate limiting, and load balancing
- **MCP Integration**: Native support for Model Context Protocol servers
- **OAuth 2.0 Authentication**: Secure authentication for all connectors
- **4 Production-Ready Connectors**:
  - **Jira**: Issue tracking, project management, and workflow automation
  - **Notion**: Knowledge base access and documentation management
  - **GitLab**: Repository operations, CI/CD, and issue management
  - **Slack**: Team communication and messaging

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    LiteLLM Proxy (Port 4000)                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Rate Limiting│  │ Auth/API Keys│  │Load Balancing│      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└───────────────┬─────────────────────────────────────────────┘
                │
        ┌───────┴────────┬────────┬────────┬────────┐
        │                │        │        │        │
┌───────▼──────┐ ┌───────▼──┐ ┌──▼────┐ ┌─▼──────┐ │
│ Jira MCP     │ │Notion MCP│ │GitLab │ │ Slack  │ │
│ Server       │ │Server    │ │MCP    │ │MCP     │ │
│ (Port 8001)  │ │(Port8002)│ │Server │ │Server  │ │
│              │ │          │ │(8003) │ │(8004)  │ │
└──────┬───────┘ └────┬─────┘ └───┬───┘ └───┬────┘ │
       │              │           │          │      │
       │              │           │          │      │
   ┌───▼──────┐  ┌───▼──────┐ ┌──▼─────┐ ┌─▼──────▼┐
   │  Jira    │  │  Notion  │ │ GitLab │ │ Slack  │
   │  Cloud   │  │  API     │ │  API   │ │  API   │
   └──────────┘  └──────────┘ └────────┘ └────────┘
```

## 📋 Prerequisites

- Python 3.11+
- Docker & Docker Compose (optional, for containerized deployment)
- OAuth credentials for each service you want to use

## 🚀 Quick Start

### 1. Clone and Setup

```bash
git clone https://github.com/vsemashko/litellm-mcp-connectors.git
cd litellm-mcp-connectors

# Copy environment template
cp .env.example .env

# Edit .env with your credentials
nano .env
```

### 2. Install Dependencies

```bash
# Using pip
pip install -r requirements.txt

# Or using the package
pip install -e .
```

### 3. Configure OAuth Credentials

Edit `.env` file with your OAuth credentials for each service:

- **Jira**: Create OAuth app at https://developer.atlassian.com/console/myapps/
- **Notion**: Create integration at https://www.notion.so/my-integrations
- **GitLab**: Create OAuth app at https://gitlab.com/-/profile/applications
- **Slack**: Create app at https://api.slack.com/apps

### 4. Run with Docker Compose

```bash
cd docker
docker-compose up -d
```

### 5. Run Manually (Development)

```bash
# Terminal 1: Start Jira MCP Server
uvicorn connectors.jira.server:app --host 0.0.0.0 --port 8001

# Terminal 2: Start Notion MCP Server
uvicorn connectors.notion.server:app --host 0.0.0.0 --port 8002

# Terminal 3: Start GitLab MCP Server
uvicorn connectors.gitlab.server:app --host 0.0.0.0 --port 8003

# Terminal 4: Start Slack MCP Server
uvicorn connectors.slack.server:app --host 0.0.0.0 --port 8004

# Terminal 5: Start LiteLLM Proxy
litellm --config config/litellm_config.yaml --port 4000
```

## 📚 Usage

### Making Requests via LiteLLM Proxy

Once all services are running, you can make requests to the LiteLLM proxy:

```bash
curl -X POST http://localhost:4000/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  -d '{
    "model": "gpt-4",
    "messages": [{"role": "user", "content": "Search Jira for bugs in project PROJ"}],
    "tools": ["jira.search_issues"]
  }'
```

### Direct MCP Server Access

You can also interact directly with MCP servers:

#### Jira Examples

```bash
# List available tools
curl -X POST http://localhost:8001/mcp \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  -d '{"method": "tools/list"}'

# Search issues
curl -X POST http://localhost:8001/mcp \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  -d '{
    "method": "tools/call",
    "params": {
      "name": "search_issues",
      "arguments": {
        "jql": "project = PROJ AND status = Open"
      }
    }
  }'
```

#### Notion Examples

```bash
# Search pages
curl -X POST http://localhost:8002/mcp \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  -d '{
    "method": "tools/call",
    "params": {
      "name": "search_pages",
      "arguments": {
        "query": "meeting notes"
      }
    }
  }'
```

#### GitLab Examples

```bash
# List projects
curl -X POST http://localhost:8003/mcp \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  -d '{
    "method": "tools/call",
    "params": {
      "name": "list_projects",
      "arguments": {
        "search": "backend"
      }
    }
  }'
```

#### Slack Examples

```bash
# Send message
curl -X POST http://localhost:8004/mcp \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  -d '{
    "method": "tools/call",
    "params": {
      "name": "send_message",
      "arguments": {
        "channel": "general",
        "text": "Hello from MCP!"
      }
    }
  }'
```

## 🔧 Configuration

### LiteLLM Proxy Configuration

Edit `config/litellm_config.yaml` to:
- Add/remove LLM models
- Configure rate limits
- Set up virtual keys
- Configure MCP server endpoints

### MCP Server Configuration

Edit `config/mcp_servers.json` to:
- Define available tools and resources
- Configure OAuth scopes
- Set server metadata

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=connectors --cov=shared

# Run specific connector tests
pytest tests/test_jira.py
```

## 📊 Monitoring

All services expose health check endpoints:

- LiteLLM Proxy: http://localhost:4000/health
- Jira MCP: http://localhost:8001/health
- Notion MCP: http://localhost:8002/health
- GitLab MCP: http://localhost:8003/health
- Slack MCP: http://localhost:8004/health

## 🔐 Security

- OAuth 2.0 Client Credentials flow for all connectors
- Bearer token authentication for API requests
- Configurable rate limiting per API key
- Virtual key management with budget tracking
- Support for team-based access control

## 📁 Project Structure

```
litellm-mcp-connectors/
├── config/
│   ├── litellm_config.yaml      # LiteLLM proxy configuration
│   └── mcp_servers.json         # MCP server definitions
├── connectors/
│   ├── jira/                    # Jira MCP server
│   ├── notion/                  # Notion MCP server
│   ├── gitlab/                  # GitLab MCP server
│   └── slack/                   # Slack MCP server
├── shared/
│   ├── auth/                    # OAuth & authentication
│   └── utils/                   # Common utilities
├── tests/                       # Test suite
├── docker/
│   ├── docker-compose.yml       # Docker orchestration
│   └── Dockerfile.connector     # Connector image
├── requirements.txt             # Python dependencies
├── pyproject.toml              # Project metadata
└── README.md                   # This file
```

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📝 License

MIT License - see LICENSE file for details

## 🐛 Troubleshooting

### Common Issues

**OAuth Authentication Fails**
- Verify OAuth credentials in `.env`
- Check token URL is correct
- Ensure required scopes are granted

**MCP Server Connection Error**
- Verify all servers are running
- Check port availability
- Review firewall settings

**Rate Limiting**
- Adjust limits in `litellm_config.yaml`
- Check virtual key quotas

## 📖 Additional Resources

- [LiteLLM Documentation](https://docs.litellm.ai/)
- [Model Context Protocol Spec](https://modelcontextprotocol.io/specification)
- [Jira API Docs](https://developer.atlassian.com/cloud/jira/platform/rest/v3/)
- [Notion API Docs](https://developers.notion.com/)
- [GitLab API Docs](https://docs.gitlab.com/ee/api/)
- [Slack API Docs](https://api.slack.com/)

## 🙋 Support

For issues and questions:
- Open an issue on GitHub
- Check existing documentation
- Review troubleshooting guide

---

**Built with ❤️ using LiteLLM and Model Context Protocol**
