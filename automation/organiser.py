import os
import shutil
from datetime import datetime
from pathlib import Path

# File type → subfolder name
CATEGORIES = {
    "Images":      {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg",
                    ".webp", ".ico", ".tiff", ".raw"},
    "Videos":      {".mp4", ".avi", ".mkv", ".mov", ".wmv",
                    ".flv", ".webm", ".m4v"},
    "Documents":   {".pdf", ".doc", ".docx", ".txt", ".ppt",
                    ".pptx", ".xls", ".xlsx", ".odt", ".csv"},
    "Code":        {".py", ".js", ".ts", ".html", ".css", ".cpp",
                    ".c", ".java", ".json", ".xml", ".sh", ".bat",
                    ".php", ".rb", ".go", ".rs", ".kt"},
    "Archives":    {".zip", ".rar", ".7z", ".tar", ".gz",
                    ".bz2", ".xz"},
    "Audio":       {".mp3", ".wav", ".flac", ".aac", ".ogg",
                    ".m4a", ".wma"},
    "Executables": {".exe", ".msi", ".apk"},
    "Others":      set(),   # fallback
}

def _get_category(ext: str) -> str:
    ext = ext.lower()
    for category, extensions in CATEGORIES.items():
        if ext in extensions:
            return category
    return "Others"

class FileOrganiser:
    def __init__(self, speaker, memory=None):
        self.speaker = speaker
        self.memory  = memory

    # ── SCAN ─────────────────────────────────────────────────────────────
    def scan_folder(self, folder_path: str) -> dict:
        """
        Scans folder and builds an organisation plan.
        Returns {category: [list of file paths]} — never touches files.
        """
        folder = Path(folder_path)
        if not folder.exists():
            return {}

        plan = {cat: [] for cat in CATEGORIES}

        for item in folder.iterdir():
            # Only process files in the top level (not subfolders)
            if not item.is_file():
                continue
            # Skip hidden files and already-organised folders
            if item.name.startswith('.'):
                continue

            ext      = item.suffix
            category = _get_category(ext)
            plan[category].append(item)

        # Remove empty categories
        return {cat: files for cat, files in plan.items() if files}

    # ── PREVIEW ──────────────────────────────────────────────────────────
    def preview(self, folder_path: str) -> str:
        """
        Returns a human-readable summary of what WILL happen.
        Shown to user before any action.
        """
        plan = self.scan_folder(folder_path)
        if not plan:
            return f"Nothing to organise in {folder_path}."

        total = sum(len(f) for f in plan.values())
        lines = [f"Found {total} files to organise in {folder_path}:\n"]

        for category, files in sorted(plan.items(), key=lambda x: -len(x[1])):
            lines.append(f"  {category:12s} → {len(files):3d} files")
            # Show up to 3 sample filenames
            for f in files[:3]:
                lines.append(f"               • {f.name}")
            if len(files) > 3:
                lines.append(f"               ... and {len(files) - 3} more")

        lines.append(f"\nAll files moved to subfolders. Nothing deleted.")
        return "\n".join(lines)

    # ── EXECUTE ──────────────────────────────────────────────────────────
    def organise(self, folder_path: str, dry_run: bool = False) -> str:
        """
        Executes the organisation plan.
        dry_run=True → just show what would happen, don't move anything.
        Creates date-stamped subfolders to avoid conflicts.
        """
        plan = self.scan_folder(folder_path)
        if not plan:
            return "Nothing to organise."

        folder   = Path(folder_path)
        today    = datetime.now().strftime("%Y-%m-%d")
        moved    = 0
        skipped  = 0
        log      = []

        for category, files in plan.items():
            dest_folder = folder / category
            if not dry_run:
                dest_folder.mkdir(exist_ok=True)

            for src in files:
                # Build destination path — handle name conflicts safely
                dest = dest_folder / src.name
                if dest.exists():
                    stem = src.stem
                    suffix = src.suffix
                    dest = dest_folder / f"{stem}_{today}{suffix}"

                if dry_run:
                    log.append(f"[DRY RUN] {src.name} → {category}/")
                else:
                    try:
                        shutil.move(str(src), str(dest))
                        log.append(f"Moved: {src.name} → {category}/")
                        moved += 1
                    except Exception as e:
                        log.append(f"Skipped: {src.name} ({e})")
                        skipped += 1

        if self.memory and not dry_run:
            self.memory.log("file_organiser", "organise",
                            f"Moved {moved} files in {folder_path}")

        if dry_run:
            return f"Dry run complete. Would move {sum(len(f) for f in plan.values())} files."

        summary = f"Done. Moved {moved} files."
        if skipped:
            summary += f" Skipped {skipped} (conflicts or errors)."
        return summary

    # ── VOICE-FRIENDLY FLOW ──────────────────────────────────────────────
    def organise_with_confirmation(self, folder_path: str, listener) -> str:
        """
        Full flow: preview → ask → execute.
        This is what gets called from main.py.
        """
        preview_text = self.preview(folder_path)
        print(preview_text)
        self.speaker.say(
            f"Here's the plan. I'll organise your {folder_path.split(os.sep)[-1]} folder "
            f"into subfolders by file type. Nothing gets deleted. Should I go ahead?"
        )

        response = listener.wait_for_command()
        if not response:
            return "Cancelled."

        # Reuse yes-word logic from tracker — simple check here
        yes_words = {"yes", "yep", "yeah", "sure", "okay", "ok",
                     "go ahead", "do it", "haan", "yup"}
        if any(w in response.lower() for w in yes_words):
            result = self.organise(folder_path)
            return result
        else:
            return "Okay, leaving your files as they are."