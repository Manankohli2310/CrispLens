import os
import time
import urllib.request
from pathlib import Path
from io import BytesIO

# Import spaces before torch. On ZeroGPU this enables its CUDA registration
# mechanism so models can be placed on "cuda" at module startup.
import spaces
import cv2
import torch
import numpy as np
from PIL import Image, ImageFilter, ImageOps
from spandrel import ModelLoader

torch.set_num_threads(min(os.cpu_count() or 4, 8))

# On a ZeroGPU Space, spaces patches CUDA availability so this resolves to
# "cuda" at startup even though the physical GPU is attached only per request.
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"[CrispLens] Model device: {DEVICE}")

WEIGHTS_DIR = Path(__file__).resolve().parent / "weights"

MODELS_CONFIG = {
    "general": {
        "filename": "RealESRGAN_x4plus.pth",
        "url": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth",
        "name": "General Photo (Real-ESRGAN x4plus)",
    },
    "anime": {
        "filename": "RealESRGAN_x4plus_anime_6B.pth",
        "url": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth",
        "name": "Digital Art / Anime (Real-ESRGAN 6B)",
    },
}

_loaded_models = {}


def get_model(model_type: str = "general"):
    """Load a model once at module startup and register it with ZeroGPU."""
    if model_type not in MODELS_CONFIG:
        model_type = "general"

    if model_type in _loaded_models:
        return _loaded_models[model_type]

    WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
    config = MODELS_CONFIG[model_type]
    weight_path = WEIGHTS_DIR / config["filename"]

    if not weight_path.exists():
        print(f"[CrispLens] Downloading missing weights: {config['filename']}")
        urllib.request.urlretrieve(config["url"], str(weight_path))

    print(f"[CrispLens] Loading {config['name']} from {weight_path}")
    loader = ModelLoader(device=DEVICE)
    descriptor = loader.load_from_file(str(weight_path))
    model = descriptor.model
    model.eval()
    model.to(DEVICE)
    _loaded_models[model_type] = model
    print(f"[CrispLens] {config['name']} registered on {DEVICE}")
    return model


def _get_face_cascade():
    """Find OpenCV's frontal-face cascade, downloading it only if unavailable."""
    cascade_name = "haarcascade_frontalface_default.xml"
    local_path = WEIGHTS_DIR / cascade_name

    if local_path.exists():
        return cv2.CascadeClassifier(str(local_path))

    haar_dir = getattr(getattr(cv2, "data", None), "haarcascades", None)
    if haar_dir:
        bundled_path = Path(haar_dir) / cascade_name
        if bundled_path.exists():
            return cv2.CascadeClassifier(str(bundled_path))

    WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
    url = (
        "https://raw.githubusercontent.com/opencv/opencv/"
        "master/data/haarcascades/haarcascade_frontalface_default.xml"
    )
    urllib.request.urlretrieve(url, str(local_path))
    return cv2.CascadeClassifier(str(local_path))


def detect_faces(image_bytes: bytes) -> dict:
    """Lightweight CPU face pre-scan; does not run the super-resolution model."""
    try:
        pil_image = ImageOps.exif_transpose(
            Image.open(BytesIO(image_bytes))
        ).convert("RGB")

        width, height = pil_image.size
        if max(width, height) > 800:
            ratio = 800 / max(width, height)
            pil_image = pil_image.resize(
                (max(1, int(width * ratio)), max(1, int(height * ratio))),
                Image.Resampling.BILINEAR,
            )

        rgb_array = np.asarray(pil_image)
        gray = cv2.cvtColor(rgb_array, cv2.COLOR_RGB2GRAY)
        cascade = _get_face_cascade()

        if cascade.empty():
            return {"face_count": 0, "has_faces": False}

        faces = cascade.detectMultiScale(
            gray,
            scaleFactor=1.15,
            minNeighbors=5,
            minSize=(30, 30),
        )
        return {"face_count": int(len(faces)), "has_faces": len(faces) > 0}

    except Exception as exc:
        print(f"[CrispLens] Face detection error: {exc}")
        return {"face_count": 0, "has_faces": False}


def restore_faces(cv_image: np.ndarray) -> np.ndarray:
    """Apply the project's lightweight OpenCV portrait refinement."""
    try:
        cascade = _get_face_cascade()
        if cascade.empty():
            return cv_image

        gray = cv2.cvtColor(cv_image, cv2.COLOR_RGB2GRAY)
        faces = cascade.detectMultiScale(
            gray,
            scaleFactor=1.15,
            minNeighbors=5,
            minSize=(60, 60),
        )

        if len(faces) == 0:
            return cv_image

        result = cv_image.copy()

        for x, y, width, height in faces:
            pad_x = int(width * 0.15)
            pad_y = int(height * 0.20)
            x1 = max(0, x - pad_x)
            y1 = max(0, y - pad_y)
            x2 = min(cv_image.shape[1], x + width + pad_x)
            y2 = min(cv_image.shape[0], y + height + pad_y)

            face_roi = cv_image[y1:y2, x1:x2]
            if face_roi.size == 0:
                continue

            smooth_skin = cv2.bilateralFilter(
                face_roi, d=9, sigmaColor=75, sigmaSpace=75
            )
            gaussian = cv2.GaussianBlur(face_roi, (0, 0), sigmaX=1.5)
            sharp_face = cv2.addWeighted(face_roi, 1.4, gaussian, -0.4, 0)
            enhanced_face = cv2.addWeighted(
                sharp_face, 0.7, smooth_skin, 0.3, 0
            )

            mask = np.zeros(
                (y2 - y1, x2 - x1), dtype=np.float32
            )
            center = ((x2 - x1) // 2, (y2 - y1) // 2)
            axes = (
                max(1, (x2 - x1) // 2 - 4),
                max(1, (y2 - y1) // 2 - 4),
            )
            cv2.ellipse(mask, center, axes, 0, 0, 360, 1.0, -1)
            mask = cv2.GaussianBlur(mask, (31, 31), 11)
            mask_3ch = np.dstack([mask, mask, mask])

            original_region = result[y1:y2, x1:x2].astype(np.float32)
            blended = (
                enhanced_face.astype(np.float32) * mask_3ch
                + original_region * (1.0 - mask_3ch)
            )
            result[y1:y2, x1:x2] = np.clip(
                blended, 0, 255
            ).astype(np.uint8)

        return result

    except Exception as exc:
        print(f"[CrispLens] Face refinement skipped: {exc}")
        return cv_image


def upscale_tensor_tiled(
    img_tensor: torch.Tensor,
    model,
    tile_size: int = 256,
    tile_pad: int = 16,
    progress_callback=None,
) -> torch.Tensor:
    """Run x4 model inference tile-by-tile to limit peak memory usage."""
    _, _, height, width = img_tensor.shape
    model_scale = 4

    y_steps = list(range(0, height, tile_size))
    x_steps = list(range(0, width, tile_size))
    total_tiles = len(y_steps) * len(x_steps)

    if total_tiles == 1:
        with torch.no_grad():
            result = model(img_tensor)
        if progress_callback:
            progress_callback(1, 1, 0, "GPU inference completed")
        return result

    output = torch.zeros(
        (1, 3, height * model_scale, width * model_scale),
        dtype=img_tensor.dtype,
        device=img_tensor.device,
    )

    start_time = time.time()
    tile_count = 0

    for y in y_steps:
        for x in x_steps:
            tile_count += 1

            y1 = max(y - tile_pad, 0)
            x1 = max(x - tile_pad, 0)
            y2 = min(y + tile_size + tile_pad, height)
            x2 = min(x + tile_size + tile_pad, width)

            tile_input = img_tensor[:, :, y1:y2, x1:x2]
            with torch.no_grad():
                tile_output = model(tile_input)

            pad_top = (y - y1) * model_scale
            pad_left = (x - x1) * model_scale
            output_tile_h = min(tile_size, height - y) * model_scale
            output_tile_w = min(tile_size, width - x) * model_scale

            cropped = tile_output[
                :,
                :,
                pad_top:pad_top + output_tile_h,
                pad_left:pad_left + output_tile_w,
            ]

            output[
                :,
                :,
                y * model_scale:y * model_scale + output_tile_h,
                x * model_scale:x * model_scale + output_tile_w,
            ] = cropped

            if progress_callback:
                elapsed = time.time() - start_time
                average_tile_time = elapsed / tile_count
                remaining_tiles = total_tiles - tile_count
                eta = round(remaining_tiles * average_tile_time)
                progress_callback(
                    tile_count,
                    total_tiles,
                    eta,
                    f"GPU processing: tile {tile_count}/{total_tiles}",
                )

    return output


def enhance_image(
    image_bytes: bytes,
    model_type: str = "general",
    target_scale: int = 4,
    quality_mode: str = "balanced",
    clarity_boost: bool = True,
    face_restore: bool = False,
    output_format: str = "PNG",
    progress_callback=None,
):
    """Enhance an image and return (encoded_bytes, MIME type, metadata)."""
    start_time = time.time()

    if model_type not in MODELS_CONFIG:
        model_type = "general"
    if int(target_scale) not in (2, 4):
        raise ValueError("Upscale factor must be 2 or 4.")

    model = get_model(model_type)

    if progress_callback:
        progress_callback(0, 1, None, "Preparing image...")

    pil_image = ImageOps.exif_transpose(
        Image.open(BytesIO(image_bytes))
    )
    original_width, original_height = pil_image.size

    has_alpha = (
        pil_image.mode in ("RGBA", "LA")
        or (
            pil_image.mode == "P"
            and "transparency" in pil_image.info
        )
    )

    alpha_channel = None
    if has_alpha:
        rgba_image = pil_image.convert("RGBA")
        alpha_channel = rgba_image.getchannel("A")
        rgb_image = Image.merge("RGB", rgba_image.split()[:3])
    else:
        rgb_image = pil_image.convert("RGB")

    # Preserve the original project's balanced-mode input cap.
    if quality_mode == "balanced":
        max_dimension = 960
        if max(original_width, original_height) > max_dimension:
            ratio = max_dimension / max(original_width, original_height)
            new_size = (
                max(1, int(original_width * ratio)),
                max(1, int(original_height * ratio)),
            )
            print(
                "[CrispLens] Balanced mode resized input to "
                f"{new_size[0]}x{new_size[1]}."
            )
            rgb_image = rgb_image.resize(
                new_size, Image.Resampling.LANCZOS
            )
            if alpha_channel is not None:
                alpha_channel = alpha_channel.resize(
                    new_size, Image.Resampling.LANCZOS
                )

    image_array = np.asarray(rgb_image, dtype=np.float32) / 255.0
    image_tensor = (
        torch.from_numpy(image_array)
        .permute(2, 0, 1)
        .unsqueeze(0)
        .to(DEVICE)
    )

    with torch.no_grad():
        output_tensor = upscale_tensor_tiled(
            image_tensor,
            model,
            tile_size=256,
            tile_pad=16,
            progress_callback=progress_callback,
        )

    output_tensor = (
        output_tensor.squeeze(0)
        .permute(1, 2, 0)
        .clamp(0, 1)
        .cpu()
    )
    output_array = (
        output_tensor.numpy() * 255.0
    ).round().astype(np.uint8)

    if face_restore:
        if progress_callback:
            progress_callback(1, 1, 0, "Refining detected faces...")
        output_array = restore_faces(output_array)

    enhanced_image = Image.fromarray(output_array)

    if alpha_channel is not None:
        upscaled_alpha = alpha_channel.resize(
            enhanced_image.size, Image.Resampling.LANCZOS
        )
        enhanced_image = Image.merge(
            "RGBA", (*enhanced_image.split(), upscaled_alpha)
        )

    # Real-ESRGAN model is x4. For requested x2, downsample the x4 result.
    if int(target_scale) == 2:
        new_width = max(1, enhanced_image.width // 2)
        new_height = max(1, enhanced_image.height // 2)
        enhanced_image = enhanced_image.resize(
            (new_width, new_height), Image.Resampling.LANCZOS
        )

    if clarity_boost:
        if enhanced_image.mode == "RGBA":
            red, green, blue, alpha = enhanced_image.split()
            rgb = Image.merge("RGB", (red, green, blue))
            rgb = rgb.filter(
                ImageFilter.UnsharpMask(
                    radius=1.2, percent=120, threshold=3
                )
            )
            enhanced_image = Image.merge(
                "RGBA", (*rgb.split(), alpha)
            )
        else:
            enhanced_image = enhanced_image.filter(
                ImageFilter.UnsharpMask(
                    radius=1.2, percent=120, threshold=3
                )
            )

    output_width, output_height = enhanced_image.size
    execution_time = time.time() - start_time
    output_format = str(output_format).upper()
    output_buffer = BytesIO()

    if output_format in ("JPG", "JPEG"):
        if enhanced_image.mode == "RGBA":
            background = Image.new(
                "RGB", enhanced_image.size, (255, 255, 255)
            )
            background.paste(
                enhanced_image, mask=enhanced_image.getchannel("A")
            )
            enhanced_image = background
        else:
            enhanced_image = enhanced_image.convert("RGB")
        enhanced_image.save(
            output_buffer, format="JPEG", quality=95
        )
        mime_type = "image/jpeg"

    elif output_format == "WEBP":
        enhanced_image.save(
            output_buffer, format="WEBP", quality=95
        )
        mime_type = "image/webp"

    else:
        enhanced_image.save(output_buffer, format="PNG")
        mime_type = "image/png"

    metadata = {
        "exec_time": f"{execution_time:.2f}",
        "orig_w": original_width,
        "orig_h": original_height,
        "out_w": output_width,
        "out_h": output_height,
        "orig_mp": f"{(original_width * original_height) / 1_000_000:.2f}",
        "out_mp": f"{(output_width * output_height) / 1_000_000:.2f}",
        "model_name": MODELS_CONFIG[model_type]["name"]
        + (" + Face Restoration" if face_restore else ""),
    }

    if progress_callback:
        progress_callback(1, 1, 0, "Completed")

    return output_buffer.getvalue(), mime_type, metadata
