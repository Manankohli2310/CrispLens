import os
import tempfile
from pathlib import Path

# IMPORTANT: import spaces before torch or libraries that may initialize CUDA.
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
import spaces
import gradio as gr

from upscaler import enhance_image, detect_faces, get_model

APP_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = Path(tempfile.gettempdir()) / "crisplens_outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ZeroGPU requires models to be registered on "cuda" at module scope.
# get_model() uses ModelLoader(device=DEVICE), where DEVICE is "cuda"
# after importing spaces. Do not move model loading into the GPU handler.
print("[CrispLens] Preparing models for Hugging Face ZeroGPU...")
get_model("general")
get_model("anime")
print("[CrispLens] Both Real-ESRGAN models are registered.")


def _read_uploaded_file(file_path):
    if not file_path:
        raise gr.Error("Please upload an image first.")
    path = Path(file_path)
    if not path.is_file():
        raise gr.Error("The uploaded image could not be found.")
    if path.stat().st_size > 20 * 1024 * 1024:
        raise gr.Error("Image is larger than the current 20 MB upload limit.")
    try:
        return path.read_bytes()
    except Exception as exc:
        raise gr.Error(f"Could not read uploaded image: {exc}") from exc


def detect_faces_api(image_path):
    image_bytes = _read_uploaded_file(image_path)
    try:
        return detect_faces(image_bytes)
    except Exception as exc:
        raise gr.Error(f"Face detection failed: {exc}") from exc


@spaces.GPU(duration=60)
def enhance_api(
    image_path,
    model_type,
    scale,
    quality_mode,
    clarity_boost,
    face_restore,
    output_format,
    progress=gr.Progress(),
):
    """Run CrispLens Real-ESRGAN enhancement on an allocated ZeroGPU."""
    image_bytes = _read_uploaded_file(image_path)

    def report_progress(current_tile, total_tiles, eta_seconds, stage_text):
        fraction = current_tile / total_tiles if total_tiles else 0
        progress(
            min(max(fraction, 0), 1),
            desc=stage_text or "Enhancing image...",
        )

    try:
        enhanced_bytes, mime_type, metadata = enhance_image(
            image_bytes=image_bytes,
            model_type=model_type,
            target_scale=int(scale),
            quality_mode=quality_mode,
            clarity_boost=bool(clarity_boost),
            face_restore=bool(face_restore),
            output_format=output_format,
            progress_callback=report_progress,
        )

        extension = {
            "PNG": ".png",
            "JPG": ".jpg",
            "JPEG": ".jpg",
            "WEBP": ".webp",
        }.get(str(output_format).upper(), ".png")

        output_path = OUTPUT_DIR / f"crisplens-{next(tempfile._get_candidate_names())}{extension}"
        output_path.write_bytes(enhanced_bytes)

        metadata = dict(metadata)
        metadata["mime_type"] = mime_type
        metadata["device"] = "Hugging Face ZeroGPU"
        metadata["model_type"] = model_type
        metadata["scale"] = int(scale)

        return str(output_path), metadata

    except gr.Error:
        raise
    except Exception as exc:
        print(f"[CrispLens] Enhancement failed: {exc}")
        raise gr.Error(f"Enhancement failed: {exc}") from exc


with gr.Blocks(title="CrispLens AI Engine") as demo:
    gr.Markdown(
        """
        # CrispLens AI Engine
        Real-ESRGAN image enhancement API for the CrispLens frontend.
        """
    )

    with gr.Tab("Face detection API"):
        face_image = gr.Image(type="filepath", label="Image")
        face_button = gr.Button("Detect faces")
        face_result = gr.JSON(label="Face detection result")
        face_button.click(
            fn=detect_faces_api,
            inputs=face_image,
            outputs=face_result,
            api_name="detect_faces",
        )

    with gr.Tab("Enhancement API"):
        input_image = gr.Image(type="filepath", image_mode=None, label="Input image")
        model = gr.Dropdown(
            choices=[
                ("General Photo — RealESRGAN x4plus", "general"),
                ("Anime / Digital Art — RealESRGAN x4plus anime 6B", "anime"),
            ],
            value="general",
            label="Model",
        )
        scale = gr.Radio(choices=[2, 4], value=4, label="Upscale factor")
        quality = gr.Dropdown(
            choices=["balanced", "ultra"],
            value="balanced",
            label="Quality mode",
        )
        clarity = gr.Checkbox(value=True, label="Clarity boost")
        face_restore = gr.Checkbox(value=False, label="Face restoration")
        output_format = gr.Dropdown(
            choices=["PNG", "JPG", "WEBP"], value="PNG", label="Output format"
        )
        run_button = gr.Button("Enhance image", variant="primary")
        output_file = gr.File(label="Enhanced image")
        output_metadata = gr.JSON(label="Processing metadata")

        run_button.click(
            fn=enhance_api,
            inputs=[
                input_image,
                model,
                scale,
                quality,
                clarity,
                face_restore,
                output_format,
            ],
            outputs=[output_file, output_metadata],
            api_name="enhance",
        )

demo.queue(default_concurrency_limit=1)
demo.launch(server_name="0.0.0.0", server_port=7860)