"""Demo S3 -> Lambda -> DynamoDB con Moto, sin contenedores ni credenciales."""

import boto3
from moto import mock_aws
from urllib.parse import quote_plus

from .aws_adapters import DynamoDBDocumentRepository, S3DocumentStore
from .lambda_handler import lambda_handler

_REGION = "us-east-1"
_BUCKET = "papertrail-local-demo"
_TABLE = "papertrail-local-records"


def _create_table(dynamodb):
    return dynamodb.create_table(
        TableName=_TABLE,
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


def _event(key, version_id):
    return {
        "eventSource": "aws:s3",
        "eventName": "ObjectCreated:Put",
        "s3": {
            "bucket": {"name": _BUCKET},
            "object": {
                "key": quote_plus(key, safe="/"),
                "versionId": version_id,
                "sequencer": "00000000000000000001",
            },
        },
    }


def main() -> int:
    with mock_aws():
        s3 = boto3.client("s3", region_name=_REGION)
        s3.create_bucket(Bucket=_BUCKET)
        s3.put_bucket_versioning(
            Bucket=_BUCKET,
            VersioningConfiguration={"Status": "Enabled"},
        )
        note = s3.put_object(
            Bucket=_BUCKET,
            Key="incoming/nota.txt",
            Body=b"contenido de ejemplo para PaperTrail",
        )
        copy = s3.put_object(
            Bucket=_BUCKET,
            Key="incoming/nota-copia.txt",
            Body=b"contenido de ejemplo para PaperTrail",
        )
        rejected = s3.put_object(
            Bucket=_BUCKET,
            Key="incoming/nota.csv",
            Body=b"tipo no permitido",
        )

        dynamodb = boto3.resource("dynamodb", region_name=_REGION)
        table = _create_table(dynamodb)
        repository = DynamoDBDocumentRepository(_TABLE, dynamodb)
        result = lambda_handler(
            {
                "Records": [
                    _event("incoming/nota.txt", note["VersionId"]),
                    _event("incoming/nota-copia.txt", copy["VersionId"]),
                    _event("incoming/nota.csv", rejected["VersionId"]),
                    _event("incoming/nota.txt", note["VersionId"]),
                ]
            },
            None,
            s3_store=S3DocumentStore(s3),
            repository=repository,
        )
        table.wait_until_exists()
        for item in result["results"]:
            print(f"[{item['status']}] {item['name']}")
            if item["replayed"]:
                print("  Evento repetido: se reutiliza el registro anterior.")
            if item.get("message"):
                print(f"  Motivo: {item['message']}")
        print(f"Intentos distintos: {len(repository.list_history())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
