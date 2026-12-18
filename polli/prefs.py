"""Add-on preferences: optional App Key, and whether to keep the key on disk."""

import bpy

from . import state


def _package():
    return __package__.rsplit(".", 1)[0]


class PolliPreferences(bpy.types.AddonPreferences):
    bl_idname = _package()

    app_key: bpy.props.StringProperty(
        name="App Key",
        description=(
            "Optional pk_... App Key from enter.pollinations.ai/keys. It shows your "
            "app name on the consent screen and attributes usage to your account"
        ),
        default="",
        subtype="PASSWORD",
    )
    budget: bpy.props.IntProperty(
        name="Budget (USD)",
        description="Suggested spending limit for the key, pre-filled on the consent screen",
        default=5,
        min=1,
        max=10,
    )
    expiry: bpy.props.IntProperty(
        name="Key lifetime (days)",
        description="Suggested lifetime, pre-filled on the consent screen",
        default=7,
        min=1,
        max=365,
    )
    remember_key: bpy.props.BoolProperty(
        name="Remember the key in this add-on's preferences",
        description="Off by default: the key is kept in memory for this session only",
        default=False,
    )
    api_key: bpy.props.StringProperty(
        name="Saved key",
        description="Stored in Blender's user preferences when Remember is on",
        default="",
        subtype="PASSWORD",
    )

    def draw(self, context):
        layout = self.layout
        column = layout.column()
        column.prop(self, "app_key")
        row = column.row(align=True)
        row.prop(self, "budget")
        row.prop(self, "expiry")
        column.prop(self, "remember_key")
        if self.remember_key:
            column.prop(self, "api_key")


def get_preferences(context=None):
    context = context or bpy.context
    addon = context.preferences.addons.get(_package())
    return addon.preferences if addon else None


def current_key(context=None):
    """The key for this session, falling back to the saved one when Remember is on."""
    if state.api_key:
        return state.api_key
    preferences = get_preferences(context)
    if preferences and preferences.remember_key and preferences.api_key:
        state.api_key = preferences.api_key
    return state.api_key


def remember(context, key):
    preferences = get_preferences(context)
    if preferences and preferences.remember_key:
        preferences.api_key = key or ""


def register():
    bpy.utils.register_class(PolliPreferences)


def unregister():
    bpy.utils.unregister_class(PolliPreferences)
