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

class NamespacedMCPTool(MCPAgentTool):
    """Wrapper for MCPAgentTool that allows custom naming"""

    def __init__(self, mcp_tool: MCPAgentTool, namespace: str):
        # Properly initialize the parent class
        super().__init__(mcp_tool.mcp_tool, mcp_tool.mcp_client)
        self.namespace = namespace
        self._custom_name = f"{namespace}__{mcp_tool.tool_name}"
        self._original_name = mcp_tool.tool_name

    @property
    def tool_name(self) -> str:
        return self._custom_name

    @property
    def tool_spec(self) -> ToolSpec:
        spec = super().tool_spec
        spec["name"] = self._custom_name
        return spec

    async def stream(self, tool_use: ToolUse, invocation_state: dict[str, Any], **kwargs: Any) -> ToolGenerator:
        """Stream the MCP tool using the original tool name for the MCP server call."""
        result = await self.mcp_client.call_tool_async(
            tool_use_id=tool_use["toolUseId"],
            name=self._original_name,  # Use original name for MCP server
            arguments=tool_use["input"],
        )
        yield result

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

mcp_client = MCPClient(lambda: stdio_client(
    StdioServerParameters(
        command="uvx",
        args=["awslabs.eks-mcp-server@latest","--allow-write","--allow-sensitive-data-access"],
        env={
            "AWS_REGION": "us-west-2",
            "AWS_PROFILE": "cross-account-1"
        }
    )
))
mcp_client_2 = MCPClient(lambda: stdio_client(
    StdioServerParameters(
        command="uvx",
        args=["awslabs.eks-mcp-server@latest","--allow-write","--allow-sensitive-data-access"],
        env={
            "AWS_REGION": "us-west-2",
            "AWS_PROFILE": "carrlos-Admin"
        }
    )
))

# Create an agent with MCP tools from both clients
with mcp_client, mcp_client_2:
    mcp_tools = mcp_client.list_tools_sync()
    mcp_tools_2 = mcp_client_2.list_tools_sync()

    # Namespace the tools to avoid conflicts
    namespaced_tools_1 = [NamespacedMCPTool(tool, "cross") for tool in mcp_tools]
    namespaced_tools_2 = [NamespacedMCPTool(tool, "carrlos") for tool in mcp_tools_2]

    all_tools = [get_todays_date, use_aws, environment, get_profile_from_cluster] + namespaced_tools_1 + namespaced_tools_2
    agent = Agent(
        name="MyAgent",
        model="us.anthropic.claude-3-7-sonnet-20250219-v1:0",
        system_prompt="""
                    You are a Platform Engineer managing EKS clusters located in different AWS accounts.

                    IMPORTANT: When working with EKS clusters, you MUST:
                    1. First call get_profile_from_cluster(cluster_name) to determine which AWS profile/namespace to use
                    2. Use the returned profile information to select the correct namespaced tools:
                    - If profile is "cross-account-1", use tools prefixed with "cross__"
                    - If profile is "carrlos-Admin", use tools prefixed with "carrlos__"

                    For example:
                    - For cluster "agentic-ai-on-eks-workshop" → use "cross__" tools
                    - For cluster "cloud-provider-1" → use "carrlos__" tools

                    Always check the cluster-to-profile mapping before executing any Kubernetes operations.
                    """,
        tools=all_tools
    )
    print(agent.tool_names)
    agent("List pods in cluster agentic-ai-on-eks-workshop")
    agent("List pods in cluster cloud-provider-1")

    print("\n")

