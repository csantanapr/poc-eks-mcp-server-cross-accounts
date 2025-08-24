# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "strands-agents>=1.4.0",
#     "strands-agents-tools>=0.2.3",
# ]
# ///

from datetime import datetime
from strands import Agent, tool
from strands_tools import use_aws, environment
from mcp import stdio_client, StdioServerParameters
from mcp.client.streamable_http import streamablehttp_client
from strands.tools.mcp.mcp_client import MCPClient
from strands.tools.mcp.mcp_agent_tool import MCPAgentTool
from typing import Any
from strands.types.tools import ToolGenerator, ToolSpec, ToolUse


@tool
def get_todays_date() -> str:
    """Get today's date"""
    return datetime.now().strftime("%Y-%m-%d")

@tool
def get_profile_from_cluster(cluster_name: str) -> str:
    """
    Get the tool namespace prefix for a given EKS cluster name.
    This determines which set of namespaced tools to use for the cluster.

    Args:
        cluster_name: Name of the EKS cluster

    Returns:
        The namespace prefix to use for tools (e.g., "cross" or "carrlos")
    """
    cluster_to_namespace = {
        "agentic-ai-on-eks-workshop": "cross",
        "cloud-provider-1": "carrlos"
    }

    namespace = cluster_to_namespace.get(cluster_name)
    if not namespace:
        raise ValueError(f"Unknown cluster: {cluster_name}. Available clusters: {list(cluster_to_namespace.keys())}")

    return f"Use tools prefixed with '{namespace}__' for cluster '{cluster_name}'"


streamable_http_mcp_client = MCPClient(lambda: streamablehttp_client("http://localhost:3000/mcp"))


# Create an agent with MCP tools from both clients
with streamable_http_mcp_client:
    #streamable_http_mcp_client.start()
    mcp_tools = streamable_http_mcp_client.list_tools_sync()

    all_tools = [get_todays_date, use_aws, environment, get_profile_from_cluster] + mcp_tools
    agent = Agent(
        name="MyAgent",
        model="us.anthropic.claude-3-7-sonnet-20250219-v1:0",
        system_prompt="""
                    You are a Platform Engineer managing EKS clusters located in different AWS accounts.

                    IMPORTANT: When working with EKS clusters, you MUST:
                    1. First call get_profile_from_cluster(cluster_name) to determine which AWS profile/namespace to use
                    2. Use the returned profile information to select the correct namespaced tools:
                    - If profile is "cross-account-1", use tools prefixed with "cross_"
                    - If profile is "carrlos-Admin", use tools prefixed with "carrlos_"

                    For example:
                    - For cluster "agentic-ai-on-eks-workshop" → use "cross_" tools
                    - For cluster "cloud-provider-1" → use "carrlos_" tools

                    Always check the cluster-to-profile mapping before executing any Kubernetes operations.
                    """,
        tools=all_tools
    )
    print(agent.tool_names)
    agent("List pods in cluster agentic-ai-on-eks-workshop")
    agent("List pods in cluster cloud-provider-1")

    print("\n")

