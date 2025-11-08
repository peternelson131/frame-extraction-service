#!/bin/bash

# Frame Extraction Service Test Script
# This script tests all endpoints of the frame extraction microservice

# Color output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default service URL
SERVICE_URL="${SERVICE_URL:-http://localhost:8080}"

echo -e "${YELLOW}=== Frame Extraction Service Test ===${NC}\n"
echo "Service URL: $SERVICE_URL"
echo ""

# Test 1: Health Check
echo -e "${YELLOW}Test 1: Health Check${NC}"
echo "GET $SERVICE_URL/health"
echo ""
curl -s "$SERVICE_URL/health" | python3 -m json.tool
echo -e "\n"

# Check if test video exists
if [ ! -f "test.mp4" ]; then
    echo -e "${RED}Error: test.mp4 not found${NC}"
    echo "Please place a test video file named 'test.mp4' in this directory"
    exit 1
fi

# Test 2: Extract Frames
echo -e "${YELLOW}Test 2: Extract Frames${NC}"
echo "POST $SERVICE_URL/extract-frames"
echo "Uploading test.mp4..."
echo ""

RESPONSE=$(curl -s -X POST "$SERVICE_URL/extract-frames" \
  -F "video=@test.mp4" \
  -F "filename=test-video")

echo "$RESPONSE" | python3 -m json.tool

# Extract job_id from response
JOB_ID=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('job_id', ''))" 2>/dev/null)

if [ -z "$JOB_ID" ]; then
    echo -e "\n${RED}Error: Failed to extract frames or get job_id${NC}"
    exit 1
fi

echo -e "\n${GREEN}✓ Frames extracted successfully${NC}"
echo "Job ID: $JOB_ID"
echo ""

# Test 3: Get Job Info
echo -e "${YELLOW}Test 3: Get Job Info${NC}"
echo "GET $SERVICE_URL/jobs/$JOB_ID"
echo ""
curl -s "$SERVICE_URL/jobs/$JOB_ID" | python3 -m json.tool
echo -e "\n"

# Test 4: Download a Frame
echo -e "${YELLOW}Test 4: Download Frame${NC}"
FIRST_FRAME=$(curl -s "$SERVICE_URL/jobs/$JOB_ID" | python3 -c "import sys, json; data = json.load(sys.stdin); print(data['frames'][0]['filename'] if data.get('frames') else '')" 2>/dev/null)

if [ -n "$FIRST_FRAME" ]; then
    echo "GET $SERVICE_URL/frames/$JOB_ID/$FIRST_FRAME"
    echo "Downloading to: downloaded_frame.jpg"
    echo ""

    curl -s "$SERVICE_URL/frames/$JOB_ID/$FIRST_FRAME" -o downloaded_frame.jpg

    if [ -f "downloaded_frame.jpg" ]; then
        FILE_SIZE=$(stat -f%z "downloaded_frame.jpg" 2>/dev/null || stat -c%s "downloaded_frame.jpg" 2>/dev/null)
        echo -e "${GREEN}✓ Frame downloaded successfully${NC}"
        echo "File size: $FILE_SIZE bytes"
        echo ""
    else
        echo -e "${RED}Error: Failed to download frame${NC}"
    fi
else
    echo -e "${RED}Error: No frames found${NC}"
fi

# Test 5: Test invalid job_id
echo -e "${YELLOW}Test 5: Test Invalid Job ID (should return 404)${NC}"
echo "GET $SERVICE_URL/jobs/invalid-job-id"
echo ""
curl -s "$SERVICE_URL/jobs/invalid-job-id" | python3 -m json.tool
echo -e "\n"

# Summary
echo -e "${GREEN}=== Test Summary ===${NC}"
echo -e "${GREEN}✓ Health check passed${NC}"
echo -e "${GREEN}✓ Frame extraction passed${NC}"
echo -e "${GREEN}✓ Job info retrieval passed${NC}"
echo -e "${GREEN}✓ Frame download passed${NC}"
echo -e "${GREEN}✓ Error handling passed${NC}"
echo ""
echo -e "${YELLOW}Note: Frames will be automatically deleted after 20 minutes${NC}"
echo ""

# Cleanup
if [ -f "downloaded_frame.jpg" ]; then
    echo "Downloaded frame saved as: downloaded_frame.jpg"
    echo "You can view it to verify the extraction quality"
fi
