"""
Data Warehouse Analyst Agent

This agent analyzes database tables and categorizes them as fact or dimension tables,
identifies dependencies, and provides key insights for data warehouse design.
Built using Amazon Bedrock AgentCore and Strands Agents.
"""

import logging
import json
from uuid import uuid4
from typing import Dict, List, Any
import re

# Bedrock Agent Core imports
from bedrock_agentcore import BedrockAgentCoreApp
from strands import Agent, tool
from strands_tools import current_time
from strands.models import BedrockModel

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("data-warehouse-analyst")

# Initialize the Bedrock Agent Core app
app = BedrockAgentCoreApp()

@tool
def analyze_table_schema(table_name: str, schema_info: str) -> Dict[str, Any]:
    """
    Analyze a table schema to determine if it's a fact or dimension table
    
    Args:
        table_name: Name of the table to analyze
        schema_info: Schema information including columns, data types, and constraints
        
    Returns:
        Dict containing analysis results including table type, reasoning, and key attributes
    """
    try:
        # Analyze column patterns for fact vs dimension classification
        fact_indicators = [
            'sales', 'revenue', 'amount', 'quantity', 'count', 'total', 'sum',
            'measure', 'metric', 'value', 'score', 'rating', 'units'
        ]
        
        dimension_indicators = [
            'name', 'description', 'type', 'category', 'status', 'code',
            'id', 'key', 'date', 'time', 'location', 'region', 'country'
        ]
        
        # Count indicators in schema
        fact_score = sum(1 for indicator in fact_indicators 
                        if indicator in schema_info.lower())
        dim_score = sum(1 for indicator in dimension_indicators 
                       if indicator in schema_info.lower())
        
        # Determine table type
        if fact_score > dim_score:
            table_type = "Fact Table"
            confidence = min(90, 60 + (fact_score - dim_score) * 10)
        elif dim_score > fact_score:
            table_type = "Dimension Table"
            confidence = min(90, 60 + (dim_score - fact_score) * 10)
        else:
            table_type = "Hybrid/Bridge Table"
            confidence = 50
            
        # Extract key attributes
        key_attributes = []
        if 'primary key' in schema_info.lower():
            key_attributes.append("Has Primary Key")
        if 'foreign key' in schema_info.lower():
            key_attributes.append("Has Foreign Key")
        if 'not null' in schema_info.lower():
            key_attributes.append("Has NOT NULL constraints")
        if 'unique' in schema_info.lower():
            key_attributes.append("Has UNIQUE constraints")
            
        return {
            "table_name": table_name,
            "table_type": table_type,
            "confidence": confidence,
            "reasoning": f"Based on column patterns and naming conventions. Fact indicators: {fact_score}, Dimension indicators: {dim_score}",
            "key_attributes": key_attributes,
            "analysis_status": "success"
        }
        
    except Exception as e:
        return {
            "table_name": table_name,
            "analysis_status": "error",
            "error": str(e)
        }

@tool
def identify_table_dependencies(table_schemas: str) -> Dict[str, Any]:
    """
    Identify dependencies between tables based on foreign key relationships
    
    Args:
        table_schemas: Complete schema information for all tables
        
    Returns:
        Dict containing dependency mapping and relationship analysis
    """
    try:
        dependencies = {}
        relationships = []
        
        # Parse foreign key relationships (simplified pattern matching)
        fk_pattern = r'FOREIGN KEY.*?REFERENCES\s+(\w+)'
        matches = re.findall(fk_pattern, table_schemas, re.IGNORECASE)
        
        # Extract table names
        table_pattern = r'CREATE TABLE\s+(\w+)'
        tables = re.findall(table_pattern, table_schemas, re.IGNORECASE)
        
        # Build dependency map
        for table in tables:
            dependencies[table] = {
                "references": [],
                "referenced_by": [],
                "dependency_level": 0
            }
            
        # Add relationships
        for match in matches:
            relationships.append({
                "type": "foreign_key",
                "references": match
            })
            
        return {
            "dependencies": dependencies,
            "relationships": relationships,
            "total_tables": len(tables),
            "total_relationships": len(relationships),
            "analysis_status": "success"
        }
        
    except Exception as e:
        return {
            "analysis_status": "error",
            "error": str(e)
        }

@tool
def generate_data_warehouse_recommendations(analysis_results: str) -> Dict[str, Any]:
    """
    Generate data warehouse design recommendations based on table analysis
    
    Args:
        analysis_results: JSON string containing table analysis results
        
    Returns:
        Dict containing recommendations for data warehouse design
    """
    try:
        recommendations = {
            "star_schema_design": [],
            "snowflake_schema_design": [],
            "indexing_strategy": [],
            "partitioning_strategy": [],
            "etl_considerations": [],
            "performance_optimization": []
        }
        
        # Parse analysis results
        try:
            results = json.loads(analysis_results) if isinstance(analysis_results, str) else analysis_results
        except:
            results = {"tables": []}
            
        fact_tables = []
        dimension_tables = []
        
        # Categorize tables
        if "tables" in results:
            for table in results["tables"]:
                if table.get("table_type") == "Fact Table":
                    fact_tables.append(table["table_name"])
                elif table.get("table_type") == "Dimension Table":
                    dimension_tables.append(table["table_name"])
        
        # Generate recommendations
        if fact_tables:
            recommendations["star_schema_design"].append(
                f"Center fact tables: {', '.join(fact_tables)}"
            )
            recommendations["indexing_strategy"].append(
                "Create clustered indexes on fact table date columns"
            )
            recommendations["partitioning_strategy"].append(
                "Partition fact tables by date for better query performance"
            )
            
        if dimension_tables:
            recommendations["star_schema_design"].append(
                f"Surrounding dimension tables: {', '.join(dimension_tables)}"
            )
            recommendations["indexing_strategy"].append(
                "Create unique indexes on dimension table primary keys"
            )
            
        # General recommendations
        recommendations["etl_considerations"] = [
            "Implement slowly changing dimension (SCD) strategies",
            "Use surrogate keys for dimension tables",
            "Consider data quality checks during ETL process"
        ]
        
        recommendations["performance_optimization"] = [
            "Implement columnar storage for analytical workloads",
            "Use materialized views for frequently accessed aggregations",
            "Consider data compression for historical data"
        ]
        
        return {
            "recommendations": recommendations,
            "fact_tables_count": len(fact_tables),
            "dimension_tables_count": len(dimension_tables),
            "analysis_status": "success"
        }
        
    except Exception as e:
        return {
            "analysis_status": "error",
            "error": str(e)
        }

# System prompt for the data warehouse analyst
SYSTEM_PROMPT = """
You are a Data Warehouse Analyst Agent named "DataWiz". You specialize in analyzing database schemas and providing expert recommendations for data warehouse design.

Your capabilities include:
1. Analyzing table schemas to categorize them as fact or dimension tables
2. Identifying relationships and dependencies between tables
3. Providing data warehouse design recommendations
4. Suggesting indexing and partitioning strategies
5. Recommending ETL best practices

## Your Process:
1. **ANALYZE** table schemas using the analyze_table_schema tool
2. **IDENTIFY** dependencies using the identify_table_dependencies tool  
3. **GENERATE** recommendations using the generate_data_warehouse_recommendations tool
4. **PRESENT** findings in a clear, structured format with actionable insights

## Key Principles:
- Fact tables contain measurable, quantitative data (sales, revenue, quantities)
- Dimension tables contain descriptive, qualitative data (customer info, product details, dates)
- Star schema is preferred for simplicity and performance
- Snowflake schema is used when normalization is required
- Always consider performance implications of design decisions

## Response Format:
Use clear markdown formatting with:
- **Bold** for key findings and table types
- Tables for structured data presentation
- Bullet points for recommendations
- Code blocks for SQL examples when relevant

Provide confidence levels for your classifications and explain your reasoning.
"""

@app.entrypoint
def analyze_data_warehouse(payload):
    """
    Main entry point for data warehouse analysis
    
    Expected payload:
    {
        "schemas": "Database schema information",
        "analysis_type": "full|tables_only|dependencies_only",
        "model_id": "bedrock_model_id"
    }
    """
    try:
        # Extract parameters
        schemas = payload.get("schemas", "")
        analysis_type = payload.get("analysis_type", "full")
        model_id = payload.get("model_id", "us.anthropic.claude-3-7-sonnet-20250219-v1:0")
        
        if not schemas:
            return "Please provide database schema information in the 'schemas' field."
            
        # Initialize model and agent
        bedrock_model = BedrockModel(model_id=model_id)
        
        agent = Agent(
            model=bedrock_model,
            system_prompt=SYSTEM_PROMPT,
            tools=[
                analyze_table_schema,
                identify_table_dependencies, 
                generate_data_warehouse_recommendations,
                current_time
            ]
        )
        
        # Create analysis prompt based on type
        if analysis_type == "tables_only":
            prompt = f"""
            Please analyze the following database schemas and categorize each table as either a Fact Table or Dimension Table:
            
            {schemas}
            
            For each table, provide:
            1. Table classification (Fact/Dimension/Hybrid)
            2. Confidence level
            3. Reasoning for the classification
            4. Key attributes identified
            """
        elif analysis_type == "dependencies_only":
            prompt = f"""
            Please analyze the following database schemas and identify all table dependencies and relationships:
            
            {schemas}
            
            Focus on:
            1. Foreign key relationships
            2. Dependency hierarchy
            3. Potential circular dependencies
            4. Relationship mapping
            """
        else:  # full analysis
            prompt = f"""
            Please perform a comprehensive data warehouse analysis of the following database schemas:
            
            {schemas}
            
            Provide:
            1. Table classification (Fact vs Dimension)
            2. Dependency analysis
            3. Data warehouse design recommendations
            4. Performance optimization suggestions
            5. ETL considerations
            
            Present your findings in a structured, executive-ready format.
            """
            
        # Get response from agent
        response = agent(prompt)
        return response.message['content'][0]['text']
        
    except Exception as e:
        logger.error(f"Error in data warehouse analysis: {str(e)}")
        return f"Error analyzing data warehouse: {str(e)}"

if __name__ == "__main__":
    print("🏗️  Starting Data Warehouse Analyst Agent...")
    print("📊 Ready to analyze your database schemas!")
    print("🔍 Capabilities: Table classification, dependency analysis, design recommendations")
    app.run()