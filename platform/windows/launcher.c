// GUI launcher for an unpacked Shallette build. No PATH lookup or shell.
#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#define PROFILE L"\\Shallette"
#define FLAGS L" -no-remote"

static WCHAR base[MAX_PATH], exe[MAX_PATH], app[MAX_PATH], profile[MAX_PATH];
static WCHAR args[4 * MAX_PATH];
static STARTUPINFOW startup;
static PROCESS_INFORMATION child;

static void fail(const WCHAR *message) {
    MessageBoxW(NULL, message, L"Shallette", MB_ICONERROR | MB_OK);
    ExitProcess(1);
}

void entry(void) {
    DWORD n = GetModuleFileNameW(NULL, base, MAX_PATH);
    if (!n || n >= MAX_PATH - 45) fail(L"Extract Shallette to a shorter path.");
    while (n && base[n-1] != L'\\') n--;
    if (!n) fail(L"Cannot locate Shallette.");
    base[n] = 0;
    lstrcatW(lstrcpyW(exe, base), L"runtime\\zen.exe");
    lstrcatW(lstrcpyW(app, base), L"runtime\\browser\\application.ini");
    if (GetFileAttributesW(app) == INVALID_FILE_ATTRIBUTES ||
        GetFileAttributesW(exe) == INVALID_FILE_ATTRIBUTES)
        fail(L"Unpack the entire Shallette folder before starting the browser.");

    n = GetEnvironmentVariableW(L"APPDATA", profile, MAX_PATH);
    if (!n || n >= MAX_PATH - 45) fail(L"Cannot locate the AppData folder.");
    lstrcatW(profile, PROFILE);
    if (!CreateDirectoryW(profile, NULL) && GetLastError() != ERROR_ALREADY_EXISTS)
        fail(L"Cannot create the Shallette folder.");
    lstrcatW(profile, L"\\profile");
    if (!CreateDirectoryW(profile, NULL) && GetLastError() != ERROR_ALREADY_EXISTS)
        fail(L"Cannot create the Shallette profile.");

    lstrcpyW(args, L"\"");
    lstrcatW(args, exe);
    lstrcatW(args, L"\" -app \"");
    lstrcatW(args, app);
    lstrcatW(args, L"\" -profile \"");
    lstrcatW(args, profile);
    lstrcatW(args, L"\"" FLAGS);
    startup.cb = sizeof(startup);
    if (!CreateProcessW(exe, args, NULL, NULL, FALSE, 0, NULL, base, &startup, &child))
        fail(L"Gecko could not start. Check the Windows version and the extracted files.");
    CloseHandle(child.hThread);
    CloseHandle(child.hProcess);
    ExitProcess(0);
}
