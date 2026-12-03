import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("数据目录", str(Path(__file__).resolve().parent / "_testdata"))
os.environ.setdefault(
    "预置目录", str(Path(__file__).resolve().parent.parent.parent / "fixtures")
)

from app.main import app  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    import app.db as dbmod
    from app import seed

    monkeypatch.setenv("数据目录", str(tmp_path))
    dbmod.数据目录 = Path(tmp_path)
    dbmod.库路径 = Path(tmp_path) / "影卷.db"
    seed.初始化库()
    return TestClient(app)


@pytest.fixture()
def 父():
    return "P-根"
