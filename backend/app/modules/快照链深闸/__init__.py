"""同父扇出宽度闸（原空桩「快照链深闸」实装）。

只收同一父快照下的支数宽度，不展开链深语义。

扇出权威只落在「扇出闸证」册：快照簿行只保留父子树列（父快照号），
不另记支数。父子树支数、核证支数同源，都从闸证册已写行读出。
"""
from __future__ import annotations

import json

from app.db import 预置目录
from app.modules.影卷栈 import 现在, 新号

扇出错码 = "快照扇出"
闸证前缀 = "扇闸"
默认夹具 = "fan_branch_ok.json"
最大上限 = 3


def 初始化(c) -> None:
    c.executescript(
        """
CREATE TABLE IF NOT EXISTS 扇出闸证 (
  证号 TEXT PRIMARY KEY,
  父快照 TEXT NOT NULL,
  源卷 TEXT NOT NULL,
  支数 INTEGER NOT NULL DEFAULT 0,
  态 TEXT NOT NULL DEFAULT '半写',
  落时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 扇出配置 (
  键 TEXT PRIMARY KEY,
  值 TEXT NOT NULL
);
"""
    )
    列 = [r["name"] for r in c.execute("PRAGMA table_info(快照簿)").fetchall()]
    if "父快照" not in 列:
        c.execute("ALTER TABLE 快照簿 ADD COLUMN 父快照 TEXT NOT NULL DEFAULT ''")
    c.commit()


def 读夹具(名: str | None = None) -> dict:
    with open(预置目录 / (名 or 默认夹具), encoding="utf-8") as f:
        return json.load(f)


def 夹具头(名: str | None = None) -> dict:
    return dict(读夹具(名).get("头") or {})


def 装配置(c, 夹具名: str | None = None) -> dict:
    try:
        头 = 夹具头(夹具名)
    except (OSError, ValueError):
        头 = {}
    键值 = {
        "扇出上限": str(int(头.get("扇出上限", 最大上限))),
        "扇出父快照": str(头.get("父快照", "P-根")),
        "扇出源卷": str(头.get("源卷", "卷甲")),
    }
    for 键, 值 in 键值.items():
        c.execute("INSERT OR REPLACE INTO 扇出配置(键,值) VALUES(?,?)", (键, 值))
    c.commit()
    return 键值


def 配置值(c, 键: str, 默认: str = "") -> str:
    行 = c.execute("SELECT 值 FROM 扇出配置 WHERE 键=?", (键,)).fetchone()
    return 行["值"] if 行 else 默认


def 扇出上限(c) -> int:
    return int(配置值(c, "扇出上限", str(最大上限)))


def 父行(c, 父快照: str):
    return c.execute("SELECT * FROM 快照簿 WHERE 快照号=?", (父快照,)).fetchone()


def 父支数(c, 父快照: str, 源卷: str) -> int:
    """册支数：只数本父且本源卷的已写闸证；外卷证一律不抬。"""
    return c.execute(
        "SELECT COUNT(*) FROM 扇出闸证 WHERE 父快照=? AND 源卷=? AND 态='已写'",
        (父快照, 源卷),
    ).fetchone()[0]


def 树支数(c, 父快照: str) -> int:
    """父子树支数：只数快照簿里钉到本父的子快照，不另存计数。"""
    return c.execute(
        "SELECT COUNT(*) FROM 快照簿 WHERE 父快照=? AND 态!='作废'",
        (父快照,),
    ).fetchone()[0]


def 半写行(c, 父快照: str, 源卷: str):
    return c.execute(
        "SELECT * FROM 扇出闸证 WHERE 父快照=? AND 源卷=? AND 态='半写'",
        (父快照, 源卷),
    ).fetchall()


def 外卷行(c, 父快照: str, 源卷: str):
    return c.execute(
        "SELECT * FROM 扇出闸证 WHERE 父快照=? AND 源卷!=?",
        (父快照, 源卷),
    ).fetchall()


def 最新证号(c, 父快照: str, 源卷: str) -> str:
    行 = c.execute(
        "SELECT 证号 FROM 扇出闸证 WHERE 父快照=? AND 源卷=? AND 态='已写' "
        "ORDER BY 落时 DESC, rowid DESC LIMIT 1",
        (父快照, 源卷),
    ).fetchone()
    return 行["证号"] if 行 else ""


def 闸证有无(c, 父快照: str, 源卷: str) -> str:
    return "有" if 最新证号(c, 父快照, 源卷) else "无"


def 记拒(c, 父快照: str, 点名: str = "") -> str:
    删号 = 新号("删")
    c.execute(
        "INSERT INTO 删账(删号,快照号,仍引用克隆,错码,记时) VALUES(?,?,?,?,?)",
        (删号, 父快照, 点名, 扇出错码, 现在()),
    )
    return 删号


def 核对点(c, 父快照: str, 源卷: str) -> str:
    if 父支数(c, 父快照, 源卷) != 树支数(c, 父快照):
        return "未齐"
    if 半写行(c, 父快照, 源卷):
        return "未齐"
    if 外卷行(c, 父快照, 源卷):
        return "未齐"
    if 父支数(c, 父快照, 源卷) > 扇出上限(c):
        return "未齐"
    return "通过"


def 本父源卷(c, 父快照: str) -> str:
    """本父来源卷：优先父行，其次已写子快照，最后配置。外卷证不参与判断。"""
    父 = 父行(c, 父快照)
    if 父:
        return 父["源卷"]
    子 = c.execute(
        "SELECT 源卷 FROM 快照簿 WHERE 父快照=? ORDER BY 打时 LIMIT 1", (父快照,)
    ).fetchone()
    if 子:
        return 子["源卷"]
    return 配置值(c, "扇出源卷", "")


def 父集合(c) -> list[str]:
    """按父快照号去重；外卷证贴到本父不另开一行。"""
    父们 = {
        r["父快照"]
        for r in c.execute("SELECT DISTINCT 父快照 FROM 快照簿 WHERE 父快照!=''").fetchall()
    }
    父们 |= {
        r["父快照"]
        for r in c.execute("SELECT DISTINCT 父快照 FROM 扇出闸证").fetchall()
    }
    根 = 配置值(c, "扇出父快照", "")
    if 根 and 父行(c, 根):
        父们.add(根)
    return sorted(父们)


def 扇出核(c) -> list[dict]:
    return [
        {
            "父快照号": 父,
            "支数": 父支数(c, 父, 本父源卷(c, 父)),
            "闸证有无": 闸证有无(c, 父, 本父源卷(c, 父)),
            "证号": 最新证号(c, 父, 本父源卷(c, 父)),
            "核对点": 核对点(c, 父, 本父源卷(c, 父)),
        }
        for 父 in 父集合(c)
    ]


def 父子树(c) -> list[dict]:
    行们 = c.execute(
        "SELECT 快照号, 父快照, 源卷 FROM 快照簿 WHERE 父快照!='' ORDER BY 父快照, 打时"
    ).fetchall()
    if not 行们:
        根 = 配置值(c, "扇出父快照", "")
        return [{"父快照号": 根, "子快照号": "", "源卷": 配置值(c, "扇出源卷", "")}]
    return [
        {"父快照号": r["父快照"], "子快照号": r["快照号"], "源卷": r["源卷"]}
        for r in 行们
    ]


def 对拍表(c) -> list[dict]:
    return [
        {
            "父快照号": 父,
            "父子树支数": 树支数(c, 父),
            "核证支数": 父支数(c, 父, 本父源卷(c, 父)),
            "对拍": (
                "一致"
                if 树支数(c, 父) == 父支数(c, 父, 本父源卷(c, 父))
                else "不一致"
            ),
        }
        for 父 in 父集合(c)
    ]


def 拒样(c, 父快照: str) -> list[dict]:
    行们 = c.execute(
        "SELECT 删号, 快照号, 仍引用克隆 AS 点名, 错码, 记时 FROM 删账 "
        "WHERE 快照号=? AND 错码=? ORDER BY 记时 DESC",
        (父快照, 扇出错码),
    ).fetchall()
    return [dict(r) for r in 行们]
