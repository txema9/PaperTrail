import hashlib
from urllib.parse import quote_plus

import pytest

pytest.importorskip("boto3")
pytest.importorskip("moto")
import boto3
from moto import mock_aws

from papertrail.aws_adapters import DynamoDBDocumentRepository, S3DocumentStore
from papertrail.lambda_handler import lambda_handler
from papertrail.models import DocumentStatus


@pytest.fixture
def local_aws_services():
    with mock_aws():
        region = "us-east-1"
        s3_client = boto3.client("s3", region_name=region)
        bucket = "papertrail-handler-test"
        s3_client.create_bucket(Bucket=bucket)
        s3_client.put_bucket_versioning(
            Bucket=bucket,
            VersioningConfiguration={"Status": "Enabled"},
        )

        dynamodb = boto3.resource("dynamodb", region_name=region)
        dynamodb.create_table(
            TableName="papertrail-handler-records",
            KeySchema=[{"AttributeName": "event_id", "KeyType": "HASH"}],
            AttributeDefinitions=[
                {"AttributeName": "event_id", "AttributeType": "S"},
                {"AttributeName": "sha256", "AttributeType": "S"},
                {"AttributeName": "history_partition", "AttributeType": "S"},
                {"AttributeName": "history_sort_key", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "ContentHashIndex",
                    "KeySchema": [{"AttributeName": "sha256", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "HistoryIndex",
                    "KeySchema": [
                        {"AttributeName": "history_partition", "KeyType": "HASH"},
                        {"AttributeName": "history_sort_key", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        repository = DynamoDBDocumentRepository("papertrail-handler-records", dynamodb)
        yield s3_client, S3DocumentStore(s3_client), repository, bucket


def _s3_event(bucket, key, version_id):
    return {
        "eventSource": "aws:s3",
        "eventName": "ObjectCreated:Put",
        "s3": {
            "bucket": {"name": bucket},
            "object": {
                "key": quote_plus(key, safe="/"),
                "versionId": version_id,
                "sequencer": "00000000000000000001",
            },
        },
    }


def test_lambda_handler_processes_duplicates_and_event_replays(local_aws_services):
    client, store, repository, bucket = local_aws_services
    first = client.put_object(
        Bucket=bucket,
        Key="incoming/nota + uno.txt",
        Body=b"contenido igual",
    )
    second = client.put_object(
        Bucket=bucket,
        Key="incoming/copia.txt",
        Body=b"contenido igual",
    )
    records = [
        _s3_event(bucket, "incoming/nota + uno.txt", first["VersionId"]),
        _s3_event(bucket, "incoming/copia.txt", second["VersionId"]),
        _s3_event(bucket, "incoming/nota + uno.txt", first["VersionId"]),
    ]

    result = lambda_handler(
        {"Records": records},
        None,
        s3_store=store,
        repository=repository,
    )

    assert [row["status"] for row in result["results"]] == [
        DocumentStatus.PROCESSED.value,
        DocumentStatus.DUPLICATE.value,
        DocumentStatus.PROCESSED.value,
    ]
    assert result["results"][0]["name"] == "nota + uno.txt"
    assert result["results"][2]["replayed"] is True
    assert len(repository.list_history()) == 2


def test_lambda_handler_records_oversized_s3_object_as_rejected(local_aws_services):
    client, store, repository, bucket = local_aws_services
    uploaded = client.put_object(Bucket=bucket, Key="incoming/grande.txt", Body=b"12345")

    result = lambda_handler(
        {"Records": [_s3_event(bucket, "incoming/grande.txt", uploaded["VersionId"])]},
        None,
        s3_store=store,
        repository=repository,
        max_size_bytes=4,
    )

    assert result["results"][0]["status"] == DocumentStatus.REJECTED.value
    record = repository.list_history()[0]
    assert record.sha256 is None
    assert "supera el límite" in record.message


def test_lambda_handler_downloads_the_version_from_the_event(local_aws_services):
    client, store, repository, bucket = local_aws_services
    original = client.put_object(
        Bucket=bucket,
        Key="incoming/versionado.txt",
        Body=b"contenido de la primera version",
    )
    client.put_object(
        Bucket=bucket,
        Key="incoming/versionado.txt",
        Body=b"contenido de una version posterior",
    )

    result = lambda_handler(
        {"Records": [_s3_event(bucket, "incoming/versionado.txt", original["VersionId"])]},
        None,
        s3_store=store,
        repository=repository,
    )

    record = repository.list_history()[0]
    assert result["results"][0]["status"] == DocumentStatus.PROCESSED.value
    assert record.sha256 == hashlib.sha256(b"contenido de la primera version").hexdigest()


def test_lambda_handler_rejects_event_without_stable_identity(local_aws_services):
    _, store, repository, bucket = local_aws_services
    event_record = _s3_event(bucket, "incoming/nota.txt", "null")
    event_record["s3"]["object"].pop("sequencer")

    with pytest.raises(ValueError, match="versionId o sequencer"):
        lambda_handler(
            {"Records": [event_record]},
            None,
            s3_store=store,
            repository=repository,
        )


def test_local_only_mode_requires_both_service_endpoints(monkeypatch):
    monkeypatch.setenv("PAPERTRAIL_REQUIRE_LOCAL_ENDPOINTS", "true")
    monkeypatch.setenv("PAPERTRAIL_TABLE_NAME", "local-only-table")
    monkeypatch.delenv("PAPERTRAIL_S3_ENDPOINT_URL", raising=False)
    monkeypatch.delenv("PAPERTRAIL_DYNAMODB_ENDPOINT_URL", raising=False)

    with pytest.raises(ValueError, match="endpoints explícitos"):
        lambda_handler({"Records": [_s3_event("bucket", "incoming/file.txt", "v1")]}, None)
