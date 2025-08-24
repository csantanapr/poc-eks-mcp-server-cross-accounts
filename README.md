# EKS MCP Server Cross AWS Account Access Tutorial

This repo shows how to uses [EKS MCP Server](https://awslabs.github.io/mcp/servers/eks-mcp-server/) to connect to multiple accounts, multiple AWS profies, multiple AWS Regions, and IAM access Cross AWS Accounts.

This repo uses the [Strands Agent SDK](https://strandsagents.com/latest/) to build the AI Agent, but any AI Agent framework can be use.

IAM tutorial: Delegate access across AWS accounts using IAM roles
https://docs.aws.amazon.com/IAM/latest/UserGuide/tutorial_cross-account-with-roles.html

https://awslabs.github.io/mcp/servers/eks-mcp-server/


Orinating/Source Account: 753080021511
AWS Source Profile: carrlos+eksworkshop-Admin


Destination Account: 015299085168
Destination Role: arn:aws:iam::015299085168:role/EKS-Admin
Role Trust Policy
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "AWS": "arn:aws:iam::753080021511:role/Admin"
            },
            "Action": "sts:AssumeRole",
            "Condition": {}
        }
    ]
}
```

My `~/.aws/config`:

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
role_arn = arn:aws:iam::015299085168:role/EKS-Admin
source_profile = carrlos+eksworkshop-Admin

[profile carrlos-Admin]
output = yaml
region = us-west-2
cli_pager =
credential_process = isengardcli credentials --awscli carrlos@amazon.com --role Admin --region us-west-2
```


Test using MCP Inspector
```bash
AWS_REGION=us-west-2 AWS_PROFILE=cross-account-1  npx @modelcontextprotocol/inspector uvx awslabs.eks-mcp-server@latest --allow-write --allow-sensitive-data-access
```

Click `Connect` button, list tools and invoke `list_api_versions` with cluster_name `agentic-ai-on-eks-workshop`

![alt text](mcp-inspector.png)

Clusters Mapping
```yaml
eks_mcp_servers:
cross:
  cluster_name: agentic-ai-on-eks-workshop
  profile: cross-account-1
  mcp_namespace: cross
  account: "015299085168"
  cross_account: true
  source_account: "753080021511"
carrlos:
  cluster_name: cloud-provider-1
  profile: carrlos-Admin
  mcp_namespace: carrlos
  account: "015299085168"
  cross_account: false
```

## Using Strands with Stdio Multiple MCPClients

```bash
uv venv .venv  --python 3.13
source .venv/bin/activate
```

Run agent
```bash
uv run agent.py
```

## Using Using Strands with single StreamableHTTP and AgentGateway

Install agentgateway

```bash
curl https://raw.githubusercontent.com/agentgateway/agentgateway/refs/heads/main/common/scripts/get-agentgateway | bash
```

review config with 2 eks mcp servers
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
              args: ["awslabs.eks-mcp-server@latest","--allow-write","--allow-sensitive-data-access"]
              env:
                AWS_REGION: "us-west-2"
                AWS_PROFILE: "cross-account-1"
          - name: carrlos
            stdio:
              cmd: uvx
              args: ["awslabs.eks-mcp-server@latest","--allow-write","--allow-sensitive-data-access"]
              env:
                AWS_REGION: "us-west-2"
                AWS_PROFILE: "carrlos-Admin"

```
>NOTE a problem I found targets names can't have underscore `_` in their names

Run agentgateway
```bash
agentgateway --file agentgateway-config.yaml
```

Open UI http://localhost:15000/ui

Testing with AgentGateway UI
![alt text](agent-gateway-playground.png)


Run the agent:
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
