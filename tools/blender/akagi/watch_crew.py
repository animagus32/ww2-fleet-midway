"""Linked, posed 1940s deck figures for the native scene and the web exhibit."""
from math import cos, sin, pi, tau
from mathutils import Vector
from forms import MeshPart, box, loft, material, materials, oval, pipe, rod, sheet
from scramble_crew import tailored_tube

SKIN = 'Dress | skin'
HAIR = 'Dress | hair'
COAL = 'Haruna | shadow'
CLOTH = 'Dress | cotton drill'
BLUE = 'Fleet | chambray'
BELT = 'Dress | leather'
VEST = 'Fleet | kapok'
WHITE = 'US stencil white'
SEAM = 'Sack | seam twine'
BRASS = 'Brass'
SHOULDER = (.048, -.185, 1.33)


def palette():
    archived = {
        'Dress | faded navy': (.064, .094, .113),
        'Dress | faded khaki': (.338, .301, .206),
        'Dress | cotton drill': (.549, .524, .413),
        'Eyes • ivory': (.41, .35, .28),
        'Eyes • brown': (.048, .028, .015),
    }
    for name, color in archived.items():
        if name not in materials:
            material(name, color, .85)
    for n, c in [
        ('Watch | faded iron', (.185, .206, .188)),
        ('Watch | handset', (.040, .054, .047)),
        ('Watch | chalked wood', (.35, .303, .228)),
        ('Watch | salt', (.31, .314, .284)),
        ('Watch | old oxide', (.156, .101, .069)),
        ('Watch | wet scuff', (.128, .134, .124)),
        ('Watch | combat signal red', (.56, .107, .057)),
    ]:
        material(n, c, .82, .10)


def oval_rings(p, rows, paint, n=24):
    loft(p, [[(x + rx * cos(i * tau / n), y + ry * sin(i * tau / n), z) for i in range(n)]
             for x, y, z, rx, ry in rows], paint, True)


def _sculpted_hand(p, wrist, elbow, side, gesture='grip'):
    """Anatomical sculpted palm + closely-grouped curved fingers + opposable thumb."""
    w = Vector(wrist)
    axis = (w - Vector(elbow)).normalized()
    if gesture == 'grip':
        axis = Vector((.24, side * .06, -.96)).normalized()
    elif gesture == 'look':
        axis = Vector((.36, -side * .28, .88)).normalized()
    elif gesture == 'radio':
        axis = Vector((.12, -side * .35, .92)).normalized()
    normal = Vector((0, -side, 0))
    if abs(axis.dot(normal)) > .92:
        normal = Vector((1, 0, 0))
    tangent = axis.cross(normal).normalized()
    normal = tangent.cross(axis).normalized()

    # Contoured wrist-to-knuckle palm (smooth 4-ring loft)
    rings = []
    for h, b, d in [(0.0, .025, .018), (.024, .034, .019), (.050, .036, .017), (.070, .032, .014)]:
        rings.append([w + axis * h + tangent * (b * cos(a)) + normal * (d * sin(a))
                      for a in (tau * i / 12 for i in range(12))])
    loft(p, rings, SKIN, True)

    # Closely-grouped curved fingers (no knobby knuckle spheres or wide fork gaps)
    knuckle_line = w + axis * .066
    for j, (off, ext, rad) in enumerate([(-0.021, .058, .0078), (-0.007, .063, .0082),
                                         (0.008, .059, .0078), (0.020, .048, .0066)]):
        root = knuckle_line + tangent * off
        if gesture in ('grip', 'radio', 'look'):
            p1 = root + axis * (ext * .38) + normal * .014
            p2 = p1 + axis * (ext * .22) + normal * .026
            p3 = p2 - axis * (ext * .24) + normal * .018
            pts = [root, p1, p2, p3]
        else:
            p1 = root + axis * (ext * .50) + normal * .010
            p2 = root + axis * (ext * .88) + normal * .024
            pts = [root, p1, p2]
        pipe(p, pts, rad * .86, SKIN, 6)

    # Opposable thumb
    thumb_root = w + axis * .026 - tangent * .028 + normal * .009
    if gesture in ('grip', 'radio', 'look'):
        t_pts = [thumb_root, thumb_root + axis * .024 + normal * .020, thumb_root + axis * .042 + normal * .026 + tangent * .012]
    else:
        t_pts = [thumb_root, thumb_root + axis * .025 + normal * .014, thumb_root + axis * .044 + normal * .018]
    pipe(p, t_pts, .0088, SKIN, 6)


def sleeve(p, side, shoulder, elbow, wrist, shirt, gesture='grip'):
    """Smoothly blended deltoid shoulder -> rolled-cuff short sleeve -> tapered forearm -> hand."""
    a, b, c = map(Vector, (shoulder, elbow, wrist))
    # Tuck shoulder root cleanly inside sloping trapezius (zero football shoulder pads!)
    s_in = a + Vector((-.022, -side * .055, -.020))
    s_cap = a + Vector((-.006, -side * .012, -.016))
    cuff = b.lerp(c, .22)

    # Smooth deltoid blend tucked flush with trapezius slope
    oval(p, s_cap.x, s_cap.y, s_cap.z, .058, .058, .058, shirt, 12, 6)

    # Smooth 8-station upper sleeve with subtle cloth folds + crisp rolled cuff
    arm_pts = [s_in, s_cap, a.lerp(b, .28), a.lerp(b, .62), a.lerp(b, .88), b, b.lerp(cuff, .55), cuff]
    arm_sz = [(.052, .052), (.061, .060), (.064, .062), (.062, .060), (.060, .058), (.058, .057), (.057, .056), (.061, .059)]
    tailored_tube(p, arm_pts, arm_sz, shirt, side * .7 + .3, 16, .016)

    # Crisp rolled cotton sleeve cuff band
    tailored_tube(p, [b.lerp(cuff, .74), b.lerp(cuff, .88), cuff, cuff.lerp(c, .04)],
                  [(.060, .058), (.064, .062), (.063, .061), (.054, .052)], shirt, side, 16, .010)

    # Smooth anatomical forearm
    tailored_tube(p, [cuff.lerp(b, .06), cuff, cuff.lerp(c, .26), cuff.lerp(c, .58), cuff.lerp(c, .84), c],
                  [(.046, .044), (.048, .045), (.046, .043), (.039, .036), (.032, .029), (.026, .023)],
                  SKIN, .45, 14, .004)
    _sculpted_hand(p, c, b, side, gesture)


def head(p, base, us, role):
    """Historically authentic IJN/USN Midway headgear (Type 90/M1 helmets, IJN visored work cap, USN Dixie cup)."""
    x, y, z = base
    helmet = role in ('hose', 'kneel', 'carry') or (us and role == 'radio')
    if helmet:
        paint = 'Watch | faded iron'
        if us:
            # US Navy M1 steel helmet: deep rounded pot silhouette with subtle front brim
            rows = [
                (.168, .126, .112), (.176, .128, .113), (.196, .122, .109),
                (.234, .116, .105), (.270, .092, .084), (.292, .054, .050), (.300, .016, .018),
            ]
            oval_rings(p, [(x - .006, y, z + h, a, b) for h, a, b in rows], paint, 24)
        else:
            # IJN Type 90 steel helmet: characteristic flared lower rim + smooth rounded dome
            rows = [
                (.172, .138, .122), (.179, .142, .125), (.194, .118, .108),
                (.238, .112, .102), (.274, .086, .078), (.294, .046, .044), (.300, .014, .016),
            ]
            oval_rings(p, [(x - .006, y, z + h, a, b) for h, a, b in rows], paint, 24)
            # Small front anchor/star badge
            oval(p, x + .112, y, z + .218, .005, .011, .011, BRASS, 8, 5)
        pipe(p, [(x + .006, y - .108, z + .184), (x + .052, y - .058, z + .064), (x + .060, y, z + .056),
                 (x + .052, y + .058, z + .064), (x + .006, y + .108, z + .184)], .0045, BELT, 6)
    elif us:
        # US Navy white canvas "Dixie Cup" sailor hat: rounded dome + unmistakable upturned rolled brim
        brim = [
            (.176, .102, .092), (.188, .108, .098), (.214, .124, .112),
            (.236, .126, .114), (.238, .115, .104), (.215, .102, .092),
        ]
        oval_rings(p, [(x - .004, y, z + h, a, b) for h, a, b in brim], WHITE, 24)
        dome = [(.192, .101, .091), (.222, .100, .090), (.252, .084, .076), (.268, .048, .044), (.274, .012, .012)]
        oval_rings(p, [(x - .004, y, z + h, a, b) for h, a, b in dome], WHITE, 24)
    else:
        # IJN 5-panel white cotton work cap with cambered forward cloth visor & anchor patch
        rows = [
            (.175, .103, .093), (.188, .105, .094), (.208, .106, .095),
            (.232, .102, .092), (.254, .086, .078), (.268, .052, .048), (.273, .012, .012),
        ]
        oval_rings(p, [(x - .004, y, z + h, a, b) for h, a, b in rows], CLOTH, 24)
        # Subtle stitched lower sweatband & front anchor patch
        oval_rings(p, [(x - .003, y, z + .178, .105, .095), (x - .003, y, z + .192, .106, .096)], CLOTH, 24)
        oval(p, x + .102, y, z + .218, .004, .012, .013, COAL, 10, 5)
        # Cambered cloth visor projecting forward (+X)
        v_rows = []
        for k in range(5):
            t = k / 4.0
            row = []
            for j in range(13):
                a = -1.12 + 2.24 * j / 12.0
                ca, sa = cos(a), sin(a)
                ext = (.012 + .046 * max(0.0, ca) ** 1.3) * t
                row.append((x + .004 + (.094 + ext) * ca, y + (.086 + .008 * t) * sa,
                            z + .191 - .015 * t - .007 * (1 - ca)))
            v_rows.append(row)
        loft(p, v_rows, CLOTH, True)
        loft(p, [[(vx, vy, vz - .003) for vx, vy, vz in r] for r in reversed(v_rows)], SEAM, True)
        pipe(p, v_rows[-1], .0018, CLOTH, 6)

    if role == 'look':
        for s in (-1, 1):
            a = (x + .102, y + s * .031, z + .153)
            b = (x + .153, y + s * .033, z + .157)
            c = (x + .261, y + s * .053, z + .166)
            rod(p, a, b, .018, COAL, .022, 12)
            rod(p, b, c, .029, COAL, .035, 14)
            rod(p, c, (c[0] + .004, c[1], c[2]), .027, 'Haruna | glass', n=14)
        rod(p, (x + .16, y - .034, z + .156), (x + .16, y + .034, z + .156), .013, COAL, n=8)
        pipe(p, [(x + .16, y - .056, z + .14), (x + .105, y - .098, z - .11),
                 (x + .095, y, z - .16), (x + .14, y + .056, z + .14)], .0036, BELT, 6)


def flag_arm(col, shirt):
    p = MeshPart(col, 'arm')
    a = Vector(SHOULDER)
    elbow = (.13, -.397, 1.52)
    wrist = Vector((.246, -.55, 1.66))
    sleeve(p, -1, a, elbow, wrist, shirt, 'grip')
    tip = wrist + Vector((.04, -.36, .46))
    rod(p, wrist + Vector((-.005, .04, -.07)), tip, .015, 'Watch | chalked wood', .010, 8)
    for j in range(10):
        def pt(u, v):
            return tip + Vector((-.44 * u, .075 * sin(6 * u + v) * u + .13 * v, -.14 * u - .21 * v + .036 * sin(7 * u) * u))
        for k in range(4):
            sheet(p, [pt(j / 10, k / 4), pt((j + 1) / 10, k / 4), pt((j + 1) / 10, (k + 1) / 4), pt(j / 10, (k + 1) / 4)],
                  'Watch | combat signal red' if j < 5 else WHITE)
    p.verts = [tuple(Vector(v) - a) for v in p.verts]
    return p.finish()


def build(col, role, us):
    p = MeshPart(col, role)
    shirt = BLUE if us else (CLOTH if role in ('signal', 'look', 'kneel', 'radio') else 'Dress | faded khaki')
    pants = 'Fleet | dungarees' if us else 'Dress | faded navy'
    kneel = role == 'kneel'
    hip = .54 if kneel else .90
    lean = .12 if kneel else .035
    headbase = (lean + .018, 0, hip + .49)

    # 1. Smooth tailored trousers & contoured sea boots
    for side in (-1, 1):
        thigh = (0, side * .098, hip)
        if kneel:
            knee = (.33 if side > 0 else -.21, side * .148, .38 if side > 0 else .088)
            ankle = (.31 if side > 0 else -.47, side * .152, .106)
        else:
            knee = (.095 if side > 0 else -.052, side * .130, .45)
            ankle = (.12 if side > 0 else -.14, side * .152, .11)
        a, b, c = map(Vector, (thigh, knee, ankle))
        tailored_tube(p, [a, a.lerp(b, .28), a.lerp(b, .72), b, b.lerp(c, .18), b.lerp(c, .58), b.lerp(c, .84), c],
                      [(.108, .106), (.110, .104), (.090, .086), (.088, .082), (.080, .078), (.076, .072), (.078, .076), (.060, .064)],
                      pants, side, 18, .028)
        xx, yy, _ = ankle
        oval_rings(p, [
            (xx + .046, yy, .004, .142, .062),
            (xx + .048, yy, .026, .146, .064),
            (xx + .030, yy, .068, .138, .062),
            (xx + .008, yy, .108, .092, .058),
            (xx,        yy, .148, .060, .054),
        ], BELT, 18)

    # 2. Trouser pelvis/seat bridging both thighs cleanly up into belt (NO shirt below belt!)
    pelvis_rows = [
        (-.012, hip - .110, .130, .156),
        (-.010, hip - .055, .148, .174),
        (-.006, hip - .005, .149, .176),
        (.002,  hip + .018, .146, .174),
    ]
    oval_rings(p, [(x, 0, h, a, b) for x, h, a, b in pelvis_rows], pants, 20)

    # 3. Anatomically sculpted shirt torso tucked cleanly into belt with sloping trapezius shoulders
    torso_rows = [
        (-.004, hip + .005, .145, .172),
        (.012,  hip + .065, .142, .172),
        (.016,  hip + .135, .135, .168),
        (lean * .8, hip + .220, .144, .186),
        (lean,      hip + .305, .150, .200),
        (lean + .008, hip + .380, .144, .210),
        (lean + .010, hip + .428, .128, .194),
        (lean + .008, hip + .462, .104, .148),
        (lean + .004, hip + .486, .078, .096),
        (lean + .002, hip + .502, .064, .072),
    ]
    oval_rings(p, [(x, 0, h, a, b) for x, h, a, b in torso_rows], shirt, 22)

    def chest_pt(y_val, z_off, pad=0.008):
        z_abs = hip + z_off
        for k in range(len(torso_rows) - 1):
            x0, h0, rx0, ry0 = torso_rows[k]
            x1, h1, rx1, ry1 = torso_rows[k + 1]
            if h0 <= z_abs <= h1:
                u = (z_abs - h0) / (h1 - h0)
                xc = x0 + (x1 - x0) * u
                rx = rx0 + (rx1 - rx0) * u
                ry = ry0 + (ry1 - ry0) * u
                q = max(-0.96, min(0.96, y_val / max(ry, 1e-4)))
                return (xc + (rx + pad) * ((1.0 - q * q) ** 0.5), y_val, z_abs)
        return (lean + .14 + pad, y_val, z_abs)

    # Belt + brass buckle
    oval_rings(p, [(-.006, 0, hip - .010, .152, .180), (.002, 0, hip + .028, .152, .180)], BELT, 20)
    box(p, .153, 0, hip + .009, .016, .048, .030, BRASS)

    # Subtle front placket + small buttons sitting cleanly on chest surface
    for i in range(4):
        p_b = chest_pt(0.0, .108 + i * .066, .003)
        oval(p, p_b[0], p_b[1], p_b[2], .0036, .0052, .0052, BRASS, 7, 4)

    # 4. Real flat-folded sailor V-neck collar proud of chest (IJN neckerchief vs USN open chambray + white undershirt)
    if us:
        oval_rings(p, [(lean + .006, 0, hip + .472, .076, .086), (lean + .006, 0, hip + .498, .067, .072)], WHITE, 18)
        for side in (-1, 1):
            c_rows = []
            for k in range(6):
                t = k / 5.0
                y_in = side * (.074 * (1 - t) + .008 * t)
                y_out = side * (.096 * (1 - t) + .026 * t)
                z_h = .484 * (1 - t) + .388 * t
                c_rows.append([chest_pt(y_in, z_h, .006), chest_pt((y_in + y_out) * .5, z_h, .009), chest_pt(y_out, z_h, .007)])
            loft(p, c_rows if side > 0 else [list(reversed(r)) for r in c_rows], shirt, True)
    else:
        # IJN flat-folded V-collar lapels + flat silk/cotton navy neckerchief resting cleanly on chest
        for side in (-1, 1):
            l_rows = []
            n_rows = []
            for k in range(6):
                t = k / 5.0
                y_in = side * (.066 * (1 - t) + .008 * t)
                y_out = side * (.104 * (1 - t) + .028 * t)
                z_h = .480 * (1 - t) + .378 * t
                l_rows.append([chest_pt(y_in, z_h, .005), chest_pt((y_in + y_out) * .5, z_h, .008), chest_pt(y_out, z_h, .006)])
                n_rows.append([chest_pt(y_in * .82, z_h, .009), chest_pt(y_in * 1.05, z_h, .010), chest_pt(y_in * 1.24, z_h, .008)])
            loft(p, l_rows if side > 0 else [list(reversed(r)) for r in l_rows], shirt, True)
            loft(p, n_rows if side > 0 else [list(reversed(r)) for r in n_rows], pants, True)
            # Flat neckerchief tails below knot
            t_rows = []
            for k in range(4):
                t = k / 3.0
                yc = side * (.006 + .018 * t)
                zh = .372 - .052 * t
                hw = .008 * (1 - .45 * t)
                t_rows.append([chest_pt(yc - hw, zh, .010), chest_pt(yc, zh, .012), chest_pt(yc + hw, zh, .010)])
            loft(p, t_rows if side > 0 else [list(reversed(r)) for r in t_rows], pants, True)
        kn = chest_pt(0.0, .376, .012)
        oval(p, kn[0], kn[1], kn[2], .009, .012, .011, pants, 8, 5)

    # 5. Contoured kapok lifejacket OR flush tailored chest pockets (NO protruding bricks or back clipping!)
    vest = role in ('signal', 'hose', 'carry')
    if vest:
        for side in (-1, 1):
            for i in range(3):
                oval(p, lean + .126, side * .082, hip + .16 + i * .082, .048, .074, .054, VEST, 14, 7)
            # Back buoyancy pad seated cleanly proud of shirt back (torso back reaches x ~ lean - 0.145)
            oval(p, lean - .148, side * .080, hip + .25, .042, .076, .122, VEST, 14, 7)
            pipe(p, [(lean + .158, side * .088, hip + .14), (lean + .156, side * .115, hip + .35),
                     (lean + .064, side * .118, hip + .460), (lean - .025, side * .108, hip + .468),
                     (lean - .178, side * .086, hip + .29), (lean - .176, side * .082, hip + .15)],
                 .012, 'Gear | flax line', 7)
        # Waist webbing tie belt cleanly enclosing front & back pads
        tie_pts = [(lean + .172 * cos(tau * i / 20), .198 * sin(tau * i / 20), hip + .135) for i in range(20)]
        pipe(p, tie_pts + [tie_pts[0]], .010, 'Gear | flax line', 6)
    else:
        # Flush curved chest pockets hugging torso surface with clean top flap & tiny button
        for side in (-1, 1):
            pk_rows = []
            for z_off in (.255, .295, .335, .346):
                row = []
                for k in range(5):
                    ang = side * (.24 + .44 * k / 4.0)
                    row.append((lean + .152 * cos(ang), .204 * sin(ang), hip + z_off))
                pk_rows.append(row)
            loft(p, pk_rows, shirt, True)
            # Subtle pocket flap lip + small button
            flap = [(lean + .156 * cos(side * (.24 + .44 * k / 4.0)),
                     .208 * sin(side * (.24 + .44 * k / 4.0)), hip + .334) for k in range(5)]
            pipe(p, flap, .0030, shirt, 6)
            oval(p, lean + .157 * cos(side * .46), .209 * sin(side * .46), hip + .326, .003, .004, .004, BRASS, 7, 4)

    # Neck seamlessly joining torso collar to portrait head
    rod(p, (lean, 0, hip + .440), (headbase[0], 0, headbase[2] + .078), .056, SKIN, n=16)
    head(p, headbase, us, role)

    # 5. Articulated sleeves & sculpted hands
    for s in (-1, 1):
        shoulder = (lean + .008, s * .178, hip + .418)
        if role == 'signal' and s == -1:
            continue
        gest = 'grip'
        if role == 'look':
            elbow = (.17, s * .275, hip + .285)
            wrist = (headbase[0] + .174, s * .076, headbase[2] + .108)
            gest = 'look'
        elif role == 'radio' and s == 1:
            elbow = (.120, .262, hip + .305)
            wrist = (headbase[0] + .050, .106, headbase[2] + .082)
            gest = 'radio'
        elif role == 'carry':
            elbow = (.158, s * .246, hip + .210)
            wrist = (.348, s * .234, hip + .120)
        elif role == 'hose':
            elbow = (.140, s * .228, hip + .160)
            wrist = (.37 + .105 * s, .045 * s, hip + .207 + .032 * s)
        elif kneel:
            elbow = (.292, s * .234, hip + .158)
            wrist = (.420, s * .120, hip - .007)
        else:
            elbow = (.020, s * .240, hip + .232)
            wrist = (.092, s * .216, hip + .032)
            gest = 'rest'
        sleeve(p, s, shoulder, elbow, wrist, shirt, gest)

    # 6. Role equipment (exact contract coordinates preserved for deck_handlers.js & playback.js!)
    if role == 'radio':
        face = headbase
        # Contoured WWII naval sound-powered telephone handset (sleek handle + angled earpiece & mouthpiece)
        pipe(p, [(face[0] + .018, .104, face[2] + .152), (face[0] + .056, .118, face[2] + .106),
                 (face[0] + .118, .104, face[2] + .078)], .014, 'Watch | handset', 10)
        rod(p, (face[0] + .018, .108, face[2] + .154), (face[0] + .018, .086, face[2] + .154), .026, COAL, .030, 14)
        rod(p, (face[0] + .118, .106, face[2] + .078), (face[0] + .124, .080, face[2] + .078), .024, COAL, .028, 14)
        box(p, -.035, .178, hip + .06, .155, .092, .225, 'Gear | canvas olive')
        pipe(p, [(.090, .122, face[2] + .085), (.165, .218, hip + .24),
                 (.085, .248, hip + .12), (-.035, .208, hip + .16)], .005, COAL, 7)
    if role == 'carry':
        # EXACT crate geometry required by lib/fleet-exhibit/deck_handlers.js removal filter!
        box(p, .337, 0, hip + .102, .33, .44, .27, 'Watch | chalked wood')
        for v in (-.15, .15):
            box(p, .337, v, hip + .246, .336, .035, .027, BELT)
    if role == 'hose':
        pipe(p, [(-1.28, -.31, .052), (-.92, -.19, .063), (-.59, .20, .12),
                 (-.06, .22, .45), (.27, -.037, hip + .21)], .052, 'Gear | scuffed hose', 10)
        # EXACT nozzle tip (.63, .085, hip+.301) required by lib/fleet-exhibit/playback.js spray stream!
        rod(p, (.26, -.04, hip + .209), (.63, .085, hip + .301), .059, BRASS, .033, 14)
    if kneel:
        box(p, .444, -.22, .17, .48, .30, .32, 'Gear | canvas olive')
        for yy in (-.335, -.11):
            box(p, .444, yy, .335, .48, .034, .011, BELT)
    return p.finish(), flag_arm(col, shirt) if role == 'signal' else None
