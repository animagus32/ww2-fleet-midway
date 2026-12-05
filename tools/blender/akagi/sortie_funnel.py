"""Starboard exterior uptake. All coordinates are artistic reconstruction in ship metres.

NH 73059 establishes the position and down/aft sweep. The return lip, jackstays
and dark partitions at the opening follow scale-model interpretations; the
archive's shadow does not resolve this hardware.
"""
import math

from mathutils import Vector

from forms import box, box_at_angle, collection, loft, material, materials, part, pipe, rod, sheet


# Control points for the neutral line of the casing. Sections stay parallel to the
# fore-aft axis, allowing the longitudinal sweep visible in the starboard photograph.
SPINE = tuple(Vector(p) for p in (
    (12.65, -10.85, 14.1), (13.65, -16.25, 17.65),
    (8.35, -18.90, 15.04), (6.15, -20.40, 11.65),
))
STEPS = 72


def section(u, angle, clearance=0.0):
    """Rounded oblong cross section; clearance is a radial offset in metres."""
    v = 1.0 - u
    a, b, c, d = SPINE
    center = v**3*a + 3*u*v*v*b + 3*u*u*v*c + u**3*d
    tangent = v*v*(b-a) + 2*u*v*(c-b) + u*u*(d-c)
    side = Vector((0, tangent.z, -tangent.y)).normalized()
    ax = 7.65 + .91*math.sin(u*math.pi*.88) + .50*u
    depth = 2.42 + .58*math.sin(math.pi*u) - .15*u
    cs, sn = math.cos(angle), math.sin(angle)
    x = math.copysign(abs(cs)**.73, cs)
    z = math.copysign(abs(sn)**.63, sn)
    center.x += x*(ax + clearance)
    return center + side*z*(depth + clearance)


def section_ring(u, clearance=0.0):
    return [section(u, i*math.tau/STEPS, clearance) for i in range(STEPS)]


def casing_finish():
    name = material('Funnel • salt grey to baked soot', (.16,.186,.199), .67, .31)
    tree = materials[name].node_tree
    node = tree.nodes.new
    link = tree.links.new
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    coord = node('ShaderNodeTexCoord')
    height = node('ShaderNodeSeparateXYZ')
    link(coord.outputs['Object'], height.inputs[0])
    streaks = node('ShaderNodeVectorMath')
    streaks.operation = 'MULTIPLY'
    streaks.inputs[1].default_value = (.65, .44, .17)
    link(coord.outputs['Object'], streaks.inputs[0])
    weather = node('ShaderNodeTexNoise')
    weather.inputs['Scale'].default_value = 1.25
    weather.inputs['Detail'].default_value = 3.2
    link(streaks.outputs[0], weather.inputs['Vector'])
    irregular = node('ShaderNodeMath')
    irregular.operation = 'MULTIPLY'
    link(weather.outputs['Fac'], irregular.inputs[0])
    irregular.inputs[1].default_value = 2.2
    combined = node('ShaderNodeMath')
    combined.operation = 'ADD'
    link(height.outputs['Z'], combined.inputs[0])
    link(irregular.outputs[0], combined.inputs[1])
    remap = node('ShaderNodeMapRange')
    remap.inputs['From Min'].default_value = 12.4
    remap.inputs['From Max'].default_value = 18.4
    link(combined.outputs[0], remap.inputs['Value'])
    tone = node('ShaderNodeValToRGB')
    keys = [(0, (.032,.038,.040)), (.13, (.046,.053,.056)),
            (.39, (.131,.146,.149)), (.68, (.180,.198,.201)), (1, (.214,.228,.228))]
    ramp = tone.color_ramp
    ramp.elements.remove(ramp.elements[1])
    for i,(pos,rgb) in enumerate(keys):
        el = ramp.elements[0] if i==0 else ramp.elements.new(pos)
        el.position = pos
        el.color = (*rgb,1)
    ramp.interpolation = 'EASE'
    link(remap.outputs[0],tone.inputs[0])
    # Streaks cut through the soot boundary, with smaller variations across
    # individual plates. The scale is in metres in the batched geometry.
    wash = node('ShaderNodeValToRGB')
    wash.color_ramp.elements[0].position = .25
    wash.color_ramp.elements[0].color = (.62,.63,.61,1)
    wash.color_ramp.elements[1].position = .72
    wash.color_ramp.elements[1].color = (1,.98,.95,1)
    link(weather.outputs['Fac'],wash.inputs[0])
    pigment = node('ShaderNodeMixRGB')
    pigment.blend_type = 'MULTIPLY'
    pigment.inputs[0].default_value = .76
    link(tone.outputs[0],pigment.inputs[1])
    link(wash.outputs[0],pigment.inputs[2])
    link(pigment.outputs[0],shader.inputs['Base Color'])
    roughness = node('ShaderNodeMapRange')
    roughness.inputs['To Min'].default_value = .50
    roughness.inputs['To Max'].default_value = .86
    link(weather.outputs['Fac'],roughness.inputs[0])
    link(roughness.outputs[0],shader.inputs['Roughness'])
    return name


def stays_and_ladder(fittings):
    # Narrow, stand-off stays with small shadows on the casing; only the exposed
    # crown has handholds. Hero views should still read as a continuous sheet.
    for u in (.19,.31,.43,.55,.66,.77,.87,.95):
        angles = [math.radians(-17 + j*214/54) for j in range(55)]
        pipe(fittings, [section(u,ang,.11) for ang in angles], .027, 'Funnel • jackstay', n=6)
        for j in range(1,len(angles)-1,4):
            ang = angles[j]
            rod(fittings,section(u-.008,ang,.008),section(u,ang,.116),.027,
                'Shadow steel', n=6)
    # Narrow access ladder following the outer curvature, with its feet above the lip.
    for ang in (1.761,1.842):
        path = [section(.14+.80*j/35,ang,.20) for j in range(36)]
        pipe(fittings,path,.043,'Funnel • jackstay',n=6)
    for j in range(20):
        u=.15+.78*j/19
        rod(fittings,section(u,1.761,.20),section(u,1.842,.20),.034,'Rolled plate',n=7)
    for u in (.22,.48,.75,.92):
        for ang in (1.761,1.842):
            rod(fittings,section(u,ang,.018),section(u,ang,.20),.041,'Shadow steel',n=6)


def deckhead_over_funnel(scene):
    """Open-framed underside visible above the starboard funnel in scale-model close-ups."""
    deck=next(c for c in scene.collection.children if c.name.startswith('02  |'))
    girder=part(deck,'11b • Framed deckhead above the starboard funnel')
    top=19.90
    stations=[-8+i*1.85 for i in range(20)]
    y_inner,y_outer=-12.05,-15.05
    for x in stations:
        box(girder,x,(y_inner+y_outer)/2,top-.11,.13,y_inner-y_outer,.23,'Rolled plate')
    for y in [y_outer,-13.61,y_inner]:
        for a,b in zip(stations,stations[1:]):
            box(girder,(a+b)/2,y,top-.58,b-a,.13,.11,'Shadow steel')
            box_at_angle(girder,(a,y,top-.54),(b,y,top-.12),.078,.069,'Rolled plate')
            box_at_angle(girder,(a,y,top-.13),(b,y,top-.55),.067,.061,'Rolled plate')
    for x in stations[2::5]:
        box(girder,x,(y_inner+y_outer)/2,top-.25,.17,y_inner-y_outer,.12,'Pale steel')
        box_at_angle(girder,(x,y_inner,top-1.42),(x,y_outer,top-.44),.16,.12,'Rolled plate')
        for i in range(4):
            y=y_inner+(y_outer-y_inner)*i/4
            y1=y+(y_outer-y_inner)/4
            h=1.40-.96*i/4
            box_at_angle(girder,(x,y,top-h),(x,y1,top-.27),.080,.068,'Rolled plate')


def build_funnel(scene):
    """Create the replacement funnel in the standard batched mesh collection."""
    col = collection(scene,'04  |  Starboard funnel • curved shell and open mouth')
    casing = part(col,'15a • Raked casing, welded neck and folded lip')
    bore = part(col,'15b • Soot-lined throat and recessed partitions')
    fittings = part(col,'15c • Stand-off jackstays and inspection ladder')

    finish = casing_finish()
    burnt = material('Funnel • burned rolled lip',(.046,.050,.051),.70,.29,(.9,.8,.46))
    throat = material('Funnel • soot lining',(.013,.016,.017),.94,.045,(.9,.8,.38))
    baffle = material('Funnel • smoked partitions',(.033,.039,.039),.87,.11,(.6,.9,.3))
    material('Funnel • jackstay',(.142,.157,.159),.65,.43,(.85,.6,.4))

    # A solid root plate abuts the hangar bulkhead. Its outboard shoulder ties the
    # inclined casing to the adjacent plating without a separate freestanding box.
    boundary = [section_ring(.045,.17),section_ring(.085,.19),section_ring(.10,.00)]
    loft(casing,boundary,finish,True,False)
    loft(casing,[section_ring(i/48) for i in range(49)],finish,True,False)
    # Shell and lining meet around a real returned, gently rounded edge. The
    # closed back face is at the inboard end of the curved cavity.
    loft(casing,[section_ring(.994,.017),section_ring(1,.035),
                 section_ring(1.003,-.05),section_ring(1,-.155)],burnt,True,False)
    inner = [section_ring(u/48,-.155) for u in range(48,-1,-1)]
    loft(bore,inner,throat,True,False)
    sheet(bore,list(reversed(inner[-1])),throat)

    # Slim sheet edges span the visible opening and recede into shadow. They do
    # not close the mouth and are separate from the outer lip.
    for x_frac in (-.67,-.34,0,.34,.67):
        ang = math.acos(math.copysign(abs(x_frac)**(1/.73),x_frac))
        strips=[]
        for j in range(12):
            u=.745+(.978-.745)*j/11
            upper=section(u,ang,-.158)
            lower=section(u,-ang,-.158)
            strips.append([(upper.x-.045,upper.y,upper.z),(upper.x+.045,upper.y,upper.z),
                           (lower.x+.045,lower.y,lower.z),(lower.x-.045,lower.y,lower.z)])
        loft(bore,strips,baffle,False)

    # Two almost flush lap joints. The upper handholds carry the finer detail.
    for u in (.375,.812):
        loft(casing,[section_ring(u-.002,.009),section_ring(u+.002,.009)],
             'Funnel • jackstay',True,False)
    stays_and_ladder(fittings)
    deckhead_over_funnel(scene)
    return col
