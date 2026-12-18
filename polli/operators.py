"""Operators: sign in, sign out, generate an image, refresh the model list."""

import bpy

from . import api, auth, image_apply, prefs, runner, state
from .props import size_dimensions


def open_url(url):
    if not url:
        return
    try:
        bpy.ops.wm.url_open(url=url)
        return
    except Exception:
        pass
    try:
        import webbrowser

        webbrowser.open(url)
    except Exception:
        pass


def _status(context, text):
    context.scene.polli.status = text


def _failure(context):
    def on_error(error):
        context.scene.polli.busy = False
        state.device_flow = None
        _status(context, getattr(error, "message", str(error)))

    return on_error


class POLLI_OT_sign_in(bpy.types.Operator):
    bl_idname = "polli.sign_in"
    bl_label = "Sign in to Pollinations"
    bl_description = "Approve access in your browser; Blender receives a scoped key and pays from your balance"

    def execute(self, context):
        props = context.scene.polli
        if state.busy:
            self.report({"WARNING"}, "A request is already running.")
            return {"CANCELLED"}
        preferences = prefs.get_preferences(context)
        props.busy = True
        _status(context, "Requesting a sign-in code...")

        def on_flow(flow):
            state.device_flow = flow
            code = flow.get("user_code", "")
            url = flow.get("verification_uri_complete") or flow.get("verification_uri", "")
            _status(context, f"Approve in the browser, code {code}")
            open_url(url)
            runner.submit(
                lambda: auth.wait_for_key(
                    flow["device_code"],
                    interval=flow.get("interval", 5),
                    expires_in=flow.get("expires_in", 1800),
                ),
                on_key,
                on_error,
            )

        def on_key(key):
            state.device_flow = None
            state.api_key = key
            prefs.remember(context, key)
            props.busy = False
            _status(context, "Signed in. Fetching your account and models...")
            runner.submit(lambda: api.userinfo(key), on_user, lambda error: None)
            runner.submit(api.fetch_models, on_models, lambda error: None)

        def on_user(info):
            name = info.get("preferred_username") or info.get("name")
            if name:
                state.username = name
                _status(context, f"Signed in as {name}.")

        def on_models(models):
            state.models = models
            _status(context, f"Signed in. {len(models)} image models available.")

        runner.submit(
            lambda: auth.start(
                app_key=(preferences.app_key or None) if preferences else None,
                budget=preferences.budget if preferences else None,
                expiry=preferences.expiry if preferences else None,
            ),
            on_flow,
            _failure(context),
        )
        return {"FINISHED"}


class POLLI_OT_sign_out(bpy.types.Operator):
    bl_idname = "polli.sign_out"
    bl_label = "Sign out"
    bl_description = "Forget the key for this session (revoke it in the dashboard to remove access)"

    def execute(self, context):
        preferences = prefs.get_preferences(context)
        state.clear_login()
        state.models = []
        if preferences:
            preferences.api_key = ""
        _status(context, "Signed out.")
        return {"FINISHED"}


class POLLI_OT_generate(bpy.types.Operator):
    bl_idname = "polli.generate"
    bl_label = "Generate"
    bl_description = "Generate an image from the prompt and put it in the scene"

    def execute(self, context):
        props = context.scene.polli
        key = prefs.current_key(context)
        if not key:
            _status(context, "Sign in to Pollinations first.")
            return {"CANCELLED"}
        prompt = props.prompt.strip()
        if not prompt:
            _status(context, "Write a prompt first.")
            return {"CANCELLED"}
        if state.busy:
            self.report({"WARNING"}, "A request is already running.")
            return {"CANCELLED"}

        width, height = size_dimensions(props.size)
        model = props.model or None
        seed = props.seed
        target = props.target
        props.busy = True
        _status(context, f"Generating {width} x {height} with {model or 'the default model'}...")

        def on_image(data):
            props.busy = False
            try:
                image = image_apply.load_image(data, image_apply.make_name(prompt))
            except Exception as error:  # noqa: BLE001 - the panel shows the reason
                _status(context, f"Could not load the generated image: {error}")
                return
            if target == "MATERIAL":
                applied = image_apply.apply_material(context, image)
                if applied:
                    _status(context, f"Done: {image.name} on {applied} object(s).")
            else:
                _status(context, f"Done: {image.name}.")

        runner.submit(
            lambda: api.generate_image(
                key,
                prompt,
                model=model,
                width=width,
                height=height,
                seed=seed,
            ),
            on_image,
            _failure(context),
        )
        return {"FINISHED"}


class POLLI_OT_refresh_models(bpy.types.Operator):
    bl_idname = "polli.refresh_models"
    bl_label = "Refresh models"
    bl_description = "Fetch the current image models and prices"

    def execute(self, context):
        props = context.scene.polli
        _status(context, "Fetching models...")

        def on_models(models):
            state.models = models
            _status(context, f"{len(models)} image models available.")

        runner.submit(api.fetch_models, on_models, _failure(context))
        return {"FINISHED"}


classes = (
    POLLI_OT_sign_in,
    POLLI_OT_sign_out,
    POLLI_OT_generate,
    POLLI_OT_refresh_models,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
