import { useEffect, useState } from "react";
import { api, type Explanation, type Position } from "./api";
import { day, Notice, OrderEditor, Section, useAction, useLoad } from "./ui";

interface Person { id: number; name: string; major: string }
interface StudentHome {
  me: { name: string; code: string; major: string }; deadline: string; positions: Position[]; mates: Person[];
  choices: number[]; friends: number[]; roommates: number[]; published: (Explanation & { mode: string }) | null;
}

export function Missed({ data }: { data: Explanation }) {
  if (data.missed.length === 0)
    return <p>{data.result ? "Đây là nguyện vọng cao nhất trong danh sách." : "Sinh viên chưa nhập nguyện vọng."}</p>;
  return (
    <ol className="missed">
      {data.missed.map((m) => (
        <li key={m.wish} className={m.reason === "blocking" ? "warn" : ""}>
          <span className="rank p">{m.wish}</span>
          <div><b>{m.title}</b> · {m.company}<p>{m.text}</p>
            {m.holders && m.holders.length > 0 && <small>Đang nhận: {m.holders.join(", ")}</small>}</div>
        </li>
      ))}
    </ol>
  );
}
function PasswordSettings() {
  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const save = useAction();

  return (
    <Section title="Đổi mật khẩu" lead="Nên sử dụng mật khẩu riêng và khó đoán.">
      <div className="form">
        <input type="password" placeholder="Mật khẩu hiện tại"
          value={oldPassword} onChange={(e) => setOldPassword(e.target.value)} />
        <input type="password" placeholder="Mật khẩu mới"
          value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
        <input type="password" placeholder="Nhập lại mật khẩu mới"
          value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} />
        <Notice note={save.note} />
        <button className="primary" disabled={save.busy} onClick={() => {
          if (newPassword.length < 8) {
            return;
          }
          if (newPassword !== confirmPassword) {
            return;
          }
          void save.run(async () => {
            await api("/change-password", "POST", {
              old_password: oldPassword,
              new_password: newPassword,
            });
            setOldPassword("");
            setNewPassword("");
            setConfirmPassword("");
            return "Đổi mật khẩu thành công.";
          });
        }}>Đổi mật khẩu</button>
      </div>
    </Section>
  );
}
export function StudentPortal() {
  const { data, note, reload } = useLoad<StudentHome>("/student");
  const [form, setForm] = useState({ positions: [] as number[], friends: [] as number[], roommates: [] as number[] });
  const save = useAction();
  useEffect(() => {
    if (data) setForm({ positions: data.choices, friends: data.friends, roommates: data.roommates });
  }, [data]);
  if (!data) return <Notice note={note} />;
  const closed = new Date(data.deadline) < new Date();
  const mates = data.mates.map((m) => ({ id: m.id, title: m.name, sub: m.major }));
  return (
    <>
      <div className="page-head">
        <h1>{data.me.name}</h1>
        <p>{data.me.code} · {data.me.major}. {closed ? "Đã đóng nhập nguyện vọng lúc" : "Sửa được đến"} {day(data.deadline)}.</p>
      </div>
      <PasswordSettings />
      {data.published && (
        <Section title="Kết quả thực tập" lead={`Chế độ: ${data.published.mode}.`}>
          <div className="result">
            {data.published.result
              ? <p className="big">{data.published.result.title}, {data.published.result.company}<small>Nguyện vọng {data.published.result.wish} của bạn</small></p>
              : <p className="big">Chưa được ghép<small>Liên hệ phòng đào tạo để đăng ký bổ sung.</small></p>}
            {(data.published.missed.length > 0 || !data.published.result) && <>
              <h3>Vì sao không phải nguyện vọng cao hơn?</h3><Missed data={data.published} /></>}
          </div>
        </Section>
      )}
      <Section title="Nguyện vọng thực tập" lead="Xếp theo đúng mong muốn thật. Với ghép cặp ổn định phía sinh viên, khai khác đi không thể giúp bạn được chỗ tốt hơn.">
        <OrderEditor side="p" value={form.positions} onChange={(positions) => setForm({ ...form, positions })}
          options={data.positions.map((p) => ({ id: p.id, title: p.title, sub: `${p.company}, ${p.quota} chỗ` }))} />
      </Section>
      <Section title="Muốn ở cùng phòng ký túc xá" lead="Chọn tối đa 3 bạn cùng giới.">
        <OrderEditor side="s" max={3} value={form.friends} onChange={(friends) => setForm({ ...form, friends })} options={mates} />
      </Section>
      <Section title="Xếp hạng bạn cùng phòng đôi" lead="Bỏ trống nếu không đăng ký phòng hai người.">
        <OrderEditor side="s" value={form.roommates} onChange={(roommates) => setForm({ ...form, roommates })} options={mates} />
      </Section>
      <div className="savebar">
        <Notice note={save.note} />
        <button className="primary" disabled={save.busy || closed} onClick={() => save.run(async () => {
          await api("/student", "PUT", form); await reload(); return "Đã lưu nguyện vọng.";
        })}>Lưu nguyện vọng</button>
      </div>
    </>
  );
}

interface CompanyHome {
  company: string; deadline: string;
  positions: { id: number; title: string; quota: number; ranking: number[]; applicants: Person[]; accepted: string[] | null }[];
}

export function CompanyPortal() {
  const { data, note, reload } = useLoad<CompanyHome>("/company");
  if (!data) return <Notice note={note} />;
  return (
    <>
      <div className="page-head"><h1>{data.company}</h1>
        <p>Xếp hạng người đăng ký từng vị trí, hạn đến {day(data.deadline)}. Người không được xếp hạng sẽ không được ghép vào vị trí đó.</p></div>
      <PasswordSettings />
      {data.positions.map((p) => <Ranking key={p.id} p={p} closed={new Date(data.deadline) < new Date()} reload={reload} />)}
    </>
  );
}

function Ranking({ p, closed, reload }: { p: CompanyHome["positions"][number]; closed: boolean; reload: () => Promise<void> }) {
  const [value, setValue] = useState(p.ranking);
  const save = useAction();
  return (
    <Section title={p.title} lead={`${p.quota} chỗ, ${p.applicants.length} người đăng ký.`}
      action={<button className="primary" disabled={save.busy || closed} onClick={() => save.run(async () => {
        await api(`/company/positions/${p.id}`, "PUT", { targets: value }); await reload(); return "Đã lưu xếp hạng.";
      })}>Lưu xếp hạng</button>}>
      <Notice note={save.note} />
      {p.accepted && <p className="result">Đã nhận: <b>{p.accepted.join(", ") || "chưa có ai"}</b></p>}
      <OrderEditor side="s" value={value} onChange={setValue}
        options={p.applicants.map((a) => ({ id: a.id, title: a.name, sub: a.major }))} />
    </Section>
  );
}
