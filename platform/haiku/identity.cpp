// Assign our own Tracker and Deskbar metadata to the private build only.
#include <AppFileInfo.h>
#include <File.h>
#include <IconUtils.h>
#include <Bitmap.h>
#include <cstdio>
#include <cstring>
#include <vector>

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    BFile icon(argv[2], B_READ_ONLY);
    off_t size;
    if (icon.GetSize(&size) != B_OK || size < 4 || size > 65536) return 3;
    std::vector<uint8> bytes(size);
    if (icon.Read(bytes.data(), size) != size || memcmp(bytes.data(), "ncif", 4)) return 4;
    BFile app(argv[1], B_READ_WRITE);
    BAppFileInfo info(&app);
    if (info.InitCheck() != B_OK) return 5;
    info.SetInfoLocation(B_USE_BOTH_LOCATIONS);
    if (info.SetSignature("application/x-vnd.sils-shallette") != B_OK ||
        info.SetIcon(bytes.data(), size) != B_OK) return 6;
    return 0;
}
