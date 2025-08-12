# 🚀 Quick Start Guide - Simple Agent Engine POC

Get your Agent Engine + MCP Server system running in **10 minutes**!

## ⚡ One-Command Deployment

```bash
# Extract the project
unzip simple_agent_engine_poc.zip
cd simple_agent_engine_poc

# Deploy everything (replace with your project ID)
./deploy-mcp-server.sh YOUR_PROJECT_ID us-central1
./deploy-agent.sh YOUR_PROJECT_ID us-central1
```

## 🧪 Test Your Deployment

```bash
# Test the complete system
python test_agent.py
```

## 💬 Try These Queries

Once deployed, your agent can handle:

```
"Show me all available tables"
"Count users in analytics.users"  
"Describe the analytics.users table"
"SELECT * FROM analytics.orders LIMIT 5"
"Help me understand what you can do"
```

## 📊 What You Get

### ✅ **MCP Server on Cloud Run**
- 3 BigQuery tools (list, query, describe)
- Auto-scaling serverless deployment
- Mock data mode for testing
- Health monitoring

### ✅ **Agent on Agent Engine**
- Natural language processing
- Intent classification
- SQL generation from English
- Conversational responses

### ✅ **Complete Integration**
- Agent ↔ MCP Server communication
- BigQuery data operations
- Error handling and logging
- Cost-optimized architecture

## 🎯 Expected Results

**Query**: "Show me all tables"
**Response**: Lists all available BigQuery tables with descriptions

**Query**: "Count users"  
**Response**: Executes `SELECT COUNT(*) FROM analytics.users` and shows result

**Query**: "Describe analytics.users"
**Response**: Shows table schema, row count, and metadata

## 💰 Cost Estimate

- **Idle**: ~$0.01/day (storage only)
- **Light Testing**: ~$1-5/month
- **Regular Use**: ~$10-50/month

Both services scale to zero when not in use!

## 🔍 Monitoring

### Check Service Health
```bash
# MCP Server health
curl https://YOUR_MCP_URL/health

# View logs
gcloud run services logs tail simple-mcp-server --region=us-central1
```

### Agent Engine Console
Visit: https://console.cloud.google.com/vertex-ai/reasoning-engines

## 🛠️ Troubleshooting

### Common Issues

**"Repository not found"**
- Run: `gcloud auth configure-docker us-central1-docker.pkg.dev`

**"Permission denied"**  
- Ensure you have Editor role on the project
- APIs are enabled automatically by the scripts

**"Agent deployment failed"**
- Check that Agent Engine API is enabled
- Verify service account permissions

### Quick Fixes
```bash
# Re-authenticate
gcloud auth login

# Set project
gcloud config set project YOUR_PROJECT_ID

# Enable APIs manually
gcloud services enable aiplatform.googleapis.com
gcloud services enable run.googleapis.com
```

## 🎉 Success Indicators

✅ **MCP Server**: Health check returns "healthy"  
✅ **Agent Engine**: Agent appears in console  
✅ **Integration**: Test script runs without errors  
✅ **BigQuery**: Queries return data (mock or real)

## 📞 Need Help?

1. Check the main [README.md](README.md) for detailed documentation
2. Review logs in Google Cloud Console
3. Test with mock data mode first
4. Verify all APIs are enabled

---

**🎯 Goal**: Working Agent Engine + MCP Server system in 10 minutes!  
**🏆 Result**: Production-ready AI agent for BigQuery operations!

