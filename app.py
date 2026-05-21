from flask import Flask, send_from_directory, render_template_string, request, jsonify
import os
import json
import shutil
import threading
from pathlib import Path
from datetime import datetime

app = Flask(__name__)

# ============================================
# ROOT PHOTO FOLDER
# ============================================

ROOT = r"C:\Users\ayush\Desktop\anniversary-pics"

# ============================================
# SESSION/TIMESTAMP FOLDER
# ============================================

TIMESTAMP = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

# PROJECT DIRECTORY
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

# EXPORTS FOLDER INSIDE PROJECT
EXPORT_BASE = os.path.join(PROJECT_DIR, "exports")

# CREATE EXPORT BASE
os.makedirs(EXPORT_BASE, exist_ok=True)

# UNIQUE SESSION FOLDER
SELECTED_FOLDER = os.path.join(
    EXPORT_BASE,
    f"SelectedImages_{TIMESTAMP}"
)


# JSON FILE FOR THIS SESSION
SELECTION_FILE = os.path.join(
    SELECTED_FOLDER,
    "selected_images.json"
)

# CREATE SESSION FOLDER
os.makedirs(SELECTED_FOLDER, exist_ok=True)

# ============================================
# IMAGE TYPES
# ============================================

IMAGE_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp")

# ============================================
# HTML
# ============================================

HTML = """
<!doctype html>
<html>
<head>
    <title>TV Photo Browser</title>

    <meta name="viewport" content="width=device-width, initial-scale=1">

    <style>

        * {
            box-sizing: border-box;
        }

        html, body {
            margin: 0;
            width: 100%;
            height: 100%;
            overflow: hidden;
            background: #000;
            color: white;
            font-family: Arial;
        }

        body {
            display: flex;
            flex-direction: column;
        }

        /* TOP BAR */

        .top {
            height: 42px;
            min-height: 42px;

            background: rgba(15,15,15,0.92);

            display: flex;
            align-items: center;
            justify-content: space-between;

            padding: 0 12px;

            z-index: 1000;
        }

        .home-link {
            color: #4da6ff;
            text-decoration: none;
            font-size: 16px;
        }

        .folder-name {
            font-size: 14px;
            color: #bbb;

            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;

            max-width: 60vw;
            text-align: center;
        }

        .counter {
            font-size: 14px;
            color: #aaa;
        }

        /* VIEWER */

        .viewer {

            position: relative;

            flex: 1;

            width: 100%;
            height: calc(100vh - 42px);

            display: flex;
            align-items: center;
            justify-content: center;

            overflow: hidden;

            background: #000;
        }

        img {

            max-width: 100%;
            max-height: 100%;

            object-fit: contain;

            user-select: none;

            -webkit-user-drag: none;
        }

        /* HUGE CLICK AREAS */

        .click-zone {

            position: absolute;

            top: 0;

            width: 50%;

            height: 100%;

            z-index: 20;
        }

        .left-zone {
            left: 0;
        }

        .right-zone {
            right: 0;
        }

        /* NAV BUTTONS */

        .nav-btn {

            position: absolute;

            top: 50%;

            transform: translateY(-50%);

            width: 64px;
            height: 64px;

            border-radius: 50%;
            border: none;

            background: rgba(0,0,0,0.35);

            color: white;

            font-size: 34px;

            cursor: pointer;

            z-index: 50;

            outline: none;
        }

        .nav-btn:hover,
        .nav-btn:focus {
            background: rgba(255,255,255,0.22);
        }

        .left-btn {
            left: 12px;
        }

        .right-btn {
            right: 12px;
        }

        /* CONTROLS */

        .controls {

            position: absolute;

            bottom: 10px;

            left: 50%;

            transform: translateX(-50%);

            background: rgba(0,0,0,0.55);

            padding: 8px 14px;

            border-radius: 12px;

            display: flex;
            align-items: center;
            gap: 12px;

            z-index: 100;
        }

        .controls label {

            display: flex;
            align-items: center;

            gap: 8px;

            font-size: 18px;

            cursor: pointer;
        }

        input[type=checkbox] {
            transform: scale(1.5);
        }

        .status {

            color: #00ff99;

            font-size: 16px;

            min-width: 150px;
        }

        /* LIST VIEW */

        .list {
            padding: 8px;
        }

        .item {
            padding: 10px;
            font-size: 22px;
        }

        a {
            color: #4da6ff;
            text-decoration: none;
        }

    </style>
</head>

<body>

<div class="top">

    <a class="home-link" href="/">🏠 Home</a>

    <div class="folder-name">
        {{ current if current else "Root" }}
    </div>

    {% if images %}
    <div class="counter">
        <span id="counter"></span>
    </div>
    {% endif %}

</div>

{% if folders or files %}

<div class="list">

    {% for f in folders %}
        <div class="item">
            📁 <a href="/browse/{{ f }}">{{ f }}</a>
        </div>
    {% endfor %}

    {% for f in files %}
        <div class="item">
            🖼️ <a href="{% if current %}/view/{{ current }}/{{ f }}{% else %}/view/{{ f }}{% endif %}">{{ f }}</a>
        </div>
    {% endfor %}

</div>

{% endif %}

{% if images %}

<div class="viewer">

    <!-- HUGE CLICK ZONES -->
    <div class="click-zone left-zone" onclick="prevImage()"></div>
    <div class="click-zone right-zone" onclick="nextImage()"></div>

    <!-- BUTTONS -->
    <button id="leftBtn"
            class="nav-btn left-btn"
            onclick="prevImage()">
        ⬅
    </button>

    <button id="rightBtn"
            class="nav-btn right-btn"
            onclick="nextImage()">
        ➡
    </button>

    <!-- IMAGE -->
    <img id="img">

    <!-- CONTROLS -->
    <div class="controls">

        <label>
            <input type="checkbox" id="selectBox">
            Select
        </label>

        <div id="status" class="status"></div>

    </div>

</div>

<script>

    const images = {{ images|safe }};
    const selectedImages = {{ selected_images|safe }};

    const folder = "{{ current }}";

    let index = {{ start_index }};

    const img = document.getElementById("img");
    const selectBox = document.getElementById("selectBox");
    const status = document.getElementById("status");
    const counter = document.getElementById("counter");

    function currentPath() {
        if (!folder) {
            return images[index];
        }

        return folder + "/" + images[index];
    }

    function updateCheckbox() {

        selectBox.checked = selectedImages.includes(currentPath());

    }

    function updateCounter() {

        counter.innerText =
            (index + 1) + " / " + images.length;

    }

    function show() {

        img.src = "/raw/" + currentPath();

        updateCheckbox();

        updateCounter();

        status.innerText = "";

    }

    async function updateSelection() {

        const response = await fetch("/select", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                image: currentPath(),
                selected: selectBox.checked
            })

        });

        const data = await response.json();

        if (selectBox.checked) {

            if (!selectedImages.includes(currentPath())) {
                selectedImages.push(currentPath());
            }

        } else {

            const i = selectedImages.indexOf(currentPath());

            if (i !== -1) {
                selectedImages.splice(i, 1);
            }
        }

        status.innerText = data.message;
    }

    selectBox.addEventListener("change", updateSelection);

    function nextImage() {

        index = (index + 1) % images.length;

        show();

    }

    function prevImage() {

        index = (index - 1 + images.length) % images.length;

        show();

    }

    // KEYBOARD + TV REMOTE SUPPORT
    document.addEventListener("keydown", (e) => {

        // RIGHT ARROW
        if (
            e.key === "ArrowRight" ||
            e.keyCode === 39
        ) {

            e.preventDefault();

            nextImage();
        }

        // LEFT ARROW
        if (
            e.key === "ArrowLeft" ||
            e.keyCode === 37
        ) {

            e.preventDefault();

            prevImage();
        }

        // SPACEBAR TO SELECT
        if (
            e.key === " " ||
            e.code === "Space"
        ) {

            e.preventDefault();

            selectBox.checked = !selectBox.checked;

            updateSelection();
        }

    });

    // AUTO FOCUS FOR TV
    window.onload = () => {

        document.getElementById("rightBtn").focus();

    };

    // TOUCH SWIPE SUPPORT
    let touchStartX = 0;

    document.addEventListener("touchstart", (e) => {

        touchStartX = e.changedTouches[0].screenX;

    });

    document.addEventListener("touchend", (e) => {

        let touchEndX = e.changedTouches[0].screenX;

        if (touchEndX - touchStartX > 50) {
            prevImage();
        }

        if (touchStartX - touchEndX > 50) {
            nextImage();
        }

    });

    show();

</script>

{% endif %}

</body>
</html>
"""

# ============================================
# HELPERS
# ============================================

def get_path(sub=""):

    sub = str(sub).lstrip("/\\")

    return os.path.normpath(
        os.path.join(ROOT, sub)
    )

def normalize_relative_path(path):

    return str(path).lstrip("/\\")

def load_selected():

    if os.path.exists(SELECTION_FILE):

        with open(SELECTION_FILE, "r") as f:
            return [
                normalize_relative_path(path)
                for path in json.load(f)
            ]

    return []

def save_selected(data):

    temp_file = SELECTION_FILE + ".tmp"

    with open(temp_file, "w") as f:
        json.dump(data, f, indent=4)

    os.replace(temp_file, SELECTION_FILE)

# ============================================
# ASYNC COPY
# ============================================

def copy_file_async(source_path, dest_path):

    try:

        dest_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        shutil.copy2(source_path, dest_path)

    except Exception as e:

        print("Copy failed:", e)

# ============================================
# ROUTES
# ============================================

@app.route("/")
def home():

    return browse("")

@app.route("/browse/<path:subpath>")
def browse(subpath):

    path = get_path(subpath)

    items = os.listdir(path)

    folders = sorted([

        os.path.join(subpath, i)
        .replace("\\", "/")

        for i in items

        if os.path.isdir(
            os.path.join(path, i)
        )

    ])

    files = sorted([

        i for i in items

        if i.lower().endswith(IMAGE_EXT)

    ])

    return render_template_string(

        HTML,

        folders=folders,
        files=files,

        current=subpath,

        images=None
    )

@app.route("/view/<path:folder>/<filename>")
def view(folder, filename):

    path = get_path(folder)

    images = sorted([

        f for f in os.listdir(path)

        if f.lower().endswith(IMAGE_EXT)

    ])

    start_index = images.index(filename)

    selected_images = load_selected()

    return render_template_string(

        HTML,

        folders=[],
        files=[],

        current=folder,

        images=images,

        start_index=start_index,

        selected_images=json.dumps(
            selected_images
        )
    )

@app.route("/view/<filename>")
def view_root(filename):

    return view("", filename)

@app.route("/select", methods=["POST"])
def select():

    data = request.json

    image = normalize_relative_path(data["image"])
    selected = data["selected"]

    saved = load_selected()

    # SOURCE IMAGE
    source_path = get_path(image)

    # KEEP RELATIVE STRUCTURE
    relative_path = Path(image)

    # DESTINATION IMAGE
    dest_path = (
        Path(SELECTED_FOLDER)
        / relative_path
    )

    if selected:

        # SAVE JSON
        if image not in saved:
            saved.append(image)

        # COPY IMAGE ASYNC
        if os.path.exists(source_path):

            threading.Thread(

                target=copy_file_async,

                args=(
                    source_path,
                    dest_path
                ),

                daemon=True

            ).start()

        message = "✅ Image selected"

    else:

        # REMOVE JSON
        if image in saved:
            saved.remove(image)

        # DELETE COPIED IMAGE
        if dest_path.exists():

            os.remove(dest_path)

        message = "❌ Image unselected"

    save_selected(saved)

    return jsonify({

        "success": True,
        "message": message

    })

@app.route("/selected")
def selected():

    return {

        "selected_images": load_selected(),

        "selected_folder": SELECTED_FOLDER

    }

@app.route("/raw/<path:filepath>")
def raw(filepath):

    full = get_path(filepath)

    folder = os.path.dirname(full)

    file = os.path.basename(full)

    return send_from_directory(
        folder,
        file
    )

# ============================================
# MAIN
# ============================================

if __name__ == "__main__":

    print()
    print("====================================")
    print("TV Photo Browser Started")
    print("====================================")
    print("Selected folder:")
    print(SELECTED_FOLDER)
    print("====================================")
    print()

    app.run(
        host="0.0.0.0",
        port=8000,
        debug=True
    )