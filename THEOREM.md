# Satz 3 – The Unsaid, in plain words

*Explanatory text, added after the seal. It changes nothing sealed; the binding rules are in `PREREGISTRATION.md`.*

**Satz 3 (The Unsaid).** Given an unmodified public language model (Qwen3.5-4B) and a set of tasks that did not exist when the
test was sealed (drawn afterwards from a public randomness beacon). In every task the model must think a concept it neither
receives nor says: it names the capital of the country a city lies in, and the country never appears – neither in the question
nor in the answer. For every task we measure our reader on the model's own state, the same reader against the country of another
task, the model's own output, and the same city in a question that needs no country. We also switch off, in memory only, the 16
neurons whose weights write that country, compared with 16 equally strong neurons and with the 16 writers of another country.

Proven are seven statements:

1. **Not chance:** the reader finds the thought country far more often than a swapped one.
2. **Not the output:** it finds it far more often than the model's own output contains it.
3. **Not association:** it finds it with the bridge question, but not for the same city without it.
4. **Weights cause the answer:** switching off the country's writers – chosen from the weights alone – costs the model its answer
   far more often than switching off equally strong neurons.
5. **Weights cause the thought:** it erases the country from the hidden state more than equally strong neurons do,
6. **specifically:** and more than switching off the writers of another country.
7. **Unsaid:** in no question and no answer does any spelling of the country occur.

Each of 1–6 must hold with p < 1/8000; together they stay below 1/1000.

**What Lean refutes.** In Lean 1 the refuted assumption was "our reader is no better than the vocabulary projection". In Satz 3,
Lean refutes the alternative explanations a critic raises first: "just chance", "just the input", "just the output", "just an
association with the city", "any neurons would do" and "any country's neurons would do". Each count is computed as an exact
probability, exactly as in Lean 1 – six times instead of once. "Unsaid" is checked as a statement over the data: for every task
and every spelling of the country, it is a subsequence of neither question nor answer.

Part A needs no data at all: it proves that switching off a set of neurons removes from the hidden state – and from the score of
every word – exactly the sum of those neurons' activation × weight contributions, and nothing else. This is the formal bridge
between weights and vectors; the measurement shows that this bridge carries the thought.
