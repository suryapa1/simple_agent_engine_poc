#!/bin/bash

# Simple Agent Engine Deployment Script
# Deploys the orchestrator agent to Google Agent Engine

set -e

# Configuration
PROJECT_ID="${1:-llmgenai-448101}"
REGION="${2:-us-central1}"
AGENT_NAME="simple-orchestrator"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🤖 Simple Agent Engine Deployment${NC}"
echo "Project ID: $PROJECT_ID"
echo "Region: $REGION"
echo "Agent: $AGENT_NAME"
echo ""

# Check if gcloud is authenticated
if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q .; then
    echo -e "${RED}❌ Error: No active gcloud authentication found${NC}"
    echo "Please run: gcloud auth login"
    exit 1
fi

# Set project
echo -e "${YELLOW}📋 Setting project...${NC}"
gcloud config set project $PROJECT_ID

# Enable required APIs
echo -e "${YELLOW}🔧 Enabling required APIs...${NC}"
gcloud services enable aiplatform.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable artifactregistry.googleapis.com

# Load MCP server configuration
if [ -f "mcp-server-config.env" ]; then
    echo -e "${YELLOW}📋 Loading MCP server configuration...${NC}"
    source mcp-server-config.env
    echo "MCP Server URL: $MCP_SERVER_URL"
else
    echo -e "${RED}❌ Error: mcp-server-config.env not found${NC}"
    echo "Please deploy the MCP server first using deploy-mcp-server.sh"
    exit 1
fi

# Create service account for Agent Engine
echo -e "${YELLOW}🔐 Creating service account...${NC}"
SERVICE_ACCOUNT_NAME="simple-agent-sa"
SERVICE_ACCOUNT_EMAIL="$SERVICE_ACCOUNT_NAME@$PROJECT_ID.iam.gserviceaccount.com"

gcloud iam service-accounts create $SERVICE_ACCOUNT_NAME \
    --display-name="Simple Agent Service Account" \
    --project=$PROJECT_ID 2>/dev/null || echo "Service account already exists"

# Grant necessary permissions
echo -e "${YELLOW}🔑 Granting permissions...${NC}"
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:$SERVICE_ACCOUNT_EMAIL" \
    --role="roles/aiplatform.user"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:$SERVICE_ACCOUNT_EMAIL" \
    --role="roles/bigquery.user"

# Install Agent Engine SDK if not already installed
echo -e "${YELLOW}📦 Installing Agent Engine SDK...${NC}"
pip install google-cloud-aiplatform --quiet

# Create agent deployment script
echo -e "${YELLOW}🏗️ Creating agent deployment...${NC}"
cat > deploy_agent.py << EOF
#!/usr/bin/env python3
"""
Deploy Simple Orchestrator Agent to Agent Engine
"""

import os
import sys
from google.cloud import aiplatform
from google.auth import default

def deploy_agent():
    project_id = "$PROJECT_ID"
    region = "$REGION"
    mcp_server_url = "$MCP_SERVER_URL"
    
    print(f"Deploying agent to project: {project_id}")
    print(f"Region: {region}")
    print(f"MCP Server URL: {mcp_server_url}")
    
    # Initialize AI Platform
    aiplatform.init(project=project_id, location=region)
    
    # Agent configuration
    agent_config = {
        "display_name": "Simple Orchestrator Agent",
        "description": "A simple agent for BigQuery operations via MCP server",
        "instructions": f"""You are a helpful BigQuery assistant. You can help users:

1. List available tables and datasets
2. Execute SQL queries on BigQuery data
3. Describe table schemas and structures
4. Provide general help and guidance

You communicate with a MCP server at {mcp_server_url} to perform BigQuery operations.

Always be helpful, clear, and provide actionable responses. When users ask for data, 
try to understand their intent and provide the most relevant information.

For queries, you can:
- Generate simple SQL based on user requests
- Execute provided SQL queries
- Explain query results in a user-friendly way

Be conversational and helpful in your responses.""",
        "tools": [
            {
                "name": "mcp_call",
                "description": "Call MCP server tools for BigQuery operations",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "tool_name": {
                            "type": "string",
                            "description": "Name of the MCP tool to call"
                        },
                        "arguments": {
                            "type": "object",
                            "description": "Arguments for the MCP tool"
                        }
                    },
                    "required": ["tool_name"]
                }
            }
        ],
        "model": "gemini-1.5-pro",
        "temperature": 0.1
    }
    
    try:
        # Create reasoning engine (Agent Engine)
        from google.cloud.aiplatform import reasoning_engines
        
        # Create the agent
        agent = reasoning_engines.ReasoningEngine.create(
            reasoning_engine=agent_config,
            requirements=["httpx", "google-cloud-bigquery", "google-auth"]
        )
        
        print(f"✅ Agent deployed successfully!")
        print(f"Agent ID: {agent.name}")
        print(f"Agent Resource Name: {agent.resource_name}")
        
        return agent
        
    except Exception as e:
        print(f"❌ Error deploying agent: {e}")
        return None

if __name__ == "__main__":
    deploy_agent()
EOF

# Run the deployment
echo -e "${YELLOW}🚀 Deploying agent to Agent Engine...${NC}"
python deploy_agent.py

# Create test script
echo -e "${YELLOW}🧪 Creating test script...${NC}"
cat > test_agent.py << EOF
#!/usr/bin/env python3
"""
Test the deployed Simple Orchestrator Agent
"""

import asyncio
import sys
sys.path.append('simple_agents')

from simple_orchestrator import SimpleOrchestrator

async def test_agent():
    print("🧪 Testing Simple Orchestrator Agent")
    print("=" * 50)
    
    orchestrator = SimpleOrchestrator()
    
    try:
        # Test health check
        print("1. Health Check:")
        health = await orchestrator.health_check()
        print(f"   Status: {health.get('status', 'unknown')}")
        print(f"   MCP Connected: {health.get('mcp_server_connected', False)}")
        print()
        
        # Test sample queries
        test_cases = [
            "Show me all available tables",
            "Count the number of users",
            "Describe the analytics.users table",
            "Help me understand what you can do"
        ]
        
        for i, message in enumerate(test_cases, 2):
            print(f"{i}. Testing: '{message}'")
            response = await orchestrator.process_message(message)
            print(f"   Intent: {response.get('intent', 'unknown')}")
            print(f"   Response: {response.get('response', 'No response')[:100]}...")
            print()
    
    except Exception as e:
        print(f"❌ Test failed: {e}")
    
    finally:
        await orchestrator.close()

if __name__ == "__main__":
    asyncio.run(test_agent())
EOF

echo ""
echo -e "${GREEN}✅ Agent deployment complete!${NC}"
echo ""
echo -e "${BLUE}📋 What was deployed:${NC}"
echo "• Simple Orchestrator Agent on Agent Engine"
echo "• Service account with proper permissions"
echo "• Test scripts for validation"
echo ""
echo -e "${BLUE}🧪 Testing:${NC}"
echo "Run local test: python test_agent.py"
echo ""
echo -e "${BLUE}🔗 Access:${NC}"
echo "• Agent Engine Console: https://console.cloud.google.com/vertex-ai/reasoning-engines?project=$PROJECT_ID"
echo "• MCP Server: $MCP_SERVER_URL"
echo ""
echo -e "${GREEN}🎉 Simple Agent Engine POC is ready!${NC}"

