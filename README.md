# hf-download

Tiny Hugging Face repository downloader (GUI + CLI) built on `huggingface_hub`.

- **GUI mode**: pick token, repo, destination folder.
- **CLI mode**: download all files from a repo into a local folder.

## Requirements

- Python 3.x
- A Hugging Face access token (recommended: a *read* token)

Create a token here: https://huggingface.co/settings/tokens

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Usage

### GUI mode (default)

If you do not pass `--repo`, the script starts the GUI:

```powershell
python .\hf-download.py
```

In the GUI:

- Fill **Token** (or provide it via environment variable, see below)
- Fill **Model (repo/model)** (example: `gpt2` or `org/model`; full HF page URL can also be used)
- Pick **Destination directory**
- Click **Download**

### CLI mode

CLI mode is enabled when you pass `--repo`.

- Provide token via `--token`:

```powershell
python .\hf-download.py --token "YOUR_TOKEN" --repo "gpt2"
```

- Or provide token via environment variable `HF_TOKEN`:

```powershell
$env:HF_TOKEN = "YOUR_TOKEN"
python .\hf-download.py --repo "gpt2"
```

**Output folder (CLI):**

In CLI mode, files are downloaded into a folder named like the repo, with `/` replaced by `_`:

- Repo `org/model` -> folder `org_model` in the current working directory

## Notes / Troubleshooting

- **Private or gated repos**: you must use a token with access.
- **Where files are stored**: the script uses `hf_hub_download(..., cache_dir=...)`. This creates/uses a Hugging Face-style cache layout under the chosen directory.
- **Cancel in GUI**: the cancel button attempts an immediate stop by terminating the worker thread. This is intentionally forceful and may leave partial files on disk.
- **Windows GUI**: `tkinter` is used. On some Python installs, it may require an additional optional component.

## Security

- Treat your HF token like a password.
- Prefer passing it via `HF_TOKEN` rather than saving it anywhere.

