"""Properties the panel edits: prompt, model, size, seed and where the image goes."""

import bpy

SIZES = (
    ("SQUARE_512", "512 x 512", "Fast draft of a texture idea", 512, 512),
    ("SQUARE_1024", "1024 x 1024", "Square texture", 1024, 1024),
    ("PORTRAIT_768", "768 x 1024", "Portrait reference", 768, 1024),
    ("LANDSCAPE_1024", "1024 x 768", "Landscape reference", 1024, 768),
    ("WIDE_1536", "1536 x 864", "Wide backdrop", 1536, 864),
)

TARGETS = (
    (
        "MATERIAL",
        "Material on selected objects",
        "Create a material with the image and put it on every selected object",
    ),
    (
        "IMAGE",
        "Image datablock only",
        "Load the image into the blend file without touching materials",
    ),
)

# Used before the model list arrives, and if it cannot be fetched.
FALLBACK_MODELS = (
    ("tongyi-mai/z-image-turbo", "Z-Image Turbo - $0.004", "Fast and cheap: good default for textures"),
    ("openmoss/moss-image", "Moss Image - $0.004", "Fast and cheap"),
    ("black-forest-labs/flux.1-schnell", "FLUX.1 Schnell - cheap", "Quick FLUX sketches"),
    ("qwen/qwen-image-2.1-turbo", "Qwen Image 2.1 Turbo - $0.016", "Detailed images"),
    ("google/gemini-nano-banana-3", "Nano Banana 3", "Strong prompt following"),
    ("stability-ai/stable-diffusion-3.5-large", "Stable Diffusion 3.5 Large - $0.08", "Classic SD look"),
)


def _model_label(model):
    title = model.get("title") or model.get("name")
    cost = model.get("cost")
    if cost is None:
        return title
    return f"{title} - ${cost:.3f}"


def model_items(self, context):
    if not state_models():
        return list(FALLBACK_MODELS)
    return [(model["name"], _model_label(model), model["name"]) for model in state_models()]


def state_models():
    from . import state

    return state.models


def size_dimensions(identifier):
    for key, _label, _tip, width, height in SIZES:
        if key == identifier:
            return width, height
    return 1024, 1024


class PolliProperties(bpy.types.PropertyGroup):
    prompt: bpy.props.StringProperty(
        name="Prompt",
        description="What the image should show. Short, concrete descriptions work best",
        default="",
    )
    model: bpy.props.EnumProperty(
        name="Model",
        description="Image model. Prices come from the Pollinations model list",
        items=model_items,
    )
    size: bpy.props.EnumProperty(
        name="Size",
        description="Resolution and aspect ratio",
        items=[(key, label, tip) for key, label, tip, _w, _h in SIZES],
        default="SQUARE_1024",
    )
    seed: bpy.props.IntProperty(
        name="Seed",
        description="-1 gives a new image each time; any other value reproduces the same image",
        default=-1,
        min=-1,
        max=2147483647,
    )
    target: bpy.props.EnumProperty(
        name="Put it on",
        description="What to do with the generated image",
        items=TARGETS,
        default="MATERIAL",
    )
    status: bpy.props.StringProperty(
        name="Status",
        description="What the add-on is doing",
        default="Sign in to start.",
    )
    busy: bpy.props.BoolProperty(
        name="Busy",
        description="A request is running",
        default=False,
    )


def register():
    bpy.utils.register_class(PolliProperties)
    bpy.types.Scene.polli = bpy.props.PointerProperty(type=PolliProperties)


def unregister():
    del bpy.types.Scene.polli
    bpy.utils.unregister_class(PolliProperties)
