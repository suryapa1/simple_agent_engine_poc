# Simple Agent Engine POC

A minimal Proof of Concept demonstrating Google Agent Engine with MCP server integration for BigQuery operations.

## 🏗️ Architecture

```
┌─────────────────────┐    HTTP/MCP     ┌─────────────────────┐
│   Agent Engine      │ ◄──────────────► │   Cloud Run         │
│                     │                 │                     │
│ Simple Orchestrator │                 │ Simple MCP Server   │
│ Agent (ADK)         │                 │ (FastAPI)           │
└─────────────────────┘                 └─────────────────────┘
                                                   │
                                                   │ BigQuery API
                                                   ▼
                                        ┌─────────────────────┐
                                        │   Google BigQuery   │
                                        │                     │
                                        │ Analytics Data      │
                                        └─────────────────────┘
```

## 📦 Components

### 1. Simple MCP Server (`simple_mcp_server/`)
- **FastAPI-based MCP server** deployed to Cloud Run
- **3 BigQuery tools**: list_tables, execute_sql, describe_table
- **Mock data mode** for testing without BigQuery setup
- **Health monitoring** and error handling

### 2. Simple Orchestrator Agent (`simple_agents/`)
- **ADK-based agent** deployed to Agent Engine
- **Natural language processing** for BigQuery operations
- **Intent classification** and routing
- **A2A communication** with MCP server

## 🚀 Quick Deployment

### Prerequisites
- Google Cloud Project with billing enabled
- `gcloud` CLI installed and authenticated
- Required APIs will be enabled automatically

### Step 1: Deploy MCP Server
```bash
# Make scripts executable
chmod +x deploy-mcp-server.sh deploy-agent.sh

# Deploy MCP server to Cloud Run
./deploy-mcp-server.sh YOUR_PROJECT_ID us-central1
```

### Step 2: Deploy Agent
```bash
# Deploy agent to Agent Engine
./deploy-agent.sh YOUR_PROJECT_ID us-central1
```

### Step 3: Test the System
```bash
# Test the deployed agent locally
python test_agent.py
```

## 🧪 Testing

### Sample Queries
Try these natural language queries:

```
"Show me all available tables"
"Count the number of users in analytics.users"
"Describe the analytics.users table"
"SELECT * FROM analytics.orders LIMIT 5"
"Help me understand what you can do"
```

### Expected Responses
- **List Tables**: Shows available datasets and tables
- **Execute Queries**: Runs SQL and formats results
- **Describe Tables**: Shows schema and metadata
- **Help**: Provides usage instructions

## 🔧 Configuration

### Environment Variables
- `PROJECT_ID`: Your Google Cloud project ID
- `MCP_SERVER_URL`: URL of the deployed MCP server
- `USE_MOCK_DATA`: Set to "true" for testing without BigQuery

### Mock Data Mode
The MCP server includes mock data for testing:
- `analytics.users` - Sample user data
- `analytics.orders` - Sample order data
- `analytics.products` - Sample product data

## 📊 Features

### MCP Server Tools
1. **list_tables** - Browse available BigQuery tables
2. **execute_sql** - Run SQL queries with results
3. **describe_table** - Get table schema and metadata

### Agent Capabilities
- **Intent Analysis** - Understands user requests
- **SQL Generation** - Creates queries from natural language
- **Response Formatting** - Presents results clearly
- **Error Handling** - Graceful failure management

## 💰 Cost Optimization

### Cloud Run (MCP Server)
- **Scales to zero** when not in use
- **Pay per request** pricing model
- **1 vCPU, 1GB memory** configuration

### Agent Engine
- **Pay per request** for agent execution
- **Managed infrastructure** by Google
- **Auto-scaling** based on demand

### Expected Costs
- **Idle**: ~$0.01/day (storage only)
- **Light usage**: ~$1-5/month
- **Moderate usage**: ~$10-50/month

## 🔍 Monitoring

### Health Checks
- **MCP Server**: `GET /health`
- **Agent**: Built-in health monitoring
- **BigQuery**: Connection testing

### Logs
- **Cloud Run logs**: `gcloud run services logs tail simple-mcp-server`
- **Agent Engine logs**: Available in Cloud Console
- **Local testing**: Python logging output

## 🛠️ Development

### Local Testing
```bash
# Test MCP server locally
cd simple_mcp_server
python main.py

# Test agent locally
cd simple_agents
python simple_orchestrator.py
```

### Adding New Tools
1. Add tool definition to MCP server
2. Implement tool handler function
3. Update agent intent classification
4. Test end-to-end functionality

## 📋 Troubleshooting

### Common Issues

**MCP Server Not Responding**
- Check Cloud Run service status
- Verify environment variables
- Review Cloud Run logs

**Agent Deployment Failed**
- Ensure Agent Engine APIs are enabled
- Check service account permissions
- Verify project configuration

**BigQuery Connection Issues**
- Enable BigQuery API
- Check service account permissions
- Use mock data mode for testing

### Debug Commands
```bash
# Check MCP server health
curl https://YOUR_MCP_URL/health

# Test MCP tools
curl -X POST "https://YOUR_MCP_URL/mcp" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"tools/list","id":"test"}'

# View Cloud Run logs
gcloud run services logs tail simple-mcp-server --region=us-central1
```

## 🎯 Next Steps

### Enhancements
- Add more BigQuery tools (data quality, insights)
- Implement conversation memory
- Add Vertex AI Search integration
- Create web UI for testing

### Production Readiness
- Add authentication and authorization
- Implement rate limiting
- Add comprehensive monitoring
- Set up CI/CD pipeline

## 📚 Resources

- [Google Agent Engine Documentation](https://cloud.google.com/vertex-ai/docs/reasoning-engines)
- [Model Context Protocol Specification](https://modelcontextprotocol.io/)
- [BigQuery API Reference](https://cloud.google.com/bigquery/docs/reference/rest)
- [Cloud Run Documentation](https://cloud.google.com/run/docs)

## 🤝 Support

For issues or questions:
1. Check the troubleshooting section
2. Review Cloud Console logs
3. Test with mock data mode
4. Verify API enablement and permissions

---

**Simple Agent Engine POC** - A minimal but complete example of modern AI agent architecture using Google Cloud services.

