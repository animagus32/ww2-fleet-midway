"""Steady the historic fleet film's underway tracks, onboard photography and sea lighting."""
import math


def curves(owner):
    animation = owner.animation_data
    if not animation or not animation.action:
        return []
    return [curve for layer in animation.action.layers for strip in layer.strips
            for bag in strip.channelbags if bag.slot_handle == animation.action_slot_handle
            for curve in bag.fcurves]


def reduce_excursion(curve, middle, scale, center_scale=1.0):
    center = curve.evaluate(middle)
    for point in curve.keyframe_points:
        for co in (point.co, point.handle_left, point.handle_right):
            co.y = center * center_scale + (co.y - center) * scale
    curve.update()


def linear_channel(owner, path, axis, samples):
    channel = getattr(owner, path)
    channel[axis] = samples[0][1]
    owner.keyframe_insert(data_path=path, index=axis, frame=samples[0][0])
    curve = next(c for c in curves(owner) if c.data_path == path and c.array_index == axis)
    points = curve.keyframe_points
    points.clear()
    points.add(len(samples))
    for point, sample in zip(points, samples):
        point.co = sample
        point.interpolation = 'LINEAR'
    curve.update()


def steady_tracks(scene, carrier_course, deck):
    start, end = scene.frame_start, scene.frame_end
    fps = scene.render.fps / scene.render.fps_base
    dt = (end - start) / fps
    course_channels = {c.array_index: c for c in curves(carrier_course) if c.data_path == 'location'}
    parent_velocity = [(c.evaluate(end) - c.evaluate(start)) / dt if (c := course_channels.get(i)) else 0.
                       for i in (0, 1)]
    # Retain the shot layout and each ship's original bow bearing. Compensate for
    # the course rig so the actual displacement through the sea follows its bow.
    ship_speeds = {'Arashi •': 6.5, 'Nowaki •': 6.4, 'Haruna •': 6.2,
                   'USS Northampton •': 6.3, 'USS Hammann •': 5.9, 'USS Yorktown •': 5.9}
    for ship in carrier_course.children:
        speed = next((value for prefix, value in ship_speeds.items() if ship.name.startswith(prefix)), None)
        if speed is None:
            continue
        yaw = ship.rotation_euler.z
        for axis, direction in enumerate((math.cos(yaw), math.sin(yaw))):
            pos = ship.location[axis]
            rate = speed * direction - parent_velocity[axis]
            linear_channel(ship, 'location', axis, [(start, pos), (end, pos + rate * dt)])
    heights = []
    rolls = []
    pitches = []
    for f in list(range(start, end, 8)) + [end]:
        t = (f - start) / fps
        heights.append((f, .078 * math.sin(.46 * t + .30) + .018 * math.sin(.81 * t)))
        rolls.append((f, .0036 * math.sin(.41 * t)))
        pitches.append((f, .0013 * math.sin(.36 * t + .18)))
    linear_channel(deck, 'location', 2, heights)
    linear_channel(deck, 'rotation_euler', 0, rolls)
    linear_channel(deck, 'rotation_euler', 1, pitches)


def steady_photography(scene):
    # Position and angle are in camera-parent coordinates. Flight tracking still
    # travels with the subject. Onboard shots let the action cross a wider frame.
    framing = {
        'A •': (.65, .65, 1.), 'B •': (.50, .55, 1.), 'E • Haruna': (.53, .52, 1.),
        'F2 •': (.49, .50, .98), 'Fleet A •': (.53, .53, 1.), 'Fleet B •': (.53, .53, 1.),
        'Fleet C •': (1., .57, .78), 'Fleet D •': (.52, .52, 1.),
        'Fleet E •': (.42, .42, .96), 'I2 •': (1., .21, .72),
        'Watch • message': (.48, .48, 1.), 'K •': (.65, .65, 1.),
    }
    markers = sorted((m for m in scene.timeline_markers if m.camera), key=lambda m: m.frame)
    intervals = {}
    for i, marker in enumerate(markers):
        end = markers[i+1].frame - 1 if i + 1 < len(markers) else scene.frame_end
        intervals.setdefault(marker.camera, [marker.frame, end])[1] = end
    for camera, (first, last) in intervals.items():
        settings = next((v for key, v in framing.items() if camera.name.startswith(key)), None)
        if settings is None:
            continue
        travel, pan, focal = settings
        middle = (first + last) / 2.
        for curve in curves(camera):
            if curve.data_path in ('location', 'rotation_euler'):
                reduce_excursion(curve, middle, travel if curve.data_path == 'location' else pan)
        for curve in curves(camera.data):
            if curve.data_path == 'lens':
                reduce_excursion(curve, middle, pan * focal, focal)


def steady_lighting(scene, sea):
    scene.eevee.taa_render_samples = max(16, scene.eevee.taa_render_samples)
    for light in (o.data for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN'):
        light.use_shadow_jitter = False
        if light.name.startswith('Maritime sky return'):
            light.use_shadow = False
            light.specular_factor = .18
    tree = sea.data.materials[0].node_tree
    for node in tree.nodes:
        if node.type == 'BUMP' and node.inputs['Height'].is_linked:
            source = node.inputs['Height'].links[0].from_node
            if source.type == 'TEX_NOISE':
                fine = source.inputs['Scale'].default_value > 1.
                node.inputs['Strength'].default_value = .13 if fine else .42
                node.inputs['Distance'].default_value = .052 if fine else .39
                source.inputs['Detail'].default_value = 1.1 if fine else 1.7
        if node.type == 'BSDF_PRINCIPLED' and node.inputs['Roughness'].is_linked:
            rough = node.inputs['Roughness'].links[0].from_node
            if rough.type == 'MAP_RANGE':
                rough.inputs['To Min'].default_value = .295
    # Ocean geometry travels with the camera's reference rig; advect the water
    # pattern back past the ship at the same 5.9 m/s, keeping wake masks attached.
    for curve in curves(tree):
        if '.inputs[1].default_value' not in curve.data_path:
            continue
        socket = tree.path_resolve(curve.data_path.rsplit('.default_value', 1)[0])
        if socket.node.type == 'VECT_MATH' and socket.node.operation == 'ADD':
            rates = (5.9, .34, 0.)
            for point in curve.keyframe_points:
                f = point.co.x
                point.co.y = (f - scene.frame_start) * rates[curve.array_index] * scene.render.fps_base / scene.render.fps
                point.interpolation = 'LINEAR'
            curve.update()


def apply(scene):
    """Apply once to a complete mounted fleet, including an optional CV-5 root."""
    if scene.get('Fleet underway motion revision') == 1:
        return
    course = next(o for o in scene.objects if o.name.startswith('Course •'))
    deck = next(o for o in scene.objects if o.name.startswith('Deck • gentle'))
    sea = next(o for o in scene.objects if o.name.startswith('North Pacific •'))
    frame = scene.frame_current
    scene.frame_set(scene.frame_start)
    steady_tracks(scene, course, deck)
    steady_photography(scene)
    steady_lighting(scene, sea)
    scene['Fleet underway motion revision'] = 1
    scene.frame_set(frame)
