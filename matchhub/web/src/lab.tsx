import { useState } from "react";
import { api, ApiError } from "./api";
import { Notice, Section, useAction } from "./ui";

interface Step { student: number; position: number; action: "accept" | "reject" | "replace"; out: number }
interface LabResult { assigned: number[]; proposals: number; trace: Step[] }

const DEMO_S = "1 2 3\n2 1 3\n1 2 3";
const DEMO_P = "2 1 3\n1 2 3\n1 2 3";
const S = (i: number) => `SV${i + 1}`;
const P = (i: number) => `VT${i + 1}`;

/** Mỗi dòng là một danh sách số từ 1; dòng trống là danh sách rỗng. */
function parse(text: string, name: string): number[][] {
  return text.replace(/\n+$/, "").split("\n").map((line, i) => line.trim().split(/[\s,]+/).filter(Boolean).map((t) => {
    if (!/^[1-9]\d*$/.test(t)) throw new ApiError([`${name}, dòng ${i + 1}: “${t}” không phải số nguyên dương.`], 422);
    return +t - 1;
  }));
}

export function Lab() {
  const [s, setS] = useState(DEMO_S);
  const [p, setP] = useState(DEMO_P);
  const [run, setRun] = useState<{ res: LabResult; sp: number[][]; pp: number[][] } | null>(null);
  const [step, setStep] = useState(0);
  const act = useAction();
  const go = () => act.run(async () => {
    const sp = parse(s, "Sinh viên"), pp = parse(p, "Vị trí");
    setRun({ res: await api("/lab/gale-shapley", "POST", { student_prefs: sp, position_prefs: pp }), sp, pp });
    setStep(0);
  });
  const held = new Map<number, number>();
  const rejected = new Set<string>();
  run?.res.trace.slice(0, step).forEach((t) => {
    if (t.action === "reject") rejected.add(`${t.student}-${t.position}`);
    else { held.set(t.position, t.student); if (t.out >= 0) rejected.add(`${t.out}-${t.position}`); }
  });
  const now = step > 0 ? run?.res.trace[step - 1] : undefined;
  return (
    <Section title="Gale–Shapley từng bước" lead="Mỗi dòng là một danh sách ưu tiên, số đứng trước được thích hơn. Mỗi vị trí có một chỗ."
      action={<button className="primary" disabled={act.busy} onClick={go}>Chạy</button>}>
      <Notice note={act.note} />
      <div className="lab-in">
        <label>Sinh viên xếp hạng vị trí<textarea rows={5} value={s} onChange={(e) => setS(e.target.value)} spellCheck={false} /></label>
        <label>Vị trí xếp hạng sinh viên<textarea rows={5} value={p} onChange={(e) => setP(e.target.value)} spellCheck={false} /></label>
      </div>
      {run && <>
        <div className="stepper">
          <button disabled={step === 0} onClick={() => setStep(step - 1)}>Lùi</button>
          <span>Lời đề nghị {step}/{run.res.proposals}</span>
          <button disabled={step === run.res.trace.length} onClick={() => setStep(step + 1)}>Tiếp</button>
        </div>
        <p className="verdict" aria-live="polite">{!now ? "Chưa ai đề nghị. Bấm Tiếp để bắt đầu."
          : now.action === "accept" ? `${S(now.student)} đề nghị ${P(now.position)}. Vị trí còn trống nên tạm nhận.`
          : now.action === "replace" ? `${S(now.student)} đề nghị ${P(now.position)}. ${P(now.position)} thích ${S(now.student)} hơn nên bỏ ${S(now.out)}.`
          : `${S(now.student)} đề nghị ${P(now.position)} nhưng ${P(now.position)} đang giữ ${S(held.get(now.position)!)}, người được ưu tiên hơn. Bị từ chối.`}
          {step === run.res.trace.length && " Không còn ai đề nghị được nữa: kết quả ổn định."}</p>
        <div className="lab-in">
          <table><tbody>{run.sp.map((l, i) => <tr key={i} className={now?.student === i ? "on" : ""}><th>{S(i)}</th><td>{l.map((q) => (
            <span key={q} className={`chip${held.get(q) === i ? " held" : rejected.has(`${i}-${q}`) ? " out" : ""}`}>{P(q)}</span>))}</td></tr>)}</tbody></table>
          <table><tbody>{run.pp.map((l, i) => <tr key={i} className={now?.position === i ? "on" : ""}><th>{P(i)}</th><td>{l.map((q) => (
            <span key={q} className={`chip${held.get(i) === q ? " held" : rejected.has(`${q}-${i}`) ? " out" : ""}`}>{S(q)}</span>))}</td></tr>)}</tbody></table>
        </div></>}
    </Section>
  );
}
