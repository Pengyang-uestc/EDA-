#ifdef _DEBUG
// 调试版:让 new/malloc 记下分配位置,长跑时用两次检查点比较"仍然存活的内存块",区分真泄漏和内存堆自身的开销
#define _CRTDBG_MAP_ALLOC
#include <crtdbg.h>
#endif
#include <wx/wx.h>
#include <wx/vector.h>
#include <wx/dcmemory.h>
#include <wx/file.h>
#include <wx/filename.h>
#include <wx/utils.h>
#include <wx/datetime.h>
#include <wx/thread.h>
#include <cwctype>
#include <chrono>
#include <vector>
#include <string>
#include <array>
#include <algorithm>
#include <cstdio>
#include <sstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <set>
#ifdef _MSC_VER
#include <windows.h>
#include <psapi.h>
#pragma comment(lib, "psapi")
#endif
// 基准要直接调用画布的私有成员(DrawScene / NotifyChanged / viewZoom):先把 DrawingCanvas.h 用到的头文件
// 都包含一遍,再把 private 临时改成 public,只作用于 DrawingCanvas.h 自身;类的布局不变。
#include "core/Component.h"
#include "file/CircuitFile.h"
#include "file/NetlistExport.h"
#include "file/GedaExport.h"
#include "file/KicadSchExport.h"
#include "sim/Simulation.h"
#define private public
#include "editor/DrawingCanvas.h"
#undef private

// ================================================================
// 性能基准(不弹窗口):生成不同规模的测试工程,实测打开、首屏绘制、求值、保存和定时步进的耗时。
//   用法: perf_bench.exe <输出目录> <examples 目录> <用例名>
//   用例: pt01_100 / pt01_500 / pt01_1000 / pt01_10000 / reverse_1000
//         dense_1m / dense_6m / dense_10m / pt03 / pt04 / pt04paint / pt04_<步数> / depth_<非门个数>
//         辅助用例: focusprobe(只读诊断前台窗口和键盘焦点) / pt04leak_<步数>(仅调试版:列出检查点后仍存活的内存块)
//   结果追加到 <输出目录>/perf_bench.log(UTF-8),生成的测试工程也放在这个目录。
//   窗口全部不显示(只创建隐藏的框架和画布),不占用鼠标键盘焦点。每个用例单独起一个进程运行,
//   这样崩溃或超限只影响那一个用例,退出码能说明原因。
//   编译: cmake --build build --target perf_bench --config Release
// ================================================================

class PerfApp : public wxApp {
public:
    bool OnInit() override { return true; }
};
wxIMPLEMENT_APP_NO_MAIN(PerfApp);

using Clock = std::chrono::steady_clock;
static double Elapsed(Clock::time_point a) { return std::chrono::duration<double, std::milli>(Clock::now() - a).count(); }

static std::string U(const wxString& s) {                   // wxString -> UTF-8
    const wxScopedCharBuffer b = s.utf8_str();
    return std::string(b.data(), b.length());
}
static std::string Z(const wchar_t* s) { return U(wxString(s)); }   // 中文一律走宽字符字面量(窄字符串按系统编码输出)

struct Stat {
    std::vector<double> v;
    double first = -1, maxAll = 0;
    size_t cap = (size_t)-1;                // 最多留下多少个样本;长跑时不能每步都留,否则统计容器自己就会吃掉几十 MiB
    void Reserve(size_t n) { cap = n; v.reserve(n); }       // 预先分配好,不干扰内存统计
    void Add(double x) {
        if (first < 0) first = x;
        if (x > maxAll) maxAll = x;
        if (v.size() < cap) v.push_back(x);
    }
    void Drop(int n) { if ((int)v.size() > n) v.erase(v.begin(), v.begin() + n); }
    double Median() const {
        if (v.empty()) return 0;
        std::vector<double> s = v; const size_t n = s.size();
        std::nth_element(s.begin(), s.begin() + n / 2, s.end());
        return s[n / 2];
    }
    double P99() const {
        if (v.empty()) return 0;
        std::vector<double> s = v; std::sort(s.begin(), s.end());
        return s[std::min(s.size() - 1, (size_t)(s.size() * 0.99))];
    }
    double Max() const { return maxAll; }
};

static const int CANVAS_W = 760, CANVAS_H = 690;   // 主窗口 1200x800 扣除左右两栏后的画布客户区
static const int WARM = 3;
static bool g_dump = false;                          // 调试版:是否输出检查点之后仍存活的内存块
static wxString g_dir, g_saveTmp;

static std::string F3(double x) { std::ostringstream o; o << std::fixed << std::setprecision(3) << x; return o.str(); }
static std::string I(long long x) { std::ostringstream o; o << x; return o.str(); }

// ---------- 生成测试工程:开关 -> N 个非门级联 -> 指示灯,JSON 结构与 CircuitToJson 的输出一致 ----------
struct CascadeSpec { int gates = 0; int bends = 0; bool reverse = false; };

static std::string BuildCascade(const CascadeSpec& spec) {
    std::string out = "{\n  \"components\": [\n";
    const int total = spec.gates + 2;
    char buf[96];
    for (int i = 1; i <= total; ++i) {
        const bool last = i == total;
        const char* type = i == 1 ? "SW" : (last ? "LED" : "NOT");
        int x = 200, y = 100;
        if (i == 1) x = 40;
        else if (!last) { const int k = i - 2; x = 100 + (k % 20) * 60; y = 100 + (k / 20) * 60; }
        out += std::string("    {\"id\":") + I(i) + ",\"type\":\"" + type + "\",\"x\":" + I(x) + ",\"y\":" + I(y)
            + ",\"state\":0,\"name\":\"\",\"truth\":0}" + (last ? "" : ",") + "\n";
    }
    out += "  ],\n  \"wires\": [\n";
    std::vector<std::array<int, 4>> w;
    w.push_back({1, 0, 2, 0});
    for (int i = 2; i <= total - 2; ++i) w.push_back({i, 1, i + 1, 0});
    w.push_back({total - 1, 1, total, 0});
    if (spec.reverse) std::reverse(w.begin(), w.end());
    for (size_t k = 0; k < w.size(); ++k) {
        std::snprintf(buf, sizeof buf, "    [%d,%d,%d,%d]%s\n", w[k][0], w[k][1], w[k][2], w[k][3], k + 1 == w.size() ? "" : ",");
        out += buf;
    }
    out += "  ],\n  \"wireRoutes\": [\n";
    for (size_t k = 0; k < w.size() && spec.bends > 0; ++k) {
        int x0 = 40, y0 = 100;                             // 这根连线起点所在元件的位置
        if (w[k][0] != 1) { const int g = w[k][0] - 2; x0 = 100 + (g % 20) * 60; y0 = 100 + (g / 20) * 60; }
        std::snprintf(buf, sizeof buf, "%s    {\"wire\":%d,\"points\":[", k ? ",\n" : "", (int)k);
        out += buf;
        for (int j = 1; j <= spec.bends; ++j) {
            // 拐点贴在这根连线的起点引脚附近来回折返,单段长 10~20 像素(像手工布出的密集直角线);
            // 不能把拐点撒到很远的地方:GDI 画超长粗线段的代价与段长成正比,那样测出来不是软件的问题
            const int x = x0 + (j % 2 ? 30 : 40);
            const int y = y0 + 10 + (j % 24) * 10;
            std::snprintf(buf, sizeof buf, "%s[%d,%d]", j > 1 ? "," : "", x, y);
            out += buf;
        }
        out += "]}";
    }
    out += "\n  ],\n  \"customGates\": [\n  ],\n  \"moduleLibrary\": [\n  ]\n}\n";
    return out;
}

struct Project { std::string name; wxString path; long long bytes = 0; int comps = 0, wires = 0; bool ok = false; };

static Project WriteProject(const char* name, const std::string& text) {
    Project p; p.name = name; p.bytes = (long long)text.size();
    p.path = g_dir + wxFileName::GetPathSeparator() + name;
    wxFile f(p.path, wxFile::write);
    f.Write(text.data(), text.size());
    return p;
}
static Project MakeCascade(const char* name, const CascadeSpec& spec) { return WriteProject(name, BuildCascade(spec)); }
// 让文件大小逼近 target 字节:先量出不含拐点时的大小,再按每个拐点约 11 字节估算拐点数
static Project MakeDense(const char* name, int gates, long long target) {
    CascadeSpec spec; spec.gates = gates;
    const long long base = (long long)BuildCascade(spec).size();
    const long long perWire = (target - base) / (gates + 1) - 34;
    spec.bends = (int)std::max<long long>(0, std::min<long long>(9990, perWire / 11));
    return WriteProject(name, BuildCascade(spec));
}

// ---------- 焦点自检:隐藏窗口不应改动前台窗口和键盘焦点;万一改动了就还回去 ----------
static HWND g_fgBefore = nullptr, g_focusBefore = nullptr;
static bool g_focusChanged = false, g_focusRestored = false;
static HWND ForegroundFocus() {
    GUITHREADINFO g; g.cbSize = sizeof g;
    return (GetGUIThreadInfo(0, &g) && g.hwndFocus) ? g.hwndFocus : nullptr;
}
static void FocusCheck(bool before) {
    HWND focus = ForegroundFocus();
    if (before) { g_fgBefore = GetForegroundWindow(); g_focusBefore = focus; g_focusChanged = g_focusRestored = false; return; }
    if (focus == g_focusBefore && GetForegroundWindow() == g_fgBefore) return;
    g_focusChanged = true;
    const DWORD tid = GetWindowThreadProcessId(g_fgBefore, nullptr);
    if (g_focusBefore && tid && tid != GetCurrentThreadId()) {
        AttachThreadInput(GetCurrentThreadId(), tid, TRUE);
        SetForegroundWindow(g_fgBefore); SetFocus(g_focusBefore);
        AttachThreadInput(GetCurrentThreadId(), tid, FALSE);
    }
    g_focusRestored = ForegroundFocus() == g_focusBefore && GetForegroundWindow() == g_fgBefore;
}
static std::string FocusVerdict() {
    if (!g_focusChanged) return Z(L"隐藏窗口没有改动前台窗口和键盘焦点");
    return Z(L"注意: 前台焦点曾经改变, ") + (g_focusRestored ? Z(L"已核实还原") : Z(L"还原未成功"));
}

// 只读诊断:报告当前前台窗口和键盘焦点的状态,不创建任何窗口
static void CaseFocusProbe(std::string& log) {
    GUITHREADINFO g; g.cbSize = sizeof g;
    const BOOL ok = GetGUIThreadInfo(0, &g);
    const HWND fg = GetForegroundWindow();
    wchar_t path[MAX_PATH] = L""; DWORD pid = 0;
    if (fg) {
        GetWindowThreadProcessId(fg, &pid);
        const HANDLE h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid);
        if (h) { DWORD n = MAX_PATH; QueryFullProcessImageNameW(h, 0, path, &n); CloseHandle(h); }
    }
    log += "  " + Z(L"前台窗口所属程序: ") + U(wxString(path)) + "\n";
    log += "  " + Z(L"前台线程的键盘焦点: ") + (ok && g.hwndFocus ? Z(L"有") : Z(L"无"))
        + Z(L"; 活动窗口: ") + (ok && g.hwndActive ? Z(L"有") : Z(L"无")) + "\n";
}

// ---------- 打开工程的各段计时 ----------
static double PaintScene(DrawingCanvas* canvas) {
    // 与 OnPaint 的首帧相同:新建缓存位图,把网格、连线、元件画进去(不含最后拷贝到窗口的一步)
    const wxSize size = canvas->GetClientSize();
    const double scale = canvas->GetContentScaleFactor();
    const auto t0 = Clock::now();
    wxBitmap scene; scene.CreateWithDIPSize(size, scale);
    {
        wxMemoryDC dc(scene);
        dc.SetFont(canvas->GetFont());
        dc.SetUserScale(canvas->viewZoom, canvas->viewZoom);
        dc.SetDeviceOrigin(canvas->viewPan.x, canvas->viewPan.y);
        canvas->DrawScene(dc);
        dc.SelectObject(wxNullBitmap);
    }
    return Elapsed(t0);
}

static void Measure(Project& p, int runs, bool doSim, std::string& log) {
    wxVector<Component> comps; wxVector<Wire> wires; int nextId = 1;
    auto t0 = Clock::now();
    p.ok = LoadCircuit(p.path, comps, wires, nextId);
    const double firstParse = Elapsed(t0);
    p.comps = (int)comps.size(); p.wires = (int)wires.size();
    log += "  " + Z(L"规模: ") + I(p.comps) + Z(L" 个元件, ") + I(p.wires) + Z(L" 根连线, 文件 ") + F3(p.bytes / 1024.0) + " KiB\n";
    if (!p.ok) { log += "  " + Z(L"结果: 拒绝加载, 判定耗时 ") + F3(firstParse) + " ms\n"; return; }
    Stat parse, open, paint, notify, sim, save;
    parse.Add(firstParse);
    bool correct = true;
    const bool invert = ((int)comps.size() - 2) % 2 != 0;          // 奇数个非门时灯值与开关相反
    const int ledId = comps[comps.size() - 1].id;
    FocusCheck(true);
    for (int r = 0; r < runs + WARM; ++r) {
        t0 = Clock::now(); LoadCircuit(p.path, comps, wires, nextId); parse.Add(Elapsed(t0));
        wxFrame* frame = new wxFrame(nullptr, wxID_ANY, "MyEDA perf bench");   // 从不显示
        DrawingCanvas* canvas = new DrawingCanvas(frame);
        if (r == 0) { FocusCheck(false); log += "  " + FocusVerdict() + "\n"; }
        canvas->SetSize(CANVAS_W, CANVAS_H);
        t0 = Clock::now(); const bool opened = canvas->LoadFile(p.path); open.Add(Elapsed(t0));
        if (!opened) correct = false;
        paint.Add(PaintScene(canvas));
        t0 = Clock::now(); canvas->NotifyChanged(); notify.Add(Elapsed(t0));
        delete frame;
        if (doSim && r < 200) {
            comps[0].state = (r % 2) != 0;
            t0 = Clock::now();
            const auto result = SimulateCircuit(comps, wires);
            sim.Add(Elapsed(t0));
            const int led = ReadInputSignal(ledId, 0, wires, result.pins);
            if (led != ((comps[0].state ? 1 : 0) ^ (invert ? 1 : 0))) correct = false;
        }
        if (r < 3) {
            t0 = Clock::now(); const bool saved = SaveCircuit(g_saveTmp, comps, wires);
            save.Add(Elapsed(t0));
            if (!saved) correct = false;
        }
    }
    parse.Drop(WARM); open.Drop(WARM); paint.Drop(WARM); notify.Drop(WARM); sim.Drop(20); save.Drop(1);
    wxRemoveFile(g_saveTmp);
    log += "  " + Z(L"读取+解析+校验: 首次 ") + F3(parse.first) + Z(L" ms, 中位 ") + F3(parse.Median()) + Z(L" ms, 最大 ") + F3(parse.Max()) + " ms\n";
    log += "  " + Z(L"打开(LoadFile, 含两次整文档序列化): 首次 ") + F3(open.first) + Z(L" ms, 中位 ") + F3(open.Median()) + Z(L" ms, 最大 ") + F3(open.Max()) + " ms\n";
    log += "  " + Z(L"首屏场景绘制(760x690): 首次 ") + F3(paint.first) + Z(L" ms, 中位 ") + F3(paint.Median()) + Z(L" ms, 最大 ") + F3(paint.Max()) + " ms\n";
    log += "  " + Z(L"打开+首屏 中位 / 最大: ") + F3(open.Median() + paint.Median()) + Z(L" / ") + F3(open.Max() + paint.Max()) + " ms\n";
    log += "  " + Z(L"界面刷新(NotifyChanged, 整文档序列化+比较): 中位 ") + F3(notify.Median()) + Z(L" ms, 最大 ") + F3(notify.Max()) + " ms\n";
    if (doSim) log += "  " + Z(L"单次组合求值: 中位 ") + F3(sim.Median()) + Z(L" ms, 最大 ") + F3(sim.Max()) + " ms\n";
    log += "  " + Z(L"保存(SaveCircuit, 含回读校验): 中位 ") + F3(save.Median()) + Z(L" ms, 最大 ") + F3(save.Max()) + " ms\n";
    log += "  " + Z(L"结果正确性(灯值/保存回读): ") + (correct ? Z(L"正确") : Z(L"错误")) + "\n";
    log += "  " + Z(L"重复次数 ") + I(runs) + Z(L" (另预热 ") + I(WARM) + Z(L" 次)\n");
}

static void CasePT03(const wxString& examples, std::string& log) {
    struct Circuit { const wchar_t* name; const char* rel; int inputs; };
    const Circuit cs[] = {
        {L"门级半加器", "half_adder/half_adder.eda", 2},
        {L"两个半加器实例的全加器", "subcircuits/full_adder.eda", 3},
        {L"二层嵌套的全加器", "subcircuits/nested_full_adder.eda", 3},
    };
    for (const auto& c : cs) {
        wxVector<Component> comps; wxVector<Wire> wires; int nextId = 1;
        const wxString path = examples + wxFileName::GetPathSeparator() + wxString(c.rel);
        if (!LoadCircuit(path, comps, wires, nextId)) { log += "  " + Z(c.name) + Z(L": 加载失败\n"); continue; }
        std::vector<int> led;
        for (const auto& k : comps) if (k.type == SW_LED) led.push_back(k.id);
        auto setBits = [&](int bits) {
            for (auto& k : comps) if (k.type == SW_INPUT) { k.state = (bits & 1) != 0; bits >>= 1; }
        };
        auto values = [&](const SimulationResult& r) {
            std::vector<int> v;
            for (int id : led) for (const auto& k : comps) if (k.id == id) v.push_back(LedValue(k, wires, r));
            return v;
        };
        setBits(1); const auto one = values(SimulateCircuit(comps, wires));       // 只有一位输入为 1:亮的是和
        setBits(3); const auto both = values(SimulateCircuit(comps, wires));      // 最低两位为 1:亮的是进位
        int sumIdx = -1, carryIdx = -1;
        for (size_t i = 0; i < led.size(); ++i) { if (one[i]) sumIdx = (int)i; if (both[i] && !one[i]) carryIdx = (int)i; }
        bool ok = sumIdx >= 0 && carryIdx >= 0;
        Stat t;
        for (int bits = 0; bits < (1 << c.inputs); ++bits) {
            setBits(bits);
            std::vector<int> first;
            for (int rep = 0; rep < 2000; ++rep) {
                const auto a = Clock::now();
                const auto result = SimulateCircuit(comps, wires);
                t.Add(Elapsed(a));
                const auto v = values(result);
                if (rep == 0) {
                    first = v;
                    const int b1 = (bits >> (c.inputs - 1)) & 1, b2 = (bits >> (c.inputs - 2)) & 1, b3 = c.inputs == 3 ? (bits & 1) : 0;
                    if (v[sumIdx] != (b1 ^ b2 ^ b3) || v[carryIdx] != ((b1 & b2) | (b2 & b3) | (b1 & b3))) ok = false;
                } else if (v != first) ok = false;
            }
        }
        log += "  " + Z(c.name) + Z(L": 顶层 ") + I(comps.size()) + Z(L" 个元件, 单次求值 中位 ") + F3(t.Median() * 1000.0)
            + Z(L" us, P99 ") + F3(t.P99() * 1000.0) + Z(L" us, 最大 ") + F3(t.Max() * 1000.0) + Z(L" us; 穷举 ")
            + I(1 << c.inputs) + Z(L" 组输入, 与真值表") + (ok ? Z(L"一致") : Z(L"不一致")) + "\n";
    }
}

static void Mem(double& workingSet, double& privateBytes) {
    workingSet = privateBytes = 0;
#ifdef _MSC_VER
    PROCESS_MEMORY_COUNTERS_EX pmc; pmc.cb = sizeof pmc;
    GetProcessMemoryInfo(GetCurrentProcess(), (PROCESS_MEMORY_COUNTERS*)&pmc, sizeof pmc);
    workingSet = pmc.WorkingSetSize / 1048576.0; privateBytes = pmc.PrivateUsage / 1048576.0;
#endif
}

// 遍历进程堆:区分"仍然存活的数据"(所有已分配未释放的块)和"堆已经向系统申请的内存"。
// 存活数据不涨而已提交内存上涨,说明是内存堆自身的开销或碎片,不是泄漏
static void HeapStats(long long& liveBytes, long long& liveBlocks, long long& committed) {
    liveBytes = liveBlocks = committed = 0;
    const HANDLE h = GetProcessHeap();
    if (!HeapLock(h)) return;
    PROCESS_HEAP_ENTRY e; ZeroMemory(&e, sizeof e);
    while (HeapWalk(h, &e)) {
        if (e.wFlags & PROCESS_HEAP_REGION) committed += (long long)e.Region.dwCommittedSize;
        else if (e.wFlags & PROCESS_HEAP_ENTRY_BUSY) { ++liveBlocks; liveBytes += (long long)e.cbData; }
    }
    HeapUnlock(h);
}

static void Counts(long& handles, long& gdi, long& user) {    DWORD h = 0; GetProcessHandleCount(GetCurrentProcess(), &h); handles = (long)h;
    gdi = (long)GetGuiResources(GetCurrentProcess(), GR_GDIOBJECTS);
    user = (long)GetGuiResources(GetCurrentProcess(), GR_USEROBJECTS);
}

// paintEach:真实程序每步都会重画一次画布,置为 true 时每步后同步绘制一次场景(用来查绘制路径的资源泄漏)
static void CasePT04(int T, bool paintEach, std::string& log) {
    // 时钟源 -> D 触发器,开关 -> D 端,Q -> 指示灯
    std::string text = "{\n  \"components\": [\n";
    const char* rows[] = {
        "    {\"id\":1,\"type\":\"SW\",\"x\":200,\"y\":250,\"state\":0,\"name\":\"\",\"truth\":0},",
        "    {\"id\":2,\"type\":\"CLK\",\"x\":200,\"y\":350,\"state\":0,\"name\":\"\",\"truth\":0},",
        "    {\"id\":3,\"type\":\"DFF\",\"x\":300,\"y\":300,\"state\":0,\"name\":\"\",\"truth\":0},",
        "    {\"id\":4,\"type\":\"LED\",\"x\":500,\"y\":250,\"state\":0,\"name\":\"\",\"truth\":0}",
    };
    for (const char* r : rows) { text += r; text += "\n"; }
    text += "  ],\n  \"wires\": [\n    [1,0,3,0],\n    [2,0,3,1],\n    [3,2,4,0]\n  ],\n  \"wireRoutes\": [\n  ],\n  \"customGates\": [\n  ],\n  \"moduleLibrary\": [\n  ]\n}\n";
    const Project p = WriteProject("seq.eda", text);
    FocusCheck(true);
    wxFrame* frame = new wxFrame(nullptr, wxID_ANY, "MyEDA perf bench");   // 从不显示
    DrawingCanvas* canvas = new DrawingCanvas(frame);
    FocusCheck(false); log += "  " + FocusVerdict() + "\n";
    canvas->SetSize(CANVAS_W, CANVAS_H);
    if (!canvas->LoadFile(p.path)) { log += "  " + Z(L"加载失败\n"); return; }
    canvas->StartSim();
    // T 步:界面每 500 ms 步进一次。耗时样本最多留 20 万个(中位数和 P99 按这些样本算,最大值按全部步算)
    Stat tick; tick.Reserve(200000); int rises = 0, errors = 0, expectedQ = 0, toggles = 0;
    double ws = 0, pb0 = 0, pb = 0; Mem(ws, pb0);
    long h0 = 0, g0 = 0, u0 = 0; Counts(h0, g0, u0);
    std::string samples, handles, heap;
    samples.reserve(400); handles.reserve(400); heap.reserve(700);     // 预留够用,避免采样字符串自己在循环里反复分配
    long long lb = 0, ln = 0, lc = 0; HeapStats(lb, ln, lc);
    const std::string heapStart = F3(lb / 1048576.0) + "/" + I(ln) + "/" + F3(lc / 1048576.0);
#ifdef _DEBUG
    _CrtMemState s1; bool haveS1 = false;
#endif
    for (int t = 1; t <= T; ++t) {
        // 与 OnLeftDown 一致:仿真中点开关 = 翻转状态 + 前进一步
        const bool click = t % 5 == 0;
        if (click) { canvas->components[0].state = !canvas->components[0].state; ++toggles; }
        const int d = canvas->components[0].state ? 1 : 0;
        const int before = canvas->GetPinValue(3, 1);
        const auto a = Clock::now(); canvas->SimTick(); if (paintEach) PaintScene(canvas); tick.Add(Elapsed(a));
#ifdef _DEBUG
        if (t == T / 10) { _CrtMemCheckpoint(&s1); haveS1 = true; }   // 第一个采样点做检查点,到结束再比较
#endif
        if (canvas->GetPinValue(3, 1) && !before) { ++rises; expectedQ = d; }
        if (canvas->GetOutputValue(3) != expectedQ) ++errors;
        if (t % (T / 10) == 0) {
            Mem(ws, pb); samples += " " + F3(pb);
            long h = 0, g = 0, u = 0; Counts(h, g, u);
            handles += " " + I(h) + "/" + I(g) + "/" + I(u);
            HeapStats(lb, ln, lc);
            heap += " " + F3(lb / 1048576.0) + "/" + I(ln) + "/" + F3(lc / 1048576.0);
        }
    }
    const size_t history = canvas->waveHistory.size();
    const bool undoEmpty = !canvas->CanUndo();
    delete frame;
#ifdef _DEBUG
    if (haveS1) {
        // 检查点之后分配、到现在仍没释放的块 = 这段时间净增加的存活内存。真泄漏时块数会随步数线性增加
        _CrtMemState s2, d;
        _CrtMemCheckpoint(&s2);
        _CrtMemDifference(&d, &s1, &s2);
        long long blocks = 0, bytes = 0;                 // 差值是有符号的(负数表示存活内存减少),不能按无符号数累加
        for (int i = 0; i < 5; ++i) { blocks += (long)d.lCounts[i]; bytes += (long)d.lSizes[i]; }
        log += "  " + Z(L"调试堆: 从第 ") + I(T / 10) + Z(L" 步到结束, 仍然存活的内存块净增 ") + I(blocks) + Z(L" 块, 共 ")
            + I(bytes) + Z(L" 字节 (平均每步 ") + F3(T > T / 10 ? (double)blocks / (T - T / 10) : 0.0) + Z(L" 块)") + "\n";
        if (g_dump) {        // 把这些块的分配位置写到标准错误输出,由外部脚本汇总
            _CrtSetReportMode(_CRT_WARN, _CRTDBG_MODE_FILE);
            _CrtSetReportFile(_CRT_WARN, _CRTDBG_FILE_STDERR);
            _CrtMemDumpAllObjectsSince(&s1);
        }
    }
#endif
    log += "  " + Z(L"连续步进 ") + I(T) + Z(L" 步(500 ms 节拍下约 ") + I((long long)T * 500 / 3600000) + Z(L" 小时), 其中点开关 ")
        + I(toggles) + Z(L" 次, 上升沿 ") + I(rises) + Z(L" 次, Q 与预期不符 ") + I(errors) + Z(L" 次") + (paintEach ? Z(L"; 每步重绘一次场景") : "") + "\n";
    log += "  " + Z(L"单步耗时(") + (paintEach ? Z(L"步进+采样+刷新+重绘") : Z(L"步进+采样+刷新")) + Z(L"): 中位 ") + F3(tick.Median() * 1000.0) + Z(L" us, P99 ")
        + F3(tick.P99() * 1000.0) + Z(L" us, 最大 ") + F3(tick.Max() * 1000.0) + Z(L" us (中位数、P99 取前 ") + I((long long)tick.v.size()) + Z(L" 步)") + "\n";
    log += "  " + Z(L"撤销栈: ") + (undoEmpty ? Z(L"始终为空(零增长)") : Z(L"有增长")) + Z(L"; 波形历史当前 ") + I(history) + Z(L" 步\n");
    log += "  " + Z(L"进程私有内存(MiB): 起始 ") + F3(pb0) + Z(L", 之后每 ") + I(T / 10) + Z(L" 步:") + samples + "\n";
    log += "  " + Z(L"句柄数/GDI 对象/USER 对象: 起始 ") + I(h0) + "/" + I(g0) + "/" + I(u0) + Z(L", 之后每 ") + I(T / 10) + Z(L" 步:") + handles + "\n";
    log += "  " + Z(L"进程堆 存活数据(MiB)/存活块数/已提交(MiB): 起始 ") + heapStart + Z(L", 之后每 ") + I(T / 10) + Z(L" 步:") + heap + "\n";
}

static void CaseDepth(int gates, std::string& log) {
    const Project p = MakeCascade("depth.eda", CascadeSpec{gates, 0, false});
    wxVector<Component> comps; wxVector<Wire> wires; int nextId = 1;
    if (!LoadCircuit(p.path, comps, wires, nextId)) { log += "  " + Z(L"加载失败\n"); return; }
    const auto a = Clock::now();
    const auto result = SimulateCircuit(comps, wires);
    const double ms = Elapsed(a);
    const int led = ReadInputSignal(comps[comps.size() - 1].id, 0, wires, result.pins);
    log += "  " + Z(L"组合链深度 ") + I(gates) + Z(L": 单次求值 ") + F3(ms) + Z(L" ms, 灯值 ") + I(led) + "\n";
}

// 处理器型号和物理内存:wx 3.2.2 没有现成函数,直接读系统信息
static std::string CpuName() {
    std::wstring name = L"unknown CPU";
    wchar_t buf[256]; DWORD size = sizeof buf;
    if (RegGetValueW(HKEY_LOCAL_MACHINE, L"HARDWARE\\DESCRIPTION\\System\\CentralProcessor\\0", L"ProcessorNameString",
                     RRF_RT_REG_SZ, nullptr, buf, &size) == ERROR_SUCCESS) name = buf;
    while (!name.empty() && iswspace(name.front())) name.erase(name.begin());
    while (!name.empty() && iswspace(name.back())) name.pop_back();
    return U(wxString(name));
}
static double TotalMemoryGiB() {
    MEMORYSTATUSEX m; m.dwLength = sizeof m;
    return GlobalMemoryStatusEx(&m) ? m.ullTotalPhys / 1073741824.0 : 0.0;
}

static std::string EnvBlock() {
    std::string s = "# MyEDA " + Z(L"性能基准日志") + "\n\n";
    s += "- " + Z(L"运行时间: ") + U(wxDateTime::Now().FormatISOCombined(' ')) + "\n";
    s += "- " + Z(L"编译配置: ") +
#ifdef _DEBUG
        "Debug"
#else
        "Release"
#endif
        + "; MSVC " + I(_MSC_FULL_VER / 10000000) + "." + I(_MSC_FULL_VER / 100000 % 100) + "; " + wxVERSION_STRING + "\n";
    s += "- " + Z(L"系统: ") + U(wxGetOsDescription()) + ", " + U(wxGetCpuArchitectureName()) + "\n";
    s += "- " + Z(L"处理器: ") + CpuName() + ", " + I(wxThread::GetCPUCount()) + Z(L" 个逻辑处理器") + "\n";
    s += "- " + Z(L"物理内存: ") + F3(TotalMemoryGiB()) + " GiB\n";
    s += "- " + Z(L"画布客户区 760x690 像素(主窗口 1200x800 扣除左右两栏), 窗口不显示; 首次 = 进程内第一次, 其余为预热 3 次之后的统计") + "\n";
    return s;
}

int main(int argc, char** argv) {
    if (!wxEntryStart(argc, argv) || !wxTheApp->CallOnInit()) return 2;
    std::string log;
    int code = 0;
    if (wxTheApp->argc < 4) {
        std::cout << "usage: perf_bench.exe <out dir> <examples dir> <case>" << std::endl;
        code = 2;
    } else {
        g_dir = wxTheApp->argv[1];
        const wxString examples = wxTheApp->argv[2];
        const wxString name = wxTheApp->argv[3];
        g_saveTmp = g_dir + wxFileName::GetPathSeparator() + "_save_tmp.eda";
        log += "\n## " + U(name) + "\n";
        Project p;
        if (name == "pt01_100") { p = MakeCascade("cascade_100.eda", {100, 0, false}); Measure(p, 25, true, log); }
        else if (name == "pt01_500") { p = MakeCascade("cascade_500.eda", {500, 0, false}); Measure(p, 25, true, log); }
        else if (name == "pt01_1000") { p = MakeCascade("cascade_1000.eda", {1000, 0, false}); Measure(p, 25, true, log); }
        else if (name == "pt01_10000") { p = MakeCascade("cascade_10000.eda", {9998, 0, false}); Measure(p, 7, false, log); }   // 加上开关和指示灯正好 10000 个元件
        else if (name == "reverse_1000") { p = MakeCascade("cascade_1000_rev.eda", {1000, 0, true}); Measure(p, 3, false, log); }
        else if (name == "dense_1m") { p = MakeDense("dense_1m.eda", 1000, 1247806LL); Measure(p, 7, false, log); }
        else if (name == "dense_6m") { p = MakeDense("dense_6m.eda", 1000, 6291456LL); Measure(p, 5, false, log); }
        else if (name == "dense_10m") { p = MakeDense("dense_10m.eda", 1000, 10737418LL); Measure(p, 3, false, log); }
        else if (name == "pt03") CasePT03(examples, log);
        else if (name == "pt04") CasePT04(100000, false, log);
        else if (name == "pt04paint") CasePT04(20000, true, log);
        else if (name.StartsWith("pt04_")) {
            long n = 0;
            if (name.Mid(5).ToCLong(&n) && n >= 10 && n <= 10000000) CasePT04((int)n, false, log);
            else { log += "  bad tick count\n"; code = 2; }
        }
        else if (name.StartsWith("pt04leak_")) {          // 只在调试版有意义:输出检查点之后仍存活的内存块
            long n = 0;
            g_dump = true;
            if (name.Mid(9).ToCLong(&n) && n >= 10 && n <= 10000000) CasePT04((int)n, false, log);
            else { log += "  bad tick count\n"; code = 2; }
        }
        else if (name == "focusprobe") CaseFocusProbe(log);
        else if (name.StartsWith("depth_")) {
            long n = 0;
            if (name.Mid(6).ToCLong(&n) && n >= 1 && n <= 9998) CaseDepth((int)n, log);   // 非门加开关、指示灯不超过 10000 个元件
            else { log += "  bad depth\n"; code = 2; }
        } else { log += "  unknown case\n"; code = 2; }
        const wxString logPath = g_dir + wxFileName::GetPathSeparator() + "perf_bench.log";
        wxFile f(logPath, wxFile::write_append);
        const std::string head = EnvBlock(), body = log;         // 按字节写入:日志是 UTF-8,不能经 wxString 转换
        if (f.Length() == 0) f.Write(head.data(), head.size());
        f.Write(body.data(), body.size());
        f.Close();
    }
    std::cout << log << std::flush;
    return code;
}
