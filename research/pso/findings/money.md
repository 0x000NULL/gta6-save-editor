# Money: wallets, home stash, checking and savings (2026-12-16, offline)

Saves read only, no game launch. 117 distinct story saves of ours under `H:/GTA6/save-backups` and `H:/GTA6/layers`,
plus 15 story slots from a player's backup (all chapter 2 and later, played normally with a mod menu). Item data
from `catalog_sp` (`H:/GTA6/research-scratch/wf2/unlocks/catalog_sp.json`), text from the English text table
(`data.rpf/8410e9bb60b98d7e.rpf/0691181643bace08.bin`, read with `names/texttab.py`). Scopes: 25350e5c = Jason,
b3634b85 = Lucia, 5b5eeffe = whole game.

## Where the money is

Every amount is one or more stacks of item 7c407083 (Cash) in Inventory_2. The stack's item slot (the category
column, 12ae4287) sets its cap. Checking and savings are split over one stack per tier; the account's amount is the
sum. Stats_2 keeps a copy of each amount.

| money | inventory, slots (cap) | stat copy | ledger |
|---|---|---|---|
| Jason's wallet | c0000003: f8248dc6 (20,000) | 6cd9e9f2 @ Jason | none |
| Lucia's wallet | c0000002: f8248dc6 (20,000), any guid but 8395326936396603326 | 6cd9e9f2 @ Lucia | none |
| Jason's home stash | c0000002: f8248dc6 (20,000), guid 8395326936396603326 | b2b08393 | none |
| BuckMe checking | c0000002: 006854cf (15,000), 81cc2559 (85,000), 9e5f7b71 (400,000), 33aff5cf (1,500,000) | f910bc27 | 1e1e8a08 |
| Family Savings | c0000002: 937a1270 (5,000), 788d0627 (95,000), a4373f43 (400,000), 8d339a67 (500,000), 3afc3978 (1,000,000) | 76ec53b8 | f4a14422 |

Checking tiers add up to 15,000 / 100,000 / 500,000 / 2,000,000. That's the game's Standard, SILVER ($100,000),
GOLD ($500,000) and BLACK ($2,000,000) checking accounts (text 10d6210c, 87c9c12b, d8ea1c79). Savings tiers add up
to 5,000 / 100,000 / 500,000 / 1,000,000 / 2,000,000. Those are the FAMILY SAVINGS goals in the text (be9678c1,
f9ab6eea, e3d84344, a99dcecc "final ... goal of $2,000,000"), and the six BuckMe tier names (Buckin' Broke, Bucked
Dry, Decently Bucked, Buckin' Set, Rich as Buck, Buckin' Max) are the states around five goals. Web guides list a
$10,000 goal too; neither the text nor the slots show one.

Checks: in all 15 player slots the checking stacks sum to the 1e1e8a08 Balance and to f910bc27, and the savings
stacks to the f4a14422 Balance and 76ec53b8 @ Lucia. In our 117 saves: Jason's wallet = its stat in 111 (misses:
the prologue save and saves our own tools edited), Lucia's wallet in 114, the home stash in 108 of 109. A missing
stack means 0. Lucia never has more than one wallet stack.

The home stash holds 2,480 in the prologue and counts for Jason only (fac57990 @ Jason = his wallet + stash +
checking). None of the player's chapter 2+ saves have it. Guides: the floorboard stash, pocket cash and checking
are wiped at the end of chapter 1 (Home Sweet Home). Our chapter 2 saves still have it at 20,000, but that came
from our own cash edits.

Checking opens in Buck Me (chapter 1). Its first ledger entry is Jason's +500 at Down to Earth. At the chapter 2
start it goes -2,300 to 0 (reason f7550e55; text "Checking Account frozen" / "reactivated"). Savings: Lucia's two
+250 deposits come before Recalibration, and 4,500 moved from checking took it to exactly 5,000, the first goal.

The player's mod menu wrote savings past the tier caps: in Safe Word, 120,000 in 937a1270 (cap 5,000), 120,000 in
788d0627 (cap 95,000) and 260,000 in a4373f43. Moving the extra up to 5,000 / 95,000 / 400,000 keeps the 500,000
total. The player did that by hand and reported (2026-12-16, Discord) that their checking could then deposit and
withdraw up to $500,000, where before it was held at a lower limit. So the checking limit follows the savings goals
reached, and a goal seems to count only when its tier stack is full, not over. Guides pair them the same way
(savings $100,000 -> checking $500,000). The player also said savings itself never looked wrong, so the over-cap
savings stacks were not visibly cut. In two older player saves (Caught Slipping, Ride or Die) the 15,000 checking
tier holds 210,802 and 283,802 with no 400,000 tier stack.

## Ledger (ScriptBankLedger)

Three lists of entries {9d8e7980 sequence, 6d0bd92f inventory, f0e40798 who (d058819f = player_lucia), 37f7ebed,
d876c338, cfcdc72c, 706a1287, a662d8be Delta, 818f6f6d Balance}; 92a8e532 adds a guid (1d8ea5ae) and has one empty
entry in our saves (the player's has up to 5, last Balance -1). A fourth list 61b52c47 {ef3665c9, 432b921c} is one
empty entry. The checking list keeps at most 100 entries. The game does not rebuild amounts from it: the Balance can
lag (a 600 checking stack with a last Balance of 0 in run-32 v95).

## Other cash slots in catalog_sp

Cash can sit in 24 slots. The rest: ce548cf5, 8cb0ee3f, 89b0cc4e (no cap), 5a709045 5,000, 5eb6df7c 10,000,
294d4374 30,000, 45e7f673 45,000, db7e8e1c 100,000, 3f3827b5 100,000, bf05c3c8 450,000, 5ccc9f66 1,500,000,
153116ce 4,000,000, 3cff7c31 5,000,000. The player's saves use ce548cf5 (28,300 and 58,270); not identified.

## Open

- Where the game keeps the checking tier it has unlocked (story progress), and whether the stacks have to fill in
  order (one player save has money in the 400,000 checking tier with the 85,000 tier empty).
- Whether a save with savings moved between tier stacks loads as expected.
