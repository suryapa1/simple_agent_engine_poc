#!/usr/bin/env python3
"""
Simple MCP Server for BigQuery Operations
A minimal FastAPI-based MCP server for Agent Engine POC
"""

import os
import json
import logging
from typing import Any, Dict, List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google.cloud import bigquery
from google.auth import default

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Simple MCP Server",
    description="A simple MCP server for BigQuery operations",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Environment configuration
PROJECT_ID = os.getenv("PROJECT_ID", "llmgenai-448101")
USE_MOCK_DATA = os.getenv("USE_MOCK_DATA", "false").lower() == "true"

# Initialize BigQuery client
try:
    if not USE_MOCK_DATA:
        credentials, project = default()
        bq_client = bigquery.Client(project=PROJECT_ID, credentials=credentials)
        logger.info(f"BigQuery client initialized for project: {PROJECT_ID}")
    else:
        bq_client = None
        logger.info("Using mock data mode")
except Exception as e:
    logger.warning(f"Failed to initialize BigQuery client: {e}")
    bq_client = None
    USE_MOCK_DATA = True

# MCP Protocol Models
class MCPRequest(BaseModel):
    jsonrpc: str = "2.0"
    method: str
    params: Optional[Dict[str, Any]] = None
    id: Optional[str] = None

class MCPResponse(BaseModel):
    jsonrpc: str = "2.0"
    result: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None
    id: Optional[str] = None

# Mock data for testing
MOCK_TABLES = [
    {"dataset": "analytics", "table": "users", "description": "User information"},
    {"dataset": "analytics", "table": "orders", "description": "Order transactions"},
    {"dataset": "analytics", "table": "products", "description": "Product catalog"}
]

MOCK_QUERY_RESULTS = {
    "SELECT COUNT(*) as user_count FROM analytics.users": [{"user_count": 1250}],
    "SELECT * FROM analytics.users LIMIT 5": [
        {"user_id": 1, "name": "John Doe", "email": "john@example.com", "created_at": "2024-01-15"},
        {"user_id": 2, "name": "Jane Smith", "email": "jane@example.com", "created_at": "2024-01-16"}
    ],
    "SELECT COUNT(*) as order_count FROM analytics.orders": [{"order_count": 3420}]
}

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Simple MCP Server",
        "version": "1.0.0",
        "project_id": PROJECT_ID,
        "mock_mode": USE_MOCK_DATA,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    health_status = {
        "status": "healthy",
        "bigquery_connected": bq_client is not None,
        "mock_mode": USE_MOCK_DATA,
        "project_id": PROJECT_ID
    }
    
    if bq_client:
        try:
            # Test BigQuery connection
            query = "SELECT 1 as test"
            job = bq_client.query(query)
            list(job.result())
            health_status["bigquery_test"] = "passed"
        except Exception as e:
            health_status["bigquery_test"] = f"failed: {str(e)}"
            health_status["status"] = "degraded"
    
    return health_status

@app.post("/mcp")
async def handle_mcp_request(request: MCPRequest):
    """Handle MCP protocol requests"""
    try:
        logger.info(f"Received MCP request: {request.method}")
        
        if request.method == "tools/list":
            return MCPResponse(
                result={
                    "tools": [
                        {
                            "name": "list_tables",
                            "description": "List available BigQuery tables",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "dataset": {"type": "string", "description": "Dataset name (optional)"}
                                }
                            }
                        },
                        {
                            "name": "execute_sql",
                            "description": "Execute a BigQuery SQL query",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "sql": {"type": "string", "description": "SQL query to execute"},
                                    "limit": {"type": "integer", "description": "Maximum rows to return", "default": 100}
                                },
                                "required": ["sql"]
                            }
                        },
                        {
                            "name": "describe_table",
                            "description": "Get table schema and information",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "dataset": {"type": "string", "description": "Dataset name"},
                                    "table": {"type": "string", "description": "Table name"}
                                },
                                "required": ["dataset", "table"]
                            }
                        }
                    ]
                },
                id=request.id
            )
        
        elif request.method == "tools/call":
            tool_name = request.params.get("name")
            arguments = request.params.get("arguments", {})
            
            if tool_name == "list_tables":
                result = await list_tables(arguments.get("dataset"))
            elif tool_name == "execute_sql":
                result = await execute_sql(arguments.get("sql"), arguments.get("limit", 100))
            elif tool_name == "describe_table":
                result = await describe_table(arguments.get("dataset"), arguments.get("table"))
            else:
                raise HTTPException(status_code=400, detail=f"Unknown tool: {tool_name}")
            
            return MCPResponse(
                result={"content": [{"type": "text", "text": json.dumps(result, indent=2)}]},
                id=request.id
            )
        
        else:
            raise HTTPException(status_code=400, detail=f"Unknown method: {request.method}")
    
    except Exception as e:
        logger.error(f"Error handling MCP request: {e}")
        return MCPResponse(
            error={"code": -1, "message": str(e)},
            id=request.id
        )

async def list_tables(dataset: Optional[str] = None) -> Dict[str, Any]:
    """List available BigQuery tables"""
    if USE_MOCK_DATA:
        tables = MOCK_TABLES
        if dataset:
            tables = [t for t in tables if t["dataset"] == dataset]
        return {"tables": tables, "source": "mock"}
    
    try:
        if dataset:
            dataset_ref = bq_client.dataset(dataset)
            tables = list(bq_client.list_tables(dataset_ref))
            return {
                "tables": [
                    {
                        "dataset": dataset,
                        "table": table.table_id,
                        "description": table.description or "No description"
                    }
                    for table in tables
                ],
                "source": "bigquery"
            }
        else:
            datasets = list(bq_client.list_datasets())
            all_tables = []
            for dataset_obj in datasets:
                dataset_id = dataset_obj.dataset_id
                tables = list(bq_client.list_tables(dataset_obj))
                for table in tables:
                    all_tables.append({
                        "dataset": dataset_id,
                        "table": table.table_id,
                        "description": table.description or "No description"
                    })
            return {"tables": all_tables, "source": "bigquery"}
    
    except Exception as e:
        logger.error(f"Error listing tables: {e}")
        return {"error": str(e), "tables": []}

async def execute_sql(sql: str, limit: int = 100) -> Dict[str, Any]:
    """Execute a BigQuery SQL query"""
    if USE_MOCK_DATA:
        # Return mock data based on query
        for mock_query, mock_result in MOCK_QUERY_RESULTS.items():
            if sql.strip().lower().startswith(mock_query.lower()[:20]):
                return {
                    "rows": mock_result[:limit],
                    "row_count": len(mock_result),
                    "source": "mock"
                }
        
        # Default mock response
        return {
            "rows": [{"result": "Mock data - query executed successfully"}],
            "row_count": 1,
            "source": "mock"
        }
    
    try:
        # Add LIMIT if not present
        if "LIMIT" not in sql.upper():
            sql = f"{sql.rstrip(';')} LIMIT {limit}"
        
        job = bq_client.query(sql)
        results = list(job.result())
        
        # Convert results to JSON-serializable format
        rows = []
        for row in results:
            row_dict = {}
            for key, value in row.items():
                if hasattr(value, 'isoformat'):  # datetime objects
                    row_dict[key] = value.isoformat()
                else:
                    row_dict[key] = value
            rows.append(row_dict)
        
        return {
            "rows": rows,
            "row_count": len(rows),
            "bytes_processed": job.total_bytes_processed,
            "source": "bigquery"
        }
    
    except Exception as e:
        logger.error(f"Error executing SQL: {e}")
        return {"error": str(e), "rows": []}

async def describe_table(dataset: str, table: str) -> Dict[str, Any]:
    """Get table schema and information"""
    if USE_MOCK_DATA:
        return {
            "dataset": dataset,
            "table": table,
            "schema": [
                {"name": "id", "type": "INTEGER", "mode": "REQUIRED"},
                {"name": "name", "type": "STRING", "mode": "NULLABLE"},
                {"name": "created_at", "type": "TIMESTAMP", "mode": "NULLABLE"}
            ],
            "row_count": 1000,
            "source": "mock"
        }
    
    try:
        table_ref = bq_client.dataset(dataset).table(table)
        table_obj = bq_client.get_table(table_ref)
        
        schema = []
        for field in table_obj.schema:
            schema.append({
                "name": field.name,
                "type": field.field_type,
                "mode": field.mode,
                "description": field.description or ""
            })
        
        return {
            "dataset": dataset,
            "table": table,
            "schema": schema,
            "row_count": table_obj.num_rows,
            "size_bytes": table_obj.num_bytes,
            "created": table_obj.created.isoformat() if table_obj.created else None,
            "modified": table_obj.modified.isoformat() if table_obj.modified else None,
            "source": "bigquery"
        }
    
    except Exception as e:
        logger.error(f"Error describing table: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)

