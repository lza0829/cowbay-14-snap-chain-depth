"""同父扇出宽度闸·夹具装载。

把夹具头写进扇出配置，落 P-根 父快照行，并按「已挂支数」预挂若干支，
供测试分键：满支袋 / 未满挂袋。
"""
from __future__ import annotations

from app.modules.快照链深闸 import (
    读夹具,
    装配置,
    父支数,
    父行,
)
from app.modules.快照链深闸.挂支 import 挂支
from app.modules.影卷栈 import 现在, 新号, 演示清台


def 装夹具(c, 夹具名: str) -> dict:
    扇 = 读夹具(夹具名)
    头 = 扇.get("头") or {}
    根 = 扇.get("根") or {}
    父快照 = str(头.get("父快照", 根.get("快照号", "P-根")))
    源卷 = str(头.get("源卷", 根.get("源卷", "卷甲")))

    演示清台(c)  # 清台保留扇出配置，故随后立刻重写
    装配置(c, 夹具名)

    ts = 现在()
    if not c.execute("SELECT 1 FROM 卷册 WHERE 卷号=?", (源卷,)).fetchone():
        c.execute(
            "INSERT INTO 卷册(卷号,名,态,父快照,入册时) VALUES(?,?,?,?,?)",
            (源卷, "业务数据甲" if 源卷 == "卷甲" else "日志卷乙", "源", "", ts),
        )
    if not 父行(c, 父快照):
        层号 = 新号("层")
        c.execute(
            "INSERT INTO 快照簿(快照号,源卷,层代,态,引用数,摘要,打时,父快照) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (父快照, 源卷, 1, "活", 0, str(根.get("摘要", f"根快照 {父快照}")), ts, ""),
        )
        序 = c.execute("SELECT COALESCE(MAX(序),0)+1 FROM cow层叠").fetchone()[0]
        c.execute(
            "INSERT INTO cow层叠(层号,快照号,父层,序,摘要,落时) VALUES(?,?,?,?,?,?)",
            (层号, 父快照, "", 序, str(根.get("摘要", "")), ts),
        )
        c.commit()

    上限值 = int(头.get("扇出上限", 3))
    预挂 = min(int(扇.get("已挂支数", 0)), 上限值)
    while 父支数(c, 父快照, 源卷) < 预挂:
        挂支(c, 父快照, 源卷)
    return {
        "夹具": 夹具名,
        "父快照号": 父快照,
        "源卷": 源卷,
        "上限": 上限值,
        "已挂支数": 父支数(c, 父快照, 源卷),
    }
