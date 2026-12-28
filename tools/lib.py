"""Shared Blender helpers: scene, camera, lights, materials and mesh builders."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler, noise

ELEV = math.radians(42)          # camera elevation above the ground plane
DIRS = 16

def lin(h):
    """'#rrggbb' -> linear RGB tuple."""
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i+2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)

def yaw_for_dir(i):
    """Z rotation that turns a model whose front is -Y to game direction i.
    Direction 0 = screen right, 4 = toward the camera (screen down)."""
    return math.radians(90) - i * math.tau / DIRS

# ---------------------------------------------------------------- scene
def reset(samples=32, size=224, denoise=True, threads=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = denoise
    if denoise:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 24
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.use_persistent_data = True
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = threads
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.20, 0.22, 0.34, 1)
    bg.inputs['Strength'].default_value = 1.0
    return sc

def camera(sc, ortho, target_h, elev=ELEV, dist=30):
    cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = ortho
    ob = bpy.data.objects.new('cam', cam); sc.collection.objects.link(ob); sc.camera = ob
    ob.location = (0, -dist * math.cos(elev), target_h + dist * math.sin(elev))
    ob.rotation_euler = (math.radians(90) - elev, 0, 0)
    return ob

def sun(sc, name, energy, color, direction, angle=12):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = energy; l.color = color
    l.angle = math.radians(angle)
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o)
    o.rotation_euler = Vector(direction).normalized().to_track_quat('-Z', 'Y').to_euler()
    return o

def std_lights(sc):
    # direction = the way the light travels
    sun(sc, 'key', 3.1, (1.0, 0.93, 0.84), (0.55, 0.60, -0.62), 25)
    sun(sc, 'fill', 0.8, (0.60, 0.72, 1.0), (-0.85, 0.35, -0.25), 40)
    sun(sc, 'rim', 2.6, (0.75, 0.82, 1.0), (-0.25, -0.80, -0.50), 8)

def anchor_px(size, ortho, target_h, elev=ELEV):
    """Pixel position of the world origin in the rendered frame."""
    ppu = size / ortho
    return (size / 2, size / 2 + target_h * math.cos(elev) * ppu)

def project(p, size, ortho, target_h, elev=ELEV):
    ppu = size / ortho
    up = (p[2] - target_h) * math.cos(elev) + p[1] * math.sin(elev)
    return (size / 2 + p[0] * ppu, size / 2 - up * ppu)

# ---------------------------------------------------------------- materials
_mats = {}
def mat(name, color, rough=0.6, metal=0.0, emit=None, emit_strength=1.0,
        bump=0.0, bump_scale=18, spec=0.35, alpha=1.0):
    if name in _mats:
        try:
            _mats[name].name
            return _mats[name]
        except ReferenceError:
            pass
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    c = lin(color) if isinstance(color, str) else color
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    if emit:
        e = lin(emit) if isinstance(emit, str) else emit
        b.inputs['Emission Color'].default_value = (*e, 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    if bump:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bump_scale
        n.inputs['Detail'].default_value = 3
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.08
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        nt.links.new(n.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    _mats[name] = m
    return m

def vcol_mat(name, attr='col', rough=0.55, emit_strength=0.0, spec=0.3):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = attr
    nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if emit_strength:
        nt.links.new(a.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit_strength
    return m

def glow_mat(name, color, strength=2.0, edge=0.0, power=1.5, core=None, peak=1.0):
    """Emissive material that fades to transparent at grazing angles (soft glow).
    edge=alpha at the silhouette; `core` optionally tints the facing part."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = power
    nt.links.new(inv.outputs[0], pw.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = edge
    mr.inputs['To Max'].default_value = peak
    nt.links.new(pw.outputs[0], mr.inputs['Value'])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength
    c = lin(color) if isinstance(color, str) else color
    em.inputs['Color'].default_value = (*c, 1)
    if core:
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        cc = lin(core) if isinstance(core, str) else core
        mix.inputs['A'].default_value = (*c, 1)
        mix.inputs['B'].default_value = (*cc, 1)
        p2 = nt.nodes.new('ShaderNodeMath'); p2.operation = 'POWER'; p2.inputs[1].default_value = 3
        nt.links.new(inv.outputs[0], p2.inputs[0])
        nt.links.new(p2.outputs[0], mix.inputs['Factor'])
        nt.links.new(mix.outputs['Result'], em.inputs['Color'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    ms = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mr.outputs[0], ms.inputs[0])
    nt.links.new(tr.outputs[0], ms.inputs[1])
    nt.links.new(em.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs['Surface'])
    return m

def holdout_mat():
    m = bpy.data.materials.new('holdout'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    h = nt.nodes.new('ShaderNodeHoldout')
    nt.links.new(h.outputs[0], out.inputs['Surface'])
    return m

# ---------------------------------------------------------------- objects
def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob

def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); e.location = loc
    return link(e, parent)

def mesh_obj(name, verts, faces, material=None, parent=None, smooth=True, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if material:
        me.materials.append(material)
    ob = bpy.data.objects.new(name, me); ob.location = loc
    return link(ob, parent)

def _bm_obj(name, bm, material, parent, loc, rot, scale, smooth):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if material:
        me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc; ob.rotation_euler = rot; ob.scale = scale
    return link(ob, parent)

def sphere(name, r, material, parent=None, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), seg=24, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2 + 2), radius=r)
    return _bm_obj(name, bm, material, parent, loc, rot, scale, smooth)

def ico(name, r, material, parent=None, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), sub=2, smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    return _bm_obj(name, bm, material, parent, loc, rot, scale, smooth)

def cone(name, r1, r2, depth, material, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), seg=24, smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=depth)
    return _bm_obj(name, bm, material, parent, loc, rot, scale, smooth)

def box(name, sx, sy, sz, material, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', profile=0.5)
    return _bm_obj(name, bm, material, parent, loc, rot, (1, 1, 1), False)

def lathe(name, profile, material, parent=None, seg=64, rfunc=None, close_top=False, loc=(0, 0, 0)):
    """profile: list of (z, r). rfunc(r, z, phi) may modulate the radius."""
    verts, faces = [], []
    for z, r in profile:
        for i in range(seg):
            phi = i * math.tau / seg
            rr = rfunc(r, z, phi) if rfunc else r
            verts.append((rr * math.sin(phi), -rr * math.cos(phi), z))
    for j in range(len(profile) - 1):
        for i in range(seg):
            a = j * seg + i; b = j * seg + (i + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    if close_top:
        base = (len(profile) - 1) * seg
        faces.append(tuple(range(base, base + seg)))
    return mesh_obj(name, verts, faces, material, parent, True, loc)

def tube(name, pts, radii, material, parent=None, bevel_res=3, res=10, smooth_handles=True, loc=(0, 0, 0)):
    """A tapered tube along points (a Bezier curve with per-point radius)."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 1.0; cu.bevel_resolution = bevel_res; cu.resolution_u = res
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p, r in zip(sp.bezier_points, pts, radii):
        bp.co = p; bp.radius = r
        bp.handle_left_type = bp.handle_right_type = 'AUTO' if smooth_handles else 'VECTOR'
    cu.materials.append(material)
    ob = bpy.data.objects.new(name, cu); ob.location = loc
    return link(ob, parent)

def torus(name, R, r, material, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), seg=48, sides=10, scale=(1, 1, 1), arc=1.0):
    verts, faces = [], []
    n = seg if arc >= 1 else seg + 1
    for i in range(n):
        a = i * math.tau * arc / seg
        for j in range(sides):
            b = j * math.tau / sides
            rr = R + r * math.cos(b)
            verts.append((rr * math.cos(a), rr * math.sin(a), r * math.sin(b)))
    for i in range(seg):
        for j in range(sides):
            a = i * sides + j; b = i * sides + (j + 1) % sides
            c = ((i + 1) % n) * sides + (j + 1) % sides; d = ((i + 1) % n) * sides + j
            faces.append((a, d, c, b))
    ob = mesh_obj(name, verts, faces, material, parent, True, loc)
    ob.rotation_euler = rot; ob.scale = scale
    return ob

def star(name, r_out, r_in, depth, material, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), points=5):
    """Flat star in the XZ plane, facing -Y."""
    n = points * 2
    verts = []
    for y in (-depth / 2, depth / 2):
        for i in range(n):
            a = math.pi / 2 + i * math.pi / points
            r = r_out if i % 2 == 0 else r_in
            verts.append((r * math.cos(a), y, r * math.sin(a)))
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, i + n, j + n, j))
    ob = mesh_obj(name, verts, faces, material, parent, False, loc)
    ob.rotation_euler = rot
    return ob

def join_remesh(name, objs, voxel, smooth_iter, material, parent=None):
    """Union several meshes into one smooth sculpted-looking mesh."""
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.update()
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    m = ob.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel
    s = ob.modifiers.new('s', 'SMOOTH'); s.iterations = smooth_iter; s.factor = 0.6
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    mw = ob.matrix_world.copy()
    mesh.transform(mw)
    bpy.data.objects.remove(ob)
    mesh.materials.clear()
    mesh.materials.append(material)
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    new = bpy.data.objects.new(name, mesh)
    link(new, parent)
    return new

def paint(ob, fn, attr='col'):
    """Per-vertex colour from fn(position) -> linear rgb."""
    me = ob.data
    ca = me.color_attributes.get(attr) or me.color_attributes.new(attr, 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices):
        ca.data[i].color = (*fn(v.co), 1.0)

def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
