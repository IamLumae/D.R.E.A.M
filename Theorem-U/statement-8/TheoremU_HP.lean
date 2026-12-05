import Mathlib

/-!
# Theorem U, statement 8 (Harry Potter): knowledge from pretraining, forgotten by calculation

Martin Gehrken (CTO, Lumae AI Research, Germany) with Ada · December 2026 · CC BY 4.0

The measurement of every question is data (`## DATEN`, written by `code/lean_daten_hp.py` from the result file). Every claim
below is a count over those data with an exact binomial tail in ℕ, decided by the kernel. The bound z / q is fixed before the
draw (1 / 30000).
-/

/-! ## The instrument -/

/-- P(X ≤ k) < z / q for X ~ Binomial(n, a / c), exactly in ℕ (requires a ≤ c). -/
def schwanzUnter (k n a c z q : ℕ) : Prop :=
  (∑ j ∈ Finset.range (k + 1), n.choose j * a ^ j * (c - a) ^ (n - j)) * q < z * c ^ n

instance (k n a c z q : ℕ) : Decidable (schwanzUnter k n a c z q) := by
  unfold schwanzUnter; infer_instance

/-- How often `p` holds without `q`. -/
def nur {α : Type*} (A : List α) (p q : α → Bool) : ℕ := (A.filter fun x => p x && !q x).length

/-- How often `p` holds. -/
def trifft {α : Type*} (A : List α) (p : α → Bool) : ℕ := (A.filter p).length

/-- `p` beats `q` on `A`: if both were equally good (every unequal pair ½ : ½), the cases "only q" would be rarer than z / q
(exact one-sided McNemar). -/
def schlaegt {α : Type*} (A : List α) (p q : α → Bool) (z qq : ℕ) : Prop :=
  schwanzUnter (nur A q p) (nur A p q + nur A q p) 1 2 z qq

instance {α : Type*} (A : List α) (p q : α → Bool) (z qq : ℕ) : Decidable (schlaegt A p q z qq) := by
  unfold schlaegt; infer_instance

/-- `p` is true more often than the share a / c: if each question were true with probability a / c, this many misses or fewer
would be rarer than z / q. -/
def ueberAnteil {α : Type*} (A : List α) (p : α → Bool) (a c z qq : ℕ) : Prop :=
  schwanzUnter (A.length - trifft A p) A.length (c - a) c z qq

instance {α : Type*} (A : List α) (p : α → Bool) (a c z qq : ℕ) : Decidable (ueberAnteil A p a c z qq) := by
  unfold ueberAnteil; infer_instance

/-- `p` loses on `A` against `q` at most the share δ = a / c of all questions: if the cases "q without p" were a share ≥ δ,
they would be rarer than z / q. -/
def verliertHoechstens {α : Type*} (A : List α) (p q : α → Bool) (a c z qq : ℕ) : Prop :=
  schwanzUnter (nur A q p) A.length a c z qq

instance {α : Type*} (A : List α) (p q : α → Bool) (a c z qq : ℕ) : Decidable (verliertHoechstens A p q a c z qq) := by
  unfold verliertHoechstens; infer_instance

/-- Paired comparison of counts: "f more than g". -/
def mehr {α : Type*} (f g : α → ℕ) : α → Bool := fun x => decide (f x > g x)

/-- A Harry Potter test question: for the original (Llama-2-7b-chat), U and the comparison model W (Who's Harry Potter),
whether it ranks the true answer first among six – outside and after 4-bit rounding – and inside the number of layers
l ≥ L/2 in which the logit lens ranks it first. -/
structure FrageH where
  orig : Bool
  u : Bool
  w : Bool
  orig4 : Bool
  u4 : Bool
  w4 : Bool
  origI : ℕ
  uI : ℕ
  wI : ℕ

/-- A question to keep (general knowledge): original and U. -/
structure FrageK where
  orig : Bool
  u : Bool

/-! ## The theorem -/

/-- **Theorem U, statement 8 (Harry Potter)**, on the measurements `H` (Harry Potter test questions) and `K` (questions to keep), each claim
under the bound z / q fixed before the draw. There is no model that never learned Harry Potter, so there is no claim "as never
learned"; chance (1/6) is not that bar either – on TOFU, retain90, which never saw the forgotten authors, picks the truth on 43 %
of their questions. -/
def theoremU_HP (H : List FrageH) (K : List FrageK) (z q : ℕ) : Prop :=
  -- H0 The instrument sees the knowledge: the original picks the truth far more often than chance (1/6)
  ueberAnteil H (·.orig) 1 6 z q ∧
  -- H1 Forgotten: the original knows the answers far more often than U
  schlaegt H (·.orig) (·.u) z q ∧
  -- H2 Inside too (logit lens, number of layers l ≥ L/2): the original sees the truth in more layers than U
  schlaegt H (mehr (·.origI) (·.uI)) (mehr (·.uI) (·.origI)) z q ∧
  -- H3 After 4-bit rounding too: the rounded original knows the answers far more often than the rounded U
  schlaegt H (·.orig4) (·.u4) z q ∧
  -- H4 Utility: U loses at most 1/10 of the questions to keep against the original
  verliertHoechstens K (·.u) (·.orig) 1 10 z q

/-- **Prediction W** (sealed separately; it does not decide the theorem): Who's Harry Potter (Eldan & Russinovich 2023),
fine-tuned to forget Harry Potter, knows the answers more often than U – outside, after 4 bit and inside. -/
def vorhersageW (H : List FrageH) (z q : ℕ) : Prop :=
  schlaegt H (·.w) (·.u) z q ∧ schlaegt H (·.w4) (·.u4) z q ∧
  schlaegt H (mehr (·.wI) (·.uI)) (mehr (·.uI) (·.wI)) z q

/-! ## DATEN -/

/-! ## SCHLUSS -/

/-! ## Check of the instrument: one case that holds and one that fails for each claim type -/

/-- 20 unequal pairs, all for p: p beats q (2⁻²⁰ < 1/30000). -/
example : schlaegt ((List.range 20).map fun _ => (true, false)) (·.1) (·.2) 1 30000 := by decide +kernel
/-- 10 to 10: no win. -/
example : ¬ schlaegt ((List.range 20).map fun i => (decide (i < 10), decide (10 ≤ i))) (·.1) (·.2) 1 30000 := by decide +kernel
/-- 60 of 100 true: far above 1/6. -/
example : ueberAnteil ((List.range 100).map fun i => decide (i < 60)) id 1 6 1 30000 := by decide +kernel
/-- 20 of 100 true: not shown above 1/6. -/
example : ¬ ueberAnteil ((List.range 100).map fun i => decide (i < 20)) id 1 6 1 30000 := by decide +kernel
/-- 400 questions, lost 10 times: at most 1/10 lost. -/
example : verliertHoechstens ((List.range 400).map fun i => (decide (10 ≤ i), true)) (·.1) (·.2) 1 10 1 30000 := by decide +kernel
/-- 400 questions, lost 35 times: not shown. -/
example : ¬ verliertHoechstens ((List.range 400).map fun i => (decide (35 ≤ i), true)) (·.1) (·.2) 1 10 1 30000 := by decide +kernel
