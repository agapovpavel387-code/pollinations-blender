"""Session state shared by the panels and the background workers.

Keys live in memory only. They move to the add-on preferences only when the
artist ticks "Remember key", and never touch a URL, a log or a file on disk
unless that box is ticked.
"""

# The user-authorized `sk_...` key, valid until it expires or is revoked.
api_key = None

# Display name from /api/device/userinfo, when the profile scope was granted.
username = None

# Pending device flow: verification_uri_complete, user_code and device_code.
device_flow = None

# Image models from gen.pollinations.ai, cached for the model picker.
models = []

# True while an image request or a sign-in poll is in flight.
busy = False


def clear_login():
    global api_key, username, device_flow
    api_key = None
    username = None
    device_flow = None
