#!/bin/bash

# Simple MCP Server Deployment Script
# Deploys the MCP server to Cloud Run

set -e

# Configuration
PROJECT_ID="${1:-llmgenai-448101}"
REGION="${2:-us-central1}"
SERVICE_NAME="simple-mcp-server"
IMAGE_NAME="simple-mcp-server"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 Simple MCP Server Deployment${NC}"
echo "Project ID: $PROJECT_ID"
echo "Region: $REGION"
echo "Service: $SERVICE_NAME"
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
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable artifactregistry.googleapis.com
gcloud services enable bigquery.googleapis.com

# Create Artifact Registry repository if it doesn't exist
echo -e "${YELLOW}📦 Creating Artifact Registry repository...${NC}"
gcloud artifacts repositories create simple-agent-images \
    --repository-format=docker \
    --location=$REGION \
    --description="Simple Agent Engine POC images" \
    --project=$PROJECT_ID 2>/dev/null || echo "Repository already exists"

# Configure Docker authentication
echo -e "${YELLOW}🔐 Configuring Docker authentication...${NC}"
gcloud auth configure-docker $REGION-docker.pkg.dev

# Build and push the image
echo -e "${YELLOW}🏗️ Building and pushing MCP server image...${NC}"
cd simple_mcp_server

IMAGE_URI="$REGION-docker.pkg.dev/$PROJECT_ID/simple-agent-images/$IMAGE_NAME:latest"

gcloud builds submit . \
    --tag="$IMAGE_URI" \
    --project=$PROJECT_ID

# Deploy to Cloud Run
echo -e "${YELLOW}🚀 Deploying to Cloud Run...${NC}"
gcloud run deploy $SERVICE_NAME \
    --image="$IMAGE_URI" \
    --platform=managed \
    --region=$REGION \
    --allow-unauthenticated \
    --set-env-vars="PROJECT_ID=$PROJECT_ID,USE_MOCK_DATA=true" \
    --memory=1Gi \
    --cpu=1 \
    --timeout=300 \
    --port=8080 \
    --project=$PROJECT_ID

# Get service URL
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME \
    --platform=managed \
    --region=$REGION \
    --project=$PROJECT_ID \
    --format="value(status.url)")

echo ""
echo -e "${GREEN}✅ MCP Server deployed successfully!${NC}"
echo ""
echo -e "${BLUE}📋 Service Information:${NC}"
echo "Service URL: $SERVICE_URL"
echo "Health Check: $SERVICE_URL/health"
echo "MCP Endpoint: $SERVICE_URL/mcp"
echo ""

# Test the deployment
echo -e "${YELLOW}🧪 Testing deployment...${NC}"
if curl -s "$SERVICE_URL/health" > /dev/null; then
    echo -e "${GREEN}✅ Health check passed!${NC}"
else
    echo -e "${RED}❌ Health check failed${NC}"
fi

# Test MCP tools list
echo -e "${YELLOW}🔧 Testing MCP tools...${NC}"
MCP_RESPONSE=$(curl -s -X POST "$SERVICE_URL/mcp" \
    -H "Content-Type: application/json" \
    -d '{"jsonrpc":"2.0","method":"tools/list","id":"test"}')

if echo "$MCP_RESPONSE" | grep -q "list_tables"; then
    echo -e "${GREEN}✅ MCP tools available!${NC}"
    echo "Available tools: list_tables, execute_sql, describe_table"
else
    echo -e "${RED}❌ MCP tools test failed${NC}"
fi

echo ""
echo -e "${GREEN}🎉 Deployment complete!${NC}"
echo ""
echo -e "${BLUE}Next steps:${NC}"
echo "1. Update MCP_SERVER_URL in agent configuration to: $SERVICE_URL"
echo "2. Deploy the agent to Agent Engine"
echo "3. Test the complete system"
echo ""

# Save configuration for agent deployment
cat > ../mcp-server-config.env << EOF
MCP_SERVER_URL=$SERVICE_URL
PROJECT_ID=$PROJECT_ID
REGION=$REGION
EOF

echo -e "${YELLOW}💾 Configuration saved to mcp-server-config.env${NC}"

