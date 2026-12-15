"""Program patch: live movie subtitles (DECISIONS 27). The movie player fetches each decoded picture with
cellSailGraphicsAdapterGetFrame2 (wrapper 0x1d37c4) and hands it on with `bl 0x1d3350` at 0x1d3900 (r4 = picture,
YUV 4:2:0 planar (coding r5 = 3), r6 width, r7 height, r8 Y pitch; r31 = wrapper object: +0x10 = PTS (90 kHz),
(r31)->0x610 = path of the playing movie). That call goes to HOOK instead: find the movie's record in gop_movie by
the file name, get its subtitle script (strComment, made by tools/livesub.py) and the font bank, draw the events
active at the picture's time into the picture (black boxes, outlined text, fades, motion), then call 0x1d3350.
Code in the zero padding after segment 1, after the caption patch (NOTES "Live subtitles over movies")."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ppcasm

HOOK = 0xa6b000
SITE = 0x1d3900
NEXT = 0x1d3350
TOC2 = 0xad16bc
GOP_OPEN, GOP_GET = 0x313c08, 0x30d124
S_DATAGOP = 0x93fe58          # "data/gop"
PTS0 = 90000                  # first picture's PTS in every movie (PAMF header; checked in game)
BANK_RECORD = "R_MOVIEANIME_3401"

# stack frame (r1 = our frame, 0x300 bytes)
FR = 0x300
SV = 0x30                     # saved r3..r10 (8) + r14..r31 (18) + r2 = 27 doubles -> 0x30..0x108
L = dict(DBL=0x110, STR=0x118, X=0x120, Y=0x124, W=0x128, H=0x12c, CY=0x130, CU=0x134, CV=0x138, WA=0x13c,
         OY=0x140, OU=0x144, OV=0x148, N=0x14c, F=0x150, PEN=0x154, BASE=0x158, ATL=0x15c, LRG=0x160, LRT=0x164,
         GX=0x168, GY=0x16c, GW=0x170, GH=0x174, LRB=0x178, PX=0x17c, PY=0x180, CH=0x184)

def code(movies):
    """movies: [(file name as in gop_movie, record id)]."""
    S = lambda k: f"{L[k]}(r1)"
    sv = list(range(3, 11)) + list(range(14, 32))
    c = ["stdu r1,-0x300(r1)", "mflr r0", f"std r0,{FR + 0x10}(r1)"]
    c += [f"std r{r},{SV + 8 * i}(r1)" for i, r in enumerate(sv)] + [f"std r2,{SV + 8 * len(sv)}(r1)"]
    c += ["lis r2,TOC2@h", "ori r2,r2,TOC2@l", "TSTART",
          "cmpwi cr7,r5,3", "bne cr7,done",                    # YUV 4:2:0 planar only
          "cmpwi cr7,r8,0", "beq cr7,done",
          "mr r14,r4", "mr r15,r8", "mr r16,r6", "mr r17,r7",
          "mullw r18,r15,r17", "add r18,r14,r18", "srwi r20,r15,1", "srwi r0,r17,1", "mullw r19,r20,r0", "add r19,r18,r19",
          # t (centiseconds) from the PTS
          "lwz r3,0x14(r31)", "lis r0,PTS0@h", "ori r0,r0,PTS0@l", "subf r3,r0,r3", "cmpwi cr7,r3,0", "bge cr7,tpos", "li r3,0",
          "tpos:", "li r0,900", "divwu r21,r3,r0",
          # the playing movie's path -> its file name (after the last '/')
          "lwz r3,0(r31)", "bl valid", "cmpwi cr7,r3,0", "beq cr7,done", "lwz r3,0(r31)", "lwz r3,0x610(r3)",
          "mr r28,r3", "bl valid", "cmpwi cr7,r3,0", "beq cr7,done",
          "MARK 0", "mr r29,r28", "li r6,0",
          "tl:", "lbz r0,0(r28)", "cmpwi cr7,r0,0", "beq cr7,te", "cmpwi cr7,r0,0x2f", "bne cr7,tn", "addi r29,r28,1",
          "tn:", "addi r28,r28,1", "addi r6,r6,1", "cmpwi cr7,r6,400", "blt cr7,tl", "b done",
          "te:",
          # look the name up in MOVTAB: entries name\0 rid\0, end \0
          "lis r30,MOVTAB@h", "ori r30,r30,MOVTAB@l",
          "ml:", "lbz r0,0(r30)", "cmpwi cr7,r0,0", "beq cr7,done",
          "mr r3,r29", "mr r4,r30",
          "mc:", "lbz r5,0(r3)", "lbz r6,0(r4)", "cmpwi cr7,r5,0x41", "blt cr7,mf", "cmpwi cr7,r5,0x5a", "bgt cr7,mf", "addi r5,r5,0x20",
          "mf:", "cmpw r5,r6", "bne cr7,mnext", "cmpwi cr7,r6,0", "beq cr7,mfound", "addi r3,r3,1", "addi r4,r4,1", "b mc",
          "mnext:", "lbz r0,0(r30)", "addi r30,r30,1", "cmpwi cr7,r0,0", "bne cr7,mnext",   # skip name
          "ms2:", "lbz r0,0(r30)", "addi r30,r30,1", "cmpwi cr7,r0,0", "bne cr7,ms2", "b ml",   # skip rid
          "mfound:", "addi r30,r4,1", "MARK 1",                         # r30 = record id
          # gop_movie handle, the script and the font bank
          "lis r3,S_DATAGOP@h", "ori r3,r3,S_DATAGOP@l", "lis r4,S_GOP@h", "ori r4,r4,S_GOP@l",
          f"bl {hex(GOP_OPEN)}", "lis r2,TOC2@h", "ori r2,r2,TOC2@l", "cmpwi cr7,r3,0", "beq cr7,done", "mr r29,r3", "MARK 2",
          "mr r4,r30", "bl getc", "cmpwi cr7,r3,0", "beq cr7,done", "mr r23,r3", "MARK 3",
          "lis r4,S_BANK@h", "ori r4,r4,S_BANK@l", "bl getc", "cmpwi cr7,r3,0", "beq cr7,done", "mr r22,r3", "MARK 4", "TBAR", "TMID",
          # events
          "evloop:", "lbz r0,0(r23)", "cmpwi cr7,r0,0", "beq cr7,done",
          "mr r4,r23", "li r5,3", "bl rd", "add r24,r23,r3",
          "li r5,3", "bl rd", "mr r28,r3", "cmpw r28,r21", "bgt cr7,done",   # sorted by start: later ones too
          "li r5,3", "bl rd", "mr r29,r3", "cmpw r21,r29", "bge cr7,evnext",
          "li r5,2", "bl rd", "mr r30,r3", "li r5,2", "bl rd", "mr r31,r3",
          "li r25,256",
          "cmpwi cr7,r30,0", "beq cr7,nofin", "subf r0,r28,r21", "cmpw r0,r30", "bge cr7,nofin", "slwi r0,r0,8", "divw r25,r0,r30",
          "nofin:", "cmpwi cr7,r31,0", "beq cr7,nofout", "subf r0,r21,r29", "cmpw r0,r31", "bge cr7,nofout", "slwi r0,r0,8",
          "divw r0,r0,r31", "cmpw r0,r25", "bge cr7,nofout", "mr r25,r0",
          "nofout:", "MARK 5",
          "li r5,3", "bl rd", "lis r0,2", "subf r3,r0,r3", "subf r0,r28,r21", "mullw r3,r3,r0", "subf r6,r28,r29", "divw r26,r3,r6",
          "li r5,3", "bl rd", "lis r0,2", "subf r3,r0,r3", "subf r0,r28,r21", "mullw r3,r3,r0", "subf r6,r28,r29", "divw r27,r3,r6",
          "mr r23,r4",
          "cmdloop:", "cmpw r23,r24", "bge cr7,evnext",
          "lbz r0,0(r23)", "addi r23,r23,1", "cmpwi cr7,r0,0x52", "bne cr7,dotext",
          # ---- box: x y (3, signed) w h (2) Y U V alpha (2)
          "mr r4,r23",
          "li r5,3", "bl rd", "lis r0,2", "subf r3,r0,r3", "add r3,r3,r26", f"stw r3,{S('X')}",
          "li r5,3", "bl rd", "lis r0,2", "subf r3,r0,r3", "add r3,r3,r27", f"stw r3,{S('Y')}",
          "li r5,2", "bl rd", f"stw r3,{S('W')}", "li r5,2", "bl rd", f"stw r3,{S('H')}",
          "li r5,2", "bl rd", f"stw r3,{S('CY')}", "li r5,2", "bl rd", f"stw r3,{S('CU')}", "li r5,2", "bl rd", f"stw r3,{S('CV')}",
          "li r5,2", "bl rd", "mullw r3,r3,r25", "srawi r3,r3,8", f"stw r3,{S('WA')}",
          "mr r23,r4",
          # clip x0 x1 y0 y1 -> r6 r8 r7 r9
          f"lwz r6,{S('X')}", f"lwz r7,{S('Y')}", f"lwz r8,{S('W')}", "add r8,r8,r6", f"lwz r9,{S('H')}", "add r9,r9,r7",
          "cmpwi cr7,r6,0", "bge cr7,c1", "li r6,0", "c1:", "cmpwi cr7,r7,0", "bge cr7,c2", "li r7,0", "c2:",
          "cmpw r8,r16", "ble cr7,c3", "mr r8,r16", "c3:", "cmpw r9,r17", "ble cr7,c4", "mr r9,r17", "c4:",
          "cmpw r6,r8", "bge cr7,cmdloop", "cmpw r7,r9", "bge cr7,cmdloop",          # wholly outside the picture
          f"stw r6,{S('GX')}", f"stw r7,{S('GY')}", f"stw r8,{S('GW')}", f"stw r9,{S('GH')}",
          "mr r3,r14", "mr r5,r15", f"lwz r10,{S('CY')}", f"lwz r11,{S('WA')}", "bl box",
          # chroma: from (x0+1)>>1 .. (x1+1)>>1
          f"lwz r6,{S('GX')}", f"lwz r7,{S('GY')}", f"lwz r8,{S('GW')}", f"lwz r9,{S('GH')}",
          "addi r6,r6,1", "srawi r6,r6,1", "addi r7,r7,1", "srawi r7,r7,1", "addi r8,r8,1", "srawi r8,r8,1", "addi r9,r9,1", "srawi r9,r9,1",
          f"stw r6,{S('GX')}", f"stw r7,{S('GY')}", f"stw r8,{S('GW')}", f"stw r9,{S('GH')}",
          "mr r3,r18", "mr r5,r20", f"lwz r10,{S('CU')}", f"lwz r11,{S('WA')}", "bl box",
          f"lwz r6,{S('GX')}", f"lwz r7,{S('GY')}", f"lwz r8,{S('GW')}", f"lwz r9,{S('GH')}",
          "mr r3,r19", "mr r5,r20", f"lwz r10,{S('CV')}", f"lwz r11,{S('WA')}", "bl box",
          "b cmdloop",
          # ---- text: font (1) x y (3, signed: pen start, baseline) fill YUV, outline YUV, alpha (2 each) n (2) letters
          "dotext:", "mr r4,r23", "li r5,1", "bl rd", f"stw r3,{S('F')}",
          "li r5,3", "bl rd", "lis r0,2", "subf r3,r0,r3", "add r3,r3,r26", "slwi r3,r3,2", f"stw r3,{S('PEN')}",
          "li r5,3", "bl rd", "lis r0,2", "subf r3,r0,r3", "add r3,r3,r27", f"stw r3,{S('BASE')}",
          "li r5,2", "bl rd", f"stw r3,{S('CY')}", "li r5,2", "bl rd", f"stw r3,{S('CU')}", "li r5,2", "bl rd", f"stw r3,{S('CV')}",
          "li r5,2", "bl rd", f"stw r3,{S('OY')}", "li r5,2", "bl rd", f"stw r3,{S('OU')}", "li r5,2", "bl rd", f"stw r3,{S('OV')}",
          "li r5,2", "bl rd", "mullw r3,r3,r25", "srawi r3,r3,8", f"stw r3,{S('WA')}",
          "li r5,2", "bl rd", f"stw r3,{S('N')}", "mr r23,r4",
          # atlas = bank + offset[f]
          f"lwz r3,{S('F')}", "mulli r3,r3,3", "add r4,r22,r3", "addi r4,r4,1", "li r5,3", "bl rd", "add r3,r22,r3", f"stw r3,{S('ATL')}",
          "chl:", f"lwz r12,{S('N')}", "cmpwi cr7,r12,0", "beq cr7,cmdloop", "addi r12,r12,-1", f"stw r12,{S('N')}",
          "lbz r3,0(r23)", "addi r23,r23,1", "addi r3,r3,-0x20", "cmplwi r3,96", "bge cr7,chl",
          "mulli r3,r3,13", f"lwz r4,{S('ATL')}", "add r4,r4,r3",
          "li r5,3", "bl rd", "mr r28,r3",                               # data offset
          "li r5,2", "bl rd", "mr r29,r3",                               # advance (1/4 px)
          "li r5,2", "bl rd", "addi r3,r3,-2048", f"lwz r0,{S('PEN')}", "srawi r0,r0,2", "add r3,r3,r0", f"stw r3,{S('GX')}",
          "li r5,2", "bl rd", "addi r3,r3,-2048", f"lwz r0,{S('BASE')}", "add r3,r3,r0", f"stw r3,{S('GY')}",
          "li r5,2", "bl rd", f"stw r3,{S('GW')}", "li r5,2", "bl rd", f"stw r3,{S('GH')}",
          f"lwz r0,{S('PEN')}", "add r0,r0,r29", f"stw r0,{S('PEN')}",
          f"lwz r3,{S('ATL')}", "addi r3,r3,1248", "add r3,r3,r28", "bl glyph", "b chl",
          "evnext:", "mr r23,r24", "b evloop",
          "done:", "TEND"]
    c += [f"ld r{r},{SV + 8 * i}(r1)" for i, r in enumerate(sv)] + [f"ld r2,{SV + 8 * len(sv)}(r1)"]
    c += [f"ld r0,{FR + 0x10}(r1)", "mtlr r0", f"addi r1,r1,{FR}", f"b {hex(NEXT)}"]
    # ---- subroutines
    c += [  # valid(r3): 1 if 0 < r3 < 0x40000000
        "valid:", "cmpwi cr7,r3,0", "beq cr7,vno", "lis r0,0x4000", "cmplw r3,r0", "bge cr7,vno", "li r3,1", "blr", "vno:", "li r3,0", "blr",
        # rd: r4 = letters, r5 = count -> r3 value, r4 advanced (r0 r5 r6)
        "rd:", "li r3,0", "rdl:", "lbz r6,0(r4)", "addi r4,r4,1", "cmpwi cr7,r6,0x5c", "blt cr7,rd1", "addi r6,r6,-1",
        "rd1:", "addi r6,r6,-0x30", "slwi r3,r3,6", "or r3,r3,r6", "addi r5,r5,-1", "cmpwi cr7,r5,0", "bne cr7,rdl", "blr",
        # getc: r29 = gop handle, r4 = record id -> r3 = its strComment (0 if none)
        "getc:", "mflr r0", f"stw r0,{S('LRG')}", "li r0,0", f"stw r0,{S('STR')}",
        "mr r3,r29", "lis r5,S_COMMENT@h", "ori r5,r5,S_COMMENT@l", f"addi r6,r1,{L['DBL']}", f"addi r7,r1,{L['STR']}",
        f"bl {hex(GOP_GET)}", "lis r2,TOC2@h", "ori r2,r2,TOC2@l", "clrlwi r3,r3,24", "cmpwi cr7,r3,0", "beq cr7,gc0",
        f"lwz r3,{S('STR')}", f"lwz r0,{S('LRG')}", "mtlr r0", "blr",
        "gc0:", "li r3,0", f"lwz r0,{S('LRG')}", "mtlr r0", "blr",
        # box: r3 plane, r5 pitch, r6 x0, r7 y0, r8 x1, r9 y1, r10 value, r11 weight 0..256 (r0 r3 r4 r6 r7 r12)
        "box:", "cmpw r6,r8", "bge cr7,bret", "cmpw r7,r9", "bge cr7,bret",
        "mullw r12,r7,r5", "add r12,r12,r3",
        "cmpwi cr7,r11,256", "bge cr7,bfill",
        "brow:", "mr r3,r6",
        "bcol:", "lbzx r4,r12,r3", "subf r0,r4,r10", "mullw r0,r0,r11", "srawi r0,r0,8", "add r0,r0,r4",
        "stbx r0,r12,r3", "addi r3,r3,1", "cmpw r3,r8", "blt cr7,bcol",
        "add r12,r12,r5", "addi r7,r7,1", "cmpw r7,r9", "blt cr7,brow",
        "bret:", "blr",
        # solid: bytes up to a 4-byte boundary, words, bytes
        "bfill:", "slwi r0,r10,8", "or r4,r10,r0", "slwi r0,r4,16", "or r4,r4,r0",
        "frow:", "mr r3,r6",
        "fb1:", "cmpw r3,r8", "bge cr7,fnext", "add r0,r12,r3", "andi. r0,r0,3", "cmpwi cr7,r0,0", "beq cr7,fw",
        "stbx r10,r12,r3", "addi r3,r3,1", "b fb1",
        "fw:", "addi r0,r3,4", "cmpw r0,r8", "bgt cr7,fb2", "stwx r4,r12,r3", "addi r3,r3,4", "b fw",
        "fb2:", "cmpw r3,r8", "bge cr7,fnext", "stbx r10,r12,r3", "addi r3,r3,1", "b fb2",
        "fnext:", "add r12,r12,r5", "addi r7,r7,1", "cmpw r7,r9", "blt cr7,frow", "blr",
        # glyph: r3 = run-length data; GX GY GW GH; colours CY.. OY..; WA
        #   (r28 data, r29 col, r30 row, r31 run left, r11 value, r9 GW, r10 GH)
        "glyph:", "mflr r0", f"stw r0,{S('LRT')}", "mr r28,r3", "li r29,0", "li r30,0", "li r11,0",
        f"lwz r9,{S('GW')}", "cmpwi cr7,r9,0", "beq cr7,gret", f"lwz r10,{S('GH')}", "cmpwi cr7,r10,0", "beq cr7,gret",
        "gtok:", "cmpw r30,r10", "bge cr7,gret",
        "lbz r12,0(r28)", "addi r28,r28,1", "cmpwi cr7,r12,0x5c", "blt cr7,gt1", "addi r12,r12,-1", "gt1:", "addi r12,r12,-0x30",
        "cmpwi cr7,r12,16", "blt cr7,glit", "addi r31,r12,-15", "b grun", "glit:", "mr r11,r12", "li r31,1",
        "grun:", "cmpwi cr7,r11,0", "bne cr7,gdraw",
        "add r29,r29,r31",                                              # empty run: skip it
        "gskip:", "cmpw r29,r9", "blt cr7,gtok", "subf r29,r9,r29", "addi r30,r30,1", "b gskip",
        "gdraw:",
        f"lwz r3,{S('GX')}", "add r3,r3,r29", f"lwz r4,{S('GY')}", "add r4,r4,r30",
        "cmpwi cr7,r3,0", "blt cr7,gnext", "cmpw r3,r16", "bge cr7,gnext", "cmpwi cr7,r4,0", "blt cr7,gnext", "cmpw r4,r17", "bge cr7,gnext",
        f"stw r3,{S('PX')}", f"stw r4,{S('PY')}",
        f"lwz r0,{S('WA')}", "cmpwi cr7,r0,256", "blt cr7,gslow",
        "cmpwi cr7,r11,12", "blt cr7,gnf", f"addi r6,r1,{L['CY']}", "b gsolid",   # fill 3: fill colour
        "gnf:", "cmpwi cr7,r11,3", "bne cr7,gslow", f"addi r6,r1,{L['OY']}",        # outline 3, no fill: outline colour
        "gsolid:", "mullw r7,r4,r15", "add r7,r7,r3", "lwz r8,0(r6)", "stbx r8,r14,r7",
        "or r0,r3,r4", "andi. r0,r0,1", "cmpwi cr7,r0,0", "bne cr7,gnext",
        "srwi r3,r3,1", "srwi r4,r4,1", "mullw r7,r4,r20", "add r7,r7,r3",
        "lwz r8,4(r6)", "stbx r8,r18,r7", "lwz r8,8(r6)", "stbx r8,r19,r7", "b gnext",
        "gslow:", "andi. r5,r11,3", f"addi r6,r1,{L['OY']}", "bl blendp",
        "srwi r5,r11,2", f"addi r6,r1,{L['CY']}", "bl blendp",
        "gnext:", "addi r29,r29,1", "cmpw r29,r9", "blt cr7,gn2", "li r29,0", "addi r30,r30,1", "cmpw r30,r10", "bge cr7,gret",
        "gn2:", "addi r31,r31,-1", "cmpwi cr7,r31,0", "bne cr7,gdraw", "b gtok",
        "gret:", f"lwz r0,{S('LRT')}", "mtlr r0", "blr",
        # blendp: r5 coverage 0..3, r6 -> colour Y,U,V (3 words), PX PY, WA (r0 r3 r4 r5 r7 r8 r9 r10)
        "blendp:", "cmpwi cr7,r5,0", "beq cr7,pret", "mulli r5,r5,85", f"lwz r0,{S('WA')}", "mullw r5,r5,r0", "srawi r5,r5,8",
        "cmpwi cr7,r5,0", "beq cr7,pret",
        f"lwz r3,{S('PX')}", f"lwz r4,{S('PY')}", "mullw r7,r4,r15", "add r7,r7,r3",
        "lbzx r8,r14,r7", "lwz r12,0(r6)", "subf r12,r8,r12", "mullw r12,r12,r5", "srawi r12,r12,8", "add r8,r8,r12", "stbx r8,r14,r7",
        "or r0,r3,r4", "andi. r0,r0,1", "cmpwi cr7,r0,0", "bne cr7,pret",
        "srwi r3,r3,1", "srwi r4,r4,1", "mullw r7,r4,r20", "add r7,r7,r3",
        "lbzx r8,r18,r7", "lwz r12,4(r6)", "subf r12,r8,r12", "mullw r12,r12,r5", "srawi r12,r12,8", "add r8,r8,r12", "stbx r8,r18,r7",
        "lbzx r8,r19,r7", "lwz r12,8(r6)", "subf r12,r8,r12", "mullw r12,r12,r5", "srawi r12,r12,8", "add r8,r8,r12", "stbx r8,r19,r7",
        "pret:", "blr",
    ]
    return c

def expand_marks(lines, debug):
    """Test builds: "MARK k" paints a white 16x16 square at x = 40 k, y = 690 (k = stage reached)."""
    out = []
    for l in lines:
        if l == "TSTART":
            if debug == "time": out += ["std r4,0x190(r1)", "bl 0x8ddd4c", "lis r2,TOC2@h", "ori r2,r2,TOC2@l", "stw r3,0x188(r1)", "li r0,0", "stw r0,0x18c(r1)", "ld r4,0x190(r1)",
                              f"ld r5,{SV + 16}(r1)", f"ld r6,{SV + 24}(r1)", f"ld r7,{SV + 32}(r1)", f"ld r8,{SV + 40}(r1)"]
            continue
        if l == "TMID":
            if debug == "time": out += ["std r4,0x190(r1)", "bl 0x8ddd4c", "lis r2,TOC2@h", "ori r2,r2,TOC2@l", "stw r3,0x18c(r1)", "ld r4,0x190(r1)"]
            continue
        if l == "TEND":
            if debug != "time": continue
            out += [f"ld r0,{SV + 16}(r1)", "cmpwi cr7,r0,3", "bne cr7,te9", f"ld r0,{SV + 40}(r1)", "cmpwi cr7,r0,0", "beq cr7,te9", "bl 0x8ddd4c", "stw r3,0x194(r1)", "mr r3,r14", "mr r5,r15", "li r6,0", "li r7,610", "mr r8,r16", "li r9,720", "li r10,16", "li r11,256", "bl box",
                              "lwz r3,0x194(r1)", "lwz r0,0x188(r1)", "subf r3,r0,r3", "li r0,100", "divwu r8,r3,r0",
                              "cmpw r8,r16", "ble cr7,te8", "mr r8,r16", "te8:", "mr r3,r14", "mr r5,r15", "li r6,0", "li r7,712", "li r9,719",
                              "li r10,235", "li r11,256", "bl box",
                              "lwz r3,0x18c(r1)", "cmpwi cr7,r3,0", "beq cr7,te9", "lwz r0,0x188(r1)", "subf r3,r0,r3", "li r0,20", "divwu r8,r3,r0",
                              "cmpw r8,r16", "ble cr7,te7", "mr r8,r16", "te7:", "mr r3,r14", "mr r5,r15", "li r6,0", "li r7,700", "li r9,707",
                              "li r10,180", "li r11,256", "bl box"]
            for k in range(4):   # the picture's address, a byte per bar (x 4 px), rows 656..
                out += [f"ld r0,{SV + 8}(r1)", f"srwi r8,r0,{24 - 8 * k}" if k < 3 else "mr r8,r0", "andi. r8,r8,255", "slwi r8,r8,2", "mr r3,r14", "mr r5,r15", "li r6,0",
                        f"li r7,{656 + 10 * k}", f"li r9,{664 + 10 * k}", "li r10,235", "li r11,256", "bl box"]
            for k in range(4):   # the stack pointer on entry, a byte per bar, rows 616..
                out += [f"addi r0,r1,{FR}", f"srwi r8,r0,{24 - 8 * k}" if k < 3 else "mr r8,r0", "andi. r8,r8,255", "slwi r8,r8,2", "mr r3,r14", "mr r5,r15", "li r6,0",
                        f"li r7,{616 + 10 * k}", f"li r9,{624 + 10 * k}", "li r10,235", "li r11,256", "bl box"]
            out += ["te9:"]
            continue
        if l == "TBAR":
            if debug == "marks": out += ["mr r3,r14", "mr r5,r15", "li r6,0", "li r7,708", "li r0,10", "divwu r8,r21,r0", "cmpw r8,r16", "ble cr7,tb1",
                              "mr r8,r16", "tb1:", "li r9,716", "li r10,235", "li r11,255", "bl box"]
            continue
        if not l.startswith("MARK "): out.append(l); continue
        if debug != "marks": continue
        k = int(l[5:])
        out += ["mr r3,r14", "mr r5,r15", f"li r6,{40 * k}", "li r7,690", f"li r8,{40 * k + 16}", "li r9,706", "li r10,235", "li r11,255",
                f"stw r4,{L['CH']}(r1)", "bl box", f"lwz r4,{L['CH']}(r1)"]
    return out

def build(movies, debug=False):
    """{va: bytes}: the hook code + its data, and the call site."""
    lines = expand_marks(code(movies), debug)
    n = sum(1 for l in lines if l.strip() and not l.endswith(":"))
    data_at = HOOK + 4 * n
    strings = {"S_GOP": b"gop_movie.gop\0", "S_COMMENT": b"strComment\0", "S_BANK": BANK_RECORD.encode() + b"\0",
               "MOVTAB": b"".join(f.lower().encode() + b"\0" + r.encode() + b"\0" for f, r in movies) + b"\0"}
    syms = {"TOC2": TOC2, "S_DATAGOP": S_DATAGOP, "PTS0": PTS0}; blob = b""
    for k, v in strings.items(): syms[k] = data_at + len(blob); blob += v
    def fix(l):
        for k, v in sorted(syms.items(), key=lambda kv: -len(kv[0])):
            l = l.replace(k + "@h", hex(v >> 16)).replace(k + "@l", hex(v & 0xffff))
        return l
    code_b = ppcasm.asm([fix(l) for l in lines], HOOK)
    assert len(code_b) == 4 * n
    return {HOOK: code_b + blob, SITE: ppcasm.asm([f"bl {hex(HOOK)}"], SITE)}

def movies_from_gop(root):
    import gop
    g = gop.Gop(open(os.path.join(root, "work", "gop", "gop_movie.gop"), "rb").read())
    rows = {}
    for r, fi, si in g.string_fields(): rows.setdefault(r, []).append(g.strings[si])
    out = [(rows[r][2], rows[r][0]) for r in sorted(rows)]
    tm = os.environ.get("LIVESUB_TESTMAP")   # test builds only: "file=record" first (swap tests)
    if tm: out.insert(0, tuple(tm.split("=")))
    return out

if __name__ == "__main__":
    root = os.path.dirname(HERE)
    b = build(movies_from_gop(root))
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_PPC, capstone.CS_MODE_64 | capstone.CS_MODE_BIG_ENDIAN)
    for va, by in b.items(): print(hex(va), len(by), "bytes")
    if "dis" in sys.argv:
        for i in md.disasm(b[HOOK], HOOK): print(f"{i.address:x} {i.mnemonic} {i.op_str}")
