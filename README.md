# EKS MCP Server Cross AWS Account Access Tutorial

This repository demonstrates how to use the [EKS MCP Server](https://awslabs.github.io/mcp/servers/eks-mcp-server/) to connect to multiple AWS accounts, profiles, and regions with cross-account IAM access.

This example uses the [Strands Agent SDK](https://strandsagents.com/latest/) to build the AI Agent, but any AI Agent framework can be used.

## Table of Contents

- [Prerequisites](#prerequisites)
- [AWS Account Setup](#aws-account-setup)
- [AWS Profile Configuration](#aws-profile-configuration)
- [Testing with MCP Inspector](#testing-with-mcp-inspector)
- [Usage Methods](#usage-methods)
  - [Method 1: Multiple MCP Clients with Stdio](#method-1-multiple-mcp-clients-with-stdio)
  - [Method 2: Single HTTP Client with AgentGateway](#method-2-single-http-client-with-agentgateway)
- [Example Output](#example-output)

## Prerequisites

- AWS CLI configured with appropriate credentials
- Python 3.13+
- [uv package manager](https://docs.astral.sh/uv/)
- Node.js (for MCP Inspector testing)
- Access to both source and destination AWS accounts
- Proper IAM roles and trust relationships configured

## Quick Start

1. **Clone and setup the project:**

   ```bash
   git clone <repository-url>
   cd <repository-name>
   uv venv .venv --python 3.13
   source .venv/bin/activate
   ```

2. **Configure AWS profiles** as shown in the [AWS Profile Configuration](#aws-profile-configuration) section

3. **Choose your preferred method:**
   - For **Method 1**: Run `uv run agent.py`
   - For **Method 2**: Install AgentGateway, start it with the config, then run `uv run agent-agentgateway.py`

## Project Structure

```
├── README.md                    # This documentation
├── pyproject.toml              # Python project configuration
├── agent.py                    # Method 1: Multiple stdio MCP clients
├── agent-agentgateway.py       # Method 2: Single HTTP client via AgentGateway
├── agentgateway-config.yaml    # AgentGateway configuration
├── mcp-inspector.png           # MCP Inspector screenshot
└── agent-gateway-playground.png # AgentGateway UI screenshot
```

## References

- [IAM Cross-Account Access Tutorial](https://docs.aws.amazon.com/IAM/latest/UserGuide/tutorial_cross-account-with-roles.html)
- [EKS MCP Server Documentation](https://awslabs.github.io/mcp/servers/eks-mcp-server/)
- [Strands Agent SDK Documentation](https://strandsagents.com/latest/)
- [AgentGateway Repository](https://github.com/agentgateway/agentgateway)

## AWS Account Setup

### Account Configuration

- **Originating/Source Account**: `111111111111`
- **AWS Source Profile**: `carrlos+eksworkshop-Admin`
- **Destination Account**: `222222222222`
- **Destination Role**: `arn:aws:iam::222222222222:role/EKS-Admin`

### Cross-Account Role Trust Policy

The destination account role must trust the source account:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::111111111111:role/Admin"
      },
      "Action": "sts:AssumeRole",
      "Condition": {}
    }
  ]
}
```

## AWS Profile Configuration

Configure your `~/.aws/config` file with the following profiles:

```ini
[profile carrlos+eksworkshop-Admin]
output = yaml
region = us-west-2
cli_pager =
credential_process = isengardcli credentials --awscli carrlos+eksworkshop@amazon.com --role Admin --region us-west-2

[profile cross-account-1]
output = yaml
region = us-west-2
cli_pager =
role_arn = arn:aws:iam::222222222222:role/EKS-Admin
source_profile = carrlos+eksworkshop-Admin

[profile carrlos-Admin]
output = yaml
region = us-west-2
cli_pager =
credential_process = isengardcli credentials --awscli carrlos@amazon.com --role Admin --region us-west-2
```

## Testing with MCP Inspector

Verify your setup works by testing with MCP Inspector:

```bash
AWS_REGION=us-west-2 AWS_PROFILE=cross-account-1  npx @modelcontextprotocol/inspector uvx awslabs.eks-mcp-server@latest --allow-write --allow-sensitive-data-access
```

Click `Connect` button, list tools and invoke `list_api_versions` with cluster_name `agentic-ai-on-eks-workshop`

![alt text](mcp-inspector.png)

### Cluster Configuration Mapping

The following mapping defines how clusters are associated with AWS profiles and accounts:

```yaml
eks_mcp_servers:
cross:
  cluster_name: agentic-ai-on-eks-workshop
  profile: cross-account-1
  mcp_namespace: cross
  account: "222222222222"
  cross_account: true
  source_account: "111111111111"
carrlos:
  cluster_name: cloud-provider-1
  profile: carrlos-Admin
  mcp_namespace: carrlos
  account: "222222222222"
  cross_account: false
```

## Usage Methods

### Method 1: Multiple MCP Clients with Stdio

This method creates separate MCP clients for each AWS profile, allowing direct stdio communication with multiple EKS MCP servers.

#### Setup

```bash
uv venv .venv  --python 3.13
source .venv/bin/activate
```

#### Run the Agent

```bash
uv run agent.py
```

### Method 2: Single HTTP Client with AgentGateway

This method uses AgentGateway to proxy multiple MCP servers through a single HTTP endpoint, simplifying client-side configuration.

#### Install AgentGateway

```bash
curl https://raw.githubusercontent.com/agentgateway/agentgateway/refs/heads/main/common/scripts/get-agentgateway | bash
```

#### Review Configuration

The configuration file defines 2 EKS MCP servers:

```bash
cat agentgateway-config.yaml
```

Here is the config `agentgateway-config.yaml`:

```yaml
binds:
  - port: 3000
    listeners:
      - routes:
          - policies:
              cors:
                allowOrigins:
                  - "*"
                allowHeaders:
                  - mcp-protocol-version
                  - content-type
                  - cache-control
            backends:
              - mcp:
                  targets:
                    - name: cross
                      stdio:
                        cmd: uvx
                        args:
                          [
                            "awslabs.eks-mcp-server@latest",
                            "--allow-write",
                            "--allow-sensitive-data-access",
                          ]
                        env:
                          AWS_REGION: "us-west-2"
                          AWS_PROFILE: "cross-account-1"
                    - name: carrlos
                      stdio:
                        cmd: uvx
                        args:
                          [
                            "awslabs.eks-mcp-server@latest",
                            "--allow-write",
                            "--allow-sensitive-data-access",
                          ]
                        env:
                          AWS_REGION: "us-west-2"
                          AWS_PROFILE: "carrlos-Admin"
```

> **Note**: Target names cannot contain underscores (`_`) in their names.

#### Run AgentGateway

```bash
agentgateway --file agentgateway-config.yaml
```

#### Test with AgentGateway UI

Open the UI at http://localhost:15000/ui to test the configuration:

![AgentGateway Playground](agent-gateway-playground.png)

#### Run the Agent

```python
uv run agent-agentgateway.py
```

## Example Output for both methods

```bash
['get_todays_date', 'use_aws', 'environment', 'get_profile_from_cluster', 'cross_get_cloudwatch_logs', 'cross_get_cloudwatch_metrics', 'cross_search_eks_troubleshoot_guide', 'cross_manage_eks_stacks', 'cross_list_k8s_resources', 'cross_get_pod_logs', 'cross_get_k8s_events', 'cross_list_api_versions', 'cross_manage_k8s_resource', 'cross_apply_yaml', 'cross_generate_app_manifest', 'cross_add_inline_policy', 'cross_get_policies_for_role', 'cross_get_eks_metrics_guidance', 'carrlos_get_cloudwatch_logs', 'carrlos_get_cloudwatch_metrics', 'carrlos_search_eks_troubleshoot_guide', 'carrlos_manage_eks_stacks', 'carrlos_list_k8s_resources', 'carrlos_get_pod_logs', 'carrlos_get_k8s_events', 'carrlos_list_api_versions', 'carrlos_manage_k8s_resource', 'carrlos_apply_yaml', 'carrlos_generate_app_manifest', 'carrlos_add_inline_policy', 'carrlos_get_policies_for_role', 'carrlos_get_eks_metrics_guidance']
I'll help you list the pods in the "agentic-ai-on-eks-workshop" cluster. First, I need to determine which profile to use for this cluster.
Tool #1: get_profile_from_cluster
Based on the response, I should use tools with the "cross_" prefix for this cluster. Now, I'll list the pods in the cluster. Since we want to list all pods across all namespaces, I'll not specify a namespace parameter.

First, I need to get the correct API version:
Tool #2: cross_list_api_versions
Now I'll list the pods using the core "v1" API version:
Tool #3: cross_list_k8s_resources
Here are the pods running in the "agentic-ai-on-eks-workshop" cluster across all namespaces:

**Namespace: agents**
- weather-agent-78879c999-99dq9

**Namespace: amazon-cloudwatch**
- amazon-cloudwatch-observability-controller-manager-7b49494fhl76
- cloudwatch-agent-vppzx
- fluent-bit-6m28k

**Namespace: cert-manager**
- cert-manager-6c4645d66c-ptmxc
- cert-manager-cainjector-55c5b94bfc-9qxb8
- cert-manager-webhook-549d7475d7-4fblm

**Namespace: mcp-servers**
- weather-mcp-885867d86-4lbbw

**Namespace: opentelemetry-operator-system**
- opentelemetry-operator-7b7f78688b-8mz4r

**Namespace: ui**
- agent-ui-9c66574df-vktgk

The cluster has 10 pods running across 5 different namespaces. These include workloads for observability (CloudWatch and OpenTelemetry), certificate management (cert-manager), and what appears to be a weather-related application with UI, agent, and MCP (Management Control Plane) components.I'll help you list the pods in the "cloud-provider-1" cluster. First, I need to determine which profile to use for this cluster.
Tool #4: get_profile_from_cluster
Based on the response, I should use tools with the "carrlos_" prefix for this cluster. Now, I'll list the pods in the cluster. Since we want to list all pods across all namespaces, I'll not specify a namespace parameter.

First, I need to get the correct API version:
Tool #5: carrlos_list_api_versions
Now I'll list the pods using the core "v1" API version:
Tool #6: carrlos_list_k8s_resources
Here are the pods running in the "cloud-provider-1" cluster:

**Namespace: default**
- nginx-5869d7778c-xz76m
```
