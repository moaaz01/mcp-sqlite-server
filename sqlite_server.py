#!/usr/bin/env python3
"""
MCP SQLite Server - Query and manage SQLite databases via the Model Context Protocol.

Provides tools to execute SQL queries, inspect schemas, and manage data.
Built with FastMCP and the official MCP Python SDK.
"""

import sys
import os
import argparse
import sqlite3
import logging
from typing import Any
from pathlib import Path
from mcp.server.fastmcp import FastMCP, Context

logging.basicConfig(stream=sys.stderr, level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("mcp-sqlite")

# ─── Global state ──────────────────────────────────────────────────────
DB_PATH: str = ""
ALLOW_WRITE: bool = False


def get_connection() -> sqlite3.Connection:
    """Create a database connection for the current request."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


# ─── FastMCP Server ────────────────────────────────────────────────────
mcp = FastMCP(
    "SQLite Server",
    description="Query, explore, and manage SQLite databases through MCP",
    version="1.0.0",
)


# ─── Tools ─────────────────────────────────────────────────────────────
@mcp.tool(description="Execute a SELECT query and return results as a list of dictionaries")
def query(sql: str, ctx: Context) -> str:
    """Execute a SELECT SQL query against the database.
    
    Args:
        sql: A SELECT SQL statement to execute
        
    Returns:
        Formatted results with column names and row values
    """
    sql_upper = sql.strip().upper()
    if not sql_upper.startswith("SELECT") and not sql_upper.startswith("PRAGMA"):
        return "❌ Only SELECT queries are allowed. Use the 'execute' tool for modifications."
    
    try:
        conn = get_connection()
        cursor = conn.execute(sql)
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
        conn.close()
        
        if not rows:
            return "✅ Query returned 0 rows."
        
        result = f"**Query:** `{sql}`\n\n**Rows:** {len(rows)}\n\n"
        for i, row in enumerate(rows[:50], 1):
            result += f"**Row {i}:**\n"
            for key, val in row.items():
                result += f"  • **{key}**: `{val}`\n"
            result += "\n"
        
        if len(rows) > 50:
            result += f"... and {len(rows) - 50} more rows (truncated)\n"
        
        return result
    except Exception as e:
        return f"❌ Query error: {str(e)}"


@mcp.tool(description="Execute INSERT, UPDATE, or DELETE statements")
def execute(sql: str, ctx: Context) -> str:
    """Execute a write SQL statement (INSERT, UPDATE, DELETE).
    
    Only available when --allow-write flag is set.
    
    Args:
        sql: SQL statement to execute
        
    Returns:
        Affected row count and confirmation
    """
    global ALLOW_WRITE
    if not ALLOW_WRITE:
        return "❌ Write operations are disabled. Start server with --allow-write to enable."
    
    sql_upper = sql.strip().upper()
    if sql_upper.startswith("SELECT"):
        return "❌ Use the 'query' tool for SELECT statements."
    
    try:
        conn = get_connection()
        cursor = conn.execute(sql)
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return f"✅ Statement executed successfully. **{affected} row(s) affected.**"
    except Exception as e:
        return f"❌ Execute error: {str(e)}"


@mcp.tool(description="List all tables in the database")
def list_tables(ctx: Context) -> str:
    """Get a list of all tables in the connected database."""
    try:
        conn = get_connection()
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        if not tables:
            return "📭 No tables found in the database."
        
        result = f"📊 **Tables ({len(tables)}):**\n\n"
        for table in tables:
            # Get row count for each table
            count_conn = get_connection()
            count = count_conn.execute(f"SELECT COUNT(*) FROM [{table}]").fetchone()[0]
            count_conn.close()
            result += f"  • **{table}** — {count} rows\n"
        
        return result
    except Exception as e:
        return f"❌ Error: {str(e)}"


# ─── Resources ─────────────────────────────────────────────────────────
@mcp.resource("sqlite://tables")
def get_tables_resource() -> str:
    """Get a formatted overview of all tables in the database."""
    try:
        conn = get_connection()
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        result = "# SQLite Database Schema\n\n"
        for table in tables:
            conn = get_connection()
            info = conn.execute(f"PRAGMA table_info([{table}])").fetchall()
            result += f"## `{table}`\n\n"
            result += "| Column | Type | Nullable | Default | PK |\n"
            result += "|--------|------|----------|---------|----|\n"
            for col in info:
                result += f"| {col[1]} | {col[2]} | {'✅' if col[3] else '❌'} | {col[4] or '—'} | {'✅' if col[5] else '❌'} |\n"
            result += "\n"
            conn.close()
        
        return result
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.resource("sqlite://{table}/schema")
def get_table_schema(table: str) -> str:
    """Get the schema for a specific table."""
    try:
        conn = get_connection()
        info = conn.execute(f"PRAGMA table_info([{table}])").fetchall()
        conn.close()
        
        if not info:
            return f"Table '{table}' not found."
        
        result = f"# Schema: `{table}`\n\n"
        result += "| Column | Type | Nullable | Default | Primary Key |\n"
        result += "|--------|------|----------|---------|-------------|\n"
        for col in info:
            result += f"| {col[1]} | {col[2]} | {'YES' if col[3] else 'NO'} | {col[4] or 'NULL'} | {'YES' if col[5] else 'NO'} |\n"
        
        return result
    except Exception as e:
        return f"Error: {str(e)}"


# ─── Prompts ───────────────────────────────────────────────────────────
@mcp.prompt(description="Database analyst prompt template")
def database_analyst(query_question: str) -> str:
    """Create a prompt for a database analyst.
    
    Args:
        query_question: The analysis question to investigate
    """
    return f"""You are a database analyst with access to a SQLite database through MCP tools.

Your task: {query_question}

Follow these steps:
1. List all tables to understand what data is available
2. Examine the schema of relevant tables
3. Write and execute SQL queries to answer the question
4. Present findings in a clear, structured format with key insights

Available tools:
- `list_tables` — view all tables
- `query(sql)` — run SELECT queries
- `execute(sql)` — run INSERT/UPDATE/DELETE (only if allowed)
- Resources: `sqlite://tables` and `sqlite://{{table}}/schema`

Write concise, correct SQL. Use JOINs and aggregations when appropriate."""


# ─── CLI Entry Point ───────────────────────────────────────────────────
def main():
    global DB_PATH, ALLOW_WRITE
    
    parser = argparse.ArgumentParser(description="MCP SQLite Server")
    parser.add_argument("--db-path", required=True, help="Path to SQLite database file")
    parser.add_argument("--allow-write", action="store_true",
                        help="Enable INSERT/UPDATE/DELETE operations (read-only by default)")
    parser.add_argument("--transport", choices=["stdio", "streamable-http"], default="stdio")
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args()
    
    DB_PATH = os.path.abspath(args.db_path)
    ALLOW_WRITE = args.allow_write
    
    if not os.path.exists(DB_PATH):
        logger.error(f"Database not found: {DB_PATH}")
        sys.exit(1)
    
    mode = "read-write" if ALLOW_WRITE else "read-only"
    logger.info(f"Starting MCP SQLite Server (db={DB_PATH}, mode={mode})")
    
    if args.transport == "streamable-http":
        mcp.run(transport="streamable-http", host="0.0.0.0", port=args.port)
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
