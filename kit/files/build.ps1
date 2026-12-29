# Macross 30 (BLJS-10184): builds the English v1.1 disc image on your own PC, from your own files. By shadwolf-labs.
# It only reads your files and writes one new image. No game data, tools or keys are included.
param([string]$Iso = '', [string]$Test = '')
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$top = Split-Path -Parent $here
$SIZE = 16317612032
$TREE = '3cce075cfc4e38834b443bd1aef22274'
$NEED = @(
    @{ n = 'EBOOT.elf'; h = '46347a48e41359733b628a8ef8b09078'; t = 'In RPCS3 choose Utilities > Decrypt PS3 Binaries and pick EBOOT.BIN in the USRDIR folder. That makes EBOOT.elf.' },
    @{ n = 'data_patch.dat'; h = '4a7bdc0af754464c92e786746cf7771c'; t = 'It comes with official update 1.01.' },
    @{ n = 'pack_patch.idx'; h = '57a340123aaf6a5036110dc6facdd0f0'; t = 'It comes with official update 1.01.' },
    @{ n = 'sound_patch.dat'; h = 'e806bf62872cd33da5fff5388a84d245'; t = 'It comes with official update 1.01.' })
function Md5($p) { (Get-FileHash -LiteralPath $p -Algorithm MD5).Hash.ToLower() }
function Stop-With($t) { Write-Host ''; Write-Host "STOPPED: $t" -ForegroundColor Yellow; exit 1 }

Add-Type -IgnoreWarnings -TypeDefinition @'
using System; using System.IO; using System.Security.Cryptography; using System.Text;
public static class M30 {
    static byte[] P; static int[] T1 = new int[256], N1 = new int[256], M1 = new int[256], T2 = new int[256], N2 = new int[256], M2 = new int[256];
    static void Table() {                              // the standard VCDIFF code table (1 run, 2 add, 3 copy)
        int i = 0; T1[i] = 1; i++;
        for (int s = 0; s <= 17; s++) { T1[i] = 2; N1[i] = s; i++; }
        for (int m = 0; m < 9; m++) { T1[i] = 3; M1[i] = m; i++; for (int s = 4; s <= 18; s++) { T1[i] = 3; N1[i] = s; M1[i] = m; i++; } }
        for (int m = 0; m < 6; m++) for (int a = 1; a <= 4; a++) for (int c = 4; c <= 6; c++) { T1[i] = 2; N1[i] = a; T2[i] = 3; N2[i] = c; M2[i] = m; i++; }
        for (int m = 6; m < 9; m++) for (int a = 1; a <= 4; a++) { T1[i] = 2; N1[i] = a; T2[i] = 3; N2[i] = 4; M2[i] = m; i++; }
        for (int m = 0; m < 9; m++) { T1[i] = 3; N1[i] = 4; M1[i] = m; T2[i] = 2; N2[i] = 1; i++; }
        if (i != 256) throw new Exception("table");
    }
    static long V(ref int q) { long n = 0; while (true) { byte c = P[q++]; n = n * 128 + (c & 127); if (c < 128) return n; } }
    static uint Adler(byte[] b, int n) { uint a = 1, s = 0; int i = 0; while (n > 0) { int k = Math.Min(n, 5552); n -= k; while (k-- > 0) { a += b[i++]; s += a; } a %= 65521; s %= 65521; } return (s << 16) | a; }
    static string Hex(byte[] b) { StringBuilder s = new StringBuilder(); foreach (byte x in b) s.Append(x.ToString("x2")); return s.ToString(); }

    // the original image is read in 1 MB blocks; the last 768 are kept, so pieces used again need no new reading
    static byte[][] C; static System.Collections.Generic.Queue<int> Q = new System.Collections.Generic.Queue<int>();
    static void Fetch(FileStream f, long at, byte[] to, int o, int n) {
        while (n > 0) {
            int b = (int)(at >> 20), i = (int)(at & 0xFFFFF), k = Math.Min(n, 0x100000 - i); byte[] x = C[b];
            if (x == null) {
                if (Q.Count >= 768) { int old = Q.Dequeue(); x = C[old]; C[old] = null; } else x = new byte[0x100000];
                f.Position = (long)b << 20; int got = 0, r; while (got < x.Length && (r = f.Read(x, got, x.Length - got)) > 0) got += r;
                if (got < i + k) throw new Exception("the disc image is too short");
                C[b] = x; Q.Enqueue(b);
            }
            Buffer.BlockCopy(x, i, to, o, k); at += k; o += k; n -= k;
        }
    }

    /// pos/data: files laid over the finished image. from/count: test only (check some windows, write nothing).
    public static string[] Build(string iso, string patch, string dest, long[] pos, byte[][] data, int from, int count) {
        Table(); P = File.ReadAllBytes(patch); if (P[0] != 0xD6 || P[1] != 0xC3 || P[2] != 0xC4 || P[4] != 0) throw new Exception("english.dat is damaged");
        int q = 5, w = 0; long at = 0; byte[] tg = new byte[0]; C = new byte[(int)((new FileInfo(iso).Length >> 20) + 1)][]; Q.Clear(); long total = new FileInfo(iso).Length; int shown = -1;
        const long TREE = 64L << 20; MD5 all = MD5.Create(), part = MD5.Create(); MemoryStream leaves = new MemoryStream(); long inPart = 0; byte[] none = new byte[0];
        using (FileStream fi = new FileStream(iso, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20))
        using (Stream fo = String.IsNullOrEmpty(dest) ? Stream.Null : new FileStream(dest, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20)) {
            while (q < P.Length) {
                int wi = P[q++]; long sl = 0, so = 0; if ((wi & 1) != 0) { sl = V(ref q); so = V(ref q); }
                long dn = V(ref q); int end = q + (int)dn; int tl = (int)V(ref q); q++;
                if (count > 0 && (w < from || w >= from + count)) { w++; at += tl; q = end; continue; }
                int dl = (int)V(ref q), il = (int)V(ref q); V(ref q); uint ck = 0; bool has = (wi & 4) != 0;
                if (has) { ck = ((uint)P[q] << 24) | ((uint)P[q + 1] << 16) | ((uint)P[q + 2] << 8) | P[q + 3]; q += 4; }
                int d = q, i = q + dl, ie = i + il, a = ie;
                if (tg.Length < tl) tg = new byte[tl];
                long[] near = new long[4]; int nx = 0; long[] same = new long[768]; int o = 0;
                while (i < ie) {
                    int c = P[i++];
                    for (int h = 0; h < 2; h++) {
                        int ty = h == 0 ? T1[c] : T2[c], n = h == 0 ? N1[c] : N2[c], m = h == 0 ? M1[c] : M2[c]; if (ty == 0) continue;
                        if (n == 0) n = (int)V(ref i);
                        if (ty == 2) { Buffer.BlockCopy(P, d, tg, o, n); d += n; }
                        else if (ty == 1) { byte b = P[d++]; for (int k = 0; k < n; k++) tg[o + k] = b; }
                        else {
                            long ad; if (m >= 6) ad = same[(m - 6) * 256 + P[a++]];
                            else { ad = V(ref a); if (m == 1) ad = sl + o - ad; else if (m > 1) ad += near[m - 2]; }
                            near[nx] = ad; nx = (nx + 1) & 3; same[(int)(ad % 768)] = ad;
                            if (ad + n <= sl) Fetch(fi, so + ad, tg, o, n);
                            else for (int k = 0; k < n; k++) { long z = ad + k; if (z < sl) Fetch(fi, so + z, tg, o + k, 1); else tg[o + k] = tg[z - sl]; }
                        }
                        o += n;
                    }
                }
                if (o != tl || (has && Adler(tg, tl) != ck)) throw new Exception("this is not the right disc image (or english.dat is damaged)");
                for (int f = 0; f < pos.Length; f++) {
                    long s = Math.Max(at, pos[f]), e = Math.Min(at + tl, pos[f] + data[f].Length);
                    if (s < e) Buffer.BlockCopy(data[f], (int)(s - pos[f]), tg, (int)(s - at), (int)(e - s));
                }
                fo.Write(tg, 0, tl); at += tl; q = end; w++;
                if (count == 0) {
                    all.TransformBlock(tg, 0, tl, null, 0); int g = 0;
                    while (g < tl) { int k = (int)Math.Min((long)(tl - g), TREE - inPart); part.TransformBlock(tg, g, k, null, 0); g += k; inPart += k;
                        if (inPart == TREE) { part.TransformFinalBlock(none, 0, 0); leaves.Write(part.Hash, 0, 16); part = MD5.Create(); inPart = 0; } }
                }
                int pc = (int)(at * 100 / total); if (pc != shown && count == 0) { shown = pc; Console.Write("\r  " + pc + "%  "); }
            }
        }
        if (at != total) throw new Exception("wrong size");
        if (count > 0) return new string[] { "test ok" };
        if (inPart > 0) { part.TransformFinalBlock(none, 0, 0); leaves.Write(part.Hash, 0, 16); }
        all.TransformFinalBlock(none, 0, 0); Console.WriteLine();
        return new string[] { Hex(MD5.Create().ComputeHash(leaves.ToArray())), Hex(all.Hash) };
    }
}
'@

Write-Host 'Macross 30: Voices across the Galaxy - English v1.1' ; Write-Host ''
$OUTNAME = 'Macross 30 English v1.1.iso'
if (-not $Iso) {
    $c = @(Get-ChildItem -LiteralPath $top -Filter '*.iso' | Where-Object { $_.Length -eq $SIZE -and $_.Name -ne $OUTNAME })
    if ($c.Count -eq 0) { Stop-With 'No disc image found. Put your decrypted Macross 30 .iso (16,317,612,032 bytes) in this folder, or drag it onto the .bat file.' }
    if ($c.Count -gt 1) { Stop-With 'There is more than one disc image in this folder. Keep only the original Japanese one, or drag it onto the .bat file.' }
    $Iso = $c[0].FullName
}
if (-not (Test-Path -LiteralPath $Iso -PathType Leaf)) { Stop-With "Not found: $Iso" }
if ((Get-Item -LiteralPath $Iso).Length -ne $SIZE) { Stop-With 'That is not the right disc image: it must be exactly 16,317,612,032 bytes.' }
$s = [IO.File]::OpenRead($Iso); $m = New-Object byte[] 4; $s.Position = 7778304; [void]$s.Read($m, 0, 4); $s.Close()
if (-not ($m[0] -eq 0x53 -and $m[1] -eq 0x43 -and $m[2] -eq 0x45 -and $m[3] -eq 0)) { Stop-With 'The disc image is still encrypted. Decrypt it first with PS3Dec and the disc key (see READ ME), then try again.' }
Write-Host '1 of 2  Checking the files from the official updates ...'
$found = @{}
foreach ($x in $NEED) {
    $c = @(Get-ChildItem -LiteralPath $top -Recurse -Filter $x.n | Where-Object { $_.Name -eq $x.n })
    if ($c.Count -eq 0) { Stop-With "$($x.n) not found. $($x.t) Then copy the BLJS10184 folder from RPCS3 into this folder (see READ ME)." }
    $ok = $c | Where-Object { (Md5 $_.FullName) -eq $x.h } | Select-Object -First 1
    if (-not $ok) { Stop-With "$($x.n) is not the right one. Install update 1.01 and then 1.02 in RPCS3. $($x.t)" }
    $found[$x.n] = [IO.File]::ReadAllBytes($ok.FullName)
}
# our program = our header + the player's decrypted 1.02 program with our changes
$p = [IO.File]::ReadAllBytes((Join-Path $here 'program.dat')); $elf = $found['EBOOT.elf']
$hl = [BitConverter]::ToInt32($p, 4); $n = [BitConverter]::ToInt32($p, 8); $eb = New-Object byte[] ($hl + $elf.Length)
[Array]::Copy($p, 12, $eb, 0, $hl); [Array]::Copy($elf, 0, $eb, $hl, $elf.Length); $k = 12 + $hl
for ($i = 0; $i -lt $n; $i++) { $o = [BitConverter]::ToInt32($p, $k); $l = [BitConverter]::ToInt32($p, $k + 4); [Array]::Copy($p, $k + 8, $eb, $hl + $o, $l); $k += 8 + $l }
$pos = [long[]](7924928, 7930848, 7965216, 7965232 | ForEach-Object { [long]$_ * 2048 })
$dat = New-Object 'byte[][]' 4
$raw = @($null, $found['data_patch.dat'], $found['pack_patch.idx'], $found['sound_patch.dat']); $raw[0] = $eb
for ($i = 0; $i -lt 4; $i++) { $b = New-Object byte[] ([int]([Math]::Ceiling($raw[$i].Length / 2048) * 2048)); [Array]::Copy($raw[$i], $b, $raw[$i].Length); $dat[$i] = $b }
$patch = Join-Path $here 'english.dat'
if ($Test) { $f, $c = $Test.Split(','); [M30]::Build($Iso, $patch, $null, $pos, $dat, [int]$f, [int]$c); exit 0 }
$out = Join-Path $top $OUTNAME; $tmp = "$out.part"
Write-Host '2 of 2  Building the English disc image. This takes several minutes ...'
try { $r = [M30]::Build($Iso, $patch, $tmp, $pos, $dat, 0, 0) }
catch {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force }
    $e = $_.Exception; while ($e.InnerException) { $e = $e.InnerException }
    $tip = ''; if ($e -is [IO.IOException]) { $tip = ' You need about 16.4 GB of free space on an NTFS or exFAT drive.' }
    Stop-With "$($e.Message).$tip"
}
if ($r[0] -ne $TREE) { Remove-Item -LiteralPath $tmp -Force; Stop-With "The finished image is not right ($($r[0])). Please report this at github.com/shadwolf-labs/macross30-ps3-en." }
if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Force }
Move-Item -LiteralPath $tmp -Destination $out
Write-Host ''; Write-Host "DONE: $OUTNAME" -ForegroundColor Green; Write-Host "MD5 $($r[1])"
