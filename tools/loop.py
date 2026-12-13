# Cut a self-looping file: keep a..b s of the recording, and blend its last `x` s into its first `x` s
# (equal power), so the end of the file runs straight on into its start.
import sys, wave, array, math
src, dst, a, b, x = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
w = wave.open(src, 'rb'); ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
assert sw == 2
d = array.array('h'); d.frombytes(w.readframes(n)); w.close()
A, B, X = int(a * sr), int(b * sr), int(x * sr)
out = array.array('h', d[A * ch:(B - X) * ch])          # a .. b-x, whose first x s get the tail mixed in
tail = d[(B - X) * ch:B * ch]
peak = 0
for i in range(X):
    t = i / (X - 1) * math.pi / 2
    up, down = math.sin(t), math.cos(t)
    for c in range(ch):
        k = i * ch + c
        v = out[k] * up + tail[k] * down
        peak = max(peak, abs(v))
        out[k] = int(max(-32768, min(32767, round(v))))
o = wave.open(dst, 'wb'); o.setnchannels(ch); o.setsampwidth(2); o.setframerate(sr); o.writeframes(out.tobytes()); o.close()
rms = math.sqrt(sum(v * v for v in out[::97]) / len(out[::97])) / 32768
print(f'{ch} ch {sr} Hz, in {n / sr:.2f} s, out {len(out) / ch / sr:.2f} s, crossfade peak {peak / 32768:.3f}, rms {rms:.4f}, file peak {max(abs(min(out)), max(out)) / 32768:.3f}')
