import "@fontsource/be-vietnam-pro/400.css";
import "@fontsource/be-vietnam-pro/600.css";
import "@fontsource/be-vietnam-pro/700.css";
import "./style.css";
import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import { AdminPortal } from "./admin";
import { api, setToken, type Session } from "./api";
import { CompanyPortal, StudentPortal } from "./portals";
import { Notice, useAction } from "./ui";

const KEY = "matchhub-session";
function restore(): Session | null {
  try {
    const s = JSON.parse(sessionStorage.getItem(KEY) ?? "null") as Session | null;
    if (s) setToken(s.token);
    return s;
  } catch { return null; }
}

const DEMO = [["sv004", "Sinh viên"], ["dn1", "Doanh nghiệp"]];


function SignIn({ onDone }: { onDone: (s: Session) => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [accountType, setAccountType] = useState<"student" | "company" | "admin">("student");
  const [showLogin, setShowLogin] = useState(false);
  const [showChange, setShowChange] = useState(false);
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const act = useAction();
  const passwordAct = useAction();

  const enter = (u: string, p: string) =>
    act.run(async () =>
      onDone(await api<Session>("/login", "POST", {
        username: u,
        password: p,
      }))
    );

  const changePassword = () => {
    if (newPassword !== confirmPassword) {
      passwordAct.run(async () => {
        throw new Error("Mật khẩu xác nhận không khớp.");
      });
      return;
    }

    passwordAct.run(async () => {
      await api("/change-password-before-login", "POST", {
        username,
        old_password: password,
        new_password: newPassword,
      });
      setShowChange(false);
      setPassword("");
      setNewPassword("");
      setConfirmPassword("");
    });
  };

  return (
    <main className="signin">
      <div className="pitch">
        <svg viewBox="0 0 320 200" aria-hidden="true">
          <g className="ghost">
            <path d="M40 40 280 40M40 100 280 40M40 160 280 100M40 40 280 160" />
          </g>
          <path className="line" d="M40 40 280 100M40 100 280 160M40 160 280 40" />
          {[40, 100, 160].map((y) => (
            <g key={y}>
              <circle className="s" cx="40" cy={y} r="13" />
              <circle className="p" cx="280" cy={y} r="13" />
            </g>
          ))}
        </svg>
        <h1>MatchHub</h1>
        <p>
          Ghép sinh viên với nơi thực tập và phân phòng ký túc xá
          theo nguyện vọng của cả hai phía. Mỗi kết quả đều kèm lý do.
        </p>
      </div>

      <section>
        {!showLogin ? (
          <>
           <h2 className="role-title">Đăng nhập với tư cách</h2>
           <div className="role-choices">
  <button type="button" className="primary"
    onClick={() => {
      setAccountType("student");
      setShowLogin(true);
    }}>
    Sinh viên
  </button>

  <button type="button" className="primary"
    onClick={() => {
      setAccountType("company");
      setShowLogin(true);
    }}>
    Doanh nghiệp
  </button>

  <button type="button" className="primary"
    onClick={() => {
      setAccountType("admin");
      setShowLogin(true);
    }}>
    Quản trị viên
  </button>
</div>
          </>
        ) : (
          <form onSubmit={(e) => {
            e.preventDefault();
            void enter(username, password);
          }}>
            <h2>
  Đăng nhập {
    accountType === "student" ? "sinh viên" :
    accountType === "company" ? "doanh nghiệp" :
    "quản trị viên"
  }
            </h2>

            <label>
              Tên đăng nhập
              <input value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoComplete="username" required />
            </label>

            <label>
              Mật khẩu
              <input type="password" value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password" required />
            </label>

            <button type="button"
              className="password-link"
              onClick={() => setShowChange(!showChange)}>
              {showChange ? "Đóng đổi mật khẩu" : "Đổi mật khẩu"}
            </button>

            {showChange && (
              <div className="password-change">
                <h3>Đổi mật khẩu</h3>
                <label>
                  Mật khẩu mới
                  <input type="password" value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    minLength={8} maxLength={128} required />
                </label>
                <label>
                  Xác nhận mật khẩu mới
                  <input type="password" value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    minLength={8} maxLength={128} required />
                </label>
                <Notice note={passwordAct.note} />
                <button type="button" className="primary"
                  disabled={passwordAct.busy || !username.trim() || !password || !newPassword || !confirmPassword}
                  onClick={changePassword}>
                  Xác nhận đổi mật khẩu
                </button>
              </div>
            )}

            <Notice note={act.note} />
            <button className="primary" disabled={act.busy}>
              Đăng nhập
            </button>

            <button type="button" onClick={() => {
              setShowLogin(false);
              setShowChange(false);
              setUsername("");
              setPassword("");
              setNewPassword("");
              setConfirmPassword("");
            }}>
              Quay lại
            </button>
          </form>
        )}

        <p className="lead">Hoặc trải nghiệm hệ thống với dữ liệu giả:</p>
        <div className="demo">
          {DEMO.map(([u, n]) => (
            <button type="button" key={u} disabled={act.busy}
              onClick={() => enter(u, "matchhub")}>
              {n}
            </button>
          ))}
        </div>
      </section>
    </main>
  );
}


function App() {
  const [session, setSession] = useState(restore);
  const change = (s: Session | null) => {
    setToken(s?.token ?? "");
    try { if (s) sessionStorage.setItem(KEY, JSON.stringify(s)); else sessionStorage.removeItem(KEY); } catch { /* không lưu được phiên thì đăng nhập lại */ }
    setSession(s);
  };
  if (!session) return <SignIn onDone={change} />;
  return (
    <>
      <header className="top"><b>MatchHub</b><span>{session.username}</span><button onClick={() => change(null)}>Đăng xuất</button></header>
      <main>{session.role === "admin" ? <AdminPortal /> : session.role === "company" ? <CompanyPortal /> : <StudentPortal />}</main>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
