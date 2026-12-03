# structure — structural node types and what the metadata file really is

Status 2026-12-03: section 3 (dada = the input of the jump's planner) stands. The runner rules of section 1 were
checked point by point against the code in runner.md 12 (they agree; runner.md has the exact form), and the jump is
decoded in jump.md and solverorder.md. The skip no longer uses structure_sim.py: REPO/storyskip.js runs runner_sim's
rules. The tools' default SP is now H:/GTA6/research-scratch.

Offline analysis, 2026-12-01. Sources: the flow graph dump `SP/a47.json`, the metadata dump `SP/dada.json`, the script
listings `SP/re-vm/big.asm` (program 08d17348 = runtime library) and `flow.asm` (17ca1d94 = story node classes), the exe
image (`SP/re-flow/img.py`), four real saves (`SP/flow/*.json`) and the live lists (`SP/live-rounds.json`,
`SP/vclog-copy.txt`). Nothing was run in the game. "f_xxxxxx" = code offset of a script function in the named program.

Words used below (ours): **list A** = `#50c89589`, **list B** = `#d8cbfcd9`; **anchor** / **member** / **alternative**
are defined in section 3.

Tools written (all in `REPO/research/pso/`, stdlib only; they read `SP` from the env var `SP` or the default path):

| tool | what it does |
|---|---|
| `structure_meta.py` | re-derives the metadata file from the graph and prints match counts (the H1/H2/H3 tests) |
| `structure_sim.py` | forward simulator of the runner rules (activate / re-activate / pass-through / merge / join / list-B terminate) |
| `structure_live.py` | replays the 11 live rounds through the simulator and compares with what the game did; `saves` = checks against the 4 saves |
| `structure_beh.py` | finds the behaviour class of a node (or component) type and dumps its methods |
| `structure_store2.py` | re-reads the second property store of the graph asset with its real 8-byte key |

Intermediates: `SP/wf1/structure/` (`t4.txt` type table with interfaces, `beh_*.asm` behaviour listings,
`meta_user1.asm` / `meta_user2.asm` planner, `applier.asm`, `ffjob.asm`, `store2.json`).

---------------------------------------------------------------------------------------------------------------------

## 1. Runner rules (program 08d17348), read from the code

`f_7ff57f` drains the fired-port queue. For a fired `(node, port)` it walks list A first, then list B:

* **list A target -> `f_7b892a` (activate)**
  1. target already active -> `f_31cca1`: `ActivationCount++` while it is below max activations, then the
     "re-activated" delegate runs the node behaviour again. Nothing else.
  2. target in the finished dictionary -> nothing.
  3. target has no attached components (native `_0x5200D00C0C67AB21(node) == 0`, see 2.3) and
     * type `a46faa0e1aff04c3` -> no active node is created; `continue` is fired at once (pure pass-through);
     * type `d65a6753fd8fadc9` and property `ced85689 <= 1` -> same pass-through; if its max activations is > 1 the
       node id is also written to the finished dictionary, so later inputs do nothing (first input wins).
       (constants at 0x7b89c6, 0x7b89f9, property hash 0xCED85689 at 0x7b8a25)
  4. type in the list of `f_31cf2b` -> `continue` is fired, no active node, nothing recorded. Ten hashes; five occur
     in the graph: `0a09362ee26b1d60` (54 nodes), `a1726db35ac09fc1` (26), `8c92cd03bf996c11` (7),
     `62b83456dd233b68` (2), `887a861353a340a9` (1).
  5. otherwise `f_31cb0c` creates the active node (count 1, max = native `_0xD23AE8BF4D6DF467`) and the node
     behaviour runs.
* **list B target -> `f_7b84ee` (terminate)**, skipped when the target is already in the finished dictionary:
  the target is removed from the active dictionary and written to the finished dictionary; then `T10966.v4`
  (`f_8bfad0`) collects everything downstream of it over list A, not entering nodes whose data class implements
  interface T21780 (only `d65a6753` does). Each collected node is removed from the active dictionary; it is also
  written to the finished dictionary when it is a `1868b8dd` node or has a pending signal, otherwise it only goes to the
  "removed" change list.

Node behaviours answer with a command; `T15867` = PostEvent(node, port, kind). Kinds seen in the structural classes:
0 = fire port and leave the active list, 1 = stay active, 3 = fire and finish (merge), 2 = internal.

### Evidence that these rules are what the game does
* **Finished list of the real saves** (`python structure_live.py saves`; 4 saves, 4/10/19/27 entries): every entry is
  either a `d65a6753` node with max activations >= 2 and `ced85689` = 1 (rule 3), or a node that is the list-B target of
  some node (terminate rule). No other kind of entry exists.
* **ActivationCount**: all in-progress nodes have count 1 except `4FE665EC` (`1868b8dd`, Lab Fees): count 18, max 19.
  Its 19 inputs: 18 `87876b39` nodes (instant) and one chain that is still blocked by the active node `BE16EF50`.
* **67 of 67** `a46faa0e` nodes ever seen active (saves + live lists) have attached components; 1,127 `a46faa0e` nodes
  have none and none of those was ever seen active.
* **New Game**: `python structure_sim.py newgame` starts at the root `0F050DE2`, applies the rules and ends with exactly
  the 13 nodes the game listed right after New Game (13 common, 0 extra, 0 missing). On the way a 14-input join
  (`0E42F6CE`) fires. The simulator needs to be told which types wait; the result is the same when that set is taken
  only from the in-progress list of the Gone Fishing save (`--wait ...`, command in the claim list), so the test does
  not use the New Game list itself. With no waiting type at all the result is wrong (5 other nodes).
* **Live rounds**: `python structure_live.py -v`: over 11 rounds (27 forced posts) the simulator predicts 34 nodes
  leaving the active list, all 34 left in the game (the game lost 35); 8 of them were removed by list-B termination in
  the simulation (types `dd87b432` x3, `31108767` x2, `dc632779`, `e49121b9`, `a46faa0e`) and all 8 were gone in the
  game. It predicts 26 new active nodes, 24 of them appeared (the game showed 33). The 9 unpredicted ones sit behind
  nodes that fired a port by themselves in the 15-20 s wait (`8ea8f71f` firing `activated` / `unlocked`, `97c56bbe`
  and `8bc1ed56` choosing an option, `cb534cdb`), i.e. node behaviours, which the simulator does not model.

---------------------------------------------------------------------------------------------------------------------

## 2. Graph asset fields

### 2.1 `#671d4ee2` (root of a47.json)
= the id of the root node (251989474 = `0F050DE2`, type `3b9bf9ea`). It is the only node without a list-A input and all
13,339 nodes are reachable from it over list A. The list-A graph has 4 cycles (strongly connected groups of 3, 24, 67
and 379 nodes).

### 2.2 `#d9000d42`.`#b5184450`
= **max activations** = the number of list-A inputs of the node, for the two types that can have more than one:
`d65a6753` and `1868b8dd` (1,951 of 1,951 nodes). It is 1 on all 11,387 other nodes that have an input, 0 on the root.
Only those two types have nodes with two or more list-A inputs (1,064 and 746 nodes). So list A is a tree that only
re-converges at these two types.

### 2.3 `#e7a3009e`
= the list of **attached components** of the node (each entry: the type hash of a component data class). All 40
component types are script classes implementing interface 08d17348:T28475; node data classes implement T25415 instead.
The native `_0x5200D00C0C67AB21(node)` returns the u32 at map-entry offset +0x34 = node struct +0x2C = the second u32 of
this array header (x86 at RVA 0x5AF6950: `mov edi,[rcx+rsi+0x44]` with rsi = bucket, entries of 0x40 bytes after 16
control bytes; schema: node struct 0x38 bytes, `#e7a3009e` at +0x28). So "has components" is what decides between pure
pass-through and a real active node in rule 3.
Components are the waiting conditions of a node. Their own properties are in the **second property store**
`#7dafa897`, keyed by (node id, component index): `structure_store2.py` resolves all 4,271 keys to an existing
component and each component type has a fixed property set. `a47.json` has this store wrong (the generic dump reads the
8-byte key as 4 bytes); use `SP/wf1/structure/store2.json`.

Most frequent component types (count, properties, what the behaviour code touches; role = our reading):

| component | n | properties | behaviour (17ca1d94 unless noted) | role |
|---|---|---|---|---|
| `8e38e8ea` | 1,169 | 1ed681a8, 9714b291, efe54f14 (small ints) | T4933, keeps start/pause times | timer / delay |
| `b18b520f` | 654 | 4f31c2d3 = 072b3ff4 (356) or d058819f (293) | not located by the tool | character condition |
| `52b05455` | 547 | e18f4670 (22 ids) | 08d17348:T24810 | not decoded |
| `bfbf7648` | 474 | 36386b48 (4 ids) | T4798, native `_0x2C61FA994B5D7377` | not decoded |
| `54beaf53` | 373 | c5795549 (280 ids) | T1077: `VI_IS_POINT_IN_AREA`, `PLAYER_PED_ID` | player-in-area condition |
| `1bb642a2` | 279 | 64a0eeb7, 9714b291, efe54f14 | T5058: `VI_GET_CLOCK_EPOCH_SECONDS`; its v5 calls `SET_CLOCK_TIME` | wait for game clock |

Which property is hours / minutes / seconds was not checked.

### 2.4 Ports
The port list of a node is derived from marker interfaces of its data class (`f_a07e6`): T979 continue, T11877 option1,
T21191 option2, T9167 option3 (0x35749c75), T25449 pass, T5490 fail, T28965 unlocked, T25097 activated, T26372
completed, T13125 read, T12545 received. New names: `35749c75` = joaat("option3"), `46dd3f46` = joaat("option4"),
`f9c1a50c` = joaat("option5"). All 13 port hashes of the runner are now named.

---------------------------------------------------------------------------------------------------------------------

## 3. The metadata file (dada.json) is the input of a flow PLANNER

### 3.1 What each field is (all counts from `structure_meta.py`)

* **anchor** = node with list-A in-degree != 1 or list-A out-degree != 1. `#3ed8929d` has an entry exactly for the 7,150
  anchors. **member** = the other 6,189 nodes (one input, one target: links of a chain).
* `#2043f8dd`[node].`#7263d15a` {`#15c49498`, `#fbb54295`}: for an anchor = (itself, 0xFFFFFFFF) (7,150 of 7,150); for a
  member = (the first anchor downstream of it, the id of the alternative it lies on) (6,189 of 6,189).
* `#3ed8929d`[anchor].`#e2ef1d25` = the **alternatives** = the incoming segments of the anchor (the map key of each
  entry, 1..11173, is a global alternative id). Per alternative:
  * `#2aed1825` trigger = (nearest upstream anchor, the port of it that starts this segment): 10,703 of 10,703.
  * `#d066f3fe` ("also fired") = exactly the member nodes of the segment with their single output port: 10,703 of
    10,703. It is the list of intermediate nodes, not an AND-join marker.
  * `#b5e276ad` ("must not") = entries (choice node, ports of that node that are NOT taken on this path). For the
    trigger node itself the list holds all its other linked ports (1,429 of 1,445 exactly); entries of other nodes are
    inherited from upstream alternatives.
  * `#7a73e7d4` extras {`#91a60280`, `#4fc486b5`, `#61abfd6f`, `#21cc6842`} = (per-node ref of the source node, source
    node, target node). 9,452 of 9,452: fields 1+2 equal the `#7263d15a` of `#61abfd6f`, and the source has a list-B
    link whose list-A downstream closure contains the target. Target = this anchor in 9,343 entries, another node in
    109. So an extra names a node that can TERMINATE the anchor. The list is not complete: it equals the full set of
    possible terminators for 833 anchors and is a strict subset for 6,317; the selection rule was not found.
    0xD58A4B1E is simply one node that terminates many others.
* `#3ed8929d`[anchor].`#2210f816` = anchor kind:
  `021f098a` root (1), `7ff12a93` merge = `d65a6753` with >= 2 inputs (1,063 of the 1,064 such nodes), `7fc5e913` leaf = no list-A target
  (3,106), `506c1c9b` choice (475), `4f485502` = joaat("normal") everything else (2,505; includes joins and forks).
  "choice" = the node has >= 2 linked ports inside one group of mutually exclusive ports. The groups that occur:
  option1..option5, {completed, fail}, {pass, fail}. `received`, `read`, `activated`, `unlocked` are never exclusive
  (e.g. `8ea8f71f` with activated+completed is "normal", with completed+fail it is "choice").
* `#3ed8929d`[anchor].`#ecc3919f` = number of alternatives required: property `ced85689` for a merge (1,063 of 1,063),
  number of alternatives for a `1868b8dd` join, 1 otherwise (7,149 of 7,150). A join whose inputs all come from one
  trigger has a single alternative holding all chains (92 joins).
* `#80c1c929`[choice node].`#b3c8fa58`[port] = list of (anchor, alternative id) that depend on that exclusive port. It
  exists exactly for the 475 "choice" anchors and only for their exclusive ports. It is the same relation as the "must
  not" lists read the other way (10,699 of 10,703 alternatives agree; the 4 others list both ports of one choice).
* `#2043f8dd`[node].`#730a7cfe` (0/1) and `#ba74bd82` (one port hash, non-zero on 13 nodes): used by `T15386.v4`
  (`f_2ff2d4`) to pick the port to fire automatically for a node while fast-forwarding: nodes with flag 1 are never
  auto-fired; otherwise the port is `#ba74bd82` if set, else the first linked port. Flag 1 follows the type: e.g.
  `8ea8f71f` 481/498, `35d4c724` 399/402, `dd87b432` 196/196, `86ea4bc7` 54/54, `e3f0759d` 43/43, `cb860fb0` 45/45,
  `72d5b19e` 52/52 against `a46faa0e` 343/3,388, `61a532d5` 0/62, `0a09362e` 0/54, `9d0a8bb4` 0/41, `d6a4221d` 0/34.
  (Which native returns which of the two fields was matched by elimination, not by reading the x86.)

### 3.2 The hypotheses
* **H1 (rules are derived path conditions, nothing new)**: holds for the structure. Triggers, "also" lists, required
  counts, per-node refs: 100 % re-derivable from the graph (counts above; kind 7,149 of 7,150 with the exclusive-group rule;
  alternative count 7,145 of 7,150). The "must not" lists are path conditions over
  exclusive choice ports: recomputing "choice ports that dominate the alternative" gives the file's relation for 10,553
  of 10,703 alternatives (141 where the file has fewer, 9 where it has more; the graph has cycles and my fixpoint is
  not the compiler's). What IS new information in the file: which ports of a type are mutually exclusive, the
  auto-fire flag `#730a7cfe` and the default port `#ba74bd82`.
* **H2 ("also" list marks AND-joins)**: false. It is the chain between trigger and anchor (10,703 of 10,703). AND-joins
  are visible as type `1868b8dd` with `#ecc3919f` = number of alternatives.
* **H3 (extras name a container / scope)**: false. They name nodes that terminate the anchor through list B
  (9,452 of 9,452).

### 3.3 Who reads it: a solver that plans a jump to target nodes
The metadata is read through wrapper class 08d17348:T25131 (interface T5208, natives of the "flow manager box", e.g.
`_0xA04DB08D465E063D`, `_0x4120447EF3E09F9E`, `_0x48C6960883FA7617`, `_0x67EA04702D722FD5`, `_0xAFEFEECB03608D2A`,
`_0x1F92EB6E86D71533`, `_0x310E70095B7F69CA`; methods at 0x516748..0x516ac1).

Its consumer is **T20072.v4** (async, body `f_6a3e7d`), a backward solver:
1. for each target node read `#7263d15a`; an anchor goes on a work list, a member selects its alternative;
2. pop an anchor, read its kind (constants 0x021F098A, 0x506C1C9B, 0x7FF12A93 are compared at 0x6a40dd..0x6a40fb):
   root -> done; merge -> keep the alternatives that are not blocked, need `#ecc3919f` of them, ask a chooser
   (interface T13766, default T17801) when there are more; any other kind -> every alternative must be selectable;
3. selecting an alternative (`f_3f9591`): record it, add its "must not" ports to an excluded set (`f_3f92a6`), record
   the trigger port as fired (`f_3f94ad`), put the trigger node on the work list;
4. an alternative is blocked (`f_3f90c1`) when it is listed in `#80c1c929` for an excluded (node, port);
5. `f_3f8899` then walks forward from the root and emits the plan: one T1087 step per anchor = {node, ports to fire,
   selected alternatives with chains}.

Call chain above it (each link read in the listing):
`T17881.v12` (0x7BC90E, body `f_703f7d`; T17881 = the flow controller of NOTES.md)
-> `T4540.s11` = `T3830.v15` (0x77A975, body `f_3e72a1`): loads definition and metadata, runs the solver
(`T10889.s0`), then the applier `T5077.s0` = `T3813.v8` (0x8338DD, body `f_82c1d1`) and applies the result to the
runner and the save state store.
The applier builds a fast-forward job (T14500, ctor `f_6cfb4b`) that owns its own active / finished dictionaries, i.e.
it rebuilds the flow state from the root; when all targets are the root it simply creates a fresh context with the root
active. Flag bit 1 (value 2) of the call adds the auto-fire chooser T15386 (3.1). The stages of that job
(`f_825967` and the functions around 0x824143..0x82630a) were NOT decoded.

Two script callers of the controller method (`T17986.s8`):
* 17ca1d94 `f_1e0b26` (method v8 of class T4316): finds a node with predicate `f_11b3fb` = "data class is T3449
  (node type `8ea8f71f`) and its field +4 (property `1abb5826`) equals the requested id and one of its two bool
  properties (`98bab591`, `e64e0807`) is set" (or a T280 node whose list holds the id), then calls the jump with
  `{that node}`, flags 30.
* 08d17348 `f_3abcad`: generic form, takes an int array of node ids and a flags value from its settings object.
What feature creates these two classes (debug command, replay, checkpoint) was not determined.

---------------------------------------------------------------------------------------------------------------------

## 4. The node types of this task

Families found by `structure_beh.py`: **instant** = behaviour class with an 8-slot vtable whose typed slot 6 returns
the port; the adapter posts it with kind 0 at once. **stateful** = 17-slot vtable, slot 13 returns a command.
"seen active" = in the in-progress list of a save or a live list.

| type | n | ports | family / behaviour class | what it is |
|---|---|---|---|---|
| `a46faa0e1aff04c3` | 3,388 | continue | instant (17ca1d94:T3371, slot 6 = `continue`) | **pass-through / fork**. Without components (1,127) it never becomes active (runner rule 3). With components (2,261) it is a **gate**: active until its components (timer, clock, area, character ...) allow it. Delays are this type + component `8e38e8ea`. |
| `d65a6753fd8fadc9` | 1,205 | continue | stateful (08d17348:T18648) | **merge with threshold** `ced85689` (1 on 1,163 nodes, up to 15). Threshold 1 and no components: first input passes, node goes to the finished list, later inputs are ignored (OR-merge, first wins). Otherwise it stays active and fires `continue` with kind 3 when ActivationCount reaches the threshold (`f_3b084f`). Downstream termination stops here. |
| `1868b8dd8cac6a0d` | 746 | continue | stateful (08d17348:T27261) | **AND-join**: `f_58fb06` waits while ActivationCount < max activations, posts `continue` (kind 0) when equal. All 746 have >= 2 inputs. |
| `dd87b432a17b1797` | 196 | none | stateful (T3801) | **persistent state holder**: on activation sets something keyed by property `7bf6dc5f` (natives `_0xD0D3FDB70A5FEE95`, `_0xDB9375109C264048`) and answers "stay active" (kind 1, no port). Seen active (23 nodes). Ends only by list-B termination (3 seen terminated live). |
| `86ea4bc735b566c9` | 54 | none | stateful (T3747) | same shape: native `_0xB055034BCD00FCF6(x, 1)`, stays active. Seen active. |
| `e3f0759d28b5f6a0` | 43 | none | stateful (T588) | same shape (service call with its 4 id properties), stays active. Seen active. |
| `cb860fb089452b43` | 45 | none | stateful (08d17348:T24258) | same shape (adds property `e18f4670` to a set), stays active. Not seen in our saves. |
| `72d5b19ecf23049c` | 52 | completed (36) / none | stateful (T4987) | subscribes to something and waits; `completed`. Seen active. Not decoded further. |
| `d6a4221db182323a` | 34 | continue | stateful (T4007) | waits for a challenge goal (`CHAL_IS_GOAL_ACTIVE`, `CHAL_MISSION_IS_GOAL_COMPLETE`), then `continue`. |
| `6ed504043f38198d` | 65 | continue | instant (T521) | applies a list of ids (property `2236b5ff`, flag `55625ef9`) through a service, then `continue`. |
| `96a8381300bb324e` | 88 | continue | instant (T555) | `_SET_PLAYER_HAS_DISCOVERED_CHARACTER_NAME_SP` ... then `continue`. |
| `61a532d5107267d4` | 62 | continue | instant (T4701) | instant action, not decoded. |
| `0a09362ee26b1d60` | 54 | continue | instant (T3760) but see rule 4 | the runner forwards it without creating a node (list of `f_31cf2b`), so its behaviour does not run in normal flow. |
| `9d0a8bb4aea6be69` | 41 | continue | instant (08d17348:T8859) | instant action, not decoded. |
| `0e6afcf95a0e3219` | 22 | continue | instant (T1930) | instant action, not decoded. |

Not found anywhere: a node type that is a sub-graph container, entry or exit. Scoping is done by the tree shape of list
A plus list-B termination of a sub-tree. Delays and conditions are components, not node types.

Port-less nodes are of two kinds: persistent holders (rows above; they stay in the active list for the rest of the game
unless terminated) and instant leaves (e.g. `87876b39`, never seen active).

---------------------------------------------------------------------------------------------------------------------

## 5. The two flow states seen at run time

Both are the same flow (story000, the 13,339-node graph). The 13 nodes listed right after New Game
(`SP/vclog-copy.txt` line 1154) are all nodes of this graph, at most four list-A steps below the root, and they are
exactly what the runner rules produce from the root (`structure_sim.py newgame`): the root fires `continue` to 9
targets; `59995ADE` (`17ccc125`) fans out to 20 one-shot actions, 14 of which feed the join `0E42F6CE`, which fires and
leaves `5C26B547` (`35d4c724`) waiting; the other 12 are persistent port-less holders (`dd87b432` x4, `e3f0759d` x2,
`b891afdc` x2, `86ea4bc7`, `dc632779`, `9e78a805`, `5a8957fa`). The ~240-node state of the Lab Fees save is the same
flow later: 70 `35d4c724` waits, 49 gates (`a46faa0e` with components), 29 `dc632779`, 19 `dd87b432`, 11 `8ea8f71f`,
8 joins ...
The log line "2 runners" at 20:47 was a heap scan that found two runner objects; one minute later only one was found.
Whether the second object was a second live flow or a dead object was not checked (cannot be checked offline).

---------------------------------------------------------------------------------------------------------------------

## 6. Dead ends and open points

* The fast-forward job behind the jump (T14500, `f_825967` and neighbours) is not decoded: how it treats nodes that
  are not on the plan (which stay active, which are auto-fired) is unknown. `structure_sim.py` therefore reproduces the
  runner, not the jump.
* Selection rule of the extras (`#7a73e7d4`) and whether anything consumes them: the only reader found is list-view
  class T5664, for which no creation site exists in the cross-reference database of all programs.
* Names of the kind hashes other than "normal" (wordlist tries failed).
* The 150 alternatives whose "must not" relation my dominance recomputation does not reproduce (cycles).
* Component `b18b520f`: `structure_beh.py` finds no behaviour class through cast sites.
* Hours / minutes / seconds assignment of the timer component properties.
* Which game feature calls the jump (T4316 and the generic class behind `f_3abcad`).
* Meaning of ActiveNode flags 4 / 8 / 136 in the saves (seen only on `8ea8f71f`, `49269997`, `cb534cdb`).
