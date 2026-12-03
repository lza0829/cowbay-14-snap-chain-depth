from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db import 连接
from app.modules import 影卷栈

api = APIRouter()


def 行(r):
    return dict(r) if r is not None else None


@api.get("/健康")
def 健康():
    return {"ok": True, "服务": "影卷"}


@api.get("/总览")
def 总览():
    c = 连接()
    try:
        return 影卷栈.总览(c)
    finally:
        c.close()


@api.get("/空桩")
def 空桩列表():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 空桩 ORDER BY 名").fetchall()]
    c.close()
    return rows


@api.get("/卷册")
def 列卷():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 卷册 ORDER BY 入册时, 卷号").fetchall()]
    c.close()
    return rows


@api.get("/快照簿")
def 列快照():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 快照簿 ORDER BY 打时 DESC").fetchall()]
    c.close()
    return rows


@api.get("/cow层叠")
def 列层():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM cow层叠 ORDER BY 序").fetchall()]
    c.close()
    return rows


@api.get("/克隆册")
def 列克隆():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 克隆册 ORDER BY 启时 DESC").fetchall()]
    c.close()
    return rows


@api.get("/回滚点")
def 列回滚():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 回滚点 ORDER BY 落时 DESC").fetchall()]
    c.close()
    return rows


@api.get("/删账")
def 列删账():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 删账 ORDER BY 记时 DESC").fetchall()]
    c.close()
    return rows


@api.get("/影卷核")
def 核():
    c = 连接()
    try:
        return 影卷栈.影卷核(c)
    finally:
        c.close()


@api.post("/演示清台")
def 清台():
    c = 连接()
    try:
        return 影卷栈.演示清台(c)
    finally:
        c.close()


class 快照体(BaseModel):
    卷号: str = "卷甲"


@api.post("/演示快照")
def 打快照(body: 快照体):
    c = 连接()
    try:
        return 影卷栈.演示快照(c, body.卷号)
    except 影卷栈.影卷异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 克隆体(BaseModel):
    快照号: str


@api.post("/自快照克隆")
def 克隆(body: 克隆体):
    c = 连接()
    try:
        return 影卷栈.自快照克隆(c, body.快照号)
    except 影卷栈.影卷异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 删体(BaseModel):
    快照号: str


@api.post("/强删快照")
def 强删(body: 删体):
    c = 连接()
    try:
        return 影卷栈.强删快照(c, body.快照号)
    except 影卷栈.影卷异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 回滚体(BaseModel):
    卷号: str
    目标快照: str


@api.post("/封印回滚点")
def 封印(body: 回滚体):
    c = 连接()
    try:
        return 影卷栈.封印回滚点(c, body.卷号, body.目标快照)
    except 影卷栈.影卷异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


# ---- 同父扇出宽度闸 -------------------------------------------------------

from app.modules.快照链深闸 import 扇出核, 父子树, 对拍表, 读夹具
from app.modules.快照链深闸.挂支 import 挂支, 挂支拒, 清残, 撕证, 留半写, 留外卷
from app.modules.快照链深闸.夹具 import 装夹具


@api.get("/扇出核")
def 扇出核证():
    c = 连接()
    try:
        return 扇出核(c)
    finally:
        c.close()


@api.get("/父子树")
def 父子树列():
    c = 连接()
    try:
        return 父子树(c)
    finally:
        c.close()


@api.get("/扇出对拍")
def 扇出对拍():
    c = 连接()
    try:
        return 对拍表(c)
    finally:
        c.close()


class 挂支体(BaseModel):
    父快照号: str
    源卷: str | None = None


def _拒包(e: 挂支拒, 支数: int, 父快照: str) -> dict:
    return {
        "ok": False,
        "父快照号": 父快照,
        "支数": 支数,
        "证号": "",
        "错码": "快照扇出",
        "点名": e.点名,
    }


@api.post("/挂支")
def 挂支路由(body: 挂支体):
    c = 连接()
    try:
        支 = 挂支(c, body.父快照号, body.源卷)
        return {"ok": True, **支}
    except 挂支拒 as e:
        from app.modules.快照链深闸 import 父支数, 本父源卷

        源 = 本父源卷(c, body.父快照号)
        return _拒包(e, 父支数(c, body.父快照号, 源), body.父快照号)
    except 影卷栈.影卷异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 清残体(BaseModel):
    父快照号: str | None = None
    源卷: str | None = None


@api.post("/扇出清残")
def 扇出清残(body: 清残体):
    c = 连接()
    try:
        return 清残(c, body.父快照号, body.源卷)
    finally:
        c.close()


class 撕证体(BaseModel):
    证号: str


@api.post("/扇出撕证")
def 扇出撕证(body: 撕证体):
    c = 连接()
    try:
        return 撕证(c, body.证号)
    finally:
        c.close()


class 夹具体(BaseModel):
    夹具名: str = "fan_branch_ok.json"


@api.post("/扇出装夹具")
def 扇出装夹具(body: 夹具体):
    c = 连接()
    try:
        return 装夹具(c, body.夹具名)
    finally:
        c.close()


class 半写体(BaseModel):
    父快照号: str
    源卷: str | None = None


@api.post("/扇出留半写")
def 扇出留半写(body: 半写体):
    """会话拉起后禁假支绿的可复现入口：只落半写，支数停在挂前。"""
    c = 连接()
    try:
        return 留半写(c, body.父快照号, body.源卷)
    except 影卷栈.影卷异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 外卷体(BaseModel):
    父快照号: str
    外源卷: str


@api.post("/扇出留外卷")
def 扇出留外卷(body: 外卷体):
    c = 连接()
    try:
        return 留外卷(c, body.父快照号, body.外源卷)
    except 影卷栈.影卷异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


from fastapi import Query
from fastapi.responses import Response

from app.modules.快照链深闸 import 拒样


@api.get("/扇出拒样")
def 扇出拒样(父快照号: str = Query(...)):
    c = 连接()
    try:
        return 拒样(c, 父快照号)
    finally:
        c.close()


@api.get("/扇出拒样下载")
def 扇出拒样下载(父快照号: str = Query(...)):
    """按父快照号过滤拒行样张，直接下载 CSV。"""
    c = 连接()
    try:
        行们 = 拒样(c, 父快照号)
    finally:
        c.close()
    列 = ("删号", "快照号", "点名", "错码", "记时")
    线 = [",".join(列)]
    for r in 行们:
        线.append(",".join(str(r.get(k, "")).replace(",", "，") for k in 列))
    体 = "\n".join(线) + "\n"
    return Response(
        content=体.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="fan_reject.csv"'},
    )


@api.get("/扇出对拍下载")
def 扇出对拍下载():
    """父子树支数对拍表单独交：CSV 下载。"""
    c = 连接()
    try:
        行们 = 对拍表(c)
    finally:
        c.close()
    列 = ("父快照号", "父子树支数", "核证支数", "对拍")
    线 = [",".join(列)]
    for r in 行们:
        线.append(",".join(str(r.get(k, "")).replace(",", "，") for k in 列))
    return Response(
        content=("\n".join(线) + "\n").encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="fan_tree_match.csv"'},
    )
