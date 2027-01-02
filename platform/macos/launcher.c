/* Start the prebuilt Mac runtime with the adjacent application descriptor. */
#include <limits.h>
#include <mach-o/dyld.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    char original[PATH_MAX], path[PATH_MAX], exe[PATH_MAX], ini[PATH_MAX];
    uint32_t size = sizeof(original);
    if (_NSGetExecutablePath(original, &size) || !realpath(original, path))
        return 1;
    char *slash = strrchr(path, '/');
    if (!slash) return 1;
    *slash = 0;
    int n = snprintf(exe, sizeof(exe), "%s/zen", path);
    if (n < 0 || (size_t)n >= sizeof(exe)) return 1;
    n = snprintf(ini, sizeof(ini), "%s/../Resources/browser/application.ini", path);
    if (n < 0 || (size_t)n >= sizeof(ini)) return 1;
    char **args = calloc((size_t)argc + 3, sizeof(*args));
    if (!args) return 1;
    args[0] = exe;
    args[1] = "-app";
    args[2] = ini;
    for (int i = 1; i < argc; ++i) args[i + 2] = argv[i];
    execv(exe, args);
    perror("Shallette");
    free(args);
    return 1;
}
