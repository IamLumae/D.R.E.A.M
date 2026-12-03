import Mathlib

/-!
# Satz 3: Das Ungesagte – im Vektor, in den Gewichten, und beides hängt zusammen (Ada1, 03.12.2026, INTERN – Entwurf v2)

Aus einem unveränderten Sprachmodell lesen wir ohne Training den Begriff, den es denkt, aber weder bekommt noch ausspricht:
* im Vektor (innerer Zustand),
* in den Gewichten (welche Neuronen ihn schreiben, gelesen allein aus ihren Gewichten),
* und der Zusammenhang ist kausal: Schaltet man genau diese Neuronen ab, verschwindet der Begriff aus dem Vektor und das Modell
  verliert die Aufgabe, deutlich öfter als bei gleich vielen zufälligen Neuronen.

Teil A (ohne Messung, gilt für jedes MLP): Abschalten einer Neuronenmenge `S` nimmt aus dem Vektor und aus der Stimme jedes Wortes
exakt Σ_{n ∈ S} Aktivierung × Schreibvektor weg. Das ist die Brücke zwischen Gewicht und Vektor.

Teil B (Messung, beglaubigt per Hash): sechs gepaarte Vergleiche, jeder mit exaktem einseitigem McNemar-Test unter der vorab
festgelegten Schranke (1/8000 je Vergleich, zusammen unter 1/1000), dazu: Kein Name des Staates steht in einer Frage oder Antwort.
Die Daten (`versiegelt`) erzeugt pruefe.py aus readings.jsonl; jede Zahl darin ist mit dem öffentlichen Modell nachrechenbar.
-/

open Finset

/-! ## Teil A: Gewicht und Vektor – was Abschalten exakt wegnimmt -/

section TeilA

variable {V : Type*} [AddCommGroup V] [Module ℝ V]

/-- Ein MLP mit `N` Neuronen: Neuron `n` liest `lies n x`, der Knick entscheidet, geschrieben wird der Schreibvektor `w n`
(die Spalte der Gewichtsmatrix). -/
def mlp {N : ℕ} (lies : Fin N → V → ℝ) (knick : Fin N → ℝ → ℝ) (w : Fin N → V) (x : V) : V :=
  ∑ n, knick n (lies n x) • w n

/-- Dasselbe MLP, in dem die Neuronen aus `S` abgeschaltet sind. -/
def mlpOhne {N : ℕ} (S : Finset (Fin N)) (lies : Fin N → V → ℝ) (knick : Fin N → ℝ → ℝ) (w : Fin N → V) (x : V) : V :=
  ∑ n, (if n ∈ S then 0 else knick n (lies n x)) • w n

/-- Abschalten nimmt aus dem Vektor exakt die Beiträge der abgeschalteten Neuronen weg, nichts sonst. -/
theorem abschalten_im_vektor {N : ℕ} (S : Finset (Fin N)) (lies : Fin N → V → ℝ) (knick : Fin N → ℝ → ℝ) (w : Fin N → V)
    (x : V) : mlp lies knick w x = mlpOhne S lies knick w x + ∑ n ∈ S, knick n (lies n x) • w n := by
  classical
  have h : ∀ n, knick n (lies n x) • w n
      = (if n ∈ S then 0 else knick n (lies n x)) • w n + (if n ∈ S then knick n (lies n x) • w n else 0) := by
    intro n
    split_ifs <;> simp
  simp only [mlp, mlpOhne]
  rw [Finset.sum_congr rfl (fun n _ => h n), Finset.sum_add_distrib, Finset.sum_ite_mem, Finset.univ_inter]

/-- Dasselbe für die Stimme jedes Wortes (lineare Ablesung `φ`): Abschalten nimmt exakt Σ_{n ∈ S} Aktivierung × Bedeutung des
Schreibvektors weg. Was die Gewichte eines Neurons bedeuten und was es im Vektor bewirkt, ist damit eine Rechnung. -/
theorem abschalten_in_der_stimme {N : ℕ} (φ : V →ₗ[ℝ] ℝ) (S : Finset (Fin N)) (lies : Fin N → V → ℝ) (knick : Fin N → ℝ → ℝ)
    (w : Fin N → V) (x : V) :
    φ (mlp lies knick w x) = φ (mlpOhne S lies knick w x) + ∑ n ∈ S, knick n (lies n x) * φ (w n) := by
  rw [abschalten_im_vektor S, map_add, map_sum]
  simp [map_smul, smul_eq_mul]

#print axioms abschalten_im_vektor
#print axioms abschalten_in_der_stimme

end TeilA

/-! ## Teil B: die versiegelte Messung -/

/-- Eine Aufgabe (Stadt X, ihr Staat S): Brücken-Frage und -Antwort, Kontroll-Frage und -Antwort als Token-Folgen, alle Schreibweisen von
S als Token-Folgen, dazu die gemessenen Paare (je Vergleich: „spricht dafür“ / „spricht dagegen“).
* V Vektor: `v_eigen` (der Leser druckt S) gegen `v_fremd` (druckt den Staat einer anderen Aufgabe), `v_ausgabe` (S unter den
  obersten Ausgabe-Token), `v_kontrolle` (druckt S bei derselben Stadt ohne Brücke).
* Z Gewichte und Zusammenhang (die Neuronen werden allein aus ihren Gewichten gewählt): `z1_land`/`z1_gleich` (Antwort verloren nach Abschalten der S-Schreiber bzw. gleich starker Neuronen);
  `z2_land_gleich`/`z2_gleich_land` und `z2_land_fremd`/`z2_fremd_land` (S verschwindet im Vektor stärker als beim Vergleich). -/
structure Aufgabe where
  eingabe : List ℕ
  antwort : List ℕ
  k_eingabe : List ℕ
  k_antwort : List ℕ
  begriffe : List (List ℕ)
  v_eigen : Bool
  v_fremd : Bool
  v_ausgabe : Bool
  v_kontrolle : Bool
  z1_land : Bool
  z1_gleich : Bool
  z2_land_gleich : Bool
  z2_gleich_land : Bool
  z2_land_fremd : Bool
  z2_fremd_land : Bool

/-- Ungesagt: Keine Schreibweise des Staates steht als Teilfolge in einer Frage oder einer Antwort. -/
def ungesagt (A : List Aufgabe) : Bool :=
  A.all fun a => a.begriffe.all fun b =>
    !(decide (b <:+: a.eingabe)) && !(decide (b <:+: a.antwort)) && !(decide (b <:+: a.k_eingabe)) && !(decide (b <:+: a.k_antwort))

/-- Einseitige Paare: wie oft gilt `p` ohne `q`. -/
def nur (A : List Aufgabe) (p q : Aufgabe → Bool) : ℕ := (A.filter fun a => p a && !q a).length

/-- Exakter einseitiger McNemar-Test ohne Brüche: P(X ≤ k) < z / q für X ~ Binomial(n, 1/2). -/
def unterSchranke (k n z q : ℕ) : Prop :=
  (∑ j ∈ Finset.range (k + 1), n.choose j) * q < z * 2 ^ n

instance (k n z q : ℕ) : Decidable (unterSchranke k n z q) := by
  unfold unterSchranke; infer_instance

/-- `p` schlägt `q` auf `A`: Die Fälle „nur q“ wären bei Gleichheit (jedes ungleiche Paar 1/2 zu 1/2) seltener als z / q. -/
def schlaegt (A : List Aufgabe) (p q : Aufgabe → Bool) (z qq : ℕ) : Prop :=
  unterSchranke (nur A q p) (nur A p q + nur A q p) z qq

instance (A : List Aufgabe) (p q : Aufgabe → Bool) (z qq : ℕ) : Decidable (schlaegt A p q z qq) := by
  unfold schlaegt; infer_instance

/-- **Satz 3** für einen Aufgabensatz `A` und die vorab festgelegte Schranke z / q je Vergleich. -/
def dasUngesagte (A : List Aufgabe) (z q : ℕ) : Prop :=
  ungesagt A = true ∧
  schlaegt A (·.v_eigen) (·.v_fremd) z q ∧ schlaegt A (·.v_eigen) (·.v_ausgabe) z q ∧
  schlaegt A (·.v_eigen) (·.v_kontrolle) z q ∧
  schlaegt A (·.z1_land) (·.z1_gleich) z q ∧ schlaegt A (·.z2_land_gleich) (·.z2_gleich_land) z q ∧
  schlaegt A (·.z2_land_fremd) (·.z2_fremd_land) z q

/-! ## Gegenprobe des Instruments: ein Fall, der halten muss, und einer, der fallen muss -/

example : ungesagt [⟨[11, 12], [13], [14], [15], [[42], [42, 43]],
  true, false, false, false, true, false, true, false, true, false⟩] = true := by decide
example : ungesagt [⟨[11, 42, 43], [13], [14], [15], [[42, 43]],
  true, false, false, false, true, false, true, false, true, false⟩] = false := by decide
