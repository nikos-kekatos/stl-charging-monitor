import sys, struct, zlib, urllib.request
U = sys.argv[1]
def get(a, b):
    r = urllib.request.Request(U, headers={"Range": f"bytes={a}-{b}", "User-Agent": "research-client"})
    return urllib.request.urlopen(r).read()
N = 1188136932
tail = get(N - 65536, N - 1)
i = tail.rfind(b"PK\x05\x06")
cd_size, cd_off = struct.unpack("<II", tail[i+12:i+20])
cd = get(cd_off, cd_off + cd_size - 1)
ents, p = [], 0
while p < len(cd) and cd[p:p+4] == b"PK\x01\x02":
    meth, = struct.unpack("<H", cd[p+10:p+12]); csz, usz = struct.unpack("<II", cd[p+20:p+28])
    nl, el, cl = struct.unpack("<HHH", cd[p+28:p+34]); off, = struct.unpack("<I", cd[p+42:p+46])
    name = cd[p+46:p+46+nl].decode(); ents.append((name, meth, csz, usz, off)); p += 46 + nl + el + cl
if sys.argv[2] == "list":
    for e in ents: print(*e)
else:
    for want in sys.argv[2:]:
        name, meth, csz, usz, off = next(e for e in ents if e[0].endswith("/" + want))
        h = get(off, off + 29); nl, el = struct.unpack("<HH", h[26:30])
        d = get(off + 30 + nl + el, off + 30 + nl + el + csz - 1)
        if meth == 8: d = zlib.decompress(d, -15)
        open(f"{sys.argv[0].rsplit('/',2)[0]}/../data/{want}", "wb").write(d); print(want, len(d))
