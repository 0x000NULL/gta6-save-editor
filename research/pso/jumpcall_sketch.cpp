// jumpcall_sketch.cpp - UNTESTED SKETCH. Calls the game's built-in story-flow jump (program 0x08D17348, controller
// class T17881, method v12 = IFlowController.s8, code 0x7BC90E) from a ViceHook-style native plugin.
// Facts and their evidence: research/pso/findings/jumpcall.md. Nothing here has run. It assumes the helpers of
// ViceHook's src/flow.cpp (scriptThread, libProgram, typeRecord, q64/q32, heap scan, script_call at 0x3DE1F10)
// and extends script_call use to return one cell.
#include <cstdint>
#include <vector>

uint64_t gameBase();
uint64_t q64(uint64_t p);
uint32_t q32(uint64_t p);
uint64_t typeRecord(uint64_t prog, uint32_t t);                            // [prog+0x30] + 0x88*t
std::vector<uint64_t> heapObjectsOfType(uint64_t rec);                   // flow.cpp's heap scan, generalised

struct FnRef { uint32_t offset, pad; uint64_t program; };
using ScriptCallFn = void (*)(void*, FnRef*, uint32_t, const uint64_t*, uint64_t*, uint32_t);
using AllocFn = void (*)(uint64_t* out, uint64_t typeRecord);           // the VM's newobj helper (case 151 calls it)

constexpr uint32_t kLib = 0x08D17348, kCore = 0xB6CB0CEB;               // program name hashes
constexpr uint32_t kControllerType = 17881, kRunnerType = 15749;         // in kLib
constexpr uint32_t kSetType = 8699;                                       // in kCore (HashSet<int>-like)
constexpr uint32_t kStartFlow = 0x38B381, kStopFlow = 0x38B3B8, kJump = 0x7BC90E;   // kLib code offsets
constexpr uint32_t kSetAdd = 0x1EFC10, kDefaultComparer = 0x3426C;       // kCore code offsets
constexpr size_t kScriptCall = 0x3DE1F10, kAlloc = 0x7CD470;              // exe RVAs

// The import table of a program: [prog+0x148], count [prog+0x144], 24-byte entries {u64 program, u32 name hash}.
uint64_t importedProgram(uint64_t prog, uint32_t name) {
    uint64_t tab = q64(prog + 0x148);
    for (uint32_t i = 0, n = q32(prog + 0x144); tab && i < n && i < 512; i++)
        if (q32(tab + i * 24ull + 8) == name) return q64(tab + i * 24ull);
    return 0;
}

uint64_t call(uint64_t thread, uint64_t prog, uint32_t off, std::vector<uint64_t> args, uint32_t retc) {
    FnRef fn{off, 0, prog};
    uint64_t ret[4] = {};
    auto state = reinterpret_cast<uint8_t*>(thread + 0x10);
    uint8_t was = *state;
    *state = 1;                                                           // script_call runs only in state 1
    reinterpret_cast<ScriptCallFn>(gameBase() + kScriptCall)(reinterpret_cast<void*>(thread), &fn,
                                                             uint32_t(args.size()), args.data(), ret, retc);
    *state = was;
    return ret[0];
}

// Step 1 (this tick): stop the flow, build the target set, start the jump. Returns the controller or 0.
// thread must be the story000 script thread (root program name hash 0x5B5EEFFE): the controller, the runner and
// the jump's continuations belong to it (GUESS: continuations run on the calling thread's scheduler).
uint64_t startJump(uint64_t thread, uint64_t runner, const std::vector<int32_t>& targets, int32_t flags = 30) {
    uint64_t lib = importedProgram(q64(thread + 0x20), kLib), core = lib ? importedProgram(lib, kCore) : 0;
    if (!lib || !core) return 0;
    uint64_t ctl = 0;
    for (uint64_t o : heapObjectsOfType(typeRecord(lib, kControllerType)))
        if (q64(o + 16) == runner) ctl = o;                               // VM field +8 = runner
    if (!ctl || *reinterpret_cast<uint8_t*>(ctl + 56)) return 0;          // VM field +48 = busy: a jump is running

    call(thread, lib, kStopFlow, {ctl}, 0);                               // else the jump refuses: IsRunning is true

    uint64_t cmp = call(thread, core, kDefaultComparer, {}, 1);           // allocate before the set (GC can move)
    uint64_t setRec = typeRecord(core, kSetType), set = 0;
    reinterpret_cast<AllocFn>(gameBase() + kAlloc)(&set, setRec);
    if (!set) return 0;
    // same init as 17ca1d94:f_1e0b26 0x1E0BD6..0x1E0BFE (VM field +X lives at object +8+X)
    *reinterpret_cast<int32_t*>(set + 8) = 0;
    *reinterpret_cast<int32_t*>(set + 12) = 0;
    *reinterpret_cast<int32_t*>(set + 16) = -1;
    *reinterpret_cast<int32_t*>(set + 20) = 0;
    *reinterpret_cast<uint64_t*>(set + 24) = cmp;
    for (int32_t id : targets) call(thread, core, kSetAdd, {set, uint64_t(uint32_t(id))}, 1);
    // shortcut: a young-space GC inside Add would move the set and leave `set` stale; this only detects the
    // common case (header no longer the type record). Upgrade: root the set in a VM-visible slot first.
    if ((q64(set) & 0x00FFFFFFFFFFFFFFull) != setRec) return 0;          // header: type record, high byte GC bits

    // args: this, ISet<int> targets, int flags, CancellationToken (one cell, 0 = none: GUESS), bool restart.
    // restart = 1: on success the controller restarts the runner and sets IsRunning again (f_703f7d 0x7040A1..).
    call(thread, lib, kJump, {ctl, set, uint64_t(uint32_t(flags)), 0, 1}, 1);   // returns a Task (ignored)
    return ctl;
}

// Step 2 (later ticks): done when the busy byte is back to 0. Success = the runner holds a new context
// ([runner+8] changed) and the flow runs again; failure (refused, nothing planned) leaves the flow STOPPED,
// so then call StartFlow to undo step 1.
bool jumpFinished(uint64_t ctl) { return *reinterpret_cast<uint8_t*>(ctl + 56) == 0; }
void startFlow(uint64_t thread, uint64_t lib, uint64_t ctl) { call(thread, lib, kStartFlow, {ctl}, 0); }
