import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { get, post } from "../api.js";

export default function 影卷核() {
  const [核, set核] = useState(null);
  const [扇, set扇] = useState([]);
  const [对拍, set对拍] = useState([]);
  const [错, set错] = useState("");
  const [参数] = useSearchParams();
  const 聚焦 = 参数.get("父") || "";

  const 刷 = async () => {
    set错("");
    set核(await get("/影卷核"));
    set扇(await get("/扇出核"));
    set对拍(await get("/扇出对拍"));
  };
  useEffect(() => {
    刷().catch((e) => set错(String(e)));
  }, []);
  const 清残 = async () => {
    try {
      set错("");
      await post("/扇出清残", { 父快照号: 聚焦 || undefined });
      await 刷();
    } catch (e) {
      set错(String(e));
    }
  };

  return (
    <div className="卡">
      <h2>影卷核</h2>
      <p>卷 / 层 / 快照引用 / 克隆 / 回滚封印，以及扇出支数同票核对。</p>
      {错 && <p className="错">{错}</p>}
      <div className="钮行">
        <button onClick={() => 刷().catch((e) => set错(String(e)))}>刷新</button>
        <button onClick={清残}>清残（半写）</button>
      </div>
      {核 && (
        <div className="格">
          {Object.entries(核)
            .filter(([, v]) => typeof v !== "object")
            .map(([k, v]) => (
              <div className="项" key={k}>
                {k}
                <b>{v}</b>
              </div>
            ))}
        </div>
      )}
      <h2 style={{ marginTop: 18 }}>扇出核证</h2>
      <p>父快照号 / 支数 / 闸证有无 / 核对点；支数与父子树同源。</p>
      {扇.length ? (
        <div className="表壳">
          <table>
            <thead>
              <tr>
                <th>父快照号</th>
                <th>支数</th>
                <th>闸证有无</th>
                <th>证号</th>
                <th>核对点</th>
              </tr>
            </thead>
            <tbody>
              {扇.map((r) => (
                <tr
                  key={r.父快照号}
                  className={r.父快照号 === 聚焦 ? "焦" : ""}
                  style={r.父快照号 === 聚焦 ? { background: "#f3e0d4" } : undefined}
                >
                  <td>{r.父快照号}</td>
                  <td>{r.支数}</td>
                  <td>{r.闸证有无}</td>
                  <td>{r.证号 || "—"}</td>
                  <td>{r.核对点}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="空">暂无扇出</p>
      )}
      <h2 style={{ marginTop: 18 }}>父子树支数对拍</h2>
      {对拍.length ? (
        <div className="表壳">
          <table>
            <thead>
              <tr>
                <th>父快照号</th>
                <th>父子树支数</th>
                <th>核证支数</th>
                <th>对拍</th>
              </tr>
            </thead>
            <tbody>
              {对拍.map((r) => (
                <tr key={r.父快照号}>
                  <td>{r.父快照号}</td>
                  <td>{r.父子树支数}</td>
                  <td>{r.核证支数}</td>
                  <td>{r.对拍}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="空">暂无对拍</p>
      )}
    </div>
  );
}
