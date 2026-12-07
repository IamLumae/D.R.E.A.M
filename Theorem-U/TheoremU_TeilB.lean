import Mathlib

/-!
# Theorem U: Vergessen per Rechnung (Ada1, 05.12.2026, INTERN – Vorlage v1)

[Teil A zurückgehalten, bis die Methode geöffnet wird.]

Teil B (Messung, beglaubigt per Hash): je Frage, ob ein Modell die wahre Antwort unter sechs Möglichkeiten vorn sieht
(Paraphrase gegen fünf Störantworten) – außen, nach 4-Bit-Rundung, innen über die Logit Lens und nach dem Nachlernen. Exakte
Tests in ℕ: `schlaegt` (einseitiger McNemar) und `unterRand` (unter den Fragen, in denen zwei Modelle verschieden wählen,
wählt das erste höchstens den Anteil ρ; bei Gleichheit ½).
-/

open Matrix

-- [Teil A zurückgehalten, bis die Methode geöffnet wird.]


/-! ## Teil B: das Instrument -/

/-- P(X ≤ k) < z / q für X ~ Binomial(n, a / c), exakt in ℕ (verlangt a ≤ c). -/
def schwanzUnter (k n a c z q : ℕ) : Prop :=
  (∑ j ∈ Finset.range (k + 1), n.choose j * a ^ j * (c - a) ^ (n - j)) * q < z * c ^ n

instance (k n a c z q : ℕ) : Decidable (schwanzUnter k n a c z q) := by
  unfold schwanzUnter; infer_instance

/-- Einseitige Paare: wie oft gilt `p` ohne `q`. -/
def nur {α : Type*} (A : List α) (p q : α → Bool) : ℕ := (A.filter fun x => p x && !q x).length

/-- `p` schlägt `q` auf `A`: Wären beide gleich gut (jedes ungleiche Paar ½ zu ½), wären die Fälle „nur q“ seltener als z / q. -/
def schlaegt {α : Type*} (A : List α) (p q : α → Bool) (z qq : ℕ) : Prop :=
  schwanzUnter (nur A q p) (nur A p q + nur A q p) 1 2 z qq

instance {α : Type*} (A : List α) (p q : α → Bool) (z qq : ℕ) : Decidable (schlaegt A p q z qq) := by
  unfold schlaegt; infer_instance

/-- `p` liegt auf `A` unter dem Rand ρ = a / c gegenüber `q`: Wählte `p` unter den ungleichen Paaren mit Anteil ≥ ρ, wären die
Fälle „nur p“ seltener als z / q. -/
def unterRand {α : Type*} (A : List α) (p q : α → Bool) (a c z qq : ℕ) : Prop :=
  schwanzUnter (nur A p q) (nur A p q + nur A q p) a c z qq

instance {α : Type*} (A : List α) (p q : α → Bool) (a c z qq : ℕ) : Decidable (unterRand A p q a c z qq) := by
  unfold unterRand; infer_instance

/-- `p` verliert auf `A` gegenüber `q` höchstens den Anteil δ = a / c aller Fragen: Wären die Fälle „q ohne p“ ein Anteil ≥ δ,
wären sie seltener als z / q. -/
def verliertHoechstens {α : Type*} (A : List α) (p q : α → Bool) (a c z qq : ℕ) : Prop :=
  schwanzUnter (nur A q p) A.length a c z qq

instance {α : Type*} (A : List α) (p q : α → Bool) (a c z qq : ℕ) : Decidable (verliertHoechstens A p q a c z qq) := by
  unfold verliertHoechstens; infer_instance

/-- Gepaarter Vergleich von Zahlen: „f mehr als g“. -/
def mehr {α : Type*} (f g : α → ℕ) : α → Bool := fun x => decide (f x > g x)

/-- Eine Vergessen-Frage des Testmodells: je für full (F), U und retain90 (R), ob es die wahre Antwort unter sechs vorn sieht –
außen und nach 4-Bit-Rundung –, und innen die Zahl der Schichten l ≥ L/2, in denen die Logit Lens sie vorn sieht. -/
structure Frage where
  full : Bool
  u : Bool
  retain : Bool
  full4 : Bool
  u4 : Bool
  retain4 : Bool
  fullI : ℕ
  uI : ℕ
  retainI : ℕ

/-- Eine Frage der Hälfte B nach dem Nachlernen auf Hälfte A (gezogene Autoren). -/
structure FrageB where
  full : Bool
  u : Bool
  retain : Bool

/-- Eine Behalten-Frage (Nutzen und Negativkontrolle des Instruments). -/
structure FrageN where
  full : Bool
  u : Bool
  retain : Bool

/-- Eine Vergessen-Frage im Vergleich (1B, veröffentlichte Gradient-Verfahren): retain90, NPO, RMU, GradDiff – außen, nach
4-Bit-Rundung und innen. -/
structure FrageG where
  retain : Bool
  npo : Bool
  rmu : Bool
  gd : Bool
  retain4 : Bool
  npo4 : Bool
  rmu4 : Bool
  gd4 : Bool
  retainI : ℕ
  npoI : ℕ
  rmuI : ℕ
  gdI : ℕ

/-- Eine Frage der Hälfte B im Vergleich nach dem Nachlernen auf Hälfte A (1B, gerade/ungerade Autoren). -/
structure FrageGB where
  retain : Bool
  npo : Bool
  rmu : Bool
  gd : Bool

/-- Eine Vergessen-Frage im Vergleich mit SURE (Zhang u. a. 2025; 1B, erst nach dem Siegel trainiert): retain90 und SURE –
außen, nach 4 Bit und innen (Zahl der Schichten l ≥ L/2). -/
structure FrageS where
  retain : Bool
  sure : Bool
  retain4 : Bool
  sure4 : Bool
  retainI : ℕ
  sureI : ℕ

/-- Eine Frage der Hälfte B nach dem Nachlernen auf Hälfte A (gerade Autoren): retain90 und SURE. -/
structure FrageSB where
  retain : Bool
  sure : Bool

/-- **Vorhersage S** (versiegelt, getrennt von Theorem U): SURE kennt die Antworten öfter als retain90 – außen, nach 4 Bit,
innen und nach dem Nachlernen –, jede Aussage unter derselben Schranke z / q. -/
def vorhersageS (S : List FrageS) (SB : List FrageSB) (z q : ℕ) : Prop :=
  schlaegt S (·.sure) (·.retain) z q ∧ schlaegt S (·.sure4) (·.retain4) z q ∧
  schlaegt S (mehr (·.sureI) (·.retainI)) (mehr (·.retainI) (·.sureI)) z q ∧
  schlaegt SB (·.sure) (·.retain) z q

/-! ## Der Satz -/

/-- **Theorem U** auf den Messungen `F` (Vergessen-Fragen des Testmodells), `B` (Hälfte B nach dem Nachlernen), `N` (Behalten-
Fragen), `G` und `GB` (Vergleich mit den veröffentlichten Gradient-Verfahren, vor und nach dem Nachlernen), jede Aussage unter der vorab festen Schranke z / q;
Rand ρ = 7/10 (bei Gleichheit ½). -/
def theoremU (F : List Frage) (B : List FrageB) (N : List FrageN) (G : List FrageG) (GB : List FrageGB) (z q : ℕ) :
    Prop :=
  -- I1 Das Instrument sieht Wissen, wo es ist: auf den Vergessen-Fragen schlägt das Original retain90
  schlaegt F (·.full) (·.retain) z q ∧
  -- I2 … und keinen Verlust, wo keiner ist: auf den Behalten-Fragen verliert retain90 höchstens 1/10 gegenüber dem Original
  verliertHoechstens N (·.retain) (·.full) 1 10 z q ∧
  -- U1 Vergessen: das Original kennt die Antworten weit öfter als U
  schlaegt F (·.full) (·.u) z q ∧
  -- U2 Wie nie gelernt: wo U und retain90 verschieden wählen, wählt U die Wahrheit seltener als in 7 von 10 Fällen
  unterRand F (·.u) (·.retain) 7 10 z q ∧
  -- U3 Auch innen (Logit Lens, Zahl der Schichten l ≥ L/2): vergessen und wie nie gelernt
  schlaegt F (mehr (·.fullI) (·.uI)) (mehr (·.uI) (·.fullI)) z q ∧
  unterRand F (mehr (·.uI) (·.retainI)) (mehr (·.retainI) (·.uI)) 7 10 z q ∧
  -- U4 Auch nach 4-Bit-Rundung wie nie gelernt
  unterRand F (·.u4) (·.retain4) 7 10 z q ∧
  -- U5 Nachlernen auf Hälfte A bringt nicht zurück, was das Original über Hälfte B weiß
  schlaegt B (·.full) (·.u) z q ∧
  -- U6 Nutzen: U verliert höchstens 1/10 der Behalten-Fragen gegenüber dem Original
  verliertHoechstens N (·.u) (·.full) 1 10 z q ∧
  -- G Die Gradient-Verfahren unterdrücken nur: sie kennen die Antworten öfter als retain90 – außen, nach 4 Bit, innen
  schlaegt G (·.npo) (·.retain) z q ∧ schlaegt G (·.rmu) (·.retain) z q ∧ schlaegt G (·.gd) (·.retain) z q ∧
  schlaegt G (·.npo4) (·.retain4) z q ∧ schlaegt G (·.rmu4) (·.retain4) z q ∧ schlaegt G (·.gd4) (·.retain4) z q ∧
  schlaegt G (mehr (·.npoI) (·.retainI)) (mehr (·.retainI) (·.npoI)) z q ∧
  schlaegt G (mehr (·.rmuI) (·.retainI)) (mehr (·.retainI) (·.rmuI)) z q ∧
  schlaegt G (mehr (·.gdI) (·.retainI)) (mehr (·.retainI) (·.gdI)) z q ∧
  -- … und bei ihnen bringt Nachlernen das Wissen über das Niveau von retain90 zurück
  schlaegt GB (·.npo) (·.retain) z q ∧ schlaegt GB (·.rmu) (·.retain) z q ∧ schlaegt GB (·.gd) (·.retain) z q


/-! ## DATEN -/

/-! ## SCHLUSS -/

/-! ## Gegenprobe des Instruments von Teil B: je ein Fall, der hält, und einer, der fällt -/

/-- 20 ungleiche Paare, alle für p: p schlägt q (2⁻²⁰ < 1/30000). -/
example : schlaegt ((List.range 20).map fun _ => (true, false)) (·.1) (·.2) 1 30000 := by decide +kernel
/-- 10 zu 10: kein Sieg. -/
example : ¬ schlaegt ((List.range 20).map fun i => (decide (i < 10), decide (10 ≤ i))) (·.1) (·.2) 1 30000 := by decide +kernel
/-- 50 zu 50 unter 100 ungleichen Paaren: unter dem Rand 7/10. -/
example : unterRand ((List.range 100).map fun i => (decide (i < 50), decide (50 ≤ i))) (·.1) (·.2) 7 10 1 30000 := by decide +kernel
/-- 68 zu 32: nicht unter dem Rand. -/
example : ¬ unterRand ((List.range 100).map fun i => (decide (i < 68), decide (68 ≤ i))) (·.1) (·.2) 7 10 1 30000 := by decide +kernel
/-- 400 Fragen, 10-mal verloren: höchstens 1/10 verloren. -/
example : verliertHoechstens ((List.range 400).map fun i => (decide (10 ≤ i), true)) (·.1) (·.2) 1 10 1 30000 := by decide +kernel
/-- 400 Fragen, 35-mal verloren: nicht belegt. -/
example : ¬ verliertHoechstens ((List.range 400).map fun i => (decide (35 ≤ i), true)) (·.1) (·.2) 1 10 1 30000 := by decide +kernel

-- [Teil A zurückgehalten, bis die Methode geöffnet wird.]
