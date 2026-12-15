"""Extract the ATRAC3plus audio of a PS3 PAMF movie (.pam) to an OMA file that ffmpeg decodes (then to WAV).
PAMF = 2048-byte header + MPEG-2 program stream; audio in private stream 1 (0xBD), sub-stream 0x00 = ATRAC3plus:
4-byte private header, then frames of 8-byte header (0x0FD0 sync + 2-byte codec params + 4 zero bytes) + data
(size from the params: ((p & 0x3FF) * 8) + 8). OMA = 96-byte "EA3" header (codec 1 = ATRAC3plus, params) + raw frames.
  python -X utf8 -I tools/ps3/pamf_at3p.py MOVIE.pam OUT.oma"""
import struct, sys

def payload(path):
    d = open(path, "rb").read(); out = bytearray(); i = 0x800
    while i < len(d) - 6:
        if d[i:i + 3] != b"\0\0\1": i += 1; continue
        sid = d[i + 3]
        if sid == 0xBA: i += 14 + (d[i + 13] & 7); continue
        if sid == 0xB9: break
        ln = struct.unpack(">H", d[i + 4:i + 6])[0]
        if sid == 0xBD:
            hl = d[i + 8]; p = d[i + 9 + hl:i + 6 + ln]
            if p[0] == 0x00: out += p[4:]
        i += 6 + ln
    return bytes(out)

def to_oma(path, out):
    s = payload(path); assert s[:2] == b"\x0f\xd0", "no ATRAC3plus frame header"
    params = struct.unpack(">H", s[2:4])[0]; size = ((params & 0x3FF) * 8) + 8
    frames = bytearray(); i = 0
    while i + 8 + size <= len(s):
        assert s[i:i + 2] == b"\x0f\xd0", f"lost frame sync at {i}"
        frames += s[i + 8:i + 8 + size]; i += 8 + size
    h = bytearray(96); h[0:3] = b"EA3"; h[3] = 1; h[5] = 96; h[6:8] = b"\xff\xff"
    h[32] = 1; h[33:36] = struct.pack(">I", params)[1:]
    open(out, "wb").write(bytes(h) + bytes(frames))
    return len(frames) // size

if __name__ == "__main__":
    print(to_oma(sys.argv[1], sys.argv[2]), "frames")
