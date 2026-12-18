"""Pollinations for Blender: generate textures and reference images from a prompt.

The add-on signs in to Pollinations with the device flow, so the artist pays for
each image from their own Pollinations balance, and applies generated images as
materials on the selected objects.
"""

from .polli import props, ui
from .polli import prefs as polli_prefs
from .polli import operators, runner

modules = (
    props,
    polli_prefs,
    operators,
    ui,
    runner,
)


def register():
    for module in modules:
        module.register()


def unregister():
    for module in reversed(modules):
        module.unregister()
