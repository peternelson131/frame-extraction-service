# Frame Extraction Microservice

A lightweight Flask-based microservice that extracts frames from videos at regular intervals using FFmpeg. Designed for AI image analysis workflows with automatic cleanup and n8n integration.

## Features

- Extract 1 frame every 3 seconds from videos
- Process only the first 20 seconds of each video
- Automatic file naming with incremental numbers (e.g., `video_1.jpg`, `video_2.jpg`)
- Auto-cleanup: frames are automatically deleted after 20 minutes
- RESTful API with CORS support
- Docker containerized
- Free hosting on Railway.app
- Support for multiple video formats (MP4, AVI, MOV, MKV, WebM, FLV)

## Use Case

This microservice is designed for AI-powered video analysis workflows:

1. **n8n** sends video to this service
2. **This service** extracts frames at 3-second intervals (first 20 seconds only)
3. **AI image scanner** analyzes the extracted frames
4. **Automatic cleanup** removes frames after 20 minutes

## API Endpoints

### Health Check

```bash
GET /health
```

Response:
```json
{
  "status": "healthy",
  "ffmpeg_available": true,
  "service": "frame-extraction",
  "version": "1.0.0",
  "active_jobs": 5,
  "file_expiry_minutes": 20,
  "frame_interval_seconds": 3,
  "max_video_duration_seconds": 20
}
```

### Extract Frames

```bash
POST /extract-frames
Content-Type: multipart/form-data

video: <video_file>
filename: <custom_name> (optional)
```

**Parameters:**
- `video` (required): The video file to process
- `filename` (optional): Custom base name for output frames (default: uses video filename)

**Response:**
```json
{
  "success": true,
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "frame_count": 7,
  "frames": [
    {
      "filename": "myvideo_1.jpg",
      "url": "https://your-app.railway.app/frames/550e8400-e29b-41d4-a716-446655440000/myvideo_1.jpg",
      "size": 125678
    },
    {
      "filename": "myvideo_2.jpg",
      "url": "https://your-app.railway.app/frames/550e8400-e29b-41d4-a716-446655440000/myvideo_2.jpg",
      "size": 128456
    }
  ],
  "total_size": 856789,
  "expires_in_minutes": 20,
  "extraction_settings": {
    "frame_interval_seconds": 3,
    "video_duration_processed": 20,
    "expected_frames": 7
  },
  "message": "Extracted 7 frames. Files will be available for 20 minutes."
}
```

**Example with curl:**
```bash
curl -X POST https://your-app.railway.app/extract-frames \
  -F "video=@sample.mp4" \
  -F "filename=my-custom-name"
```

### Get Frame

```bash
GET /frames/<job_id>/<filename>
```

Returns the JPEG image file. Supports CORS for external AI services.

**Example:**
```bash
curl https://your-app.railway.app/frames/550e8400-e29b-41d4-a716-446655440000/myvideo_1.jpg \
  -o frame_1.jpg
```

### Get Job Info

```bash
GET /jobs/<job_id>
```

Returns metadata about a job and its frames.

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "created_at": "2025-11-08T10:30:00",
  "expires_in_seconds": 1140,
  "frame_count": 7,
  "total_size": 856789,
  "original_filename": "sample.mp4",
  "base_filename": "sample",
  "frames": [
    {
      "filename": "sample_1.jpg",
      "url": "https://your-app.railway.app/frames/550e8400-e29b-41d4-a716-446655440000/sample_1.jpg"
    }
  ]
}
```

## Configuration

### Frame Extraction Settings

- **Frame Interval**: 1 frame every **3 seconds**
- **Max Duration**: Only processes first **20 seconds** of video
- **Expected Frames**: ~7 frames per video (20 seconds ÷ 3 seconds)
- **Frame Format**: JPEG (high quality)
- **Auto-Cleanup**: Frames deleted after **20 minutes**

### Environment Variables

- `PORT` - Server port (default: 8080, automatically set by Railway)
- `BASE_URL` - Base URL for frame URLs (optional, auto-detected if not set)
- `STORAGE_DIR` - Frame storage directory (default: `/tmp/frame-storage`)

## Deployment to Railway.app

### Step 1: Initialize Git Repository

```bash
cd frame-extraction-service
git init
git add .
git commit -m "Initial commit: Frame extraction microservice"
```

### Step 2: Create GitHub Repository

```bash
# Create a new repository on GitHub, then:
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/frame-extraction-service.git
git push -u origin main
```

### Step 3: Deploy on Railway

1. Go to [Railway.app](https://railway.app/)
2. Click "New Project"
3. Select "Deploy from GitHub repo"
4. Choose your `frame-extraction-service` repository
5. Railway will automatically:
   - Detect the Dockerfile
   - Build the container with FFmpeg
   - Deploy the service
6. Once deployed, Railway provides a public URL: `https://your-app.railway.app`

### Step 4: Test Deployment

```bash
# Health check
curl https://your-app.railway.app/health

# Extract frames from a test video
curl -X POST https://your-app.railway.app/extract-frames \
  -F "video=@test.mp4" \
  -F "filename=test-video"
```

### Step 5: Enable Auto-Deploy

Railway automatically redeploys on every push to `main`:

```bash
# Make changes
git add .
git commit -m "Update feature"
git push origin main

# Railway will auto-deploy the changes
```

## Local Development

### Prerequisites

- Python 3.11+
- FFmpeg installed locally

#### Install FFmpeg

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install ffmpeg
```

**Windows:**
Download from [ffmpeg.org](https://ffmpeg.org/download.html)

### Run Locally

```bash
# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py

# Test locally
curl http://localhost:8080/health
```

### Test with Docker

```bash
# Build image
docker build -t frame-extraction-service .

# Run container
docker run -p 8080:8080 frame-extraction-service

# Test
curl http://localhost:8080/health
```

## Integration with n8n

### Basic Workflow Setup

**Node 1: HTTP Request - Extract Frames**

- **Method**: `POST`
- **URL**: `https://your-app.railway.app/extract-frames`
- **Body Content Type**: `Form-Data`
- **Body Parameters**:
  - **Name**: `video`
  - **Parameter Type**: `File`
  - **Input Data Field Name**: `data` (your video binary field)
  - **Name**: `filename` (optional)
  - **Parameter Type**: `String`
  - **Value**: `{{ $json.videoName }}` (custom name)

**Node 2: Split Out Items**

Split the `frames` array from the response so you can process each frame individually.

**Node 3: HTTP Request - Get Frame for AI Analysis**

For each frame URL, download and send to your AI service:

- **Method**: `GET`
- **URL**: `{{ $json.url }}`
- **Response Format**: `File`

**Node 4: AI Image Analysis**

Send each frame to your AI service (e.g., OpenAI Vision, Google Vision, etc.)

### Advanced n8n Workflow Example

```
┌──────────────┐
│   Webhook    │
│ (get video)  │
└──────┬───────┘
       │
       v
┌──────────────────────────┐
│  HTTP Request            │
│  POST /extract-frames    │
│  Returns: job_id, frames │
└──────┬───────────────────┘
       │
       v
┌──────────────────┐
│  Split Out Items │
│  (frames array)  │
└──────┬───────────┘
       │
       v
┌────────────────────────┐
│  Loop over frames      │
│  for AI analysis       │
└────────┬───────────────┘
         │
         v
┌────────────────────────┐
│  HTTP Request          │
│  GET /frames/job/file  │
│  Download frame image  │
└────────┬───────────────┘
         │
         v
┌────────────────────────┐
│  AI Vision API         │
│  Analyze frame content │
└────────┬───────────────┘
         │
         v
┌────────────────────────┐
│  Aggregate Results     │
│  Collect all analyses  │
└────────────────────────┘
```

### Example n8n JSON Configuration

```json
{
  "nodes": [
    {
      "name": "Extract Frames",
      "type": "n8n-nodes-base.httpRequest",
      "parameters": {
        "method": "POST",
        "url": "https://your-app.railway.app/extract-frames",
        "sendBody": true,
        "bodyParameters": {
          "parameters": [
            {
              "name": "video",
              "parameterType": "formBinaryData",
              "inputDataFieldName": "data"
            },
            {
              "name": "filename",
              "value": "={{ $json.videoName }}"
            }
          ]
        },
        "options": {}
      }
    }
  ]
}
```

## Frame Naming Convention

Frames are automatically named using this pattern:

```
{base_filename}_{frame_number}.jpg
```

**Examples:**
- Input: `my-video.mp4` → Frames: `my-video_1.jpg`, `my-video_2.jpg`, ...
- Custom: `filename=product-demo` → Frames: `product-demo_1.jpg`, `product-demo_2.jpg`, ...

The frame number corresponds to the extraction order (1-indexed).

## File Size Limits

- **Maximum upload**: 500MB
- **Timeout per operation**: 2 minutes
- **Typical frame size**: 100-200KB per JPEG

## Supported Video Formats

**Input:** MP4, AVI, MOV, MKV, WebM, FLV
**Output:** JPEG images (high quality, q=2)

## Monitoring

### Check Service Health

```bash
curl https://your-app.railway.app/health
```

### Railway Dashboard

- View logs in Railway dashboard
- Monitor CPU/memory usage
- Check active jobs count
- View deployment status

### Check Job Status

```bash
curl https://your-app.railway.app/jobs/{job_id}
```

## Troubleshooting

### "File too large" error

- Maximum file size is 500MB
- For larger videos, trim or compress before upload
- Or increase `MAX_CONTENT_LENGTH` in `app.py`

### "Frame extraction timed out"

- Timeout is 2 minutes
- Check video codec compatibility
- Increase timeout in `extract_frames()` function if needed

### No frames extracted

- Verify video is at least 3 seconds long
- Check if video file is corrupted
- Review Railway logs for FFmpeg errors

### Frames already expired

- Frames auto-delete after 20 minutes
- Re-extract if needed
- Adjust `FILE_EXPIRY_MINUTES` if you need longer retention

### n8n Integration Issues

- Ensure `Content-Type` is `multipart/form-data`
- Set Parameter Type to `File` (not `String`)
- Verify video binary data is properly passed
- Check Railway logs for request details

## Security Notes

- No authentication implemented (add API keys for production)
- CORS enabled for all origins (restrict for production)
- Temporary files automatically cleaned up
- Files stored in `/tmp` (ephemeral on Railway)
- 20-minute TTL prevents storage buildup

## Railway Free Tier Limits

Railway free tier includes:
- 500 hours/month execution time
- 512MB RAM
- 1GB storage (ephemeral)
- Shared CPU

**Estimated Capacity:**
- ~1000 videos/month (30 seconds each)
- ~7000 frames/month
- Concurrent processing: 2-3 videos

For production use with high volume:
- Upgrade to Railway Pro ($5/month)
- Implement job queuing
- Add persistent storage (S3, GCS)

## Future Enhancements

- [ ] Add API key authentication
- [ ] Support custom frame intervals
- [ ] Support custom video duration limits
- [ ] Add frame resolution options
- [ ] Implement job queue for concurrent processing
- [ ] Add webhook callbacks when frames are ready
- [ ] Support cloud storage (S3, GCS) integration
- [ ] Add batch processing endpoint
- [ ] Custom image format options (PNG, WebP)

## API Response Examples

### Successful Frame Extraction

```json
{
  "success": true,
  "job_id": "abc123",
  "frame_count": 7,
  "frames": [
    {
      "filename": "video_1.jpg",
      "url": "https://app.railway.app/frames/abc123/video_1.jpg",
      "size": 145678
    }
  ],
  "total_size": 1020456,
  "expires_in_minutes": 20,
  "extraction_settings": {
    "frame_interval_seconds": 3,
    "video_duration_processed": 20,
    "expected_frames": 7
  },
  "message": "Extracted 7 frames. Files will be available for 20 minutes."
}
```

### Error Response

```json
{
  "error": "Frame extraction failed",
  "details": "FFmpeg frame extraction failed: Invalid video format"
}
```

## License

MIT License - Free to use and modify

## Support

For issues or questions:
1. Check Railway logs for detailed error messages
2. Test locally with Docker to isolate issues
3. Verify FFmpeg is working: `curl https://your-app.railway.app/health`
4. Check video file format and size

## Author

Built for n8n + AI image analysis workflows with automatic frame extraction and cleanup.
