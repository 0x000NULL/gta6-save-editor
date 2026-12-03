# names: human names for flow nodes and the remaining hashes

Status 2026-12-03: stands as written (not revisited; nothing in FLOW.md contradicts it). SP (the research
scratch folder) is now H:/GTA6/research-scratch.

Key `names`. Everything here is offline analysis of files on disk (graph asset `a47ff4c987bc8103.zmt`, metadata `dada722e47deec15.zmt`,
message registry `52fdc36226b76ab0.zmt`, content database `2df2f9204443fc32.zdatb`, English text pickle). Nothing was run live.
This file finishes the earlier, cut-off attempt; its tools and outputs were re-checked as stated below.

## 1. What exists (tools and data, all in `research/pso/`)

| file | what |
|---|---|
| `names_cols.py` | exact decoder of the typed property column stores of the graph asset (all 14 value kinds, both stores). Agrees with the branch study's `props.json` everywhere except the type reading of 28 store-2 entries (4.2) |
| `names_build.py` | builds `nodenames.json` (13,339 nodes, labels), `names_graph.json` (links, named properties, conditions), `names_types.json` (type catalogue) |
| `names_flowdump.py` | `python names_flowdump.py <node hex> [depth]` prints node, type + nickname, node kind, labels, properties, conditions, successors by port (activates = list A, cancels = list B), predecessors; also `--find <text>`, `--list <file>`, `--selftest` |
| `names_missions.py` | `missions [<live file>]` = every mission / task content node with title; `live <file>` = the ids of a file grouped by type |
| `names_kinds.py` | node-kind enum vs graph shape (section 3) |
| `names_crack.py`, `names_hashes.json`, `names_verify.py` | joaat dictionary attacks, the cracked list (274 member / property / port names, 218 enum values, 24 content kinds), and the re-check (`python names_verify.py` -> "all checks passed") |

Type nicknames in quotes (e.g. "content, 1 result") are MY reading aid made from each type's property set, they are not game names.

## 2. Node labels

* Content nodes (types 35d4c724, 5ccd7730, 16a2ba4b, 3a48571f, b5dacfe6, 587765de: 696 nodes): every one has a `contentid` label except two 587765de nodes
  (9324EE19, 590B7831) whose GUID is not in the content database. The label is `contentid: <kind word> <mission id> "<title>"`; the GUID is the 16-byte property f22c0512 (read with `names_cols.py`, not from a47.json, lead L5), the title is the English text at joaat(mission id).
  For 595 content nodes the name behind the GUID is only a hash (shown as `#xxxxxxxx`): there is no text under it and it is joaat of an id string we do not have (160 interactiveevent, 95 discoverable, 94 charactermission, 54 secret, 41 puzzle, 35 contactinteraction, 30 storymission, 29 flowtask, ...).
* Components (node field e7a3009e) are labelled `when ...` (timer 0h30m0s, game time, area, game shape name, content tag id ...) from store 2. Checked: every store-2 key = node id << 32 | condition index (`names_verify.py` check 3b), and 8,064 store-2 values equal the ones in `structure/store2.json`.
* Messages (registry keys) show text, sender and thread; contacts, radio stations, map places, unlock notices, awards etc. show the English text behind the key.
* 10,151 of 13,339 nodes have at least one label. The unlabelled ones are plumbing: a46faa0e pass-through 1,127, d65a6753 join 1,033, 1868b8dd merge 673, b72f3453 156, 835d31c9 99, ...

Tests of `names_flowdump.py` (all three print as expected):

* `A03CE927` = type 35d4c724 `content, 1 result`, kind Normal, `contentid: storymission mtl_wake "What's in the Bag?"` {b9adff76f00cd11b8ee8da037f017665}; predecessor: `continue` of 321A9441 (a wait node); 28 successors on port `completed` (awards, a news story, the aftermath content 1905D1A5, a 30 min timer ...). Matches lead L3.
* `BE16EF50` = `contactmission com_kbos_colat "Unwanted Attention"`, completiontag #541ffca3, 8 successors on `completed` (two contacts, an award, the shop 'Big Shots', tutorials, a 10 s wait, merge 4FE665EC, join 6154332B); predecessor `continue` of 7C03DB35.
* `4FE665EC` = type 1868b8dd merge, node field b5184450 = 19 (= its 19 incoming activation links, `names_verify.py` 3a), one successor 0DB5638B (a shop-name list, 'Pay n Spray' shops); predecessors: 18 'Pay n Spray' shop-name nodes plus BE16EF50.

## 3. The remaining hashes

Collision rule used: a name is reported only if its hash matches AND either (a) it is read from the game's own enum (value = joaat(lowercase) AND name hash = case-sensitive joaat(PascalCase): a double match), or (b) it comes from a search with far fewer than 1 expected chance hit, is a natural word and fits the data. Tiers: A certain-level, B strong, C likely (a guess that fits). `names_verify.py` re-hashes all 509 names. Hits from passes with >= 1 expected chance hit were dropped (`wordages`, `posterstoros`, `sideapparitionsshop`, `r65fucircuit`, `jobglocn`, `up_mlspm`).

### Named now

| hash | name | tier | evidence |
|---|---|---|---|
| 4f485502 | Normal | A | enum 7340cd30 of dada.zmt, double hash |
| 7ff12a93 | IsDecision | A | same enum; 1,058 of 1,063 such nodes have >1 incoming link and exactly 1 port = the planner's merge anchors |
| 506c1c9b | IsIncompatible | A | same enum; all 475 have 1 incoming link and >1 ports = the exclusive-choice anchors |
| 021f098a | IsRoot | A | same enum; exactly 1 node (in-degree 0) |
| 7fc5e913 | IsLeaf | A | same enum; 3,106 nodes, 2,533 of them without outputs |
| 81b1b9d0 | storyhub (content kind; 4 objects used by the flow, 20 records) | B | pairs over 118 x 118 prefix words (`lw4.txt`): 3e-5 expected chance hits, single hit |
| 36b5336d | activitylaunchhub (content kind; 31 records: map districts, race series, places) | B | affix pass (13 prefixes x 28k words x 11 suffixes), 0.0047 expected chance hits; records are named 'Watson Bay', 'Oval Track Races', 'Supercar Races' |
| 042879f4 | interactiveevent (content kind; 160 flow nodes) | B | same 118-word pairs, 6e-6 expected hits (was hand-picked earlier, now reproduced by the search) |
| 9d6d8fb4 | passed_bronze (activity result; column 47cd519f also holds finished, first, third, dnf, failed) | B | prefix pairs, 0.0096 expected chance hits |
| 1abb5826 | objective (property of type 8ea8f71f) | A | single-word pass, 0.02 expected chance hits (from the earlier attempt) |
| c90e04b5 | mission id `ant_recov` = 'Dubious Provenance' (storymission; sibling ids ant_chase, ant_intro, ant_srch) | B | prefix + '_' + truncated word, pass expectation 0.19 chance hits over 168 targets; fits the ant_ family and the title |
| c8513199 | mission id `com_kbos_neighb` = 'Pipework' (contactmission) | C | same pass; 'neighb' does not obviously fit the title: a guess |

The enum names corroborate lead L7: its labels root / merge / leaf / choice are the game's IsRoot / IsDecision / IsLeaf / IsIncompatible. Reproduce the shape table with `python names_kinds.py`.

### Still unnamed (searched, nothing passed the rule)

* Content kinds 85e2c250 (24 records, one has the text 'Investigate the Old Hangar') and 843a7830 (66 records, no text). Searched: 450k single words; english x english pairs (1.6e9 space: 1.9 chance hits for 5 targets, only junk); 115 content words x 97k words in both orders; three-word combinations of the 115 words; 33 prefixes x 28k words x 11 suffixes.
* The 475 distinct `1abb5826` ids of type 8ea8f71f (objective ids): none is a key of the English text or the message registry. Tested against 450k single words and the 133 known mission ids x 97k words (both orders): only chance hits (6.4 expected). The same values also occur in properties b2f150f3 (8 times), 18178b7a (4) and fceb20bc (1), so they are shared ids. What string they hash is unknown.
* 52 property hashes of the column store (`names_hashes.json` -> `unknown.prop`), 8 column types, 10 + 23 + 18 members of the three assets: two more passes (115 words x 97k words both ways, three-word combinations) found nothing credible.
* About 165 title-only mission nodes (list in 5.2, where `#xxxxxxxx` is the name hash): three passes gave only ant_recov and com_kbos_neighb.

## 4. Notes on the leads

1. L5 holds: `names_cols.py` and `branch/props.json` agree on every int, bool, float, vec3, 16-byte, u64 and int-array column; hash columns agree after parsing hex vs integer (13,522 + 434 values, 0 differences); store 2 agrees (8,064 values, 0 differences).
2. One difference: `structure/store2.json` reads the 28 store-2 entries of kind b35dbac1 as vec3 (e.g. [0.0, 77104816.0, 0.0, 876.04]); `names_cols.py` reads them as 16-byte ids (3d940d2fd610934c99b7a3049d025b44 has the GUID version-4 nibble where it belongs), so the id reading is the likelier one. Nothing here depends on it.
3. L10 holds: among the 239 active nodes only three are story-type content nodes, 3A0F4AB6, BE16EF50 and 6D00A899 (list 5.1).

## 5. Lists

### 5.1 The 239 nodes active in the Lab Fees save, by type (`python names_missions.py live <lf-live.txt>`)

Type counts: 35d4c724 content x70, a46faa0e wait x49, dc632779 config selector x29, dd87b432 content tag x19, 8ea8f71f objective x11, 1868b8dd merge x8, 31108767 x6, a4a8db73 x6, e3f0759d x6, 5ccd7730 x5, 72d5b19e x5, 86ea4bc7 x5, cb62622b x5, 23bc0e20 x3, 5b5fb344 x2, b891afdc x2 and eight types once.
Of the 76 content nodes (70 + 5 + 1) only 3 are mission / task nodes: 3A0F4AB6 contactmission 'Pipework', BE16EF50 contactmission 'Unwanted Attention', 6D00A899 flowtask #d59833e0 (no title known). The rest are secrets, discoverables, puzzles and interactive events. Output ports are shown in brackets ([-] = none).

```
239 node ids, 0 not in the graph

35d4c724 "content, 1 result"  x70
   01AAED92 [completed] contentid: puzzle #16b773bb
   07ED82C3 [completed] contentid: secret #dd5c8ce9
   0BD132B8 [completed] contentid: puzzle #dd65b579
   1302E2C3 [completed] contentid: discoverable #59fbd9fb
   18A09896 [completed] contentid: discoverable #07018b4f
   245A954E [completed] contentid: secret #ae7336cb
   2921451A [completed] contentid: secret #01b2dd61
   2B078CCF [completed] contentid: discoverable #b0e0b1b7
   2F257039 [-] contentid: discoverable #ffeb961f
   304FC89D [completed] contentid: secret #2eb10c8f
   30503554 [completed] contentid: puzzle #60ad56b3
   369CEB2F [completed] contentid: secret #f09fb1ce
   36BD2FA4 [-] contentid: puzzle #2b3d60ef
   38D7FF5E [-] contentid: discoverable #44170ad8
   3A0F4AB6 [completed] contentid: contactmission "Pipework" #c8513199; completiontag=#207ca153
   3FBA9874 [completed] contentid: puzzle #1a576a84
   44EFB688 [completed] contentid: interactiveevent #a1d640dd
   50740665 [completed] contentid: secret #7ab987ce
   54315836 [completed] contentid: secret #a8f38c86
   5B9F4357 [completed] contentid: interactiveevent #2e8b2a0f
   648E3855 [completed] contentid: interactiveevent #84a09829
   64A44225 [completed] contentid: discoverable #cc7b74cc
   688863A3 [completed] contentid: secret #0edd6e49
   6D00A899 [completed] contentid: flowtask #d59833e0
   6DB7F6CD [-] contentid: discoverable #07e521f1
   708D8E34 [completed] contentid: discoverable #44e84a97
   72BBEB86 [completed] contentid: discoverable #ec2e8803
   73EA631E [completed] contentid: discoverable #fb4b31a6
   75A5C0DD [completed] contentid: discoverable #d993ec37
   77C1B3F1 [completed] contentid: secret #e182dc79
   78A46071 [-] contentid: discoverable #77dd1b35
   7D6BBCB3 [completed] contentid: secret #f95c0ffa
   7D778502 [completed] contentid: discoverable #56bb9aea
   7DADA7E3 [completed] contentid: discoverable #95ec049a
   7E167DFC [completed] contentid: secret #3a7ec587
   81B09511 [completed] contentid: discoverable #5bbe0922
   82BCF50F [completed] contentid: secret #248d78ba
   85D51971 [completed] contentid: secret #10e07bbc
   8858DFBC [completed] contentid: secret #284c2122
   8DB38110 [completed] contentid: secret #2c31291a
   90C53CC9 [completed] contentid: discoverable #06f2fc40
   95D34DB3 [completed] contentid: puzzle #37c7a430
   966AD77B [completed] contentid: puzzle #5856c786
   9834ECAA [completed] contentid: discoverable #22387ad3
   99BD5997 [completed] contentid: secret #a1cb72ce
   9A8330EE [completed] contentid: discoverable "Explore La Costa Hotel" #f15c536f
   9DBA4D44 [completed] contentid: discoverable #8e3fcc76
   A055EABD [completed] contentid: discoverable #547a82f0
   A6059D4D [completed] contentid: discoverable #4c07563b
   AACBB40F [completed] contentid: secret #4f1b3b77
   B09C94AB [-] contentid: discoverable #1f084ee7
   B6306C83 [completed] contentid: secret #149fc681
   BBEDB8C5 [completed] contentid: discoverable #e23e0f94
   BE16EF50 [completed] contentid: contactmission com_kbos_colat "Unwanted Attention"; completiontag=#541ffca3
   C1324C68 [-] contentid: discoverable #68661e83
   C2B9E19F [completed] contentid: discoverable #97f574e9
   C9ADA617 [completed] contentid: discoverable #50275fa6
   CEB480E1 [completed] contentid: secret #ef093819
   D5D90EAA [completed] contentid: secret #9ee097a6
   DA4845F6 [-] contentid: puzzle "Locked Research Site" #af0be053
   DF090872 [completed] contentid: secret #0370e22c
   E1C8EDB9 [completed] contentid: secret #1909829d
   E4C6983A [completed] contentid: discoverable #86d79bc8
   E4DE1750 [completed] contentid: interactiveevent #5b9735a9
   E9A11303 [completed] contentid: discoverable #18f46085
   EE71C090 [completed] contentid: secret #6be2d722
   F6FCFA02 [completed] contentid: secret #53eaf85f
   F8A4EB71 [completed] contentid: discoverable #abd67758
   FCE558EC [completed] contentid: discoverable #9d0ec8d4
   FD362714 [completed] contentid: discoverable #729a2361

a46faa0e "wait (conditions only)"  x49
   030B4EED [continue] when onskipaward=#e4f1b0a5, requiredamount=1, charactertarget=player_jason, item="Large Saltwater Lure"
   08465B69 [continue] when targetcount=9, collectiblecategory=#eda00091, #8ac00d06=0
   0CC63BAE [continue] when targetcount=10, collectiblecategory=#eda00091, #8ac00d06=0
   0D29C7BC [continue] when statenum=#44c9b543, statscope=#d609028b, statitem=#25370910, targetscore=202
   1577D01B [continue] when timer 0h20m0s
   269A826D [continue] when gameshapename=#60148088
   2ED73F4B [continue] when targetcount=5, collectiblecategory=#eda00091, #8ac00d06=0
   3C2B7226 [continue] when gameshapename=#b8d2c788
   3D801E6B [continue] when targetcount=4, collectiblecategory=#eda00091, #8ac00d06=0
   3E17C2DD [continue] when targetcount=7, collectiblecategory=#eda00091, #8ac00d06=0
   482C3BE0 [continue] when targetcount=3, collectiblecategory=#eda00091, #8ac00d06=0
   4D958010 [continue] when collectibleid=#9b1cce13
   52AE2693 [continue] when targetcount=6, collectiblecategory=#eda00091, #8ac00d06=0
   573572DC [continue] when gameshapename=#dd035f5a
   5BE30909 [continue] when statenum=#f3c2e93b, statscope=#d609028b, statitem=stuntjumps, targetscore=130
   60046CE5 [continue] when timer 0h20m0s
   62D843FC [continue] when gameshapename=#60148088
   680B6EBA [continue] when contenttagid=#ee10468b
   6904A76D [continue] when statenum=#44c9b543, statscope=#d609028b, statitem=#b3591c66, targetscore=40
   6EE1F605 [continue] when collectibleid=#31acb586
   7A4DC08C [continue] when gameshapename=#3d22d248
   8417F271 [continue] when gameshapename=#bb32d1bf
   89500186 [continue] when collectibleid=#236f990c
   8CC857C7 [continue] when onskipaward=#0938011b, requiredamount=1, charactertarget=player_jason, item="Medium Freshwater Lure"
   8F09ECF3 [continue] when targetcount=1, collectiblecategory=#9179d7b0, #8ac00d06=0
   9543E20D [continue] when gameshapename=#5b885ed2
   9C961E89 [continue] when entitlementid=subscription
   A1AF93FE [continue] when entitlementid=#69e0b8df
   AA3BAD59 [continue] when entitlementid=rockstaraccount
   AABB1ECD [continue] when collectibleid=#7b6fc90f
   AF223DC1 [continue] when targetcount=8, collectiblecategory=#eda00091, #8ac00d06=0
   B3DD9181 [continue] when collectibleid=#eed53805
   BA6601BE [continue] when targetcount=1, collectiblecategory=#eda00091, #8ac00d06=0
   BB54CDC4 [continue] when contenttagid=#b8abcaf9
   BB6D8C9C [continue] when collectibleid=#67fea22d
   BE32F07E [continue] when statenum=completed, statscope=#8186e29e
   C3B7471A [continue] when game time 1d0h0m
   CCDD9522 [continue] when contenttagid=#9c6cf8a8
   CF84E040 [continue] when statenum=#44c9b543, statscope=#d609028b, statitem=basejumps, targetscore=25
   D0C5567B [continue] when contenttagid=#b580ca4b
   D9005654 [continue] when timerequired=1000, #abd1cc23=1000, gameshapename=#f36338db
   DA285DD7 [continue] when targetcount=2, collectiblecategory=#eda00091, #8ac00d06=0
   DA38CC48 [continue] when timerequired=1000, #abd1cc23=1000, gameshapename=#ee0c2390
   DC172E80 [continue] when collectibleid=#4df16adf & contenttagid=#9086d055
   DF0593BB [continue] when onskipaward=#cbcace69, requiredamount=1, charactertarget=player_jason, item="Medium Saltwater Lure"
   F56E37F1 [continue] when timerequired=1000, #abd1cc23=1000, gameshapename=#97077ab2
   FB74A6D4 [continue] when collectibleid=#40ac5bb2
   FBB2F600 [continue] when entitlementid=#69e0b8df
   FDB6729F [continue] when statenum=#44c9b543, statscope=#d609028b, statitem=stuntjumps, targetscore=130

dc632779 "config selector"  x29
   0D65C874 [-] config=closed; selector=#7f82681e
   239F1A07 [-] config=active; selector=#8c484160
   31249C66 [-] config=enabled; selector=#aa60c430
   32259B5D [-] config=active; selector=#25aa4be7
   38F070C6 [-] config=inactive; selector=#3ff929da
   3DCD5929 [-] config=active; selector=#eda7dc11
   3E423699 [-] config=active; selector=#655abdfc
   4916912B [-] config=after; selector=#192be33b
   4FBF66F8 [-] config=active; selector=#2534ce23
   58F269DF [-] config=inactive; selector=#31c78d77
   64FCA73F [-] config=active; selector=#5f9d270d
   6927F89A [-] config=active; selector=#44e8b93a
   7222EBE2 [-] config=active; selector=#4461aba5
   72F0BE57 [-] config=active; selector=#cc80e44b
   749D5BD7 [-] config=closed; selector=#ae765038
   75ACCE8B [-] config=active; selector=#e36f672b
   7634A787 [-] config=active; selector=#47307df6
   7C02F2E5 [-] config=active; selector=#1692b7b8
   85114C67 [-] config=disabled; selector=doubloons
   938467D0 [-] config=active; selector=#5698743b
   A2FB0CE6 [-] config=active; selector=#3af9427a
   AD29196D [-] config=active; selector=#c9195e60
   AF2DD620 [-] config=active; selector=#46fb23aa
   C6738121 [-] config=active; selector=#dd92c7bc
   CA107246 [-] config=inactive; selector=#1bd964cc
   E5293A6D [-] config=locked; selector=#d03e6bd2
   E8160BC4 [-] config=inactive; selector=#4d32444c
   F360AB2C [-] config=active; selector=#6063b732
   FF39B8E8 [-] config=disabled; selector=meteorites

dd87b432 "content tag (no outputs)"  x19
   04A67302 [-] contenttag=#b5c6409e
   0F1B61CC [-] contenttag=#a9f1591f
   14EA089F [-] contenttag=#6d955702
   2DD677E3 [-] contenttag=#e3fa8c02
   371EC5A8 [-] contenttag=#a552585c
   47F96425 [-] contenttag=#2cd889c0
   53521DC5 [-] contenttag=#a75ce0f1
   57F26A23 [-] contenttag=#b20f25e1
   5BA69E28 [-] contenttag=#7f79717e
   670503AF [-] contenttag=#ecbd8eb2
   7347B10B [-] contenttag=#6a4404dd
   78529461 [-] contenttag=#dc478938
   7D86F455 [-] contenttag=#093ceff4
   8659041E [-] contenttag=#01612dbb
   92B6F90B [-] contenttag=#7f4e9999
   AF4BA761 [-] contenttag=#646a0731
   CE21D9E8 [-] contenttag=#157bc6eb
   D7512736 [-] contenttag=#b77ed1ae
   FD99277F [-] contenttag=#b580be59

8ea8f71f "objective"  x11
   5AD1D643 [completed] objective=#0827422f
   5E7E40EA [completed] objective=#bc36d416
   61E10537 [-] objective=#60311188
   91E4CB2F [-] objective=#e0cc0924
   964115D0 [-] objective=#de0137b5
   9A9828EC [completed] objective=#d929aeae
   9E8B1BD0 [-] objective=#be4944f1
   CD0030F3 [-] objective=#12cc1ab7
   E29C01FF [-] objective=#336d9a01
   EB39648D [completed] objective=#bc24433d
   F7CB0E24 [-] objective=#f12b68d6

1868b8dd "merge (no properties)"  x8
   15BAB540 [continue] 
   4FE665EC [continue] 
   52E01AC6 [continue] 
   5CDC3D51 [continue] 
   9AAB9E18 [continue] 
   BF837C48 [continue] 
   D962AA08 [continue] 
   F73A481E [continue] 

31108767 "content list (no outputs)"  x6
   02CCDF6C [-] contentids: interactiveevent #79619896
   05F4FA67 [-] contentids: activity "Venus Fitness Membership" #e51dab4d
   3E8A8C53 [-] contentids: puzzle #2ba96cb4; puzzle #15db4118; puzzle #5f0a5375; +9 more
   3FC69228 [-] contentids: interactiveevent #52914802
   8769A92E [-] contentids: contact "Brian's Lockup" #afb47cad
   E0BF0BA3 [-] contentids: spawnscene #f521738f; spawnscene #7a5a004d; spawnscene #021287ec; +2 more

a4a8db73  x6
   20442D58 [completed] entityinteraction=#5d7be327; when #e18f4670=#2e87c361
   8F1F3B07 [completed] entityinteraction=#a801dac4; when #e18f4670=#2e87c361
   9737DD3F [completed] entityinteraction=#812bb28b; when #e18f4670=#2e87c361
   B909D1E3 [completed] entityinteraction=#9587ded7; when #e18f4670=#2e87c361
   D1FAFD84 [completed] entityinteraction=#4bf09d9e; when #e18f4670=#2e87c361
   DF9FD263 [-] entityinteraction=#baebdc60

e3f0759d "switch conversation"  x6
   1442503A [-] character=andy; switchvoicename=andy; switchconversationroot=#50fbbb2c
   31CD975B [-] character=brian; switchconversationroot=#abf89227
   71DF4B41 [-] character=player_jason; switchvoicename=jason; switchconversationroot=#0b07162d
   74441433 [-] character=player_lucia; switchvoicename=ai_voicemail; switchconversationroot=#41b7df4a
   C9327D82 [-] character=donnie; switchvoicename=donnie; switchconversationroot=#033f75c4
   EEDE9B7F [-] character=cal; switchvoicename=cal; switchconversationroot=#180f791a

5ccd7730 "content, 2 results"  x5
   25E81D6D [option1] contentid: interactiveevent #7642d722
   2ED49067 [option2] contentid: secret #3906c500
   839F7715 [option1,option2] contentid: discoverable #9cbe4a93
   C0652382 [option1,option2] contentid: secret #45b8cb2c
   F5EF3697 [option1,option2] contentid: contactinteraction #5eefc6c0

72d5b19e "content list (completed)"  x5
   22704FF6 [completed] contentids: interactiveevent #1dd4f1a7; interactiveevent #db95f556; interactiveevent #bbc52d37; +5 more
   27A620CB [-] contentids: interactiveevent #c6ccd750; interactiveevent #b51733e5; when game time 3d0h0m
   4A6E106C [completed] contentids: interactiveevent #f3473764; interactiveevent #50afa29d; interactiveevent #c1aff373; +10 more
   6E48DE12 [-] contentids: interactiveevent #e94638e0; interactiveevent #7b505034; interactiveevent #009fe5de; +3 more
   F99539A5 [completed] contentids: interactiveevent #42831d19; interactiveevent #7fbd8923; interactiveevent #f8cc1d80; +2 more

86ea4bc7 "buildings"  x5
   568DC093 [-] buildingids=[238433]
   5D1D08E1 [-] buildingids=[101042, 13931]
   64B474B7 [-] buildingids=[23843]
   7128E636 [-] buildingids=[12471, 5464, 96051, 93107, 97664]
   A9634CD7 [-] buildingids=[23888, 70913, 10942, 11892, 10955]

cb62622b  x5
   01859DD6 [-] objectivelabel="Paint the wall"; when #e18f4670=#2e87c361
   6BC86298 [-] objectivelabel="Fix the wall"; when #e18f4670=#2e87c361
   C9519972 [-] objectivelabel="Fix the leaky roof"; when #e18f4670=#2e87c361
   D43589A8 [-] objectivelabel=""; when #e18f4670=#2e87c361
   E4DF8F40 [-] objectivelabel="Fix the railing"; when #e18f4670=#2e87c361

23bc0e20 "content pool result"  x3
   AD714CAD [continue] contentid: activity "HS - Route 2" #1d4b5fa2; contentpoolid=hamletracing; result=finished
   C97875D9 [continue] contentid: activity "Win Cash at Boone Speedway" #1e90622c; contentpoolid=hamletracing; result=first
   D0C2D93C [continue] contentid: activity "HS - Route 2" #1d4b5fa2; contentpoolid=hamletracing; result=first

5b5fb344 "conversation pass/fail"  x2
   14A9EC6D [-] conversationroot=#b06c5395; contactid=brian; when #54beaf53
   570907DC [-] conversationroot=#c5ae7e19; contactid=brian; when gameshapename=#4b9f9a71

b891afdc  x2
   B6927B8C [-] gamecontexts=#187f97aa
   C65226F6 [-] uicontexts=#a29b93c6; gamecontexts=buckmedisabled

35a6102b  x1
   A529510C [continue] actionstocheck=read

3a48571f "content, 4 results"  x1
   DB99C6CE [option3,option4,option1] contentid: interactiveevent #a4fa6400; result3tag=#0f079d3e; result4tag=#0f079d3e

3d9916a2  x1
   8FECA314 [-] 

40836152  x1
   5DC2F3DD [-] #d93f455a=donnie

49269997 "message with reply (usedefaultcancelreply)"  x1
   C7EAE7CA [-] bodylabel=msg "Anyway it's all good. Brians prob forgot all abot it already. Trust m…" from donnie in donnie+…

5a8957fa  x1
   9F8452C9 [-] 

9e78a805  x1
   51B24FAF [-] 

f05743e8 "contact"  x1
   14B98790 [-] contactid=joey
```

### 5.2 Every content node of kind storymission / contactmission / charactermission / flowtask (`python names_missions.py missions <lf-live.txt>`)

271 nodes: 101 storymission, 25 contactmission, 115 charactermission, 30 flowtask (the branch study's Table C counts 267; the difference was not traced). 'id' is the mission id where the game's id string is known; `#xxxxxxxx` = id unknown to us, the hash is the name hash in the content database (also the text key of the title). 'LF' = active in the Lab Fees save.
Chapter 2 nodes: A03CE927 mtl_wake, 4D0DD718 mtl_ambul, 33EE17F7 mtl_drive, 2485051D mtl_pain, 2C0933CE mtl_mont, A0E1218E ho_par_frint ('Coffee Break'), AF9FDBBE mtl_cont ('Afternoon Delight'), CDCA69F0 mtl_mud ('Thrillbillies').

| node | kind | id | title | ports | LF |
|---|---|---|---|---|---|
| 8C9868E8 | storymission | #030b538d | Play Nurse | completed |  |
| E825169C | storymission | #0f9ed9c2 |  | completed |  |
| 35697AD2 | storymission | #14108683 | The End of the Road | completed |  |
| 54204C4D | storymission | #23bf8778 | Checking Out | completed |  |
| 6F6B1A5D | storymission | #2fad3b86 | Child's Play | option1,option2 |  |
| E095F276 | storymission | #32367abd | Ocean Beach | completed |  |
| 10FFCE8D | storymission | #360a9f27 | VCIA Takedown | completed |  |
| 8DBD397B | storymission | #36e707dc | Fully Catered | completed |  |
| 1654C7A8 | storymission | #3ad0562c | Dubious Provenance | option1,option2 |  |
| AAFFF13F | storymission | #3ad0562c | Dubious Provenance | continue |  |
| D734A81D | storymission | #6c107a05 | VCIA Takedown | completed |  |
| FDB3F3EC | storymission | #6d9884b6 |  | completed |  |
| 76020812 | storymission | #7e930962 | Coming Home | completed |  |
| 69F1DEC8 | storymission | #8a13959c | The End of the Road | completed |  |
| 6DA1950F | storymission | #8d56c37d | Crosstown Traffic | completed |  |
| 9897C896 | storymission | #9530ab91 | The End of the Road | completed |  |
| 5CBA76FA | storymission | #96f9a142 | The End of the Road | completed |  |
| 90F3F919 | storymission | #97cd310b | The End of the Road | completed |  |
| 79791CD0 | storymission | #9fd04b65 | The End of the Road | completed |  |
| D9573744 | storymission | #a28a5f4d | Fully Catered | completed |  |
| BF3459D5 | storymission | #af46f8c6 | Fully Catered | completed |  |
| C86B8CD3 | storymission | #bbbbebf6 | Tourist Trap | completed |  |
| 57992DCC | storymission | #c943252b | Tourist Trap | completed |  |
| C3253109 | storymission | #d30cf4ae | Crosstown Traffic | completed |  |
| 7F06C74C | storymission | #d3fdd3be | Dubious Provenance | option1,option2 |  |
| ACFD0B83 | storymission | #de5b4ebf | Dubious Provenance | option1,option2 |  |
| CFF805D4 | storymission | #e0f59574 | Checking Out | completed |  |
| 82F71C77 | storymission | #e5a812fe | Coming Home | completed |  |
| 898411BC | storymission | #ea21629b | Play Nurse | completed |  |
| 0057BCB7 | storymission | #f8fb7acc | The End of the Road | completed |  |
| AFDA6AF7 | storymission | air_beach | Cash Injections | completed |  |
| 877CB7AC | storymission | air_bus | Amateur Hour | completed |  |
| 1FDF224F | storymission | air_drone | Close Surveillance | completed |  |
| A6757BD6 | storymission | air_gang | Dirty Work | completed |  |
| 427A4991 | storymission | air_hack | Delivery Method | option1,option2 |  |
| 23DCA5C3 | storymission | air_recru | Team Building | completed |  |
| 20AEA9DC | storymission | air_scope | Too Much Baggage | completed |  |
| 9545B768 | storymission | air_tail | Heavy Lifting | completed |  |
| F4E396F2 | storymission | air_train | Making Gainz | completed |  |
| BAC3B1A5 | storymission | air_truck | Power Play | option1,option2 |  |
| DDE63EAE | storymission | ant_chase | Dubious Provenance | option1,option2 |  |
| 79A9F8C7 | storymission | ant_give | Dubious Provenance | completed |  |
| 9A2D377C | storymission | ant_recov (cracked, tier B) | Dubious Provenance | completed |  |
| 18F3B1E4 | storymission | ant_srch | Dubious Provenance | option1,option2 |  |
| 685239C0 | storymission | ban_carte | The Missing Link | option3,option1,option2 |  |
| 8E675A9F | storymission | ban_explo | Company Property | option3,option1,option2 |  |
| B90DD244 | storymission | ban_final | The Cartel Heist | option3,option4,option1,option2,option5 |  |
| 85EB6AB9 | storymission | ban_pkbmb | Hidden Charges | completed |  |
| FA81A355 | storymission | ban_rescu | Security Expert | completed |  |
| 8A7DD197 | storymission | ban_safe | Safe Word | option1,option2 |  |
| C7C740D8 | storymission | ban_setup | Sinfrontera National Bank | completed |  |
| 12D68F90 | storymission | bil_boss | Taking Liberties | completed |  |
| D56CD134 | storymission | bil_confr | Starting From Zero | completed |  |
| CD5BE500 | storymission | bil_fun | Day Release | completed |  |
| 9FD70CAD | storymission | bil_house | Home Sweet Home | option1,option2 |  |
| A03CAEC5 | storymission | bil_law | Honest Abe | completed |  |
| F729F426 | storymission | bil_preci | Protective Custody | option1,option2 |  |
| D737BF42 | storymission | bil_preg | VC Baby | option1,option2 |  |
| 6E99A861 | storymission | bil_red | Caught Slipping | completed |  |
| 553AED00 | storymission | bil_wheel | Discharge Time | completed |  |
| B2150F00 | storymission | clb_deal | Dealer's Choice | option3,option1,option2 |  |
| E6700EEA | storymission | clb_evi | Fresh Evidence | completed |  |
| D897FCC6 | storymission | clb_heli | Photo/Shoot | completed |  |
| ED45730F | storymission | clb_meet | Welcome to Vice City | completed |  |
| E187592C | storymission | clb_party | Headliners | option3,option1,option2 |  |
| C4006BED | storymission | clb_promo | Watch It | option1,option2 |  |
| 180036EA | storymission | clb_scuff | Top Billing | completed |  |
| 3CF5D21B | storymission | clb_steal | Ride or Die | option1,option2 |  |
| AAAC9F8A | storymission | clb_tower | Bricked Up | option1,option2 |  |
| 1541778F | storymission | clb_video | Cooties | completed |  |
| 531D79BB | storymission | coa_dog | Doggie Bag | completed |  |
| 5D9F71F5 | storymission | coa_helis | Bird in the Hand | completed |  |
| 807C964B | storymission | coa_raid | Operation Savage Glory | completed |  |
| 2D95FB88 | storymission | coa_ship | Operation Savage Glory | completed |  |
| 2BDCBCCF | storymission | com_sfh_mvfn | Feng Shui | completed |  |
| A0E1218E | storymission | ho_par_frint | Coffee Break | completed |  |
| 25012A4D | storymission | ho_par_keyco | Recalibration | completed |  |
| 8A13EAEB | storymission | int_air | Swamped | option1,option2 |  |
| 286E9662 | storymission | int_bank | Buck Me | completed |  |
| 8584206E | storymission | int_chase | Gone Fishing | option1,option2 |  |
| 5C26B547 | storymission | int_cred | Prologue | completed |  |
| EA7EAE22 | storymission | int_plnsh | Clear Skies | option1,option2 |  |
| 92396B93 | storymission | int_prolo | Prologue | completed |  |
| 5B2FAC83 | storymission | mny_car | Company Cars | option1,option2 |  |
| F6CC073B | storymission | mny_escrt | Adventures in Babysitting | completed |  |
| 14145070 | storymission | mny_hotel | Ocean Beach | completed |  |
| 53771CA4 | storymission | mny_kidnp | Child's Play | completed |  |
| 7D77DE74 | storymission | mny_kidnp | Child's Play | completed |  |
| A898E844 | storymission | mny_party | Party Hard | completed |  |
| 4D0DD718 | storymission | mtl_ambul | Ambulance Chaser | option1,option2 |  |
| AF9FDBBE | storymission | mtl_cont | Afternoon Delight | option1,option2 |  |
| 33EE17F7 | storymission | mtl_drive | Girls' Trip | completed |  |
| 2C0933CE | storymission | mtl_mont | Breakfast Run | option3,option1,option2 |  |
| CDCA69F0 | storymission | mtl_mud | Thrillbillies | option1,option2 |  |
| 2485051D | storymission | mtl_pain | Slam Dunk | completed |  |
| A03CE927 | storymission | mtl_wake | What's in the Bag? | completed |  |
| 85AD5E13 | storymission | rob_bank | Credit Check | option3,option1,option2 |  |
| 905FCFFC | storymission | rob_death | Sunset | completed |  |
| 10BB0C98 | storymission | rob_drive | First Impressions | completed |  |
| 2AEA11A4 | storymission | rob_veh | Meet the Heders | completed |  |
| F43E37C2 | storymission | sfh_taxi | Another Life | completed |  |
| DC43C745 | contactmission | #04914e8d | Here, Kitty Kitty | completed |  |
| 92B06BCD | contactmission | #0aabbf63 | Bad Driver! | option3,option1,option2 |  |
| BCDC8945 | contactmission | #1ec55585 |  | completed |  |
| 2A54BD24 | contactmission | #2be94893 | Car Service | completed |  |
| 24291CCB | contactmission | #32ec17ab |  | completed |  |
| 018E507B | contactmission | #3aa96629 | Down to Earth | completed |  |
| 80117A7F | contactmission | #3b96ea90 |  | completed |  |
| 0EFCBAEF | contactmission | #74ed2fe5 | The Last Mile: Over and Out | completed |  |
| 4AAD5602 | contactmission | #8d14cfe4 | The Last Mile: Stormy Weather | completed |  |
| A3D087E0 | contactmission | #8da04fdf |  | completed |  |
| 8B4CA7DE | contactmission | #9d45afc5 | Overnight Charges | option1,option2 |  |
| 65BFF777 | contactmission | #e5de4b4d | Overnight Charges | option1,option2 |  |
| 491D8680 | contactmission | #e77dd015 | If the Clothes Fit | option1,option2 |  |
| 3F58776F | contactmission | #ee5fe964 |  | completed |  |
| 3F7D2082 | contactmission | com_cbo_cbint | Boobie Time | completed |  |
| D0D962A8 | contactmission | com_deal_intr | Tyrone | completed |  |
| C0247E09 | contactmission | com_kbos_clean | Don Gone | option1,option2 |  |
| BE16EF50 | contactmission | com_kbos_colat | Unwanted Attention | completed | ACTIVE |
| 3A0F4AB6 | contactmission | com_kbos_neighb (cracked, tier C) | Pipework | completed | ACTIVE |
| C4DA3580 | contactmission | com_kbos_neighb (cracked, tier C) | Pipework | - |  |
| 8D1D5CB9 | contactmission | com_kbos_radr | Hey Arnold! | option1,option2 |  |
| AA6777D0 | contactmission | com_kbos_shop | Lab Fees | option1,option2 |  |
| 9958F01A | contactmission | com_sfh_fltpk | Building a Life | completed |  |
| 1EC7958D | contactmission | com_show_trailer | Delivery Day | option1,option2 |  |
| 86241177 | contactmission | com_up_bbwor | Blood Sweat and Gear | option1,option2 |  |
| FE30D3AA | charactermission | #0018a952 | Climbing the Cellerichain | option3,option1,option2 |  |
| 7D0D6AAE | charactermission | #07acfa38 | AudaCity Stunts: Downtown | completed |  |
| 3580E071 | charactermission | #0a6cd599 | Meditation Outro | completed |  |
| 572D8934 | charactermission | #0f5efaae |  | completed |  |
| 01928BEE | charactermission | #1b32e06f |  | option3,option4,option1,option2 |  |
| 34FB193B | charactermission | #1d39bcd7 | Lucia Tutorial Meditation 02 | completed |  |
| 7050A4E9 | charactermission | #1e47609f | Lucia Tutorial Meditation | option1 |  |
| 1E722157 | charactermission | #2180a887 |  | completed |  |
| CA9FE4B1 | charactermission | #21c05ebd |  | completed |  |
| 9F49ABFB | charactermission | #26b8a96d |  | completed |  |
| 767AF876 | charactermission | #27464a5e |  | completed |  |
| 5B4288FA | charactermission | #2d34b0c8 |  | option1 |  |
| D4A3EF99 | charactermission | #2e5ff1f3 |  | completed |  |
| 6F22C05D | charactermission | #2ea58211 |  | completed |  |
| CB438CFA | charactermission | #2f3e2b40 |  | completed |  |
| BC739A75 | charactermission | #35d2b794 | Pick Up the Deviant | completed |  |
| E329558E | charactermission | #3d19a36e |  | completed |  |
| 4A8A2D73 | charactermission | #3fff0e2d |  | completed |  |
| 5E66F85A | charactermission | #40850eec | Red Rocks Meditation | completed |  |
| D67687FC | charactermission | #45376922 | Aerial Application | option1,option2 |  |
| A2C3E9CE | charactermission | #454c9a54 |  | option1,option2 |  |
| C52336CA | charactermission | #4705fc2b |  | option1,option2 |  |
| C8DC351C | charactermission | #4a4d3b03 |  | option1,option2 |  |
| CCCDF502 | charactermission | #4d084334 | Climbing the Cellerichain | completed |  |
| 5CABCFC1 | charactermission | #4dc7a971 | Jutting Cliff Meditation | completed |  |
| A038AC1D | charactermission | #4e937275 | Pick Up the Kit Car | completed |  |
| 81774A5A | charactermission | #4f771861 |  | completed |  |
| 5C799F59 | charactermission | #55414619 |  | completed |  |
| C981B3A2 | charactermission | #5683b21c |  | option3,option1,option2 |  |
| 24069D6F | charactermission | #5cdf28ed |  | option1,option2 |  |
| 03BCA411 | charactermission | #5da914ef |  | option1,option2 |  |
| 1E937D02 | charactermission | #5f4ae7b9 | Climbing the Cellerichain | option1,option2 |  |
| A99F1F88 | charactermission | #5f5aa1da |  | option1,option2 |  |
| 420D4E5F | charactermission | #5f895769 |  | completed |  |
| B8997E7B | charactermission | #63a9e2ea |  | completed |  |
| E9AE2E0B | charactermission | #63c2d583 | Swamp Meditation | completed |  |
| AA31EBAC | charactermission | #64048fc1 |  | completed |  |
| 0BD0775A | charactermission | #6404c17c |  | completed |  |
| F1306EC9 | charactermission | #64c2deb8 |  | completed |  |
| A54D9AF2 | charactermission | #64f9d7d5 | Worn Stone Meditation | completed |  |
| 2E52C93F | charactermission | #66e63152 |  | completed |  |
| 9737FFD0 | charactermission | #6cf9718d |  | completed |  |
| 04D74313 | charactermission | #6d0ff04b |  | option3,option4,option1,option2,option5 |  |
| 04EA5AB7 | charactermission | #700e5cf5 |  | option3,option4,option1,option2 |  |
| 2A4822B9 | charactermission | #7190711e | Water Wheel Meditation | completed |  |
| 390EC5B1 | charactermission | #71fc5129 |  | option1,option2 |  |
| D88DF72A | charactermission | #72437268 | Smooth Sand Meditation | completed |  |
| 55527DFA | charactermission | #7884441a |  | completed |  |
| 0B8F732B | charactermission | #78acbaf5 |  | option3,option4,option1,option2,option5 |  |
| 85B7DED5 | charactermission | #7aa1eeb6 |  | completed |  |
| B0A38666 | charactermission | #8037df2a |  | completed |  |
| D9181F44 | charactermission | #82c3e446 | Aerial Application | completed |  |
| 64E2D10E | charactermission | #83598d66 |  | option3,option4,option1,option2,option5 |  |
| 4AAAE4B5 | charactermission | #87759ce8 | Waterfall Meditation | completed |  |
| 9006DDC1 | charactermission | #8b8f432d |  | option1,option2 |  |
| 779D4D7E | charactermission | #8eac8c4d |  | - |  |
| BC294FC0 | charactermission | #8eac8c4d |  | option1,option2 |  |
| 02D89377 | charactermission | #900bf652 |  | option3,option4,option1,option2 |  |
| A2B2F7F5 | charactermission | #90622fbc |  | option1,option2 |  |
| 423031CC | charactermission | #950c3815 | Seaside Meditation | completed |  |
| 40023181 | charactermission | #a21f22b2 |  | option3,option1,option2 |  |
| 66672A36 | charactermission | #a3bc7019 | Veteran Hunted | completed |  |
| F4297B22 | charactermission | #a58e25ef |  | option3,option4,option1,option2,option5 |  |
| AB30BA86 | charactermission | #a9ada678 | Pick Up the Mamba GT | completed |  |
| D0BB271E | charactermission | #a9d3bf31 |  | option1,option2 |  |
| 9E85318E | charactermission | #ab1b9db3 |  | option1 |  |
| 5CC06D4B | charactermission | #ab5dd424 |  | option3,option4,option1,option2,option5 |  |
| A1B3E551 | charactermission | #af6367fa |  | completed |  |
| 01A90CF1 | charactermission | #b032b1ad | Aerial Application | option1,option2 |  |
| 0F9674A9 | charactermission | #b0fa3900 |  | option1,option2 |  |
| BD0A420B | charactermission | #b7fc0b89 |  | completed |  |
| 6ABA5177 | charactermission | #b8ac868a |  | completed |  |
| 9F7E7AD5 | charactermission | #ba5f3b0f |  | option3,option4,option1,option2 |  |
| C10AE38A | charactermission | #ba85d260 | Pick Up the Transgressor | completed |  |
| FCC153D8 | charactermission | #bb0ffb33 |  | option3,option1,option2 |  |
| 5816F4A6 | charactermission | #bc0c6be8 |  | option1,option2 |  |
| 85E346AF | charactermission | #c298a9a3 |  | - |  |
| 2E9AD343 | charactermission | #c6a4785b |  | option3,option1,option2 |  |
| 9D391944 | charactermission | #cbc12cb3 |  | completed |  |
| 8A571D20 | charactermission | #cef46b49 | Read the Label | completed |  |
| B4C0596E | charactermission | #cf53a2e1 |  | - |  |
| 9966545C | charactermission | #d211fef6 |  | option3,option4,option1,option2,option5 |  |
| D57E1F9A | charactermission | #d3661f7e | Tip Line Photo | completed |  |
| 9CE73934 | charactermission | #daf120c1 | AudaCity Stunts: VCIA | completed |  |
| D4D493BC | charactermission | #dc2fced7 |  | option3,option4,option1,option2 |  |
| 51B9CEB4 | charactermission | #e43aa821 | Pick Up the Riata | completed |  |
| E6C723EB | charactermission | #e7cb8e2f |  | option1,option2 |  |
| 6B46D728 | charactermission | #e80be548 |  | completed |  |
| A82AAEF8 | charactermission | #e97d8b07 |  | option1,option2 |  |
| BF972A57 | charactermission | #ec6ad8fd |  | option1,option2 |  |
| 8E2C223F | charactermission | #f19a609c |  | option3,option4,option1,option2,option5 |  |
| 81D9FD4C | charactermission | #f1b62404 |  | completed |  |
| C90CB045 | charactermission | #f518f032 |  | option1,option2 |  |
| F113EA2E | charactermission | #fb3e9a66 |  | option3,option4,option1,option2 |  |
| 72D5EF60 | charactermission | #fcadd54c |  | completed |  |
| 3515AEE3 | charactermission | csc_dig_data | Lawyer Up | completed |  |
| AB2090A3 | charactermission | csc_drt_cnvy | Twist Wrist, Smash, Grab | option3,option1,option2 |  |
| 48AEC03A | charactermission | csc_drt_final | Hometown Heroes | completed |  |
| 3778FCBE | charactermission | csc_drt_mall | Mall Rats | option3,option1,option2 |  |
| C9C24DE2 | charactermission | csc_drt_prep | The Impaler | completed |  |
| 5C2DDF0A | charactermission | csc_eco_whale |  | option3,option1,option2 |  |
| 3F16B037 | charactermission | csc_mlm_initi | PEACH! | completed |  |
| B97E0D5F | charactermission | csc_mlm_wrhs | Puff Puff Pass | completed |  |
| 6BECA975 | charactermission | csc_mom_flip | Mami Knows Best | completed |  |
| 1C44A526 | charactermission | csc_mom_msevn | South Leonida Real Estate | completed |  |
| 73087E8F | charactermission | csc_srs_bybst | Brother to Brother | option1,option2 |  |
| B3D95257 | charactermission | csc_srs_ropes | Bumper to Bumper | option1,option2 |  |
| 85CECCC6 | charactermission | csc_stu_party | The AudaCity | completed |  |
| 353F29E8 | charactermission | csc_stu_plane | Catching a Whale | completed |  |
| CF59487D | charactermission | csc_trh_chart | Island Dreams | completed |  |
| FD33344D | charactermission | csc_trh_plane | Maritime Disputes | completed |  |
| 435658D4 | charactermission | csc_trh_rival | Treasure Hunter - Rivals | completed |  |
| 3B1E5B12 | charactermission | css_farmtr | Buddy...? | completed |  |
| C0742DE7 | charactermission | css_mmgmp | Skunk Apeology 101 | option3,option4,option1,option2 |  |
| 577749AF | charactermission | css_ufoara | Non-Disclosure Agreement | completed |  |
| 2ED28E2C | flowtask | #145c5b23 | Just Moved In | completed |  |
| C6BB4257 | flowtask | #1612ef39 |  | completed |  |
| B928CB97 | flowtask | #2007429b | Collect your '55 Vapid Stanier | completed |  |
| 8B6D9DB7 | flowtask | #2590efe8 | Collect your Dominator Buggy | completed |  |
| 9B64B0C9 | flowtask | #2f344561 |  | completed |  |
| 80685507 | flowtask | #30d513e9 | Pick Up Groceries | completed |  |
| 090B368B | flowtask | #4719bf87 |  | - |  |
| 8B6C9445 | flowtask | #50f6730a | Risen From the Ashes | completed |  |
| 0EA3EE18 | flowtask | #5c0b9ce8 | Behind on Payments | completed |  |
| 941FF956 | flowtask | #5cb7db5c |  | option1,option2 |  |
| 6F40F559 | flowtask | #5d1ff79c |  | - |  |
| 556D6294 | flowtask | #5dcd3cd3 | Dre'Quan's Gift | - |  |
| CCD62768 | flowtask | #64957eea | Keepsake | completed |  |
| 3C2471D2 | flowtask | #7a153725 |  | option1,option2 |  |
| DCF93FD1 | flowtask | #7ad3b9c8 |  | - |  |
| C32DF869 | flowtask | #7d0390a1 | Behind on Payments | completed |  |
| B093FCCD | flowtask | #818a3186 |  | - |  |
| 93812CA8 | flowtask | #8c9379f4 | Collect your Venturas BLVD Elegy | completed |  |
| C0EEA94F | flowtask | #8cfa0575 | Explore Capri Together | - |  |
| D1A409AF | flowtask | #ab1bcfad |  | completed |  |
| 9D6E8379 | flowtask | #ab5b5242 | Gear Up | completed |  |
| 5B56FAC9 | flowtask | #cc9c15c2 | Behind on Payments | completed |  |
| 1F918674 | flowtask | #d244cb70 | Just a Scratch | option1,option2 |  |
| 35E3767A | flowtask | #d244cb70 | Just a Scratch | continue |  |
| 6D00A899 | flowtask | #d59833e0 |  | completed | ACTIVE |
| 2292A831 | flowtask | #d87e30f8 | Behind on Payments | completed |  |
| D04CA003 | flowtask | #dd3cb651 | Go Home and Sleep | completed |  |
| D4C46B13 | flowtask | #e48c934a | Just a Scratch | completed |  |
| 3DBD93B8 | flowtask | #f51ef13e | Flowers For a Lady | option3,option4,option1,option2 |  |
| E762D7FA | flowtask | #ff9d7107 | It's a Date! | - |  |

## 6. Dead ends and caveats

* Most of the cracking (271 names) was done by the earlier attempt; only the rows marked above are new. Tier C names are guesses that fit the data.
* 'storyhub' / 'activitylaunchhub' / 'interactiveevent' name content KIND hashes; what the runner does with the kinds is not decoded here.
* Table C count (267) vs 271 here is untraced. mtl_check and bil_motel have no content record (lead L3), so they are not in 5.2; com_mech_intr has a record but no node.
* a47.json must not be used for 16-byte / u64 / vec3 / array properties or for store 2.

## 7. Re-check recipes

```
cd research/pso
python names_verify.py                              # all names re-hashed, enums double-checked, store keys, GUID record
python names_kinds.py                               # node kind vs graph shape
python names_flowdump.py A03CE927 ; python names_flowdump.py BE16EF50 ; python names_flowdump.py 4FE665EC
python names_missions.py missions <SP>/lf-live.txt  # section 5.2
python names_crack.py pairs <targets> <prefixes> <words> _     # the new cracks; word files in SP/wf1/names: lw4.txt, lw3.txt, w_all.txt, mpre.txt, trunc.txt
```
