# n8n Workflow Setup Guide

This guide will help you set up n8n workflows to use your frame extraction service.

## 🎯 Available Workflows

I've created 2 ready-to-use workflows for you:

### 1. **Basic Frame Extraction** (`frame-extraction-basic.json`)
Simple workflow that extracts frames and returns URLs

**Flow**:
```
Webhook → Extract Frames → Return URLs
```

**Use case**: Quick frame extraction, get frame URLs for later use

### 2. **Frame Extraction + AI Analysis** (`frame-extraction-with-ai-analysis.json`)
Complete workflow that extracts frames, downloads them, and prepares for AI analysis

**Flow**:
```
Webhook → Extract Frames → Split Frames → Download Each Frame →
Prepare for AI → AI Analysis → Aggregate Results → Return
```

**Use case**: Full video analysis pipeline with AI vision services

---

## 📥 Import Workflows into n8n

### Step 1: Access Your n8n Instance

Open your n8n instance in your browser.

### Step 2: Import Workflow

**Option A: Import from File**

1. Click **"Add workflow"** (+ button)
2. Click the **"⋮"** menu (three dots) in top right
3. Select **"Import from File"**
4. Choose the workflow JSON file:
   - `frame-extraction-basic.json` OR
   - `frame-extraction-with-ai-analysis.json`
5. Click **"Import"**

**Option B: Import from Clipboard**

1. Open the JSON file in a text editor
2. Copy all the content (Cmd+A, Cmd+C)
3. In n8n, click **"Add workflow"**
4. Click **"⋮"** menu → **"Import from URL/Text"**
5. Paste the JSON
6. Click **"Import"**

---

## 🔧 Workflow 1: Basic Frame Extraction

### Setup Steps

1. **Import** `frame-extraction-basic.json`
2. **Activate** the workflow (toggle switch in top right)
3. **Get webhook URL**: Click on "Webhook - Upload Video" node to see the test URL

### Test the Workflow

**Using curl:**
```bash
# Replace YOUR_WEBHOOK_URL with the URL from n8n
curl -X POST YOUR_WEBHOOK_URL \
  -F "video=@/path/to/video.mp4" \
  -F "videoName=my-test"
```

**Expected Response:**
```json
{
  "success": true,
  "job_id": "abc-123",
  "frame_count": 7,
  "frames": [
    {
      "filename": "my-test_1.jpg",
      "url": "https://frame-extraction-service-production.up.railway.app/frames/abc-123/my-test_1.jpg",
      "size": 145678
    }
  ],
  "expires_in_minutes": 20
}
```

### What It Does

1. **Receives video** via webhook
2. **Sends to frame extraction service**
3. **Returns frame URLs** immediately
4. You can use these URLs in other workflows or services

---

## 🤖 Workflow 2: Frame Extraction + AI Analysis

### Setup Steps

1. **Import** `frame-extraction-with-ai-analysis.json`
2. Review the workflow nodes
3. **Add your AI service** (see below)
4. **Activate** the workflow

### Workflow Nodes Explained

**1. Webhook - Upload Video**
- Receives video file via POST request
- Trigger for the workflow

**2. Extract Frames**
- Sends video to your Railway service
- Gets back array of frame URLs

**3. Split Into Individual Frames**
- Splits the frames array
- Each frame becomes a separate workflow item

**4. Download Frame Image**
- Downloads each frame image from the URL
- Stores as binary data for AI processing

**5. Prepare Frame for AI**
- Extracts frame metadata
- Prepares data structure for AI service

**6. AI Analysis (Connect Your Service)**
- **⚠️ YOU NEED TO CONFIGURE THIS**
- Replace with your AI vision service
- Options below

**7. Aggregate All Frame Results**
- Combines all frame analyses
- Creates single result object

**8. Return Results**
- Sends complete analysis back to webhook caller

### Configure AI Analysis

Replace the **"AI Analysis (Connect Your Service)"** node with one of these:

#### Option A: OpenAI Vision API

1. Delete the placeholder node
2. Add **HTTP Request** node
3. Configure:
   ```
   Method: POST
   URL: https://api.openai.com/v1/chat/completions
   Authentication: Header Auth
   - Name: Authorization
   - Value: Bearer YOUR_OPENAI_API_KEY

   Body (JSON):
   {
     "model": "gpt-4-vision-preview",
     "messages": [
       {
         "role": "user",
         "content": [
           {
             "type": "text",
             "text": "Describe what you see in this video frame"
           },
           {
             "type": "image_url",
             "image_url": {
               "url": "={{ $json.url }}"
             }
           }
         ]
       }
     ],
     "max_tokens": 300
   }
   ```

#### Option B: Google Cloud Vision

1. Delete the placeholder node
2. Add **Google Cloud Vision** node
3. Configure:
   ```
   Credential: Your Google Cloud credentials
   Operation: Analyze
   Binary Property: frameImage
   Features: LABEL_DETECTION, TEXT_DETECTION
   ```

#### Option C: Custom AI Service

1. Delete the placeholder node
2. Add **HTTP Request** node
3. Configure to match your AI service API

### Test the Complete Workflow

```bash
curl -X POST YOUR_WEBHOOK_URL \
  -F "video=@/path/to/video.mp4" \
  -F "videoName=test-video"
```

**Expected Response:**
```json
{
  "success": true,
  "totalFrames": 7,
  "frames": [
    {
      "filename": "test-video_1.jpg",
      "url": "...",
      "frameNumber": "1"
    }
  ],
  "analyses": [
    "AI analysis result 1",
    "AI analysis result 2",
    ...
  ]
}
```

---

## 🎨 Customization Ideas

### Filter Frames Before Analysis

Add a **Code** node after "Split Into Individual Frames":

```javascript
// Only analyze every other frame (reduce cost)
const frameNumber = parseInt($json.filename.match(/(\d+)\.jpg$/)?.[1] || '0');

if (frameNumber % 2 !== 0) {
  return null; // Skip this frame
}

return $input.item;
```

### Add Frame Quality Check

Add a **Code** node after "Download Frame Image":

```javascript
// Skip frames that are too small (might be blank)
const minSize = 50000; // 50KB minimum

if ($json.size < minSize) {
  console.log(`Skipping frame ${$json.filename} - too small`);
  return null;
}

return $input.item;
```

### Store Frames in Database

Add a **Postgres** or **MySQL** node after "Download Frame Image":

```sql
INSERT INTO video_frames (job_id, filename, url, size, created_at)
VALUES (
  '{{ $json.job_id }}',
  '{{ $json.filename }}',
  '{{ $json.url }}',
  {{ $json.size }},
  NOW()
)
```

### Send Results to Webhook

Add a **Webhook** node at the end to notify another service:

```
Method: POST
URL: https://your-app.com/api/video-analyzed
Body: {{ $json }}
```

---

## 🔍 Monitoring & Debugging

### View Execution Data

1. Click on any node
2. Click **"Execute Node"** to test individually
3. View the output in the right panel

### Check Execution History

1. Go to **"Executions"** tab
2. See all past workflow runs
3. Click any execution to see details

### Enable Error Workflow

Create an error workflow to handle failures:

1. Create new workflow
2. Add **Error Trigger** node
3. Add notification or logging
4. In your main workflow: Settings → Error Workflow → Select the error workflow

---

## 📊 Performance Tips

### Reduce API Calls

**Process fewer frames:**
```javascript
// Only analyze first 3 frames
const frames = $json.frames.slice(0, 3);
return { json: { frames } };
```

### Parallel Processing

n8n processes items in parallel by default, but you can control it:

1. Workflow Settings
2. Execution Order: "v1" (parallel) or "v0" (sequential)

### Add Rate Limiting

Add a **Wait** node between AI calls:

```
Time: 1 second
Operation: Wait for time
```

---

## 🆘 Troubleshooting

### Issue: "Binary data not found"

**Solution:** Check the binary property name matches:
- In Download Frame: `dataPropertyName: "frameImage"`
- In AI node: Reference `{{ $binary.frameImage }}`

### Issue: Frames expired (404)

**Solution:** Frames auto-delete after 20 minutes. Either:
- Process faster
- Re-extract frames
- Store frames in your own storage

### Issue: Workflow times out

**Solution:**
- Reduce number of frames processed
- Increase workflow timeout in settings
- Process frames in batches

### Issue: AI service errors

**Solution:**
- Check API credentials
- Verify rate limits
- Check image URL is accessible
- Review AI service logs

---

## 📝 Quick Reference

### Frame Extraction Service

**URL:** https://frame-extraction-service-production.up.railway.app/

**Endpoints:**
- `POST /extract-frames` - Extract frames from video
- `GET /frames/{job_id}/{filename}` - Get frame image
- `GET /health` - Check service status

**Frame Settings:**
- Interval: 3 seconds
- Duration: First 20 seconds
- Output: ~7 frames per video
- TTL: 20 minutes

---

## 🚀 Next Steps

1. ✅ Import workflow(s) into n8n
2. ✅ Test basic frame extraction
3. ✅ Add AI service (if using advanced workflow)
4. ✅ Test complete pipeline
5. ✅ Customize for your use case
6. ✅ Deploy to production

---

## 🎯 Example Use Cases

### Video Content Moderation
```
Upload Video → Extract Frames → AI Analysis →
Flag Inappropriate → Send Alert
```

### Product Video Analysis
```
Upload Product Video → Extract Frames →
Detect Products → Extract Metadata → Store in DB
```

### Scene Detection
```
Upload Video → Extract Frames → Compare Frames →
Identify Scene Changes → Create Chapters
```

### Quality Control
```
Upload Video → Extract Frames → Check Resolution →
Verify Encoding → Generate Report
```

---

**Need help?** Check the main documentation:
- `README.md` - Complete API docs
- `N8N_INTEGRATION.md` - Detailed integration guide
- `DEPLOYMENT.md` - Service deployment info

**Your frame extraction service is ready to use with n8n!** 🎉
