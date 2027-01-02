"""Render the dark home page hero and its camera move from a product's own 3D model.

The chair is in the catalogue: Stone & Beam Leila Tufted Leather Armchair, listing B07P5LMG21. Its model
is from Amazon Berkeley Objects (Amazon.com, CC BY 4.0). Only the studio, the lights and the camera are ours.

    curl -O https://amazon-berkeley-objects.s3.amazonaws.com/3dmodels/original/1/B07P5LMG21.glb
    python render_cinema.py OUT_DIR [--draft] [wide|tall] [plate|still|move|tilt ...]

MODEL names the .glb file and defaults to the one in the current folder.

For each shape of screen it writes:
    SHAPE-plate      the empty studio
    SHAPE-move-NN    the camera's path from the whole chair to the grain of its leather
    SHAPE-tilt-NN    the chair turned a few degrees either way (wide only), cropped to the chair
    SHAPE-*-mask     where the chair is, so type can sit behind it
    SHAPE.json       where the leather button falls in each frame, so the site can move smoothly between them
"""

from __future__ import annotations

import json
import math
import os

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from render_devices import DRAFT, ONLY, OUT, area, linear, material, start

MODEL = os.environ.get("MODEL", "B07P5LMG21.glb")
SCALE = 14.0  # one metre, in the studio's units
TOP = 11.7  # the chair's height in those units
STEPS = 5  # frames between one stop and the next
STOPS = 4
LAST = STEPS * (STOPS - 1)
TILT = 6  # frames each side of straight on
TILT_DEGREES = 4.0
TURN = 24.0
# A button in the tufted back, in the chair's own coordinates
TARGET = Vector((-1.33, 3.5, 9.72))

SHAPES = {
    # size in motion, size at a stop, where the chair stands, height the first frame sees,
    # how much more the closer frames see, and the crop kept for tilt frames
    "wide": {"size": (1280, 720), "still": (1920, 1080), "chair": (0.665, 0.5), "tall": 21.5, "reach": 1.0, "crop": (0.38, 0.95)},
    "tall": {"size": (880, 1100), "still": (1280, 1600), "chair": (0.5, 0.6), "tall": 28, "reach": 1.3, "crop": (0.0, 1.0)},
}


def build() -> bpy.types.Object:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=MODEL)
    chair = next(thing for thing in bpy.data.objects if thing not in before and thing.type == "MESH")
    place = chair.matrix_world.copy()
    chair.parent = None
    chair.rotation_mode = "XYZ"
    chair.data.transform(place)
    chair.matrix_world.identity()
    low = [min(v.co[i] for v in chair.data.vertices) for i in range(3)]
    high = [max(v.co[i] for v in chair.data.vertices) for i in range(3)]
    for vertex in chair.data.vertices:
        vertex.co = Vector(((vertex.co.x - (low[0] + high[0]) / 2), vertex.co.y - (low[1] + high[1]) / 2, vertex.co.z - low[2])) * SCALE
    return chair


def studio() -> bpy.types.Scene:
    scene = start("#1b1917", 0.5, False)
    scene.view_settings.exposure = 1.0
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
    top = TOP
    # A long warm strip behind the right shoulder draws the edge of the chair.
    area((17, 9, 11), (0, 0, 8), 2.2, 1900, "#ffbf85", 20)
    # A broad, weak panel in front keeps the seat from going black.
    area((4, -28, 10), (0, 0, 5), 12, 1000, "#fff3e8", 30)
    # A tall panel from the front left shapes the leather, and a wide one overhead fills it.
    area((-22, -13, 17), (0, 0, 9), 7, 2700, "#fff3e8", 20)
    area((-8, -14, top + 16), (0, 0, top - 3), 12, 1100, "#fff5ec", 9)
    # Two narrow strips pick out the folds.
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
    """Where the camera is at any point from 0 (the whole chair) to 1 (the leather around one button)."""

    # progress, height of what the camera sees, sideways angle, upward angle, how far the aim has moved to the button
    KEYS = [(0, None, 0, 2.5, 0.0), (1 / 3, 8.6, 4, 9, 0.84), (2 / 3, 3.7, 14, 14, 1.0), (1, 1.5, 32, 20, 1.0)]

    def __init__(self, shape: str, device: bpy.types.Object) -> None:
        self.shape = SHAPES[shape]
        self.aspect = self.shape["size"][0] / self.shape["size"][1]
        bpy.context.view_layer.update()
        self.button = device.matrix_world @ TARGET
        self.centre = Vector((0, 0, TOP / 2))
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
        aim = self.centre.lerp(self.button, min(self.value(4, t), 1))
        distance = seen * self.thing.data.lens / 24
        across, up = math.radians(self.value(2, t)), math.radians(self.value(3, t))
        offset = Vector((math.sin(across) * math.cos(up), -math.cos(across) * math.cos(up), math.sin(up))) * distance
        self.thing.location = aim + offset
        self.thing.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()
        # The chair stands off centre in the first frame and is centred as the camera moves in.
        away = 1 - min(self.value(4, t), 1)
        x, y = self.shape["chair"]
        data = self.thing.data
        # Shift is counted in units of the longer side of the sensor fit.
        data.shift_x, data.shift_y = -(x - 0.5) * self.aspect * away, (y - 0.5) * away
        data.dof.use_dof = t > 0.02
        data.dof.focus_distance = (self.button - self.thing.location).length
        # Blur grows with closeness, as it does for a real lens this near.
        data.dof.aperture_fstop = ease(9, 7.5, t)

    def button_in_frame(self) -> tuple[float, float]:
        bpy.context.view_layer.update()
        spot = world_to_camera_view(bpy.context.scene, self.thing, self.button)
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
    """The chair alone, as a cut-out."""
    others = [o for o in bpy.data.objects if o.type == "MESH" and o != device]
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
    straight = math.radians(TURN)
    device.rotation_euler = (0, 0, straight)
    light()
    path = Path(shape, device)
    spec = SHAPES[shape]
    frames = []
    for index in range(LAST + 1):
        t = index / LAST
        path.place(t)
        x, y = path.button_in_frame()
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
        device.hide_render = True
        shoot(scene, f"{shape}-plate", spec["size"], 24)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = ONLY & set(SHAPES) or set(SHAPES)
    for screen in sorted(wanted, reverse=True):
        run(screen, ONLY - set(SHAPES) or {"plate", "still", "move", "tilt"})
