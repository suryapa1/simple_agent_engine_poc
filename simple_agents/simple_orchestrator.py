#!/usr/bin/env python3
"""
Simple Orchestrator Agent for Agent Engine
A minimal ADK-based agent that coordinates BigQuery operations via MCP server
"""

import os
import json
import logging
import asyncio
from typing import Any, Dict, List, Optional
from datetime import datetime

import httpx
from google.cloud import aiplatform
from google.auth import default

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleOrchestrator:
    """Simple orchestrator agent using Google ADK patterns"""
    
    def __init__(self):
        self.project_id = os.getenv("PROJECT_ID", "llmgenai-448101")
        self.mcp_server_url = os.getenv("MCP_SERVER_URL", "http://localhost:8080")
        self.agent_id = "simple-orchestrator"
        self.version = "1.0.0"
        
        # Initialize HTTP client for MCP communication
        self.http_client = httpx.AsyncClient(timeout=30.0)
        
        logger.info(f"Initialized SimpleOrchestrator for project: {self.project_id}")
        logger.info(f"MCP Server URL: {self.mcp_server_url}")
    
    async def process_message(self, message: str, session_id: str = None) -> Dict[str, Any]:
        """
        Process incoming message and coordinate response
        This is the main entry point for Agent Engine
        """
        try:
            logger.info(f"Processing message: {message[:100]}...")
            
            # Analyze intent
            intent = await self._analyze_intent(message)
            logger.info(f"Detected intent: {intent}")
            
            # Route to appropriate handler
            if intent == "list_tables":
                response = await self._handle_list_tables(message)
            elif intent == "execute_query":
                response = await self._handle_execute_query(message)
            elif intent == "describe_table":
                response = await self._handle_describe_table(message)
            elif intent == "general_help":
                response = await self._handle_general_help(message)
            else:
                response = await self._handle_unknown_intent(message)
            
            return {
                "agent_id": self.agent_id,
                "session_id": session_id,
                "intent": intent,
                "response": response,
                "timestamp": datetime.now().isoformat()
            }
        
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            return {
                "agent_id": self.agent_id,
                "session_id": session_id,
                "error": str(e),
                "response": "I encountered an error processing your request. Please try again.",
                "timestamp": datetime.now().isoformat()
            }
    
    async def _analyze_intent(self, message: str) -> str:
        """Simple intent analysis based on keywords"""
        message_lower = message.lower()
        
        # List tables intent
        if any(keyword in message_lower for keyword in ["list", "show", "tables", "datasets"]):
            return "list_tables"
        
        # Execute query intent
        if any(keyword in message_lower for keyword in ["select", "count", "query", "sql", "data"]):
            return "execute_query"
        
        # Describe table intent
        if any(keyword in message_lower for keyword in ["describe", "schema", "structure", "columns"]):
            return "describe_table"
        
        # Help intent
        if any(keyword in message_lower for keyword in ["help", "what can", "how to", "commands"]):
            return "general_help"
        
        return "unknown"
    
    async def _handle_list_tables(self, message: str) -> str:
        """Handle requests to list tables"""
        try:
            # Call MCP server to list tables
            result = await self._call_mcp_tool("list_tables", {})
            
            if "error" in result:
                return f"I encountered an error listing tables: {result['error']}"
            
            tables = result.get("tables", [])
            if not tables:
                return "No tables found in the project."
            
            # Format response
            response = "Here are the available tables:\n\n"
            for table in tables:
                response += f"• **{table['dataset']}.{table['table']}** - {table['description']}\n"
            
            response += f"\nFound {len(tables)} tables total."
            return response
        
        except Exception as e:
            logger.error(f"Error handling list_tables: {e}")
            return "I encountered an error while listing tables. Please try again."
    
    async def _handle_execute_query(self, message: str) -> str:
        """Handle SQL query execution requests"""
        try:
            # Extract or generate SQL from message
            sql = await self._extract_or_generate_sql(message)
            
            if not sql:
                return "I couldn't understand what query you want to run. Please provide a SQL query or describe what data you need."
            
            # Call MCP server to execute query
            result = await self._call_mcp_tool("execute_sql", {"sql": sql, "limit": 10})
            
            if "error" in result:
                return f"Query execution failed: {result['error']}"
            
            rows = result.get("rows", [])
            row_count = result.get("row_count", 0)
            
            if not rows:
                return "Query executed successfully but returned no results."
            
            # Format response
            response = f"Query executed successfully! Found {row_count} rows.\n\n"
            response += f"**SQL:** `{sql}`\n\n"
            response += "**Results:**\n"
            
            # Show first few rows
            for i, row in enumerate(rows[:5]):
                response += f"{i+1}. {json.dumps(row, indent=2)}\n"
            
            if len(rows) > 5:
                response += f"... and {len(rows) - 5} more rows"
            
            return response
        
        except Exception as e:
            logger.error(f"Error handling execute_query: {e}")
            return "I encountered an error while executing the query. Please try again."
    
    async def _handle_describe_table(self, message: str) -> str:
        """Handle table description requests"""
        try:
            # Extract dataset and table from message
            dataset, table = await self._extract_table_reference(message)
            
            if not dataset or not table:
                return "Please specify which table you want to describe (e.g., 'describe analytics.users')."
            
            # Call MCP server to describe table
            result = await self._call_mcp_tool("describe_table", {"dataset": dataset, "table": table})
            
            if "error" in result:
                return f"Error describing table: {result['error']}"
            
            # Format response
            response = f"**Table: {dataset}.{table}**\n\n"
            
            schema = result.get("schema", [])
            if schema:
                response += "**Schema:**\n"
                for field in schema:
                    response += f"• `{field['name']}` ({field['type']}) - {field.get('description', 'No description')}\n"
            
            if "row_count" in result:
                response += f"\n**Row Count:** {result['row_count']:,}"
            
            if "size_bytes" in result:
                size_mb = result['size_bytes'] / (1024 * 1024)
                response += f"\n**Size:** {size_mb:.2f} MB"
            
            return response
        
        except Exception as e:
            logger.error(f"Error handling describe_table: {e}")
            return "I encountered an error while describing the table. Please try again."
    
    async def _handle_general_help(self, message: str) -> str:
        """Handle help requests"""
        return """I'm a simple BigQuery assistant! Here's what I can help you with:

**📊 List Tables**
- "Show me all tables"
- "List available datasets"

**🔍 Execute Queries**
- "Count users in analytics.users"
- "SELECT * FROM analytics.orders LIMIT 5"

**📋 Describe Tables**
- "Describe analytics.users table"
- "Show schema for analytics.orders"

Just ask me in natural language and I'll help you explore your BigQuery data!"""
    
    async def _handle_unknown_intent(self, message: str) -> str:
        """Handle unknown intents"""
        return """I'm not sure what you're asking for. I can help you with:

• **Listing tables** - "Show me all tables"
• **Running queries** - "Count rows in analytics.users"  
• **Describing tables** - "Describe analytics.users"

Type "help" for more examples!"""
    
    async def _extract_or_generate_sql(self, message: str) -> Optional[str]:
        """Extract SQL from message or generate simple SQL"""
        message_lower = message.lower()
        
        # If message contains SQL keywords, try to extract it
        if "select" in message_lower:
            # Simple extraction - look for SQL-like patterns
            lines = message.split('\n')
            for line in lines:
                if 'select' in line.lower():
                    return line.strip()
        
        # Generate simple queries based on patterns
        if "count" in message_lower and "users" in message_lower:
            return "SELECT COUNT(*) as user_count FROM analytics.users"
        
        if "count" in message_lower and "orders" in message_lower:
            return "SELECT COUNT(*) as order_count FROM analytics.orders"
        
        if "users" in message_lower and ("show" in message_lower or "select" in message_lower):
            return "SELECT * FROM analytics.users LIMIT 5"
        
        if "orders" in message_lower and ("show" in message_lower or "select" in message_lower):
            return "SELECT * FROM analytics.orders LIMIT 5"
        
        return None
    
    async def _extract_table_reference(self, message: str) -> tuple[Optional[str], Optional[str]]:
        """Extract dataset.table reference from message"""
        # Look for dataset.table pattern
        words = message.split()
        for word in words:
            if '.' in word and len(word.split('.')) == 2:
                parts = word.split('.')
                return parts[0], parts[1]
        
        # Look for common patterns
        if "users" in message.lower():
            return "analytics", "users"
        if "orders" in message.lower():
            return "analytics", "orders"
        if "products" in message.lower():
            return "analytics", "products"
        
        return None, None
    
    async def _call_mcp_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call MCP server tool"""
        try:
            mcp_request = {
                "jsonrpc": "2.0",
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                },
                "id": f"{tool_name}_{datetime.now().timestamp()}"
            }
            
            response = await self.http_client.post(
                f"{self.mcp_server_url}/mcp",
                json=mcp_request,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code != 200:
                return {"error": f"MCP server returned status {response.status_code}"}
            
            result = response.json()
            
            if "error" in result:
                return {"error": result["error"]["message"]}
            
            # Parse the content from MCP response
            content = result.get("result", {}).get("content", [])
            if content and len(content) > 0:
                text_content = content[0].get("text", "{}")
                return json.loads(text_content)
            
            return {"error": "No content in MCP response"}
        
        except Exception as e:
            logger.error(f"Error calling MCP tool {tool_name}: {e}")
            return {"error": str(e)}
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for the agent"""
        try:
            # Test MCP server connection
            response = await self.http_client.get(f"{self.mcp_server_url}/health")
            mcp_healthy = response.status_code == 200
            
            return {
                "agent_id": self.agent_id,
                "status": "healthy" if mcp_healthy else "degraded",
                "mcp_server_connected": mcp_healthy,
                "version": self.version,
                "timestamp": datetime.now().isoformat()
            }
        
        except Exception as e:
            return {
                "agent_id": self.agent_id,
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def close(self):
        """Clean up resources"""
        await self.http_client.aclose()

# Agent Engine integration functions
async def handle_agent_request(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main entry point for Agent Engine
    This function will be called by Agent Engine with incoming requests
    """
    orchestrator = SimpleOrchestrator()
    
    try:
        message = request_data.get("message", "")
        session_id = request_data.get("session_id")
        
        response = await orchestrator.process_message(message, session_id)
        return response
    
    finally:
        await orchestrator.close()

# For local testing
async def main():
    """Local testing function"""
    orchestrator = SimpleOrchestrator()
    
    try:
        # Test health check
        health = await orchestrator.health_check()
        print("Health Check:", json.dumps(health, indent=2))
        
        # Test sample queries
        test_messages = [
            "Show me all tables",
            "Count users in analytics.users",
            "Describe analytics.users table",
            "Help me understand what you can do"
        ]
        
        for message in test_messages:
            print(f"\n--- Testing: {message} ---")
            response = await orchestrator.process_message(message)
            print("Response:", response["response"])
    
    finally:
        await orchestrator.close()

if __name__ == "__main__":
    asyncio.run(main())

