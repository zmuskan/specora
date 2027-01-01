"""Render Specora's illustrative phones with Blender.

The phone is an original, unbranded design. It shows no real product, and every picture of it on
the site is labelled as an illustration.

    pip install bpy pillow numpy
    python render_devices.py OUT_DIR [--draft] [name ...]
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

W, H, D, R = 7.3, 15.6, 0.82, 1.05  # centimetres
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


def wallpaper(name: str, light: str, dark: str) -> Path:
    """Two calm folds of tone, like paper in side light."""
    width, height = 540, 1160
    y, x = np.mgrid[0:height, 0:width]
    u, v = x / width, y / height
    ridge = 0.56 + 0.16 * np.sin(u * 2.3 + 0.5) - 0.30 * u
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


def phone(finish: str) -> bpy.types.Object:
    back, edge, light, dark = FINISHES[finish]
    root = bpy.data.objects.new(f"phone-{finish}", None)
    bpy.context.collection.objects.link(root)
    metal = material("frame", edge, Metallic=0.9, Roughness=0.3)
    glass = material("back", back, Roughness=0.42, Coat_Weight=0.35, Coat_Roughness=0.18)
    black = material("glass", "#0b0c0b", Roughness=0.08, Coat_Weight=0.5, Coat_Roughness=0.03)
    ring = material("ring", edge, Metallic=1.0, Roughness=0.2)
    lens = material("lens", "#07090c", Roughness=0.03, Coat_Weight=1.0, Coat_Roughness=0.0)
    flash = material("flash", "#efe6d2", Roughness=0.35)

    slab("body", W, H, R, D, 0.26, metal, root)
    slab("back", W - 0.3, H - 0.3, R - 0.15, 0.12, 0.05, glass, root, (0, D / 2 - 0.035, 0))
    slab("front", W - 0.22, H - 0.22, R - 0.11, 0.12, 0.05, black, root, (0, -D / 2 + 0.035, 0))

    # Screen: an image on a thin slab just proud of the glass, with even borders.
    screen = material("screen", "#000000", Roughness=0.12)
    nodes, links = screen.node_tree.nodes, screen.node_tree.links
    shader = nodes["Principled BSDF"]
    picture = nodes.new("ShaderNodeTexImage")
    picture.image = bpy.data.images.load(str(wallpaper(finish, light, dark)))
    picture.extension = "EXTEND"
    where = nodes.new("ShaderNodeTexCoord")
    scale = nodes.new("ShaderNodeMapping")
    width, height = W - 0.62, H - 0.62
    scale.inputs["Scale"].default_value = (1 / width, 1 / height, 1)
    scale.inputs["Location"].default_value = (0.5, 0.5, 0)
    links.new(where.outputs["Object"], scale.inputs["Vector"])
    links.new(scale.outputs["Vector"], picture.inputs["Vector"])
    links.new(picture.outputs["Color"], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = 0.72
    slab("screen", width, height, R - 0.34, 0.012, 0.003, screen, root, (0, -D / 2 - 0.028, 0))
    disc(0.17, 0.02, black, root, (0, -D / 2 - 0.034, H / 2 - 0.82), 0.004)

    # Seen from behind, the lenses sit at the upper left. They stand straight on the glass.
    face = D / 2 + 0.02
    for z in (H / 2 - 1.75, H / 2 - 3.95):
        disc(0.92, 0.20, ring, root, (W / 2 - 1.7, face + 0.08, z), 0.05)
        disc(0.80, 0.20, black, root, (W / 2 - 1.7, face + 0.095, z), 0.02)
        disc(0.46, 0.20, ring, root, (W / 2 - 1.7, face + 0.10, z), 0.02)
        disc(0.42, 0.20, black, root, (W / 2 - 1.7, face + 0.103, z), 0.02)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.34)
        dome = bpy.context.object
        dome.scale = (1, 0.28, 1)
        dome.location, dome.parent = (W / 2 - 1.7, face + 0.17, z), root
        dome.data.materials.append(lens)
        for polygon in dome.data.polygons:
            polygon.use_smooth = True
    disc(0.20, 0.06, flash, root, (W / 2 - 3.35, face + 0.01, H / 2 - 1.75), 0.01)

    for z, length in ((2.9, 2.4), (-0.1, 1.2)):
        slab("button", 0.30, length, 0.149, 0.16, 0.05, metal, root, (W / 2 + 0.02, 0, z)).rotation_euler = (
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
    scene.cycles.samples = 24 if DRAFT else 40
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


def product(finish: str, view: str) -> None:
    """One phone on an invisible floor. Every view shares the same light, lens and framing."""
    scene = start("#f4efe6", 0.55, True)
    device = phone(finish)
    device.location = (0, 0, H / 2)
    turn = {"back": 180 + 24, "front": -24, "edge": 96, "detail": 180 + 16}[view]
    device.rotation_euler = (0, 0, math.radians(turn))
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.object.is_shadow_catcher = True
    area((-16, -14, 22), (0, 0, 8), 14, 2600, "#fff4e4")
    area((18, -6, 12), (0, 0, 8), 4, 900, "#eef2f4", 20)
    area((3, 14, 20), (0, 0, 9), 8, 1100)
    if view == "detail":
        camera((-3.5, -24, 15.5), (-1.0, 0, 11.7), 95)
    else:
        camera((0, -62, 11.5), (0, 0, 7.45), 112)
    save(scene, f"{finish}-{view}", 960, 1200)


def hero() -> None:
    scene = start("#f3f1ec", 0.42, False)
    wall = material("wall", "#e9e6df", Roughness=0.95)
    stone = material("stone", "#dad6cd", Roughness=0.85)
    block((120, 120, 1), (0, 20, -0.5), wall)
    block((120, 1, 90), (0, 15, 40), wall)
    block((11.5, 8.5, 4.6), (4.4, 2.2, 2.3), stone, 0.05, -14)
    block((17, 6.5, 1.5), (-1.5, -2.6, 0.75), stone, 0.05, 5)
    tall = phone("forest")
    tall.rotation_euler = (math.radians(-7), 0, math.radians(180 + 20))
    tall.location = (4.6, 1.3, 4.6 + H / 2 - 0.05)
    near = phone("porcelain")
    near.rotation_euler = (math.radians(-9), 0, math.radians(-22))
    near.location = (-3.0, -2.5, 1.5 + H / 2 - 0.1)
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
    device = phone("graphite")
    device.rotation_euler = (0, math.radians(-16), math.radians(180 + 34))
    device.location = (0, 0, H / 2)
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
    for index, finish in enumerate(("sand", "graphite", "mist")):
        device = phone(finish)
        device.rotation_euler = (0, 0, math.radians(180 + 30))
        device.location = ((index - 1) * 9.4, index * 0.0, H / 2)
    area((-22, -18, 26), (0, 0, 8), 16, 7600, "#fff8ee")
    area((26, -8, 12), (0, 0, 8), 4, 1100, "#eef2f3", 20)
    camera((0, -74, 12), (0, 0, 8.3), 84)
    save(scene, "trio", 1800, 1200)


JOBS = {"hero": hero, "studio": studio, "trio": trio}
for shade in FINISHES:
    for angle in ("back", "front", "edge", "detail"):
        JOBS[f"{shade}-{angle}"] = lambda s=shade, a=angle: product(s, a)

OUT.mkdir(parents=True, exist_ok=True)
for job, run in JOBS.items():
    if not ONLY or job in ONLY:
        run()
