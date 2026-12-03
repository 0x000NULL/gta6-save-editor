# empirical - propagation rules inferred from data only

Status 2026-12-03: a data-only cross-check of 2026-12-01, kept as such. The code-read runner (runner.md,
runner_sim.py, the Runner of REPO/storyskip.js) replaced it and was confirmed live on 2026-12-02. The baked-in default
scratch folder of empirical_replay.py is now H:/GTA6/research-scratch.

Angle: independent cross-check. Not used: disassembly, SP/re-vm/NOTES.md runner section, other agents' findings.
Used: SP/live-rounds.json, SP/a47.json (link lists A/B, node types, '#b5184450', properties ced85689 / e64e0807),
SP/flowsum.py saves (in-progress rows with ActivationCount + flags, finished list 'act'), SP/vclog-copy.txt, SP/dada.json ('#3ed8929d').
Tool: research/pso/empirical_replay.py (stdlib only, read-only, about 10 s for `all`; `rounds` alone < 1 s).
Default scratch folder path is baked in; override with --sp DIR or env FLOW_SP.

## Rule-set (best one; R1..R9)
Port names: option1 = bc3baa01. "post(X, p)" = PostNodeEvent(X, kind 0, port p). In live-rounds.json the port is a decimal int
(3158026753 = 0xbc3baa01), node keys in a47.json are decimal strings.

| # | Rule | Evidence (confirmed / contradicted) |
|---|------|-------------------------------------|
| R1 | post(X,p) on an active X: X leaves the active set | 26 / 0 (replay); 27 of 27 posted nodes absent from 'after' (independent count) |
| R2 | every list-B target of (X,p) is removed from the active set and written to the finished list ("killed"); killing a node that is not active still records it | 16 not-active + 8 active kills / 0 |
| R2b | what a killed node had started (its list-A descendants, not through joins) ends with it; those are NOT written to the finished list | 1 / 0 live (round 2), 2 in saves; ablation shows saves fail without it |
| R3 | every list-A target of (X,p) gets one activation token; types that wait become active | 25 / 2 contradicted (both are ambient exits) / 1 superseded |
| R4 | type 1868b8dd = AND join: counts tokens (= ActivationCount in the save); active while 0 < count < '#b5184450'; exits through 'continue' when count == '#b5184450' | 5 holds live; saves: 25 rows, all 0 < count < links; predicted counts == saved counts for the 6 joins that got tokens (e.g. 4FE665EC 18 of 19) |
| R5 | type d65a6753 = N-of-M merge: fires 'continue' when its token count reaches property ced85689 (1 for 1163 of 1205 nodes); never seen active; a merge with more than one incoming link is written to the finished list when it fires | 12 / 0 live; 43 pass-throughs in replays |
| R6 | a type never seen active anywhere (133 of 164 types, 3418 nodes; 34 of them exercised in replays) passes at once: exits through its single port, or ends if it has none. With several ports (cda832e2, 97c56bbe) the port chosen is game state, not derivable | 5 ends + 2 undecided branches / 0 |
| R7 | type 8ea8f71f fires 'unlocked' then (if e64e0807 == 1) 'activated' when it becomes active, and STAYS active (save flags 8 / 128) | 2 / 0 live; 33 rows flags 136 and 2 rows flags 8 in saves |
| R8 | a token for a dead (finished-list) node is dropped | 3 / 0 |
| R9 | a post for a node that is not active is dropped | 1 observed (round 2: 3F230832, killed earlier in the same round) |

## Answers to the five questions
1. After post(X,p): the list-A targets of (X,p) receive a token (nothing else is activated); list-B targets are KILLED (removed if
   active, remembered so they never start later). Independent count over the 11 rounds: 27 posts; all 27 list-A targets were not active
   before; the 9 list-B targets (4 active, 5 not) are all absent afterwards. A waiting list-A target is observed active afterwards, a
   pass-through/merge target is not. Ablations (`python empirical_replay.py ablate`): ignore list B -> 19 pure mismatches (baseline 7),
   saves 21 unexplained; B treated like A -> 30 mismatches.
2. Never seen active: 133 of 164 types (3418 nodes): d65a6753 (1205 merges), 17ccc125, fea4e5f0, b4be0e40, f5daaedb, 97d8d62d, ...
   They pass through at once in the replays. Seen waiting: a46faa0e (3388 nodes, 69 seen active), 599aa6bd, 35d4c724 (402 nodes, 401 save
   rows), dd87b432, dc632779, 5ccd7730 and 8bc1ed56 (option choices), cb534cdb, b72f3453, 8ea8f71f, 1868b8dd (while counting).
   `python empirical_replay.py types`. Caveat: classification by absence; 99 types were never exercised and are "passes" only by default.
3. '#b5184450' == number of incoming list-A links for 13339 of 13339 nodes (recomputed independently from the A lists). Only d65a6753
   (1064 nodes) and 1868b8dd (746) have more than one incoming link. In the four player saves every in-progress row of a non-1868b8dd
   node has ActivationCount == 1 == its link count and every 1868b8dd row has 0 < ActivationCount < '#b5184450' (3, 4, 4, 8 rows; 0 violations).
   So '#b5184450' = input count of an AND join and ActivationCount = tokens collected so far. A d65a6753 fires at ced85689 (<= links for all),
   not at '#b5184450'.
4. Finished lists (Gone Fishing 4, Gear Up 10, Just a Scratch 19, Lab Fees 27): every entry (43 distinct over all dumps) is either a node
   with an incoming list-B link (killed) or a d65a6753 with more than one incoming link (fired). A random node falls in that class with
   29.9%, so 43 of 43 is not chance (about 3e-23). Converse via save-to-save replays: predicted finished == observed finished for
   GearUp, JustAScratch, LabFees, auto-new, cur (no 'only predicted' / 'only observed'); the external events used there are fitted.
5. Ambient (not caused by the posts), fitted as the smallest set of extra events: 5 in 11 rounds (pure mismatch 7 -> 0):
   - round 1: a46faa0e 64D40C2F left through 'continue' on its own (started 00D6C4B8, the observed-not-predicted node); 8bc1ed56 0DAE8039
     (predicted active) was gone, it left through an option (which one the data cannot say).
   - round 2: instant branch 66DCF8B7 (cda832e2) took option1 (started cb534cdb D3502587).
   - round 3: b72f3453 9EF1853B ended without a port on its own.
   - round 5: instant branch 7DCAF639 (97c56bbe) took option1 (started 6CB64CAA and 709BDACA).
   Two kinds: (a) instant multi-port branches decided by game state; (b) waiting nodes that complete by themselves inside the 15-20 s window
   (a46faa0e: 24 of 55 replay activations still active at the next observation; 599aa6bd 20 of 69). Timer vs script condition: unknown.

## Score (`python empirical_replay.py rounds`)
68 observed changes in 11 rounds (41 would be missed by "only the posted nodes leave"). Pure rules: 63 of 68 predicted, 4 missing + 3 extra
= 7 mismatches (rounds 1, 2, 3, 5). With 5 fitted ambient events: residual 0. Rounds 0, 4, 6, 7, 8, 9, 10 are exact without fitting.
Control (`null`): swapping any of the 33 appeared nodes for a random node of the same type gives residual 0 in 0 of 193 trials.
Saves (`saves`): five transitions residual 0 for active set, finished list, token counts, but their external events (exits of waiting
nodes: 14, 5, 19, 20, 42, nearly all a46faa0e / 599aa6bd 'continue') are found by search, so these are consistency checks, not predictions.
Log (`log`): 19 other windows from vclog-copy.txt, residual 0 only after 50 fitted events, pure rules missing 20 / extra 28 (unknown start
states, other-session activity). Weakest evidence; it does not contradict the rules.

## Residual / unsolved
- Prologue -> Gone Fishing (212 new in-progress nodes) is not solved by the search (`saves --big`).
- New-game start: one token on root 0F050DE2 predicts 11 active; 4-5 observed missing, 3 extra; 2-3 fitted events.
- Cycles: 4 strongly connected groups (473 nodes); 5303 of 13339 nodes are in or after one; nodes ever seen active there: 0 of 319. R5/R8
  (merge fires once, dead never starts) cannot hold unchanged in a cycle; how a loop re-arms is unknown.
- Which port an instant multi-port node (cda832e2, 97c56bbe) or a waiting 5ccd7730 / 8bc1ed56 takes is not derivable from links.
- dada '#3ed8929d' trigger rules (`trig`): every alternative's trigger is a list-A ancestor; every cancel entry is a list-B source of the node
  or of a list-A ancestor (9452 of 9452); required count == ced85689 for merges (1111 of 1111), == number of alternatives for joins (746 of 746).
  Agrees with R2/R4/R5 and looks like a compiled form of them; semantics beyond these counts not decoded.
- Kill timing relative to the same port's list-A activations is not distinguishable from the data.

## Simulation use
`python empirical_replay.py plan --target HEX [--start LabFees]` finds the cheapest chain of forced posts to a target in the simulation.
Output for 2CDE0C56 saved in SP/wf1/empirical/out/plan-2CDE0C56.txt. Ambient events are assumed as fitted, not guaranteed.

## Dead ends
- 1868b8dd as a plain waiting node scores the same on the live rounds; only the save token counts separate it from the AND-join reading.
- Flags: only 8ea8f71f (8 / 128), 49269997 (4) and one cb534cdb (4, 'received' fired, waiting) carry non-zero flags.
