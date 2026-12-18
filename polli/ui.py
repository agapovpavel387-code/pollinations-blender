"""The 3D Viewport sidebar panel."""

import bpy

from . import prefs, state


class POLLI_PT_panel(bpy.types.Panel):
    bl_label = "Pollinations"
    bl_idname = "POLLI_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pollinations"

    def draw(self, context):
        layout = self.layout
        props = context.scene.polli
        key = prefs.current_key(context)

        if key:
            header = layout.row(align=True)
            header.label(
                text=f"Signed in: {state.username}" if state.username else "Signed in",
                icon="USER",
            )
            header.operator("polli.sign_out", text="", icon="X", emboss=False)
        else:
            layout.operator("polli.sign_in", icon="USER")
            flow = state.device_flow
            if flow:
                box = layout.box()
                box.label(text="Approve in your browser:", icon="INFO")
                code = flow.get("user_code", "")
                if code:
                    box.label(text=f"Code: {code}")
                if flow.get("verification_uri_complete"):
                    box.label(text=flow["verification_uri_complete"][:42] + "...")

        layout.separator()

        column = layout.column(align=True)
        column.prop(props, "prompt", text="")
        column.prop(props, "model", text="")
        row = layout.row(align=True)
        row.prop(props, "size", text="")
        row.prop(props, "seed", text="")
        layout.prop(props, "target", text="")

        row = layout.row()
        row.scale_y = 1.5
        row.enabled = bool(key) and not props.busy
        row.operator("polli.generate", text="Generate", icon="SHADERFX")

        box = layout.box()
        box.label(
            text=props.status,
            icon="SORTTIME" if props.busy else "INFO",
        )

        row = layout.row()
        row.operator("polli.refresh_models", text="Refresh models", icon="FILE_REFRESH")


classes = (POLLI_PT_panel,)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
