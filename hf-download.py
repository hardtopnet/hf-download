"""HuggingFace model downloader with GUI and command-line support."""
import sys
import os
import threading
from huggingface_hub import hf_hub_download, login, list_repo_files

import tkinter as tk
from tkinter import filedialog, messagebox
import argparse
import ctypes

HF_TOKEN = None  # Token will be provided via command line or environment variable

class DownloadThread(threading.Thread):
    """Logic for downloading files in a separate thread."""
    def __init__(self, repo_id, output_dir, progress_callback, stop_event, done_callback):
        super().__init__()
        self.repo_id = clean_repo_id(repo_id)
        self.output_dir = output_dir
        self.progress_callback = progress_callback
        self.stop_event = stop_event
        self.done_callback = done_callback

    def run(self):
        try:
            login(token=HF_TOKEN)
            files = list_repo_files(self.repo_id)
            total = len(files)
            os.makedirs(self.output_dir, exist_ok=True)
            for idx, file in enumerate(files, 1):
                if self.stop_event.is_set():
                    self.done_callback(cancelled=True)
                    return
                hf_hub_download(repo_id=self.repo_id, filename=file, cache_dir=self.output_dir)
                percent = int(idx * 100 / total)
                self.progress_callback(percent)
            self.done_callback(cancelled=False)
        except Exception as e:
            self.done_callback(error=str(e))

def gui():
    """Start the GUI for downloading models."""
    root = tk.Tk()
    root.title("HuggingFace Download")

    tk.Label(root, text="Token:").grid(row=0, column=0, sticky="e")
    token_entry = tk.Entry(root, width=40)
    token_entry.grid(row=0, column=1, padx=5, pady=5)

    token_entry.config(state="normal")
    
    hint_text = "Enter your HF token"
    def show_hint():
        token_entry.delete(0, tk.END)
        token_entry.insert(0, hint_text)
        token_entry.config(fg="grey")
        token_entry.icursor(0)

    def hide_hint(event=None):
        if token_entry.get() == hint_text:
            token_entry.delete(0, tk.END)
            token_entry.config(fg="black")

    def check_hint(event=None):
        if not token_entry.get():
            show_hint()

    if HF_TOKEN:
        token_entry.insert(0, HF_TOKEN)
        token_entry.config(state="disabled", fg="black")
    else:
        show_hint()
        token_entry.bind("<FocusIn>", hide_hint)
        token_entry.bind("<FocusOut>", check_hint)
        token_entry.bind("<Key>", lambda e: hide_hint())

    tk.Label(root, text="Model (repo/model):").grid(row=1, column=0, sticky="e")
    repo_entry = tk.Entry(root, width=40)
    repo_entry.grid(row=1, column=1, padx=5, pady=5)

    tk.Label(root, text="Destination directory:").grid(row=2, column=0, sticky="e")
    dest_entry = tk.Entry(root, width=40)
    dest_entry.grid(row=2, column=1, padx=5, pady=5)

    def browse_dir():
        d = filedialog.askdirectory()
        if d:
            dest_entry.delete(0, tk.END)
            dest_entry.insert(0, d)

    browse_btn = tk.Button(root, text="Browse...", command=browse_dir)
    browse_btn.grid(row=2, column=2, padx=5)

    progress_var = tk.StringVar(value="")
    progress_label = tk.Label(root, textvariable=progress_var)
    progress_label.grid(row=3, column=0, columnspan=3, pady=(0, 5))

    quit_btn = tk.Button(root, text="Quit", command=root.destroy)
    quit_btn.grid(row=4, column=0, pady=10)

    dl_btn = tk.Button(root, text="Download")
    dl_btn.grid(row=4, column=1, pady=10)

    download_thread = None
    stop_event = threading.Event()

    def update_progress(percent):
        progress_var.set(f"Progress: {percent}%")
        root.update_idletasks()

    def download_done(cancelled=False, error=None):
        dl_btn.config(text="Download", state="normal", command=do_download)
        quit_btn.config(state="normal")
        if cancelled:
            progress_var.set("Download canceled.")
        elif error:
            messagebox.showerror("Error", error)
            progress_var.set("Error.")
        else:
            progress_var.set("Download complete!")
            messagebox.showinfo("Success", f"Download finished in {dest_entry.get()}")

    def do_download():
        global HF_TOKEN
        repo_id = repo_entry.get().strip()
        output_dir = dest_entry.get().strip()
        if not repo_id or not output_dir:
            messagebox.showerror("Error", "Please fill in both fields.")
            return

        HF_TOKEN = token_entry.get().strip()
        if HF_TOKEN == hint_text or not HF_TOKEN:
            messagebox.showerror("Error", "Please provide a valid token.")
            return

        dl_btn.config(text="Cancel", state="normal")
        quit_btn.config(state="disabled")
        progress_var.set("Starting download...")
        stop_event.clear()

        def progress_callback(percent):
            root.after(0, update_progress, percent)

        def done_callback(cancelled=False, error=None):
            root.after(0, download_done, cancelled, error)

        nonlocal download_thread
        download_thread = DownloadThread(
            repo_id, output_dir, progress_callback, stop_event, done_callback
        )
        download_thread.start()

        dl_btn.config(command=cancel_download)

    def cancel_download():
        stop_event.set()
        # Immediate interruption: forcibly terminate the thread if running
        # WARNING: This is not recommended for production, but ensures instant stop.
        if download_thread and download_thread.is_alive() and download_thread.ident:
            # Try to close the thread (unsafe, but immediate)
            try:
                ctypes.pythonapi.PyThreadState_SetAsyncExc(
                    ctypes.c_long(download_thread.ident),
                    ctypes.py_object(SystemExit)
                )
                # Manually trigger done_callback to update UI
                root.after(0, download_done, True, None)
            except Exception as exc:
                progress_var.set(f"Immediate cancel failed: {exc}")
        dl_btn.config(state="disabled")
        progress_var.set("Cancelling...")

    dl_btn.config(command=do_download)

    root.mainloop()

def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="HuggingFace model downloader")
    parser.add_argument("--token", required=False, help="HuggingFace access token")
    parser.add_argument(
        "--repo",
        required=False,
        help="HuggingFace model repository (repo/model). If not provided, GUI mode is used.",
    )
    return parser.parse_args()

def clean_repo_id(repo_id: str) -> str:
    """
    In case a full URL is provided, extract just the repo/model part.

    :param repo_id: The repository ID or URL
    :type repo_id: str
    :return: The cleaned repository ID
    :rtype: str
    """
    if repo_id.startswith("https://huggingface.co/"):
        repo_id = repo_id[len("https://huggingface.co/") :]
    return repo_id

def main():
    global HF_TOKEN  # ensure we set the module-level token
    args = parse_args()
    HF_TOKEN = args.token if args.token else None
    gui_mode = args.repo is None

    if HF_TOKEN is None:
        HF_TOKEN = os.environ.get("HF_TOKEN")

    if gui_mode:
        gui()
        sys.exit(0)
    else:
        if HF_TOKEN is None:
            print("Error: HuggingFace token must be provided via --token or HF_TOKEN environment variable.")
            sys.exit(1)
        if args.repo is None:
            print("Error: --repo argument is required in non-GUI mode.")
            sys.exit(1)
        cmdline(args.repo)

def cmdline(repo_id: str):
    repo_id = clean_repo_id(repo_id)
    
    output_dir = os.path.join(os.getcwd(), repo_id.replace("/", "_"))
    # No asynchronous handling in CLI mode
    login(token=HF_TOKEN)
    files = list_repo_files(repo_id)
    os.makedirs(output_dir, exist_ok=True)

    for file in files:
        file_path = hf_hub_download(repo_id=repo_id, filename=file, cache_dir=output_dir)
        print(f"Downloaded: {file_path}")
    print(f"Download finished in {output_dir}")

if __name__ == "__main__":
    main()