from __future__ import annotations

import gzip
import os
from pathlib import Path

import boto3
from botocore.exceptions import ClientError


def put_raw_private(root: Path, sha256: str, raw_bytes: bytes) -> str:
    """Persist gzipped raw HTML privately (R2 S3 API if configured, else local raw/)."""
    gz_bytes = gzip.compress(raw_bytes, compresslevel=6, mtime=0)
    bucket = os.environ.get("R2_BUCKET")
    endpoint = os.environ.get("R2_ENDPOINT")
    access_key = os.environ.get("R2_ACCESS_KEY_ID")
    secret_key = os.environ.get("R2_SECRET_ACCESS_KEY")

    if bucket and endpoint and access_key and secret_key:
        key = f"raw/{sha256}.html.gz"
        s3 = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name="auto",
        )
        try:
            s3.head_object(Bucket=bucket, Key=key)
        except ClientError:
            s3.put_object(
                Bucket=bucket,
                Key=key,
                Body=gz_bytes,
                ContentType="text/html; charset=utf-8",
                ContentEncoding="gzip",
            )
        return f"r2://{bucket}/{key}"

    raw_dir = root / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    target = raw_dir / f"{sha256}.html.gz"
    if not target.exists():
        target.write_bytes(gz_bytes)
    return str(target)
