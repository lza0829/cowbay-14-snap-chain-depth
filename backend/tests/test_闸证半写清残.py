"""闸证半写清残：半写未清时再挂须红；清残后支数停在挂前水位、可再挂。"""
import pytest


def 装(client, 夹具="fan_branch_ok.json"):
    r = client.post("/扇出装夹具", json={"夹具名": 夹具})
    assert r.status_code == 200, r.text
    return r.json()


def 核(client, 父):
    return next(
        (r for r in client.get("/扇出核").json() if r["父快照号"] == 父), None
    )


def test_闸证半写拉起后禁假支绿(client, 父):
    装(client)
    client.post("/挂支", json={"父快照号": 父})
    挂前 = 核(client, 父)["支数"]
    assert 挂前 == 1

    半 = client.post("/扇出留半写", json={"父快照号": 父}).json()
    assert 半["态"] == "半写"
    assert 半["支数"] == 挂前  # 支数停在挂前水位

    证 = 核(client, 父)
    assert 证["核对点"] == "未齐"

    r = client.post("/挂支", json={"父快照号": 父}).json()
    assert r["ok"] is False
    assert r["错码"] == "快照扇出"
    assert r["点名"] == "半写未清"
    assert r["支数"] == 挂前


def test_闸证半写清残单独可点(client, 父):
    装(client)
    client.post("/扇出留半写", json={"父快照号": 父}).json()
    assert 核(client, 父)["核对点"] == "未齐"

    清 = client.post("/扇出清残", json={"父快照号": 父}).json()
    assert 清["清残数"] == 1
    assert 清["半写余"] == 0

    证 = 核(client, 父)
    assert 证["支数"] == 0  # 挂在半写前的水位，没被清残抬高
    assert 证["核对点"] == "通过"

    r = client.post("/挂支", json={"父快照号": 父}).json()
    assert r["ok"] is True
    assert r["支数"] == 1


def test_半写与未满挂支分键(client, 父):
    装(client)
    client.post("/挂支", json={"父快照号": 父})  # 未满挂支袋：绿
    client.post("/扇出留半写", json={"父快照号": 父})
    红 = client.post("/挂支", json={"父快照号": 父}).json()
    assert 红["ok"] is False and 红["点名"] == "半写未清"
    client.post("/扇出清残", json={"父快照号": 父})
    绿 = client.post("/挂支", json={"父快照号": 父}).json()
    assert 绿["ok"] is True and 绿["支数"] == 2


def test_外卷证不抬本父支数(client, 父):
    装(client)
    client.post("/挂支", json={"父快照号": 父})
    本 = 核(client, 父)["支数"]
    外 = client.post(
        "/扇出留外卷", json={"父快照号": 父, "外源卷": "卷乙"}
    ).json()
    assert 外["本父支数"] == 本
    证 = 核(client, 父)
    assert 证["支数"] == 本  # 外卷证贴到本父，不抬支数
    assert 证["核对点"] == "未齐"


def test_外卷串抬失败闭并点名(client, 父):
    装(client)
    client.post("/扇出留外卷", json={"父快照号": 父, "外源卷": "卷乙"})
    r = client.post("/挂支", json={"父快照号": 父}).json()
    assert r["ok"] is False
    assert r["错码"] == "快照扇出"
    assert r["点名"] == "外卷串父"
    assert r["支数"] == 0
    拒 = client.get("/扇出拒样", params={"父快照号": 父}).json()
    点名们 = [x["点名"] for x in 拒]
    assert "外卷:卷乙" in 点名们
    对拍 = client.get("/扇出对拍").json()
    assert 对拍[0]["对拍"] == "一致"


def test_挂支与打根快照交错不抬宽(client, 父):
    装(client)
    client.post("/挂支", json={"父快照号": 父})
    # 交错：再打一张根快照，然后回挂原父
    client.post("/演示快照", json={"卷号": "卷甲"})
    r = client.post("/挂支", json={"父快照号": 父}).json()
    assert r["ok"] is True
    assert 核(client, 父)["支数"] == 2
    assert 核(client, 父)["核对点"] == "通过"
