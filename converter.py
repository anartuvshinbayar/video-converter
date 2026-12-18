#!/usr/bin/env python3
"""Free offline video converter (uses ffmpeg). Run: python3 converter.py"""
import os, re, shutil, subprocess, threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FORMATS = ["mov", "mp4", "mkv", "avi", "webm", "mpg", "gif", "mp3", "wav"]

def args_for(fmt):
    return {
        "mp4": ["-c:v", "libx264", "-preset", "fast", "-crf", "20", "-c:a", "aac", "-pix_fmt", "yuv420p"],
        "mov": ["-c:v", "libx264", "-preset", "fast", "-crf", "20", "-c:a", "aac", "-pix_fmt", "yuv420p"],
        "mkv": ["-c:v", "libx264", "-preset", "fast", "-crf", "20", "-c:a", "aac"],
        "avi": ["-c:v", "mpeg4", "-q:v", "3", "-c:a", "mp3"],
        "webm": ["-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0", "-c:a", "libopus"],
        "mpg": ["-c:v", "mpeg2video", "-q:v", "3", "-c:a", "mp2"],
        "gif": ["-vf", "fps=12,scale=480:-1:flags=lanczos", "-an"],
        "mp3": ["-vn", "-c:a", "libmp3lame", "-q:a", "2"],
        "wav": ["-vn", "-c:a", "pcm_s16le"],
    }[fmt]

class App:
    def __init__(self, root):
        self.root, self.files = root, []
        root.title("Video Converter"); root.geometry("520x380")
        tk.Button(root, text="Add videos…", command=self.add).pack(pady=8)
        self.lst = tk.Listbox(root, height=8); self.lst.pack(fill="both", expand=True, padx=10)
        row = tk.Frame(root); row.pack(pady=8)
        tk.Label(row, text="Convert to:").pack(side="left")
        self.fmt = tk.StringVar(value="mov")
        ttk.Combobox(row, textvariable=self.fmt, values=FORMATS, width=8, state="readonly").pack(side="left", padx=6)
        self.btn = tk.Button(row, text="Convert", command=self.start); self.btn.pack(side="left")
        tk.Button(row, text="Clear", command=self.clear).pack(side="left", padx=6)
        self.bar = ttk.Progressbar(root, maximum=100); self.bar.pack(fill="x", padx=10)
        self.status = tk.Label(root, text="Output is saved next to the original file."); self.status.pack(pady=6)

    def add(self):
        for f in filedialog.askopenfilenames(title="Pick videos"):
            if f not in self.files:
                self.files.append(f); self.lst.insert("end", os.path.basename(f))

    def clear(self):
        self.files.clear(); self.lst.delete(0, "end")

    def start(self):
        if not self.files: return messagebox.showinfo("Video Converter", "Add some videos first.")
        self.btn.config(state="disabled")
        threading.Thread(target=self.run, args=(list(self.files), self.fmt.get()), daemon=True).start()

    def ui(self, fn): self.root.after(0, fn)

    def run(self, files, fmt):
        done = 0
        for i, src in enumerate(files, 1):
            base = os.path.splitext(src)[0]
            out, n = f"{base}.{fmt}", 1
            while os.path.exists(out): out = f"{base}_{n}.{fmt}"; n += 1
            self.ui(lambda i=i: self.status.config(text=f"Converting {i}/{len(files)}…"))
            p = subprocess.Popen([FFMPEG, "-hide_banner", "-y", "-i", src, *args_for(fmt), out],
                                 stderr=subprocess.PIPE, text=True, errors="ignore")
            dur = None
            for line in p.stderr:
                m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", line)
                if m and dur is None: dur = int(m[1])*3600 + int(m[2])*60 + float(m[3])
                t = re.search(r"time=(\d+):(\d+):([\d.]+)", line)
                if t and dur:
                    pct = (int(t[1])*3600 + int(t[2])*60 + float(t[3])) / dur * 100
                    self.ui(lambda v=pct: self.bar.config(value=min(v, 100)))
            if p.wait() == 0: done += 1
        self.ui(lambda: (self.bar.config(value=100), self.btn.config(state="normal"),
                         self.status.config(text=f"Done: {done}/{len(files)} converted.")))

if __name__ == "__main__":
    root = tk.Tk(); App(root); root.mainloop()
