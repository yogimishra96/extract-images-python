import os
import shutil
import hashlib
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

# ===== CONFIG =====
SOURCE_ROOT = r"E:/yogesh_mobile_bk_09_08_23"
DESTINATION_ROOT = r"E:/mega-image"

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
MAX_WORKERS = 8

# Directories to SKIP completely
EXCLUDED_DIR_KEYWORDS = (
    "_files",
    "node_modules",
    ".git",
    "dist",
    "build",
    "cache",
    "__pycache__",

    # HTML / templates
    "template",
    "templates",
    "html-template",
    "html_template",
    "theme",
    "themes",
    "bootstrap",
    "tailwind",

    # Wallpapers folders
    "wallpaper",
    "wallpapers",
    "background",
)
# ==================

# Skip junk filenames
BAD_NAME_KEYWORDS = (
    "icon",
    "sprite",
    "favicon",
    "thumb",
)

# Wallpaper filename patterns
WALLPAPER_NAME_KEYWORDS = (
    "wallpaper",
    "background",
    "1440x900",
    "1920x1080",
    "1366x768",
    "1280x1024",
    "1600x900",
    "1680x1050",
    "4k",
    "8k",
)
# ==================

hash_set = set()
hash_lock = Lock()
name_lock = Lock()


def calculate_hash(file_path, chunk_size=8192):
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def get_unique_filename(dest_folder, filename):
    base, ext = os.path.splitext(filename)
    counter = 1
    new_name = filename

    with name_lock:
        while os.path.exists(os.path.join(dest_folder, new_name)):
            new_name = f"{base}_{counter}{ext}"
            counter += 1

    return new_name


def is_template_asset(path):
    path_lower = path.lower()
    template_markers = ("template", "templates", "theme", "themes")
    asset_markers = ("/assets/", "\\assets\\", "/img/", "\\img\\")

    return any(t in path_lower for t in template_markers) and \
           any(a in path_lower for a in asset_markers)


def is_wallpaper(path):
    path_lower = path.lower()
    filename = os.path.basename(path_lower)

    # Folder-based detection
    if any(k in path_lower for k in ("wallpaper", "wallpapers", "background")):
        return True

    # Filename-based detection
    if any(k in filename for k in WALLPAPER_NAME_KEYWORDS):
        return True

    return False


def process_file(source_path):
    try:
        # ---- Skip template assets ----
        if is_template_asset(source_path):
            return

        # ---- Skip wallpapers ----
        if is_wallpaper(source_path):
            return

        filename = os.path.basename(source_path).lower()

        # ---- Skip junk filenames ----
        if any(k in filename for k in BAD_NAME_KEYWORDS):
            return

        # ---- Hash duplicate check ----
        file_hash = calculate_hash(source_path)
        with hash_lock:
            if file_hash in hash_set:
                print(f"⏭️ Duplicate skipped: {source_path}")
                return
            hash_set.add(file_hash)

        unique_name = get_unique_filename(
            DESTINATION_ROOT,
            os.path.basename(source_path)
        )
        destination_path = os.path.join(DESTINATION_ROOT, unique_name)

        shutil.copy2(source_path, destination_path)
        print(f"✅ Copied: {source_path} -> {destination_path}")

    except Exception as e:
        print(f"❌ Error processing {source_path}: {e}")


def copy_images_multithreaded():
    os.makedirs(DESTINATION_ROOT, exist_ok=True)
    image_files = []

    for root, dirs, files in os.walk(SOURCE_ROOT):
        # ---- Hard directory exclusion ----
        dirs[:] = [
            d for d in dirs
            if not any(k in d.lower() for k in EXCLUDED_DIR_KEYWORDS)
        ]

        for file in files:
            if file.lower().endswith(IMAGE_EXTENSIONS):
                image_files.append(os.path.join(root, file))

    print(f"📸 Found {len(image_files)} candidate images")

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        executor.map(process_file, image_files)


if __name__ == "__main__":
    copy_images_multithreaded()
    print("🎉 Done! Templates, assets, wallpapers skipped.")
