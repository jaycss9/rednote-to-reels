# RedNote to Instagram Reel Uploader

A small Python automation tool that downloads videos from RedNote (Xiaohongshu) links and uploads them to Instagram as Reels.

The project supports RedNote page URLs, RedNote short links, and direct video URLs. It can run once or poll a URL queue continuously.

## Features

- Extracts video URLs from RedNote page HTML and embedded JSON.
- Resolves `xhslink.com` and `t.cn` short links.
- Downloads direct `.mp4`, `.mov`, `.webm`, and `.m4v` media URLs.
- Authenticates with a saved Instagrapi session, an Instagram `sessionid` cookie, or username/password.
- Converts downloaded videos to a common Instagram-friendly format when FFmpeg is installed.
- Adds hashtags from `tags.txt` when a caption has no hashtags.
- Removes a URL from the queue and deletes the local video only after a successful upload.
- Writes processing and upload history to log files.

## How It Works

For each run, the application performs this sequence:

1. Reads the first non-empty URL in `urls.txt` (or the file supplied with `--url-file`).
2. Resolves a supported short link, if necessary.
3. Downloads a direct media URL or scrapes the RedNote page for an `.mp4` stream URL.
4. Names the file from the extracted RedNote title when possible, otherwise from the URL or a timestamp.
5. Builds the Instagram caption from the downloaded filename. If no hashtag is present, random tags are read from `tags.txt`.
6. Removes duplicate hashtags and sanitizes the local filename.
7. Runs FFmpeg conversion when available: H.264 video, AAC audio, 1080x1920 padded canvas, 30 FPS, and `yuv420p` pixel format.
8. Validates the video and uploads it with Instagrapi using `clip_upload`.
9. On success, records the upload ID in `uploads.log`, removes the processed URL from the queue, and deletes the downloaded file.

Only the first URL is processed during one pass. Continuous mode processes one URL per polling interval.

> Note: RedNote title and description extraction exists in the downloader, but the current top-level workflow derives the Instagram caption from the downloaded filename. This means the exact RedNote description is not automatically used. Use descriptive titles or update `process_url_file()` if the original description should become the caption.

## Project Layout

```text
.
├── main.py                 # Command-line workflow and queue processing
├── login_helper.py         # Interactive session/credential setup
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── urls.txt                # One RedNote or video URL per line
├── tags.txt                # Space-separated fallback hashtags
├── downloader/
│   ├── download.py         # URL resolution, scraping, and downloads
│   └── utils.py            # URL and video-stream extraction helpers
├── uploader/
│   ├── auth.py             # Session loading and Instagram authentication
│   ├── upload.py           # Video validation and Reel upload
│   └── utils.py            # FFprobe-based validation helpers
└── downloads/              # Temporary downloaded videos
```

Generated files include `session.pkl`, `video_processor.log`, and `uploads.log`. They are ignored by Git and should be treated as private.

## Requirements

- Python 3.9 or newer is recommended.
- An Instagram account that is allowed to publish Reels.
- Network access to RedNote and Instagram.
- FFmpeg, including `ffprobe`, recommended for conversion and reliable validation.

This project uses Instagrapi, which communicates with Instagram through an unofficial client. Instagram can change its behavior, require verification, rate-limit requests, or restrict accounts. Use an account and posting schedule that comply with Instagram and RedNote rules.

## Installation

### Windows PowerShell

Open PowerShell in the project directory:

```powershell
cd "C:\path\to\rednote-instagram-auto-uploader"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation for the current user, run PowerShell as your normal user and use:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then activate the environment again.

### macOS/Linux

```bash
cd /path/to/rednote-instagram-auto-uploader
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Install FFmpeg

FFmpeg must be available on `PATH` so both `ffmpeg` and `ffprobe` can be found.

On Windows, install a trusted FFmpeg build, add its `bin` directory to `PATH`, then open a new terminal. Verify it with:

```powershell
ffmpeg -version
ffprobe -version
```

On macOS with Homebrew:

```bash
brew install ffmpeg
```

On Debian/Ubuntu:

```bash
sudo apt update
sudo apt install ffmpeg
```

## Instagram Authentication

The uploader checks authentication in this order:

1. Existing `session.pkl`.
2. `INSTAGRAM_SESSIONID` in `.env`.
3. `INSTAGRAM_USERNAME` and `INSTAGRAM_PASSWORD` in `.env`.

### Recommended: browser session ID

Using a current browser session often avoids password-login checkpoints and two-factor issues.

1. Log in to `instagram.com` in your browser.
2. Open Developer Tools and inspect the cookies for `instagram.com`.
3. Copy the `sessionid` cookie value.
4. Create `.env` from `.env.example` and set `INSTAGRAM_SESSIONID`.
5. Keep the cookie private and never commit or paste it into an issue.

Example:

```dotenv
INSTAGRAM_SESSIONID=your_current_sessionid_cookie
```

### Interactive helper

Run:

```powershell
python login_helper.py
```

The helper first accepts a session ID. If it is left blank, it asks for a username and password. A successful login saves `session.pkl`, which subsequent runs load automatically.

### Username/password fallback

You can set:

```dotenv
INSTAGRAM_USERNAME=your_username
INSTAGRAM_PASSWORD=your_password
```

Password login may trigger a checkpoint, challenge, or temporary block. If that happens, use a fresh browser `sessionid` instead. Never store real credentials in source control; `.env` is ignored by Git.

## Queue and Hashtags

Put one URL on each line of `urls.txt`:

```text
https://www.xiaohongshu.com/explore/example
https://xhslink.com/example
https://example.com/video.mp4
```

Blank lines are ignored. After a successful upload, the first processed URL is removed from the file. Failed downloads or uploads remain in the queue so they can be retried.

Put fallback hashtags in `tags.txt`, separated by spaces:

```text
#reels #trending #fashion #style #instagram
```

The workflow randomly selects two tags when it needs fallback tags. If `tags.txt` cannot be read, it falls back to `#reels #trending`.

## Usage

Process one URL and exit:

```powershell
python main.py
```

Use a different queue or download directory:

```powershell
python main.py --url-file queue.txt --downloads-dir my-downloads
```

Enable detailed logging and tracebacks:

```powershell
python main.py --debug
```

Poll continuously, checking once per hour by default:

```powershell
python main.py --continuous
```

Check every 15 minutes (900 seconds):

```powershell
python main.py --continuous --interval 900
```

### Command-line options

| Option | Default | Purpose |
|---|---|---|
| `-u`, `--url-file` | `urls.txt` | Input queue file |
| `-d`, `--downloads-dir` | `downloads` | Temporary video directory |
| `-c`, `--continuous` | off | Keep polling for URLs |
| `-i`, `--interval` | `3600` | Continuous-mode delay in seconds |
| `--debug` | off | Enable detailed logging and error tracebacks |

The optional `DEBUG`, `CONTINUOUS_MODE`, and `CHECK_INTERVAL` entries in `.env.example` are informational templates only. The current program reads command-line flags instead.

## Logs and Recovery

- `video_processor.log`: normal processing, download, conversion, authentication, and upload messages.
- `uploads.log`: timestamp, source URL, local video path, and Instagram upload ID for successful uploads.
- `downloads/`: temporary files. A failed upload may leave a file here for inspection.

Useful recovery steps:

- If a session fails, delete `session.pkl` and run `python login_helper.py` with a fresh session ID.
- If a URL keeps failing, open it in a browser and try a direct video URL instead.
- Use `python main.py --debug` and inspect `video_processor.log` for the first failure, not only the final exception.
- If Instagram rejects the video, confirm FFmpeg and FFprobe are on `PATH`, then retry so the video is converted and validated.
- If RedNote HTML changes, the stream-extraction patterns in `downloader/utils.py` and `downloader/download.py` may need updating.
- Avoid rapid repeated retries. Login challenges and rate limits generally require waiting and sometimes a new session.

## Common Problems

### `ffmpeg` or `ffprobe` not found

The script can continue without FFmpeg, but conversion is skipped and FFprobe validation is unavailable. Install FFmpeg and restart the terminal so the updated `PATH` is loaded.

### `Failed to find any video URLs`

The RedNote page may require a login, may have changed its HTML structure, or may not contain a video. Try a public post, a fresh URL, or a direct media URL. Use debug mode for more detail.

### `Instagram credentials ... not found`

Make sure `.env` exists in the project root, the variable names are exact, and the virtual environment is active. A previously saved `session.pkl` can also be used instead.

### Login checkpoint or challenge

Instagram may reject automated password login. Authenticate in a browser, copy a current `sessionid`, set `INSTAGRAM_SESSIONID`, and remove an expired `session.pkl` before retrying.

### Upload fails after download

Check that the file is a real video, that `ffprobe` can read it, and that the account can post Reels. The uploader logs video size, caption length, and the underlying exception in debug mode.

## Security and Responsible Use

- Treat `session.pkl`, `.env`, passwords, and session cookies as credentials.
- Do not commit secrets, private videos, or generated logs.
- Only download and republish content you have permission to use.
- Follow Instagram and RedNote terms, copyright requirements, privacy expectations, and rate limits.

## Limitations

- One URL is processed per normal run and per continuous-mode interval.
- Captions are currently generated from the downloaded filename, not the extracted RedNote description.
- The downloader depends on RedNote page structure and may break when the site changes.
- Instagram authentication and upload behavior is controlled by Instagram and Instagrapi, not this project.