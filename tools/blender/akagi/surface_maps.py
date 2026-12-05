"""Paint, timber and roughness maps registered in ship-local metres.

Generates 4-band ship-local surface atlases (starboard, port, steel/linoleum deck,
wooden deck) plus a tileable 1024x1024 dual-channel micro-grain bump texture.
Works with NumPy + Pillow, or falls back to pure NumPy + stdlib PNG + cwebp.
"""
from pathlib import Path
import json
import shutil
import struct
import subprocess
import sys
import zlib
import numpy as np

try:
    from PIL import Image
except ImportError:
    Image = None

# Length and full mapping width (including side galleries), lower and upper clip heights.
SHIPS = {
    'ship': (264, 46, -9, 33), 'haruna': (225, 34, -9, 40),
    'arashi': (121, 13, -5, 28), 'nowaki': (121, 13, -5, 28),
    'northampton': (186, 22, -8, 40), 'hammann': (109, 13, -5, 28), 'sub': (119, 16, -6, 17),
    'yorktown': (255, 36, -9, 43),
}
KINDS = {
    'wood': ['Hinoki ', 'Haruna | wood', 'Sub • damp teak', 'Timber • worn ash', 'CV5 Deck ', 'CV5 Wood'],
    'mark': ['Scuffed deck paint', 'Weathered red', 'CV5 Worn line'],
    'funnel': ['Funnel •', 'CV5 Smoke lip', 'CV5 Soot'],
    'deck': ['Fleet | non-skid', 'Haruna | linoleum', 'Sub • weather deck', 'Haruna | board joint',
             'CV5 Weather deck'],
    'steel': ['Antifouling', 'Boot topping', 'Shell • streaked', 'Rolled plate', 'Hull grey', 'Pale steel', 'Shadow steel',
              'Steel • weathered', 'Steel • recess', 'Haruna | bottom', 'Haruna | boot', 'Haruna | steel', 'Haruna | upperworks',
              'Haruna | edge', 'Haruna | shadow', 'Fleet | blue-grey hull', 'Fleet | haze-grey', 'MS12 |',
              'Sub • fairwater', 'Sub • casing paint', 'Sub • graphite shell', 'Sub • worn upper', 'Sub • lap joint',
              'Sub • edge metal', 'Sub • mast steel', 'Wet casing',
              'CV5 Plating', 'CV5 Shell patch', 'CV5 Boot', 'CV5 Bottom', 'CV5 Salt', 'CV5 Worn grey',
              'CV5 Vertical blue', 'CV5 Upper haze', 'CV5 Shadow steel', 'CV5 Frame grey'],
}


def _resize_smooth(grid, shape):
    """Smooth separable cubic-hermite upsample without external image deps."""
    h, w = shape
    gh, gw = grid.shape
    ys = np.linspace(0, gh - 1, h, dtype=np.float32)
    xs = np.linspace(0, gw - 1, w, dtype=np.float32)
    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    y1 = np.minimum(y0 + 1, gh - 1)
    x1 = np.minimum(x0 + 1, gw - 1)
    fy = ys - y0
    fx = xs - x0
    fy = fy * fy * (3.0 - 2.0 * fy)
    fx = fx * fx * (3.0 - 2.0 * fx)
    top = grid[y0][:, x0] * (1.0 - fx) + grid[y0][:, x1] * fx
    bot = grid[y1][:, x0] * (1.0 - fx) + grid[y1][:, x1] * fx
    return top * (1.0 - fy[:, None]) + bot * fy[:, None]


def _write_png(path, arr):
    """Write an RGB or RGBA uint8 array to PNG using stdlib zlib."""
    h, w, ch = arr.shape
    color_type = 6 if ch == 4 else 2
    raw = b''.join(b'\x00' + arr[y].tobytes() for y in range(h))

    def chunk(tag, data):
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack('>I4s', len(data), tag) + data + struct.pack('>I', crc)

    ihdr = struct.pack('>IIBBBBB', w, h, 8, color_type, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b'')
    path.write_bytes(png)


def _save_image(path, arr, quality=94):
    arr = np.ascontiguousarray(arr, dtype=np.uint8)
    if Image is not None:
        im = Image.fromarray(arr)
        if path.suffix.lower() == '.webp':
            im.save(path, lossless=False, quality=quality, method=5, exact=True)
        else:
            im.save(path)
        return
    if path.suffix.lower() == '.png':
        _write_png(path, arr)
        return
    cwebp = shutil.which('cwebp')
    if not cwebp:
        raise RuntimeError('Neither Pillow nor cwebp is available to write ' + str(path))
    tmp = path.with_suffix('.tmp.png')
    try:
        _write_png(tmp, arr)
        subprocess.run([cwebp, '-quiet', '-q', str(quality), '-m', '5', '-exact', str(tmp), '-o', str(path)], check=True)
    finally:
        tmp.unlink(missing_ok=True)


def noise(rng, shape, cells):
    h, w = shape
    gh = max(2, int(cells[1]))
    gw = max(2, int(cells[0]))
    if Image is not None:
        tile = rng.integers(0, 256, (gh, gw), dtype=np.uint8)
        im = Image.fromarray(tile).resize((w, h), Image.Resampling.BICUBIC)
        return np.asarray(im, dtype='f') / 255.0
    tile = rng.random((gh, gw), dtype=np.float32)
    return _resize_smooth(tile, shape)


def field(rng, shape, length, height, sx, sy):
    return noise(rng, shape, (length / sx, height / sy))


def tint(rgb, color, mask):
    m = np.clip(mask, 0, 1)[..., None]
    rgb *= 1.0 - m
    rgb += np.array(color, 'f') * m


def pack(rgb, rough):
    return np.dstack((np.clip(rgb * 0.5, 0, 1), np.clip(rough, 0.16, 0.98))) * 255.0


def ports(key):
    if key == 'ship':
        for h in (3.9, 6.15):
            for i in range(-119, 119, 3):
                x = i + (0.75 if h < 5 else 0)
                if h < 5 and (abs(x) > 106 or (int(x) + 122) % 21 < 5):
                    continue
                yield x, h - 0.17, 1.0
        # Anchor hawsepipe and deck-edge gallery scuppers.
        yield 119.65, 6.82, 3.1
        for x in range(-116, 118, 9):
            yield x, 19.8, 0.92
    elif key == 'haruna':
        for i in range(-97, 101, 3):
            z = np.interp(i, [-110, -60, -32, 0, 27, 48, 68, 84, 99, 111],
                          [5., 5.55, 5.7, 6.15, 6.4, 7.1, 8.1, 9.05, 9.85, 10.38])
            yield i, z - 1.41, 1.0
        yield 102.0, 9.3, 2.4
        yield 96.5, 8.9, 1.8
    elif key == 'yorktown':
        for x in range(-99, 99, 3):
            if 64 < x < 85 or -84 < x < -64:
                continue
            yield x, 6.32 + 0.34 * (x / 100) ** 2, 0.85
        for x in (113., 117.):
            yield x, 8.28 + (x - 113) * 0.23, 1.9
        # Gallery / catwalk scupper drains below the flight deck overhang.
        for x in range(-112, 114, 8):
            yield x, 15.65, 0.78
    elif key == 'sub':
        for x in (-24., -11.5, -4.0, 1.75, 8.5, 19., 35.):
            yield x, 2.45, 0.75
        # Free-flooding limber slots along the upper floodable casing.
        for x in range(-38, 48, 3):
            yield x + 0.4, 4.15, 0.65
    else:
        length, step, aft, bow = {'northampton': (182.96, -0.14, 5.4, 8.8),
                                  'hammann': (106.15, 0.105, 3.32, 5.72)}.get(key, (118.5, 0.145, 3.3, 5.75))
        for i in range(int(-length * 0.45), int(length * 0.46), 3):
            x = i + 0.27
            t = x / length
            if abs(t - step) < 0.03:
                continue
            z = aft + 0.85 * max(0, 2 * t) ** 2 + np.interp(t, [step - 0.027, step, 0.5],
                                                            [0, bow - aft - 0.22, bow - aft + 0.38])
            yield x, z - 0.95, 1.0
        yield length * 0.435, bow - 0.7, 2.1


def runoff(field_, x, z, x0, z0, width, length, strength, drift):
    # A soft outer wash and a narrow, discontinuous core share the same origin.
    sl = np.flatnonzero(np.abs(x[0] - x0) < width * 5.2 + 0.95)
    if not len(sl):
        return
    a, b = sl[0], sl[-1] + 1
    fall = z0 - z
    age = np.maximum(fall, 0) / length
    dx = x[:, a:b] - x0 - drift * np.sin(np.minimum(age, 3.0) * 1.24)
    edge = np.clip(fall * 12.0 + 0.50, 0, 1)
    taper = np.maximum(0.16, 1.0 - 0.43 * age)
    core = np.exp(-np.minimum((dx / (width * taper)) ** 2, 48))
    spread = np.exp(-np.minimum((dx / (width * 2.8 + 0.06)) ** 2, 48))
    mark = strength * edge * np.exp(-age * 1.30) * (0.72 * core + 0.28 * spread)
    field_[:, a:b] = np.maximum(field_[:, a:b], mark)


def sides(key, rng, shape, sign):
    L, B, lo, hi = SHIPS[key]
    h, w = shape
    x = ((np.arange(w, dtype='f') + 0.5) / w - 0.5)[None, :] * L
    z = lo + (np.arange(h, dtype='f')[:, None] + 0.5) * (hi - lo) / h

    def f(sx, sy):
        return field(rng, shape, L, hi - lo, sx, sy)

    big = f(7.2, 2.8)
    med = f(2.4, 1.35)
    wash = f(0.54, 2.3)
    fine = f(0.12, 0.13)
    sub = key == 'sub'
    small_ship = key in ('arashi', 'nowaki', 'hammann', 'sub')

    # 1. Staggered hull shell strakes with lapped bevel highlight/shadow & transverse frame oil-canning.
    plate_w = 4.9 if small_ship else 6.4
    plate_h = 1.18 if small_ship else 1.48
    row = np.floor((z + 0.17) / plate_h)
    sx = (x + row * (plate_w * 0.41)) / plate_w
    sz = (z + 0.17) / plate_h
    plate = 0.5 + 0.5 * np.sin(np.floor(sx) * 36.71 + row * 25.43 + sign * 2.71)
    v_joint = np.exp(-(np.abs((sx + 0.5) % 1.0 - 0.5) * plate_w / 0.042) ** 2)
    h_frac = (sz + 0.5) % 1.0 - 0.5
    # Lapped/welded strake: narrow dark shadow below the lap, crisp bright highlight along its upper lip.
    h_shadow = np.exp(-((h_frac * plate_h + 0.028) / 0.044) ** 2)
    h_lip = np.exp(-((h_frac * plate_h - 0.036) / 0.034) ** 2)
    seam = np.maximum(v_joint, h_shadow)

    # Transverse structural hull frame oil-canning (subtle scalloped bays between vertical ribs).
    frame_pitch = 1.05 if small_ship else 1.32
    frame_phase = ((x / frame_pitch) % 1.0) * 2.0 * np.pi
    oilcan_mask = np.clip((z + 1.2) / 2.2, 0, 1) * np.clip((14.5 - z) / 4.5, 0, 1)
    oilcan = np.cos(frame_phase) * (0.022 + 0.030 * med) * oilcan_mask

    # 2. Superstructure / island / funnel bulkhead panels above the main hull (prevents flat smooth islands!).
    panel_w = 3.2 if small_ship else 3.85
    panel_h = 2.05
    u_row = np.floor(z / panel_h)
    ux = (x + u_row * 1.45) / panel_w
    uz = z / panel_h
    u_plate = 0.5 + 0.5 * np.sin(np.floor(ux) * 41.13 + u_row * 19.87 + sign * 4.19)
    u_seam = np.maximum(
        np.exp(-(np.abs((ux + 0.5) % 1.0 - 0.5) * panel_w / 0.038) ** 2),
        np.exp(-(np.abs((uz + 0.5) % 1.0 - 0.5) * panel_h / 0.035) ** 2),
    )
    plate_zone = np.clip((13.5 - z) / 3.8, 0, 1)
    upper_zone = 1.0 - plate_zone

    # Sun-bleaching and vertical rain-wash modulation on upperworks and islands.
    sun_fade = np.clip((z - 12.0) / max(8.0, hi - 12.0), 0, 1) * (0.045 + 0.045 * big)

    value = (
        0.92 + 0.30 * (big - 0.5) + 0.14 * (med - 0.5) + 0.16 * (wash - 0.5) + 0.075 * (fine - 0.5)
        + plate_zone * (0.125 * (plate - 0.5) - 0.145 * seam + 0.068 * h_lip)
        + upper_zone * (0.082 * (u_plate - 0.5) - 0.095 * u_seam + sun_fade)
        + oilcan
    )

    # Patchy shipyard touch-up paint on individual plates (both hull and superstructure).
    repair = np.maximum(plate - 0.83, 0) * plate_zone * (0.55 + 0.45 * big)
    u_repair = np.maximum(u_plate - 0.86, 0) * upper_zone * (0.50 + 0.50 * med)
    value += repair * 0.28 + u_repair * 0.20

    # Under-overhang occlusion bands below major deck ledges/gallery lips.
    ledge_levels = {
        'ship': (7.75, 13.25, 19.45, 21.75, 24.15, 26.48),
        'yorktown': (8.6, 15.85, 20.87, 23.13, 24.89, 25.64, 27.60),
        'haruna': (6.2, 8.75, 10.9, 14.0, 17.4, 20.9, 24.1, 27.55, 30.8, 33.9),
        'northampton': (8.8, 11.6, 14.8, 17.8),
        'arashi': (5.7, 7.9, 10.0),
        'nowaki': (5.7, 7.9, 10.0),
        'hammann': (5.7, 7.9, 10.0),
        'sub': (5.05,),
    }.get(key, ())
    if ledge_levels:
        shadow_band = np.zeros(shape, 'f')
        for lz in ledge_levels:
            below = lz - z
            band = np.clip(below * 9.0, 0, 1) * np.exp(-np.maximum(below, 0) / 0.42) * (z < lz + 0.04)
            shadow_band = np.maximum(shadow_band, band)
        value *= 1.0 - shadow_band * (0.14 + 0.08 * wash)

    rgb = np.repeat(value[..., None], 3, axis=2)

    # 3. Realistic two-tone rust & drainage tears (dark burnt-umber core + iron-oxide sienna tail).
    rust = np.zeros(shape, 'f')
    grime = np.zeros(shape, 'f')
    for xx, zz, weight in ports(key):
        if weight < 1.5 and rng.random() < 0.36:
            continue
        w_run = rng.uniform(0.065, 0.175) * weight
        l_run = rng.uniform(0.75, 2.85) * weight
        s_run = rng.uniform(0.62, 1.0)
        d_run = rng.uniform(-0.22, 0.15)
        runoff(rust, x, z, xx, zz, w_run, l_run, s_run, d_run)
        if weight >= 1.5:
            # Heavy hawsepipe & anchor-pocket dark chain scour + rust wash.
            runoff(grime, x, z, xx, zz + 0.15, w_run * 1.15, l_run * 0.85, 0.65, d_run * 0.5)

    if key == 'ship':
        # Drainage below modeled hangar louvres and the foot of each watertight door.
        for start, end, level in [(-96, 97, 7.75), (-88, 87, 13.25)]:
            for xx in range(start, end, 4):
                vent = xx % 3 != 0
                center = xx + (1.3 if vent else 1.2)
                sill = level + (1.71 if vent else 0.12)
                for side in (-1, 1):
                    runoff(rust, x, z, center + side * (0.75 if vent else 0.63), sill,
                           rng.uniform(0.052, 0.115), rng.uniform(0.55, 1.6), rng.uniform(0.38, 0.74), rng.uniform(-0.08, 0.08))
                dx = np.abs(x - center)
                inlet = np.clip((0.96 - dx) * 5, 0, 1) * np.clip((sill - z) * 16, 0, 1) * np.exp(-np.maximum(sill - z, 0) / 0.45)
                rgb *= 1.0 - (inlet * (0.14 + 0.20 * wash))[..., None]
    elif key == 'yorktown':
        # Vertical weathering streaks below Yorktown's island bridge windows, doors and deck overhangs.
        for xx in np.linspace(-15, 31, 19):
            if rng.random() < 0.35:
                continue
            sill = rng.choice([20.8, 23.1, 24.9, 25.8, 27.6])
            runoff(grime, x, z, xx, sill, rng.uniform(0.06, 0.14), rng.uniform(0.65, 2.1), rng.uniform(0.28, 0.62), rng.uniform(-0.08, 0.08))
            runoff(rust, x, z, xx + rng.uniform(-0.2, 0.2), sill, rng.uniform(0.04, 0.09), rng.uniform(0.45, 1.3), rng.uniform(0.22, 0.52), rng.uniform(-0.06, 0.06))

    # Small corrosion blooms along plate joints and deckhouse corners.
    for _ in range(round(L * (0.36 if sub else 0.72))):
        start = rng.choice([1.48, 3.0, 4.55, 6.05, 7.6, 9.9, 13.25, 16.5, 18.6, 22.8, 25.5])
        if start > hi - 1.5:
            start = rng.uniform(1.5, max(2.5, hi - 2.0))
        xx = rng.uniform(-0.46, 0.46) * L
        runoff(rust, x, z, xx, start, rng.uniform(0.048, 0.16), rng.uniform(0.42, 1.85), rng.uniform(0.22, 0.68), rng.uniform(-0.12, 0.11))

    rust *= 0.58 + 0.46 * wash + 0.22 * fine
    rust += plate_zone * seam * np.clip((wash + 0.28 * fine - 0.68) * 2.5, 0, 0.48)
    rust += upper_zone * u_seam * np.clip((wash + 0.24 * fine - 0.76) * 2.0, 0, 0.24)
    if sub:
        rust *= 0.32
    elif key == 'yorktown':
        rust *= 0.78

    # Two-tone rust: outer iron-oxide sienna + concentrated dark burnt-umber core.
    tint(rgb, (1.14, 0.48, 0.26), rust * 0.82)
    rust_core = np.clip((rust - 0.38) * 1.75, 0, 1)
    tint(rgb, (0.56, 0.25, 0.14), rust_core * 0.74)
    tint(rgb, (0.44, 0.47, 0.49), grime * (0.42 + 0.30 * wash))

    # 4. Multi-layered waterline: bow-wave swell, wet film, marine algae/scum, chalky salt crust & paint scour.
    bow_flare = np.clip((x / L - 0.22) / 0.28, 0, 1)
    tide = 0.54 + 0.15 * np.sin(x * 0.089 + sign) + 0.22 * (f(1.75, 3.7) - 0.5) + (0.0 if sub else 0.42 * bow_flare)
    far = z - tide
    wet = np.clip((0.64 - far) / 0.82, 0, 1)
    if sub:
        wet = wet * 0.56 + 0.42

    # Dried white salt crust above wet fringe, stronger in the bow-spray zone.
    salt = (
        np.exp(-((far - 0.42) / 0.44) ** 2) * (0.30 + 0.78 * wash)
        + (0.16 + 0.24 * bow_flare) * np.exp(-((far - 1.15) / (0.95 + 0.45 * bow_flare)) ** 2) * (0.45 + 0.55 * big)
    )
    tint(rgb, (1.46, 1.48, 1.40), salt * (0.48 if sub else 0.86))

    # Wet darkened waterline band.
    tint(rgb, (0.48, 0.56, 0.54), wet * (0.60 + 0.12 * big))

    # Marine fouling / olive-brown waterline scum & algae just below the wave crest.
    algae = np.exp(-((far + 0.30) / 0.36) ** 2) * np.clip((big + 0.45 * fine - 0.56) * 1.55, 0, 1)
    tint(rgb, (0.42, 0.54, 0.34), algae * (0.62 if sub else 0.54))

    # Flaking topcoat and wave-scoured primer patches along the wet fringe, broken by plate laps.
    crust = np.clip(0.62 * f(0.52, 0.21) + 0.30 * fine + 0.18 * wash - 0.56, 0, 0.38)
    abrasion = crust * np.exp(-((far - 0.30) / 1.05) ** 2) * (1.0 + 0.65 * seam) * (1.0 + 0.45 * bow_flare)
    tint(rgb, (0.76, 0.82, 0.80) if sub else (1.42, 1.46, 1.41), abrasion * (0.65 if sub else 1.0))

    # 5. Directional funnel soot & exhaust staining.
    if key == 'ship':
        if sign < 0:
            # Dense carbon soot at downturned funnel mouth + aft-swept exhaust wash along hull side.
            mouth = np.exp(-((x - 10.5) / 8.8) ** 2 - ((z - 12.2) / 2.65) ** 2)
            plume = np.exp(-((x + 6.0) / 22.0) ** 2 - ((z - 11.4) / 3.4) ** 2) * 0.48
            soot = np.maximum(mouth, plume)
        else:
            soot = np.zeros(shape, 'f')
    elif key == 'yorktown':
        if sign < 0:
            # Three uptakes along Yorktown's starboard island funnel (x = -1.7, 3.3, 8.3, z ~ 31.1).
            lip = np.exp(-((x - 3.3) / 9.2) ** 4 - ((z - 30.8) / 2.2) ** 2)
            wash_aft = np.exp(-((x + 4.5) / 11.0) ** 2 - ((z - 28.6) / 3.0) ** 2) * 0.44
            soot = np.maximum(lip, wash_aft)
        else:
            # Port face of Yorktown's island funnel also receives soot along the cap.
            soot = np.exp(-((x - 3.3) / 9.0) ** 4 - ((z - 30.8) / 2.1) ** 2) * 0.78
    else:
        stacks = {
            'haruna': [(6.7, 22.5), (-12.0, 21.2)],
            'arashi': [(9.0, 15.5), (-7.5, 13.6)],
            'nowaki': [(9.0, 15.5), (-7.5, 13.6)],
            'hammann': [(2.0, 16.8)],
            'northampton': [(11.0, 21.7), (-12.0, 23.5)],
        }.get(key, [])
        soot = sum(
            np.maximum(
                np.exp(-((x - u) / 3.9) ** 4 - ((z - v) / 2.5) ** 2),
                0.45 * np.exp(-((x - (u - 3.2)) / 5.2) ** 2 - ((z - (v - 1.2)) / 2.8) ** 2),
            )
            for u, v in stacks
        )
    soot = np.clip(soot * (0.68 + 0.44 * wash), 0, 1)
    tint(rgb, (0.18, 0.20, 0.21), soot * 0.88)

    rough = (
        0.70 + 0.15 * (big - 0.5) + 0.18 * (wash - 0.5) + 0.08 * seam
        + 0.14 * rust + 0.13 * salt - 0.36 * wet + 0.14 * soot + 0.18 * abrasion - 0.08 * algae
    )
    return pack(rgb, rough)


def deck(key, rng, shape, timber):
    L, B, _, _ = SHIPS[key]
    h, w = shape
    x = ((np.arange(w, dtype='f') + 0.5) / w - 0.5)[None, :] * L
    y = ((np.arange(h, dtype='f') + 0.5) / h - 0.5)[:, None] * B

    def f(sx, sy):
        return field(rng, shape, L, B, sx, sy)

    transverse = timber and key == 'yorktown'
    wide = f(6.0, 2.5)
    med = f(2.2, 1.1)
    grain = f(0.052, 1.12) if transverse else f(1.55, 0.044 if timber else 0.16)
    chip = f(0.13, 0.072)
    patch = f(1.35, 0.58)
    value = 0.96 + 0.32 * (wide - 0.5) + (0.28 if timber else 0.16) * (grain - 0.5) + 0.10 * (chip - 0.5)

    plank_seam = np.zeros(shape, 'f')
    if timber:
        along, across = (y, x + 124.0) if transverse else (x, y + 15.12)
        pitch = 0.205 if transverse else (0.216 if key == 'sub' else 0.24)
        board_len = 6.2 if transverse else (5.75 if key == 'sub' else 7.2)
        rows = np.floor(across / pitch)
        stagger = np.sin(rows * 32.42) * (board_len * 0.78)
        ends = np.floor((along + stagger) / board_len)
        # Plank-to-plank tonal diversity (breaks flat single-color decks).
        plank_tone = np.sin(rows * 45.92 + ends * 63.38)
        value += 0.155 * plank_tone
        # Crisp dark caulked seams between planks + staggered butt joints.
        across_edge = np.abs(((across / pitch) + 0.5) % 1.0 - 0.5) * pitch
        along_edge = np.abs((((along + stagger) / board_len) + 0.5) % 1.0 - 0.5) * board_len
        side_seam = np.exp(-(across_edge / 0.017) ** 2)
        butt_seam = np.exp(-(along_edge / 0.022) ** 2)
        plank_seam = np.maximum(side_seam, 0.85 * butt_seam)
        value -= plank_seam * (0.24 if transverse else 0.28)
    else:
        # Steel / IJN linoleum deck plating & brass-strip joint grids.
        ijn_lino = key in ('haruna', 'arashi', 'nowaki')
        gx, gy = (1.35, 1.15) if ijn_lino else (3.6, 2.2)
        px_i = np.floor((x + 120) / gx)
        py_i = np.floor((y + 30) / gy)
        deck_plate = np.sin(px_i * 29.7 + py_i * 47.3)
        sx_e = np.exp(-(np.abs(((x / gx) + 0.5) % 1.0 - 0.5) * gx / 0.028) ** 2)
        sy_e = np.exp(-(np.abs(((y / gy) + 0.5) % 1.0 - 0.5) * gy / 0.028) ** 2)
        grid_seam = np.maximum(sx_e, sy_e)
        value += 0.065 * deck_plate + (0.095 if ijn_lino else -0.09) * grid_seam

    rgb = np.repeat(value[..., None], 3, axis=2)

    # Subtle warm/cool plank tint shift on wood decks so timber reads organically.
    if timber and key == 'ship':
        warm_plank = np.clip(0.5 + 0.5 * np.sin(rows * 17.3 + ends * 29.1), 0, 1)
        tint(rgb, (1.10, 1.01, 0.89), warm_plank * 0.22)
    elif transverse:
        # Yorktown CV-5: weathered 20-B Deck Blue stain worn thinner along high-traffic central flight lane,
        # subtly exposing warmer bleached Douglas fir beneath the blue stain.
        center_wear = np.exp(-((y / 7.8) ** 2)) * np.clip(0.55 + 0.55 * wide + 0.25 * med - 0.32, 0, 1)
        tint(rgb, (1.28, 1.21, 1.10), center_wear * 0.34)

    rub = np.zeros(shape, 'f')
    oil = np.zeros_like(rub)

    # Directional tire tracks & deck traffic wear lanes.
    for _ in range(34 if timber else 20):
        mid = rng.uniform(-0.44, 0.42) * L
        lane = rng.choice([-0.16, 0.0, 0.16]) * B
        if not timber:
            lane = rng.choice([-1, 1]) * B * rng.uniform(0.15, 0.35)
        center = lane + 0.52 * np.sin((x - mid) * 0.035 + rng.uniform(-3, 3))
        length = rng.uniform(0.025, 0.10) * L
        for shift in ((-1.45, 1.45) if timber and key in ('ship', 'yorktown') else (0,)):
            track = (
                np.exp(-np.minimum(((y - center - shift) / rng.uniform(0.11, 0.32)) ** 2, 48))
                * np.exp(-np.minimum(((x - mid) / length) ** 4, 48))
            )
            rub = np.maximum(track * rng.uniform(0.32, 0.78), rub)

    # Concentrated aft touchdown & arresting-wire rubber skid marks on both carriers.
    if timber and key in ('ship', 'yorktown'):
        skid_x = -76.0 if key == 'ship' else -80.0
        for _ in range(28):
            y0 = rng.normal(0.0, 2.35)
            x0 = skid_x + rng.uniform(-32.0, 36.0)
            l_skid = rng.uniform(4.0, 19.0)
            w_skid = rng.uniform(0.075, 0.21)
            for wheel in (-1.35, 1.35):
                skid = (
                    np.exp(-np.minimum(((y - (y0 + wheel)) / w_skid) ** 2, 48))
                    * np.exp(-np.minimum(((x - x0) / l_skid) ** 4, 48))
                )
                rub = np.maximum(rub, skid * rng.uniform(0.45, 0.92))

    # Engine oil drips, hydraulic stains, and maintenance patches.
    for _ in range(125 if key in ('ship', 'yorktown') else 62):
        xx = rng.uniform(-0.44, 0.43) * L
        yy = rng.choice([-1, 1]) * B * rng.uniform(0.05, 0.34)
        rx = rng.uniform(0.12, 1.15)
        ry = rx * rng.uniform(0.24, 0.70)
        ix = np.flatnonzero(np.abs(x[0] - xx) < rx * 2.5)
        if not len(ix):
            continue
        a, b = ix[0], ix[-1] + 1
        mask = np.exp(-((x[:, a:b] - xx) / rx) ** 2 - ((y - yy) / ry) ** 2) * rng.uniform(0.28, 0.85)
        oil[:, a:b] = np.maximum(oil[:, a:b], mask)

    # Elevator pit perimeter grease, chipped borders & steel tie-down track grime.
    if timber and key in ('ship', 'yorktown'):
        elevators = (
            [(-81, 0, 6.25, 6.5), (4, 0, 6.25, 6.5), (75, 0, 6.55, 6.5)]
            if key == 'ship' else
            [(-98.4, 0, 6.95, 6.55), (-24.7, -2.4, 7.075, 6.625), (80.4, 0, 6.3, 7.325)]
        )
        for xx, yy, half, half_width in elevators:
            dx = np.abs(x - xx) - half
            dy = np.abs(y - yy) - half_width
            d_out = np.maximum(np.maximum(dx, dy), 0)
            d_in = np.minimum(np.maximum(dx, dy), 0)
            rim = np.exp(-(d_out / 0.38) ** 2) * np.exp(-(d_in / 0.28) ** 2)
            oil = np.maximum(oil, rim * (0.44 + 0.26 * patch))
            # Slightly scuffed pale wood threshold where aircraft wheels cross the elevator edges.
            scuff = np.exp(-(d_out / 0.95) ** 2) * np.exp(-(d_in / 0.15) ** 2) * (0.35 + 0.45 * wide)
            tint(rgb, (1.28, 1.25, 1.18), scuff * 0.24)

    if transverse:
        # Longitudinal steel tie-down channel grime matching yorktown.py (y = -9.9..9.9 step 3.3).
        for yy in (-9.9, -6.6, -3.3, 0.0, 3.3, 6.6, 9.9):
            strip = np.exp(-((y - yy) / 0.16) ** 2) * (x < (119.0 if abs(yy) < 8 else 113.5))
            oil = np.maximum(oil, strip * (0.24 + 0.22 * patch))
        for yy in (-3.3, 0.0, 3.3):
            trail = np.exp(-((y - yy) / 0.44) ** 2) * np.exp(-((x + 76.0) / 36.0) ** 4)
            rub = np.maximum(rub, trail * (0.22 + 0.36 * patch))

    # Gun blast scorching around Haruna's 4 main turret arcs.
    if key == 'haruna':
        for tx in (69.0, 48.4, -46.3, -73.1):
            blast = np.exp(-((x - tx) / 8.5) ** 2 - (y / 7.2) ** 2) * (0.35 + 0.35 * patch)
            oil = np.maximum(oil, blast * 0.42)

    wet = np.zeros_like(oil)
    if timber and key == 'ship':
        # Water escaping around the damage-control hose spreads along board joints.
        for xx, yy, rx, ry in [(18.95, -12.15, 2.75, 0.72), (16.87, -12.55, 1.52, 0.34),
                               (20.5, -11.85, 1.68, 0.28), (18.12, -12.82, 1.45, 0.20)]:
            r = ((x - xx) / rx) ** 2 + ((y - yy) / ry) ** 2
            wet = np.maximum(wet, np.clip((1.06 - r + 0.55 * (patch - 0.5) + 0.22 * (grain - 0.5)) * 4.0, 0, 1))
    elif timber and key == 'sub':
        # Seawater lingering around Nautilus's deck limber grates & casing edges.
        for xx in (-38.0, -25.0, 16.0, 33.0, 43.0):
            grate = np.exp(-((x - xx) / 2.6) ** 2) * (0.45 + 0.45 * patch)
            wet = np.maximum(wet, grate * 0.65)
        edge_damp = np.clip((np.abs(y) / (B * 0.25) - 0.45) * 1.4, 0, 1) * (0.4 + 0.4 * wide)
        wet = np.maximum(wet, edge_damp * 0.45)

    rub *= 0.58 + 0.58 * patch
    oil *= 0.64 + 0.58 * chip
    tint(rgb, (0.56, 0.57, 0.58) if transverse else (0.52, 0.53, 0.52) if timber else (1.25, 1.28, 1.30), rub)
    tint(rgb, (0.23, 0.24, 0.22), oil)
    dry = np.clip((wide * 0.56 + patch * 0.38 + grain * 0.22 - 0.47) * 1.68, 0, 0.54)
    tint(rgb, (1.32, 1.30, 1.24) if transverse else (1.26, 1.33, 1.40) if timber else (1.27, 1.29, 1.25), dry)
    tint(rgb, (0.46, 0.52, 0.55), wet * (0.70 + 0.16 * grain))

    rough = (
        (0.81 if timber else 0.74) + 0.17 * (wide - 0.5) + 0.14 * (grain - 0.5)
        + 0.10 * plank_seam - 0.35 * oil - 0.16 * rub - 0.44 * wet
    )
    return pack(rgb, rough)


def make(output):
    output.mkdir(parents=True, exist_ok=True)
    meta = {'ships': SHIPS, 'kinds': KINDS, 'files': {}}
    for i, key in enumerate(SHIPS):
        rng = np.random.default_rng(8213 + i * 827)
        shape = (640, 4096) if key in ('ship', 'yorktown') else (384, 2048 if key in ('haruna', 'northampton') else 1536)
        bands = [sides(key, rng, shape, -1), sides(key, rng, shape, 1), deck(key, rng, shape, False), deck(key, rng, shape, True)]
        arr = np.concatenate(bands)[::-1].astype(np.uint8)
        filename = key + '-finish.webp'
        _save_image(output / filename, arr, quality=94)
        meta['files'][key] = filename
        print(key, (arr.shape[1], arr.shape[0]), flush=True)

    # 768x768 periodic micro-grain & bump map:
    # R = elongated wood fibers & pores; G/B = rolled steel mill scale & sprayed naval paint tooth.
    rng = np.random.default_rng(916)
    shape = (768, 768)

    def tile(nx, ny):
        grid = rng.random((ny, nx), dtype=np.float32)
        x = np.arange(shape[1], dtype=np.float32) * nx / shape[1]
        y = np.arange(shape[0], dtype=np.float32) * ny / shape[0]
        xx = x.astype(int)
        yy = y.astype(int)
        u = x - xx
        v = y - yy
        u = u * u * (3.0 - 2.0 * u)
        v = v * v * (3.0 - 2.0 * v)
        a = grid[np.ix_(yy, xx)] * (1.0 - u) + grid[np.ix_(yy, (xx + 1) % nx)] * u
        b = grid[np.ix_((yy + 1) % ny, xx)] * (1.0 - u) + grid[np.ix_((yy + 1) % ny, (xx + 1) % nx)] * u
        return a * (1.0 - v[:, None]) + b * v[:, None]

    # Sharp anisotropic wood fibers + pore speckles.
    pore = (
        tile(16, 256) * 0.34
        + tile(36, 384) * 0.24
        + tile(8, 96) * 0.22
        + tile(72, 320) * 0.14
        + tile(192, 512) * 0.06
    )
    pore = np.clip((pore - 0.5) * 1.28 + 0.5, 0.0, 1.0)

    # Multi-scale steel paint orange-peel, brushed roller tooth & fine mill-scale pitting.
    tooth = (
        tile(320, 256) * 0.34
        + tile(160, 128) * 0.26
        + tile(64, 48) * 0.20
        + tile(24, 18) * 0.12
        + tile(8, 6) * 0.08
    )
    tooth = np.clip((tooth - 0.5) * 1.22 + 0.5, 0.0, 1.0)

    tex = np.stack([pore, tooth, tooth], -1)
    _save_image(output / 'surface-grain.png', (255.0 * tex).astype(np.uint8))
    (output / 'surface.json').write_text(json.dumps(meta, ensure_ascii=False))


if __name__ == '__main__':
    make(Path(sys.argv[1]))
