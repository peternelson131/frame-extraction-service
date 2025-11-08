import os
import subprocess
import tempfile
import uuid
from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename
import shutil
from pathlib import Path
from datetime import datetime, timedelta
import threading
import time

app = Flask(__name__)

# Configuration
MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500MB max file size
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'webm', 'flv'}
STORAGE_DIR = os.environ.get('STORAGE_DIR', '/tmp/frame-storage')
BASE_URL = os.environ.get('BASE_URL', '')  # Set in Railway or leave empty for relative URLs
FILE_EXPIRY_MINUTES = 20  # Files are kept for 20 minutes
FRAME_INTERVAL = 3  # Extract 1 frame every 3 seconds
MAX_VIDEO_DURATION = 20  # Only process first 20 seconds

app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Create storage directory
os.makedirs(STORAGE_DIR, exist_ok=True)

# Store job metadata
jobs_metadata = {}

def allowed_file(filename):
    """Check if the file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def cleanup_old_files():
    """Remove files older than FILE_EXPIRY_MINUTES."""
    while True:
        try:
            current_time = datetime.now()
            for job_id in list(jobs_metadata.keys()):
                job_data = jobs_metadata[job_id]
                created_at = job_data.get('created_at')

                if created_at and (current_time - created_at) > timedelta(minutes=FILE_EXPIRY_MINUTES):
                    # Remove files
                    job_dir = os.path.join(STORAGE_DIR, job_id)
                    if os.path.exists(job_dir):
                        shutil.rmtree(job_dir, ignore_errors=True)

                    # Remove from metadata
                    del jobs_metadata[job_id]
                    print(f"Cleaned up expired job: {job_id} (created at {created_at})")

            # Sleep for 5 minutes before next cleanup check
            time.sleep(300)
        except Exception as e:
            print(f"Error during cleanup: {e}")
            time.sleep(300)

# Start cleanup thread
cleanup_thread = threading.Thread(target=cleanup_old_files, daemon=True)
cleanup_thread.start()

def extract_frames(input_path, output_dir, base_filename):
    """
    Extract frames from video at specified intervals.

    Args:
        input_path: Path to input video
        output_dir: Directory to save frames
        base_filename: Base name for output frames (without extension)

    Returns:
        List of frame filenames
    """
    try:
        # FFmpeg command to extract frames
        # -t 20: Only process first 20 seconds
        # -vf fps=1/3: Extract 1 frame every 3 seconds
        # The output will be: basename_1.jpg, basename_2.jpg, etc.

        output_pattern = os.path.join(output_dir, f"{base_filename}_%d.jpg")

        command = [
            'ffmpeg',
            '-i', input_path,
            '-t', str(MAX_VIDEO_DURATION),  # Only process first 20 seconds
            '-vf', f'fps=1/{FRAME_INTERVAL}',  # 1 frame every 3 seconds
            '-q:v', '2',  # High quality JPEG (1-31, lower is better)
            '-y',  # Overwrite output files
            output_pattern
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=120  # 2 minute timeout
        )

        if result.returncode != 0:
            raise Exception(f"FFmpeg frame extraction failed: {result.stderr}")

        # Find all created frames
        frames = sorted([
            f for f in os.listdir(output_dir)
            if f.startswith(base_filename) and f.endswith('.jpg')
        ])

        if not frames:
            raise Exception("No frames were extracted from the video")

        return frames

    except subprocess.TimeoutExpired:
        raise Exception("Frame extraction timed out")
    except Exception as e:
        raise Exception(f"Frame extraction error: {str(e)}")

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    try:
        # Check if FFmpeg is available
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, timeout=5)
        ffmpeg_available = result.returncode == 0

        # Count active jobs
        active_jobs = len(jobs_metadata)

        return jsonify({
            'status': 'healthy',
            'ffmpeg_available': ffmpeg_available,
            'service': 'frame-extraction',
            'version': '1.0.0',
            'active_jobs': active_jobs,
            'file_expiry_minutes': FILE_EXPIRY_MINUTES,
            'frame_interval_seconds': FRAME_INTERVAL,
            'max_video_duration_seconds': MAX_VIDEO_DURATION
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500

@app.route('/extract-frames', methods=['POST'])
def extract_frames_endpoint():
    """
    Extract frames from video at specified intervals.

    Request:
        - multipart/form-data with 'video' file
        - Optional: 'filename' to customize output frame names (default: uses video filename)

    Response:
        - JSON with frame URLs and metadata
        - Frames are stored for 20 minutes then automatically deleted
    """

    # Check if video file is present
    if 'video' not in request.files:
        return jsonify({'error': 'No video file provided'}), 400

    video_file = request.files['video']

    if video_file.filename == '':
        return jsonify({'error': 'Empty filename'}), 400

    if not allowed_file(video_file.filename):
        return jsonify({
            'error': f'Invalid file type. Allowed: {", ".join(ALLOWED_EXTENSIONS)}'
        }), 400

    # Get custom filename or use original
    custom_filename = request.form.get('filename', None)
    if custom_filename:
        # Remove any file extension and sanitize
        base_filename = Path(secure_filename(custom_filename)).stem
    else:
        base_filename = Path(secure_filename(video_file.filename)).stem

    # Create temporary directory for processing
    temp_dir = tempfile.mkdtemp()
    job_id = str(uuid.uuid4())

    try:
        # Save uploaded file
        filename = secure_filename(video_file.filename)
        input_path = os.path.join(temp_dir, f"input_{filename}")
        video_file.save(input_path)

        # Create persistent storage directory for this job
        job_dir = os.path.join(STORAGE_DIR, job_id)
        os.makedirs(job_dir, exist_ok=True)

        # Extract frames
        frame_filenames = extract_frames(input_path, job_dir, base_filename)

        # Calculate total frames and verify
        expected_frames = (MAX_VIDEO_DURATION // FRAME_INTERVAL) + 1  # ~7 frames for 20 seconds

        # Build frame URLs
        if BASE_URL:
            base = BASE_URL
        else:
            # Use request.host but force HTTPS (Railway is behind a reverse proxy)
            base = f"https://{request.host}"

        frames_data = []
        total_size = 0

        for frame_filename in frame_filenames:
            frame_path = os.path.join(job_dir, frame_filename)
            frame_size = os.path.getsize(frame_path)
            total_size += frame_size

            frames_data.append({
                'filename': frame_filename,
                'url': f"{base}/frames/{job_id}/{frame_filename}",
                'size': frame_size
            })

        # Store job metadata
        jobs_metadata[job_id] = {
            'created_at': datetime.now(),
            'frame_count': len(frame_filenames),
            'total_size': total_size,
            'original_filename': filename,
            'base_filename': base_filename
        }

        return jsonify({
            'success': True,
            'job_id': job_id,
            'frame_count': len(frame_filenames),
            'frames': frames_data,
            'total_size': total_size,
            'expires_in_minutes': FILE_EXPIRY_MINUTES,
            'extraction_settings': {
                'frame_interval_seconds': FRAME_INTERVAL,
                'video_duration_processed': MAX_VIDEO_DURATION,
                'expected_frames': expected_frames
            },
            'message': f'Extracted {len(frame_filenames)} frames. Files will be available for {FILE_EXPIRY_MINUTES} minutes.'
        }), 200

    except Exception as e:
        # Clean up on error
        shutil.rmtree(temp_dir, ignore_errors=True)
        job_dir = os.path.join(STORAGE_DIR, job_id)
        if os.path.exists(job_dir):
            shutil.rmtree(job_dir, ignore_errors=True)
        return jsonify({
            'error': 'Frame extraction failed',
            'details': str(e)
        }), 500
    finally:
        # Clean up temp directory
        shutil.rmtree(temp_dir, ignore_errors=True)

@app.route('/frames/<job_id>/<filename>', methods=['GET', 'HEAD', 'OPTIONS'])
def get_frame(job_id, filename):
    """
    Serve extracted frame image.

    URL Parameters:
        job_id: The job ID returned from /extract-frames
        filename: The frame filename (e.g., videoname_1.jpg)
    """

    # Handle CORS preflight
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, HEAD, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        return response

    # Check if job exists
    if job_id not in jobs_metadata:
        return jsonify({'error': 'Job not found or expired'}), 404

    # Build file path
    job_dir = os.path.join(STORAGE_DIR, job_id)
    file_path = os.path.join(job_dir, secure_filename(filename))

    # Check if file exists
    if not os.path.exists(file_path):
        return jsonify({'error': 'Frame not found'}), 404

    # Verify it's a jpg file
    if not filename.endswith('.jpg'):
        return jsonify({'error': 'Invalid file type'}), 400

    # Return image with CORS headers
    response = send_file(
        file_path,
        mimetype='image/jpeg',
        as_attachment=False,  # Allow inline viewing
        download_name=filename
    )

    # Add CORS headers for external services
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, HEAD, OPTIONS'
    response.headers['Cache-Control'] = 'public, max-age=1200'  # 20 minute cache (matches TTL)

    return response

@app.route('/jobs/<job_id>', methods=['GET'])
def get_job_info(job_id):
    """Get information about a job and its frames."""

    if job_id not in jobs_metadata:
        return jsonify({'error': 'Job not found or expired'}), 404

    job_data = jobs_metadata[job_id]
    job_dir = os.path.join(STORAGE_DIR, job_id)

    # Get current time for expiry calculation
    current_time = datetime.now()
    created_at = job_data['created_at']
    time_remaining = timedelta(minutes=FILE_EXPIRY_MINUTES) - (current_time - created_at)

    # List available frames
    frames = []
    if os.path.exists(job_dir):
        frame_files = sorted([f for f in os.listdir(job_dir) if f.endswith('.jpg')])

        if BASE_URL:
            base = BASE_URL
        else:
            base = f"https://{request.host}"

        for frame_file in frame_files:
            frames.append({
                'filename': frame_file,
                'url': f"{base}/frames/{job_id}/{frame_file}"
            })

    return jsonify({
        'job_id': job_id,
        'created_at': created_at.isoformat(),
        'expires_in_seconds': max(0, int(time_remaining.total_seconds())),
        'frame_count': job_data['frame_count'],
        'total_size': job_data['total_size'],
        'original_filename': job_data['original_filename'],
        'base_filename': job_data['base_filename'],
        'frames': frames
    }), 200

@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file too large error."""
    return jsonify({
        'error': 'File too large',
        'max_size': f"{MAX_CONTENT_LENGTH // (1024*1024)}MB"
    }), 413

@app.errorhandler(500)
def internal_server_error(error):
    """Handle internal server errors."""
    return jsonify({
        'error': 'Internal server error',
        'details': str(error)
    }), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False)
