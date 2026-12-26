/-
  MatchHub – hình thức hóa thuật toán Gale–Shapley (phía sinh viên đề nghị)

  Tệp chỉ dùng thư viện lõi của Lean 4 (không cần Mathlib). Hàm `gs` dưới đây
  là hàm chạy được; các định lý ở cuối tệp nói về chính hàm đó:

    gs_terminal   : sau khi chạy, không còn sinh viên nào có thể đề nghị
    gs_proposals  : số lời đề nghị không quá n * m
    gs_matching   : kết quả là một ghép cặp hợp lệ
    gs_stable     : kết quả không có cặp chặn
    gs_optimal    : kết quả tốt nhất cho phía sinh viên trong mọi ghép cặp ổn định
-/

namespace MatchHub

/-- Một bài toán: `n` sinh viên, `m` vị trí. `pref s` liệt kê các vị trí chấp nhận
được của `s`, thích nhất đứng đầu; `prio p s` là thứ hạng của `s` tại `p`, nhỏ là tốt. -/
structure Inst (n m : Nat) where
  pref  : Fin n → List (Fin m)
  prio  : Fin m → Fin n → Nat
  nodup : ∀ s, (pref s).Nodup
  inj   : ∀ p s t, prio p s = prio p t → s = t

/-- Trạng thái: các vị trí đã đề nghị, danh sách còn lại, người đang được giữ. -/
structure State (n m : Nat) where
  done : Fin n → List (Fin m)
  rem  : Fin n → List (Fin m)
  hold : Fin m → Option (Fin n)

variable {n m : Nat}

def init (I : Inst n m) : State n m :=
  { done := fun _ => [], rem := I.pref, hold := fun _ => none }

/-- `s` đang tự do và còn vị trí để đề nghị. -/
def Active (σ : State n m) (s : Fin n) : Prop :=
  (∀ p, σ.hold p ≠ some s) ∧ σ.rem s ≠ []

instance (σ : State n m) (s : Fin n) : Decidable (Active σ s) := by
  unfold Active; exact inferInstance

/-- Vị trí `p` chọn giữa người đang giữ và người mới đề nghị `s`. -/
def pick (I : Inst n m) (p : Fin m) (s : Fin n) : Option (Fin n) → Fin n
  | none   => s
  | some t => if I.prio p s < I.prio p t then s else t

/-- `s` đề nghị `p`, danh sách còn lại của `s` là `rest`. -/
def propose (I : Inst n m) (σ : State n m) (s : Fin n) (p : Fin m)
    (rest : List (Fin m)) : State n m :=
  { done := fun x => if x = s then σ.done s ++ [p] else σ.done x
    rem  := fun x => if x = s then rest else σ.rem x
    hold := fun q => if q = p then some (pick I p s (σ.hold p)) else σ.hold q }

def next (σ : State n m) : Option (Fin n) :=
  (List.finRange n).find? (fun s => decide (Active σ s))

def step (I : Inst n m) (σ : State n m) : State n m :=
  match next σ with
  | none   => σ
  | some s => match σ.rem s with
    | []        => σ
    | p :: rest => propose I σ s p rest

def run (I : Inst n m) : Nat → State n m → State n m
  | 0,     σ => σ
  | k + 1, σ => run I k (step I σ)

/-- Tổng độ dài các danh sách còn lại: đại lượng giảm dần. -/
def total (f : Fin n → List (Fin m)) : Nat :=
  ((List.finRange n).map (fun s => (f s).length)).sum

def gsState (I : Inst n m) : State n m := run I (total I.pref) (init I)

/-- Thuật toán Gale–Shapley: vị trí ↦ sinh viên được nhận. -/
def gs (I : Inst n m) : Fin m → Option (Fin n) := (gsState I).hold

/-! ## Khái niệm ghép cặp ổn định -/

/-- Trong danh sách `l`, `p` đứng trước `q`. -/
def Before (l : List (Fin m)) (p q : Fin m) : Prop :=
  ∃ a b, l = a ++ p :: b ∧ q ∈ b

structure IsMatching (I : Inst n m) (M : Fin m → Option (Fin n)) : Prop where
  acceptable : ∀ p s, M p = some s → p ∈ I.pref s
  unique     : ∀ p q s, M p = some s → M q = some s → p = q

/-- `(s, p)` là cặp chặn: `s` chưa có chỗ hoặc thích `p` hơn chỗ đang có, và
`p` còn trống hoặc ưu tiên `s` hơn người đang nhận. -/
def Blocks (I : Inst n m) (M : Fin m → Option (Fin n)) (s : Fin n) (p : Fin m) : Prop :=
  p ∈ I.pref s ∧ M p ≠ some s ∧
  (∀ q, M q = some s → Before (I.pref s) p q) ∧
  (∀ t, M p = some t → I.prio p s < I.prio p t)

def Stable (I : Inst n m) (M : Fin m → Option (Fin n)) : Prop :=
  IsMatching I M ∧ ∀ s p, ¬ Blocks I M s p

/-! ## Bổ đề về danh sách -/

theorem before_asymm {l : List (Fin m)} (h : l.Nodup) {p q : Fin m}
    (h1 : Before l p q) (h2 : Before l q p) : False := by
  induction l with
  | nil => obtain ⟨a, b, e, _⟩ := h1; simp at e
  | cons x t ih =>
    obtain ⟨a, b, e, hq⟩ := h1
    obtain ⟨c, d, e', hp⟩ := h2
    have hx := (List.nodup_cons.mp h).1
    have ht := (List.nodup_cons.mp h).2
    cases a with
    | nil =>
      simp at e
      obtain ⟨rfl, rfl⟩ := e
      cases c with
      | nil => simp at e'; obtain ⟨rfl, rfl⟩ := e'; exact hx hp
      | cons y c =>
        simp at e'; obtain ⟨_, e'⟩ := e'
        exact hx (by rw [e']; simp [hp])
    | cons y a =>
      simp at e; obtain ⟨_, e⟩ := e
      cases c with
      | nil =>
        simp at e'; obtain ⟨rfl, rfl⟩ := e'
        exact hx (by rw [e]; simp [hq])
      | cons z c =>
        simp at e'; obtain ⟨_, e'⟩ := e'
        exact ih ht ⟨a, b, e, hq⟩ ⟨c, d, e', hp⟩

theorem sum_dec {α : Type} (l : List α) (f g : α → Nat) (s : α)
    (hn : l.Nodup) (hs : s ∈ l) (hf : f s = g s + 1) (ho : ∀ x, x ≠ s → f x = g x) :
    (l.map f).sum = (l.map g).sum + 1 := by
  induction l with
  | nil => simp at hs
  | cons x t ih =>
    have hx := (List.nodup_cons.mp hn).1
    have ht := (List.nodup_cons.mp hn).2
    by_cases e : x = s
    · subst e
      have : t.map f = t.map g := by
        apply List.map_congr_left
        intro y hy
        exact ho y (fun h => hx (h ▸ hy))
      simp [this, hf]; omega
    · have hs' : s ∈ t := by
        rcases List.mem_cons.mp hs with h | h
        · exact absurd h.symm e
        · exact h
      simp [ih ht hs', ho x e]; omega

theorem mem_finRange' (a : Fin n) : a ∈ List.finRange n := by
  simp [List.finRange, List.mem_ofFn]

theorem nodup_finRange' (n : Nat) : (List.finRange n).Nodup := by
  rw [List.Nodup, List.pairwise_iff_getElem]
  intro i j hi hj hij
  simp [List.finRange, Fin.ext_iff]; omega

/-- Nguyên lý Dirichlet dạng danh sách. -/
theorem length_le_of_subset {α : Type} [BEq α] [LawfulBEq α] (l L : List α)
    (h : l.Nodup) (hs : ∀ x ∈ l, x ∈ L) : l.length ≤ L.length := by
  induction l generalizing L with
  | nil => simp
  | cons x t ih =>
    have hx := (List.nodup_cons.mp h).1
    have ht := (List.nodup_cons.mp h).2
    have hxL : x ∈ L := hs x (by simp)
    have h1 := ih (L.erase x) ht (fun y hy =>
      (List.mem_erase_of_ne (fun (e : y = x) => hx (by rw [← e]; exact hy))).mpr (hs y (by simp [hy])))
    rw [List.length_erase_of_mem hxL] at h1
    have : 0 < L.length := List.length_pos_of_mem hxL
    simp; omega

theorem nodup_length_le (l : List (Fin m)) (h : l.Nodup) : l.length ≤ m := by
  have := length_le_of_subset l (List.finRange m) h (fun x _ => mem_finRange' x)
  simpa using this

theorem sum_le {α : Type} (l : List α) (f : α → Nat) (c : Nat) (h : ∀ x, f x ≤ c) :
    (l.map f).sum ≤ l.length * c := by
  induction l with
  | nil => simp
  | cons x t ih => simp [Nat.succ_mul]; have := h x; omega

theorem total_le (I : Inst n m) : total I.pref ≤ n * m := by
  have := sum_le (List.finRange n) (fun s => (I.pref s).length) m
    (fun s => nodup_length_le _ (I.nodup s))
  simpa [total] using this

/-! ## Bất biến của thuật toán -/

structure Inv (I : Inst n m) (σ : State n m) : Prop where
  /-- đã đề nghị ++ còn lại = danh sách nguyện vọng -/
  split  : ∀ s, σ.done s ++ σ.rem s = I.pref s
  /-- người đang được `p` giữ có `p` là lời đề nghị gần nhất -/
  last   : ∀ p s, σ.hold p = some s → ∃ d, σ.done s = d ++ [p]
  /-- vị trí đã được `s` đề nghị luôn giữ người không kém `s` -/
  better : ∀ s p, p ∈ σ.done s → ∃ t, σ.hold p = some t ∧ I.prio p t ≤ I.prio p s
  /-- không ai bị từ chối bởi một vị trí họ có thể nhận trong ghép cặp ổn định nào đó -/
  safe   : ∀ M, Stable I M → ∀ s p, p ∈ σ.done s → σ.hold p ≠ some s → M p ≠ some s

theorem inv_init (I : Inst n m) : Inv I (init I) :=
  { split := by intro s; simp [init]
    last := by intro p s h; simp [init] at h
    better := by intro s p h; simp [init] at h
    safe := by intro M _ s p h; simp [init] at h }

/-- `pick` chọn một trong hai ứng viên và không kém ai trong hai người. -/
theorem pick_le_new (I : Inst n m) (p : Fin m) (s : Fin n) (o : Option (Fin n)) :
    I.prio p (pick I p s o) ≤ I.prio p s := by
  cases o with
  | none => simp [pick]
  | some t => simp only [pick]; split <;> omega

theorem pick_le_old (I : Inst n m) (p : Fin m) (s t : Fin n) :
    I.prio p (pick I p s (some t)) ≤ I.prio p t := by
  simp only [pick]; split <;> omega

theorem pick_cases (I : Inst n m) (p : Fin m) (s : Fin n) (o : Option (Fin n)) :
    pick I p s o = s ∨ o = some (pick I p s o) := by
  cases o with
  | none => simp [pick]
  | some t => simp only [pick]; split <;> simp

theorem inv_propose (I : Inst n m) (σ : State n m) (s : Fin n) (p : Fin m)
    (rest : List (Fin m)) (h : Inv I σ) (hfree : ∀ q, σ.hold q ≠ some s)
    (hr : σ.rem s = p :: rest) : Inv I (propose I σ s p rest) := by
  have hsplit : ∀ x, (propose I σ s p rest).done x ++ (propose I σ s p rest).rem x
      = I.pref x := by
    intro x
    by_cases e : x = s
    · subst e; simp [propose]; rw [← hr]; exact h.split x
    · simp [propose, e]; exact h.split x
  have hlast : ∀ q x, (propose I σ s p rest).hold q = some x →
      ∃ d, (propose I σ s p rest).done x = d ++ [q] := by
    intro q x hq
    by_cases e : q = p
    · subst e
      simp [propose] at hq
      by_cases ex : x = s
      · subst ex; exact ⟨σ.done x, by simp [propose]⟩
      · rcases pick_cases I q s (σ.hold q) with hc | hc
        · exact absurd (hq.symm.trans hc) ex
        · rw [hq] at hc
          obtain ⟨d, hd⟩ := h.last q x hc
          exact ⟨d, by simp [propose, ex, hd]⟩
    · simp [propose, e] at hq
      have ex : x ≠ s := fun k => hfree q (k ▸ hq)
      obtain ⟨d, hd⟩ := h.last q x hq
      exact ⟨d, by simp [propose, ex, hd]⟩
  have hmem : ∀ x q, q ∈ (propose I σ s p rest).done x →
      q ∈ σ.done x ∨ (x = s ∧ q = p) := by
    intro x q hq
    by_cases ex : x = s
    · subst ex; simp [propose] at hq
      rcases hq with hq | hq
      · exact Or.inl hq
      · exact Or.inr ⟨rfl, hq⟩
    · simp [propose, ex] at hq; exact Or.inl hq
  refine { split := hsplit, last := hlast, better := ?_, safe := ?_ }
  · intro x q hq
    by_cases e : q = p
    · subst e
      refine ⟨pick I q s (σ.hold q), by simp [propose], ?_⟩
      rcases hmem x q hq with hd | ⟨rfl, _⟩
      · obtain ⟨t, ht, hle⟩ := h.better x q hd
        rw [ht]; exact Nat.le_trans (pick_le_old I q s t) hle
      · exact pick_le_new I q x _
    · rcases hmem x q hq with hd | ⟨_, hqp⟩
      · obtain ⟨t, ht, hle⟩ := h.better x q hd
        exact ⟨t, by simp [propose, e, ht], hle⟩
      · exact absurd hqp e
  · intro M hM x q hq hne hMq
    by_cases e : q = p
    · subst e
      -- w là người được q giữ sau bước này; x bị từ chối
      have hw : (propose I σ s q rest).hold q = some (pick I q s (σ.hold q)) := by
        simp [propose]
      generalize hwdef : pick I q s (σ.hold q) = w at hw
      have hwx : w ≠ x := fun k => hne (k ▸ hw)
      -- nếu x không được giữ từ trước thì bất biến cũ đã cho mâu thuẫn
      have hle : I.prio q w ≤ I.prio q x := by
        rcases hmem x q hq with hd | ⟨rfl, _⟩
        · obtain ⟨t, ht, hle⟩ := h.better x q hd
          rw [← hwdef, ht]; exact Nat.le_trans (pick_le_old I q s t) hle
        · rw [← hwdef]; exact pick_le_new I q x _
      have hlt : I.prio q w < I.prio q x := by
        rcases Nat.lt_or_ge (I.prio q w) (I.prio q x) with k | k
        · exact k
        · exact absurd (I.inj q w x (Nat.le_antisymm hle k)) hwx
      obtain ⟨d, hd⟩ := hlast q w hw
      have hprefw : I.pref w = d ++ q :: (propose I σ s q rest).rem w := by
        rw [← hsplit w, hd]; simp
      refine hM.2 w q ⟨by rw [hprefw]; simp, ?_, ?_, ?_⟩
      · intro k; rw [hMq] at k; exact hwx (Option.some.inj k).symm
      · intro r hr'
        have hrm : r ∈ I.pref w := hM.1.acceptable r w hr'
        rw [hprefw] at hrm
        rcases List.mem_append.mp hrm with hrd | hrd
        · -- r đứng trước q nên w đã đề nghị r và bị từ chối trước đó
          exfalso
          have hnd : I.pref w = d ++ q :: (propose I σ s q rest).rem w := hprefw
          have hrq : r ≠ q := by
            intro k; subst k
            have := I.nodup w
            rw [hnd, List.nodup_append] at this
            exact this.2.2 r hrd r (by simp) rfl
          have hrdone : r ∈ σ.done w := by
            rcases hmem w r (by rw [hd]; simp [hrd]) with k | ⟨_, k⟩
            · exact k
            · exact absurd k hrq
          have hrne : σ.hold r ≠ some w := by
            intro k
            have k' : (propose I σ s q rest).hold r = some w := by
              simp [propose, hrq, k]
            obtain ⟨d', hd'⟩ := hlast r w k'
            rw [hd] at hd'
            have := List.append_inj_right' hd' rfl
            simp at this; exact hrq this.symm
          exact h.safe M hM w r hrdone hrne hr'
        · rcases List.mem_cons.mp hrd with k | k
          · subst k; rw [hMq] at hr'
            exact absurd (Option.some.inj hr').symm hwx
          · exact ⟨d, _, hprefw, k⟩
      · intro t ht; rw [hMq] at ht; cases ht; exact hlt
    · rcases hmem x q hq with hd | ⟨_, hqp⟩
      · exact h.safe M hM x q hd (by simpa [propose, e] using hne) hMq
      · exact absurd hqp e

theorem next_active {σ : State n m} {s : Fin n} (h : next σ = some s) : Active σ s := by
  have := List.find?_some h
  simpa using this

theorem inv_step (I : Inst n m) (σ : State n m) (h : Inv I σ) : Inv I (step I σ) := by
  unfold step
  split
  · exact h
  · rename_i s hs
    split
    · exact h
    · rename_i p rest hr
      exact inv_propose I σ s p rest h (next_active hs).1 hr

theorem inv_run (I : Inst n m) (k : Nat) (σ : State n m) (h : Inv I σ) :
    Inv I (run I k σ) := by
  induction k generalizing σ with
  | zero => exact h
  | succ k ih => exact ih _ (inv_step I σ h)

/-! ## Tính dừng và số lời đề nghị -/

def Terminal (σ : State n m) : Prop := ∀ s, ¬ Active σ s

theorem next_none {σ : State n m} (h : next σ = none) : Terminal σ := by
  intro s hs
  have := List.find?_eq_none.mp h s (mem_finRange' s)
  simp [hs] at this

/-- Mỗi bước hoặc đã kết thúc, hoặc dùng đúng một lời đề nghị. -/
theorem step_total (I : Inst n m) (σ : State n m) :
    Terminal σ ∨ total σ.rem = total (step I σ).rem + 1 := by
  unfold step
  split
  · rename_i h; exact Or.inl (next_none h)
  · rename_i s hs
    split
    · rename_i hr; exact absurd hr (next_active hs).2
    · rename_i p rest hr
      right
      apply sum_dec _ _ _ s (nodup_finRange' n) (mem_finRange' s)
      · simp [propose, hr]
      · intro x hx; simp [propose, hx]

theorem terminal_step (I : Inst n m) {σ : State n m} (h : Terminal σ) : step I σ = σ := by
  unfold step
  split
  · rfl
  · rename_i s hs; exact absurd (next_active hs) (h s)

theorem terminal_run (I : Inst n m) (k : Nat) {σ : State n m} (h : Terminal σ) :
    run I k σ = σ := by
  induction k with
  | zero => rfl
  | succ k ih => simp [run, terminal_step I h, ih]

theorem run_terminal (I : Inst n m) (k : Nat) (σ : State n m) (hk : total σ.rem ≤ k) :
    Terminal (run I k σ) := by
  induction k generalizing σ with
  | zero =>
    rcases step_total I σ with h | h
    · exact h
    · omega
  | succ k ih =>
    rcases step_total I σ with h | h
    · rw [terminal_run I _ h]; exact h
    · exact ih _ (by omega)

/-! ## Các định lý chính -/

/-- Thuật toán dừng: không còn sinh viên tự do nào có thể đề nghị tiếp. -/
theorem gs_terminal (I : Inst n m) : Terminal (gsState I) :=
  run_terminal I _ _ (Nat.le_refl _)

theorem gs_inv (I : Inst n m) : Inv I (gsState I) := inv_run I _ _ (inv_init I)

/-- Tổng số lời đề nghị đã thực hiện không quá `n * m`. -/
theorem gs_proposals (I : Inst n m) : total (gsState I).done ≤ n * m := by
  have h : ∀ s, ((gsState I).done s).length ≤ m := by
    intro s
    have h1 := nodup_length_le _ (I.nodup s)
    rw [← (gs_inv I).split s, List.length_append] at h1
    omega
  have := sum_le (List.finRange n) (fun s => ((gsState I).done s).length) m h
  simpa [total] using this

theorem gs_matching (I : Inst n m) : IsMatching I (gs I) := by
  have h := gs_inv I
  constructor
  · intro p s hp
    obtain ⟨d, hd⟩ := h.last p s hp
    rw [← h.split s, hd]; simp
  · intro p q s hp hq
    obtain ⟨d, hd⟩ := h.last p s hp
    obtain ⟨d', hd'⟩ := h.last q s hq
    rw [hd] at hd'
    have := List.append_inj_right' hd' rfl
    simpa using this

/-- Định lý chính: kết quả của Gale–Shapley là ghép cặp ổn định. -/
theorem gs_stable (I : Inst n m) : Stable I (gs I) := by
  refine ⟨gs_matching I, ?_⟩
  intro s p ⟨hmem, hne, hbetter, hprio⟩
  have h := gs_inv I
  -- trước hết: s đã từng đề nghị p
  have hdone : p ∈ (gsState I).done s := by
    have hsp := h.split s
    rw [← hsp] at hmem
    rcases List.mem_append.mp hmem with k | k
    · exact k
    · exfalso
      by_cases hfree : ∀ q, (gsState I).hold q ≠ some s
      · exact gs_terminal I s ⟨hfree, fun e => by rw [e] at k; simp at k⟩
      · obtain ⟨q, hq⟩ := Classical.not_forall.mp hfree
        have hq := Classical.not_not.mp hq
        obtain ⟨d, hd⟩ := h.last q s hq
        have h1 : Before (I.pref s) q p :=
          ⟨d, (gsState I).rem s, by rw [← hsp, hd]; simp, k⟩
        exact before_asymm (I.nodup s) h1 (hbetter q hq)
  obtain ⟨t, ht, hle⟩ := h.better s p hdone
  have := hprio t ht
  omega

/-- Tối ưu cho phía đề nghị: nếu `s` nhận `q` trong một ghép cặp ổn định `M` bất kỳ thì
Gale–Shapley cũng cho `s` một chỗ, là chính `q` hoặc một chỗ `s` thích hơn `q`. -/
theorem gs_optimal (I : Inst n m) (M : Fin m → Option (Fin n)) (hM : Stable I M)
    (s : Fin n) (q : Fin m) (hq : M q = some s) :
    ∃ p, gs I p = some s ∧ (p = q ∨ Before (I.pref s) p q) := by
  have h := gs_inv I
  by_cases hg : (gsState I).hold q = some s
  · exact ⟨q, hg, Or.inl rfl⟩
  · have hnd : q ∉ (gsState I).done s := fun k => h.safe M hM s q k hg hq
    have hrem : q ∈ (gsState I).rem s := by
      have := hM.1.acceptable q s hq
      rw [← h.split s] at this
      rcases List.mem_append.mp this with k | k
      · exact absurd k hnd
      · exact k
    by_cases hfree : ∀ p, (gsState I).hold p ≠ some s
    · exact absurd ⟨hfree, fun e => by rw [e] at hrem; simp at hrem⟩ (gs_terminal I s)
    · obtain ⟨p, hp⟩ := Classical.not_forall.mp hfree
      have hp := Classical.not_not.mp hp
      obtain ⟨d, hd⟩ := h.last p s hp
      exact ⟨p, hp, Or.inr ⟨d, _, by rw [← h.split s, hd]; simp, hrem⟩⟩

/-! ## Chạy thử ví dụ 3 × 3 trong báo cáo -/

def demo : Inst 3 3 :=
  { pref := fun s => match s with | 0 => [0, 1, 2] | 1 => [1, 0, 2] | 2 => [0, 1, 2]
    prio := fun p s => match p, s with
      | 0, 0 => 1 | 0, 1 => 0 | 0, 2 => 2
      | 1, 0 => 0 | 1, 1 => 1 | 1, 2 => 2
      | 2, 0 => 0 | 2, 1 => 1 | 2, 2 => 2
    nodup := by decide
    inj := by decide }

#eval (List.finRange 3).map (gs demo)   -- [some 0, some 1, some 2]

end MatchHub

#print axioms MatchHub.gs_stable
#print axioms MatchHub.gs_optimal
#print axioms MatchHub.gs_proposals
