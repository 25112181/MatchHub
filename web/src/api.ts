export type Role = "student" | "company" | "admin";
export interface Session { token: string; role: Role; username: string }

export interface Position { id: number; code: string; title: string; company: string; company_id: number; quota: number }
export interface Metrics {
  matched: number; utility: number; blocking: number;
  student_rank: number; position_rank: number; first_choice: number;
}
export interface Mode { id: string; name: string; metrics: Metrics; assigned: Record<string, number>; blocking: [number, number][] }
export interface Run { alpha: number; created: string; modes: Mode[] }
export interface AdminStudent { id: number; code: string; name: string; major: string; gender: string; choices: number[] }
export interface Overview {
  students: AdminStudent[]; positions: (Position & { ranking: number[] })[];
  deadline: string; published: string | null; run: Run | null;
}
export interface Explanation {
  student: string;
  result: { title: string; company: string; wish: number } | null;
  missed: { wish: number; title: string; company: string; reason: string; text: string; holders?: string[] }[];
}

/** Lỗi có thông báo hiển thị được cho người dùng. */
export class ApiError extends Error {
  constructor(public lines: string[], public status: number) { super(lines.join(" ")); }
}

let token = "";
export const setToken = (t: string) => { token = t; };

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const form = body instanceof FormData;
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers: { Authorization: `Bearer ${token}`, ...(body && !form ? { "Content-Type": "application/json" } : {}) },
      body: form ? body : body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(["Không kết nối được máy chủ. Kiểm tra máy chủ đang chạy rồi thử lại."], 0);
  }
  if (!res.ok) {
    const detail = (await res.json().catch(() => null))?.detail;
    const lines = Array.isArray(detail)
      ? detail.map((d) => (typeof d === "string" ? d : `Giá trị không hợp lệ ở ${d.loc?.slice(1).join(" › ")}.`))
      : [typeof detail === "string" ? detail : `Máy chủ báo lỗi ${res.status}.`];
    throw new ApiError(lines, res.status);
  }
  return res.json();
}

export async function download(path: string, name: string) {
  const res = await fetch(`/api${path}`, { headers: { Authorization: `Bearer ${token}` } });
  if (!res.ok) throw new ApiError(["Không tải được tệp."], res.status);
  const a = document.createElement("a");
  a.href = URL.createObjectURL(await res.blob());
  a.download = name;
  a.click();
  URL.revokeObjectURL(a.href);
}
