import { useMemo, useState } from "react";
import { api, download, type Explanation, type Mode, type Overview, type Run } from "./api";
import { Missed } from "./portals";
import { day, Notice, num, Section, useAction, useLoad } from "./ui";
import { Lab } from "./lab";

const TABS = [["match", "Ghép cặp"], ["data", "Dữ liệu"], ["dorm", "Ký túc xá"], ["mates", "Bạn cùng phòng"],
  ["diversity", "Tỷ lệ ngành"], ["lab", "Từng bước"]] as const;

export function AdminPortal() {
  const [tab, setTab] = useState<string>("match");
  const { data, note, reload } = useLoad<Overview>("/admin/overview");
  if (!data) return <Notice note={note} />;
  return (
    <>
      <nav className="tabs" aria-label="Chức năng">
        {TABS.map(([id, name]) => (
          <button key={id} aria-current={tab === id ? "page" : undefined} onClick={() => setTab(id)}>{name}</button>
        ))}
      </nav>
      {tab === "match" && <Matching data={data} reload={reload} />}
      {tab === "data" && <Data data={data} reload={reload} />}
      {tab === "dorm" && <Dormitory />}
      {tab === "mates" && <Roommates />}
      {tab === "diversity" && <Diversity data={data} />}
      {tab === "lab" && <Lab />}
    </>
  );
}

const COLUMNS: { key: keyof Mode["metrics"]; name: string; digits: number; best: "max" | "min" }[] = [
  { key: "matched", name: "Số cặp", digits: 0, best: "max" },
  { key: "utility", name: "Tổng lợi ích", digits: 0, best: "max" },
  { key: "blocking", name: "Cặp chặn", digits: 0, best: "min" },
  { key: "student_rank", name: "Hạng TB, sinh viên", digits: 2, best: "min" },
  { key: "position_rank", name: "Hạng TB, doanh nghiệp", digits: 2, best: "min" },
  { key: "first_choice", name: "Được nguyện vọng 1", digits: 0, best: "max" },
];

function Matching({ data, reload }: { data: Overview; reload: () => Promise<void> }) {
  const [alpha, setAlpha] = useState(data.run?.alpha ?? 0.5);
  const [modeId, setModeId] = useState("stable");
  const [picked, setPicked] = useState<number | null>(null);
  const [why, setWhy] = useState<Explanation | null>(null);
  const act = useAction();
  const run = data.run;
  const mode = run?.modes.find((m) => m.id === modeId);
  const show = (id: number, m = modeId) => act.run(async () => {
    setPicked(id);
    setWhy(await api<Explanation>(`/admin/explain?mode=${m}&student=${id}`));
  });
  const choose = (m: string) => { setModeId(m); if (picked !== null) void show(picked, m); };
  return (
    <>
      <Section title="So sánh các chế độ ghép cặp"
        lead={run ? `Chạy lúc ${day(run.created)}. Bấm một hàng để xem chi tiết.` : "Chưa có kết quả nào."}
        action={<>
  <label className="slider">Trọng số phía sinh viên: {num(alpha, 1)}
    <input type="range" min={0} max={1} step={0.1} value={alpha} onChange={(e) => setAlpha(+e.target.value)} />
  </label>

  <button disabled={act.busy} onClick={() => {
    if (!window.confirm("Bạn có chắc muốn reset kết quả ghép cặp? Dữ liệu đăng ký và nguyện vọng sẽ được giữ nguyên.")) return;
    act.run(async () => {
      await api("/admin/reset-results", "POST");
      setPicked(null);
      setWhy(null);
      await reload();
      return "Đã reset kết quả ghép cặp thành công!";
    });
  }}>
    Reset kết quả
  </button>

  <button className="primary" disabled={act.busy} onClick={() => act.run(async () => {
    await api<Run>("/admin/run", "POST", { alpha });
    setPicked(null);
    setWhy(null);
    await reload();
    })}>Chạy ghép cặp</button>
        </>}>
        <Notice note={act.note} />
        {run && (
          <div className="scroll"><table>
            <thead><tr><th>Chế độ</th>{COLUMNS.map((c) => <th key={c.key} className="n">{c.name}</th>)}</tr></thead>
            <tbody>{run.modes.map((m) => (
              <tr key={m.id} className={m.id === modeId ? "on" : ""} onClick={() => choose(m.id)}>
                <td><button className="link" aria-pressed={m.id === modeId}>{m.name}</button>
                  {data.published === m.id && <span className="tag">Đã công bố</span>}</td>
                {COLUMNS.map((c) => {
                  const all = run.modes.map((x) => x.metrics[c.key]);
                  const top = c.best === "max" ? Math.max(...all) : Math.min(...all);
                  return <td key={c.key} className={`n${Math.abs(m.metrics[c.key] - top) < 1e-9 ? " best" : ""}`}>{num(m.metrics[c.key], c.digits)}</td>;
                })}
              </tr>
            ))}</tbody>
          </table></div>
        )}
      </Section>
      {mode && (
        <Section title={mode.name}
          lead={mode.blocking.length === 0
            ? "Không có cặp chặn: không ai có thể cùng một doanh nghiệp tự ý đổi mà cả hai cùng lợi."
            : `${mode.blocking.length} cặp chặn (nét đứt đỏ): sinh viên và doanh nghiệp đó cùng muốn bỏ kết quả này.`}
          action={<>
            <button onClick={() => act.run(async () => { await download(`/admin/export?mode=${mode.id}`, `ghep-cap-${mode.id}.csv`); })}>Tải CSV</button>
            <button disabled={act.busy} onClick={() => act.run(async () => {
              await api("/admin/publish", "POST", { mode: mode.id }); await reload(); return "Đã công bố. Sinh viên và doanh nghiệp xem được kết quả này.";
            })}>Công bố kết quả này</button>
          </>}>
          <div className="graph-wrap">
            <Bipartite data={data} mode={mode} picked={picked} onPick={show} />
            <aside className="why" aria-live="polite">
              {why ? <>
                <h3>{why.student}</h3>
                <p className="big">{why.result ? <>{why.result.title}<small>{why.result.company}, nguyện vọng {why.result.wish}</small></> : <>Chưa được ghép<small>Không vị trí nào trong danh sách còn chỗ</small></>}</p>
                <h3>Nguyện vọng cao hơn</h3><Missed data={why} />
              </> : <p className="empty">Chọn một sinh viên trên hình để xem vì sao bạn ấy nhận kết quả này.</p>}
            </aside>
          </div>
        </Section>
      )}
    </>
  );
}

/** Đồ thị hai phía. Sinh viên được xếp theo vị trí nhận để các cạnh ít cắt nhau. */
function Bipartite({ data, mode, picked, onPick }: { data: Overview; mode: Mode; picked: number | null; onPick: (id: number) => void }) {
  const W = 720, L = 190, R = 500, row = 24;
  const { sy, py, H } = useMemo(() => {
    const order = new Map(data.positions.map((p, i) => [p.id, i]));
    const key = (id: number) => order.get(mode.assigned[id]) ?? 1e9;
    const students = [...data.students].sort((a, b) => key(a.id) - key(b.id) || a.id - b.id);
    const H = Math.max(students.length * row, data.positions.length * 40) + 16;
    return {
      H, sy: new Map(students.map((s, i) => [s.id, 20 + (i * (H - 40)) / Math.max(1, students.length - 1)])),
      py: new Map(data.positions.map((p, i) => [p.id, 26 + (i * (H - 52)) / Math.max(1, data.positions.length - 1)])),
    };
  }, [data, mode]);
  const used = (p: number) => Object.values(mode.assigned).filter((x) => x === p).length;
  const curve = (s: number, p: number) => {
    const a = sy.get(s), b = py.get(p);
    if (a === undefined || b === undefined) return "";
    return `M${L} ${a}C${(L + R) / 2} ${a} ${(L + R) / 2} ${b} ${R} ${b}`;
  };
  return (
    <svg className={picked === null ? "graph" : "graph focus"} viewBox={`0 0 ${W} ${H}`} role="group" aria-label="Đồ thị ghép cặp giữa sinh viên và vị trí">
      {mode.blocking.map(([s, p]) => <path key={`b${s}-${p}`} className={`edge block${s === picked ? " on" : ""}`} d={curve(s, p)} />)}
      {Object.entries(mode.assigned).map(([s, p]) => <path key={s} className={`edge${+s === picked ? " on" : ""}`} d={curve(+s, p)} />)}
      {data.students.map((s) => (
        <g key={s.id} className={`node s${s.id === picked ? " on" : ""}${mode.assigned[s.id] ? "" : " free"}`} tabIndex={0} role="button"
          aria-label={`${s.name}, ${mode.assigned[s.id] ? "đã ghép" : "chưa ghép"}`} transform={`translate(0 ${sy.get(s.id)})`}
          onClick={() => onPick(s.id)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(s.id); } }}>
          <rect x={0} y={-row / 2} width={L + 10} height={row} fill="transparent" />
          <text x={L - 14} textAnchor="end" dy=".35em">{s.name}</text><circle cx={L} r={5.5} />
        </g>
      ))}
      {data.positions.map((p) => (
        <g key={p.id} className="node p" transform={`translate(0 ${py.get(p.id)})`}>
          <circle cx={R} r={7} /><text x={R + 16} dy="-.1em">{p.title}</text>
          <text x={R + 16} dy="1.15em" className="sub">{p.company}, {used(p.id)}/{p.quota} chỗ</text>
        </g>
      ))}
    </svg>
  );
}

const FILES = [["students", "Sinh viên", "ma_sv,ho_ten,nganh,gioi_tinh"], ["positions", "Vị trí", "ma_vt,doanh_nghiep,ten_vi_tri,chi_tieu"],
  ["student_prefs", "Nguyện vọng của sinh viên", "ma_sv,thu_tu,ma_vt"], ["position_prefs", "Xếp hạng của doanh nghiệp", "ma_vt,thu_tu,ma_sv"]];

function Data({ data, reload }: { data: Overview; reload: () => Promise<void> }) {
  const [deadline, setDeadline] = useState(data.deadline.slice(0, 16));
  const act = useAction();
  const title = new Map(data.positions.map((p) => [p.id, p.code]));
  const missing = data.students.filter((s) => s.choices.length === 0).length;
  return (
    <>
      <Section title="Hạn chót nhập nguyện vọng" lead="Sau thời điểm này sinh viên và doanh nghiệp chỉ còn xem được."
        action={<><input type="datetime-local" aria-label="Hạn chót" value={deadline} onChange={(e) => setDeadline(e.target.value)} />
          <button disabled={act.busy || !deadline} onClick={() => act.run(async () => { await api("/admin/deadline", "PUT", { deadline }); await reload(); return "Đã đổi hạn chót."; })}>Đổi hạn</button></>}>
        <Notice note={act.note} />
      </Section>
      <Section title="Nhập từ tệp CSV" lead="Tệp có lỗi sẽ không được ghi dòng nào. Mã đã có thì được cập nhật.">
        <div className="files">{FILES.map(([kind, name, head]) => (
          <label key={kind} className="file"><b>{name}</b><code>{head}</code>
            <input type="file" accept=".csv,text/csv" disabled={act.busy} onChange={(e) => {
              const f = e.target.files?.[0]; const box = e.target;
              if (f) void act.run(async () => {
                const body = new FormData(); body.append("file", f); box.value = "";
                const r = await api<{ rows: number }>(`/admin/import/${kind}`, "POST", body);
                await reload(); return `Đã nhập ${r.rows} dòng ${name.toLowerCase()}.`;
              });
            }} /></label>
        ))}</div>
      </Section>
      <Section title={`${data.students.length} sinh viên, ${data.positions.length} vị trí`}
        lead={missing ? `${missing} sinh viên chưa nhập nguyện vọng.` : "Mọi sinh viên đã nhập nguyện vọng."}>
        <div className="scroll"><table><thead><tr><th>Mã</th><th>Họ tên</th><th>Ngành</th><th>Giới tính</th><th>Nguyện vọng</th></tr></thead>
          <tbody>{data.students.map((s) => <tr key={s.id}><td>{s.code}</td><td>{s.name}</td><td>{s.major}</td><td>{s.gender}</td>
            <td>{s.choices.map((c) => title.get(c)).join(" › ") || "Chưa nhập"}</td></tr>)}</tbody></table></div>
      </Section>
    </>
  );
}

interface DormData {
  satisfied: number; upper: number; certified: boolean; total: number; unplaced: string[];
  rooms: { name: string; gender: string; capacity: number; people: { name: string; wishes: { name: string; ok: boolean }[] }[] }[];
}

function Dormitory() {
  const [d, setD] = useState<DormData | null>(null);
  const act = useAction();
  return (
    <Section title="Phân phòng ký túc xá" lead="Đúng giới tính, không vượt sức chứa, rồi đáp ứng nhiều nguyện vọng ở cùng nhất có thể."
      action={<button className="primary" disabled={act.busy} onClick={() => act.run(async () => setD(await api("/admin/dormitory", "POST")))}>{act.busy ? "Đang tính…" : "Phân phòng"}</button>}>
      <Notice note={act.note} />
      {d && <>
        <p className="verdict">Đáp ứng <b>{d.satisfied}/{d.total}</b> nguyện vọng. {d.certified
          ? "Đã chứng nhận tối ưu: không cách xếp nào đáp ứng được nhiều hơn."
          : `Chưa chứng nhận tối ưu: cận trên là ${d.upper}.`}{d.unplaced.length > 0 && ` Thiếu chỗ cho: ${d.unplaced.join(", ")}.`}</p>
        <div className="rooms">{d.rooms.map((r) => (
          <div key={r.name} className="room"><h3>{r.name}<small>{r.gender}, {r.people.length}/{r.capacity}</small></h3>
            <ul>{r.people.map((p) => <li key={p.name}><b>{p.name}</b><small>{p.wishes.length === 0 ? "Không có nguyện vọng" : p.wishes.map((w, i) => (
              <span key={w.name} className={w.ok ? "yes" : "no"}>{i > 0 && ", "}{w.ok ? "✓" : "✗"} {w.name}</span>))}</small></li>)}</ul></div>
        ))}</div></>}
    </Section>
  );
}

interface MatesData {
  stable: boolean; count: number; blocking: string[][]; pairs: string[][]; single: string[]; odd: string[][];
  prefs: { name: string; ranking: string[] }[];
}

function Cycle({ names }: { names: string[] }) {
  const c = 150, r = 88, at = (i: number) => {
    const a = (2 * Math.PI * i) / names.length - Math.PI / 2;
    return [c + r * Math.cos(a), c + r * Math.sin(a)];
  };
  return (
    <svg viewBox="0 0 300 300" className="cycle" role="img" aria-label={`Chu trình lẻ: ${names.join(" thích ")}`}>
      <defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 10 5 0 10z" /></marker></defs>
      {names.map((n, i) => {
        const [x1, y1] = at(i), [x2, y2] = at((i + 1) % names.length);
        const len = Math.hypot(x2 - x1, y2 - y1), dx = ((x2 - x1) / len) * 16, dy = ((y2 - y1) / len) * 16;
        return <line key={n} x1={x1 + dx} y1={y1 + dy} x2={x2 - dx} y2={y2 - dy} markerEnd="url(#tip)" />;
      })}
      {names.map((n, i) => { const [x, y] = at(i); return <g key={n}><circle cx={x} cy={y} r={11} /><text x={x} y={y > c ? y + 28 : y - 18} textAnchor="middle">{n}</text></g>; })}
    </svg>
  );
}

function Roommates() {
  const [d, setD] = useState<MatesData | null>(null);
  const act = useAction();
  return (
    <Section title="Ghép phòng đôi theo ưu tiên lẫn nhau" lead="Dùng thuật toán Irving cho các sinh viên đã xếp hạng bạn cùng phòng."
      action={<button className="primary" disabled={act.busy} onClick={() => act.run(async () => setD(await api("/admin/roommates", "POST")))}>Ghép phòng đôi</button>}>
      <Notice note={act.note} />
      {d && <>
        <p className={d.stable ? "verdict" : "verdict warn"}>{d.stable ? "Tồn tại cách ghép ổn định, thể hiện bên dưới."
          : `Không tồn tại cách ghép ổn định. Phương án đề xuất có ${d.count} cặp chặn.`}</p>
        <div className="mates">
          <div><h3>{d.stable ? "Các phòng" : "Phương án đề xuất"}</h3>
            <ul className="pairs">{d.pairs.map((p) => <li key={p[0]}>{p[0]}<i />{p[1]}</li>)}</ul>
            {d.single.length > 0 && <p>Chưa có bạn cùng phòng: {d.single.join(", ")}.</p>}
            {d.blocking.length > 0 && <><h3>Cặp chặn còn lại</h3><ul className="plain">{d.blocking.map((b) => <li key={b.join()}>{b[0]} và {b[1]} cùng muốn đổi sang ở với nhau.</li>)}</ul></>}
          </div>
          {d.odd.length > 0 && <div><h3>Cấu trúc gây bất ổn</h3>
            <p>Mỗi người trong vòng thích người kế tiếp hơn người đứng trước. Số người là lẻ nên luôn có người bị bỏ ra và kéo người khác đổi theo.</p>
            {d.odd.map((o) => <Cycle key={o.join()} names={o} />)}</div>}
        </div>
        <h3>Danh sách ưu tiên đã dùng</h3>
        <div className="scroll"><table><tbody>{d.prefs.map((p) => <tr key={p.name}><th>{p.name}</th><td>{p.ranking.join(" › ")}</td></tr>)}</tbody></table></div>
      </>}
    </Section>
  );
}

interface DiversityData {
  violations: { company: string; major: string; ratio: number; have: number; total: number }[]; status: string;
  lower: number; upper: number | null; gap: number | null; metrics?: Mode["metrics"]; before?: Mode["metrics"]; blocking?: string[][];
}

function Diversity({ data }: { data: Overview }) {
  const companies = [...new Map(data.positions.map((p) => [p.company_id, p.company]))];
  const majors = [...new Set(data.students.map((s) => s.major))].sort();
  const [rules, setRules] = useState([{ company: companies[0]?.[0] ?? 0, major: majors[0] ?? "", ratio: 0.5 }]);
  const [keep, setKeep] = useState(true);
  const [d, setD] = useState<DiversityData | null>(null);
  const act = useAction();
  const set = (i: number, patch: Partial<(typeof rules)[number]>) => setRules(rules.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  return (
    <Section title="Tỷ lệ tối thiểu theo ngành" lead="Kiểm tra kết quả ổn định có đạt tỷ lệ không; nếu không, tìm cách ghép đạt tỷ lệ với ít cặp chặn nhất."
      action={<button className="primary" disabled={act.busy || rules.length === 0} onClick={() => act.run(async () => setD(await api("/admin/diversity", "POST", { rules, keep_size: keep })))}>{act.busy ? "Đang giải…" : "Kiểm tra và giải"}</button>}>
      <Notice note={act.note} />
      <div className="rules">{rules.map((r, i) => (
        <div key={i} className="rule">
          <select aria-label="Doanh nghiệp" value={r.company} onChange={(e) => set(i, { company: +e.target.value })}>{companies.map(([id, n]) => <option key={id} value={id}>{n}</option>)}</select>
          nhận ít nhất <input aria-label="Tỷ lệ phần trăm" type="number" min={0} max={100} value={Math.round(r.ratio * 100)} onChange={(e) => set(i, { ratio: Math.min(100, Math.max(0, +e.target.value)) / 100 })} />% ngành
          <select aria-label="Ngành" value={r.major} onChange={(e) => set(i, { major: e.target.value })}>{majors.map((m) => <option key={m}>{m}</option>)}</select>
          <button className="icon" aria-label="Bỏ ràng buộc" onClick={() => setRules(rules.filter((_, j) => j !== i))}>×</button>
        </div>))}
        <button onClick={() => setRules([...rules, { company: companies[0][0], major: majors[0], ratio: 0.5 }])}>Thêm ràng buộc</button>
        <label className="check"><input type="checkbox" checked={keep} onChange={(e) => setKeep(e.target.checked)} /> Giữ số sinh viên được ghép không ít hơn kết quả ổn định</label>
      </div>
      {d && <>
        {d.violations.length === 0 ? <p className="verdict">Kết quả ổn định hiện tại đã đạt mọi tỷ lệ.</p>
          : <p className="verdict warn">Kết quả ổn định vi phạm: {d.violations.map((v) => `${v.company} có ${v.have}/${v.total} người ngành ${v.major}, cần ${num(v.ratio * 100)}%`).join("; ")}.</p>}
        {d.status === "infeasible" && <p>Không có cách ghép nào đạt mọi ràng buộc. Hãy giảm tỷ lệ hoặc bỏ yêu cầu giữ số người được ghép.</p>}
        {d.status === "timeout" && <p>Hết thời gian mà chưa tìm được cách ghép. Hãy bớt ràng buộc rồi thử lại.</p>}
        {d.metrics && d.before && <>
          <p>{d.status === "optimal" ? `Số cặp chặn ít nhất là ${d.upper}, đã chứng nhận tối ưu. ${d.upper ? "Vì số này lớn hơn 0 nên không có cách ghép nào vừa ổn định vừa đạt tỷ lệ." : "Có cách ghép vừa ổn định vừa đạt tỷ lệ."}`
            : `Tìm được cách ghép có ${d.upper} cặp chặn; cận dưới là ${d.lower}.`}</p>
          <div className="scroll"><table><thead><tr><th></th>{COLUMNS.map((c) => <th key={c.key} className="n">{c.name}</th>)}</tr></thead><tbody>
            {([["Ổn định, không ràng buộc", d.before], ["Đạt tỷ lệ ngành", d.metrics]] as const).map(([n, m]) => <tr key={n}><td>{n}</td>{COLUMNS.map((c) => <td key={c.key} className="n">{num(m[c.key], c.digits)}</td>)}</tr>)}
          </tbody></table></div>
          {d.blocking && d.blocking.length > 0 && <><h3>Cặp chặn phải chấp nhận</h3><ul className="plain">{d.blocking.map((b) => <li key={b.join()}>{b[0]} và {b[1]}</li>)}</ul></>}
        </>}
      </>}
    </Section>
  );
}
