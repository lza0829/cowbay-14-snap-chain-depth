"""未满挂支须绿：每挂一支都读到闸证，支数加一，父子树与核证同源。"""
import pytest


def 装(client, 夹具="fan_branch_ok.json"):
    r = client.post("/扇出装夹具", json={"夹具名": 夹具})
    assert r.status_code == 200, r.text
    return r.json()


def 核(client, 父):
    rows = client.get("/扇出核").json()
    return next((r for r in rows if r["父快照号"] == 父), None)


def 树支数(client, 父):
    rows = client.get("/父子树").json()
    return sum(1 for r in rows if r["父快照号"] == 父 and r["子快照号"])


def test_未满挂支绿且证可读(client, 父):
    info = 装(client)
    assert info["父快照号"] == 父
    assert info["上限"] == 3
    assert info["已挂支数"] == 0

    for 期望 in (1, 2, 3):
        r = client.post("/挂支", json={"父快照号": 父})
        assert r.status_code == 200, r.text
        体 = r.json()
        assert 体["ok"] is True
        assert 体["错码"] == ""
        assert 体["支数"] == 期望
        assert 体["证号"].startswith("扇闸")
        assert 体["子快照号"]

        证 = 核(client, 父)
        assert 证["父快照号"] == 父
        assert 证["支数"] == 期望
        assert 证["闸证有无"] == "有"
        assert 证["核对点"] == "通过"
        assert 证["证号"] == 体["证号"]

        对拍 = client.get("/扇出对拍").json()
        行 = next(r for r in 对拍 if r["父快照号"] == 父)
        assert 行["父子树支数"] == 期望
        assert 行["核证支数"] == 期望
        assert 行["对拍"] == "一致"
        assert 树支数(client, 父) == 期望


def test_父子树支数与核证同源(client, 父):
    装(client)
    client.post("/挂支", json={"父快照号": 父})
    证 = 核(client, 父)
    树 = client.get("/父子树").json()
    子们 = [r for r in 树 if r["父快照号"] == 父 and r["子快照号"]]
    assert len(子们) == 证["支数"] == 1
    assert client.get("/影卷核").json()["扇出"][0]["支数"] == 证["支数"]


def test_清台重装夹具后从零起(client, 父):
    装(client)
    client.post("/挂支", json={"父快照号": 父})
    assert 核(client, 父)["支数"] == 1
    装(client)
    assert 核(client, 父)["支数"] == 0
    assert 核(client, 父)["闸证有无"] == "无"
