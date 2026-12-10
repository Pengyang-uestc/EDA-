#ifdef _DEBUG
#define _CRTDBG_MAP_ALLOC     // 调试版:记录分配位置(与 perf_bench.cpp 一致)
#include <crtdbg.h>
#endif
#include <wx/wx.h>
#include <wx/vector.h>
#include <functional>
#include <map>
#include <set>
#include "core/Component.h"
#include "file/CircuitFile.h"
#include "file/NetlistExport.h"
#include "file/GedaExport.h"
#include "file/KicadSchExport.h"
#include "sim/Simulation.h"
// 基准专用:把画布源码按"私有成员可访问"的修饰名编进本目标,与 perf_bench.cpp 保持一致。
// MSVC 会把访问权限编进成员函数的修饰名,所以两个编译单元必须用同一种方式;类的布局和代码不受影响。
#define private public
#include "editor/DrawingCanvas.h"
#undef private
// 画布的构造函数和鼠标处理会调用 SetFocus();基准的画布是隐藏窗口,这样调用会把键盘焦点从
// 用户正在使用的窗口抢走,所以在基准里把它替换成空操作(只作用于下面这个源文件)
static void FocusNoOp() {}
#define SetFocus() FocusNoOp()
#include "editor/DrawingCanvas.cpp"
#undef SetFocus
