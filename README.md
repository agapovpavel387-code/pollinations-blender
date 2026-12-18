# Pollinations for Blender

[![Made with pollinations.ai](https://raw.githubusercontent.com/pollinations/pollinations/main/packages/ui/src/brand/badge-made-with.svg)](https://pollinations.ai/?ref=badge)

Generate images from a prompt inside Blender and use them as textures or reference
images, without leaving the 3D Viewport. Every artist signs in with their own
Pollinations account and pays from their own balance; quest credit is spent first
when the account has some.

![The Pollinations panel in the 3D Viewport sidebar](screenshots/blender-panel.png)

## What it does

- **Prompt to texture.** Type a prompt, pick a model and a size, press **Generate**.
  The image is downloaded, packed into the `.blend` file and put on the selected
  meshes as a Principled BSDF base colour (or kept as an image datablock only).
- **Blender stays responsive.** Requests run on a background thread and the result
  is applied on the main thread through a timer, so the UI never blocks.
- **Sign in once.** The add-on starts the Pollinations device flow, opens the
  approval page in your browser and receives a scoped key with a suggested budget
  and lifetime. You can sign out at any time; revoke the key in the dashboard to
  cut access completely.
- **Optional App Key.** Set a `pk_...` App Key in the add-on preferences to show
  your app name on the consent screen and attribute usage to your account.

## Requirements

- Blender **4.2** or newer (tested on 4.2.9 LTS).
- A Pollinations account with credit. Quest credit counts and is used before
  paid balance.

## Install

1. Download `pollinations-0.1.0.zip` from the
   [latest release](https://github.com/agapovpavel387-code/pollinations-blender/releases/latest).
2. In Blender open **Edit → Preferences → Get Extensions**.
3. Open the dropdown in the top right corner of that tab and choose
   **Install from Disk…**, then pick the zip you downloaded.
4. Make sure the add-on is enabled: **Edit → Preferences → Add-ons → Pollinations**.
5. In the 3D Viewport press **N** and open the **Pollinations** tab in the sidebar.

## Sign in

1. Press **Sign in** in the Pollinations panel.
2. Blender opens the approval page in your browser. If it does not open, copy the
   code shown in the panel to <https://enter.pollinations.ai/device>.
3. Approve the request. The panel switches to `Signed in as <name>` and fetches
   the image model list with current prices.

Optional: **Edit → Preferences → Add-ons → Pollinations**, set an App Key, a
suggested budget in USD and a key lifetime. `Remember the key` keeps the key in
Blender's preferences between sessions; without it the key lives in memory for
the session only.

## Generate and apply a texture

1. Select the mesh you want to texture (a material is put on every selected mesh;
   with nothing selected, the material is created and left in the file).
2. Open the **Pollinations** panel in the 3D Viewport sidebar.
3. Type a prompt. Short, concrete descriptions work best:
   `seamless mossy stone texture, top-down, even lighting`.
4. Pick a **Model** and a **Size**. Prices in the model list come from the
   Pollinations model list, cheapest first:

   | Size | Pixels | Use |
   | --- | --- | --- |
   | 512 x 512 | 512 × 512 | fast drafts |
   | 1024 x 1024 | 1024 × 1024 | square textures |
   | 768 x 1024 | 768 × 1024 | portrait references |
   | 1024 x 768 | 1024 × 768 | landscape references |
   | 1536 x 864 | 1536 × 864 | wide backdrops |

5. Choose **Put it on**: `Material on selected objects` or `Image datablock only`.
6. Optional: set a **Seed**. `-1` gives a new image every time; any other value
   reproduces the same image.
7. Press **Generate**. The status box shows progress while Blender stays usable.
8. The finished image is packed into the `.blend`, and the material uses it as the
   base colour with box-projected, repeating generated coordinates, which keeps
   seams small on hard-surface objects.

## When something goes wrong

The status box says what happened, for example:

| Message | What to do |
| --- | --- |
| `Sign in again: the key expired or was revoked.` | Press **Sign in** again. |
| `Not enough balance for this request. Top up Pollen or pick a cheaper model.` | Add credit or choose a cheaper model. |
| `This key is not allowed to use that model.` | Pick a different model. |
| `Pollinations is rate limiting this account. Wait a minute and retry.` | Wait and press **Generate** again. |
| `Network error: ...` | Check the connection; Blender keeps the prompt. |

**Refresh models** fetches the model list and prices again, for example after a
new model is released.

## Development

The extension lives at the repository root, so the layout matches Blender's
extension format:

```
__init__.py          register()/unregister() for the add-on
blender_manifest.toml
polli/api.py         image URL, model list, error messages
polli/auth.py        device flow: start, wait for the key
polli/runner.py      background thread + queue, applies results on the UI thread
polli/image_apply.py load and pack an image, build the material, apply it
polli/operators.py   sign in, sign out, generate, refresh models
polli/props.py       prompt, model, size, seed, target, status
polli/prefs.py       App Key, budget, lifetime, remembered key
polli/ui.py          the 3D Viewport panel
tests/test_addon.py  offline checks, run inside Blender
```

Run the checks (no network, no credit spent):

```sh
blender --background --python tests/test_addon.py
```

Build the installable zip:

```sh
blender --command extension build --source-dir . --output-dir dist
```

## License

MIT, see [LICENSE](LICENSE).
