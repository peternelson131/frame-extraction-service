# Quick Start Guide

Get your frame extraction service up and running in 5 minutes.

## Option 1: Deploy to Railway (Recommended)

### Step 1: Push to GitHub

```bash
cd frame-extraction-service
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/frame-extraction-service.git
git push -u origin main
```

### Step 2: Deploy on Railway

1. Go to [Railway.app](https://railway.app/) and sign in
2. Click "New Project" → "Deploy from GitHub repo"
3. Select `frame-extraction-service`
4. Railway auto-deploys with FFmpeg included
5. Copy your service URL: `https://your-app.railway.app`

### Step 3: Test

```bash
# Health check
curl https://your-app.railway.app/health

# Extract frames (use any video file)
curl -X POST https://your-app.railway.app/extract-frames \
  -F "video=@myvideo.mp4" \
  -F "filename=test"
```

Done! Your service is live and ready to use with n8n.

## Option 2: Run Locally

### Prerequisites

1. **Python 3.11+**
   ```bash
   python3 --version
   ```

2. **FFmpeg**
   ```bash
   # macOS
   brew install ffmpeg

   # Ubuntu/Debian
   sudo apt-get install ffmpeg

   # Verify
   ffmpeg -version
   ```

### Run

```bash
# Install dependencies
pip install -r requirements.txt

# Start service
python app.py

# Service runs on http://localhost:8080
```

### Test

```bash
# Place a test video in the directory
cp /path/to/your/video.mp4 test.mp4

# Run test script
./test_service.sh

# Or manually test
curl http://localhost:8080/health
```

## Option 3: Run with Docker

```bash
# Build
docker build -t frame-extraction .

# Run
docker run -p 8080:8080 frame-extraction

# Test
curl http://localhost:8080/health
```

## Using with n8n

### Simple Workflow

1. **Add HTTP Request Node**
   - Method: POST
   - URL: `https://your-app.railway.app/extract-frames`
   - Body Content Type: Form-Data
   - Add field: `video` (File type)

2. **Response**
   - You get a JSON with URLs to all extracted frames
   - Each frame URL can be accessed directly for AI analysis

3. **Example Response**
   ```json
   {
     "job_id": "abc-123",
     "frame_count": 7,
     "frames": [
       {
         "filename": "video_1.jpg",
         "url": "https://your-app.railway.app/frames/abc-123/video_1.jpg"
       }
     ]
   }
   ```

### Workflow Pattern

```
[Trigger] → [HTTP: Extract Frames] → [Split Items] → [AI Analysis for each frame]
```

## Key Features

- **Automatic Extraction**: 1 frame every 3 seconds
- **First 20 seconds only**: Perfect for previews/analysis
- **Auto-naming**: Frames named as `filename_1.jpg`, `filename_2.jpg`, etc.
- **Auto-cleanup**: Files deleted after 20 minutes
- **CORS enabled**: Works with any AI service

## Environment Variables (Optional)

Create `.env` file:

```bash
PORT=8080
STORAGE_DIR=/tmp/frame-storage
BASE_URL=https://your-app.railway.app  # Optional, auto-detected
```

## Next Steps

1. ✅ Deploy to Railway
2. ✅ Test with sample video
3. ✅ Integrate with n8n
4. ✅ Connect to AI image analysis service
5. ✅ Build your workflow!

## Troubleshooting

**Service not starting?**
- Check Railway logs
- Verify FFmpeg is installed: `curl {url}/health`

**No frames extracted?**
- Video must be at least 3 seconds long
- Check supported formats: MP4, AVI, MOV, MKV, WebM, FLV

**Frames expired?**
- Re-run extraction (automatic cleanup after 20 min)

## Support

- Check Railway dashboard logs
- Test locally with Docker
- Review README.md for detailed docs

---

**Ready to go!** 🚀
