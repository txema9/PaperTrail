from datetime import datetime, timedelta, timezone

import pytest

boto3 = pytest.importorskip("boto3")
pytest.importorskip("moto")
from moto import mock_aws

from papertrail.aws_adapters import DynamoDBDocumentRepository, S3DocumentStore
from papertrail.documents import DocumentValidationError
from papertrail.models import DocumentCategory, DocumentStatus


@pytest.fixture
def aws_region():
    return "us-east-1"


@pytest.fixture
def aws_dynamodb_repository(aws_region):
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name=aws_region)
        dynamodb.create_table(
            TableName="papertrail-records",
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
        yield DynamoDBDocumentRepository("papertrail-records", dynamodb)


def test_s3_store_downloads_object_and_honors_size_limit(tmp_path, aws_region):
    with mock_aws():
        client = boto3.client("s3", region_name=aws_region)
        client.create_bucket(Bucket="papertrail-incoming")
        client.put_object(Bucket="papertrail-incoming", Key="incoming/note.txt", Body=b"local")
        store = S3DocumentStore(client)
        target = tmp_path / "downloaded.txt"

        result = store.download_to_path(
            "papertrail-incoming", "incoming/note.txt", target, max_size_bytes=5
        )

        assert result == target
        assert target.read_bytes() == b"local"

        with pytest.raises(DocumentValidationError, match="supera el límite"):
            store.download_to_path(
                "papertrail-incoming", "incoming/note.txt", target, max_size_bytes=4
            )


def test_dynamodb_repository_saves_event_once_and_queries_content(aws_dynamodb_repository):
    repository = aws_dynamodb_repository
    original = repository.record_attempt(
        event_id="bucket/incoming/note.txt#v1",
        name="note.txt",
        extension=".txt",
        size_bytes=5,
        sha256="abc123",
        category=DocumentCategory.TEXT,
        status=DocumentStatus.PROCESSED,
    )
    replay = repository.record_attempt(
        event_id="bucket/incoming/note.txt#v1",
        name="different-name.txt",
        extension=".txt",
        status=DocumentStatus.REJECTED,
    )
    second_event = repository.record_attempt(
        event_id="bucket/incoming/copy.txt#v1",
        name="copy.txt",
        extension=".txt",
        size_bytes=5,
        sha256="abc123",
        category=DocumentCategory.TEXT,
        status=DocumentStatus.DUPLICATE,
        message=f"Contenido ya registrado en el evento {original.id}.",
    )

    assert replay == original
    assert repository.get_by_event_id(original.id) == original
    assert repository.find_processed_by_sha256("abc123") == original
    assert second_event.status is DocumentStatus.DUPLICATE
    assert {row.status for row in repository.list_history()} == {
        DocumentStatus.DUPLICATE,
        DocumentStatus.PROCESSED,
    }
    assert repository.list_history(since=datetime.now(timezone.utc) + timedelta(days=1)) == []


def test_dynamodb_repository_stores_rejected_attempt_without_a_content_hash(
    aws_dynamodb_repository,
):
    repository = aws_dynamodb_repository

    record = repository.record_attempt(
        event_id="bucket/incoming/bad.csv#v1",
        name="bad.csv",
        extension=".csv",
        status=DocumentStatus.REJECTED,
        message="Extensión no permitida.",
    )

    assert record.sha256 is None
    assert repository.get_by_event_id(record.id) == record
    assert repository.list_history()[0] == record
