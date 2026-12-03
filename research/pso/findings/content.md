# Content / communication node family (key: content) - 2026-12-01 / finished 2026-12-02, offline

Status 2026-12-03: stands as a code reading. Live on 2026-12-02 texts (599aa6bd) were NOT delivered by themselves in
that setup (the driver posted 'received') and timers waited until the player had control (FLOW.md 'Live tests
2026-12-02'). The offline skip pushes such world nodes only where the next story step needs them and leaves the rest
to the game (REPO/storyskip.js `play()`, report `notWritten`). SP (the research scratch folder) is now
H:/GTA6/research-scratch.

Scope: what the phone / message / article / post / help / task / radio / shop / content-id node types of the story
flow do, read from the behaviour classes of script program 0x17ca1d94 and checked against the graph (a47.json), the
message database (m52.json), four real saves and the live rounds. Nothing here was tested in game today.
"SP" = the scratch folder folder, "RV" = SP/re-vm. All code offsets are code offsets of program 17ca1d94 unless a
program is named; `python vmdis.py <prog> <off>` (run in RV) shows them.

Tools written (REPO/research/pso):
- `content_behav.py <SP> <type> [--depth n] [--out f]` - data type -> field map (property hash -> field offset), the
  behaviour class(es), and an annotated disassembly of their methods and callees.
- `content_stats.py <SP> [--json out] [--type t]` - per type statistics, joins with the message database, self-checks
  (asserts), and one record per node for a simulator (3,784 nodes of the 19 types below).
- `content_tokens.py <SP>` - token writers (fea4e5f0, content result props) vs cda832e2 tests vs save block 8496351d.
- `content_names.json` - 189 joaat names used by the two tools (every entry re-hashed and compared, see "Names").
Intermediates: SP/wf1/content/ (beh_<type>.asm = full annotated listings, *.cond = condensed, content_nodes.json,
cls2type.json = behaviour class -> node type for 144 of the 164 graph types, stats.txt).

## 1. Framework facts needed to read the behaviours

Checked in program 08d17348 (RV/big.asm):
- Every behaviour implements interface T24330: s0 = Execute(node data, node id, activation info, token) -> command,
  called only from the executor f_8d7f50 (0x8d7fe8). s1 = a second entry (see 6), called only from f_6eed91 (0x6eef7c).
- Commands (base T16868): T15867 PostEvent{node, port, kind}; T5640 {node, ms} = run Execute again after ms
  (executor keeps the node in a retry dictionary); T22700 = wait (executor stores it and subscribes its own
  f_8d8a86 to the command so the behaviour can hand in a later command); T26171 = wait + fire kind-1 events now;
  T4476 = retry + fire kind-1 events now.
- Two base shapes in 17ca1d94:
  - simple (base 08d17348:T21888, generic wrapper has v4/v5, concrete class has v6/v7): the wrapper v4 calls the
    typed v6, which RETURNS A PORT HASH, and wraps it as PostEvent(node, port, kind 0). Such a node leaves the active
    list in the tick it was activated in. (wrapper example f_115a95: `callvirt T4195.s6` then `push 0`,
    `newstruct 08d17348:T15867`.)
  - stateful (base 08d17348:T26027; typed slots v12 CanRevert, v13 Execute, v14 Revert, v15 second entry, v9 cleanup).
- kind 0 = node exits; kind 1 = port fires and the node stays active (NOTES.md). `PostEvent(node, port 0, kind 1)` is
  the "stay active, fire nothing" return of the holder types (e.g. 0x115fc5 `push 0` ... 0x115fce `push 1`).
- Graph link lists: `#50c89589` = joaat("activations"), `#d8cbfcd9` = joaat("cancellations") (exact hash matches).
  Runner f_7ff57f walks a fired port: index < count A -> f_7b892a (activate), else f_7b84ee, which takes the target
  out of the active dictionary and raises runner event +56; the executor (T12027.v13, f_8d7834) then calls the
  behaviour's T24187.s0 with flag 2 (closure f_5a308d: `push 2`) and T12904.s0(2). A normal kind-0 exit raises runner
  event +48 instead -> executor v14 (f_8d79b0) -> T12904.s0(1) only (closure f_517bd6: `push 1`).
  So "Revert" (typed v14) runs when a node is CANCELLED through a link, with flag 2; a node that finishes, or that is
  finished from outside with PostNodeEvent kind 0, only gets its cleanup v9(1).

## 2. Table of the family

count = nodes in the graph; "linked ports" = ports that have at least one activation or cancellation target.

| type | count | role (data ids resolve to) | behaviour | what it does on activation | fires |
|---|---|---|---|---|---|
| 599aa6bd74f08a8c | 1,616 | one-way phone text (bodyLabel = key of m52 `messages`) | T733 (stateful) | sends the message, see 3 | `continue`, kind 0, when DELIVERED (2 nodes with 0c00c098=1: when read) |
| cb534cdb70184ca5 | 353 | phone text with two replies | T3608 (stateful) | sends the message, see 4 | `received` on delivery and `read` on read (both kind 1), `option1/2` on the player's reply (kind 0) |
| 49269997b11e4efd | 40 | phone text with one reply | T3608 | same code | `received`, `read` (kind 1), `option1` (kind 0) |
| b4be0e40dcbd42fc | 244 | article (articleId = key of asset 0f5532d8edd17f33 `#d50f94d1`, 340 articles of 16 publications) | T1846 (simple) | publishes the article: commsPriority deliveredSilently (all 244) -> direct T8794.s3(id, 57ff6bce, 0); otherwise scheduler kind 3 | `continue` at once |
| b72f3453a67d7d8a | 234 | social media post (0f50ee8c = key of asset f686df80aea1bb66 `#409b2a8d`, 2,176 posts) | T3677 (stateful) | T13905.s0(post, 0, 1, 0, null) once; then `continue` if T26045.s6(post) (= post has a publish stamp in the save) else waits | `continue` once published; with 0c00c098=1 (6 nodes) only after the post was viewed (polled every 1.2 s, reminder kind 1) |
| fea4e5f071cfda09 | 314 | "content tag" (6e4a88bf, name contentTagId is a 3-word dictionary hit, not certain) | T5733 (simple) | native _0xDB9375109C264048({id, timeout, joaat("flow"), 10}) | `continue` at once |
| 9fbbadd61552dc31 | 62 | help text (helpLabel = English text key on 62/62) | T2001 (stateful) | T10886.s1(helpLabel, type, duration, expirationDuration, ...) queues the help text | `continue` at once when blocking=0 (all 62 nodes); blocking=1 would wait for help state 4 or 5 |
| ce3f76348cf58517 | 58 | task (taskId, taskLabel, taskDescription, taskCategory, parentTaskId, isRequired) | T5225 (stateful) | natives _0xF7049FB4CE6EA969(task, 8) if isRequired, _0x480014E54CD33903(task, 1); re-adds its objective lines | nothing (stays active) |
| cb62622b63524b29 | 5 | task objective line (objectiveLabel: "Fix the leaky roof", "Fix the railing", "Paint the wall", "Fix the wall", one empty) | T751 (stateful) | T14586.s0({ae03641a, objectiveLabel}, label, 0, 0); retry every 1.2 s until accepted | nothing (stays active) |
| b41c7b269b7295ea | 28 | task tip line (18178b7a + taskTipLabel) | T3643 (stateful) | T14586.s8(18178b7a, tip); retry 1.2 s | nothing (stays active) |
| 2b21ea5e26409d27 | 111 | radio (radioStationName, trackListName) | T3285 (simple) | T2049.s2(station, tracklist) | `continue` at once (no node has a linked port) |
| b23d20907371556a | 39 | radio | T217 (simple) | T2049.s3(station, tracklist) | `continue` at once (no linked port) |
| 87876b39932b9263 | 34 | shop (shopName = English text key 34/34: "Pay 'n' Spray - Balsero" ...) | T4571 (simple) | T22828.s2(shop, 1, joaat("saved")) | `continue` at once |
| dc63277907ca3439 | 155 | selector / config / forceApply | T4201 (stateful) | native _0xEB259A73699446F5(selector, joaat("flow"), config, 0, forceApply, 0, 0, 0) | nothing (stays active) |
| 97d8d62d366fa0e8 | 113 | contentIds (list of 16-byte ids) + ignoreOnSkip | T2060 (simple) | native _0x7467DC6EF5A16C74(id, 1) per id | `continue` at once |
| 3110876715756af4 | 100 | contentIds | T4479 (stateful) | native _0x7467DC6EF5A16C74(id, 1) per id | nothing (stays active) |
| f5daaedb83ca79dd | 124 | newsStoryId | T3522 (simple) | native UNLOCK_MISSION_NEWS_STORY(id) | `continue` at once |
| 3b9bf9ead06717c1 | 67 | scriptKey | T5499 (stateful) | asks T3960.s0(key) | `continue` when it returns true, else Execute again every 1.2 s |
| fe2a2aafb37e2463 | 87 | social media account (10f4ae00 = key of f686df80aea1bb66 `#80d72aae`, 3,005 accounts) + targetCharacter + unfollow | T140 (stateful) | T13905.s1 (follow) or s2 (unfollow) | `continue` at once |

### 2b. Waits and triggers (what a simulator needs)

"self" = fires without any player input (game time / scheduler / game state); "player" = needs a player action.

| type | waits after activation for | ports and trigger | data it points to |
|---|---|---|---|
| 599aa6bd | nothing (deliveredsilently 543, chain 452 unless the sender ped is within 30 m, unknown or already delivered message); else the delivery scheduler (one text per 30 s, 7 s settle, window, player state) | continue kind 0 - self; with 0c00c098=1 (2 nodes) - player reads | m52 `messages` entry (its #8cb8773d = thread) |
| cb534cdb / 49269997 | delivery, then the reply; unknown message -> retries every 2.4 s forever | received kind 1 - self; read kind 1 - player opens; option1/2(/3) kind 0 - player replies | m52 message with reply texts (#6d4892bc / #26342c3c) |
| b4be0e40 | nothing | continue - self, at once | article asset 0f5532d8edd17f33 |
| b72f3453 | post publish stamp (T26045.s6); resume code not found | continue - self (0c00c098=1: player views) | social asset f686df80aea1bb66 posts |
| fea4e5f0 | nothing (writes token) | continue - self, at once | token hash (see 9) |
| 9fbbadd6 | nothing (blocking=0 on all 62) | continue - self, at once | help text key |
| ce3f7634, cb62622b, b41c7b26, dc632779, 31108767 | until cancelled through a link | none | task / objective / tip text, selector, content ids |
| 2b21ea5e, b23d2090, 87876b39, 97d8d62d, f5daaedb, fe2a2aaf | nothing | continue - self, at once | radio, shop name, content ids, news story, social account |
| 3b9bf9ea | T3960.s0(scriptKey) true, polled every 1.2 s | continue - self (game state) | script key |

What happens when a link CANCELS them (typed v14, flag 2):
- 599aa6bd: unsubscribes, scheduler T5607.s21(message) = drop the queued message, removes its reminder.
- cb534cdb / 49269997 (f_20de0f): not yet delivered -> T5607.s21 (dropped). Delivered and flag 2 or 4: defaultCancelReply = 0 ->
  T16977.s4(message) (closes the reply), else T16977.s2(message, defaultCancelReply) (answers for the player).
- ce3f7634: flag 2 -> native _0xF7049FB4CE6EA969(task, 7), then _0x480014E54CD33903(task, 0).
- cb62622b: flag 2 -> T14586.s4(objective, 1, 0) (the same call mission scripts use to tick an objective off).
- b41c7b26: T14586.s9(18178b7a). dc632779: native _0xE52EA7D1124F58AF(selector, joaat("flow"), forceApply).
- 31108767: native _0x7467DC6EF5A16C74(id, 0) per id. 3b9bf9ea: flag 2 -> T3960.s2(key), else T3960.s1(key).
- fe2a2aaf: the opposite call (follow <-> unfollow). 9fbbadd6: removes the help text if it is still queued.

Check against real saves (independent of the code reading): in the four saves of the player's sequence, the only
types of this family that are "in progress" are dc632779 (29 in each), 31108767 (5, 5, 5, 6), cb62622b (5 in each),
49269997 (C7EAE7CA in all four), cb534cdb (2 in Gear Up) and b72f3453 (1 in Gone Fishing) - exactly the types the
code says stay active or wait for the player; none of the eleven "at once / on delivery" types is ever in progress.
All 58 + 5 + 28 + 100 task / objective / tip / contentIds-holder nodes are the target of at least one cancellation
link (dc632779: 105 of 155). Command: `python content_stats.py <SP>` and the snippet in 8.

## 3. 599aa6bd in detail (T733; fields from loader f_8ff8d)

Fields: +0 bodyLabel (hash), +4 703a9684 (bool), +5 markAsRead (bool), +6 0c00c098 (bool), +8 commsPriority (hash,
default medium), +12 f94aa424, +16 fceb20bc (hashes), +20 deliveryStartHour, +24 deliveryStartMin, +28 deliveryEndHour,
+32 deliveryEndMin.

Execute = f_2e0f5; send helper f_2d37e(this, direct, forceRead, flag):
1. `_0x85CF5CC01E0013D5(bodyLabel, &rec)` (0x2d390). Not found -> return 1 -> PostEvent(continue) (0x2e1c8).
2. Message store T11491.s0(bodyLabel) says the message already exists (0x2d43f) -> delivered, return 2.
3. commsPriority == 0x355af9b1 = joaat("deliveredsilently") (0x2d467) -> no queue: T16977.s0(msg) writes it into the
   phone (0x2d7f1), delivered -> PostEvent(continue) in the same call.
4. commsPriority == joaat("chain"): needs scheduler T5607.s12() (0x2d499; scheduler field +153 set and +154 clear),
   else return 0 -> T5640{1200} (0x2e1a4). If the sender is not the played character, the thread has at most 2
   participants and the sender's ped exists within 30.0 (0x2d73e, 0x41F00000) of the player -> return 0 (retry).
   Otherwise direct T16977.s0 (0x2d758) -> continue at once.
5. Everything else (low, medium, high, critical, contentcomplete): T5607.s17(request, msg, window) (0x2d7db) = queue
   entry of comms kind 1; Execute returns T22700 (0x2e2d7). The scheduler events f_2db96 / f_2d806 set
   delivered (+24) and hand in PostEvent(continue) (0x2dc39, 0x2d8a5) unless node field +6 (0c00c098) is set.
6. 0c00c098 = 1 (2 nodes): registers reminder kind 0 (T1996.s0(bodyLabel, 0, 0)) and waits until the message record
   status equals 1<<13 (0x2e363; event handler f_2def4).
Priority -> level passed to the scheduler: low 0, medium 1, high 2, critical 3, chain 3, contentcomplete 4.
Node counts: deliveredsilently 543, chain 452, contentcomplete 335, high 136, medium 114, critical 35, low 1.
markAsRead=1 on 373 nodes (message is written with the read flag), delivery window set on 20 nodes.

Scheduler (08d17348:T24083, tick every 500 ms, f_8081b1): one delivery at a time, a new one only 30,000 ms after the
previous (game timer vs field +204), further timers 10,000 / 10,000 / 4,000 / 30,000 ms, the candidate must stay
deliverable for 7,000 ms (timer +216), highest level first, only for the played character, inside the delivery
window (GET_CLOCK_HOURS / MINUTES), and f_4d631c must allow it (player state natives, not IS_CINEMATIC_CAM_RENDERING,
a location condition when f94aa424 is set, ...; not decoded in full).
So "599aa6bd nodes that appear and finish within seconds" are (a) deliveredsilently, (b) chain, (c) already
delivered or unknown messages, all of which finish inside the activation call, and (d) queued ones when the queue is
idle (about 7 s). Live rounds: 453F6EC8 and 7B216920 (deliveredsilently, activated by the posts on BCD2FC42 and
B54A9293) and 5626F29A (medium, window 6-22, activated by the post on D13CA283, clock hour 11) were all gone from
the active list 15-20 s later. This only agrees with the code, it does not prove it: each of the three is also the
target of a cancellation link (from 4A62F436 / C84BCE82, type d65a6753), and the snapshots do not say which
happened. The four saves have no 599aa6bd node in progress at all.

Finishing such a node from outside (PostNodeEvent kind 0) calls only v9 (f_2e06b: remove reminder, unsubscribe); the
queue entry is NOT dropped (T5607.s21 is only in v14 = cancellation, 0x2e535), so a queued text can still arrive.

## 4. cb534cdb / 49269997 in detail (T3608; both data types implement interfaces T2301 and T4854)

Execute = f_20d45e, send = f_e9ed5, events: f_ea80d / f_eaa0e (scheduler delivered), f_e9d17 (status changed -> read),
f_eac3e (reply state changed), f_e9af5 (reply state -> reminder, fail).
- Message not in the database -> T5640{2400} forever (0x20d57e) (differs from 599aa6bd).
- Delivery as in 3 (same priority table at 0xea029..; chain: T5640{2400} while not deliverable, 0x20d76d).
- On delivery: `received` through f_54755b (08d17348) = T26171 with NodeEvent{node, kind 1, port} (0x547595 `push 1`).
- `read` when the record status is 1<<13 (0x20d8fa) or on the status event (f_e9d17), also kind 1.
- Reply: record.+12 == 1<<6 or record.+16 > 0 -> switch(record.+16 - 1): PostEvent(option1 | option2 | option3, kind 0)
  (0x20db13, 0x20dba5, 0x20dc37); same in the event handler f_eac3e (0xeac74 `push 1<<6`, 0xeacaa, 0xeade7).
- While the reply state is 1<<5 the node keeps reminder kind 4 registered (T1996.s0(bodyLabel, 4, 0)).
- Reply state 1<<4 -> a `fail` event if the data type had a fail port (neither type has one in the graph).
Message record (T15886.s0 = f_6e5fb5, 08d17348): one flags word per message in the save, split with masks 0xF (reply
index 1..3), 0xFF0 (reply state: 0x10 closed, 0x20 waiting for a reply, 0x40 replied), 0xFF000 (0x1000 unread, 0x2000
read), 0xF00000 (0x100000 plain, 0x200000 plain with 0c00c098, 0x400000 reply type).
Graph: cb534cdb - `received` linked on 241 nodes, `read` 32, option1 143, option2 154; both options linked on 143
nodes (90 with different link sets, 53 with identical ones), one option on 11, none on 199. 49269997 - option1 linked
on 13, `received` on 17, `read` on 6.
Example from the saves: 175BEB0B ("Hey this is Joey from Coastal Auto Care...", critical) is in progress in Gear Up
and finished in Just a Scratch; its option1 and option2 both lead to D82D84CA -> 30F75292 "Cool, see you then.".
C7EAE7CA (49269997, "Anyway it's all good...") is in progress in all four saves: the player never answered.

## 5. Message database (m52.json = 52fdc36226b76ab0.zmt) - what the "registry" is

Key names are exact joaat matches: `#cc1e1c91` messages (7,498), `#058c07f6` threads (193), `#17657749`
participants (193), entry fields `#3e818018` hash, `#cde429dd` label, `#9b39cadb` sender, `#a12ff3a2` options.
- `#8cb8773d` of a message is its THREAD: all 182 distinct values are keys of `threads` and of `participants`
  (e0c06d9f = [player_jason, player_lucia], 2,646 messages; 64e404b5 = [cal, player_jason]; ...). The "entry type
  histogram" of the task text is a per-thread message count.
- Senders / participants are joaat of lower-case first names (player_jason 072b3ff4, player_lucia d058819f, cal
  f7550e55, brian 2913c629, wyman 01d27a98, kenton, andy, donnie, raul, tyrone, dook, dunk, ... 44 of 138 named;
  SP/wf1/content/charnames.json).
- `#6d4892bc` (519) and `#26342c3c` (454): message -> the player's reply text(s) for reply 1 and reply 2;
  `#bff6c95d` (4) a third list. `#0f1eed55` (561): message -> a label ("Tracker", "Abandoned Mine": 2 of 562 values are
  messages, the rest look like place names), `#2eb5524a` (372): message -> another id. Not decoded further.
- All 1,616 + 353 + 40 bodyLabel values are keys of `messages` (asserted in content_stats.py). All 353 cb534cdb
  messages have reply-1 and reply-2 texts; 34 of 40 49269997 messages have a reply-1 text.

## 6. The second behaviour entry (T24330.s1 = "ApplyPort", the skip path) - finished 2026-12-02

Signature (from the only call site, 08d17348 f_6eed91 at 0x6eef7c): `s1(behaviour, data, nodeId, port, ct)` ->
Task<bool>. f_6eed91 loops over a port collection (enumerator at +104, built at 0x6eeee1 from +56), checks each port
with f_a05e8(data, port) first, then calls s1 per port; a false result only clears the state machine's overall
success byte (+72, 0x6eeea6) - it does not stop the loop. Stateful classes reach their typed body through
08d17348 f_5473bd (stores the node id, `callvirt T26027.s6`) -> per-class slot 6 stub -> typed v15; simple classes
have it at slot 7. Bodies (listing of every one: SP/wf1/content/applyport_bodies.txt and the v15 bodies in flow.asm):

| type | ApplyPort body | effect when the node is skipped | returns |
|---|---|---|---|
| 599aa6bd | T733.v15 f_2e59d -> f_2d37e(this, direct=1, forceRead=1, 0) | message written straight into the phone (T16977.s0 at 0x2d7f1): no scheduler queue, no delivery window, no "chain" / 30 m proximity test (all three sit behind loc10 = `priority != deliveredsilently && direct == 0`, 0x2d461..0x2d47e, 0x2d633); read flag 0x2000 because `markAsRead OR forceRead` (0x2d5a9..0x2d5b5, select) | true iff f_2d37e returns 2: message newly written OR already in the phone (0x2d43f -> 2); false if bodyLabel is not in the message database (0x2d3a5 -> 1) |
| cb534cdb, 49269997 | T3608.v6 f_20e03b -> f_e9ed5(this, data, record, direct=1, port, 0) | NOT yet in the phone: written directly (L_ea49c, T16977.s0) with read flag 1<<13 (explicit branch 0xea114 `ldarg 8; or` -> 0xea12d) and the reply recorded from the PORT: option1 -> T16977.s2(msg, 1), option2 -> s2(msg, 2), option3 (35749c75) -> s2(msg, 3) (0xea4b7..0xea65e); any other port (received, read) -> written, no reply. ALREADY in the phone (T11491.s0 at 0xe9ef4): returns at 0xe9f4f without touching the reply - a delivered but unanswered message stays unanswered (C7EAE7CA, waiting in all four saves, is probably such a case) | true if the message is in the database (f_20e03b 0x20e0fa), else false (0x20e0c4) |
| b4be0e40 | T1846.v7 f_77158 -> f_76fc1(.., 1) | article published directly | true |
| b72f3453 | T3677.v15 f_ee3d7 | T26045.s6(post) test, then T13905.s0(post, 0, 1, 0, 0, ..) = publish the post | true |
| fea4e5f0 | T5733.v7 f_183966 | native _0xDB9375109C264048 = token written (same as Execute) | true |
| 2b21ea5e / b23d2090 | f_d87c3 / f_cd9c | T2049.s2 / s3 (radio) | true |
| 87876b39 | f_12ea4f | T22828.s2(shop, 1, saved) (one early `push 0; ret` path not decoded) | true / false |
| f5daaedb | f_e5507 | UNLOCK_MISSION_NEWS_STORY | true / false |
| fe2a2aaf | T140.v15 f_5555 | T13905.s1 or s2 (follow / unfollow, picked by field +8) | true |
| 97d8d62d | f_86265 | `if (ignoreOnSkip) return true;` else content ids switched on | true |
| 3b9bf9ea | T5499.v15 f_23345e | f_1ecd4d then 08d17348 f_1fec28 (not decoded) | ? |
| 9fbbadd6, ce3f7634, cb62622b, b41c7b26, dc632779, 31108767 | T2001 / T5225 / T751 / T3643 / T4201 / T4479 .v15 | nothing (`push 1; ret`): no help text, no task, no objective, no selector, content ids NOT switched on | true |

Consequences for a skip tool that uses the game's own path: skipped one-way texts land in the phone already read;
skipped reply texts land read with the reply that matches the port the jump leaves by; texts the player already has
keep their state. Holder types (tasks, objectives, selectors, 31108767 content holders) leave no trace when skipped -
which is right only if the jump also leaves them not active.
NOT traced here (the jump investigator's side): who builds the port collection f_6eed91 walks, i.e. which port a
skipped node gets. Pointers: thunk f_79947f callers f_7d944d / f_7db009, lambda f_7e909e (referenced at 0x7eb310).

## 7. "Reminders" on the phone, and the "Fix the leaky roof" lines

- Text 0x8aa9dd09 "Reminders (~1~)" is pushed only in 17ca1d94 (0x1d77b5, 0x1d7897, 0x24ad79; class T1161); the
  number comes from `T2152.s4()` then `.s0()` (count of a list). 0x1707082c "Reminders" sits next to 0xcc808ddd
  "No Notifications" in T387.v6 (0x16858).
- T2152 is implemented by 08d17348:T26154: a list of 80-byte entries per character, ordered by entry type
  (f_54ef09): joaat("payments") 100, joaat("textmessenger") 200, joaat("contacts") 300, joaat("news") 400,
  joaat("socialmedia") 500, others 1000.
- Every caller of Add (T2152.s5), with the text it shows:
  0e8e47d1 f_15e3a0 textmessenger "~1~ new message(s)"; f_d3211 contacts "Call"; f_11a4eb payments "Payment requested";
  f_1afc00 socialmedia "View recommended post"; 17ca1d94 f_dec77 news "Breaking News!" / "View article"; f_1886fe
  socialmedia "View recent posts"; T4693.v4 joaat("fitness") "Hungry" / "Tired".
- The first four are handlers of the tracked-item service T2158 (17ca1d94; T1996.s0(id, kind, data) / s1), registered
  in 0e8e47d1 f_1a253b: kind 0 and kind 4 -> T5052 (text messages), kind 2 -> T4101 (payments), kind 3 -> T3142
  (contacts). Flow behaviours that add tracked items: T733 = 599aa6bd with 0c00c098=1 (kind 0), T3608 = cb534cdb /
  49269997 while a reply is pending (kind 4), T1851 = 7d48e66e (kind 4), T3677 = b72f3453 with 0c00c098=1 (kind 1),
  T1661 = d07db4dc (kind 2), T3465 and f_e4b78 (kind 3), T1517 = 35a6102b, T4607 = 5b5fb344.
  So the Reminders list is a notification list (new messages, calls to return, payment requests, posts, news,
  hungry / tired); message nodes feed it only while they wait for the player.
- "Fix the leaky roof" is NOT in that list by this code: it is the objectiveLabel of node C9519972, one of the five
  cb62622b nodes (C9519972, D43589A8 (empty label), E4DF8F40, 01859DD6, 6BC86298). All five are in progress in all
  four saves; all are activated by 6BB9022C (a46faa0e, continue) and each is cancelled by the `completed` port of one
  a4a8db73 node (B909D1E3, 8F1F3B07, 9737DD3F, 8B68F1A4, D1FAFD84). They go to the objective service T14586
  (17ca1d94:T1298, the same service about ten mission programs call with s0 / s4); the text table has "You've
  completed all house repair tasks." (0x61584dad) and "Task Tracker" (0x6098a1da).
- Not established: which screen draws T14586 lines, and what the six entries in the Gone Fishing save were (the list
  itself was not found in the save dumps).

### 7b. Map offers ("Collect Mandy's Rent", "Go See Cal") come from waiting MISSION content nodes, not from this family

No node of the message family, and no 32-bit property anywhere in a47 / dada / m52, holds bc09a269 or 173f4bae
(also found by the scripts and web agents). What matches is the content node set (lead L2 / L3, types 35d4c724 /
5ccd7730 run by T4883) joined with the content database (SP/wf1/branch/guidinfo.json: node -> [name hash, kind]):
in-progress nodes whose content kind is a mission or flow task, per save, with the offer text
joaat(<mission id> + "_pm") (rule from findings/scripts.md section 4):

| save | contactmission nodes in progress (offer text) | flowtask nodes in progress |
|---|---|---|
| Gone Fishing | AA6777D0 com_kbos_shop "Lab Fees" ("Collect Brian's Rent" cc009838), BE16EF50 com_kbos_colat "Unwanted Attention" ("Go See Cal" 173f4bae) | 941FF956 (5cb7db5c, Gear Up), 1F918674 (d244cb70 "Just a Scratch"), 6D00A899 (d59833e0, no text) |
| Gear Up | AA6777D0, BE16EF50 | 1F918674, 6D00A899 |
| Just a Scratch | AA6777D0, BE16EF50 | 6D00A899 |
| Lab Fees | BE16EF50 ("Go See Cal"), 3A0F4AB6 name c8513199 = joaat("com_kbos_neighb") "Pipework" ("Collect Mandy's Rent" = joaat("com_kbos_neighb_pm") = bc09a269) | 6D00A899 |

The Lab Fees row is exactly the two offers seen on the map in the live session (FLOW.md), no more, no fewer; it is the
only save where the map was looked at, so this is one observation, not a proof. The rows also follow the walkthrough
order (L11): Gone Fishing opens Gear Up, Just a Scratch, Lab Fees and Unwanted Attention together; Pipework appears
after Lab Fees. Where the game builds the "_pm" key: not in the exe as a string ("_pm\0", "_desc\0" ASCII and UTF-16:
0 hits in game_scarlett_master.exe), not in the script programs (scripts.md) - probably a hash continued from the
id string somewhere, NOT found. The map label is therefore a property of the content id, and a skip that completes
the content (or its node) removes the offer only if the content manager also marks it done - not checked here.

"Reminders"-like lines (FLOW.md calls 18178b7a / 82b18e70 reminder-like): they are task-tracker entries. 82b18e70 =
taskLabel of 15 ce3f7634 nodes ("Pay Wyman for the Riata", "Building the Kit Car", "AudaCity Stunts", ...); 18178b7a =
the title of 28 b41c7b26 task tips ("Dunk Will Be In Touch", "The Rusty Anchor", "Save for the Future"; tip text
62d1fa51 "Cal said he was going to the Rusty Anchor.", ...). None of these nodes is in progress in the Lab Fees save.
The phone's Reminders list itself is the notification list of section 7 (texts waiting for a read / reply, calls,
payments, posts, news, hungry / tired).

## 9. Tokens: fea4e5f0 writes the tokens that cda832e2 tests (partly)

Code: fea4e5f0 Execute and ApplyPort (f_183966) both call native _0xDB9375109C264048 with the node's 6e4a88bf hash,
the same native that cda832e2's ApplyPort uses to add a token (branch.md section 5) and T4883 uses for result tokens.
6e4a88bf is held by 394 nodes: the 314 fea4e5f0 (308 distinct tokens; timeout 174ba28b is 0 on all) and the 80
cda832e2 (39 distinct). Of the 39 tested tokens, 7 are written by a fea4e5f0 node, 8 by a content result property
(6b2d33c9 / dffe57d6 / d8d93120 / 320f66aa / b071b9a5 / 6f85d81e), 24 by neither (some other writer: scripts?).
Save check (block 8496351d, tool content_tokens.py): the saves hold 31 / 35 / 35 / 38 tokens. Token 84d9fb5e is in the
Lab Fees save only (not in Gone Fishing, Gear Up, Just a Scratch, nor in any other dump in SP/flow); the only graph
reference to it is fea4e5f0 node 5F5E3654, which sits below 1F918674 ("Just a Scratch" flowtask) option1 ->
C4BB8543 (merge) -> 3DE6A273 -> EC47B925 -> 4B5F9AF2 -> 34B608D1 -> 5F5E3654. So the token appeared after Just a
Scratch was done, as the code says. Four more save tokens (046378ec, 1d7dade3, 2249a5a0, c590e887) equal fea4e5f0
tokens (CFF613EF, 60F39B94, EBCDE777, 94E021A3) and are in all four saves. The finished list cannot confirm a writer ran:
no fea4e5f0 node is in it in any save (lead L6: it holds only terminated ids).

## 8. Re-check snippets

```
cd SP/re-vm
python vmdis.py 17ca1d94 2e0f5 | grep -n "810372829\|push.i32 1200\|T22700\|ldfld.u8 +6\|1<<13\|switch"
python vmdis.py 17ca1d94 2d37e | grep -n "895154609\|596326873\|T5607.s1[27]\|T16977.s0\|85CF5CC01E0013D5\|1106247680"
python vmdis.py 17ca1d94 20d45e | grep -n "1441175250\|1155235276\|1136940543\|831107466\|896834677\|T26171\|switch"
python vmdis.py 17ca1d94 eac3e | grep -n "1<<6\|switch\|1136940543\|831107466"
python vmdis.py 08d17348 54755b | head -24          # NodeEvent kind 1 for received / read
python vmdis.py 17ca1d94 115a95                      # simple wrapper: typed s6 result -> PostEvent kind 0
python vmdis.py 17ca1d94 115f5d 16310f 2eb63 12933d  # holders: PostEvent(port 0, kind 1)
python vmdis.py 17ca1d94 86265                       # ignoreOnSkip test in the second entry
cd SP && python REPO/research/pso/content_stats.py SP           # tables + asserts
python REPO/research/pso/content_behav.py SP 599aa6bd --depth 0  # field map + behaviour class
```
ApplyPort (section 6):
python vmdis.py 17ca1d94 2e59d                       # 599aa6bd: f_2d37e(this,1,1,0); true iff result 2
python vmdis.py 17ca1d94 2d37e | sed -n 60,100p      # existing -> 2; loc10 = priority!=silent && arg1==0
python vmdis.py 17ca1d94 20e03b                      # T3608: f_e9ed5(this, .., 1, port, 0)
python vmdis.py 17ca1d94 e9ed5 | sed -n 1,45p        # already in phone -> ret without reply
python vmdis.py 17ca1d94 e9ed5 | grep -n "ea4b7\|ea4c9\|ea4d8\|T16977.s2\|ea114"
python vmdis.py 08d17348 6eed91 | grep -n "T24330.s1\|T7585\|f_a05e8"
Map offers / tokens: `python REPO/research/pso/content_tokens.py SP`; offers table: section 7b (guidinfo.json join).
Saves: `python SP/wf1/content/s1.py 599aa6bd,cb534cdb,49269997,b72f3453,dc632779,31108767,cb62622b` (run in SP).

## Names (all re-hashed with joaat and compared; 2- and 3-word hits were kept only when they fit the code)

Properties: bodyLabel 6b48279f, commsPriority 92f87ad5, markAsRead 891653da, deliveryStartHour a98dce36,
deliveryStartMin a0e8828c, deliveryEndHour d1e6e63e, deliveryEndMin 9c3b2241, defaultCancelReply 6352c8d7 (3-word
hit), articleId cfe64631, contentTagId 6e4a88bf (3-word hit), timeout 174ba28b, helpLabel c401cfbc, type 3165b05d,
duration db0b92d5, expirationDuration e87f57ac, blocking e540c3d2, taskId 23aeb3e4, taskLabel 82b18e70,
taskDescription 3a0f0baf, taskCategory e2a949f3, parentTaskId b2f150f3, isRequired fea7d256, objectiveLabel 1d462c1d,
taskTipLabel 62d1fa51, radioStationName 22f807b6, trackListName bd642504, shopName e9fdbafa, selector 76f8df52,
config 4b5d12fd, forceApply e7865b00, contentIds 67faa190, ignoreOnSkip fcd7c832 (3-word hit), newsStoryId f167d309,
scriptKey 437ad285, targetCharacter 49ed2b02, unfollow 23da61a6.
commsPriority values: low 0c801d6c, medium 74e06fac, high 3a423fe8, critical 18f63ac8, chain 238b39d9,
contentcomplete 48eb9e9f, deliveredsilently 355af9b1.
Ports: option3 35749c75, option4 46dd3f46, option5 f9c1a50c (the three unnamed ones).
Graph / column kinds: activations 50c89589, cancellations d8cbfcd9, connections d9000d42, conditions e7a3009e,
ints b9d2406c, hashes 16262cbf, bools 08be7788, floats 3f48fef8, vectors 597d7f35; dada: nodes 2043f8dd.
Other constants: flow 72f9fd0c, saved b18b73f0, player_avatar 5b642e54, payments 0c727881, textmessenger de4c1007,
contacts daaf4950, news 6eaf6b7d, socialmedia 590c3b27, fitness 00945ad8.
Still unnamed in this family: 0c00c098 (wait for read / view + reminder), 703a9684, 800472ee (message is written as
read when non-zero), 92e7ec29, fceb20bc, f94aa424 (scheduler conditions), 57ff6bce, 0f50ee8c (post id), 10f4ae00
(account id), 18178b7a, 6bd4ace9, 95581b5c (16-byte task id, resolved with native _0xFDE509DAE3D96C66), ae03641a.

## Dead ends and open points

- b72f3453: the code that resumes a waiting post node was not found. T3677 returns a bare T22700 and subscribes to
  nothing; its resume hook (T26027.s8) is the empty base method. Live: 9EF1853B (no links in or out except its
  activator) left the active list by itself between rounds 2 and 3; 97A31478 was still active after 6 rounds.
- The scheduler's "can deliver now" test f_4d631c and the meaning of fceb20bc / f94aa424 were only skimmed.
- Opcode 235 `select.i32 a,b`: read as "condition true -> b" because that makes markAsRead -> 0x2000 agree with the
  explicit branches of T3608 (0xea119..0xea12d); the x86 handler was not checked.
- Kind 1 reminder handler (T6237, social media) registration site not located; kinds 0/2/3/4 are in f_1a253b.
- Natives _0xF7049FB4CE6EA969 / _0x480014E54CD33903 (task state), _0x7467DC6EF5A16C74 (content id on/off),
  _0xEB259A73699446F5 / _0xE52EA7D1124F58AF (selector/config), _0xDB9375109C264048 were not opened in the exe.
- The save dumps were searched for the reminder type hashes (decimal and hex): no hit.
- a47.json holds list columns (contentIds) in a shifted form (see names_cols.py of the names study); the content ids
  themselves were not listed here.
- (2026-12-02) Open after the finishing pass: which ports the skip machine f_6eed91 is handed (jump side); where the
  "_pm" offer key is composed and whether finishing a content node clears its map offer; who writes the 24 tokens
  tested by cda832e2 that no flow node writes; ApplyPort bodies of 3b9bf9ea (f_1ecd4d) and the early-out of 87876b39.
- The read flag of a skipped 599aa6bd text rests on the `select` reading above (0x2d5b5); for cb534cdb / 49269997 it
  is an explicit branch (0xea114..0xea12d) and does not depend on it.
