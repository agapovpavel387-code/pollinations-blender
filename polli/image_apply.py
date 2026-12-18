"""Turn generated image bytes into an image datablock and a material.

Blender only loads images from a path, so the bytes go through a temporary file
that is removed once the datablock is packed. The material maps the image with
generated coordinates and box projection, which also works on meshes that have
no UV map yet.
"""

import os
import tempfile
import time

import bpy


def make_name(prompt):
    words = "".join(character if character.isalnum() else " " for character in prompt).split()
    slug = "-".join(words[:5]).lower() or "image"
    return f"polli-{slug}-{int(time.time())}"


def load_image(data, name=None):
    """Create a packed image datablock from raw PNG/JPEG bytes."""
    name = name or make_name("image")
    directory = tempfile.mkdtemp(prefix="pollinations-")
    path = os.path.join(directory, "image")
    with open(path, "wb") as handle:
        handle.write(data)
    try:
        image = bpy.data.images.load(path, check_existing=False)
        image.name = name
        # Pack while the file still exists: Blender reads it lazily and pack()
        # needs the source path to be valid.
        image.pack()
    finally:
        try:
            os.remove(path)
            os.rmdir(directory)
        except OSError:
            pass
    return image


def make_material(image, name=None):
    """A Principled material whose base colour is the generated image."""
    material = bpy.data.materials.new(name or image.name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links

    principled = nodes.get("Principled BSDF")
    coordinates = nodes.new("ShaderNodeTexCoord")
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = image
    texture.projection = "BOX"
    texture.extension = "REPEAT"

    links.new(coordinates.outputs["Generated"], texture.inputs["Vector"])
    if principled:
        links.new(texture.outputs["Color"], principled.inputs["Base Color"])
        texture.location = (principled.location.x - 320, principled.location.y)

    material["pollinations_prompt_image"] = image.name
    return material


def textured_objects(context):
    objects = [obj for obj in context.selected_objects if obj.type == "MESH"]
    if objects:
        return objects
    active = context.view_layer.objects.active
    if active and active.type == "MESH":
        return [active]
    return []


def apply_material(context, image):
    """Put the image on the selected meshes. Returns how many objects were changed."""
    material = make_material(image)
    applied = 0
    for obj in textured_objects(context):
        if len(obj.data.materials) == 1:
            obj.data.materials[0] = material
        else:
            obj.data.materials.append(material)
            obj.active_material_index = len(obj.data.materials) - 1
        applied += 1
    if not applied:
        # Nothing was selected: leave the material for the artist to assign.
        context.scene.polli.status = (
            f"Done: {image.name}. Material '{material.name}' created - select a mesh to apply it."
        )
    return applied
