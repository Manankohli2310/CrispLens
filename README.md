::: {align="center"}
# CrispLens

### AI-Powered Image Enhancement

Enhance images with AI-powered upscaling, clarity improvement, and face
restoration.

[![Live
Website](https://img.shields.io/badge/Live-Website-2563eb?style=for-the-badge&logo=googlechrome&logoColor=white)]([Live Website](https://manankohli2310.github.io/CrispLens/))
[![Hugging Face
Space](https://img.shields.io/badge/AI_Backend-Hugging_Face-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black)]([HuggingFaceSpace](https://huggingface.co/spaces/MananKohli/CrispLensAI))
:::

------------------------------------------------------------------------

## Overview

**CrispLens** is an AI-based image enhancement web application that
helps improve the resolution and visual quality of images. It combines a
lightweight web frontend with a Python-based AI backend hosted
separately on Hugging Face Spaces.

The frontend provides the user interface and image controls, while the
backend runs the image-enhancement models and returns the processed
result.

### Project at a glance

  Component           Technology / Platform
  ------------------- -----------------------
  Frontend            HTML, CSS, JavaScript
  Frontend hosting    GitHub Pages
  Backend             Python, Gradio
  Backend hosting     Hugging Face Spaces
  AI framework        PyTorch
  Image enhancement   Real-ESRGAN
  GPU runtime         Hugging Face ZeroGPU

## Live Demo

-   **Website:** [Open CrispLens](https://manankohli2310.github.io/CrispLens/)
-   **AI backend / Space:** [Open CrispLens AI on Hugging
    Face](https://huggingface.co/spaces/MananKohli/CrispLensAI)
-   **Source code:** [GitHub repository](https://github.com/Manankohli2310/CrispLens)


## Screenshots

The screenshots below are intended to showcase the actual CrispLens
website interface and its workflow.

Add your screenshots to a folder named `screenshots` in the root of this
repository, using the filenames below. If your image files have
different names, update the paths in this section.

### 1. Main interface

![CrispLens main interface](screenshots/01-homepage.png)

### 2. Image upload and enhancement controls

![CrispLens upload and controls](screenshots/02-upload-controls.png)

### 3. Enhancement in progress

![CrispLens enhancement process](screenshots/03-processing.png)

### 4. Enhanced image result

![CrispLens enhanced result](screenshots/04-enhanced-result.png)

## Features

-   **AI image upscaling:** Increase image resolution using Real-ESRGAN.
-   **2× and 4× enhancement:** Choose the supported upscaling factor.
-   **General image model:** Enhance photographs and everyday images.
-   **Anime image model:** Use a model tuned for anime and
    illustration-style images.
-   **Face detection / restoration workflow:** Detect faces and apply
    the available face-restoration processing.
-   **Clarity improvement:** Improve image details through the
    enhancement pipeline.
-   **Image export:** Save processed images in supported formats such as
    PNG, JPG, and WEBP.
-   **Browser-based interface:** Use the website without installing the
    Python backend locally.

## How CrispLens Works

CrispLens uses a separated frontend/backend architecture:

1.  A user opens the GitHub Pages website.
2.  The user uploads an image and selects the available enhancement
    options.
3.  The frontend sends the image and selected options to the Hugging
    Face Space.
4.  The Python backend processes the image using the selected
    Real-ESRGAN model.
5.  The backend returns the enhanced image.
6.  The frontend displays the result so the user can preview and
    download it.

``` text
                 USER
                   |
                   v
       CrispLens Website (GitHub Pages)
          HTML / CSS / JavaScript
                   |
                   | Image + enhancement options
                   v
        CrispLens AI Backend (Gradio)
             Hugging Face Space
                   |
                   v
          PyTorch / Real-ESRGAN
             /             \
            v               v
     General model       Anime model
            \               /
             \             /
                   |
                   v
          Enhanced image result
                   |
                   v
        Website preview / download
```

## AI Models

CrispLens uses Real-ESRGAN model weights for image enhancement.

  -----------------------------------------------------------------------
  Model file                          Intended use
  ----------------------------------- -----------------------------------
  `RealESRGAN_x4plus.pth`             General photographs and natural
                                      images

  `RealESRGAN_x4plus_anime_6B.pth`    Anime-style images and
                                      illustrations
  -----------------------------------------------------------------------

### Where are the model files?

The model weight files are stored in the **backend repository**, inside
the `weights/` directory:

``` text
weights/
├── RealESRGAN_x4plus.pth
└── RealESRGAN_x4plus_anime_6B.pth
```

These are large model files. They are not part of the GitHub Pages
frontend. The backend loads the required weights to perform enhancement.


## Backend Structure

The backend is deployed as a separate Hugging Face Space.

``` text
CrispLensAI/
│
├── app.py
├── upscaler.py
├── requirements.txt
├── README.md
│
└── weights/
    ├── RealESRGAN_x4plus.pth
    └── RealESRGAN_x4plus_anime_6B.pth
```

  -----------------------------------------------------------------------
  File / directory                    Responsibility
  ----------------------------------- -----------------------------------
  `app.py`                            Gradio application, interface/API
                                      wiring, and backend entry point

  `upscaler.py`                       Image enhancement and
                                      model-processing logic

  `requirements.txt`                  Python dependencies required by the
                                      Space

  `weights/`                          Pre-trained Real-ESRGAN model files

  `README.md`                         Hugging Face Space configuration
                                      and description
  -----------------------------------------------------------------------

The backend uses Gradio endpoints for its application workflow. The
exact API names and input/output formats should be taken from the
currently deployed Space's **Use via API** section.

## Frontend Structure

The frontend is hosted separately using GitHub Pages.

``` text
CrispLens/
│
├── index.html
├── style.css
├── enhancer.js
└── screenshots/
    ├── 01-homepage.png
    ├── 02-upload-controls.png
    ├── 03-processing.png
    └── 04-enhanced-result.png
```

  -----------------------------------------------------------------------
  File / directory                    Responsibility
  ----------------------------------- -----------------------------------
  `index.html`                        Website structure and interface

  `style.css`                         Layout, styling, and responsive
                                      design

  `enhancer.js`                       Upload handling, controls, API
                                      communication, and result display

  `assets/`                           Frontend assets

  `screenshots/`                      README showcase images
  -----------------------------------------------------------------------

Your actual repository may contain additional files; update this tree to
match the final committed structure.

## GPU Usage and Rate Limits

CrispLens uses Hugging Face ZeroGPU for GPU-backed inference. The
available GPU time is controlled by Hugging Face account quotas, not by
a fixed number of image uploads configured by CrispLens.

### Documented ZeroGPU limits

  -----------------------------------------------------------------------
  Limit                                                      Free account
  ------------------------------ ----------------------------------------
  Included GPU quota                                5 GPU minutes per day

  Default maximum GPU duration                                 60 seconds
  per decorated call             
  -----------------------------------------------------------------------

-   Hugging Face documents the quota reset as 24 hours after the first
    GPU usage in the quota period.
-   GPU availability and queue priority can vary with remaining quota
    and platform demand.
-   A 120-second function duration is a per-call execution ceiling when
    configured; it does **not** mean users receive 120 seconds of GPU
    time each day.
-   There is no project-specific fixed number of image uploads per user
    documented here. Actual throughput depends on image size, model
    choice, processing time, queue availability, and remaining GPU
    quota.

**Important:** Hugging Face can change its free-tier limits. Check the
official [ZeroGPU
documentation](https://huggingface.co/docs/hub/spaces-zerogpu) for the
latest quota and hosting rules.

## Technologies Used

-   HTML5
-   CSS3
-   JavaScript
-   Python
-   Gradio
-   PyTorch
-   Real-ESRGAN
-   OpenCV (where used by the face-detection/restoration pipeline)
-   Hugging Face Spaces
-   Hugging Face ZeroGPU
-   GitHub Pages

## Deployment

CrispLens is deployed as two independent parts:

### Frontend --- GitHub Pages

The frontend source is maintained in GitHub and published through GitHub
Pages. Frontend changes are deployed by pushing commits to the
configured publishing branch.

### Backend --- Hugging Face Spaces

The backend source, Python dependencies, and model weights are
maintained in the Hugging Face Space repository. Backend changes are
deployed when the Space repository receives a new commit.

## Limitations

-   AI enhancement requires backend availability and GPU access.
-   Processing time depends on image dimensions, selected model, and
    current GPU availability.
-   Free ZeroGPU quota is limited and shared at the Hugging Face account
    level.
-   Large images may take longer to upload and process.
-   A Space may be queued, paused, restarting, or temporarily
    unavailable.
-   Enhancement results vary depending on the input image and model.
-   The frontend and backend must use matching API endpoints and
    request/response formats.

## Privacy

Images uploaded for enhancement are sent from the browser to the
CrispLens backend for processing. Do not describe the workflow as
entirely browser-local.

Review the current Hugging Face Space configuration and application code
before making specific claims about image retention, logging, or
deletion. Avoid uploading confidential or sensitive images unless you
have verified the backend's data-handling behavior.

## Contributing

Contributions, bug reports, and suggestions are welcome.

1.  Fork the repository.
2.  Create a branch for your changes.
3.  Make and test your changes.
4.  Submit a pull request with a clear description.

## Acknowledgements

-   [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) --- image
    restoration and upscaling models.
-   [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces) ---
    backend hosting.
-   [Hugging Face
    ZeroGPU](https://huggingface.co/docs/hub/spaces-zerogpu) ---
    on-demand GPU infrastructure.
-   [Gradio](https://www.gradio.app/) --- Python web application and API
    layer.
-   [PyTorch](https://pytorch.org/) --- deep learning framework.

------------------------------------------------------------------------

::: {align="center"}
**CrispLens --- Make every image clearer.**

Built as an independent AI image-enhancement project.
MANAN KOHLI
:::
