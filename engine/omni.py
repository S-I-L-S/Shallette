"""Mozilla-optimized and standard archive input."""
import io
import struct
import zipfile


def open_omni(path):
    """Read both ordinary ZIPs and Mozilla's startup-optimized archives.

    In a packed omnijar the central directory is at offset 4, followed by
    an EOCD, the local records and a second EOCD. Mirror the central directory
    at the end in memory. All local offsets and entry CRCs remain unchanged.
    """
    with path.open("rb") as stream:
        if stream.read(8)[4:] != b"PK\x01\x02":
            return zipfile.ZipFile(path)
        stream.seek(0)
        data = stream.read()
    size, offset, comment = struct.unpack_from("<IIH", data, len(data) - 10)
    if (data[-22:-18] != b"PK\x05\x06" or offset != 4 or comment or
            data[4 + size:4 + size + 22] != data[-22:]):
        raise zipfile.BadZipFile("Invalid optimized omni.ja directory")
    standard = io.BytesIO(data)
    standard.seek(-22, io.SEEK_END)
    start = standard.tell()
    standard.write(data[4:4 + size])
    standard.write(data[-22:-6] + struct.pack("<I", start) + data[-2:])
    return zipfile.ZipFile(standard)
