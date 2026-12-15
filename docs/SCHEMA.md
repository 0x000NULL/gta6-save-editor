# Schema and names (schema/, names/)

The save JSON is written by the game's parser (RAGE `parStructure` reflection). Every save struct is registered at
start-up, so a running game holds the full schema, even for lists that are empty in a given save:

1. Launch the game (`research/trace8.ps1` shows how; no debugger needed) and note the pid and the
   `victory-image-*` module base.
2. `schema/rpm.py` reads another process's memory (ReadProcessMemory). Find the parser structs by their vtable
   (scan the 0xd00000000 heap for the 8-byte vtable at struct+0, saved as `structobjs.json`), then
   `python schema/schema.py <pid> <image base hex>` walks each: name hash +0x68, size +0x70, base struct +0x08,
   member pointer array +0x20 (count u16 +0x28); each member is {vtable, descriptor}. A descriptor (in the image)
   holds the offset at +0x10, name hash +0x18, type +0x1c, subtype +0x1d; a struct member's struct object at +0x24;
   an array's element descriptor at +0x30 (element size +0x24, fixed count +0x2c); a map's key and value
   descriptors at +0x34 and +0x3c.
3. `schema/match.py` maps each story block to the struct whose members match its keys (all 82 match exactly);
   `schema/mkschema.py` writes `editor-schema.json` for the page.
4. `schema/targets.py` + `schema/harvest.py <pid> <tag>` hash every printable string in the process (case kept and
   lowered) against all hashes in the save and schema. That named all 82 blocks.

Types (type/subtype): 0 bool, 1 s8, 2 u8, 3 s16, 4 u16, 5 s32, 6 u32, 7 float, 11 string (/7 and /11 a 32-bit hash
written "0x%08x", /14 a 64-bit one, /3 and /8 text), 12 struct (/3 polymorphic: "$type" names the struct),
13 array (/1, /4, /11 fixed size; others growable; numbers as {"$content":"int_array" ...}), 14 enum, 15 bitset
({"$bits","$data":["0x…"]}), 16 map (list of {"$key":…, value fields}), 20 vector {"$x","$y","$z"}, 31 int64,
32 uint64, 39 GUID. Floats are written with six decimals.

Naming: field names are compile-time hashes (case-sensitive joaat), so most are not in memory. `names/brute.py`,
`brute3.py`, `brute4.py` try one- and two-word names in Pascal, camel, snake and upper case from game vocabulary
(`names/vocab*.txt`, words from recovered names) and an English list; results go to `names-guess.json` after a
plausibility pass (rejects in the scratch `reject.txt`). Stats (`Stats_2`) are named metric.subject@scope from
three hash tables stored in the block itself; single words crack many of them.

`names/dumpstory.js <vN dir> <out>` writes a story save's blocks to `<out>.json`; `names/diffstory.py a.json b.json`
lists changed fields by name, which is how a field's meaning is pinned down from two saves.

## Addresses

- Title RVAs: AES block 0x5646250, CTR 0x5644da0, counter at file offset 0x62fc890; signer key
  blob .rdata 0x66fd190 (init 0x5603f60, update 0x5604100, final 0x5604180); verifier key
  0x66fd310 (0x56037a0 / 0x5603940 / 0x56039c0); save load checks 0x28d3410, ASAV parse 0x28d0450.
- The tag is not HMAC/RSA-like in any testable way; only the title's code computes it.
