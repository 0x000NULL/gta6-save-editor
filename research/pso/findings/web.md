# web: public walkthrough research, chapter 1 -> 2 (2026-12-02)

Status 2026-12-03: a record of the public sources, kept as such. The flow data settled two of its points: Pipework
needs Lab Fees OR Unwanted Attention (merge D3EA08DD), and Feng Shui does not wait for Island Dreams (FLOW.md
'Offline decode', ruled out). The skip follows the flow's chain (fullchain.md), not walkthrough order.
SP (the research scratch folder) is now H:/GTA6/research-scratch.

Method: ~190 pages fetched earlier (list with URLs: SP/wf1/web/sources.tsv; text in SP/wf1/web/txt; derived tables
SP/wf1/web/table_ch12.md, labels_vs_gametext.txt; order file findings/web_order.txt). Sources: PowerPyx per-mission pages
(requirement line each), gta.wiki infoboxes ("Unlocked by"/"Unlocks"), GTABase, IGN wiki, VGC, Beebom, Dexerto.
Labels were matched against the game's English text (SP/alltext.pkl): 60 of 62 label strings exist verbatim.

## Chapter 1 order (PowerPyx requirement / gta.wiki unlocked-by)
Prologue -> Gone Fishing -> {Gear Up, Just a Scratch, Lab Fees, Unwanted Attention} (all four unlock together) -> Pipework
(PowerPyx: needs all four; gta.wiki: unlocked by Lab Fees) -> Hey Arnold! (PowerPyx: after Pipework + a phone call;
gta.wiki: unlocked by Unwanted Attention. SOURCES DISAGREE) -> Island Dreams -> Feng Shui -> Coming Home ->
{Buck Me, Clean Up After Donnie} (together; Buck Me ~half a day later, Donnie the next morning) -> Down to Earth (needs both)
-> {Day Release, Clear Skies} -> Building a Life (auto after Clear Skies) -> Swamped (needs Day Release, Clear Skies, Building a Life)
-> Don Gone -> Recalibration -> Tourist Trap -> Home Sweet Home -> Discharge Time (each auto-starts after the previous).
Chapter 2 then opens with What's in the Bag? (mtl_wake). Mandatory list = the chain above (Pipework is on the PowerPyx
requirement chain; treat it as mandatory). Optional side quests (Steal the Scooter, Get Shirley's Rum, ...) are not.

## Points of no return
- Tourist Trap: PowerPyx (Shirley's Rum page, also Steal the Scooter) says Shirley's Rum and the scooter quest become permanently
  unavailable when Tourist Trap starts. Chapter 1 missables list: IGN All_Chapter_1_Missables. Checking Out ends chapter 2.
- Note: the "missable" sentence in the PowerPyx text that also names Pipework refers to Shirley's Rum, not to Pipework.

## Collect Mandy's Rent / Go See Cal
They are the map/objective labels of missions, not separate nodes: "Collect Mandy's Rent" (text bc09a269) = Pipework
(text id c8513199 'Pipework'); "Go See Cal" (173f4bae) = Unwanted Attention (com_kbos_colat). Checked: PowerPyx page titles
('Pipework (Collect Mandy's Rent)', 'Unwanted Attention (Go See Cal)'), and joaat text lookup in alltext.pkl returns those
strings. Matches lead L10 (waiting nodes 3A0F4AB6 = Pipework, BE16EF50 = com_kbos_colat). Pending-mission map label =
parenthesised subtitle in PowerPyx titles for every mission (table_ch12.md).

## Replay / chapter select / checkpoint
Dexerto 'How to replay missions' (https://www.dexerto.com/wikis/gta-6/how-to-replay-missions/): replay only by loading an
older save (15 manual slots); cannot pick a mission; no chapter select or checkpoint restart mentioned. IGN/Dexerto nav lists
no chapter-select page either. So no player-facing feature found that uses the flow-jump; it may be a debug/dev or
mission-retry-after-fail internal. Unverified beyond that one page (I did not search for in-mission retry on failure).

## Doubts
Hey Arnold! predecessor (above); chapters 3-5 order is only IGN list order; exact "unlock together" semantics come from
walkthrough prose, not from the data.
