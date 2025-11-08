# n8n Workflows for Frame Extraction Service

Ready-to-use n8n workflows for video frame extraction and AI analysis.

## 📦 What's Included

This directory contains:

- **`frame-extraction-basic.json`** - Simple frame extraction workflow
- **`frame-extraction-with-ai-analysis.json`** - Complete AI analysis pipeline
- **`SETUP_GUIDE.md`** - Detailed setup instructions

## 🚀 Quick Start

### 1. Import Workflow

In n8n:
1. Click "Add workflow" → "⋮" menu → "Import from File"
2. Select `frame-extraction-basic.json`
3. Activate the workflow

### 2. Get Webhook URL

Click the "Webhook - Upload Video" node to see your webhook URL.

### 3. Test It

```bash
curl -X POST YOUR_WEBHOOK_URL \
  -F "video=@video.mp4" \
  -F "videoName=test"
```

### 4. Get Frame URLs

You'll receive a JSON response with URLs to all extracted frames!

## 📊 Workflow Comparison

| Feature | Basic | AI Analysis |
|---------|-------|-------------|
| Extract frames | ✅ | ✅ |
| Return URLs | ✅ | ✅ |
| Download frames | ❌ | ✅ |
| AI integration | ❌ | ✅ (customizable) |
| Aggregate results | ❌ | ✅ |
| Use case | Quick extraction | Full analysis |

## 🎯 Choose Your Workflow

### Use **Basic** if you:
- Just need frame URLs
- Will process frames elsewhere
- Want fastest response
- Don't need AI analysis

### Use **AI Analysis** if you:
- Want complete video analysis
- Need to process each frame with AI
- Want aggregated results
- Building end-to-end pipeline

## 📚 Full Documentation

See **`SETUP_GUIDE.md`** for:
- Complete setup instructions
- AI service integration
- Customization examples
- Troubleshooting guide
- Performance tips

## 🔗 Service Information

**Frame Extraction Service:**
- URL: https://frame-extraction-service-production.up.railway.app/
- Interval: 3 seconds per frame
- Duration: First 20 seconds
- Output: ~7 frames per video
- TTL: 20 minutes

## 💡 Quick Tips

**Test the service first:**
```bash
curl https://frame-extraction-service-production.up.railway.app/health
```

**Customize frame naming:**
```bash
curl -X POST YOUR_WEBHOOK_URL \
  -F "video=@video.mp4" \
  -F "videoName=custom-name"
# Frames will be: custom-name_1.jpg, custom-name_2.jpg, etc.
```

**Process fewer frames:**
Add a filter in the workflow to skip every other frame (reduces AI costs).

## 🆘 Need Help?

1. **Setup issues**: See `SETUP_GUIDE.md`
2. **API issues**: Check main `README.md`
3. **Service down**: Check https://railway.app dashboard
4. **Frames expired**: Re-run workflow (20 min TTL)

---

**Ready to start!** Import a workflow and test it with a video. 🎬✨
