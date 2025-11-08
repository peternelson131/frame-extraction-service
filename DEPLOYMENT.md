# Deployment Instructions

Complete guide to deploy your Frame Extraction Service to Railway.app

## Prerequisites

- [x] Git repository initialized ✓
- [ ] GitHub account
- [ ] Railway.app account (free tier works)

## Step-by-Step Deployment

### 1. Create GitHub Repository

```bash
# Go to GitHub and create a new repository named: frame-extraction-service
# Then push your code:

cd frame-extraction-service
git remote add origin https://github.com/YOUR_USERNAME/frame-extraction-service.git
git branch -M main
git push -u origin main
```

### 2. Deploy to Railway

#### Option A: Deploy via Railway CLI (Fastest)

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Initialize and deploy
railway init
railway up

# Get deployment URL
railway domain
```

#### Option B: Deploy via Railway Dashboard (Recommended)

1. Go to [Railway.app](https://railway.app/)
2. Click **"New Project"**
3. Select **"Deploy from GitHub repo"**
4. Authorize Railway to access your GitHub
5. Select repository: `frame-extraction-service`
6. Railway will:
   - Detect Dockerfile automatically
   - Install FFmpeg in container
   - Build and deploy service
   - Generate a public URL

**Expected deployment time:** 2-3 minutes

### 3. Get Your Service URL

Once deployed, Railway provides a URL like:
```
https://frame-extraction-service-production-xxxx.up.railway.app
```

### 4. Verify Deployment

```bash
# Test health endpoint
curl https://your-app.railway.app/health

# Expected response:
{
  "status": "healthy",
  "ffmpeg_available": true,
  "service": "frame-extraction",
  "version": "1.0.0",
  "active_jobs": 0,
  "file_expiry_minutes": 20,
  "frame_interval_seconds": 3,
  "max_video_duration_seconds": 20
}
```

### 5. Test Frame Extraction

```bash
# Extract frames from a test video
curl -X POST https://your-app.railway.app/extract-frames \
  -F "video=@test.mp4" \
  -F "filename=test-video" \
  | python3 -m json.tool
```

**Expected response:**
```json
{
  "success": true,
  "job_id": "abc-123-def-456",
  "frame_count": 7,
  "frames": [
    {
      "filename": "test-video_1.jpg",
      "url": "https://your-app.railway.app/frames/abc-123/test-video_1.jpg",
      "size": 145678
    }
  ],
  "expires_in_minutes": 20
}
```

### 6. Download a Frame

```bash
# Use the URL from the response
curl "https://your-app.railway.app/frames/abc-123/test-video_1.jpg" \
  -o frame.jpg

# Verify the image
open frame.jpg  # macOS
# or
xdg-open frame.jpg  # Linux
```

## Environment Configuration (Optional)

Railway automatically sets `PORT`. For custom configuration:

1. Go to Railway dashboard
2. Select your project
3. Click **"Variables"**
4. Add environment variables:

```bash
STORAGE_DIR=/tmp/frame-storage
BASE_URL=https://your-custom-domain.com
```

## Custom Domain (Optional)

### Add Custom Domain in Railway

1. Go to project **Settings**
2. Click **"Domains"**
3. Add your custom domain: `frames.yourdomain.com`
4. Update DNS records as shown by Railway
5. Wait for SSL certificate (automatic)

### Update BASE_URL

```bash
BASE_URL=https://frames.yourdomain.com
```

## Auto-Deploy Setup

Railway automatically redeploys on every push to `main`:

```bash
# Make changes
vim app.py

# Commit and push
git add .
git commit -m "Updated frame quality"
git push origin main

# Railway auto-deploys (2-3 min)
```

## Monitoring

### Railway Dashboard

- **Logs**: Real-time application logs
- **Metrics**: CPU, Memory, Network usage
- **Deployments**: View deployment history

### Check Service Health

```bash
# Monitor service status
watch -n 10 'curl -s https://your-app.railway.app/health | python3 -m json.tool'
```

### View Active Jobs

The `/health` endpoint shows `active_jobs` count:

```json
{
  "active_jobs": 5
}
```

## Scaling (Optional)

Railway free tier includes:
- 500 hours/month
- 512MB RAM
- 1GB storage
- Shared CPU

### Upgrade to Railway Pro

For production workloads:
- $5/month base
- 8GB RAM
- 2 vCPU
- Priority support

### Scaling Tips

1. **Horizontal Scaling**: Deploy multiple instances
2. **Queue System**: Add Redis for job queue
3. **CDN**: Use Cloudflare for frame delivery
4. **Storage**: Integrate S3/GCS for long-term storage

## Troubleshooting

### Deployment Failed

**Check Dockerfile:**
```bash
# Test locally first
docker build -t frame-extraction .
docker run -p 8080:8080 frame-extraction
```

**Check Railway Logs:**
- Go to Railway dashboard → Deployments → View logs

### Service Returns 500 Error

**Check FFmpeg installation:**
```bash
curl https://your-app.railway.app/health
```

Should show `"ffmpeg_available": true`

**Check Railway logs for errors:**
- Look for Python exceptions
- Verify file upload size limits

### Frames Not Accessible

**Check frame expiry:**
- Frames auto-delete after 20 minutes
- Re-extract if expired

**Check job_id:**
```bash
curl https://your-app.railway.app/jobs/YOUR_JOB_ID
```

### Out of Memory

**Reduce concurrent jobs:**
```python
# app.py - Add rate limiting
from flask_limiter import Limiter

limiter = Limiter(app, default_limits=["5 per minute"])
```

**Or upgrade Railway plan**

## Security Considerations

### Production Recommendations

1. **Add API Authentication:**

```python
# app.py
API_KEY = os.environ.get('API_KEY')

@app.before_request
def check_api_key():
    if request.endpoint != 'health':
        api_key = request.headers.get('X-API-Key')
        if api_key != API_KEY:
            return jsonify({'error': 'Unauthorized'}), 401
```

2. **Restrict CORS:**

```python
# app.py
ALLOWED_ORIGINS = os.environ.get('ALLOWED_ORIGINS', '*')

response.headers['Access-Control-Allow-Origin'] = ALLOWED_ORIGINS
```

3. **Add Rate Limiting:**

```bash
pip install flask-limiter
```

```python
from flask_limiter import Limiter

limiter = Limiter(
    app,
    key_func=lambda: request.remote_addr,
    default_limits=["100 per hour"]
)
```

4. **Enable HTTPS Only:**

Railway provides automatic SSL. Enforce HTTPS:

```python
@app.before_request
def enforce_https():
    if request.headers.get('X-Forwarded-Proto') == 'http':
        return redirect(request.url.replace('http://', 'https://'))
```

## Cost Estimation

### Railway Free Tier

- **Monthly limit**: 500 hours
- **Cost per video**: ~30 seconds processing
- **Estimated capacity**: ~6000 videos/month
- **Cost**: $0

### Railway Pro

- **Base**: $5/month
- **Usage**: $0.000231/GB-hour (memory)
- **Egress**: $0.10/GB
- **Estimated**: $10-20/month for moderate use

## Backup & Disaster Recovery

### Code Backup

Git repository is your backup:
```bash
git remote add backup https://gitlab.com/user/frame-extraction-service.git
git push backup main
```

### Database Backup (if added)

```bash
# Backup job metadata to S3
railway run python scripts/backup_metadata.py
```

### Rollback Deployment

```bash
# Railway dashboard → Deployments → Select previous version → Redeploy
```

## Next Steps

1. ✅ Service deployed to Railway
2. ✅ Health check verified
3. ✅ Test frame extraction
4. [ ] Integrate with n8n (see N8N_INTEGRATION.md)
5. [ ] Add monitoring/alerts
6. [ ] Set up production security

## Support

- Railway Status: https://railway.app/status
- Railway Docs: https://docs.railway.app
- GitHub Issues: Create issue in your repo

---

**Deployment complete!** 🚀

Your frame extraction service is now live and ready to process videos.

**Service URL:** https://your-app.railway.app
**Health Check:** https://your-app.railway.app/health
**API Docs:** See README.md
