# n8n Integration Guide

Complete guide for integrating the Frame Extraction Service with n8n workflows.

## Prerequisites

- Frame extraction service deployed on Railway
- n8n instance (Cloud or self-hosted)
- Service URL: `https://your-app.railway.app`

## Basic Integration

### Single Video Frame Extraction

**Workflow:** Webhook → Extract Frames → Process Results

#### Node 1: Webhook (Trigger)

Receives video file from external source.

**Configuration:**
- Path: `/extract-video-frames`
- Method: POST
- Response: JSON

#### Node 2: HTTP Request - Extract Frames

**Configuration:**
```
Method: POST
URL: https://your-app.railway.app/extract-frames
Authentication: None
Send Body: Yes
Body Content Type: Form-Data

Body Parameters:
┌─────────────┬────────────────────┬──────────────────────┐
│ Name        │ Type               │ Value                │
├─────────────┼────────────────────┼──────────────────────┤
│ video       │ Binary File        │ {{ $binary.data }}   │
│ filename    │ String (optional)  │ {{ $json.videoName }}│
└─────────────┴────────────────────┴──────────────────────┘
```

**Expected Response:**
```json
{
  "success": true,
  "job_id": "abc-123",
  "frame_count": 7,
  "frames": [
    {
      "filename": "video_1.jpg",
      "url": "https://your-app.railway.app/frames/abc-123/video_1.jpg",
      "size": 145678
    }
  ],
  "total_size": 1020456,
  "expires_in_minutes": 20
}
```

#### Node 3: Split Out Items

Splits the `frames` array into individual items for processing.

**Configuration:**
```
Field to Split Out: frames
Include: All Other Fields
```

#### Node 4: HTTP Request - Download Frame

Downloads each frame image for AI analysis.

**Configuration:**
```
Method: GET
URL: {{ $json.url }}
Response Format: File
Binary Property: frameImage
```

## Advanced Workflows

### Workflow 1: AI Video Content Analysis

**Purpose:** Extract frames and analyze with AI vision model

```
┌─────────────────┐
│   Webhook       │ ← Receives video
└────────┬────────┘
         │
         v
┌─────────────────────────────┐
│   HTTP Request              │
│   POST /extract-frames      │
│   Body: video file          │
└────────┬────────────────────┘
         │
         v
┌─────────────────┐
│  Split Out      │ ← Split frames array
│  Items: frames  │
└────────┬────────┘
         │
         v
┌─────────────────────────────┐
│   HTTP Request              │
│   GET frame URL             │
│   Download: frameImage      │
└────────┬────────────────────┘
         │
         v
┌─────────────────────────────┐
│   OpenAI Vision / Google    │
│   Analyze frame content     │
│   Input: {{ $binary.data }} │
└────────┬────────────────────┘
         │
         v
┌─────────────────┐
│   Aggregate     │ ← Collect all results
│   Results       │
└────────┬────────┘
         │
         v
┌─────────────────┐
│   Webhook       │ ← Return analysis
│   Response      │
└─────────────────┘
```

**Node Configuration:**

**1. Webhook Trigger**
```json
{
  "httpMethod": "POST",
  "path": "analyze-video",
  "responseMode": "lastNode"
}
```

**2. Extract Frames**
```json
{
  "method": "POST",
  "url": "https://your-app.railway.app/extract-frames",
  "sendBody": true,
  "contentType": "multipart-form-data",
  "bodyParameters": {
    "parameters": [
      {
        "name": "video",
        "parameterType": "formBinaryData",
        "inputDataFieldName": "data"
      }
    ]
  }
}
```

**3. Split Out Items**
```json
{
  "fieldToSplitOut": "frames",
  "include": "allOtherFields"
}
```

**4. Download Frame**
```json
{
  "method": "GET",
  "url": "={{ $json.url }}",
  "responseFormat": "file",
  "dataPropertyName": "frameImage"
}
```

**5. OpenAI Vision Analysis**
```json
{
  "resource": "vision",
  "operation": "analyze",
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
            "url": "data:image/jpeg;base64,{{ $binary.frameImage.data }}"
          }
        }
      ]
    }
  ]
}
```

**6. Aggregate**
```json
{
  "aggregate": "aggregateAllItemData",
  "fieldsToAggregate": {
    "fields": [
      {
        "fieldName": "frameAnalysis",
        "operation": "push"
      }
    ]
  }
}
```

### Workflow 2: Quality Control Frame Sampling

**Purpose:** Extract frames, filter by quality metrics, send to review

```
Video Input → Extract Frames → Check Image Quality →
Filter Good Frames → Send to Review System
```

**Quality Check Node (Code):**
```javascript
// Check frame quality based on file size and frame number
const frames = $input.item.json.frames;

const qualityFrames = frames.filter((frame, index) => {
  // Keep every other frame (reduce processing)
  if (index % 2 !== 0) return false;

  // Filter by minimum size (avoid blank/corrupt frames)
  if (frame.size < 50000) return false; // < 50KB might be blank

  return true;
});

return {
  json: {
    frames: qualityFrames,
    original_count: frames.length,
    filtered_count: qualityFrames.length
  }
};
```

### Workflow 3: Scheduled Video Processing

**Purpose:** Process videos from cloud storage on schedule

```
┌─────────────────┐
│  Schedule       │ ← Every hour
│  Trigger        │
└────────┬────────┘
         │
         v
┌─────────────────────────────┐
│  Google Drive / S3          │
│  Fetch new videos           │
└────────┬────────────────────┘
         │
         v
┌─────────────────────────────┐
│  Loop Over Videos           │
└────────┬────────────────────┘
         │
         v
┌─────────────────────────────┐
│  Frame Extraction Service   │
└────────┬────────────────────┘
         │
         v
┌─────────────────────────────┐
│  Store Frames in Database   │
└─────────────────────────────┘
```

## Common Patterns

### Pattern 1: Frame URL to Base64

If your AI service needs base64 encoded images:

```javascript
// Code Node
const axios = require('axios');

const frameUrl = $json.url;
const response = await axios.get(frameUrl, { responseType: 'arraybuffer' });
const base64 = Buffer.from(response.data).toString('base64');

return {
  json: {
    filename: $json.filename,
    base64Image: base64,
    mimeType: 'image/jpeg'
  }
};
```

### Pattern 2: Custom Frame Selection

Select specific frames (e.g., only frame 1, 3, 5):

```javascript
// Code Node - Filter specific frames
const frames = $input.item.json.frames;

const selectedFrames = frames.filter((frame, index) => {
  // Get only frames 1, 3, 5 (0-indexed: 0, 2, 4)
  return [0, 2, 4].includes(index);
});

return { json: { frames: selectedFrames } };
```

### Pattern 3: Frame Metadata Storage

Store frame metadata in database before processing:

```javascript
// Code Node - Prepare for DB insert
const frames = $input.item.json.frames;
const jobId = $input.item.json.job_id;

const dbRecords = frames.map(frame => ({
  job_id: jobId,
  frame_filename: frame.filename,
  frame_url: frame.url,
  frame_size: frame.size,
  processed: false,
  created_at: new Date().toISOString()
}));

return dbRecords.map(record => ({ json: record }));
```

## Error Handling

### Handle Expired Frames

Frames expire after 20 minutes. Add retry logic:

```javascript
// Code Node - Check if frames are expired
const response = $input.item.json;

if (response.error && response.error.includes('expired')) {
  // Re-extract frames
  return {
    json: {
      needsReExtraction: true,
      originalJobId: $json.job_id
    }
  };
}

return { json: response };
```

### Handle Service Downtime

```javascript
// Code Node - Retry with exponential backoff
const maxRetries = 3;
const retryCount = $json.retryCount || 0;

if ($json.error && retryCount < maxRetries) {
  const delay = Math.pow(2, retryCount) * 1000; // 1s, 2s, 4s

  await new Promise(resolve => setTimeout(resolve, delay));

  return {
    json: {
      ...($json),
      retryCount: retryCount + 1,
      shouldRetry: true
    }
  };
}

return { json: $json };
```

## Environment Setup

### n8n Cloud

No additional setup required. Just use the Railway URL.

### Self-Hosted n8n

Add environment variables:

```bash
# docker-compose.yml or .env
FRAME_EXTRACTION_URL=https://your-app.railway.app
```

Reference in workflows:
```
URL: {{ $env.FRAME_EXTRACTION_URL }}/extract-frames
```

## Performance Tips

### 1. Parallel Processing

Use n8n's batch processing for multiple videos:

```
Batch: 5 videos at a time
Batch Size: 5
```

### 2. Conditional Frame Download

Only download frames you need:

```javascript
// Only download first 3 frames
const frames = $json.frames.slice(0, 3);
return { json: { frames } };
```

### 3. Cache Frame URLs

Store frame URLs in database to avoid re-extraction:

```javascript
// Check if frames exist in DB first
const existingJob = await getFromDatabase($json.videoHash);

if (existingJob && !existingJob.expired) {
  return { json: existingJob };
}

// Otherwise, extract new frames
// ... call extraction service
```

## Testing Your Workflow

### 1. Use Webhook Testing

```bash
# Test with curl
curl -X POST https://your-n8n.app/webhook/extract-video-frames \
  -F "video=@test.mp4"
```

### 2. Check Logs

Enable logging in n8n:
- Workflow → Settings → Save Execution Data: Always
- View execution logs for debugging

### 3. Test Frame URLs

Verify frames are accessible:
```bash
curl https://your-app.railway.app/frames/job-id/video_1.jpg -o test.jpg
```

## Common Issues

### Issue: "Binary data not found"

**Solution:** Ensure binary data is properly passed:
```
Body Parameter Type: Binary File
Input Data Field Name: data (not binary.data)
```

### Issue: "Frames expired"

**Solution:** Process frames within 20 minutes or re-extract:
```javascript
const expiresAt = new Date($json.created_at);
expiresAt.setMinutes(expiresAt.getMinutes() + 20);

if (new Date() > expiresAt) {
  // Re-extract frames
}
```

### Issue: "No frames extracted"

**Solution:** Check video length (must be >3 seconds):
```javascript
// Validate video before sending
if (videoDuration < 3) {
  throw new Error('Video must be at least 3 seconds long');
}
```

## Complete Example Workflow JSON

Save this as `frame-extraction-workflow.json`:

```json
{
  "name": "Video Frame Extraction and AI Analysis",
  "nodes": [
    {
      "name": "Webhook",
      "type": "n8n-nodes-base.webhook",
      "position": [250, 300],
      "webhookId": "extract-frames",
      "parameters": {
        "httpMethod": "POST",
        "path": "extract-frames",
        "responseMode": "lastNode"
      }
    },
    {
      "name": "Extract Frames",
      "type": "n8n-nodes-base.httpRequest",
      "position": [450, 300],
      "parameters": {
        "method": "POST",
        "url": "https://your-app.railway.app/extract-frames",
        "sendBody": true,
        "contentType": "multipart-form-data",
        "bodyParameters": {
          "parameters": [
            {
              "name": "video",
              "parameterType": "formBinaryData",
              "inputDataFieldName": "data"
            }
          ]
        }
      }
    },
    {
      "name": "Split Frames",
      "type": "n8n-nodes-base.splitOut",
      "position": [650, 300],
      "parameters": {
        "fieldToSplitOut": "frames"
      }
    },
    {
      "name": "Download Frame",
      "type": "n8n-nodes-base.httpRequest",
      "position": [850, 300],
      "parameters": {
        "method": "GET",
        "url": "={{ $json.url }}",
        "responseFormat": "file",
        "dataPropertyName": "frameImage"
      }
    }
  ],
  "connections": {
    "Webhook": {
      "main": [[{ "node": "Extract Frames", "type": "main", "index": 0 }]]
    },
    "Extract Frames": {
      "main": [[{ "node": "Split Frames", "type": "main", "index": 0 }]]
    },
    "Split Frames": {
      "main": [[{ "node": "Download Frame", "type": "main", "index": 0 }]]
    }
  }
}
```

## Next Steps

1. Import workflow JSON into n8n
2. Update service URL
3. Test with sample video
4. Add AI analysis nodes
5. Deploy to production

## Support

- Check n8n execution logs
- Verify frame extraction service health: `/health`
- Test endpoints with curl before integrating
- Review Railway logs for service issues

---

**Happy automating!** 🎬🤖
