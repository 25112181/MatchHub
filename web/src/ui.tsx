import { useCallback, useEffect, useState, type ReactNode } from "react";
import { api, ApiError } from "./api";

export type Note = { ok: boolean; lines: string[] } | null;

export function Notice({ note }: { note: Note }) {
  if (!note) return null;
  return (
    <div className={note.ok ? "notice ok" : "notice bad"} role={note.ok ? "status" : "alert"}>
      {note.lines.map((l) => <p key={l}>{l}</p>)}
    </div>
  );
}

/** Chạy một thao tác, khóa nút khi đang chạy và đổi lỗi thành thông báo. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<Note>(null);
  const run = useCallback(async (work: () => Promise<string | void>) => {
    setBusy(true);
    setNote(null);
    try {
      const done = await work();
      if (done) setNote({ ok: true, lines: [done] });
    } catch (e) {
      setNote({ ok: false, lines: e instanceof ApiError ? e.lines : ["Có lỗi ngoài dự kiến. Hãy tải lại trang."] });
    } finally {
      setBusy(false);
    }
  }, []);
  return { busy, note, run };
}

export function useLoad<T>(path: string) {
  const [data, setData] = useState<T | null>(null);
  const [note, setNote] = useState<Note>(null);
  const reload = useCallback(async () => {
    try { setData(await api<T>(path)); setNote(null); }
    catch (e) { setNote({ ok: false, lines: e instanceof ApiError ? e.lines : ["Không đọc được dữ liệu."] }); }
  }, [path]);
  useEffect(() => { void reload(); }, [reload]);
  return { data, note, reload };
}

export function Section({ title, lead, action, children }: { title: string; lead?: string; action?: ReactNode; children: ReactNode }) {
  return (
    <section>
      <header className="section-head">
        <div><h2>{title}</h2>{lead && <p className="lead">{lead}</p>}</div>
        {action && <div className="actions">{action}</div>}
      </header>
      {children}
    </section>
  );
}

export interface Option { id: number; title: string; sub: string }

/** Danh sách có thứ tự: thêm, bỏ, chuyển lên và xuống; dùng được bằng bàn phím. */
export function OrderEditor({ options, value, onChange, side, max }: {
  options: Option[]; value: number[]; onChange: (v: number[]) => void; side: "s" | "p"; max?: number;
}) {
  const byId = new Map(options.map((o) => [o.id, o]));
  const rest = options.filter((o) => !value.includes(o.id));
  const swap = (i: number, j: number) => {
    const v = [...value];
    [v[i], v[j]] = [v[j], v[i]];
    onChange(v);
  };
  return (
    <div className="order">
      <div>
        <h3>Đã xếp hạng</h3>
        {value.length === 0 && <p className="empty">Chưa có mục nào. Chọn từ danh sách bên cạnh.</p>}
        <ol className="ranked">
          {value.map((id, i) => {
            const o = byId.get(id);
            const name = o?.title ?? "Mục đã bị xóa";
            return (
              <li key={id}>
                <span className={`rank ${side}`}>{i + 1}</span>
                <span className="item"><b>{name}</b><small>{o?.sub}</small></span>
                <button className="icon" disabled={i === 0} onClick={() => swap(i, i - 1)} aria-label={`Chuyển ${name} lên`}>↑</button>
                <button className="icon" disabled={i === value.length - 1} onClick={() => swap(i, i + 1)} aria-label={`Chuyển ${name} xuống`}>↓</button>
                <button className="icon" onClick={() => onChange(value.filter((x) => x !== id))} aria-label={`Bỏ ${name}`}>×</button>
              </li>
            );
          })}
        </ol>
      </div>
      <div>
        <h3>Chưa chọn</h3>
        {rest.length === 0 && <p className="empty">Đã xếp hạng tất cả.</p>}
        <ul className="pool">
          {rest.map((o) => (
            <li key={o.id}>
              <button disabled={max !== undefined && value.length >= max} onClick={() => onChange([...value, o.id])}>
                <b>{o.title}</b><small>{o.sub}</small>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

export const day = (iso: string) =>
  new Date(iso).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit", year: "numeric" });
export const num = (x: number, d = 0) => x.toLocaleString("vi-VN", { minimumFractionDigits: d, maximumFractionDigits: d });
