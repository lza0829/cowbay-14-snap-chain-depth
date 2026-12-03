"""同父扇出宽度闸·穿透（影卷栈联动点）。

影卷核加「扇出」同源列；演示清台一并清扇出册。挂支只走本包挂支.py。
"""
from __future__ import annotations

from app.modules.快照链深闸 import 初始化 as 扇出初始化
from app.modules.快照链深闸 import 扇出核, 装配置


def 接初(c) -> None:
    """主链初始化后追加扇出表与父子树列。"""
    扇出初始化(c)
    if not c.execute("SELECT COUNT(*) FROM 扇出配置").fetchone()[0]:
        装配置(c)


def 清台(c) -> None:
    # 只清闸证册；扇出配置（上限/父快照）保留，清台后仍可复挂
    c.execute("DELETE FROM 扇出闸证")


def 核字段(c) -> dict:
    return {"扇出": 扇出核(c)}
