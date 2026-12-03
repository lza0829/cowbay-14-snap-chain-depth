"""同父扇出宽度闸·改动面（挂支路由与清残）。

扇出权威只落在扇出闸证册：父快照行只落父子树列（父快照号），不写支数。
挂支在 BEGIN IMMEDIATE 写锁里先核后写，保证同一父宽度不被并发穿透。
"""
from __future__ import annotations

import uuid

from app.modules.快照链深闸 import (
    半写行,
    外卷行,
    父行,
    父支数,
    扇出上限,
    扇出错码,
    树支数,
    本父源卷,
    记拒,
    闸证前缀,
)
from app.modules.影卷栈 import 影卷异常, 现在, 新号


def _占位(c, 父快照: str, 源卷: str, 态: str, 支数: int = 0) -> str:
    证号 = f"{闸证前缀}-{uuid.uuid4().hex[:10]}"
    c.execute(
        "INSERT INTO 扇出闸证(证号,父快照,源卷,支数,态,落时) VALUES(?,?,?,?,?,?)",
        (证号, 父快照, 源卷, 支数, 态, 现在()),
    )
    return 证号


def _写子(c, 父快照: str, 源卷: str) -> str:
    """落一支子快照与对应 COW 层，并把父快照号回填进父子树列。"""
    子号 = 新号("快")
    代 = (
        c.execute("SELECT COALESCE(MAX(层代),0)+1 FROM 快照簿 WHERE 源卷=?", (源卷,))
        .fetchone()[0]
    )
    摘要 = f"cow:{源卷}:{父快照[-6:]}"
    c.execute(
        "INSERT INTO 快照簿(快照号,源卷,层代,态,引用数,摘要,打时,父快照) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (子号, 源卷, 代, "活", 0, 摘要, 现在(), 父快照),
    )
    父层 = c.execute(
        "SELECT 层号 FROM cow层叠 WHERE 快照号=? ORDER BY 序 DESC LIMIT 1", (父快照,)
    ).fetchone()
    序 = c.execute("SELECT COALESCE(MAX(序),0)+1 FROM cow层叠").fetchone()[0]
    c.execute(
        "INSERT INTO cow层叠(层号,快照号,父层,序,摘要,落时) VALUES(?,?,?,?,?,?)",
        (新号("层"), 子号, 父层["层号"] if 父层 else "", 序, 摘要, 现在()),
    )
    return 子号


class 挂支拒(影卷异常):
    """满支/串证等拒绝；回包固定错码「快照扇出」。"""

    def __init__(self, 点名: str = ""):
        super().__init__(扇出错码)
        self.点名 = 点名


def _核点(c, 父快照: str, 源卷: str) -> str:
    """锁内复核，返回拒绝点名；空串表示可挂。"""
    if 半写行(c, 父快照, 源卷):
        return "半写未清"
    if 外卷行(c, 父快照, 源卷):
        return "外卷串父"
    if 树支数(c, 父快照) != 父支数(c, 父快照, 源卷):
        return "缺证"
    if 父支数(c, 父快照, 源卷) >= 扇出上限(c):
        return "满支"
    return ""


def _切开外卷(c, 父快照: str, 源卷: str) -> int:
    """外卷证贴到本父：逐条切走，绝不抬本父支数。只由显式清外卷调用。"""
    异 = c.execute(
        "SELECT 证号, 源卷 FROM 扇出闸证 WHERE 父快照=? AND 源卷!=?",
        (父快照, 源卷),
    ).fetchall()
    for r in 异:
        c.execute("DELETE FROM 扇出闸证 WHERE 证号=?", (r["证号"],))
        记拒(c, 父快照, 点名=f"外卷:{r['源卷']}")
    return len(异)


def 挂支(c, 父快照: str, 源卷: str | None = None) -> dict:
    """同一父快照下挂一支子快照。"""
    父 = 父行(c, 父快照)
    if not 父:
        raise 影卷异常("父快照不存在")
    源 = 源卷 or 父["源卷"]
    if 父["态"] == "作废":
        raise 影卷异常("作废父快照不可挂支")
    if 源 != 父["源卷"]:
        记拒(c, 父快照, 点名=源)
        c.commit()
        raise 挂支拒(点名=源)

    try:
        c.execute("BEGIN IMMEDIATE")
    except Exception:
        c.rollback()
        raise
    点名 = _核点(c, 父快照, 源)
    if 点名 == "外卷串父":
        # 贴到本父的外卷证切开（逐条记删账点名），本父支数不动，本次挂支失败闭
        _切开外卷(c, 父快照, 源)
        c.commit()
        raise 挂支拒(点名="外卷串父")
    if 点名:
        c.rollback()
        记拒(c, 父快照, 点名=点名)
        c.commit()
        raise 挂支拒(点名=点名)

    支 = 父支数(c, 父快照, 源) + 1
    证号 = _占位(c, 父快照, 源, "已写", 支)
    子号 = _写子(c, 父快照, 源)
    c.commit()
    return {
        "父快照号": 父快照,
        "支数": 支,
        "证号": 证号,
        "子快照号": 子号,
        "错码": "",
    }


def 清残(c, 父快照: str | None = None, 源卷: str | None = None) -> dict:
    """单独可点的清残：只删半写闸证，支数停在挂前水位。"""
    if 父快照:
        源 = 源卷 or 本父源卷(c, 父快照)
        残 = c.execute(
            "SELECT 证号 FROM 扇出闸证 WHERE 父快照=? AND 源卷=? AND 态='半写'",
            (父快照, 源),
        ).fetchall()
    else:
        残 = c.execute("SELECT 证号 FROM 扇出闸证 WHERE 态='半写'").fetchall()
    for r in 残:
        c.execute("DELETE FROM 扇出闸证 WHERE 证号=?", (r["证号"],))
    c.commit()
    return {"清残数": len(残), "半写余": 0}


def 留半写(c, 父快照: str, 源卷: str | None = None) -> dict:
    """模拟会话在补写前中断：只落半写证，不插子快照，支数停在挂前水位。"""
    父 = 父行(c, 父快照)
    if not 父:
        raise 影卷异常("父快照不存在")
    源 = 源卷 or 父["源卷"]
    证号 = _占位(c, 父快照, 源, "半写", 0)
    c.commit()
    return {"证号": 证号, "态": "半写", "支数": 父支数(c, 父快照, 源)}


def 留外卷(c, 父快照: str, 外源卷: str) -> dict:
    """模拟外卷闸证串到本父：只落一条外卷已写证，本父支数不得被抬。"""
    父 = 父行(c, 父快照)
    if not 父:
        raise 影卷异常("父快照不存在")
    证号 = _占位(c, 父快照, 外源卷, "已写", 1)
    c.commit()
    return {"证号": 证号, "外源卷": 外源卷, "本父支数": 父支数(c, 父快照, 父["源卷"])}


def 撕证(c, 证号: str) -> dict:
    """测试用：撕掉一支已写闸证而子快照仍在树里，制造缺证。"""
    c.execute("DELETE FROM 扇出闸证 WHERE 证号=?", (证号,))
    c.commit()
    return {"撕": 证号}
