// MiniHudMenu: the iDrive menu "CP HUD 고급설정" for EntryNav2 (EntryEVO, Linux): the same rows as NBT Evo's CarPlay HUD Wide View
// menu, each one a switch file in /var/local/data/minihud that the EntryNav2 Wide View renderer (mini_hud) reads within seconds.
// Our own code. What it relies on of BMW's RHMI app framework (libAppFramework.A.so / libCoreFramework.A.so) are names and facts
// read on the cars: bmw::PluginApp's constructor and its addHandler / updateModel / onInit, 0x200 bytes of object, the vtable's
// onInit in slot 22 (the same on NBT Evo and EntryEVO), the plugin's <name>_create / _destroy and pluginAppInfo.
//
// Rows (make_menu.py writes the XML, the texts and rows.inc from one table, so ids and files cannot drift apart):
//   checkbox: ticked = the file present (present) or absent (an "..._off" file); a press flips it and the tick follows
//   radio   : one file holding a word; the ticked one is the word in it (no file = the first row)
//
// Guard: the menu is an opt-in test (the app's "iDrive 메뉴 켜기"). create() counts its starts in menu_starts; 60 s after a start the
// count goes back to 0. Three starts in a row that never reached 60 s (the HMI going down with us in it) and the plugin stops adding
// its handlers (an empty app: the rows do nothing) until the file is removed (the app's "iDrive 메뉴 끄기" or a new install).
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include <new>

namespace bmw {
class IDispatcher;
class Bundle;
class Parcel;
template <typename T>
class BasicString {
public:
  BasicString(const T *s);  // _ZN3bmw11BasicStringIcEC1EPKc
  ~BasicString();           // _ZN3bmw11BasicStringIcED1Ev
  T *m_data;
};
enum RHMIInterfaceVersion { RHMI_INTERFACE_VERSION_1 = 1 };
template <typename R, typename A1, typename A2, typename A3, typename A4>
struct Delegate {
  void *object;
  R (*stub)(void *, A1);
};
typedef Delegate<bool, const Parcel &, void, void, void> ActionDelegate;
class PluginApp {
public:
  PluginApp(IDispatcher &disp, BasicString<char> name, unsigned major, unsigned minor, RHMIInterfaceVersion rhmi, const Bundle &params,
            const Bundle &config);
  void addHandler(unsigned actionId, const ActionDelegate &handler);  // _ZN3bmw9PluginApp10addHandlerEjRK...
  void updateModel(unsigned modelId, bool value);                     // _ZN3bmw9PluginApp11updateModelEjb
  bool onInit();                                                      // _ZN3bmw9PluginApp6onInitEv (the base)
  unsigned char m_storage[0x200];
};
}  // namespace bmw

namespace {

#ifndef MHM_DIR
#define MHM_DIR "/var/local/data/minihud"
#endif
#ifndef MHM_LOG
#define MHM_LOG "/tmp/minihud-menu.log"
#endif
const unsigned kObj = 0x200, kSlotOnInit = 22, kSlots = 41;
const unsigned kStableS = 60, kGuardMax = 3;

struct Check {
  const char *file;
  unsigned action, model;
  bool present;  // ticked = the file present; else ticked = the file absent
};
struct Radio {
  const char *file, *word;  // word 0: no file
  unsigned action, model;
  unsigned group;
};
#include "rows.inc"  // kChecks[], kRadios[] (make_menu.py)
const unsigned kCheckN = sizeof kChecks / sizeof kChecks[0], kRadioN = sizeof kRadios / sizeof kRadios[0];

bmw::PluginApp *g_app;
void *g_vtbl[2 + kSlots];
bool g_guarded;

void logLine(const char *s) {
  int fd = open(MHM_LOG, O_WRONLY | O_CREAT | O_APPEND, 0666);
  if (fd < 0)
    return;
  size_t n = strlen(s);
  if (write(fd, s, n) < 0 || write(fd, "\n", 1) < 0) {
  }
  close(fd);
}
void path(char *p, size_t cap, const char *file) { snprintf(p, cap, "%s/%s", MHM_DIR, file); }
bool exists(const char *file) {
  char p[160];
  path(p, sizeof p, file);
  return access(p, F_OK) == 0;
}
bool writeFile(const char *file, const char *text) {
  char p[160], t[176];
  path(p, sizeof p, file);
  snprintf(t, sizeof t, "%s.new", p);  // written whole, then renamed: the renderer never reads half a word
  int fd = open(t, O_WRONLY | O_CREAT | O_TRUNC, 0666);
  if (fd < 0)
    return false;
  size_t n = strlen(text);
  bool ok = write(fd, text, n) == (long)n;
  close(fd);
  return ok && rename(t, p) == 0;
}
bool removeFile(const char *file) {
  char p[160];
  path(p, sizeof p, file);
  return unlink(p) == 0 || access(p, F_OK) != 0;
}
// the word in a file ("" when none), lower case, up to the first space or line end
void readWord(const char *file, char *w, size_t cap) {
  char p[160];
  path(p, sizeof p, file);
  w[0] = 0;
  int fd = open(p, O_RDONLY);
  if (fd < 0)
    return;
  long n = read(fd, w, cap - 1);
  close(fd);
  if (n < 0)
    n = 0;
  w[n] = 0;
  for (long i = 0; i < n; i++) {
    if (w[i] >= 'A' && w[i] <= 'Z')
      w[i] = (char)(w[i] - 'A' + 'a');
    if (w[i] == '\n' || w[i] == '\r' || w[i] == ' ' || w[i] == '\t')
      w[i] = 0;
  }
}

bool checkOn(unsigned k) { return exists(kChecks[k].file) == kChecks[k].present; }
// the radio row of a group that is ticked: the one whose word is in the file, else the group's first (no file / a word not listed)
unsigned radioOn(unsigned group) {
  unsigned first = kRadioN;
  char w[32];
  bool read = false;
  for (unsigned k = 0; k < kRadioN; k++) {
    if (kRadios[k].group != group)
      continue;
    if (first == kRadioN)
      first = k;
    if (!read)
      readWord(kRadios[k].file, w, sizeof w), read = true;
    if (kRadios[k].word && !strcmp(w, kRadios[k].word))
      return k;
  }
  return first;
}
void showGroup(unsigned group) {
  unsigned on = radioOn(group);
  for (unsigned k = 0; k < kRadioN; k++)
    if (kRadios[k].group == group)
      g_app->updateModel(kRadios[k].model, k == on);
}

bool onCheck(unsigned k) {
  bool on = !checkOn(k);
  bool ok = on == kChecks[k].present ? writeFile(kChecks[k].file, "1\n") : removeFile(kChecks[k].file);
  char m[200];
  snprintf(m, sizeof m, "MiniHudMenu: %s %s%s", kChecks[k].file, on ? "on" : "off", ok ? "" : " (not written)");
  logLine(m);
  if (g_app)
    g_app->updateModel(kChecks[k].model, checkOn(k));
  return true;
}
bool onRadio(unsigned k) {
  const Radio &r = kRadios[k];
  bool ok = r.word ? writeFile(r.file, r.word) : removeFile(r.file);
  char m[200];
  snprintf(m, sizeof m, "MiniHudMenu: %s = %s%s", r.file, r.word ? r.word : "(none)", ok ? "" : " (not written)");
  logLine(m);
  if (g_app)
    showGroup(r.group);
  return true;
}
// one stub per row (the delegate's object carries the row)
bool checkStub(void *o, const bmw::Parcel &) { return onCheck((unsigned)(unsigned long)o); }
bool radioStub(void *o, const bmw::Parcel &) { return onRadio((unsigned)(unsigned long)o); }

bool appOnInit(bmw::PluginApp *self) {
  if (!g_guarded) {
    for (unsigned k = 0; k < kCheckN; k++) {
      bmw::ActionDelegate d;
      d.object = (void *)(unsigned long)k, d.stub = checkStub;
      self->addHandler(kChecks[k].action, d);
    }
    for (unsigned k = 0; k < kRadioN; k++) {
      bmw::ActionDelegate d;
      d.object = (void *)(unsigned long)k, d.stub = radioStub;
      self->addHandler(kRadios[k].action, d);
    }
  }
  bool ok = self->onInit();  // non-virtual: the base
  if (!g_guarded) {
    for (unsigned k = 0; k < kCheckN; k++)
      self->updateModel(kChecks[k].model, checkOn(k));
    for (unsigned k = 0; k < kRadioN; k++)
      if (k == 0 || kRadios[k].group != kRadios[k - 1].group)
        showGroup(kRadios[k].group);
  }
  char m[120];
  snprintf(m, sizeof m, "MiniHudMenu: onInit, %u rows%s", kCheckN + kRadioN, g_guarded ? " NOT registered (guard)" : "");
  logLine(m);
  return ok;
}

unsigned guardCount() {
  char w[16];
  readWord("menu_starts", w, sizeof w);
  return (unsigned)atoi(w);
}
void *stable(void *) {
  sleep(kStableS);
  writeFile("menu_starts", "0\n");
  logLine("MiniHudMenu: 60 s up: start count back to 0");
  return 0;
}

}  // namespace

extern "C" __attribute__((visibility("default"))) void *MiniHudMenu_create(bmw::IDispatcher &disp, const char *name,
                                                                          const bmw::Bundle &params, const bmw::Bundle &config) {
  void *obj = malloc(kObj);
  if (!obj)
    return 0;
  memset(obj, 0, kObj);
  new (obj) bmw::PluginApp(disp, bmw::BasicString<char>(name ? name : "MiniHudMenu"), 1, 0, bmw::RHMI_INTERFACE_VERSION_1, params,
                           config);
  unsigned starts = guardCount();
  g_guarded = starts >= kGuardMax;
  if (!g_guarded) {
    char n[16];
    snprintf(n, sizeof n, "%u\n", starts + 1);
    writeFile("menu_starts", n);
    pthread_t t;
    if (pthread_create(&t, 0, stable, 0) == 0)
      pthread_detach(t);
  }
  void **base = *reinterpret_cast<void ***>(obj);  // bmw::PluginApp's vtable (its entry point)
  memcpy(g_vtbl, base - 2, sizeof g_vtbl);           // [offset-to-top, typeinfo, slots]
  g_vtbl[2 + kSlotOnInit] = reinterpret_cast<void *>(&appOnInit);
  *reinterpret_cast<void ***>(obj) = g_vtbl + 2;
  g_app = reinterpret_cast<bmw::PluginApp *>(obj);
  char m[120];
  snprintf(m, sizeof m, "MiniHudMenu: create (start %u%s)", starts + 1, g_guarded ? ", guard: 3 short starts, rows off" : "");
  logLine(m);
  return obj;
}
extern "C" __attribute__((visibility("default"))) void MiniHudMenu_destroy(void *app) {
  if (!app)
    return;
  if (app == g_app)
    g_app = 0;
  void **vt = *reinterpret_cast<void ***>(app);  // slot 0: the complete destructor (no free)
  reinterpret_cast<void (*)(void *)>(vt[0])(app);
  free(app);
}

extern "C" {
struct PluginAppInfo {
  unsigned version;
  const char *name, *vendor;
  unsigned rhmi;
  void *create, *destroy;
};
__attribute__((used, visibility("default"))) PluginAppInfo pluginAppInfo = {
  1, "CP HUD Advanced (EntryNav2)", "MINI Custom App", 1, (void *)MiniHudMenu_create, (void *)MiniHudMenu_destroy
};
}  // extern "C"
