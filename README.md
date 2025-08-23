# EKS MCP Server Cross AWS Account Access Tutorial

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

```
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
```

Test using MCP Inspector
```bash
AWS_REGION=us-west-2 AWS_PROFILE=cross-account-1  npx @modelcontextprotocol/inspector uvx awslabs.eks-mcp-server@latest --allow-write --allow-sensitive-data-access
```

clusters:
- agentic-ai-on-eks-workshop
- cloud-provider-1

Test with strands

uv venv .venv  --python 3.13
source .venv/bin/activate
