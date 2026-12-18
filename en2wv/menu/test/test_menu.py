#!/usr/bin/env python3
"""Host test of the EntryNav2 iDrive menu plugin (en2wv/menu/mhm.cpp) against a stand-in of BMW's PluginApp:
create() puts our onInit into vtable slot 22; onInit registers a handler for every row and ticks each row from its switch file;
a press flips a checkbox (file present / absent, "_off" rows inverted) and the tick follows; a radio press writes its word (the first
row of a group: no file) and only that row of the group is ticked; the start guard: three starts that never reached 60 s leave the
rows unregistered. Also checks the generated XML: every action and model the plugin knows is in it once, every component's ids exist.

    python3 en2wv/menu/test/test_menu.py
"""
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
MENU = os.path.dirname(HERE)

FAKE = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
namespace bmw {
class IDispatcher {};
class Bundle {};
class Parcel {};
template <typename T> class BasicString { public: BasicString(const T *s); ~BasicString(); T *m_data; };
template <> BasicString<char>::BasicString(const char *s) : m_data((char *)s) {}
template <> BasicString<char>::~BasicString() {}
enum RHMIInterfaceVersion { RHMI_INTERFACE_VERSION_1 = 1 };
template <typename R, typename A1, typename A2, typename A3, typename A4> struct Delegate { void *object; R (*stub)(void *, A1); };
typedef Delegate<bool, const Parcel &, void, void, void> ActionDelegate;
class PluginApp {
public:
  PluginApp(IDispatcher &, BasicString<char>, unsigned, unsigned, RHMIInterfaceVersion, const Bundle &, const Bundle &);
  void addHandler(unsigned, const ActionDelegate &);
  void updateModel(unsigned, bool);
  bool onInit();
  unsigned char m_storage[0x200];
};
}
static void fakeDtor(void *) {}
static bool fakeOnInit(void *) { printf("BASE-VIRTUAL-ONINIT\n"); return false; }
static void *g_fakeVt[2 + 41];
static bmw::ActionDelegate g_h[4000];
static int g_model[4000];
static int g_baseInit;
bmw::PluginApp::PluginApp(IDispatcher &, BasicString<char>, unsigned, unsigned, RHMIInterfaceVersion, const Bundle &, const Bundle &) {
  for (int i = 0; i < 43; i++) g_fakeVt[i] = 0;
  g_fakeVt[2] = (void *)fakeDtor;
  g_fakeVt[2 + 22] = (void *)fakeOnInit;
  *(void ***)this = g_fakeVt + 2;
}
void bmw::PluginApp::addHandler(unsigned a, const ActionDelegate &d) { g_h[a] = d; }
void bmw::PluginApp::updateModel(unsigned m, bool v) { g_model[m] = v ? 1 : 2; }
bool bmw::PluginApp::onInit() { g_baseInit++; return true; }
'''

MAIN = r'''
extern "C" void *MiniHudMenu_create(bmw::IDispatcher &, const char *, const bmw::Bundle &, const bmw::Bundle &);
extern "C" void MiniHudMenu_destroy(void *);
static bool press(unsigned a) { bmw::Parcel p; if (!g_h[a].stub) return false; return g_h[a].stub(g_h[a].object, p); }
int main(int argc, char **argv) {
  bmw::IDispatcher d; bmw::Bundle b;
  void *app = MiniHudMenu_create(d, "MiniHudMenu", b, b);
  void **vt = *(void ***)app;
  bool ok = ((bool (*)(void *))vt[22])(app);
  printf("init %d base %d\n", ok, g_baseInit);
  for (int i = 1; i < argc; i++) {
    if (argv[i][0] == 'p') printf("press %s %d\n", argv[i] + 1, press((unsigned)atoi(argv[i] + 1)));
  }
  for (int m = 0; m < 4000; m++) if (g_model[m]) printf("model %d %d\n", m, g_model[m] == 1);
  for (int a = 0; a < 4000; a++) if (g_h[a].stub) printf("handler %d\n", a);
  MiniHudMenu_destroy(app);
  return 0;
}
'''


def rows(gen):
    s = open(os.path.join(gen, 'rows.inc')).read()
    checks = [(f, int(a), int(m), p == 'true') for f, a, m, p in re.findall(r'\{ "(\w+)", (\d+)u, (\d+)u, (true|false) \}', s)]
    radios = [(f, None if w == '0' else w.strip('"'), int(a), int(m), int(g))
              for f, w, a, m, g in re.findall(r'\{ "(\w+)", (0|"\w+"), (\d+)u, (\d+)u, (\d+)u \}', s)]
    return checks, radios


def main():
    t = tempfile.mkdtemp(prefix='mhm-')
    gen, sw = os.path.join(t, 'gen'), os.path.join(t, 'sw')
    os.makedirs(sw)
    subprocess.run([sys.executable, os.path.join(MENU, 'make_menu.py'), gen], check=True, stdout=subprocess.DEVNULL)
    checks, radios = rows(gen)
    open(os.path.join(t, 'fake.cpp'), 'w').write(FAKE + MAIN)
    exe = os.path.join(t, 'mhm')
    subprocess.run(['c++', '-O1', '-fno-exceptions', '-fno-rtti', '-Wall', '-Werror', '-I' + gen, '-DMHM_DIR="%s"' % sw,
                    '-DMHM_LOG="%s/log"' % t, os.path.join(MENU, 'mhm.cpp'), os.path.join(t, 'fake.cpp'), '-o', exe, '-lpthread'],
                   check=True)
    fails = []

    def ok(c, what):
        print(('ok   ' if c else 'FAIL ') + what)
        if not c:
            fails.append(what)

    def run(*presses, keep=False):
        if not keep and os.path.exists(os.path.join(sw, 'menu_starts')):
            os.unlink(os.path.join(sw, 'menu_starts'))  # (every run is a start that never reaches 60 s)
        r = subprocess.run([exe] + ['p%d' % a for a in presses], capture_output=True, text=True, timeout=20)
        out = r.stdout
        models = {int(m): v == '1' for m, v in re.findall(r'model (\d+) (\d)', out)}
        hs = {int(a) for a in re.findall(r'handler (\d+)', out)}
        return out, models, hs

    def has(f):
        return os.path.exists(os.path.join(sw, f))

    out, models, hs = run()
    ok('init 1 base 1' in out and 'BASE-VIRTUAL' not in out, 'our onInit in slot 22, the base onInit called once')
    ok(hs == {a for _, a, _, _ in checks} | {a for _, _, a, _, _ in radios}, 'a handler for every row (%d)' % len(hs))
    eta = [c for c in checks if c[0] == 'hud_eta_off'][0]
    adas = [c for c in checks if c[0] == 'hud_adas'][0]
    ok(models[eta[2]] and not models[adas[2]], 'no files: "_off" rows ticked, hud_adas (present) not')
    first = {}
    for f, w, a, m, g in radios:
        first.setdefault(g, m)
    ok(all(models[m] == (m == first[g]) for f, w, a, m, g in radios), 'no files: the first row of each radio group ticked')
    out, models, _ = run(eta[1], adas[1])
    ok(has('hud_eta_off') and not models[eta[2]], 'press: hud_eta_off written, unticked')
    ok(has('hud_adas') and models[adas[2]], 'press: hud_adas written, ticked')
    out, models, _ = run(eta[1])
    ok(not has('hud_eta_off') and models[eta[2]], 'press again: hud_eta_off removed, ticked')
    f56 = [r for r in radios if r[1] == 'f56'][0]
    out, models, _ = run(f56[2])
    ok(open(os.path.join(sw, 'wideview_car')).read() == 'f56', 'radio: wideview_car = f56')
    grp = [r for r in radios if r[4] == f56[4]]
    ok(all(models[r[3]] == (r is f56) for r in grp), 'radio: only F56 ticked in its group')
    none = grp[0]
    out, models, _ = run(none[2])
    ok(not has('wideview_car') and models[none[3]], 'radio: the first row removes the file')
    mh = [r for r in radios if r[1] == 'mini_hud'][0]
    auto = [r for r in radios if r[1] == 'auto'][0]
    out, models, _ = run(auto[2])
    ok(open(os.path.join(sw, 'hud_car')).read() == 'auto' and models[auto[3]] and not models[mh[3]], 'car type: auto written and ticked')
    ok(not has('menu_starts.new'), 'files written whole (no .new left)')
    # the guard: starts that never reached 60 s (each run above counted one)
    open(os.path.join(sw, 'menu_starts'), 'w').write('2\n')
    out, models, hs = run(keep=True)
    ok(len(hs) == len(checks) + len(radios) and open(os.path.join(sw, 'menu_starts')).read() == '3\n', 'guard: a third short start still runs (counted 3)')
    out, models, hs = run(keep=True)
    ok(not hs and 'init 1 base 1' in out, 'guard: three short starts, no rows registered (the base app still up)')
    log = open(os.path.join(t, 'log')).read()
    ok('guard: 3 short starts' in log, 'guard in the log')
    os.unlink(os.path.join(sw, 'menu_starts'))
    out, models, hs = run()
    ok(len(hs) == len(checks) + len(radios), 'guard file removed: rows back')
    # the XML
    for place in ('connected', 'media'):
        root = ET.parse(os.path.join(gen, place, 'MiniHudMenu.xml')).getroot()
        app = root.find('pluginApp')
        ids = {e.get('id') for e in app.iter() if e.get('id')}
        ra = {int(e.get('id')) for e in app.iter('raAction')}
        bools = {int(e.get('id')) for e in app.iter('raBoolModel')}
        ok(ra >= {a for _, a, _, _ in checks} | {a for _, _, a, _, _ in radios}, '%s: every row action in the XML' % place)
        ok(bools == {m for _, _, m, _ in checks} | {m for _, _, _, m, _ in radios}, '%s: every row model in the XML' % place)
        refs = set()
        for c in app.iter():
            for k in ('action', 'model', 'textModel', 'target', 'imageModel'):
                if c.get(k):
                    refs.add(c.get(k))
        ok(refs <= ids, '%s: every reference names an id (%s)' % (place, ', '.join(sorted(refs - ids)) or 'none missing'))
        allids = [e.get('id') for e in app.iter() if e.get('id') and e.tag not in ('hmiState',)]
        ok(len(allids) == len(set(allids)), '%s: ids unique' % place)
    z = __import__('zipfile').ZipFile(os.path.join(gen, 'MiniHudMenu_ALL_Texts.zip'))
    ko = z.read('ko-KR.txt').decode('utf-8')
    ok('Wide View 화면' in ko and ko.startswith('100000=한국어\n'), 'texts: Korean')
    print('FAILED %d' % len(fails) if fails else 'passed')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
