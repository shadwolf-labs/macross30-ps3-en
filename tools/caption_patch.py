"""Program patch: captions for voices the program plays by itself (DECISIONS 20).
The voice player 0x1caf7c(path) has 6 callers; 0x7089c is the scripts' voice queue (captioned by the scripts),
the other 5 are the program's own shouts (launch/attack/dodge/hit, timers, operator calls). Their calls go to
HOOK instead: build "R_BattleText<speaker>_<clip>" from "data/sound/voice/<speaker>/<clip>.at3", get the battle
radio table (gop manager, cached: the scripts open it at boot), look up strText and show it with the game's own
caption function (SYS_EQCaption's 0x308e2c), then go on to the voice player as before.
Addresses: NOTES.md "Program internals for captions". Code lives in the zero padding after segment 1."""

CAVE = 0xa6ad80
SITES = (0x58bf0, 0x58d48, 0x58e44, 0x10e8fc, 0x10e98c)   # direct calls (main TOC)
SITES_T = (0x4368fc, 0x514b9c)   # calls through the TOC-switching stub PLAYER_T: Options voice-volume test
                                 # (po_rio 000000), launch line (pk_sm1 005200). Not 0x4bdefc: talk scenes show
                                 # their text themselves.
PLAYER = 0x1caf7c
PLAYER_T = 0x706f84
GOP_OPEN = 0x313c08      # (dir, file) -> table handle (cached by path)
GOP_GET = 0x30d124       # (handle, record, field, &double, &string) -> bool
CAPTION = 0x308e2c       # (text)
TOC2 = 0xad16bc          # TOC of the caption/gop code
S_DATAGOP = 0x93fe58     # "data/gop" (va)
S_STRTEXT = 0x900540     # "strText" (va)

def code():
    hook = CAVE
    L = [
        "li r11,0", "b core", "li r11,1",      # entry CAVE: direct calls; CAVE+8: calls via PLAYER_T
        "core:", "mflr r0", "stdu r1,-0x140(r1)", "std r0,0x150(r1)", "std r2,0x70(r1)",
        "std r3,0x78(r1)", "std r4,0x80(r1)", "std r5,0x88(r1)", "std r6,0x90(r1)", "std r7,0x98(r1)",
        "std r8,0xa0(r1)", "std r31,0xa8(r1)", "std r30,0xb0(r1)", "stw r11,0xc8(r1)",
        # rid = "R_BattleText" + speaker + "_" + clip, in 0xd0(r1)..0x130(r1)
        "addi r30,r1,0xd0", "lis r9,S_RBT@h", "ori r9,r9,S_RBT@l",
        "c1:", "lbz r10,0(r9)", "cmpwi cr7,r10,0", "beq cr7,c1e", "stb r10,0(r30)", "addi r9,r9,1",
        "addi r30,r30,1", "b c1", "c1e:",
        "addi r9,r3,17", "addi r31,r1,0x118",        # speaker after "data/sound/voice/"; r31 = buffer limit
        "c2:", "lbz r10,0(r9)", "cmpwi cr7,r10,0x2f", "beq cr7,c2e", "cmpwi cr7,r10,0", "beq cr7,out",
        "stb r10,0(r30)", "addi r9,r9,1", "addi r30,r30,1", "cmpw r30,r31", "beq cr7,out", "b c2", "c2e:",
        "li r10,0x5f", "stb r10,0(r30)", "addi r30,r30,1", "addi r9,r9,1",
        "c3:", "lbz r10,0(r9)", "cmpwi cr7,r10,0x2e", "beq cr7,c3e", "cmpwi cr7,r10,0", "beq cr7,c3e",
        "stb r10,0(r30)", "addi r9,r9,1", "addi r30,r30,1", "cmpw r30,r31", "beq cr7,out", "b c3", "c3e:",
        "li r10,0", "stb r10,0(r30)",
        # table handle, then the text
        "lis r2,TOC2@h", "ori r2,r2,TOC2@l",
        "lis r3,S_DATAGOP@h", "ori r3,r3,S_DATAGOP@l", "lis r4,S_GOP@h", "ori r4,r4,S_GOP@l",
        f"bl {hex(GOP_OPEN)}", "cmpwi cr7,r3,0", "beq cr7,out",
        "li r0,0", "stw r0,0xc0(r1)",
        "addi r4,r1,0xd0", "lis r5,S_STRTEXT@h", "ori r5,r5,S_STRTEXT@l", "addi r6,r1,0xb8", "addi r7,r1,0xc0",
        f"bl {hex(GOP_GET)}", "clrlwi r3,r3,24", "cmpwi cr7,r3,0", "beq cr7,out",
        "lwz r3,0xc0(r1)", "cmpwi cr7,r3,0", "beq cr7,out", "lbz r10,0(r3)", "cmpwi cr7,r10,0", "beq cr7,out",
        f"bl {hex(CAPTION)}",
        "out:",
        "ld r2,0x70(r1)", "ld r3,0x78(r1)", "ld r4,0x80(r1)", "ld r5,0x88(r1)", "ld r6,0x90(r1)", "ld r7,0x98(r1)",
        "ld r8,0xa0(r1)", "ld r31,0xa8(r1)", "ld r30,0xb0(r1)", "lwz r11,0xc8(r1)", "ld r0,0x150(r1)", "mtlr r0",
        "addi r1,r1,0x140", "cmpwi cr7,r11,0", "bne cr7,viat", f"b {hex(PLAYER)}", "viat:", f"b {hex(PLAYER_T)}",
    ]
    return L

def build():
    """{va: bytes} for the patch."""
    import ppcasm
    lines = code()
    n = sum(1 for l in lines if not l.endswith(":"))
    s_rbt = CAVE + 4 * n; s_gop = s_rbt + 16
    strings = b"R_BattleText\0\0\0\0" + b"gop_battletext.gop\0"
    syms = {"S_RBT": s_rbt, "S_GOP": s_gop, "TOC2": TOC2, "S_DATAGOP": S_DATAGOP, "S_STRTEXT": S_STRTEXT}
    def fix(l):
        for k, v in syms.items():
            hi = ((v >> 16) + (1 if v & 0x8000 else 0)) & 0xffff   # @h for lis + ori is plain high half
            l = l.replace(k + "@h", hex(v >> 16)).replace(k + "@l", hex(v & 0xffff))
        return l
    out = {CAVE: ppcasm.asm([fix(l) for l in lines], CAVE) + strings}
    for s in SITES: out[s] = ppcasm.asm([f"bl {hex(CAVE)}"], s)
    for s in SITES_T: out[s] = ppcasm.asm([f"bl {hex(CAVE + 8)}"], s)
    return out
