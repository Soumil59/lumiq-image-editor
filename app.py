from flask import Flask, request, jsonify, send_from_directory
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
import io, base64, os, numpy as np

app = Flask(__name__, static_folder='static')

PRESETS = {
    "natural": dict(brightness=1.08, contrast=1.10, saturation=1.15, sharpness=1.20, shadow=0.08, clarity=0.10, dark=False),
    "vivid":   dict(brightness=1.10, contrast=1.20, saturation=1.50, sharpness=1.30, shadow=0.05, clarity=0.15, dark=False),
    "film":    dict(brightness=0.96, contrast=1.25, saturation=0.85, sharpness=1.10, shadow=0.15, clarity=0.08, dark=False),
    "crisp":   dict(brightness=1.05, contrast=1.15, saturation=1.20, sharpness=1.60, shadow=0.03, clarity=0.20, dark=False),
    "dark":    dict(brightness=0.82, contrast=1.30, saturation=1.10, sharpness=1.20, shadow=0.00, clarity=0.12, dark=True),
}

def apply_shadow_lift(img: Image.Image, amount: float) -> Image.Image:
    """Brighten dark regions while leaving highlights alone."""
    if amount <= 0:
        return img
    arr = np.array(img).astype(np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    mask = np.clip(1.0 - lum / 255.0, 0, 1)[..., np.newaxis]
    lift = mask * amount * 60
    arr = np.clip(arr + lift, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)

def apply_clarity(img: Image.Image, amount: float) -> Image.Image:
    """Unsharp-mask style midtone contrast boost."""
    if amount <= 0:
        return img
    blurred = img.filter(ImageFilter.GaussianBlur(radius=3))
    arr   = np.array(img).astype(np.float32)
    blur  = np.array(blurred).astype(np.float32)
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2])
    mid_mask = np.clip((lum - 60) / 140.0, 0, 1)[..., np.newaxis]
    diff = (arr - blur) * amount * mid_mask
    result = np.clip(arr + diff, 0, 255).astype(np.uint8)
    return Image.fromarray(result)

def apply_dark_mood(img: Image.Image) -> Image.Image:
    """
    Dark preset: deepen blues/cyans in sky regions, crush highlights,
    add a subtle cool-blue tint to bright areas (clouds/sky feel).
    """
    arr = np.array(img).astype(np.float32)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]

    # Detect sky-like pixels: blue-dominant AND bright
    lum = 0.299*r + 0.587*g + 0.114*b
    is_sky = ((b > r * 1.05) | (b > g * 1.02)) & (lum > 80)
    is_sky_f = is_sky.astype(np.float32)[..., np.newaxis]

    # Deepen sky: pull blues down, cool the greens
    arr[..., 0] = np.where(is_sky, np.clip(r * 0.80, 0, 255), r)
    arr[..., 1] = np.where(is_sky, np.clip(g * 0.85, 0, 255), g)
    arr[..., 2] = np.where(is_sky, np.clip(b * 0.90, 0, 255), b)

    # Global highlight crush — bring very bright pixels down slightly
    highlight_mask = np.clip((lum - 180) / 75.0, 0, 1)[..., np.newaxis]
    arr = arr * (1.0 - highlight_mask * 0.15)

    # Subtle cool blue tint to bright (cloud) areas
    cloud_mask = np.clip((lum - 200) / 55.0, 0, 1)[..., np.newaxis]
    arr[..., 0] = np.clip(arr[..., 0] - cloud_mask[..., 0] * 10, 0, 255)
    arr[..., 2] = np.clip(arr[..., 2] + cloud_mask[..., 0] * 8,  0, 255)

    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

def enhance_image(img: Image.Image, settings: dict) -> Image.Image:
    img = img.convert("RGB")

    # Order matters: shadow lift → brightness → contrast → saturation → clarity → sharpness → dark mood
    img = apply_shadow_lift(img, settings.get("shadow", 0))

    img = ImageEnhance.Brightness(img).enhance(settings.get("brightness", 1.0))
    img = ImageEnhance.Contrast(img).enhance(settings.get("contrast", 1.0))
    img = ImageEnhance.Color(img).enhance(settings.get("saturation", 1.0))

    img = apply_clarity(img, settings.get("clarity", 0))
    img = ImageEnhance.Sharpness(img).enhance(settings.get("sharpness", 1.0))

    if settings.get("dark", False):
        img = apply_dark_mood(img)

    return img

def img_to_base64(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/enhance", methods=["POST"])
def enhance():
    try:
        data = request.json
        image_b64 = data["image"].split(",")[1]
        img_bytes = base64.b64decode(image_b64)
        img = Image.open(io.BytesIO(img_bytes))

        preset_name = data.get("preset", "natural")
        if preset_name in PRESETS:
            settings = PRESETS[preset_name].copy()
        else:
            settings = PRESETS["natural"].copy()

        # Override with custom slider values if provided
        for key in ["brightness", "contrast", "saturation", "sharpness", "shadow", "clarity"]:
            if key in data:
                settings[key] = float(data[key])

        enhanced = enhance_image(img, settings)

        return jsonify({"result": img_to_base64(enhanced), "status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/presets", methods=["GET"])
def get_presets():
    return jsonify(list(PRESETS.keys()))

if __name__ == "__main__":
    os.makedirs("static", exist_ok=True)
    app.run(debug=False, port=5050)
