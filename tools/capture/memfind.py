"""Search the memory of our own RPCS3 copy (pid from captures/RUN/pid.txt) for byte strings (read only).
usage: python -X utf8 tools/capture/memfind.py RUN TEXT [TEXT ...]  -> hits with 40 bytes of context"""
import ctypes, ctypes.wintypes as W, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
k = ctypes.windll.kernel32
class MBI(ctypes.Structure):
    _fields_ = [("Base", ctypes.c_void_p), ("AllocBase", ctypes.c_void_p), ("AllocProt", W.DWORD), ("Part", W.WORD),
                ("Size", ctypes.c_size_t), ("State", W.DWORD), ("Prot", W.DWORD), ("Type", W.DWORD)]
def main():
    pid = int(open(os.path.join(ROOT, "captures", sys.argv[1], "pid.txt")).read().split()[0])
    h = k.OpenProcess(0x0410, False, pid); assert h, "cannot open"
    pats = [t.encode("cp932") for t in sys.argv[2:]]; hits = {p: 0 for p in pats}
    a = 0; m = MBI(); buf = None
    while k.VirtualQueryEx(h, ctypes.c_void_p(a), ctypes.byref(m), ctypes.sizeof(m)):
        base = m.Base or 0
        if m.State == 0x1000 and m.Prot & 0xEE and not m.Prot & 0x100 and m.Size < 1 << 31:
            b = ctypes.create_string_buffer(m.Size); n = ctypes.c_size_t()
            if k.ReadProcessMemory(h, ctypes.c_void_p(base), b, m.Size, ctypes.byref(n)):
                data = b.raw[:n.value]
                for p in pats:
                    i = data.find(p)
                    while i >= 0 and hits[p] < 6:
                        hits[p] += 1
                        print(hex(base + i), data[max(0, i - 40):i + len(p) + 40].decode("cp932", "replace").replace("\n", "|"))
                        i = data.find(p, i + 1)
        a = base + m.Size
    print({p.decode("cp932"): n for p, n in hits.items()})
if __name__ == "__main__":
    main()
