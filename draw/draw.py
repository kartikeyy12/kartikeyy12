"""
Draws every image in the profile README.

    pip install numpy scipy fonttools brotli uharfbuzz
    python draw/draw.py

The page is one line that climbs from 1 Hz to visible light. Each panel is a
project, placed at the frequency it runs at, and each trace is computed from
that project's own kind of signal. Edit PANELS to change wording or add one.
"""
import io, json, math, pathlib
import numpy as np
from scipy import signal as sig
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen, decomposeQuadraticSegment
import uharfbuzz as hb

HERE = pathlib.Path(__file__).parent
OUT = HERE.parent / "assets"
W = 1000                      # every image is 1000 units wide
L, R = 60, 940                # a trace runs between these
EDGE = 14                     # where the line runs down the margin
THEMES = {                    # GitHub's own text colours, no background
    "light": dict(ink="#1f2328", soft="#59636e", faint="#afb8c1", glow=.64),
    "dark":  dict(ink="#f0f6fc", soft="#9198a1", faint="#4b535d", glow=.74),
}

# ------------------------------------------------------------------ type
_font = TTFont(HERE / "Anybody.woff2"); _font.flavor = None
_buf = io.BytesIO(); _font.save(_buf)
_face = hb.Face(_buf.getvalue()); UPM = _face.upem
_order = _font.getGlyphOrder()
_sets = {}

class Pen(BasePen):
    """Writes only M L Q Z so that two widths of a letter can be interpolated."""
    def __init__(s, gs, k, x, y): super().__init__(gs); s.k, s.x, s.y, s.o = k, x, y, []
    def p(s, q): return f"{s.x+q[0]*s.k:.1f} {s.y-q[1]*s.k:.1f}"
    def _moveTo(s, a): s.o.append("M"+s.p(a))
    def _lineTo(s, a): s.o.append("L"+s.p(a))
    def _qCurveToOne(s, a, b): s.o.append("Q"+s.p(a)+" "+s.p(b))
    def _curveToOne(s, a, b, c): s.o.append("C"+s.p(a)+" "+s.p(b)+" "+s.p(c))
    def _closePath(s): s.o.append("Z")

def shape(text, wdth, wght):
    if not text: return []
    f = hb.Font(_face); f.set_variations({"wdth": wdth, "wght": wght})
    b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(f, b, {"liga": False, "calt": False, "dlig": False})
    big = lambda g: 1.55 if g == "plus" else 1         # this font draws a very small plus
    return [(_order[i.codepoint], p.x_advance/UPM*big(_order[i.codepoint]), p.x_offset/UPM)
            for i, p in zip(b.glyph_infos, b.glyph_positions)]

def glyph(name, x, y, size, wdth, wght):
    key = (round(wdth, 2), wght)
    gs = _sets.setdefault(key, _font.getGlyphSet(location={"wdth": wdth, "wght": wght}))
    pen = Pen(gs, size/UPM, x, y); gs[name].draw(pen); return "".join(pen.o)

def text(s, x, y, size, wdth=92, wght=400, track=0.0, anchor="start"):
    g = shape(s, wdth, wght); w = sum(a+track for _, a, _ in g)*size
    x -= {"start": 0, "middle": w/2, "end": w}[anchor]
    d = ""
    for n, a, off in g:
        d += glyph(n, x+off*size, y+(.17*size if n == "plus" else 0), size*(1.55 if n == "plus" else 1), wdth, wght); x += (a+track)*size
    return d, w

def width_for(hz):
    """Long wavelength, wide letters. 1 Hz is 150, visible light is 50."""
    return float(np.clip(150 - 94*math.log10(max(hz, 1))/14.7, 56, 150))

# ------------------------------------------------------------------ lines
def poly(pts):
    pts = np.asarray(pts, float); q = np.round(pts, 1); d = np.round(np.diff(q, axis=0), 1)
    n = lambda v: ("%.1f" % v).rstrip("0").rstrip(".").replace("-0.", "-.").replace("0.", ".", 1) if abs(v) < 1 else ("%.1f" % v).rstrip("0").rstrip(".")
    n2 = lambda v: "0" if abs(v) < .05 else n(v)
    return f"M{q[0][0]:g} {q[0][1]:g}l" + " ".join(f"{n2(a)} {n2(b)}" for a, b in d)

def corner(cx, cy, r, a0, a1, n=14):
    a = np.radians(np.linspace(a0, a1, n)); return np.c_[cx+r*np.cos(a), cy+r*np.sin(a)]

def route(xs, ys, H, yc, ltr, start=False, end=True, r=34):
    """Join a trace to the margin so it carries on from the panel above into the next."""
    p = np.c_[xs, ys]
    if start:  head = np.array([[EDGE, yc]])
    else:      head = np.r_[[[EDGE, 0]], corner(EDGE+r, yc-r, r, 180, 90)]
    tail = np.r_[corner(W-EDGE-r, yc+r, r, -90, 0), [[W-EDGE, H]]] if end else np.empty((0, 2))
    full = np.r_[head, p, tail]
    if not ltr: full[:, 0] = W - full[:, 0]
    return full

def env(x, ramp=36):
    return np.clip(np.minimum(x-L, R-x)/ramp, 0, 1)**2*(3-2*np.clip(np.minimum(x-L, R-x)/ramp, 0, 1))

# ------------------------------------------------------------------ traces
# each returns: ys on xs, plus extra svg drawn behind the line
def adcs(yc, c):
    """Step response of the lead controller in Momentum-basedAttitudeControlSimulator."""
    J, wc, phi = 2e-3, 6.0, math.radians(60)
    sa = math.sqrt((1-math.sin(phi))/(1+math.sin(phi))); z, p, K = wc*sa, wc/sa, J*wc*wc/sa
    num, den = [K, K*z], np.polymul([J, 0, 0], [1, p]); den = np.polyadd(den, num)
    xs = np.linspace(L, R, 700); t = np.linspace(0, 11.5, 700)
    ref = np.select([t < .7, t < 4.3, t < 7.9], [0, 1, -.62], 0.0)
    raw = sig.lsim((num, den), ref, t)[1]
    fin = sig.lsim((np.array(num)*z, np.polymul(den, [1, z])), ref, t)[1]
    A = 52; y = lambda v: yc - A*v
    return xs, y(fin), f'<path class="f d" d="{poly(np.c_[xs, y(ref)])}"/><path class="s" d="{poly(np.c_[xs, y(raw)])}"/>'

def mains(yc, c):
    """50 Hz with a sag below 180 V, a swell above 260 V, then a drift in frequency."""
    xs = np.linspace(L, R, 1500); u = (xs-L)/(R-L)
    bump = lambda a, b: 1/(1+np.exp(-(u-a)*160)) - 1/(1+np.exp(-(u-b)*160))
    v = 230 - 85*bump(.22, .40) + 55*bump(.56, .70)
    f = 21*(1 + .55*np.clip((u-.78)/.2, 0, 1)); ph = np.cumsum(f)*2*np.pi*(u[1]-u[0])
    k = 46/230; ys = yc - v*k*np.sin(ph)*env(xs)
    lim = "".join(f'<path class="f d" d="M{L} {yc+s*V*k:.1f}H{R}"/>' for V in (180, 260) for s in (1, -1))
    return xs, ys, lim

def lockstep(yc, c):
    """Two instructions from sim/test_program.hex, run twice, with one bit flipped."""
    words = [0x00100093, 0x002081B3]; bits = [(w >> (31-i)) & 1 for w in words for i in range(32)]
    bad = 37; n = len(bits); step = (R-L-40)/n; A = 26
    def wave(b, y0):
        p = [(L+20, y0)]
        for i, v in enumerate(b):
            yy = y0 - A*v; p += [(L+20+i*step, yy), (L+20+(i+1)*step, yy)]
        return p + [(R-20, y0)]
    up, lo = yc-6, yc+46
    b2 = bits.copy(); b2[bad] ^= 1; x0 = L+20+bad*step
    m = np.array(wave(bits, up)); pts = np.r_[[[L, yc]], [[L+8, up]], m, [[R-8, up]], [[R, yc]]]
    back = f'<path class="s" d="{poly(wave(b2, lo))}"/><path class="k" d="M{x0:.1f} {up-A-9:.1f}h{step:.1f}v{lo-up+A+18:.1f}h{-step:.1f}z"/>'
    return pts[:, 0], pts[:, 1], back

def voice(yc, c):
    """A real recording from hushwave-speech-denoiser with noise added at 5 dB SNR. The first half is
    what goes in. The second half is what HushWave's own code gives back. Peaks are in voice.json."""
    v = np.array(json.loads((HERE/"voice.json").read_text())); xs = np.linspace(L, R, len(v)); mid = (L+R)/2
    return xs, yc - 62*v*env(xs, 14), f'<path class="f d" d="M{mid} {yc-66}V{yc+66}"/>'

def nfc(yc, c):
    """ISO 14443A. The reader's wake-up command (REQA, 0x26) as pauses in the carrier,
    then a card answering by loading the field at a subcarrier."""
    lsb = lambda b, n=8: [(b >> i) & 1 for i in range(n)]
    slot = []; prev = 0                                   # modified Miller: X, Y, Z
    for b in [0]+lsb(0x26, 7)+[0]:                        # start, seven bits, end
        slot.append("X" if b else ("Y" if prev else "Z")); prev = b
    slot += ["Y"]+["-"]*3
    bits = [1]
    for byte in (0x44, 0x03): d = lsb(byte); bits += d+[1-sum(d) % 2]   # odd parity
    slot += ["1" if b else "0" for b in bits]+["-"]
    n = len(slot); xs = np.linspace(L, R, n*48); u = (xs-L)/(R-L)*n; k = np.minimum(u.astype(int), n-1); f = u-k
    amp = np.empty_like(xs)
    for i, (kk, ff) in enumerate(zip(k, f)):
        t = slot[kk]; a = .78
        if t == "Z" and ff < .3 or t == "X" and .5 <= ff < .8: a = .04
        if t == "1" and ff < .5 or t == "0" and ff >= .5: a = 1.0 if (ff*8) % 1 < .5 else .5
        amp[i] = a
    return xs, yc - 50*amp*np.sin(2*np.pi*u*3)*env(xs, 14), ""

HELLO = [int(b) for ch in "hello" for b in f"{ord(ch):08b}"]
def gfsk(yc, c):
    """Gaussian frequency shift keying, BT 0.5. Loose is 0, tight is 1: hello."""
    n, sps = len(HELLO), 40; nrz = np.repeat(np.array(HELLO)*2.-1, sps)
    tt = np.arange(-2*sps, 2*sps+1)/sps; s = math.sqrt(math.log(2))/(2*math.pi*.5)
    g = np.exp(-tt**2/(2*s*s)); g /= g.sum(); m = np.convolve(np.pad(nrz, 2*sps, "edge"), g, "valid")
    xs = np.linspace(L, R, n*sps); f = 2 + m
    return xs, yc - 44*np.sin(2*np.pi*np.cumsum(f)/sps)*env(xs, 14), ""

def csi(yc, c):
    """52 WiFi subcarriers. Someone walks across the link and each one fades differently."""
    xs = np.linspace(L, R, 230); u = (xs-L)/(R-L); lines = []
    spread = np.clip(np.minimum(u, 1-u)/.2, 0, 1); spread = spread**2*(3-2*spread)
    body = np.exp(-((u-.52)/.17)**2); d = np.sqrt(.12+(3.4*(u-.52))**2)
    for k in range(52):
        q = (k-25.5)/26
        ph = 2*np.pi*(d*5.2 + q*d*1.9 + .35*np.sin(3*q))
        fade = np.abs(1+.75*body*np.exp(1j*ph)) - 1
        still = .10*np.sin(9*q+1)
        lines.append(yc + spread*(q*88 - 40*fade*(1-.35*q*q) - 14*still))
    return xs, lines, ""

def spectral(nm, light=.70, chroma=.165):
    """Hue by wavelength, 700 nm red to 380 nm violet, at one even lightness (OKLCH)."""
    h = math.radians(np.interp(nm, [380, 440, 480, 520, 570, 600, 640, 700], [312, 278, 238, 155, 100, 62, 34, 18]))
    a, b = chroma*math.cos(h), chroma*math.sin(h)
    l, m, k = [(light+p*a+q*b)**3 for p, q in ((.3963, .2158), (-.1056, -.0639), (-.0895, -1.2915))]
    rgb = (4.0767*l-3.3077*m+.2310*k, -1.2684*l+2.6098*m-.3413*k, -.0042*l-.7034*m+1.7076*k)
    v = [max(0, min(1, x)) for x in rgb]; v = [12.92*x if x < .0031 else 1.055*x**(1/2.4)-.055 for x in v]
    return "#%02x%02x%02x" % tuple(round(255*x) for x in v)

# ------------------------------------------------------------------ page
TOTAL = 26.0                  # seconds for one pulse to travel the whole page
def style(c, slot=None):
    s = f"""path,circle{{fill:none;stroke-linejoin:round;stroke-linecap:round}}
.t{{fill:{c['ink']}}}.u{{fill:{c['soft']}}}.l{{stroke:{c['ink']};stroke-width:2.2}}.m{{stroke:{c['ink']};stroke-width:1.1;opacity:.72}}
.s{{stroke:{c['soft']};stroke-width:1.5}}.f{{stroke:{c['faint']};stroke-width:1.5}}.d{{stroke-dasharray:2 7}}
.o{{stroke:{c['soft']};stroke-width:1.5}}.k{{stroke:{c['ink']};stroke-width:1.5;fill:{c['ink']};fill-opacity:.16}}
.n{{display:none}}@media(max-width:480px){{.w{{display:none}}.n{{display:inline}}.l{{stroke-width:3.4}}.m{{stroke-width:1.5}}.s,.o,.f{{stroke-width:2.4}}}}"""
    if slot:
        a, b = slot[0]/TOTAL*100, slot[1]/TOTAL*100
        s += f"""
.p{{stroke:{c['ink']};stroke-width:6;stroke-dasharray:.05 2;stroke-dashoffset:.06;animation:go {TOTAL}s linear infinite}}
.p.thin{{stroke-width:2.6}}
@keyframes go{{0%,{a:.2f}%{{stroke-dashoffset:.06}}{b:.2f}%,100%{{stroke-dashoffset:-1.01}}}}
@media(prefers-reduced-motion:reduce){{.p,.move{{display:none}}.still{{display:inline!important}}}}"""
    return f"<style>{s}</style>"

def svg(name, H, body, css, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">'
            f'<title>{label}</title>{css}{body}</svg>')

def words(p):
    """Two layouts in one file. The narrow one appears when the image is shown under 480 px."""
    fw = width_for(p["hz"]); o = '<g class="w">'
    for i, s in enumerate(p.get("freq2", [p["freq"]])):
        o += f'<path class="t" d="{text(s, 58, 80+44*i, 46 if "freq2" not in p else 38, fw, 430, track=.012)[0]}"/>'
    o += f'<path class="t" d="{text(p["name"], 340, 66, 29, 100, 620)[0]}"/>'
    for i, s in enumerate(p["wide"]): o += f'<path class="u" d="{text(s, 340, 99+30*i, 22.5, 94, 400)[0]}"/>'
    o += '</g><g class="n">'
    d, w = text(p["freq"], 58, 62, 50, fw*.92, 480); o += f'<path class="t" d="{d}"/>'
    o += f'<path class="t" d="{text(p["name"], 58+w+30, 62, 42, 84, 660)[0]}"/>'
    for i, s in enumerate(p["thin"]): o += f'<path class="u" d="{text(s, 58, 112+44*i, 37, 84, 440)[0]}"/>'
    return o + '</g>'

PANELS = [
 dict(id="adcs", hz=.95, freq="0.95 Hz", name="CubeSat attitude control", H=300, yc=226, fn=adcs,
      wide=["Points a small satellite by spinning a wheel inside it.", "Designed, 3D printed and running on a bearing."],
      thin=["Points a small satellite by spinning a", "wheel inside it. 3D printed and running."]),
 dict(id="aqsense", hz=50, freq="50 Hz", name="AQSense", H=312, yc=230, fn=mains,
      wide=["Watches the mains for sags, surges and drift using only", "analog chips. No microcontroller. Simulated in LTspice."],
      thin=["Watches the mains for sags, surges and", "drift. All analog, simulated in LTspice."]),
 dict(id="hushwave", hz=16e3, freq="16 kHz", name="HushWave", H=312, yc=226, fn=voice,
      wide=["Takes steady noise out of speech, live on an ESP32-S3.", "Noisy on the left, after HushWave on the right."],
      thin=["Takes steady noise out of speech, live", "on an ESP32-S3. Before, then after."]),
 dict(id="gap", hz=5e5, freq="30 kHz to 10 MHz", freq2=["30 kHz to", "10 MHz"], name="Nothing here yet", H=240, yc=184, fn=None,
      wide=["If you have a problem that lives in this band,", "or in any other, email me."],
      thin=["If you have a problem that lives in this", "band, or in any other, email me."]),
 dict(id="campustap", hz=13.56e6, freq="13.56 MHz", name="campus-tap", H=300, yc=216, fn=nfc,
      wide=["One NFC card for attendance, meals and payments.", "The server is tested. The card reader is next."],
      thin=["One NFC card for attendance, meals and", "payments. Server tested, reader next."]),
 dict(id="riscv", hz=27e6, freq="27 MHz", name="Lockstep RISC-V cores", H=310, yc=214, fn=lockstep,
      wide=["Two cores run the same program and compare answers", "every cycle. Here, the second one gets a bit wrong."],
      thin=["Two cores compare answers every cycle.", "Here, the second one gets a bit wrong."]),
 dict(id="walkie", hz=2.4e9, freq="2.4 GHz", name="GFSK walkie-talkie", H=300, yc=216, fn=gfsk,
      wide=["Voice over a digital radio, modeled in MATLAB first and", "then built. Loose waves are 0, tight waves are 1."],
      thin=["Voice over a digital radio. In the trace,", "loose waves are 0 and tight waves are 1."]),
 dict(id="wraith", hz=2.462e9, freq="2.46 GHz", name="Wraith", H=400, yc=278, fn=csi,
      wide=["Finds a person in a room by how they disturb the WiFi.", "In progress, tested on synthetic data so far."],
      thin=["Finds a person in a room by how they", "disturb the WiFi. In progress."]),
 dict(id="light", hz=5e14, freq="500 THz", name="Photography", H=470, yc=300, fn="light",
      wide=["The only band on this page you can see,", "so I take pictures of it."],
      thin=["The only band on this page you can see,", "so I take pictures of it."]),
]
LABEL = {p["id"]: f'{p["freq"]}. {p["name"]+". " if p["name"] else ""}{" ".join(p["wide"])}' for p in PANELS}

def light(yc, H, c):
    n = 56; out = []; pulses = []
    head = np.r_[[[EDGE, 0]], corner(EDGE+34, yc-34, 34, 180, 90), [[150, yc]]]
    for k in range(n):
        q = k/(n-1); nm = 700 - 300*q; lam = nm/700*74
        xs = np.arange(150, W+12, 2.6); u = (xs-150)/(W-150)
        open_ = np.clip(u/.85, 0, 1)**1.7
        y = yc + (q-.5)*250*open_ + 40*np.clip(u/.3, 0, 1)**1.5*np.sin(2*np.pi*(xs-150)/lam)
        d = poly(np.c_[xs, y]); col = spectral(nm, c["glow"])
        out.append(f'<path d="{d}" stroke="{col}" stroke-width="1.7" opacity=".85"/>')
        if k % 5 == 0: pulses.append(f'<path class="p" style="stroke:{col};stroke-width:5" pathLength="1" d="{d}"/>')
    h = poly(head)
    return "".join(out)+"".join(pulses)+f'<path class="l" d="{h}"/>'

def build():
    OUT.mkdir(exist_ok=True)
    slot = TOTAL*.9/len(PANELS)
    for i, p in enumerate(PANELS):
        ltr, H, yc = i % 2 == 0, p["H"], p["yc"]
        for th, c in THEMES.items():
            css = style(c, (i*slot, (i+1)*slot)); body = words(p)
            if p["fn"] == "light": body += light(yc, H, c)
            elif p["fn"] is None:
                a = route([L, R], [yc, yc], H, yc, ltr); d = poly(a)
                body += f'<path class="l" style="stroke-dasharray:.1 11" d="{d}"/>'
            elif p["fn"] is csi:
                xs, ls, _ = csi(yc, c)
                r0 = route(xs, ls[0]*0+yc, H, yc, ltr)
                flip = (lambda x: x) if ltr else (lambda x: W-x)
                for k, y in enumerate(ls):
                    d = poly(np.c_[flip(xs), y]); body += f'<path class="m" d="{d}"/>'
                    if k % 4 == 1: body += f'<path class="p thin" pathLength="1" d="{d}"/>'
                j = len(r0)-len(xs)-15
                body += f'<path class="l" d="{poly(r0[:j+1])}"/><path class="l" d="{poly(r0[-16:])}"/>'
            else:
                xs, ys, back = p["fn"](yc, c)
                a = route(xs, ys, H, yc, ltr, start=(i == 0))
                if back and not ltr: back = f'<g transform="matrix(-1 0 0 1 {W} 0)">{back}</g>'
                d = poly(a); body += back + f'<path class="l" d="{d}"/><path class="p" pathLength="1" d="{d}"/>'
                if i == 0: body += f'<circle cx="{EDGE}" cy="{yc}" r="7" style="fill:{c["ink"]}"/>'
            (OUT/f'{p["id"]}-{th}.svg').write_text(svg(p["id"], H, body, css, LABEL[p["id"]]))
    hero()

# ------------------------------------------------------------------ name
NAME = "Kartikey Tiwari"; X0, X1 = 14, 986; DEC = 15
def fx(hz): return X0 + (X1-X0)*math.log10(hz)/DEC
KERN = {("K", "a"): -.035, ("T", "i"): -.03, ("y", " "): -.03}

def name_layout(size, wd, wt=440):
    x, out = 0, []
    for i, ch in enumerate(NAME):
        g, a, _ = shape(ch, wd[i] if ch != " " else 100, wt)[0]; out.append((g, x)); x += (a + .028*(150-wd[i])/100 + KERN.get((ch, NAME[i+1] if i+1 < len(NAME) else ""), 0))*size
    return out, x

def hero():
    n = len(NAME); base = np.array([150-100*(i/(n-1))**.9 for i in range(n)])
    vis = fx(4.0e14), fx(7.9e14)                       # visible light, to scale
    left_pad = lambda s: .075*s
    # size the name so the last letter lands exactly on visible light
    def span(size, wd):
        lay, _ = name_layout(size, wd); a = shape("i", wd[-1], 440)[0][1]*size
        return lay[-1][1] + a/2
    target = (vis[0]+vis[1])/2 - X0
    lo, hi = 60, 220
    for _ in range(40):
        mid = (lo+hi)/2; lo, hi = (mid, hi) if span(mid, base)-left_pad(mid) < target else (lo, mid)
    size = lo; yb = 150
    def frame(wd):
        a, b = -40., 40.                               # keep the total length fixed
        for _ in range(30):
            m = (a+b)/2; w = np.clip(wd+m, 50, 150); w[-1] = 50
            a, b = (m, b) if span(size, w)-left_pad(size) < target else (a, m)
        lay, _ = name_layout(size, w)
        return [glyph(g, X0-left_pad(size)+x, yb, size, float(w[i]), 440) for i, (g, x) in enumerate(lay)]
    frames = []; K = 25                                # a pressure wave runs through the name
    for k in range(K):
        t = k/(K-1); c0 = -3 + t*(n+5); amp = 62*math.sin(math.pi*t)**.6 if 0 < t < 1 else 0
        frames.append(frame(base - amp*np.exp(-((np.arange(n)-c0)/2.1)**2)))
    still = frames[0]
    times = ";".join(["0"]+[f"{.35+.4*k/(K-1):.4f}" for k in range(K)]+["1"])
    grad = '<linearGradient id="v" gradientUnits="userSpaceOnUse" x1="%.1f" x2="%.1f" y1="0" y2="0">%s</linearGradient>' % (
        vis[0], vis[1],
        "".join(f'<stop offset="{j/14:.3f}" stop-color="{spectral(3e17/(10**(math.log10(4e14)+j/14*math.log10(7.9/4))))}"/>' for j in range(15)))
    yr = 218
    for th, c in THEMES.items():
        b = f"<defs>{grad}</defs>"
        b += f'<g class="still" style="display:none">' + "".join(f'<path class="t" d="{d}"/>' for d in still[:-1] if d) + "</g>"
        b += '<g class="move">'
        for i in range(n-1):
            if not still[i]: continue
            vals = ";".join([still[i]]+[f[i] for f in frames]+[still[i]])
            b += f'<path class="t" d="{still[i]}"><animate attributeName="d" dur="11s" repeatCount="indefinite" keyTimes="{times}" values="{vals}"/></path>'
        b += "</g>" + f'<path d="{still[-1]}" style="fill:url(#v)"/>'
        b += f'<path class="l" d="M{X0} {yr}H{X1}"/>'
        for e in range(DEC+1):
            x = fx(10**e); big = e % 3 == 0
            b += f'<path class="{"l" if big else "s"}" d="M{x:.1f} {yr}v{13 if big else 7}"/>'
            if big:
                lab = {0: "1 Hz", 3: "1 kHz", 6: "1 MHz", 9: "1 GHz", 12: "1 THz", 15: "1 PHz"}[e]
                an = "start" if e == 0 else "end" if e == 15 else "middle"; xx = x-1 if e == 0 else x+1 if e == 15 else x
                b += f'<path class="u w" d="{text(lab, xx, yr+38, 20, max(72, width_for(10**e)*.9), 420, anchor=an)[0]}"/>'
                if e in (0, 6, 12): b += f'<path class="u n" d="{text(lab, xx, yr+50, 33, max(66, min(100, width_for(10**e)*.8)), 460, anchor=an)[0]}"/>'
        b += f'<path d="M{vis[0]:.1f} {yr-17}h{vis[1]-vis[0]:.1f}v17h{vis[0]-vis[1]:.1f}z" style="fill:url(#v)"/>'
        for p in PANELS:
            if p["fn"] and p["fn"] != "light":
                b += f'<circle cx="{max(fx(p["hz"]), X0):.1f}" cy="{yr}" r="6" style="fill:{c["ink"]}"/>'
        css = style(c, (0, 1))
        (OUT/f"name-{th}.svg").write_text(svg("name", 275, b, css, "Kartikey Tiwari, written across the spectrum from 1 Hz to visible light"))

if __name__ == "__main__":
    build()
    for f in sorted(OUT.glob("*-light.svg")): print(f"{f.name:24s}{f.stat().st_size/1024:7.1f} KB")
