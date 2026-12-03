import React, { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { get, post } from "../api.js";
import Table from "../Table.jsx";

export default function 快照簿() {
  const [rows, setRows] = useState([]);
  const [扇, set扇] = useState([]);
  const [错, set错] = useState("");
  const [参数] = useSearchParams();
  const 聚焦 = 参数.get("父") || "";

  const 刷 = async () => {
    set错("");
    setRows(await get("/快照簿"));
    set扇(await get("/扇出核"));
  };
  useEffect(() => {
    刷().catch((e) => set错(String(e)));
  }, []);

  const 父表 = useMemo(
    () => new Map(扇.map((r) => [r.父快照号, r])),
    [扇]
  );

  const 强删首条 = async () => {
    if (!rows[0]) return;
    try {
      set错("");
      await post("/强删快照", { 快照号: rows[0].快照号 });
      await 刷();
    } catch (e) {
      set错(String(e));
    }
  };

  const 挂支 = async (父) => {
    try {
      set错("");
      const r = await post("/挂支", { 父快照号: 父 });
      if (!r.ok) set错(`${r.错码}（${r.点名}）：支数停在 ${r.支数}`);
      await 刷();
    } catch (e) {
      set错(String(e));
    }
  };

  return (
    <div className="卡">
      <h2>快照簿</h2>
      <p>
        父子树列钉本父快照号；挂支成功可回核证读到支数与扇闸证号。
        仍被克隆引用时强删应失败并写删账。
      </p>
      {错 && <p className="错">{错}</p>}
      <div className="钮行">
        <button onClick={() => 刷().catch((e) => set错(String(e)))}>刷新</button>
        <button onClick={强删首条}>强删首行快照</button>
      </div>
      <Table rows={rows} />
      <h2 style={{ marginTop: 18 }}>同父扇出宽度</h2>
      <p>每父一行；挂支满上限即拒，回包固定错码。</p>
      {扇.length ? (
        <div className="表壳">
          <table>
            <thead>
              <tr>
                <th>父快照号</th>
                <th>支数</th>
                <th>闸证有无</th>
                <th>核对点</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              {扇.map((r) => (
                <tr
                  key={r.父快照号}
                  style={r.父快照号 === 聚焦 ? { background: "#f3e0d4" } : undefined}
                >
                  <td>
                    <Link to={`/影卷核?父=${encodeURIComponent(r.父快照号)}`}>
                      {r.父快照号}
                    </Link>
                  </td>
                  <td>{r.支数}</td>
                  <td>{r.闸证有无}</td>
                  <td>{r.核对点}</td>
                  <td>
                    <button onClick={() => 挂支(r.父快照号)}>挂支</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="空">暂无扇出</p>
      )}
      <h2 style={{ marginTop: 18 }}>父子树列</h2>
      <p>点父快照号进影卷核看支数。</p>
      {父表.size ? (
        <div className="表壳">
          <table>
            <thead>
              <tr>
                <th>父快照号</th>
                <th>子快照号</th>
                <th>源卷</th>
              </tr>
            </thead>
            <tbody>
              {rows
                .filter((r) => r.父快照)
                .map((r) => (
                  <tr key={r.快照号}>
                    <td>
                      <Link to={`/影卷核?父=${encodeURIComponent(r.父快照)}`}>
                        {r.父快照}
                      </Link>
                    </td>
                    <td>{r.快照号}</td>
                    <td>{r.源卷}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="空">暂无子快照</p>
      )}
    </div>
  );
}
