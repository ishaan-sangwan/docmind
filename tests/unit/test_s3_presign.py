from urllib.parse import parse_qs, urlparse

import pytest

from docmind.config.settings import settings
from packages.storage.factory import get_service


@pytest.mark.parametrize("region", [None, "ap-south-1"])
def test_upload_url_leaves_content_type_unsigned(monkeypatch, region):
    monkeypatch.setattr(settings, "S3STORAGEURL", "http://localhost:8333")
    monkeypatch.setattr(settings, "AWS_ACCESS_KEY_ID", "key")
    monkeypatch.setattr(settings, "AWS_SECRET_ACCESS_KEY", "secret")
    monkeypatch.setattr(settings, "AWS_REGION", region)

    url, _key = get_service().upload_file_bytes("a.pdf", "bucket")

    # Browsers send a Content-Type of their own, so signing it breaks uploads.
    query = parse_qs(urlparse(url).query)
    assert query["X-Amz-Algorithm"] == ["AWS4-HMAC-SHA256"]
    assert query["X-Amz-SignedHeaders"] == ["host"]
