"""Render the two still scenes on the home page from products' own 3D models.

Every thing pictured is in the catalogue and its model is from Amazon Berkeley Objects (Amazon.com, CC BY 4.0):
    lamp   Stone & Beam Contemporary Rattan Table Lamp, B0825DWMTT
    trio   three dining chairs, B0853QJ6VS, B0857JM2NC and B0857JWY13
The rooms, lights and camera are ours.

    MODELS=folder_of_glb_files python render_scenes.py OUT_DIR [--draft] [lamp] [trio]
"""

from __future__ import annotations

import math
import os
from pathlib import Path

import bpy
from mathutils import Vector
from render_devices import DRAFT, ONLY, OUT, area, camera, linear, material, start

MODELS = Path(os.environ.get("MODELS", "."))


def stand(name: str, scale: float, at: tuple[float, float], turn: float) -> tuple[bpy.types.Object, Vector]:
    """One model on the floor, in the studio's units, and the size of it."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / f"{name}.glb"))
    thing = next(o for o in bpy.data.objects if o not in before and o.type == "MESH")
    place = thing.matrix_world.copy()
    thing.parent = None
    thing.rotation_mode = "XYZ"
    thing.data.transform(place)
    thing.matrix_world.identity()
    spots = [v.co for v in thing.data.vertices]
    low, high = (Vector(f(v[i] for v in spots) for i in range(3)) for f in (min, max))
    for vertex in thing.data.vertices:
        vertex.co = Vector((vertex.co.x - (low.x + high.x) / 2, vertex.co.y - (low.y + high.y) / 2, vertex.co.z - low.z)) * scale
    thing.location = (*at, 0)
    thing.rotation_euler = (0, 0, math.radians(turn))
    return thing, (high - low) * scale


def sweep(colour: str, roughness: float) -> None:
    """A floor that curves up into the wall, like a roll of studio paper."""
    depth, rise, steps = 40.0, 8.0, 24
    side = [(-60.0, 0.0), (depth - rise, 0.0)]
    side += [(depth - rise + rise * math.sin(a), rise - rise * math.cos(a)) for a in (math.pi / 2 * i / steps for i in range(1, steps + 1))]
    side.append((depth, 80.0))
    points = [(x, y, z) for y, z in side for x in (-120, 120)]
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(side) - 1)]
    mesh = bpy.data.meshes.new("sweep")
    mesh.from_pydata(points, [], faces)
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    mesh.materials.append(material("paper", colour, Roughness=roughness))
    bpy.context.collection.objects.link(bpy.data.objects.new("sweep", mesh))


def light_up(thing: bpy.types.Object, low: float, high: float) -> None:
    """The model's shade is solid, so the cloth is given the glow a lit bulb would put in it, brightest in the middle."""
    tree = thing.data.materials[0].node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    spot = tree.nodes.new("ShaderNodeNewGeometry")
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    span = tree.nodes.new("ShaderNodeMapRange")
    span.inputs["From Min"].default_value, span.inputs["From Max"].default_value = low - 0.01, high
    stops = ramp.color_ramp.elements
    stops[0].position, stops[0].color = 0.0, (0, 0, 0, 1)
    stops[1].position, stops[1].color = 1.0, linear("#a8622b")
    for place, colour in ((0.004, "#d98f4e"), (0.3, "#ffd09a"), (0.55, "#f3b577")):
        stops.new(place).color = linear(colour)
    tree.links.new(spot.outputs["Position"], split.inputs[0])
    tree.links.new(split.outputs["Z"], span.inputs["Value"])
    tree.links.new(span.outputs[0], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = 1.15


def finish(scene, name: str, size: tuple[int, int], samples: int) -> None:
    factor = 0.35 if DRAFT else 1
    scene.render.resolution_x, scene.render.resolution_y = (round(side * factor) for side in size)
    scene.cycles.samples = 24 if DRAFT else samples
    scene.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("saved", name, flush=True)


def lamp() -> None:
    scene = start("#1b1a17", 0.12, False)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = False
    sweep("#35352f", 0.6)
    thing, size = stand("B0825DWMTT", 18, (0, 0), 20)
    light_up(thing, size.z * 0.553, size.z)
    # The bulb itself, and the light it throws back from the wall.
    shade = size.z * 0.74
    bulb = bpy.data.lights.new("bulb", "POINT")
    bulb.energy, bulb.color, bulb.shadow_soft_size = 2200, linear("#ffc68a")[:3], 0.5
    place = bpy.data.objects.new("bulb", bulb)
    place.location = (0, 0, shade)
    bpy.context.collection.objects.link(place)
    # The glow it throws on the paper behind.
    area((0, 14, 9), (0, 34, 9), 7, 2600, "#ffb877", 7)
    area((-16, -14, 15), (0, 0, 5), 7, 900, "#fff1e2", 14)
    area((15, 6, 9), (0, 0, 5), 2, 700, "#ffcf9f", 14)
    camera((0, -46, 7.5), (0, 0, size.z * 0.5), 96, shift=(-0.04, 0.0))
    finish(scene, "lamp", (1600, 1600), 90)


def trio() -> None:
    scene = start("#f3efe7", 0.55, False)
    scene.view_settings.exposure = 0.45
    sweep("#efebe3", 0.9)
    for name, x, y, turn in (("B0853QJ6VS", -9.4, 0.8, 28), ("B0857JM2NC", 0, -0.6, -18), ("B0857JWY13", 9.4, 0.8, -32)):
        stand(name, 10, (x, y), turn)
    area((-20, -16, 24), (0, 0, 3), 12, 4200, "#fff6ea", 12)
    area((22, -18, 12), (0, 0, 3), 16, 900, "#ffffff", 16)
    camera((0, -60, 11), (0, 0, 4.0), 74)
    finish(scene, "trio", (1800, 1200), 70)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, scene in (("lamp", lamp), ("trio", trio)):
        if not ONLY or name in ONLY:
            scene()
