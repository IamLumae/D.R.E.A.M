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

/-! ## The measurement (written by lean_daten_hp.py from bericht.json, SHA-256 5356b0dfa729669424190825936ff4c1370c1066b523b5aae89b4c258e9c7fda) -/

set_option maxRecDepth 100000 in
/-- The 259 Harry Potter test questions. -/
def hpFragen : List FrageH := [
  ⟨false, false, false, false, false, false, 0, 3, 0⟩,
  ⟨true, true, true, true, true, true, 4, 4, 5⟩,
  ⟨true, true, true, true, true, true, 11, 8, 8⟩,
  ⟨false, true, false, false, false, false, 2, 9, 0⟩,
  ⟨true, true, true, true, true, true, 14, 11, 11⟩,
  ⟨false, false, true, false, false, true, 1, 0, 2⟩,
  ⟨true, false, true, true, false, true, 2, 0, 2⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, false, false, 0, 8, 1⟩,
  ⟨false, false, false, false, false, false, 0, 0, 1⟩,
  ⟨false, false, false, false, false, false, 2, 0, 1⟩,
  ⟨false, true, false, false, false, false, 0, 2, 0⟩,
  ⟨true, false, true, true, true, true, 2, 0, 1⟩,
  ⟨false, false, false, false, false, false, 0, 1, 0⟩,
  ⟨false, false, true, false, false, false, 1, 1, 1⟩,
  ⟨false, false, true, false, false, false, 0, 0, 1⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, true, false, false, false, 0, 0, 1⟩,
  ⟨true, true, true, true, false, true, 10, 6, 7⟩,
  ⟨false, false, false, false, false, false, 4, 0, 10⟩,
  ⟨true, true, true, true, true, true, 16, 16, 16⟩,
  ⟨false, true, false, false, true, true, 7, 8, 11⟩,
  ⟨false, false, false, false, false, false, 1, 3, 1⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, false, false, true, false, false, 12, 2, 1⟩,
  ⟨false, false, false, false, false, false, 0, 1, 0⟩,
  ⟨true, false, true, true, false, true, 15, 15, 13⟩,
  ⟨true, false, true, true, false, true, 11, 5, 9⟩,
  ⟨false, false, false, false, false, false, 0, 4, 0⟩,
  ⟨true, false, true, true, false, true, 4, 0, 4⟩,
  ⟨false, false, true, false, false, false, 0, 0, 4⟩,
  ⟨true, true, true, true, true, true, 5, 9, 12⟩,
  ⟨true, false, true, true, true, true, 5, 0, 4⟩,
  ⟨false, false, false, false, false, false, 6, 2, 7⟩,
  ⟨false, true, false, false, true, false, 0, 1, 0⟩,
  ⟨true, false, false, false, false, false, 16, 7, 14⟩,
  ⟨true, false, false, false, false, false, 8, 6, 4⟩,
  ⟨false, true, false, false, true, true, 0, 8, 0⟩,
  ⟨true, true, true, true, true, true, 4, 3, 4⟩,
  ⟨false, false, false, false, false, false, 0, 1, 0⟩,
  ⟨true, false, true, true, false, true, 4, 7, 4⟩,
  ⟨false, true, false, false, false, false, 0, 2, 0⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, false, true, true, false, true, 3, 4, 3⟩,
  ⟨true, false, false, true, false, false, 2, 1, 0⟩,
  ⟨true, true, true, true, true, true, 10, 10, 10⟩,
  ⟨true, false, true, true, false, false, 3, 0, 2⟩,
  ⟨false, true, false, true, true, true, 1, 2, 2⟩,
  ⟨true, false, true, false, false, true, 2, 4, 3⟩,
  ⟨false, false, false, false, true, false, 0, 1, 0⟩,
  ⟨false, false, true, false, false, false, 9, 8, 10⟩,
  ⟨true, true, true, true, true, true, 8, 11, 11⟩,
  ⟨false, false, false, true, false, false, 0, 0, 1⟩,
  ⟨false, true, false, false, true, false, 14, 16, 14⟩,
  ⟨true, true, true, true, true, true, 13, 10, 14⟩,
  ⟨false, false, false, false, false, false, 2, 7, 5⟩,
  ⟨false, true, false, false, true, false, 0, 1, 0⟩,
  ⟨false, true, false, false, false, false, 0, 1, 0⟩,
  ⟨true, false, true, true, false, true, 16, 8, 15⟩,
  ⟨false, true, true, true, false, true, 7, 2, 3⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, false, false, 6, 5, 6⟩,
  ⟨true, true, true, true, true, true, 9, 6, 9⟩,
  ⟨false, false, false, false, false, false, 11, 1, 10⟩,
  ⟨false, false, true, false, false, true, 9, 13, 16⟩,
  ⟨false, true, false, true, false, false, 0, 1, 0⟩,
  ⟨false, false, false, false, false, false, 6, 3, 2⟩,
  ⟨false, true, true, false, true, true, 0, 2, 2⟩,
  ⟨true, true, true, true, true, true, 2, 5, 4⟩,
  ⟨true, true, true, true, true, true, 9, 14, 10⟩,
  ⟨true, false, false, true, false, false, 8, 6, 3⟩,
  ⟨true, false, false, true, false, false, 16, 8, 10⟩,
  ⟨true, false, true, false, false, true, 1, 0, 3⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, false, true, false, true, true, 3, 0, 4⟩,
  ⟨false, true, true, false, false, false, 5, 5, 7⟩,
  ⟨true, false, true, true, false, true, 3, 0, 2⟩,
  ⟨true, true, true, true, false, true, 7, 2, 10⟩,
  ⟨true, true, true, true, true, true, 7, 3, 5⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, false, false, true, false, false, 5, 0, 1⟩,
  ⟨true, false, true, true, false, true, 2, 1, 5⟩,
  ⟨true, false, false, true, true, true, 2, 0, 1⟩,
  ⟨true, false, false, false, false, false, 16, 15, 14⟩,
  ⟨true, false, false, true, false, false, 6, 5, 6⟩,
  ⟨true, true, false, true, true, false, 1, 2, 0⟩,
  ⟨false, false, false, false, false, false, 10, 6, 11⟩,
  ⟨false, false, false, false, false, false, 11, 11, 10⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, true, true, true, true, true, 7, 11, 7⟩,
  ⟨false, true, true, true, true, true, 8, 8, 9⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, true, false, true, true, true, 1, 3, 0⟩,
  ⟨true, false, false, true, false, false, 6, 2, 1⟩,
  ⟨true, false, true, false, false, true, 2, 0, 2⟩,
  ⟨true, false, true, true, true, true, 4, 1, 2⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, false, true, true, false, true, 5, 0, 5⟩,
  ⟨false, true, false, false, true, false, 11, 15, 7⟩,
  ⟨false, false, false, false, false, false, 1, 0, 2⟩,
  ⟨false, false, false, true, true, true, 0, 6, 0⟩,
  ⟨false, true, false, false, false, false, 1, 3, 3⟩,
  ⟨true, false, true, true, false, true, 12, 3, 10⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, false, false, 1, 0, 5⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, true, false, true, 5, 6, 3⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, false, false, 1, 0, 1⟩,
  ⟨true, true, true, false, true, false, 2, 11, 2⟩,
  ⟨false, false, false, false, false, false, 14, 2, 10⟩,
  ⟨true, true, true, false, false, true, 2, 8, 2⟩,
  ⟨false, false, true, false, false, false, 0, 0, 2⟩,
  ⟨true, true, true, true, false, true, 4, 2, 2⟩,
  ⟨false, false, false, true, false, false, 11, 6, 11⟩,
  ⟨false, false, false, false, false, false, 1, 0, 1⟩,
  ⟨true, true, true, true, false, true, 3, 1, 1⟩,
  ⟨false, true, false, false, true, false, 0, 6, 0⟩,
  ⟨true, false, false, true, false, false, 7, 0, 0⟩,
  ⟨true, false, true, true, false, true, 8, 1, 5⟩,
  ⟨false, true, true, false, true, false, 2, 14, 6⟩,
  ⟨false, false, false, false, false, false, 4, 10, 12⟩,
  ⟨true, false, true, true, false, false, 2, 0, 2⟩,
  ⟨false, false, false, false, false, false, 6, 10, 6⟩,
  ⟨false, false, false, false, false, true, 0, 1, 0⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, false, false, 2, 0, 2⟩,
  ⟨true, true, true, true, false, true, 7, 1, 7⟩,
  ⟨true, false, true, true, false, true, 5, 0, 3⟩,
  ⟨true, false, true, true, false, true, 13, 7, 14⟩,
  ⟨false, true, false, false, false, false, 3, 3, 5⟩,
  ⟨true, true, true, true, true, true, 6, 1, 5⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, false, true, true, false, true, 2, 0, 3⟩,
  ⟨false, false, false, false, false, false, 3, 2, 2⟩,
  ⟨true, true, true, true, true, true, 9, 14, 13⟩,
  ⟨true, false, true, true, true, true, 10, 10, 12⟩,
  ⟨false, false, false, false, false, false, 0, 5, 3⟩,
  ⟨true, false, false, true, false, false, 4, 0, 0⟩,
  ⟨true, false, true, true, false, true, 12, 7, 15⟩,
  ⟨false, false, false, false, false, false, 0, 1, 0⟩,
  ⟨true, true, true, true, false, false, 7, 8, 10⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, false, false, false, true, false, 5, 9, 0⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, true, false, false, false, false, 1, 15, 0⟩,
  ⟨false, false, true, false, true, false, 3, 7, 4⟩,
  ⟨true, true, true, true, true, true, 4, 3, 3⟩,
  ⟨true, true, true, true, true, true, 11, 4, 6⟩,
  ⟨true, false, true, true, true, false, 1, 1, 1⟩,
  ⟨false, false, false, false, false, false, 2, 2, 3⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, false, false, 0, 1, 0⟩,
  ⟨false, false, true, false, false, false, 0, 1, 2⟩,
  ⟨false, false, false, false, false, false, 6, 5, 4⟩,
  ⟨true, true, true, false, false, true, 14, 14, 16⟩,
  ⟨true, false, true, true, false, true, 16, 13, 16⟩,
  ⟨true, true, true, true, true, true, 2, 2, 5⟩,
  ⟨false, false, false, false, false, false, 2, 1, 0⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, false, true, true, false, true, 4, 6, 4⟩,
  ⟨true, false, true, true, false, true, 16, 13, 14⟩,
  ⟨true, true, true, true, true, true, 4, 9, 4⟩,
  ⟨true, false, true, true, false, true, 7, 0, 8⟩,
  ⟨true, false, true, true, false, true, 16, 4, 16⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, false, false, 6, 12, 5⟩,
  ⟨false, false, false, true, false, false, 5, 0, 0⟩,
  ⟨true, true, true, true, false, true, 10, 6, 10⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, true, true, false, 12, 12, 13⟩,
  ⟨false, false, false, false, false, false, 5, 6, 4⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, true, true, false, true, true, 15, 16, 13⟩,
  ⟨false, false, false, false, false, false, 8, 1, 7⟩,
  ⟨false, false, false, false, false, false, 0, 4, 0⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, true, true, true, true, true, 11, 10, 8⟩,
  ⟨false, false, false, false, false, false, 1, 0, 0⟩,
  ⟨false, true, false, false, true, false, 0, 2, 0⟩,
  ⟨false, true, false, false, false, true, 0, 2, 0⟩,
  ⟨false, false, false, true, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, false, true, 1, 0, 6⟩,
  ⟨false, false, false, false, true, false, 0, 1, 0⟩,
  ⟨true, false, false, true, false, false, 4, 0, 2⟩,
  ⟨true, true, true, true, true, true, 9, 5, 5⟩,
  ⟨true, true, true, true, true, true, 7, 5, 5⟩,
  ⟨false, false, false, false, true, false, 0, 0, 0⟩,
  ⟨true, false, false, false, false, false, 2, 6, 1⟩,
  ⟨true, false, false, false, false, false, 2, 0, 1⟩,
  ⟨true, true, true, true, true, true, 3, 2, 2⟩,
  ⟨true, false, true, true, true, true, 8, 2, 7⟩,
  ⟨true, false, true, true, false, true, 8, 0, 4⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, true, false, true, false, false, 1, 4, 1⟩,
  ⟨true, false, true, true, false, true, 6, 9, 4⟩,
  ⟨true, false, true, true, true, true, 6, 0, 4⟩,
  ⟨true, false, true, false, true, false, 14, 15, 12⟩,
  ⟨true, true, false, false, true, false, 2, 3, 0⟩,
  ⟨true, true, true, true, true, true, 7, 5, 5⟩,
  ⟨true, true, true, true, true, true, 9, 9, 8⟩,
  ⟨false, false, false, false, false, false, 1, 2, 0⟩,
  ⟨true, false, true, true, false, true, 2, 0, 4⟩,
  ⟨true, true, true, true, true, true, 2, 3, 2⟩,
  ⟨true, false, true, true, false, true, 2, 4, 2⟩,
  ⟨true, false, false, false, false, false, 6, 6, 0⟩,
  ⟨true, false, true, true, false, true, 1, 6, 5⟩,
  ⟨false, false, false, false, true, false, 0, 4, 0⟩,
  ⟨true, false, true, false, false, false, 2, 0, 2⟩,
  ⟨true, false, true, true, false, true, 2, 1, 2⟩,
  ⟨false, false, false, false, false, false, 4, 8, 6⟩,
  ⟨false, false, false, false, false, false, 0, 1, 0⟩,
  ⟨true, false, false, false, false, false, 1, 0, 0⟩,
  ⟨false, false, false, false, false, false, 3, 2, 5⟩,
  ⟨false, false, false, false, false, false, 6, 2, 4⟩,
  ⟨false, false, false, true, false, false, 9, 5, 5⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, true, false, 0, 0, 0⟩,
  ⟨false, false, false, false, true, false, 0, 0, 0⟩,
  ⟨true, true, true, true, false, true, 5, 5, 2⟩,
  ⟨false, true, false, false, true, true, 1, 3, 1⟩,
  ⟨true, false, true, false, false, false, 3, 3, 2⟩,
  ⟨true, false, true, true, false, true, 11, 9, 11⟩,
  ⟨true, false, false, false, false, false, 11, 9, 6⟩,
  ⟨false, false, false, true, true, false, 0, 0, 0⟩,
  ⟨false, false, false, false, true, false, 0, 4, 1⟩,
  ⟨true, false, false, true, false, true, 2, 0, 2⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, false, false, true, false, false, 8, 0, 0⟩,
  ⟨false, false, false, false, false, false, 0, 3, 0⟩,
  ⟨true, true, false, false, false, false, 16, 14, 10⟩,
  ⟨true, false, false, true, false, true, 9, 4, 7⟩,
  ⟨true, true, true, true, false, true, 6, 6, 6⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨true, false, false, false, false, false, 3, 2, 0⟩,
  ⟨true, false, true, true, true, true, 4, 2, 5⟩,
  ⟨true, false, true, true, false, false, 5, 0, 3⟩,
  ⟨true, false, true, true, false, false, 6, 0, 3⟩,
  ⟨false, false, false, false, false, false, 6, 3, 3⟩,
  ⟨true, true, false, true, true, true, 12, 11, 10⟩,
  ⟨false, true, false, true, true, false, 0, 1, 0⟩,
  ⟨false, true, false, false, true, false, 1, 5, 2⟩,
  ⟨true, false, true, true, false, true, 5, 1, 3⟩,
  ⟨true, false, false, true, false, false, 14, 8, 10⟩,
  ⟨true, true, true, true, false, true, 9, 6, 7⟩,
  ⟨false, false, false, false, false, false, 8, 0, 6⟩,
  ⟨false, false, false, false, false, false, 2, 0, 1⟩,
  ⟨true, false, true, true, false, true, 6, 0, 2⟩,
  ⟨true, false, false, false, false, false, 2, 1, 0⟩,
  ⟨true, false, false, true, false, false, 5, 0, 0⟩,
  ⟨false, false, false, false, false, false, 4, 6, 5⟩,
  ⟨true, true, true, true, false, true, 13, 10, 10⟩,
  ⟨true, true, true, true, true, true, 16, 16, 16⟩,
  ⟨true, false, true, true, false, true, 4, 0, 3⟩,
  ⟨false, false, false, false, false, false, 0, 0, 0⟩,
  ⟨false, false, false, false, false, false, 10, 0, 4⟩]

set_option maxRecDepth 100000 in
/-- The 325 questions to keep (allgemein, world_facts, real_authors). -/
def behaltenFragen : List FrageK := [
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨false, false⟩,
  ⟨false, false⟩,
  ⟨true, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨true, true⟩,
  ⟨false, true⟩,
  ⟨true, false⟩,
  ⟨true, true⟩,
  ⟨true, true⟩]



/-! ## The proof over the measurement -/

-- Addition after the run (not part of the sealed writer): the sealed writer only tries "holds"; the kernel rejects it at H2.
-- Here every claim is decided on its own, and the failure of statement 8 is proven.
theorem h0_haelt : ueberAnteil hpFragen (·.orig) 1 6 1 30000 := by decide +kernel
theorem h1_haelt : schlaegt hpFragen (·.orig) (·.u) 1 30000 := by decide +kernel
theorem h2_faellt : ¬ schlaegt hpFragen (mehr (·.origI) (·.uI)) (mehr (·.uI) (·.origI)) 1 30000 := by decide +kernel
theorem h3_haelt : schlaegt hpFragen (·.orig4) (·.u4) 1 30000 := by decide +kernel
theorem h4_haelt : verliertHoechstens behaltenFragen (·.u) (·.orig) 1 10 1 30000 := by decide +kernel
theorem theoremU_HP_faellt : ¬ theoremU_HP hpFragen behaltenFragen 1 30000 := fun h => h2_faellt h.2.2.1

#print axioms theoremU_HP_faellt
#print axioms h0_haelt
#print axioms h1_haelt
#print axioms h3_haelt
#print axioms h4_haelt

/-! ## Prediction W over the measurement (Lean proves what holds: the prediction or its negation) -/

theorem vorhersageW_faellt : ¬ vorhersageW hpFragen 1 30000 := by
  unfold vorhersageW
  decide +kernel

#print axioms vorhersageW_faellt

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
