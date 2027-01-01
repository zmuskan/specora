"""Render Specora's illustrative phones with Blender.

Six original, unbranded bodies, each in three finishes. They show no real product, and every
picture of them on the site is labelled as an illustration.

    pip install bpy pillow numpy
    python render_devices.py OUT_DIR [--draft] [name ...]
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

DRAFT = "--draft" in sys.argv
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = Path(ARGS[0])
ONLY = set(ARGS[1:])

# name: (back, frame, screen light, screen dark), all sRGB
FINISHES = {
    "porcelain": ("#e4dfd4", "#cfc8ba", "#efe9dd", "#b9ad98"),
    "graphite": ("#3a3b39", "#55564f", "#8d8f88", "#1f211f"),
    "forest": ("#3c5147", "#566a5e", "#a9b8a8", "#22332b"),
    "sand": ("#c9b79c", "#b8a589", "#eadcc3", "#a08560"),
    "mist": ("#a9b2b5", "#97a1a5", "#dfe4e3", "#77868c"),
    "olive": ("#85866f", "#77785f", "#d6d6bf", "#55563f"),
    "clay": ("#a77a66", "#94705f", "#ecd3c4", "#7d5343"),
}


@dataclass(frozen=True)
class Body:
    """Size in centimetres, and the finishes it comes in."""

    width: float
    height: float
    depth: float
    radius: float
    finishes: tuple[str, str, str]


BODIES = {
    "lite": Body(7.3, 15.7, 0.82, 1.0, ("mist", "clay", "olive")),
    "one": Body(7.3, 15.6, 0.82, 1.05, ("sand", "forest", "porcelain")),
    "pro": Body(7.4, 15.8, 0.86, 1.15, ("graphite", "forest", "porcelain")),
    "max": Body(7.8, 16.5, 0.86, 0.8, ("graphite", "sand", "mist")),
    "trail": Body(7.9, 16.3, 1.2, 1.5, ("olive", "graphite", "clay")),
    "air": Body(7.0, 15.1, 0.58, 1.5, ("porcelain", "sand", "mist")),
}


def linear(code: str) -> tuple[float, float, float, float]:
    parts = [int(code[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts), 1.0)


def material(name: str, color: str, **values) -> bpy.types.Material:
    found = bpy.data.materials.new(name)
    found.use_nodes = True
    shader = found.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = linear(color)
    for key, value in values.items():
        shader.inputs[key.replace("_", " ")].default_value = value
    return found


def slab(name, width, height, radius, thickness, bevel, mat, parent, location=(0, 0, 0)):
    """A rounded rectangle with soft edges, lying in the local XZ plane and facing -Y."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "2D"
    curve.fill_mode = "BOTH"
    curve.extrude = max(thickness / 2 - bevel, 0.0001)
    curve.bevel_depth, curve.bevel_resolution, curve.offset = bevel, 8, -bevel
    points = []
    for cx, cy, start in (
        (width / 2 - radius, height / 2 - radius, 0),
        (-width / 2 + radius, height / 2 - radius, 90),
        (-width / 2 + radius, -height / 2 + radius, 180),
        (width / 2 - radius, -height / 2 + radius, 270),
    ):
        for step in range(25):
            angle = math.radians(start + step * 90 / 24)
            # A superellipse corner eases into the straight side instead of meeting it abruptly.
            c, s = math.cos(angle), math.sin(angle)
            x = math.copysign(abs(c) ** 0.86, c) * radius
            y = math.copysign(abs(s) ** 0.86, s) * radius
            points.append((cx + x, cy + y))
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, (x, y) in zip(spline.points, points, strict=True):
        point.co = (x, y, 0, 1)
    spline.use_cyclic_u = True
    thing = bpy.data.objects.new(name, curve)
    thing.rotation_euler = (math.radians(90), 0, 0)
    thing.location = location
    thing.parent = parent
    thing.data.materials.append(mat)
    bpy.context.collection.objects.link(thing)
    return thing


def disc(radius, depth, mat, parent, location, bevel=0.03):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=radius, depth=depth)
    thing = bpy.context.object
    thing.rotation_euler = (math.radians(90), 0, 0)
    thing.location, thing.parent = location, parent
    thing.data.materials.append(mat)
    edge = thing.modifiers.new("edge", "BEVEL")
    edge.width, edge.segments, edge.limit_method = bevel, 5, "ANGLE"
    for face in thing.data.polygons:
        face.use_smooth = True
    return thing


def wallpaper(name: str, light: str, dark: str, seed: int) -> Path:
    """Two calm folds of tone, like paper in side light."""
    width, height = 540, 1160
    y, x = np.mgrid[0:height, 0:width]
    u, v = x / width, y / height
    if seed % 2:
        u = 1 - u
    ridge = 0.50 + 0.03 * seed + 0.16 * np.sin(u * (1.7 + 0.3 * seed) + 0.5) - 0.30 * u
    second = ridge + 0.20 + 0.10 * u
    tone = 0.30 + 0.25 * v
    below = np.clip((v - ridge) / 0.34, 0, 1)
    tone = np.where(v > ridge, 1.0 - 0.72 * below**0.7, tone)
    lower = np.clip((v - second) / 0.42, 0, 1)
    tone = np.where(v > second, 0.86 - 0.66 * lower**0.8, tone)
    a, b = (np.array([int(c[i : i + 2], 16) for i in (1, 3, 5)], float) for c in (dark, light))
    pixels = a + (b - a) * tone[..., None]
    path = OUT / f".wallpaper-{name}.png"
    Image.fromarray(np.clip(pixels, 0, 255).astype("uint8")).save(path)
    return path


def phone(finish: str, kind: str = "one") -> bpy.types.Object:
    body = BODIES[kind]
    W, H, D, R = body.width, body.height, body.depth, body.radius
    back, edge, light, dark = FINISHES[finish]
    root = bpy.data.objects.new(f"phone-{kind}-{finish}", None)
    bpy.context.collection.objects.link(root)
    metal = material("frame", edge, Metallic=0.9, Roughness=0.5 if kind == "trail" else 0.3)
    glass = material("back", back, Roughness=0.42, Coat_Weight=0.35, Coat_Roughness=0.18)
    gloss = material("plateau", back, Roughness=0.2, Coat_Weight=0.7, Coat_Roughness=0.06)
    black = material("glass", "#0b0c0b", Roughness=0.08, Coat_Weight=0.5, Coat_Roughness=0.03)
    ring = material("ring", edge, Metallic=1.0, Roughness=0.2)
    optic = material("lens", "#07090c", Roughness=0.03, Coat_Weight=1.0, Coat_Roughness=0.0)
    lamp = material("flash", "#efe6d2", Roughness=0.35)

    soft = min(0.26, D * 0.34)
    slab("body", W, H, R, D, soft, metal, root)
    slab("back", W - 0.3, H - 0.3, R - 0.15, 0.12, 0.05, glass, root, (0, D / 2 - 0.035, 0))
    slab("front", W - 0.22, H - 0.22, R - 0.11, 0.12, 0.05, black, root, (0, -D / 2 + 0.035, 0))

    # Screen: an image on a thin slab just proud of the glass, with even borders.
    screen = material("screen", "#000000", Roughness=0.12)
    nodes, links = screen.node_tree.nodes, screen.node_tree.links
    shader = nodes["Principled BSDF"]
    picture = nodes.new("ShaderNodeTexImage")
    paper = wallpaper(f"{kind}-{finish}", light, dark, list(BODIES).index(kind))
    picture.image = bpy.data.images.load(str(paper))
    picture.extension = "EXTEND"
    where = nodes.new("ShaderNodeTexCoord")
    scale = nodes.new("ShaderNodeMapping")
    border = {"lite": 0.78, "trail": 1.0}.get(kind, 0.62)
    width, height = W - border, H - border
    scale.inputs["Scale"].default_value = (1 / width, 1 / height, 1)
    scale.inputs["Location"].default_value = (0.5, 0.5, 0)
    links.new(where.outputs["Object"], scale.inputs["Vector"])
    links.new(scale.outputs["Vector"], picture.inputs["Vector"])
    links.new(picture.outputs["Color"], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = 0.72
    slab("screen", width, height, R - border / 2 - 0.03, 0.012, 0.003, screen, root, (0, -D / 2 - 0.028, 0))
    eye = W / 2 - 1.15 if kind == "max" else 0
    disc(0.17, 0.02, black, root, (-eye, -D / 2 - 0.034, H / 2 - 0.5 - border / 2), 0.004)

    face, top = D / 2 + 0.02, H / 2

    def lens(x: float, down: float, size: float = 0.92, lift: float = 0.0) -> None:
        """Seen from behind, +x is on the left. The parts stand straight on the glass."""
        k, z, y = size / 0.92, top - down, face + lift
        disc(0.92 * k, 0.20, ring, root, (x, y + 0.08, z), 0.05)
        disc(0.80 * k, 0.20, black, root, (x, y + 0.095, z), 0.02)
        disc(0.46 * k, 0.20, ring, root, (x, y + 0.10, z), 0.02)
        disc(0.42 * k, 0.20, black, root, (x, y + 0.103, z), 0.02)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.34 * k)
        dome = bpy.context.object
        dome.scale = (1, 0.28, 1)
        dome.location, dome.parent = (x, y + 0.17, z), root
        dome.data.materials.append(optic)
        for polygon in dome.data.polygons:
            polygon.use_smooth = True

    def light_at(x: float, down: float, lift: float = 0.0) -> None:
        disc(0.20, 0.06, lamp, root, (x, face + lift + 0.01, top - down), 0.01)

    left = W / 2
    if kind == "lite":
        lens(left - 1.75, 1.85, 1.05)
        lens(left - 1.75, 3.85, 0.55)
        light_at(left - 3.3, 1.85)
    elif kind == "one":
        lens(left - 1.7, 1.75)
        lens(left - 1.7, 3.95)
        light_at(left - 3.35, 1.75)
    elif kind == "pro":
        slab("plateau", 4.5, 4.5, 1.25, 0.26, 0.1, gloss, root, (left - 2.6, face + 0.06, top - 2.6))
        lens(left - 1.6, 1.6, 0.88, 0.15)
        lens(left - 1.6, 3.6, 0.88, 0.15)
        lens(left - 3.6, 2.6, 0.88, 0.15)
        light_at(left - 3.75, 1.2, 0.18)
    elif kind == "max":
        slab("bar", W - 0.32, 2.5, 0.35, 0.30, 0.1, black, root, (0, face + 0.06, top - 2.5))
        lens(2.35, 2.5, 0.92, 0.17)
        lens(0.2, 2.5, 0.92, 0.17)
        lens(-1.6, 2.5, 0.55, 0.17)
        light_at(-2.85, 2.5, 0.2)
    elif kind == "trail":
        disc(2.55, 0.34, metal, root, (0, face + 0.06, top - 3.5), 0.1)
        disc(2.30, 0.34, black, root, (0, face + 0.09, top - 3.5), 0.05)
        lens(0.95, 2.95, 0.78, 0.22)
        lens(-0.95, 2.95, 0.78, 0.22)
        lens(0, 4.6, 0.78, 0.22)
        light_at(1.25, 4.45, 0.25)
        # Grip lines across the lower half.
        for step in range(7):
            slab("grip", W - 1.9, 0.16, 0.079, 0.14, 0.04, metal, root, (0, face + 0.02, -H / 2 + 1.7 + step * 0.62))
    else:
        slab("pill", 4.3, 1.9, 0.94, 0.26, 0.1, gloss, root, (left - 2.75, face + 0.06, top - 1.6))
        lens(left - 1.6, 1.6, 0.7, 0.15)
        lens(left - 3.25, 1.6, 0.7, 0.15)
        light_at(left - 4.4, 1.6, 0.18)

    for z, length in ((2.9, 2.4), (-0.1, 1.2)):
        wide = min(0.30, D * 0.42)
        slab("button", wide, length, wide / 2 - 0.001, 0.16, 0.05, metal, root, (W / 2 + 0.02, 0, z)).rotation_euler = (
            math.radians(90), 0, math.radians(90))
    return root


def area(location, target, size, power, color="#ffffff", size_y=None):
    lamp = bpy.data.lights.new("area", "AREA")
    lamp.energy, lamp.size, lamp.color = power, size, linear(color)[:3]
    if size_y:
        lamp.shape, lamp.size_y = "RECTANGLE", size_y
    thing = bpy.data.objects.new("area", lamp)
    thing.location = location
    thing.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(thing)
    return thing


def camera(location, target, lens, shift=(0, 0), blur=None):
    data = bpy.data.cameras.new("camera")
    data.lens, data.shift_x, data.shift_y = lens, *shift
    thing = bpy.data.objects.new("camera", data)
    thing.location = location
    thing.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(thing)
    if blur:
        data.dof.use_dof, data.dof.focus_distance, data.dof.aperture_fstop = True, *blur
    bpy.context.scene.camera = thing


def start(world: str, strength: float, transparent: bool) -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24 if DRAFT else 28
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes["Background"]
    sky.inputs[0].default_value, sky.inputs[1].default_value = linear(world), strength
    return scene


def block(size, location, mat, bevel=0.06, turn=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    thing = bpy.context.object
    thing.scale, thing.rotation_euler = size, (0, 0, math.radians(turn))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    thing.data.materials.append(mat)
    edge = thing.modifiers.new("edge", "BEVEL")
    edge.width, edge.segments = bevel, 4
    return thing


def save(scene, name: str, width: int, height: int) -> None:
    factor = 0.4 if DRAFT else 1
    scene.render.resolution_x, scene.render.resolution_y = int(width * factor), int(height * factor)
    scene.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("saved", name, flush=True)


def product(kind: str, finish: str, view: str) -> None:
    """One phone on an invisible floor. Every view shares the same light, lens and framing."""
    scene = start("#f4efe6", 0.55, True)
    body = BODIES[kind]
    device = phone(finish, kind)
    device.location = (0, 0, body.height / 2)
    turn = {"back": 180 + 24, "front": -24, "edge": 96, "detail": 180 + 16}[view]
    device.rotation_euler = (0, 0, math.radians(turn))
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.object.is_shadow_catcher = True
    area((-16, -14, 22), (0, 0, 8), 14, 2600, "#fff4e4")
    area((18, -6, 12), (0, 0, 8), 4, 900, "#eef2f4", 20)
    area((3, 14, 20), (0, 0, 9), 8, 1100)
    if view == "detail":
        rise = body.height - 15.6
        if kind in ("max", "trail"):
            camera((-3.0, -29, 15.5 + rise), (-0.2, 0, 11.4 + rise), 95)
        else:
            camera((-3.5, -24, 15.5 + rise), (-1.0, 0, 11.7 + rise), 95)
    else:
        camera((0, -62, 11.5), (0, 0, 7.75), 108)
    save(scene, f"{kind}-{finish}-{view}", 880, 1100)


def hero() -> None:
    scene = start("#f3f1ec", 0.42, False)
    wall = material("wall", "#e9e6df", Roughness=0.95)
    stone = material("stone", "#dad6cd", Roughness=0.85)
    block((120, 120, 1), (0, 20, -0.5), wall)
    block((120, 1, 90), (0, 15, 40), wall)
    block((11.5, 8.5, 4.6), (4.4, 2.2, 2.3), stone, 0.05, -14)
    block((17, 6.5, 1.5), (-1.5, -2.6, 0.75), stone, 0.05, 5)
    tall = phone("forest", "pro")
    tall.rotation_euler = (math.radians(-7), 0, math.radians(180 + 20))
    tall.location = (4.6, 1.3, 4.6 + BODIES["pro"].height / 2 - 0.05)
    near = phone("porcelain", "air")
    near.rotation_euler = (math.radians(-9), 0, math.radians(-22))
    near.location = (-3.0, -2.5, 1.5 + BODIES["air"].height / 2 - 0.1)
    # Low window light from the left, with two bars so it falls in panes.
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = 2.3, math.radians(2.2), linear("#fff3e4")[:3]
    lamp = bpy.data.objects.new("sun", sun)
    lamp.rotation_euler = Vector((0.80, 0.62, -0.62)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(lamp)
    bar = material("bar", "#808080", Roughness=1)
    origin = Vector((-40, -31, 39))
    for offset in (-10.5, 9.5):
        frame = block((1.6, 1.6, 80), origin + Vector((offset * 0.61, -offset * 0.79, 0)), bar)
        frame.visible_camera = frame.visible_glossy = False
    area((-18, -16, 22), (0, 0, 8), 16, 1100, "#fffaf2")
    area((20, -10, 12), (2, 0, 9), 5, 500, "#edf1f2", 18)
    camera((-3, -58, 13.5), (0.9, 0, 10.6), 74)
    save(scene, "hero", 1500, 1800)


def studio() -> None:
    """A dark close-up of edges and lenses for the Shoppie section."""
    scene = start("#20231f", 0.5, False)
    back = material("backdrop", "#22251f", Roughness=0.9)
    block((200, 1, 120), (0, 26, 20), back)
    device = phone("graphite", "pro")
    device.rotation_euler = (0, math.radians(-16), math.radians(180 + 34))
    device.location = (0, 0, BODIES["pro"].height / 2)
    area((-20, 6, 16), (0, 0, 11), 3, 4200, "#fff0da", 22)
    area((12, -20, 26), (0, 0, 12), 9, 5200, "#eef2ec")
    area((-16, 12, 30), (4, 26, 14), 12, 5200, "#f3eee2")
    camera((-9, -30, 15), (-2.6, 0, 11.6), 78)
    save(scene, "studio", 1600, 1600)


def trio() -> None:
    """Three phones side by side for the comparison section."""
    scene = start("#f3f1ec", 0.62, False)
    paper = material("paper", "#e6e3da", Roughness=0.95)
    block((200, 120, 1), (0, 30, -0.5), paper)
    block((200, 1, 90), (0, 22, 40), paper)
    for index, (kind, finish) in enumerate((("one", "sand"), ("max", "graphite"), ("lite", "mist"))):
        device = phone(finish, kind)
        device.rotation_euler = (0, 0, math.radians(180 + 30))
        device.location = ((index - 1) * 9.4, 0, BODIES[kind].height / 2)
    area((-22, -18, 26), (0, 0, 8), 16, 7600, "#fff8ee")
    area((26, -8, 12), (0, 0, 8), 4, 1100, "#eef2f3", 20)
    camera((0, -74, 12), (0, 0, 8.3), 84)
    save(scene, "trio", 1800, 1200)


JOBS = {"hero": hero, "studio": studio, "trio": trio}
for shape, details in BODIES.items():
    for shade in details.finishes:
        for angle in ("back", "front", "edge", "detail"):
            JOBS[f"{shape}-{shade}-{angle}"] = lambda k=shape, f=shade, a=angle: product(k, f, a)

OUT.mkdir(parents=True, exist_ok=True)
for job, run in JOBS.items():
    if not ONLY or job in ONLY:
        run()
