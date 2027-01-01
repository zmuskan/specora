"""Render the dark home page hero and its camera move, from the same unbranded "pro" body as the catalogue.

Everything here is a 3D render of an invented phone. It is labelled as an illustration on the site.

    python render_cinema.py OUT_DIR [--draft] [wide|tall] [plate|still|move|tilt ...]

For each shape of screen it writes:
    SHAPE-plate      the empty studio
    SHAPE-move-NN    the camera's path from the whole phone to one lens
    SHAPE-tilt-NN    the phone turned a few degrees either way (wide only), cropped to the phone
    SHAPE-*-mask     where the phone is, so type can sit behind it
    SHAPE.json       where the lens falls in each frame, so the site can move smoothly between them
"""

from __future__ import annotations

import json
import math
import os

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
from render_devices import BODIES, DRAFT, ONLY, OUT, area, linear, material, phone, slab, start

BODY = BODIES["pro"]
STEPS = 5  # frames between one stop and the next
STOPS = 4
LAST = STEPS * (STOPS - 1)
TILT = 6  # frames each side of straight on
TILT_DEGREES = 5.0
TURN = -31.0
# Lens centres on the plate, in the phone's own coordinates: (x, distance from the top)
LENSES = [(BODY.width / 2 - 1.6, 1.6), (BODY.width / 2 - 1.6, 3.6), (BODY.width / 2 - 3.6, 2.6)]
TARGET = LENSES[2]
FACE = BODY.depth / 2 + 0.17  # the top of the raised plate

SHAPES = {
    # size in motion, size at a stop, where the phone stands, height the first frame sees,
    # how much more the closer frames see, and the crop kept for tilt frames
    "wide": {"size": (1280, 720), "still": (1920, 1080), "phone": (0.655, 0.475), "tall": 19.9, "reach": 1.0, "crop": (0.47, 0.84)},
    "tall": {"size": (880, 1100), "still": (1280, 1600), "phone": (0.665, 0.595), "tall": 24.6, "reach": 1.3, "crop": (0.0, 1.0)},
}


def lathe(name, profile, mat, parent, location, segments=192):
    """Spin a list of (radius, height) points around the lens axis."""
    verts = [
        (r * math.cos(2 * math.pi * s / segments), h, r * math.sin(2 * math.pi * s / segments))
        for r, h in profile
        for s in range(segments)
    ]
    faces = [
        (i * segments + s, i * segments + (s + 1) % segments, (i + 1) * segments + (s + 1) % segments, (i + 1) * segments + s)
        for i in range(len(profile) - 1)
        for s in range(segments)
    ]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    thing = bpy.data.objects.new(name, mesh)
    thing.location, thing.parent = location, parent
    bpy.context.collection.objects.link(thing)
    for face in mesh.polygons:
        face.use_smooth = True
    mesh.update()
    bpy.context.view_layer.objects.active = thing
    thing.select_set(True)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(28))
    thing.select_set(False)
    return thing


def grain(mat, scale: float, strength: float, distance: float = 0.002) -> None:
    """A fine blasted texture, only visible close up."""
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    where, noise, bump = (nodes.new(f"ShaderNode{kind}") for kind in ("TexCoord", "TexNoise", "Bump"))
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = scale, 2
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = strength, distance
    links.new(where.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], nodes["Principled BSDF"].inputs["Normal"])


def turned(mat) -> None:
    """The faint rings a lathe leaves on metal."""
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    where, wave, bump = (nodes.new(f"ShaderNode{kind}") for kind in ("TexCoord", "TexWave", "Bump"))
    wave.wave_type, wave.rings_direction, wave.inputs["Scale"].default_value = "RINGS", "Y", 26
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.12, 0.002
    links.new(where.outputs["Object"], wave.inputs["Vector"])
    links.new(wave.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], nodes["Principled BSDF"].inputs["Normal"])


def dome(radius: float, rise: float, base: float, steps: int = 28):
    """A shallow spherical cap as a lathe profile, from rim to centre."""
    ball = (radius**2 + rise**2) / (2 * rise)
    return [
        (max(r, 0.0001), base + math.sqrt(ball**2 - r**2) - (ball - rise))
        for r in (radius * (1 - i / steps) for i in range(steps + 1))
    ]


def fine_lens(root, x: float, down: float, k: float) -> None:
    """A lens worth looking at closely: a turned metal ring, a stepped black barrel and curved glass."""
    at = (x, FACE - 0.02, BODY.height / 2 - down)
    metal = bpy.data.materials.get("turned") or material("turned", "#8a8378", Metallic=1.0, Roughness=0.24, Anisotropic=0.55)
    barrel = bpy.data.materials.get("barrel") or material("barrel", "#151413", Roughness=0.34)
    cover = bpy.data.materials.get("cover")
    if not cover:
        cover = material("cover", "#ffffff", Roughness=0.0, IOR=1.18, Transmission_Weight=1.0)
        cover.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.5
    coated = bpy.data.materials.get("coated")
    if not coated:
        coated = material("coated", "#050505", Roughness=0.02, Coat_Weight=1.0, Coat_Roughness=0.0, IOR=1.7)
        shader = coated.node_tree.nodes["Principled BSDF"]
        if "Thin Film Thickness" in shader.inputs:
            shader.inputs["Thin Film Thickness"].default_value = 250
            shader.inputs["Thin Film IOR"].default_value = 1.38
    front = bpy.data.materials.get("front")
    if not front:
        front = material("front", "#fff4e6", Roughness=0.0, IOR=1.32, Transmission_Weight=1.0)
        shader = front.node_tree.nodes["Principled BSDF"]
        if "Thin Film Thickness" in shader.inputs:
            shader.inputs["Thin Film Thickness"].default_value = 300
            shader.inputs["Thin Film IOR"].default_value = 1.6
        turned(metal)
    ring = [(0.99, 0), (0.99, 0.20), (0.975, 0.235), (0.95, 0.25), (0.875, 0.25), (0.855, 0.243), (0.845, 0.225), (0.845, 0.12)]
    lathe("ring", [(r * k, h) for r, h in ring], metal, root, at)
    steps = [(0.85, 0.185), (0.74, 0.185), (0.735, 0.178)]
    r, h = 0.735, 0.178
    for _ in range(7):  # narrow steps, like the ribs that keep stray light out
        steps += [(r, h - 0.012), (r - 0.028, h - 0.012)]
        r, h = r - 0.028, h - 0.012
    steps += [(r, 0.05), (0.0001, 0.05)]
    lathe("barrel", [(a * k, b) for a, b in steps], barrel, root, at)
    lathe("inner", [(a * k, b) for a, b in [(0.53, 0.09), (0.53, 0.118), (0.52, 0.124), (0.475, 0.124), (0.465, 0.115)]], metal, root, at)
    # Under the curved front element: an iris of dark metal and a smaller, coated element.
    lathe("iris", [(a * k, b) for a, b in [(0.47, 0.095), (0.36, 0.068), (0.345, 0.074), (0.25, 0.058), (0.235, 0.063), (0.225, 0.052)]], barrel, root, at)
    lathe("deep", [(a * k, b) for a, b in dome(0.24, 0.045, 0.052)], coated, root, at)
    lathe("element", [(a * k, b) for a, b in dome(0.47, 0.085, 0.1)], front, root, at)
    lathe("cover", [(a * k, b) for a, b in [(0.846, 0.214), *dome(0.84, 0.012, 0.216), ]], cover, root, at)


def build() -> bpy.types.Object:
    device = phone("graphite", "pro")
    # Swap the catalogue's plain lenses for ones that hold up close.
    for thing in list(bpy.data.objects):
        if thing.parent == device and thing.type == "MESH":
            bpy.data.objects.remove(thing)
    for x, down in LENSES:
        fine_lens(device, x, down, 0.9)
    lamp = material("lamp", "#d9cdb4", Roughness=0.3, Coat_Weight=1.0)
    at = (BODY.width / 2 - 3.75, FACE - 0.02, BODY.height / 2 - 1.2)
    lathe("flash", [(0.23, 0), (0.23, 0.03), (0.215, 0.04), (0.2, 0.034), (0.0001, 0.034)], lamp, device, at)
    for name, scale, strength in (("back", 60, 0.35), ("plateau", 60, 0.16), ("frame", 80, 0.3)):
        grain(bpy.data.materials[name], scale, strength)
    bpy.data.materials["plateau"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.3
    device.location = (0, 0, BODY.height / 2)
    return device


def studio() -> bpy.types.Scene:
    scene = start("#1b1917", 0.5, False)
    scene.view_settings.exposure = 0.35
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = False
    floor = material("floor", "#262320", Roughness=0.34)
    wall = material("wall", "#3d3b38", Roughness=0.95)
    bpy.ops.mesh.primitive_plane_add(size=300)
    bpy.context.object.data.materials.append(floor)
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 60, 0), rotation=(math.radians(90), 0, 0))
    bpy.context.object.data.materials.append(wall)
    return scene


def light() -> None:
    top = BODY.height
    # A long warm strip behind the right shoulder draws the edge of the phone.
    area((17, 9, 11), (0, 0, 8), 2.2, 3000, "#ffb673", 20)
    # A tall panel from the front left shapes the glass, and a wide one overhead fills it.
    area((-22, -13, 17), (0, 0, 9), 7, 2500, "#fff0e0", 20)
    area((-8, -14, top + 16), (0, 0, top - 3), 12, 900, "#fff1e2", 7)
    # Two narrow strips give the lenses smaller, sharper reflections.
    area((-9, -22, top + 5), (0, 0, top - 2), 1.0, 420, "#e9ece9", 12)
    area((-26, -7, top + 3), (0, 0, top - 2), 1.4, 1500, "#ffb877", 16)
    # A low pool of amber on the wall behind, so the dark has depth.
    for start_at, aim, power, width in (((30, 6, 4), (16, 60, 13), 52000, 66), ((-30, 10, 30), (-8, 60, 22), 20000, 90)):
        pool = bpy.data.lights.new("pool", "SPOT")
        pool.energy, pool.color, pool.spot_size, pool.spot_blend = power, linear("#f0bd92")[:3], math.radians(width), 1.0
        pool.shadow_soft_size = 4
        thing = bpy.data.objects.new("pool", pool)
        thing.location = start_at
        thing.rotation_euler = (Vector(aim) - thing.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(thing)


def ease(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


class Path:
    """Where the camera is at any point from 0 (the whole phone) to 1 (one lens)."""

    # progress, height of what the camera sees, sideways angle, upward angle, how far the aim has moved to the lens
    KEYS = [(0, None, 0, 2.5, 0.0), (1 / 3, 8.2, -9, 7, 0.84), (2 / 3, 4.3, -20, 13, 0.95), (1, 2.0, -35, 15, 1.0)]

    def __init__(self, shape: str, device: bpy.types.Object) -> None:
        self.shape = SHAPES[shape]
        self.aspect = self.shape["size"][0] / self.shape["size"][1]
        bpy.context.view_layer.update()
        self.lens = device.matrix_world @ Vector((TARGET[0], FACE + 0.12, BODY.height / 2 - TARGET[1]))
        self.centre = Vector((0, 0, BODY.height / 2))
        data = bpy.data.cameras.new("camera")
        data.sensor_fit, data.sensor_height, data.lens = "VERTICAL", 24, 92
        data.clip_start = 0.05
        self.thing = bpy.data.objects.new("camera", data)
        bpy.context.collection.objects.link(self.thing)
        bpy.context.scene.camera = self.thing

    def value(self, index: int, t: float) -> float:
        """A smooth curve through the keys, so the move never jolts at a stop."""
        keys = [(k[0], math.log(k[1] * self.shape["reach"] if k[1] else self.shape["tall"]) if index == 1 else k[index]) for k in self.KEYS]
        xs, ys = [k[0] for k in keys], [k[1] for k in keys]
        slopes = [0.0] + [(ys[i + 1] - ys[i - 1]) / (xs[i + 1] - xs[i - 1]) for i in range(1, len(xs) - 1)] + [0.0]
        if index == 1:
            slopes[0], slopes[-1] = (ys[1] - ys[0]) / (xs[1] - xs[0]), (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
        i = min(max(sum(t >= x for x in xs) - 1, 0), len(xs) - 2)
        width = xs[i + 1] - xs[i]
        u = (t - xs[i]) / width
        a, b = ys[i], ys[i + 1]
        return (
            (2 * u**3 - 3 * u**2 + 1) * a + (u**3 - 2 * u**2 + u) * width * slopes[i]
            + (-2 * u**3 + 3 * u**2) * b + (u**3 - u**2) * width * slopes[i + 1]
        )

    def place(self, t: float) -> None:
        seen = math.exp(self.value(1, t))
        aim = self.centre.lerp(self.lens, min(self.value(4, t), 1))
        distance = seen * self.thing.data.lens / 24
        across, up = math.radians(self.value(2, t)), math.radians(self.value(3, t))
        offset = Vector((math.sin(across) * math.cos(up), -math.cos(across) * math.cos(up), math.sin(up))) * distance
        self.thing.location = aim + offset
        self.thing.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()
        # The phone stands off centre in the first frame and is centred as the camera moves in.
        away = 1 - min(self.value(4, t), 1)
        x, y = self.shape["phone"]
        data = self.thing.data
        # Shift is counted in units of the longer side of the sensor fit.
        data.shift_x, data.shift_y = -(x - 0.5) * self.aspect * away, (y - 0.5) * away
        data.dof.use_dof = t > 0.02
        data.dof.focus_distance = (self.lens - self.thing.location).length
        # Blur grows with closeness, as it does for a real lens this near.
        data.dof.aperture_fstop = ease(9, 7.5, t)

    def lens_in_frame(self) -> tuple[float, float]:
        bpy.context.view_layer.update()
        spot = world_to_camera_view(bpy.context.scene, self.thing, self.lens)
        return round(spot.x, 5), round(1 - spot.y, 5)


def shoot(scene, name: str, size, samples: int, border=None) -> None:
    scene.cycles.samples = 24 if DRAFT else samples
    factor = 0.35 if DRAFT else 1
    scene.render.resolution_x, scene.render.resolution_y = (round(side * factor) for side in size)
    scene.render.use_border = scene.render.use_crop_to_border = border is not None
    if border:
        scene.render.border_min_x, scene.render.border_max_x = border
        scene.render.border_min_y, scene.render.border_max_y = 0, 1
    scene.render.filepath = str(OUT / f"{name}.png")
    if os.path.exists(scene.render.filepath) and not DRAFT:
        return
    bpy.ops.render.render(write_still=True)
    print("saved", name, flush=True)


def mask(scene, device, name: str, size, border=None) -> None:
    """The phone alone, as a cut-out."""
    others = [o for o in bpy.data.objects if o.type == "MESH" and o.parent != device]
    for thing in others:
        thing.hide_render = True
    scene.render.film_transparent, scene.render.image_settings.color_mode = True, "RGBA"
    shoot(scene, f"{name}-mask", size, 12, border)
    scene.render.film_transparent, scene.render.image_settings.color_mode = False, "RGB"
    for thing in others:
        thing.hide_render = False


def run(shape: str, parts: set[str]) -> None:
    scene = studio()
    device = build()
    straight = math.radians(180 + TURN)
    device.rotation_euler = (0, 0, straight)
    light()
    path = Path(shape, device)
    spec = SHAPES[shape]
    frames = []
    for index in range(LAST + 1):
        t = index / LAST
        path.place(t)
        x, y = path.lens_in_frame()
        frames.append({"x": x, "y": y, "scale": round(spec["tall"] / math.exp(path.value(1, t)), 5)})
    (OUT / f"{shape}.json").write_text(json.dumps(frames))

    for index in range(LAST + 1):
        stop = index % STEPS == 0
        if ("still" if stop else "move") in parts:
            path.place(index / LAST)
            shoot(scene, f"{shape}-move-{index:02d}", *((spec["still"], 30) if stop else (spec["size"], 16)))
    path.place(0)
    if "still" in parts:
        mask(scene, device, f"{shape}-move-00", spec["still"])
    if "tilt" in parts and shape == "wide":
        for index in range(-TILT, TILT + 1):
            device.rotation_euler = (0, 0, straight + math.radians(TILT_DEGREES * index / TILT))
            shoot(scene, f"{shape}-tilt-{index + TILT:02d}", spec["still"], 20, spec["crop"])
            mask(scene, device, f"{shape}-tilt-{index + TILT:02d}", spec["still"], spec["crop"])
        device.rotation_euler = (0, 0, straight)
    if "plate" in parts:
        for thing in bpy.data.objects:
            if thing.parent == device:
                thing.hide_render = True
        shoot(scene, f"{shape}-plate", spec["size"], 24)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = ONLY & set(SHAPES) or set(SHAPES)
    for screen in sorted(wanted, reverse=True):
        run(screen, ONLY - set(SHAPES) or {"plate", "still", "move", "tilt"})
