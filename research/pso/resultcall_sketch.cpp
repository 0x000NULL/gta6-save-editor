// resultcall_sketch.cpp - UNTESTED sketch of "flow pass NODE [CODE]" for ViceHook src/flow.cpp (build 1.0.2.1).
// Delivers content result CODE (default 0) to the ACTIVE content node NODE exactly as a mission end does at flow
// level: calls the content behaviour's own result handler 17ca1d94 f_14823C(behaviour, T10152{code, a, b}), which
// releases the 833d9a19 request, switches the content off, stores result code+1, adds the result tokens, posts the
// port (kind 0) through the node's pending Deferred -> executor -> runner PostNodeEvent (queued, applied on the
// runner's next tick, like `flow post`), and runs the completion listeners (ScriptGameCompletion + stat 702d5a0c).
// Optional extras a real pass also has (Discovery 0x80, stats bus) are done with natives, D247 one frame later.
// Not compiled, never run. Evidence: research/pso/findings/resultcall.md; offsets checked by resultcall_check.py.
// Meant to be pasted into flow.cpp's anonymous namespace; it uses flow.cpp's q32/q64/is/typeRecord/scriptCall/
// FnRef/Flow/findFlow/activeNodes/kHeaderMask and the SDK's vh::invoke (sdk/inc/nativecaller.h).

namespace resultcall {

constexpr uint32_t kBehProg = 0x17CA1D94, kStoryModes = 0x0E8E47D1;  // programs the call tree runs in
constexpr uint32_t kResultFn = 0x14823C;          // 17ca1d94 f_14823C(this, T10152 in 2 cells), argc 3, retc 0
constexpr uint32_t kBinderType = 20563, kExecutorType = 12027, kDescType = 15850, kDeferredType = 22700;  // 08d17348
constexpr uint64_t kContentBehaviourHash = 0xC9B96DA99E566EC4ull;     // 17ca1d94 T4883 (record +0x10)
constexpr size_t kRecHash = 0x10, kRecProgram = 0x50;                  // type record: hash, owning program
// object offsets = VM field + 8
constexpr size_t kBinderRunner = 0x08, kBinderExecutor = 0x10;        // T20563 {+0 runner, +8 executor, +16 executor}
constexpr size_t kExecBehaviours = 0x28;                               // T12027 +32: Dictionary<int, T1558>
constexpr size_t kDictEntries = 0x10, kDictCount = 0x18, kDictKeyOff = 0x29, kDictValOff = 0x2C;  // FindEntry 0x524F840
constexpr size_t kBehNode = 0x08, kBehDeferred = 0x10, kBehListeners = 0x50, kBehGuid = 0x58, kBehData = 0x70,
                 kBehResult = 0x78, kBehRegistered = 0x7E;             // T4883 VM +0 +8 +72 +80 +104 +112 +118
constexpr size_t kDeferredSink = 0x10;                                 // T22700 VM +8: delegate (executor f_8D8A86)
constexpr uint64_t kF704 = 0xF7049FB4CE6EA969ull, kB348 = 0xB3482A05B38622A2ull, kD247 = 0xD247C0815238CA93ull;

// Highest valid code per data class (node type). A code above it would store a result with no port: node stuck.
int maxCode(uint64_t dataTypeHash) {
    switch (dataTypeHash) {
        case 0x35D4C7240A9E5AACull: return 0;  // completed
        case 0x5CCD7730774944E5ull: return 1;  // option1..2
        case 0x16A2BA4BA3D0C830ull: return 2;  // option1..3
        case 0x3A48571F839379A0ull: return 3;  // option1..4
        case 0xB5DACFE62A7D6EA8ull: return 4;  // option1..5
        default: return -1;                    // 587765de switches on and leaves; anything else is not content
    }
}

// Content name hash (= completion id) of the story-chain nodes, from the zdatb via resultcall_check.py.
// shortcut: only the Lab Fees -> mtl_wake chain; read the content DB at run time if more nodes need the extras.
uint32_t chainName(uint32_t node) {
    static const uint32_t t[][2] = {
        {0xBE16EF50, 0x5AE70594}, {0x3A0F4AB6, 0xC8513199}, {0x8D1D5CB9, 0x21D03E4F}, {0x2BDCBCCF, 0x2F494854},
        {0xCF59487D, 0x617A1865}, {0x82F71C77, 0xE5A812FE}, {0x76020812, 0x7E930962}, {0x286E9662, 0x07560ABE},
        {0x018E507B, 0x3AA96629}, {0xEA7EAE22, 0xFE5BFE97}, {0xCD5BE500, 0xA4F1724D}, {0x9958F01A, 0x69342474},
        {0x8A13EAEB, 0x30F17E42}, {0xC0247E09, 0x10BE4C94}, {0x25012A4D, 0x420623AF}, {0xC86B8CD3, 0xBBBBEBF6},
        {0x57992DCC, 0xC943252B}, {0x9FD70CAD, 0x1A05C1AB}, {0x553AED00, 0xF59BC26A}};
    for (auto& e : t) if (e[0] == node) return e[1];
    return 0;
}

bool imports(uint64_t thread, uint32_t hash) {  // root program's import table: 24-byte {program*, u32 name hash, ..}
    uint64_t root = q64(thread + 0x20), tab = q64(root + 0x148);
    for (uint32_t i = 0, n = q32(root + 0x144); tab && i < n && i < 512; i++)
        if (q32(tab + i * 24ull + 8) == hash) return true;
    return false;
}

// Same region walk as findFlow: every object whose header is rec.
std::vector<uint64_t> objectsOf(uint64_t rec) {
    std::vector<uint64_t> out;
    uint64_t base = reinterpret_cast<uint64_t>(gameBase()), budget = 1ull << 30;
    static std::vector<uint64_t> buf;
    for (size_t g : {kOldSpace, kYoungSpace}) {
        uint64_t p = q64(base + g);
        MEMORY_BASIC_INFORMATION mi;
        if (!p || !VirtualQuery(reinterpret_cast<void*>(p), &mi, sizeof(mi))) continue;
        void* alloc = mi.AllocationBase;
        for (uint64_t q = reinterpret_cast<uint64_t>(alloc);
             VirtualQuery(reinterpret_cast<void*>(q), &mi, sizeof(mi)) && mi.AllocationBase == alloc && budget; q += mi.RegionSize) {
            if (mi.State != MEM_COMMIT || !(mi.Protect & (PAGE_READWRITE | PAGE_EXECUTE_READWRITE))) continue;
            uint64_t n = std::min<uint64_t>(mi.RegionSize, budget);
            budget -= n, buf.resize(n / 8);
            if (!rd(q, buf.data(), n)) continue;
            for (size_t i = 0; i < buf.size(); i++)
                if ((buf[i] & kHeaderMask) == rec) out.push_back(q + i * 8);
        }
    }
    return out;
}

// runner -> binder (T20563, +8 == runner) -> executor -> executor +32 [node] -> T1558 {desc, behaviour, comps}.
uint64_t behaviourOf(const Flow& f, uint32_t node, std::string& why) {
    uint64_t exec = 0;
    for (uint64_t b : objectsOf(typeRecord(f.prog, kBinderType)))
        if (q64(b + kBinderRunner) == f.runner && is(q64(b + kBinderExecutor), typeRecord(f.prog, kExecutorType)))
            exec = q64(b + kBinderExecutor);
    if (!exec) return why = "no executor bound to this runner", 0;
    uint64_t d = q64(exec + kExecBehaviours), arr = q64(d + kDictEntries);
    int32_t n = static_cast<int32_t>(q32(d + kDictCount));
    uint32_t esz = q32(arr + 0x10), ko = q32(d + kDictKeyOff) & 0xFF, vo = q32(d + kDictValOff) & 0xFFFF;
    if (!d || !arr || n <= 0 || n > 100000 || esz > 128 || vo + 16 > esz || ko + 4 > vo)
        return why = "executor dictionary does not look as expected", 0;
    for (int32_t i = 0; i < n; i++) {
        uint64_t e = arr + 0x28 + static_cast<uint64_t>(i) * esz;
        if (static_cast<int32_t>(q32(e)) < 0 || q32(e + ko) != node) continue;  // free slot / other node
        uint64_t desc = q64(e + vo), beh = q64(e + vo + 8);
        if (!is(desc, typeRecord(f.prog, kDescType)) || q32(desc + 8) != node) return why = "entry desc mismatch", 0;
        return beh;
    }
    return why = "node has no behaviour in the executor", 0;
}

struct PendingStat { uint32_t name; int frames; };
std::vector<PendingStat> g_stats;

}  // namespace resultcall

// Call once per frame from flowTick (script thread): the stats-bus 'passed' message one frame after B348, as the
// jump's content ApplyPort does (17ca1d94 f_124BBA 0x124CFB B348, frame wait 0x124D03..0x124DAD, 0x124DDF D247).
void resultcallTick() {
    using namespace resultcall;
    for (auto it = g_stats.begin(); it != g_stats.end();)
        if (--it->frames <= 0) vh::invoke<void>(kD247, it->name, 1, 0), it = g_stats.erase(it);
        else ++it;
}

// "flow pass NODE [CODE]" branch for flowCommand (after the runner was found and `act` listed).
void flowPass(const Flow& f, const std::vector<Active>& act, const std::vector<std::string>& t, Lines& out) {
    using namespace resultcall;
    uint64_t node = 0, code = 0;
    if (t.size() < 3 || !num(t[2], node) || (t.size() > 3 && !num(t[3], code)) || code > 4)
        return out.push_back({"flow pass NODE [CODE]   (CODE 0..4 = completed/option1 .. option5)", false});
    if (std::none_of(act.begin(), act.end(), [&](auto& a) { return a.node == static_cast<uint32_t>(node); }))
        return out.push_back({"node " + hex(node) + " is not active", false});
    if (!imports(f.thread, kBehProg) || !imports(f.thread, kStoryModes))  // statics of every program in the call tree
        return out.push_back({"not on the story script thread (root must import 17ca1d94 and 0e8e47d1); try again", false});
    std::string why;
    uint64_t beh = behaviourOf(f, static_cast<uint32_t>(node), why);
    if (!beh) return out.push_back({why, false});
    uint64_t rec = q64(beh) & kHeaderMask, prog = q64(rec + kRecProgram), def = q64(beh + kBehDeferred);
    uint64_t dataHash = q64((q64(q64(beh + kBehData)) & kHeaderMask) + kRecHash);
    int mx = maxCode(dataHash);
    if (q64(rec + kRecHash) != kContentBehaviourHash || q32(prog + 0x10) != kBehProg)
        return out.push_back({"node " + hex(node) + " is not a content node", false});
    if (q32(beh + kBehNode) != node || q32(beh + kBehResult) != 0 || (q32(beh + kBehRegistered) & 0xFF) != 1 ||
        !(q64(beh + kBehGuid) | q64(beh + kBehGuid + 8)))
        return out.push_back({"behaviour not waiting (wrong node, result already stored, or Execute not run yet)", false});
    if (!is(def, typeRecord(f.prog, kDeferredType)) || !q64(def + kDeferredSink))  // else no port post: node stuck
        return out.push_back({"no pending Deferred with a subscriber: the port would not be posted", false});
    if (mx < 0 || static_cast<int>(code) > mx)
        return out.push_back({"code " + std::to_string(code) + " is above this node type's max " + std::to_string(mx), false});
    bool listeners = q64(beh + kBehListeners) != 0;
    FnRef fn{kResultFn, 0, prog};
    uint64_t args[3] = {beh, code /* a = 0 */, 1 /* b = 1: f_20055's default event {code, 0, 1} */};
    DWORD x = scriptCall(f.thread, &fn, 3, args);  // pointers may move during the call: none is read afterwards
    if (x) return out.push_back({"f_14823C faulted " + hex(x), false});
    std::string extra = listeners ? "" : " (no completion listeners: no ScriptGameCompletion entry)";
    if (uint32_t name = chainName(static_cast<uint32_t>(node))) {  // what a real pass / the jump also writes
        vh::invoke<void>(kF704, name, 7);   // Discovery FlagState |= 0x80 (no-op if C has no Discovery record)
        vh::invoke<void>(kB348, name);      // stats bus 0x43 {C}
        g_stats.push_back({name, 1});       // 0x45 {C, 1, 0} next frame
        extra += " + Discovery/stats for " + hex(name);
    }
    out.push_back({"result " + std::to_string(code) + " delivered to " + hex(node) + extra +
                   "; the port applies on the runner's next tick (check with flow active)", true});
    vhLog("flow pass node %08llX code %llu", node, code);
}
