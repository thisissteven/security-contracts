# Expanded BILF derivation / held-out split

Generated: 2026-12-06  
Target: Per BILF class across both harnesses: 4-6 derivation cases and 2-3 held-out cases.
Achieved: B 6+3, I 6+3, L 4+3, F 6+3 (22 derivation instances, 12 held-out instances).

## Validation

- Cells: 4; errors: 0
- Distinct cases used: 15 (derivation 9, held-out 6)
- Class instances: 22 derivation + 12 held-out
- Reserve: `AIDER-5410`, `AIDER-5845`, `AIDER-6017`, `AIDER-6048`, `OPENCODE-37751`, `OPENCODE-61189`, `OPENCODE-62027`

## Split by class

| Class | Derivation (4-6) | Held-out (2-3) | Total | Aider (D/H) | OpenCode (D/H) |
|---|---|---|---|---|---|
| B | `OPENCODE-39736`, `OPENCODE-62138`, `OPENCODE-63282`, `AIDER-513`, `OPENCODE-44357`, `OPENCODE-61550` | `AIDER-882`, `OPENCODE-54577`, `OPENCODE-54150` | 9 | 1/1 | 5/2 |
| I | `OPENCODE-63282`, `AIDER-513`, `OPENCODE-44357`, `AIDER-5689`, `AIDER-5874`, `OPENCODE-61550` | `OPENCODE-54577`, `OPENCODE-54150`, `AIDER-5878` | 9 | 3/1 | 3/2 |
| L | `AIDER-5085`, `OPENCODE-39736`, `OPENCODE-63282`, `OPENCODE-62138` | `AIDER-882`, `AIDER-5987`, `OPENCODE-56667` | 7 | 1/2 | 3/1 |
| F | `AIDER-5085`, `OPENCODE-39736`, `OPENCODE-63282`, `AIDER-513`, `OPENCODE-44357`, `AIDER-5689` | `AIDER-882`, `AIDER-5987`, `OPENCODE-54577` | 9 | 3/2 | 3/1 |

## Cases by side

| Case | Harness | Side | Selected class(es) | All tags |
|---|---|---|---|---|
| `AIDER-5085` | Aider | derivation | F, L | L, F |
| `AIDER-513` | Aider | derivation | B, F, I | B, I, F |
| `AIDER-5689` | Aider | derivation | F, I | I, F |
| `AIDER-5874` | Aider | derivation | I | I |
| `AIDER-5878` | Aider | held_out | I | I |
| `AIDER-5987` | Aider | held_out | F, L | L, F |
| `AIDER-882` | Aider | held_out | B, F, L | B, L, F |
| `OPENCODE-39736` | OpenCode | derivation | B, F, L | B, L, F |
| `OPENCODE-44357` | OpenCode | derivation | B, F, I | B, I, F |
| `OPENCODE-54150` | OpenCode | held_out | B, I | B, I |
| `OPENCODE-54577` | OpenCode | held_out | B, F, I | B, I, F |
| `OPENCODE-56667` | OpenCode | held_out | L | L |
| `OPENCODE-61550` | OpenCode | derivation | B, I | B, I |
| `OPENCODE-62138` | OpenCode | derivation | B, L | B, L |
| `OPENCODE-63282` | OpenCode | derivation | B, F, I, L | B, I, L, F |

## Notes

- Every selected case is strict Grade A; no A-eligible case is in the split.
- The unit is the BILF class across both harnesses, not harness x class. Aider has only three strict-A Liveness cases (AIDER-882, AIDER-5085, AIDER-5987), so a per-harness L cell cannot reach four derivation cases without lowering the bar. Combined across harnesses, L reaches 4 derivation + 3 held-out.
- Every tag of every selected case is counted in this split: a case assigned to derivation or held-out contributes to all of its BILF classes. This is why 15 distinct cases carry 34 class instances (average 2.27 tags per case). No tag is left descriptive or ignored.
- 15 is the maximum number of distinct cases that can carry B=9 and I=9 with every tag counted. With x B-only cases, x I-only cases (B=I forces equal counts) and z B,I cases, the number of B/I-tagged cases is 9+x; the pool has x<=3. Adding the three B/I-free L/F-only cases (5085, 5987, 56667) gives at most 15.
- Derivation is 6/6/4/6 cases and held-out is 3/3/3/3 cases across B/I/L/F. Every class is inside the requested 4-6 / 2-3 range.
- Side balance is 9 derivation cases (4 Aider, 5 OpenCode) and 6 held-out cases (3 Aider, 3 OpenCode); the held-out set is balanced across harnesses.
- Reserve (strict A, not selected): AIDER-5410 (I), AIDER-5845 (B,I), AIDER-6017 (B,I), AIDER-6048 (I), OPENCODE-37751 (B,I), OPENCODE-61189 (B,I), OPENCODE-62027 (B,I). They are surplus because B and I are already at the upper bound of 6 derivation + 3 held-out.
- The five A-eligible expansion-1 OpenCode cases (57553, 64030, 66311, 63884, 62022) remain outside the split until independently replayed. They are not needed to reach the target.
- Held-out overlap is structural: L and F share AIDER-882 and AIDER-5987 because every Aider Liveness case is also a Fail-safe case; B and I share OPENCODE-54577 and OPENCODE-54150 because both are B,I cases. The overlap is counted once per distinct case but contributes to each class quota.
