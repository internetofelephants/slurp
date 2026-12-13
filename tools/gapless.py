# Write an edit list into an AAC .m4a so players skip the encoder's padding (the silent "priming"
# samples at the start and the filler at the end) and the file loops without a gap. afconvert records
# the padding only in an iTunes tag, which Safari reads and Chrome doesn't; Chrome reads the edit list.
# usage: gapless.py in.m4a out.m4a priming valid_frames   (both numbers from `afinfo in.m4a`)
import struct, sys
src, dst, priming, valid = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
d = open(src, 'rb').read()

def boxes(buf, start, end):
    p = start
    while p < end:
        size, kind = struct.unpack('>I4s', buf[p:p + 8])
        assert size >= 8, 'large or open-ended boxes are not handled'
        yield kind, p, size
        p += size

top = {k: (p, s) for k, p, s in boxes(d, 0, len(d))}
mp, ms = top[b'moov']
inner = {k: (p, s) for k, p, s in boxes(d, mp + 8, mp + ms)}
tp, ts = inner[b'trak']
tr = {k: (p, s) for k, p, s in boxes(d, tp + 8, tp + ts)}
assert b'edts' not in tr, 'already has an edit list'
vp, vs = inner[b'mvhd']
assert d[vp + 8] == 0
movie_scale = struct.unpack('>I', d[vp + 20:vp + 24])[0]
dp, _ = tr[b'mdia']
md = {k: (p, s) for k, p, s in boxes(d, dp + 8, dp + tr[b'mdia'][1])}
hp, _ = md[b'mdhd']
assert d[hp + 8] == 0
media_scale = struct.unpack('>I', d[hp + 20:hp + 24])[0]
dur = round(valid * movie_scale / media_scale)
elst = struct.pack('>I4sII', 28, b'elst', 0, 1) + struct.pack('>IiHH', dur, priming, 1, 0)
edts = struct.pack('>I4s', 8 + len(elst), b'edts') + elst
kp, ks = tr[b'tkhd']
at = kp + ks                                  # the edit list goes right after the track header
out = bytearray(d[:at] + edts + d[at:])
add = len(edts)
out[tp:tp + 4] = struct.pack('>I', ts + add)
out[mp:mp + 4] = struct.pack('>I', ms + add)
# the movie and track durations become the audible length
out[vp + 24:vp + 28] = struct.pack('>I', dur)
assert out[kp + 8] == 0
out[kp + 28:kp + 32] = struct.pack('>I', dur)
# if the sound data sits after the index, every pointer into it moves by the inserted bytes
if top[b'mdat'][0] > mp:
    i = out.find(b'stco', mp, mp + ms + add)
    assert i > 0, 'no stco table'
    n = struct.unpack('>I', out[i + 8:i + 12])[0]
    for k in range(n):
        o = i + 12 + 4 * k
        out[o:o + 4] = struct.pack('>I', struct.unpack('>I', out[o:o + 4])[0] + add)
open(dst, 'wb').write(out)
print(f'movie scale {movie_scale}, media scale {media_scale}, edit: skip {priming}, play {valid} frames; mdat {"after" if top[b"mdat"][0] > mp else "before"} moov')
