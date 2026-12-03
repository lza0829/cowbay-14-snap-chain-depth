import React, { useEffect, useState } from "react";
import { get } from "../api.js";
import Table from "../Table.jsx";

export default function COW层叠() {
  const [rows, setRows] = useState([]);
  const [对拍, set对拍] = useState([]);
  const [错, set错] = useState("");
  const 刷 = async () => {
    set错("");
    setRows(await get("/cow层叠"));
    set对拍(await get("/扇出对拍"));
  };
  useEffect(() => {
    刷().catch((e) => set错(String(e)));
  }, []);

  return (
    <div className="卡">
      <h2>COW层叠</h2>
      <p>层叠旁听：每支子快照落一层，父子树支数与核证支数须同源。</p>
      {错 && <p className="错">{错}</p>}
      <div className="钮行">
        <button onClick={() => 刷().catch((e) => set错(String(e)))}>刷新</button>
      </div>
      <Table rows={rows} />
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
