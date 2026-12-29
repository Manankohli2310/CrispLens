// =========================================================
// 1. DOM Element Selectors & Global State
// =========================================================

// Upload & Controls
const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const controls = document.getElementById('controls');
const fileNameLabel = document.getElementById('file-name-label');
const fileDimsLabel = document.getElementById('file-dims-label');

const modelSelect = document.getElementById('model-select');
const scaleSelect = document.getElementById('scale-select');
const qualitySelect = document.getElementById('quality-select');
const formatSelect = document.getElementById('format-select');
const faceToggle = document.getElementById('face-toggle');
const clarityToggle = document.getElementById('clarity-toggle');
const enhanceBtn = document.getElementById('enhance-btn');
const faceDetectBadge = document.getElementById('face-detect-badge');
// Progress & Countdown Elements
const loader = document.getElementById('loader');
const loaderSubtext = document.getElementById('loader-subtext');
const progressStageLabel = document.getElementById('progress-stage-label');
const progressTimer = document.getElementById('progress-timer');
const progressBarFill = document.getElementById('progress-bar-fill');
const progressPercent = document.getElementById('progress-percent');
const progressTilesCount = document.getElementById('progress-tiles-count');

// Comparison Viewer & Results
const resultView = document.getElementById('result-view');
const comparisonBox = document.getElementById('comparison-box');
const imgBefore = document.getElementById('img-before');
const imgAfter = document.getElementById('img-after');
const splitSlider = document.getElementById('split-slider');

// Telemetry Stats
const statRes = document.getElementById('stat-res');
const statMp = document.getElementById('stat-mp');
const statTime = document.getElementById('stat-time');
const statModel = document.getElementById('stat-model');

// Mobile Hamburger Menu Toggle
const hamburgerBtn = document.getElementById('hamburger-btn');
const navMenu = document.getElementById('nav-menu');

// Zoom Toolbar Elements
const zoomBtns = document.querySelectorAll('.zoom-btn[data-zoom]');
const zoomResetBtn = document.getElementById('zoom-reset-btn');

// Download & Reset Actions
const downloadBtn = document.getElementById('download-btn');
const downloadFormatLabel = document.getElementById('download-format-label');
const resetBtn = document.getElementById('reset-btn');

// State Variables
let selectedFile = null;
let currentJob = null;
let runId = 0; // lets us ignore results from a cancelled run

// Hugging Face Space (Gradio backend)
const SPACE_ID = 'MananKohli/CrispLensAI';
const GRADIO_CLIENT_URL = 'https://cdn.jsdelivr.net/npm/@gradio/client@2.9.0/dist/index.min.js';

let clientPromise = null;
function getClient() {
    if (!clientPromise) {
        clientPromise = import(GRADIO_CLIENT_URL)
            .then(async ({ Client, handle_file }) => ({
                app: await Client.connect(SPACE_ID, { events: ['data', 'status'] }),
                handle_file
            }))
            .catch((err) => {
                clientPromise = null; // allow a retry next time
                throw err;
            });
    }
    return clientPromise;
}

// Zoom & Pan State
let currentZoom = 1;
let panX = 0;
let panY = 0;
let isPanning = false;
let startX = 0;
let startY = 0;


// =========================================================
// 2. Mobile Hamburger Menu Listeners
// =========================================================
if (hamburgerBtn && navMenu) {
    hamburgerBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        hamburgerBtn.classList.toggle('active');
        navMenu.classList.toggle('active');
    });

    // Close menu when clicking outside
    document.addEventListener('click', (e) => {
        if (!navMenu.contains(e.target) && !hamburgerBtn.contains(e.target)) {
            hamburgerBtn.classList.remove('active');
            navMenu.classList.remove('active');
        }
    });

    // Close menu when a link inside is clicked
    navMenu.querySelectorAll('a').forEach(link => {
        link.addEventListener('click', () => {
            hamburgerBtn.classList.remove('active');
            navMenu.classList.remove('active');
        });
    });
}


// =========================================================
// 3. Drag & Drop File Upload Handling
// =========================================================
dropZone.addEventListener('click', () => fileInput.click());

['dragenter', 'dragover'].forEach(name => {
    dropZone.addEventListener(name, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropZone.style.borderColor = '#ef4444';
        dropZone.style.background = 'rgba(220, 38, 38, 0.12)';
    });
});

['dragleave', 'drop'].forEach(name => {
    dropZone.addEventListener(name, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropZone.style.borderColor = 'rgba(248, 113, 113, 0.34)';
        dropZone.style.background = '';
    });
});

dropZone.addEventListener('drop', (e) => {
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        processUploadedFile(e.dataTransfer.files[0]);
    }
});

fileInput.addEventListener('change', (e) => {
    if (e.target.files && e.target.files.length > 0) {
        processUploadedFile(e.target.files[0]);
    }
});

function processUploadedFile(file) {
    if (!file.type.startsWith('image/')) {
        alert('Please upload a valid image (PNG, JPG, or WEBP).');
        return;
    }

    selectedFile = file;
    fileNameLabel.textContent = file.name;

    const reader = new FileReader();
    reader.onload = (e) => {
        const tempImg = new Image();
        tempImg.onload = () => {
            fileDimsLabel.textContent = `Original: ${tempImg.naturalWidth} × ${tempImg.naturalHeight} px`;
            imgBefore.src = e.target.result;
            dropZone.style.display = 'none';
            controls.style.display = 'block';

            // Trigger instant lightweight face pre-scan (Takes ~20ms)
            scanForFacesImmediately(file);
        };
        tempImg.src = e.target.result;
    };
    reader.readAsDataURL(file);
}

// Instant Pre-Scan Function
async function scanForFacesImmediately(file) {
    if (!faceDetectBadge) return;

    faceDetectBadge.style.display = 'inline-block';
    faceDetectBadge.className = 'detect-badge';
    faceDetectBadge.textContent = 'Scanning for faces...';

    try {
        const { app, handle_file } = await getClient();
        const res = await app.predict('/detect_faces', { image_path: handle_file(file) });
        if (file !== selectedFile) return; // user picked another image meanwhile

        const data = res.data[0];
        faceToggle.checked = data.has_faces;
        faceDetectBadge.className = data.has_faces ? 'detect-badge found' : 'detect-badge none';
        faceDetectBadge.textContent = data.has_faces
            ? `✓ ${data.face_count} face(s) found (Auto-enabled)`
            : 'No faces detected';
    } catch (err) {
        console.error('Face detection failed:', err);
        faceDetectBadge.style.display = 'none';
    }
}


// =========================================================
// 4. Comparison Slider & Format Listeners
// =========================================================
splitSlider.addEventListener('input', (e) => {
    const val = e.target.value;
    comparisonBox.style.setProperty('--split-pos', `${val}%`);
});

formatSelect.addEventListener('change', () => {
    downloadFormatLabel.textContent = formatSelect.value;
});


// =========================================================
// 5. Interactive Zoom & Pan (ROI Magnifier)
// =========================================================
function applyZoomPan() {
    comparisonBox.style.setProperty('--zoom', currentZoom);
    comparisonBox.style.setProperty('--pan-x', `${panX}px`);
    comparisonBox.style.setProperty('--pan-y', `${panY}px`);

    if (currentZoom > 1) {
        comparisonBox.classList.add('is-zoomed');
    } else {
        comparisonBox.classList.remove('is-zoomed');
        panX = 0;
        panY = 0;
        comparisonBox.style.setProperty('--pan-x', '0px');
        comparisonBox.style.setProperty('--pan-y', '0px');
    }

    zoomBtns.forEach(btn => {
        if (parseFloat(btn.dataset.zoom) === currentZoom) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
}

function setZoom(val) {
    currentZoom = Math.min(Math.max(val, 1), 5);
    applyZoomPan();
}

zoomBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        setZoom(parseFloat(btn.dataset.zoom));
    });
});

zoomResetBtn.addEventListener('click', () => {
    currentZoom = 1;
    panX = 0;
    panY = 0;
    applyZoomPan();
});

// Mouse Wheel Zoom
comparisonBox.addEventListener('wheel', (e) => {
    e.preventDefault();
    const delta = e.deltaY < 0 ? 0.25 : -0.25;
    setZoom(currentZoom + delta);
}, { passive: false });

// Pan on Drag (when zoomed)
comparisonBox.addEventListener('mousedown', (e) => {
    if (currentZoom > 1 && e.button === 0) {
        // Prevent pan if user clicks directly on the range slider thumb
        const thumbPos = (splitSlider.value / 100) * comparisonBox.clientWidth;
        if (Math.abs(e.offsetX - thumbPos) < 26) {
            return;
        }
        isPanning = true;
        startX = e.clientX - panX;
        startY = e.clientY - panY;
        comparisonBox.classList.add('is-panning');
    }
});

window.addEventListener('mousemove', (e) => {
    if (!isPanning) return;
    panX = e.clientX - startX;
    panY = e.clientY - startY;
    applyZoomPan();
});

window.addEventListener('mouseup', () => {
    if (isPanning) {
        isPanning = false;
        comparisonBox.classList.remove('is-panning');
    }
});


// =========================================================
// 6. Enhancement via Gradio Client
// =========================================================
function setProgress(percent, stage) {
    progressBarFill.style.width = `${percent}%`;
    progressPercent.textContent = `${percent}%`;
    if (stage) progressStageLabel.textContent = stage;
}

function showStatus(msg) {
    if (msg.stage === 'error') {
        throw new Error(msg.message || 'Server processing failed');
    }

    const info = msg.progress_data && msg.progress_data[0];
    if (info) {
        const tile = (info.desc || '').match(/tile (\d+)\/(\d+)/);
        setProgress(Math.round((info.progress || 0) * 100), info.desc);
        progressTilesCount.textContent = tile ? `Tile ${tile[1]} / ${tile[2]}` : 'Processing...';
        progressTimer.textContent = '⏱️ Running on GPU...';
    } else if (msg.stage === 'pending' && msg.position > 0) {
        progressStageLabel.textContent = `Waiting in queue (position ${msg.position + 1})...`;
        progressTimer.textContent = '⏱️ Waiting for a GPU...';
    }
}

enhanceBtn.addEventListener('click', async () => {
    if (!selectedFile) return;

    const thisRun = ++runId;
    const file = selectedFile;
    const chosenFormat = formatSelect.value;
    const chosenModel = modelSelect.value;
    const chosenScale = Number(scaleSelect.value);

    controls.style.display = 'none';
    loader.style.display = 'block';
    setProgress(0, 'Connecting to server...');
    progressTilesCount.textContent = 'Preparing...';
    progressTimer.textContent = '⏱️ Please wait...';
    loaderSubtext.textContent = `Processing image with ${chosenModel === 'anime' ? 'Anime 6B' : 'Real-ESRGAN'}...`;

    try {
        const { app, handle_file } = await getClient();
        if (thisRun !== runId) return;

        const job = app.submit('/enhance', {
            image_path: handle_file(file),
            model_type: chosenModel,
            scale: chosenScale,
            quality_mode: qualitySelect.value,
            clarity_boost: clarityToggle.checked,
            face_restore: faceToggle.checked,
            output_format: chosenFormat
        });
        currentJob = job;

        let output = null;
        for await (const msg of job) {
            if (thisRun !== runId) return;
            if (msg.type === 'status') {
                showStatus(msg);
                if (msg.stage === 'complete' && output) break;
            } else if (msg.type === 'data') {
                output = msg.data;
            }
        }
        if (!output) throw new Error('The server returned no result');

        const [outputFile, meta] = output;
        const resultRes = await fetch(outputFile.url);
        if (!resultRes.ok) throw new Error('Failed to retrieve image result');
        const blob = await resultRes.blob();
        if (thisRun !== runId) return;

        statRes.textContent = `${meta.orig_w}×${meta.orig_h} ➔ ${meta.out_w}×${meta.out_h}`;
        statMp.textContent = `${meta.orig_mp} MP ➔ ${meta.out_mp} MP`;
        statTime.textContent = `${meta.exec_time}s`;
        statModel.textContent = meta.model_name;

        // A local blob URL makes the download button work across domains
        if (downloadBtn.href.startsWith('blob:')) URL.revokeObjectURL(downloadBtn.href);
        const outputUrl = URL.createObjectURL(blob);
        imgAfter.src = outputUrl;
        downloadBtn.href = outputUrl;

        const baseName = file.name.substring(0, file.name.lastIndexOf('.')) || 'image';
        downloadBtn.download = `crisplens-${baseName}-${chosenScale}x.${chosenFormat.toLowerCase()}`;
        downloadFormatLabel.textContent = chosenFormat;

        splitSlider.value = 50;
        comparisonBox.style.setProperty('--split-pos', '50%');
        currentZoom = 1;
        panX = 0;
        panY = 0;
        applyZoomPan();

        setProgress(100, 'Completed!');
        loader.style.display = 'none';
        resultView.style.display = 'block';
    } catch (err) {
        if (thisRun !== runId) return;
        console.error(err);
        alert('Enhancement Error: ' + (err.message || 'Could not reach the server'));
        loader.style.display = 'none';
        controls.style.display = 'block';
    }
});


// =========================================================
// 7. Reset & Enhance Another File
// =========================================================
resetBtn.addEventListener('click', () => {
    runId++;
    if (currentJob) {
        currentJob.cancel();
        currentJob = null;
    }

    if (faceDetectBadge) {
    faceDetectBadge.style.display = 'none';
    faceDetectBadge.textContent = '';
    }
    selectedFile = null;
    fileInput.value = '';
    resultView.style.display = 'none';
    controls.style.display = 'none';
    dropZone.style.display = 'block';
    imgBefore.src = '';
    imgAfter.src = '';

    currentZoom = 1;
    panX = 0;
    panY = 0;
    applyZoomPan();
});







// =========================================================
// 8. Custom Themed Dropdowns (mirrors native <select>)
// =========================================================
function enhanceSelect(select) {
    const wrap = select.closest('.select-container');
    if (!wrap || wrap.classList.contains('enhanced')) return;
    wrap.classList.add('enhanced');

    const chevron = `<svg class="custom-select-chevron" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>`;
    const tick = `<svg class="opt-check" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>`;

    const custom = document.createElement('div');
    custom.className = 'custom-select';

    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'custom-select-trigger';
    trigger.setAttribute('aria-haspopup', 'listbox');
    trigger.innerHTML = `<span class="custom-select-label"></span>${chevron}`;
    const label = trigger.querySelector('.custom-select-label');

    const menu = document.createElement('div');
    menu.className = 'custom-select-menu';
    menu.setAttribute('role', 'listbox');

    const items = Array.from(select.options).map(opt => {
        const el = document.createElement('div');
        el.className = 'custom-option';
        el.setAttribute('role', 'option');
        el.dataset.value = opt.value;
        el.innerHTML = `<span>${opt.textContent}</span>${tick}`;
        el.addEventListener('click', () => choose(opt.value));
        menu.appendChild(el);
        return el;
    });

    let focusIdx = -1;

    function sync() {
        items.forEach((el, i) => {
            const isSel = el.dataset.value === select.value;
            el.classList.toggle('selected', isSel);
            if (isSel) {
                label.textContent = select.options[i].textContent;
                focusIdx = i;
            }
        });
    }

    function setFocus(i) {
        focusIdx = (i + items.length) % items.length;
        items.forEach((el, n) => el.classList.toggle('focused', n === focusIdx));
        items[focusIdx].scrollIntoView({ block: 'nearest' });
    }

    function open() {
        document.querySelectorAll('.custom-select.open').forEach(s => s.classList.remove('open'));
        custom.classList.add('open');
        setFocus(Math.max(focusIdx, 0));
    }

    function close() {
        custom.classList.remove('open');
        items.forEach(el => el.classList.remove('focused'));
    }

    function choose(value) {
        select.value = value;
        select.dispatchEvent(new Event('change', { bubbles: true }));
        sync();
        close();
        trigger.focus();
    }

    trigger.addEventListener('click', (e) => {
        e.stopPropagation();
        custom.classList.contains('open') ? close() : open();
    });

    trigger.addEventListener('keydown', (e) => {
        const isOpen = custom.classList.contains('open');
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
            e.preventDefault();
            if (!isOpen) return open();
            setFocus(focusIdx + (e.key === 'ArrowDown' ? 1 : -1));
        } else if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            if (!isOpen) open();
            else choose(items[focusIdx].dataset.value);
        } else if (e.key === 'Escape') {
            close();
        }
    });

    document.addEventListener('click', (e) => {
        if (!custom.contains(e.target)) close();
    });

    custom.appendChild(trigger);
    custom.appendChild(menu);
    wrap.appendChild(custom);
    sync();
}

document.querySelectorAll('.select-container select').forEach(enhanceSelect);

// =========================================================
// 9. Always Open From Top
// =========================================================

// Stop the browser from restoring the old scroll position on refresh
if ('scrollRestoration' in history) {
    history.scrollRestoration = 'manual';
}
window.scrollTo(0, 0);

// "Enhance Another" refreshes the page, which then opens from the top
resetBtn.addEventListener('click', () => {
    window.location.reload();
});
