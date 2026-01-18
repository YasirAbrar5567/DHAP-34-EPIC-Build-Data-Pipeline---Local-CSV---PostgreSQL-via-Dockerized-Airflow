
import pytest
from unittest.mock import patch

from .github_helpers import resource_to_github_path, mock_boto3

def test_resource_to_github_path():
    """Tests the resource_to_github_path function."""
    assert resource_to_github_path("aws.ec2.instance") == "docs/source/aws/resources/ec2.rst"
    assert resource_to_github_path("aws.s3.bucket") == "docs/source/aws/resources/s3.rst"
    assert resource_to_github_path("invalid.resource") is None

@patch("boto3.client", new=mock_boto3)
def test_mock_boto3():
    """Tests that the mock_boto3 function can be used to patch boto3.client."""
    import boto3
    client = boto3.client("ecs", region_name="us-east-1")
    response = client.get_caller_identity()
    assert response["Account"] == "mock-account-id"
