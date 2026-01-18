
import os
import re
import json
from typing import Dict, Any, Optional, List

import httpx
import boto3

# ======================================================================================
# GitHub interaction functions
# ======================================================================================

class GitHubDeps:
    """Dependencies for GitHub API interactions."""
    def __init__(self, client: httpx.AsyncClient, token: str):
        self.client = client
        self.token = token

async def fetch_github_documentation(
    deps: GitHubDeps, resource_type: str
) -> Optional[str]:
    """Fetches documentation for a given AWS resource type from GitHub."""
    file_path = resource_to_github_path(resource_type)
    if not file_path:
        return None

    try:
        response = await deps.client.get(
            f"https://api.github.com/repos/cloud-custodian/cloud-custodian/contents/{file_path}",
            headers={"Authorization": f"Bearer {deps.token}"},
        )
        response.raise_for_status()
        return response.json().get("content")
    except httpx.HTTPStatusError:
        return None


async def github_graphql_request(
    deps: GitHubDeps, query: str, variables: Dict[str, Any]
) -> Dict[str, Any]:
    """Performs a GraphQL request to the GitHub API."""
    headers = {
        "Authorization": f"Bearer {deps.token}",
        "Content-Type": "application/json",
    }
    payload = {"query": query, "variables": variables}
    response = await deps.client.post(
        "https://api.github.com/graphql", headers=headers, json=payload
    )
    response.raise_for_status()
    return response.json()


async def github_repo_search_rest(
    deps: GitHubDeps, query: str, per_page: int = 100, page: int = 1
) -> Dict[str, Any]:
    """Searches GitHub repositories using the REST API."""
    params = {"q": query, "per_page": str(per_page), "page": str(page)}
    response = await deps.client.get(
        "https://api.github.com/search/repositories",
        params=params,
        headers={"Authorization": f"Bearer {deps.token}"},
    )
    response.raise_for_status()
    return response.json()


def resource_to_github_path(resource_type: str) -> Optional[str]:
    """Converts an AWS resource type to a GitHub documentation file path."""
    # This is a simplified example. The actual implementation might be more complex.
    match = re.match(r"aws\.(\w+)\.(\w+)", resource_type)
    if not match:
        return None
    service, resource = match.groups()
    return f"docs/source/aws/resources/{service}.rst"


async def github_repo_search_graphql(
    deps: GitHubDeps, query: str, first: int = 100
) -> Dict[str, Any]:
    """Searches GitHub repositories using the GraphQL API."""
    query_str = """
        query($query: String!, $first: Int!) {
          search(query: $query, type: REPOSITORY, first: $first) {
            nodes {
              ... on Repository {
                name
                owner {
                  login
                }
                url
              }
            }
          }
        }
    """
    variables = {"query": query, "first": first}
    return await github_graphql_request(deps, query_str, variables)

# ======================================================================================
# Mocks for testing
# ======================================================================================

def mock_github_release() -> Dict[str, Any]:
    """Creates mock GitHub release data."""
    return {
        "tag_name": "1.0.0",
        "assets": [{"name": "tool-1.0.0.zip", "browser_download_url": "http://example.com/tool.zip"}],
    }

def mock_boto3(
    service_name: str, region_name: str, aws_access_key_id: str, aws_secret_access_key: str
):
    """Mocks boto3.client."""
    return Mock_boto3_client()


class Mock_boto3_client:
    """Mock implementation of a boto3 client."""
    def __init__(self):
        self._get_caller_identity_response = {
            "UserId": "mock-user-id",
            "Account": "mock-account-id",
            "Arn": "arn:aws:iam::mock-account-id:user/mock-user",
        }

    def get_caller_identity(self) -> Dict[str, Any]:
        return self._get_caller_identity_response

    def describe_services(self, cluster: str, services: List[str]) -> Dict[str, Any]:
        """Mocks describe_services for ECS."""
        if not services:
            return {"services": [], "failures": []}

        service_name = services[0]
        if "issue" in service_name:
            return {
                "services": [],
                "failures": [
                    {
                        "arn": f"arn:aws:ecs:us-east-1:123456789012:service/{service_name}",
                        "reason": "MISSING",
                    }
                ],
            }

        return {
            "services": [
                {
                    "serviceArn": f"arn:aws:ecs:us-east-1:123456789012:service/{service_name}",
                    "serviceName": service_name,
                    "loadBalancers": [
                        {
                            "targetGroupArn": "arn:aws:elasticloadbalancing:us-east-1:123456789012:targetgroup/my-targets/1234567890123456",
                            "containerName": "my-app",
                            "containerPort": 80,
                        }
                    ],
                }
            ],
            "failures": [],
        }

    def describe_target_groups(self, TargetGroupArns: List[str]) -> Dict[str, Any]:
        """Mocks describe_target_groups for ELB."""
        return {
            "TargetGroups": [
                {
                    "TargetGroupArn": TargetGroupArns[0],
                    "LoadBalancerArns": [
                        "arn:aws:elasticloadbalancing:us-east-1:123456789012:loadbalancer/app/my-load-balancer/50dc6c495c0c9188"
                    ],
                }
            ]
        }

    def describe_load_balancers(self, LoadBalancerArns: List[str]) -> Dict[str, Any]:
        """Mocks describe_load_balancers for ELB."""
        return {
            "LoadBalancers": [
                {
                    "LoadBalancerArn": LoadBalancerArns[0],
                    "DNSName": "my-load-balancer-1234567890.us-east-1.elb.amazonaws.com",
                }
            ]
        }
