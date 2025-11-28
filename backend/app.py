
# Add cleanup_files route after app is defined
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import os
import numpy as np
from datetime import datetime, timedelta
import cv2
from models.pdf_report_generator import create_report_pdf
import hashlib
import secrets
import json

app = Flask(__name__)
# Enable CORS for all routes and origins
CORS(app, resources={r"/*": {"origins": "*"}})

# Create directories
os.makedirs('static/heatmaps', exist_ok=True)
os.makedirs('static/reports', exist_ok=True)
os.makedirs('static/uploads', exist_ok=True)

# MongoDB Connection with fallback to in-memory storage
users_db = {}  # In-memory fallback
tokens_db = {}  # In-memory fallback
users_collection = None
tokens_collection = None

try:
    from pymongo import MongoClient
    MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/bone_sense')
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client.get_database()
    users_collection = db.users
    tokens_collection = db.tokens
    # Create unique index on email
    users_collection.create_index("email", unique=True)
    print(f"✅ Connected to MongoDB at {MONGO_URI}")
    print("✅ Using MongoDB for user storage")
except Exception as e:
    print(f"⚠️ MongoDB unavailable: {e}")
    print("⚠️ Using in-memory storage (data will be lost on restart)")
    users_collection = None
    tokens_collection = None

def generate_token(user_email):
    """Generate a simple secure token and store it"""
    token = secrets.token_urlsafe(32)
    token_data = {
        'token': token,
        'user_email': user_email,
        'created_at': datetime.utcnow(),
        'expires_at': datetime.utcnow() + timedelta(days=7)
    }
    
    if tokens_collection is not None:
        try:
            tokens_collection.insert_one(token_data)
        except Exception as e:
            print(f"Token storage error: {e}")
    else:
        tokens_db[token] = token_data
    
    return token

def verify_token(token):
    """Verify token from storage"""
    if tokens_collection is not None:
        try:
            token_doc = tokens_collection.find_one({
                'token': token,
                'expires_at': {'$gt': datetime.utcnow()}
            })
            if token_doc:
                return {'email': token_doc['user_email']}
        except Exception as e:
            print(f"Token verification error: {e}")
    else:
        token_data = tokens_db.get(token)
        if token_data and token_data['expires_at'] > datetime.utcnow():
            return {'email': token_data['user_email']}
    
    return None

# X-ray checker import
try:
    from models.xray_checker import (
        check_xray,
        is_ready as xray_is_ready,
        last_error as xray_last_error,
    )
except Exception as xe:
    check_xray = None
    xray_is_ready = lambda: False
    xray_last_error = lambda: str(xe)
    print(f"⚠️ X-ray checker unavailable: {xe}")

# Multitask handler (optional, used only if available)
try:
    from models import multitask_handler
    multitask_available = True
except Exception as me:
    multitask_handler = None
    multitask_available = False
    print(f"⚠️ Multitask handler unavailable: {me}")

# LLaMA report generator (optional)
try:
    from models import llama_report_handler
    llama_available = True
except Exception as le:
    llama_report_handler = None
    llama_available = False
    print(f"⚠️ LLaMA report handler unavailable: {le}")

# Authentication Blueprint - REMOVED (Merged into app.py)
# try:
#     from auth import auth_bp
#     app.register_blueprint(auth_bp)
#     print("✅ Authentication module loaded")
# except Exception as ae:
#     print(f"⚠️ Authentication module failed to load: {ae}")

@app.route('/health', methods=['GET'])
def health():
    # Report status of X-ray model and multitask (if present)
    xray_loaded = False
    xray_error = None
    multitask_loaded = False
    multitask_error = None
    try:
        xray_loaded = bool(xray_is_ready()) if callable(xray_is_ready) else False
        xray_error = xray_last_error() if callable(xray_last_error) else None
    except Exception as e:
        xray_loaded = False
        xray_error = str(e)
    try:
        multitask_loaded = multitask_handler.is_ready() if multitask_available else False
        multitask_error = multitask_handler.last_error() if multitask_available else None
    except Exception as e:
        multitask_loaded = False
        multitask_error = str(e)
    return jsonify({
        "status": "ok",
        "message": "Backend is running!",
        "xray_gate_loaded": xray_loaded,
        "xray_gate_error": xray_error,
        "multitask_loaded": multitask_loaded,
        "multitask_error": multitask_error,
    })
@app.route('/cleanup_files', methods=['POST'])
def cleanup_files():
    import shutil
    try:
        # Directories to clean
        dirs = [
            os.path.join('static', 'uploads'),
            os.path.join('static', 'heatmaps'),
            os.path.join('static', 'reports'),
        ]
        deleted = {}
        for d in dirs:
            abs_dir = os.path.abspath(d)
            if os.path.exists(abs_dir):
                count = 0
                for fname in os.listdir(abs_dir):
                    fpath = os.path.join(abs_dir, fname)
                    try:
                        if os.path.isfile(fpath):
                            os.remove(fpath)
                            count += 1
                        elif os.path.isdir(fpath):
                            shutil.rmtree(fpath)
                            count += 1
                    except Exception as e:
                        print(f"Failed to delete {fpath}: {e}")
                deleted[abs_dir] = count
            else:
                deleted[abs_dir] = 0
        return jsonify({'status': 'success', 'deleted': deleted})
    except Exception as e:
        return jsonify({'status': 'error', 'error': str(e)}), 500
@app.route('/analyze_json', methods=['POST'])
def analyze_json():
    try:
        if 'image' not in request.files or request.files['image'].filename == '':
            return jsonify({'error': 'No image file provided'}), 400

        file = request.files['image']

        # Save to a temporary path for X-ray gate check
        temp_path = f"static/uploads/json_{datetime.now().strftime('%Y%m%d_%H%M%S%f')}.jpg"
        file.save(temp_path)
        try:
            # Run X-ray gate
            if callable(check_xray):
                try:
                    is_xray = check_xray(temp_path)
                except Exception as gate_err:
                    # If gate fails unexpectedly, treat as failure but return a clear error
                    print(f"X-ray check error: {gate_err}")
                    is_xray = False
                if not is_xray:
                    return jsonify({'error': 'Not an X-ray image!', 'xray_confirmed': False}), 400
            # If no gate available, consider it confirmed
            return jsonify({
                'success': True,
                'xray_confirmed': True,
                'message': 'X-ray image validated successfully'
            })
        finally:
            # Cleanup temp file
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception:
                pass
    except Exception as e:
        return jsonify({'error': f'Unexpected analysis error: {str(e)}'}), 500

@app.route('/predict', methods=['POST'])
def predict():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        # Save uploaded file temporarily
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        temp_filename = f"temp_{timestamp}.jpg"
        temp_path = os.path.join('static/uploads', temp_filename)
        file.save(temp_path)
        try:
            # X-ray gate: ensure the uploaded image is an X-ray first
            xray_confirmed = True
            if callable(check_xray):
                try:
                    is_xray = check_xray(temp_path)
                    if not is_xray:
                        if os.path.exists(temp_path):
                            os.remove(temp_path)
                        return jsonify({'error': 'Not an X-ray image!', 'xray_confirmed': False}), 400
                    xray_confirmed = True
                except Exception as gate_err:
                    print(f"X-ray check error: {gate_err}")
                    # Continue anyway if checker fails

            # If multitask is available, run it BEFORE cleanup
            mt = None
            if multitask_available:
                try:
                    # Simple timeout guard using a thread to avoid blocking forever
                    import threading
                    mt_result = {}
                    def _run_mt():
                        try:
                            mt_result['data'] = multitask_handler.analyze_to_view(temp_path)
                        except Exception as _e:
                            mt_result['error'] = str(_e)
                    t = threading.Thread(target=_run_mt, daemon=True)
                    t.start()
                    t.join(timeout=90)  # 90s limit for multitask
                    if 'data' in mt_result:
                        mt = mt_result['data']
                    else:
                        raise TimeoutError(mt_result.get('error') or 'Multitask timed out')
                except Exception as me:
                    print(f"Multitask inference error: {me}")
                    mt = None

            # Clean up temp file AFTER multitask analysis
            # DO NOT DELETE the uploaded file here, keep it for PDF generation
            # if os.path.exists(temp_path):
            #     os.remove(temp_path)

            # Compose response
            if mt:
                pathology_names = [name for (name, _p) in mt.get('pathologies', [])]
                pathology_scores = [
                    { 'name': name, 'prob': float(prob) }
                    for (name, prob) in mt.get('pathologies', [])
                ]
                resp = {
                    'xray_confirmed': True,
                    'message': 'X-ray image analyzed successfully',
                    'multiclass': mt.get('multiclass_label'),
                    'prediction': mt.get('multiclass_label'),
                    'confidence': float(mt.get('multiclass_confidence', 0.0)),
                    'pathology': pathology_names,
                    'pathology_scores': pathology_scores if pathology_scores else mt.get('pathology_scores'),
                    'tumor_subtype': mt.get('tumor_subtype'),
                    'tumor_subtype_confidence': float(mt.get('tumor_subtype_confidence', 0.0)) if mt.get('tumor_subtype_confidence') else None,
                    'segmentation_overlay': mt.get('segmentation_url'),
                    'gradcam_overlay': mt.get('gradcam_url'),
                    'segmentation_filename': mt.get('segmentation_filename'),
                    'gradcam_filename': mt.get('gradcam_filename'),
                    'model_used': 'multitask_tf_keras',
                    'uploaded_filename': temp_filename,  # Include the filename in response
                }
                # Do not inline LLaMA; frontend will call /report after showing multitask outputs
                if isinstance(mt.get('predictions'), list):
                    resp['predictions'] = mt.get('predictions')
                return jsonify(resp)

            # Fallback X-ray-only response
            return jsonify({
                'xray_confirmed': xray_confirmed,
                'message': 'X-ray image validated successfully',
                'prediction': None,
                'confidence': None,
                'model_used': 'xray_gate_only',
                'uploaded_filename': temp_filename  # Always include filename
            })
        except Exception as e:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            print(f"❌ Prediction error: {e}")
            return jsonify({'error': f'Prediction failed: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': f'Prediction failed: {str(e)}'}), 500

@app.route('/report', methods=['POST'])
def generate_report():
    try:
        data = request.get_json() or {}
        if llama_available and hasattr(llama_report_handler, 'generate_report'):
            try:
                instruction = data.get('instruction')
                input_payload = data.get('input') or {}
                if not input_payload and data.get('multitask'):
                    mt = data.get('multitask')
                    if hasattr(llama_report_handler, 'build_input_from_multitask'):
                        input_payload = llama_report_handler.build_input_from_multitask(mt)
                    else:
                        input_payload = mt
                if 'confidence' in input_payload:
                    try:
                        input_payload['confidence'] = float(input_payload['confidence'])
                    except Exception:
                        pass
                out = llama_report_handler.generate_report(
                    input_payload,
                    max_new_tokens=int(os.environ.get('LLAMA_MAX_TOKENS', '256')),
                    instruction_override=instruction,
                )
                print(f"LLaMA output: {out}")
                # Always return JSON with 'report' property
                if isinstance(out, str):
                    return jsonify({'report': out})
                elif isinstance(out, dict) and 'report' in out:
                    return jsonify({'report': out['report'], **{k: v for k, v in out.items() if k != 'report'}})
                else:
                    return jsonify({'report': str(out)})
            except Exception as re:
                print(f"LLaMA report generation error: {re}")
                return jsonify({'report': '', 'error': str(re)}), 500
        return jsonify({'report': '', 'error': 'Report generator not available'}), 503
    except Exception as e:
        return jsonify({'report': '', 'error': f'Report generation failed: {str(e)}'}), 500

# PDF Report Generation endpoint
@app.route('/generate_pdf', methods=['POST'])
def generate_pdf():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400

        # Extract filenames and results
        image_filename = data.get('image_filename')
        heatmap_filename = data.get('heatmap_filename')
        detection_results = data.get('detection_results')
        llama_report = data.get('llama_report')

        print(f"Received PDF generation request with filenames: image={image_filename}, heatmap={heatmap_filename}")

        # Look for image in uploads and heatmap in heatmaps directory
        image_path = None
        if image_filename:
            # Try both uploads and static/uploads
            possible_paths = [
                os.path.join('static', 'uploads', image_filename),
                os.path.join('static/uploads', image_filename),
                os.path.join('uploads', image_filename)
            ]
            for path in possible_paths:
                if os.path.exists(path):
                    image_path = os.path.abspath(path)
                    break

        heatmap_path = None
        if heatmap_filename:
            possible_paths = [
                os.path.join('static', 'heatmaps', heatmap_filename),
                os.path.join('static/heatmaps', heatmap_filename),
                os.path.join('heatmaps', heatmap_filename)
            ]
            for path in possible_paths:
                if os.path.exists(path):
                    heatmap_path = os.path.abspath(path)
                    break

        # Find segmentation and gradcam image paths
        segmentation_path = None
        gradcam_path = None
        if data.get('segmentation_filename'):
            for path in [
                os.path.join('static', 'heatmaps', data['segmentation_filename']),
                os.path.join('static/heatmaps', data['segmentation_filename']),
                os.path.join('heatmaps', data['segmentation_filename'])
            ]:
                if os.path.exists(path):
                    segmentation_path = os.path.abspath(path)
                    break
        if data.get('gradcam_filename'):
            for path in [
                os.path.join('static', 'heatmaps', data['gradcam_filename']),
                os.path.join('static/heatmaps', data['gradcam_filename']),
                os.path.join('heatmaps', data['gradcam_filename'])
            ]:
                if os.path.exists(path):
                    gradcam_path = os.path.abspath(path)
                    break

        print(f"Resolved paths: image={image_path}, heatmap={heatmap_path}, segmentation={segmentation_path}, gradcam={gradcam_path}")

        # Validate image path
        if not image_path:
            print(f"Image not found: {image_filename}")
            return jsonify({'error': f'Image not found: {image_filename}'}), 404

        # Generate PDF
        pdf_path = create_report_pdf(
            original_image_path=image_path,
            segmentation_path=segmentation_path,
            gradcam_path=gradcam_path,
            detection_results=detection_results,
            llama_report=llama_report
        )

        # Get filename for download
        filename = os.path.basename(pdf_path)
        
        # Return PDF file
        return send_file(
            pdf_path,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )

    except Exception as e:
        print(f"PDF generation error: {e}")
        return jsonify({'error': f'PDF generation failed: {str(e)}'}), 500

# --- Auth Routes (Merged from auth.py) ---

@app.route('/signup', methods=['POST', 'OPTIONS'])
def signup():
    if request.method == 'OPTIONS':
        return jsonify({'status': 'ok'}), 200

    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'No data provided'}), 400
    
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')

    if not name or not email or not password:
        return jsonify({'success': False, 'message': 'Missing required fields'}), 400

    # Check if user already exists (MongoDB or in-memory)
    if users_collection is not None:
        if users_collection.find_one({'email': email}):
            return jsonify({'success': False, 'message': 'User already exists'}), 409
    else:
        if email in users_db:
            return jsonify({'success': False, 'message': 'User already exists'}), 409

    # Hash password
    hashed_password = hashlib.sha256(password.encode('utf-8')).hexdigest()

    user_data = {
        'name': name,
        'email': email,
        'password': hashed_password,
        'created_at': datetime.utcnow(),
        'updated_at': datetime.utcnow()
    }

    # Store user (MongoDB or in-memory)
    if users_collection is not None:
        try:
            users_collection.insert_one(user_data)
        except Exception as e:
            return jsonify({'success': False, 'message': f'Signup failed: {str(e)}'}), 500
    else:
        users_db[email] = user_data

    token = generate_token(email)

    return jsonify({
        'success': True, 
        'message': 'User created successfully', 
        'token': token,
        'user': {'name': name, 'email': email}
    }), 201

@app.route('/login', methods=['POST', 'OPTIONS'])
def login():
    if request.method == 'OPTIONS':
        return jsonify({'status': 'ok'}), 200

    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'No data provided'}), 400

    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({'success': False, 'message': 'Missing email or password'}), 400

    # Get user (MongoDB or in-memory)
    user = None
    if users_collection is not None:
        user = users_collection.find_one({'email': email})
    else:
        user = users_db.get(email)
    
    if not user:
        return jsonify({'success': False, 'message': 'Invalid email or password'}), 401

    # Verify password
    if user['password'] == hashlib.sha256(password.encode('utf-8')).hexdigest():
        token = generate_token(email)
        return jsonify({
            'success': True, 
            'message': 'Login successful', 
            'token': token,
            'user': {'name': user['name'], 'email': user['email']}
        })
    else:
        return jsonify({'success': False, 'message': 'Invalid email or password'}), 401

if __name__ == '__main__':
    print("🚀 Starting Bone Cancer Detection API...")
    print("📍 Server starting instantly on port 5000...")
    print("✅ Server ready! X-ray checker first; multitask used if available.")
    print("🔗 Endpoints:")
    print("   - POST /analyze_json - Validate X-ray image (gate)")
    print("   - GET  /health - Check server and model status")
    print("   - POST /predict - Upload image for analysis")
    print("   - POST /predict - Upload image for analysis")
    print("   - POST /report - Generate report")
    print("\nRegistered Routes:")
    print(app.url_map)
    # Optionally preload multitask in background
    try:
        if multitask_available and hasattr(multitask_handler, 'load_model_if_needed'):
            import threading
            threading.Thread(target=multitask_handler.load_model_if_needed, daemon=True).start()
            print("🧠 Preloading multitask model in background...")
    except Exception as e:
        print(f"⚠️ Multitask preload failed: {e}")
    # Optionally preload LLaMA
    try:
        if llama_available and hasattr(llama_report_handler, 'load_if_needed'):
            import threading
            threading.Thread(target=llama_report_handler.load_if_needed, daemon=True).start()
            print("🦙 Preloading LLaMA LoRA report model in background...")
    except Exception as e:
        print(f"⚠️ LLaMA preload failed: {e}")
    # Disable the auto-reloader to prevent double-loading models on code changes
    app.run(debug=True, port=5000, use_reloader=False)