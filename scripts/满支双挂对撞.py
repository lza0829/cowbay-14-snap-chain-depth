"""满支双挂对撞：两路真实线程在同一父快照的最后一格上对撞。

要求：只许一支成功；另一路必须回固定错码「快照扇出」。
单人连点属于串行，不构成本脚本的对撞条件。
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="扇出对撞-"))
os.environ.setdefault("预置目录", str(ROOT / "fixtures"))

from app import seed  # noqa: E402
from app.db import 连接  # noqa: E402
from app.modules.快照链深闸.挂支 import 挂支, 挂支拒  # noqa: E402
from app.modules.快照链深闸.夹具 import 装夹具  # noqa: E402
from app.modules.快照链深闸 import 扇出核, 对拍表  # noqa: E402


def 主() -> int:
    夹具 = os.environ.get("扇出对撞夹具", "fan_branch_ok.json")
    父快照 = os.environ.get("扇出对撞父", "P-根")

    seed.初始化库()
    c = 连接()
    try:
        装夹具(c, 夹具)
    finally:
        c.close()

    with 连接() as c0:
        上限 = int(
            c0.execute("SELECT 值 FROM 扇出配置 WHERE 键='扇出上限'").fetchone()["值"]
        )
        现有 = c0.execute(
            "SELECT COUNT(*) FROM 扇出闸证 WHERE 父快照=? AND 态='已写'", (父快照,)
        ).fetchone()[0]
    起满 = 现有 >= 上限
    # 让父快照先挂到「差一格满」，两路才有可争的最后一格
    for _ in range(现有, 上限 - 1):
        with 连接() as cc:
            挂支(cc, 父快照)

    门 = threading.Barrier(2)
    结果: dict[int, dict] = {}

    def 一路(i: int) -> None:
        c = 连接()
        try:
            门.wait(timeout=5)
            try:
                结果[i] = {"ok": True, **挂支(c, 父快照)}
            except 挂支拒 as e:
                结果[i] = {"ok": False, "点名": e.点名, "错码": str(e)}
            except Exception as e:  # noqa: BLE001
                结果[i] = {"ok": False, "点名": type(e).__name__, "错码": str(e)}
        finally:
            c.close()

    线们 = [threading.Thread(target=一路, args=(i,)) for i in (0, 1)]
    for t in 线们:
        t.start()
    for t in 线们:
        t.join()

    成 = [r for r in 结果.values() if r["ok"]]
    拒 = [r for r in 结果.values() if not r["ok"]]

    with 连接() as c:
        支 = 扇出核(c)
        拍 = 对拍表(c)

    print(f"夹具={夹具} 父={父快照} 上限={上限}")
    for i, r in 结果.items():
        print(f"  路{i}: {'成' if r['ok'] else '拒'} {r.get('错码','')} {r.get('点名','')}")
    print(f"成 {len(成)} 支 / 拒 {len(拒)} 路")
    print(f"核证: {支}")
    print(f"对拍: {拍}")

    if 起满:
        # 满支夹具：最后一格早已占满，两路都该被拒，且支数不动
        if 成 or len(拒) != 2:
            print("双挂只许一支成：满支起手却出现成支")
            return 1
        if any(r.get("错码") != "快照扇出" for r in 拒):
            print("双挂只许一支成：拒绝路错码不符")
            return 1
        if any(r["支数"] != 上限 for r in 支):
            print("双挂只许一支成：满支支数被抬")
            return 1
    else:
        # 差一格起手：两路争最后一格，只许一支成
        if len(成) != 1 or len(拒) != 1:
            print("双挂只许一支成：失败")
            return 1
        if 拒[0].get("错码") != "快照扇出":
            print("双挂只许一支成：拒绝路错码不符")
            return 1
    if not all(r["对拍"] == "一致" for r in 拍):
        print("双挂只许一支成：册树不同源")
        return 1
    if 支 and 支[0]["支数"] > 上限:
        print("双挂只许一支成：支数越过上限")
        return 1
    print("双挂只许一支成：通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
