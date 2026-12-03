"""满支再挂须红：满支瞬间两路挂支只许一支成，另一支回固定错码；撕证后须红。"""
import os
import subprocess
import sys
from pathlib import Path

import pytest


def 装满(client, 夹具="fan_branch_full.json"):
    r = client.post("/扇出装夹具", json={"夹具名": 夹具})
    assert r.status_code == 200, r.text
    return r.json()


def 核(client, 父):
    rows = client.get("/扇出核").json()
    return next((r for r in rows if r["父快照号"] == 父), None)


def test_满支挂支必拒(client, 父):
    info = 装满(client)
    assert info["已挂支数"] == 3
    assert info["上限"] == 3
    assert 核(client, 父)["支数"] == 3
    assert 核(client, 父)["核对点"] == "通过"

    r = client.post("/挂支", json={"父快照号": 父})
    assert r.status_code == 200
    体 = r.json()
    assert 体["ok"] is False
    assert 体["错码"] == "快照扇出"
    assert 体["支数"] == 3
    assert 体["证号"] == ""

    assert 核(client, 父)["支数"] == 3
    assert 树支数(client, 父) == 3
    拒 = client.get("/扇出拒样", params={"父快照号": 父}).json()
    assert 拒 and 拒[-1]["点名"] == "满支"
    assert 拒[-1]["错码"] == "快照扇出"


def 树支数(client, 父):
    return sum(
        1
        for r in client.get("/父子树").json()
        if r["父快照号"] == 父 and r["子快照号"]
    )


def test_撕掉扇出闸证后再挂须红(client, 父):
    装满(client)
    已写 = 核(client, 父)
    证号 = 已写["证号"]
    client.post("/扇出撕证", json={"证号": 证号})

    after = 核(client, 父)
    assert after["核对点"] == "未齐"
    assert 树支数(client, 父) == 3  # 子快照仍在树里，证却少一支

    r = client.post("/挂支", json={"父快照号": 父})
    体 = r.json()
    assert 体["ok"] is False
    assert 体["错码"] == "快照扇出"
    assert 体["点名"] == "缺证"
    assert 体["支数"] == 2  # 册里少一支证，不按树补绿
    assert 树支数(client, 父) == 3


def test_撕证后拒样按父快照号可下(client, 父):
    装满(client)
    证号 = 核(client, 父)["证号"]
    client.post("/扇出撕证", json={"证号": 证号})
    client.post("/挂支", json={"父快照号": 父})
    r = client.get("/扇出拒样下载", params={"父快照号": 父})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    体 = r.text.strip().splitlines()
    assert 体[0] == "删号,快照号,点名,错码,记时"
    assert all(行.split(",")[1] == 父 for 行 in 体[1:])


def test_双挂对撞只许一支成(client, 父):
    """两路挂支对撞到满支瞬间：只一支成，另一支固定错码，册与树各记一支。"""
    装满(client)
    before = 核(client, 父)["支数"]

    # 满支时连续两路对撞
    一 = client.post("/挂支", json={"父快照号": 父}).json()
    二 = client.post("/挂支", json={"父快照号": 父}).json()
    assert 一["ok"] is False and 二["ok"] is False
    assert 一["错码"] == 二["错码"] == "快照扇出"
    assert 核(client, 父)["支数"] == before
    assert 树支数(client, 父) == before


def test_满支双挂对撞脚本(client, 父):
    脚本 = Path(__file__).resolve().parent.parent.parent / "scripts" / "满支双挂对撞.py"
    assert 脚本.exists()
    环境 = dict(os.environ)
    # 对撞要争最后一格：用未满夹具起步，脚本自己挂到差一格
    环境["扇出对撞夹具"] = "fan_branch_ok.json"
    环境["扇出对撞父"] = 父
    出 = subprocess.run(
        [sys.executable, str(脚本)],
        capture_output=True,
        text=True,
        env=环境,
        cwd=str(脚本.parent.parent / "backend"),
    )
    assert 出.returncode == 0, 出.stdout + 出.stderr
    assert "双挂只许一支成：通过" in 出.stdout
