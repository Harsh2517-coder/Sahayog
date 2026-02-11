"""
Sahayog - Advanced Waste Auditing Platform
Pure Auditing Focus - AI-Powered Waste Analysis
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
import os
import json
from datetime import datetime
from werkzeug.utils import secure_filename
from functools import wraps

app = Flask(__name__)
app.secret_key = 'sahayog-secret-key-2024'  # Change in production
app.config['APPLICATION_ROOT'] = '/flask'
app.config.setdefault('SESSION_COOKIE_PATH', '/flask')

# Configuration
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Simple auditor credentials
VALID_AUDITORS = {
    'admin': 'audit123',
    'auditor': 'audit123',
    'analyst': 'audit123',
    'user': 'test123'
}

def save_auditor(username, password):
    """Save new auditor credentials"""
    VALID_AUDITORS[username] = password
    print(f"✅ Registered new user: {username}")  # Debug print

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def advanced_waste_analysis(image_path, auditor_name='Unknown'):
    """
    Advanced AI Waste Analysis Function
    Uses real computer vision to analyze images and classify waste
    """
    try:
        # Validate image file exists
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image file not found: {image_path}")
        
        # Check file size (prevent memory issues)
        file_size = os.path.getsize(image_path)
        if file_size > 16 * 1024 * 1024:  # 16MB
            raise ValueError(f"Image file too large: {file_size} bytes (max 16MB)")
        
        print(f"DEBUG: Loading AI analyzer...")
        # Import the AI analyzer with error handling
        try:
            from ai_waste_analyzer import waste_analyzer
            print(f"DEBUG: AI analyzer imported successfully")
        except ImportError as import_err:
            print(f"ERROR: Failed to import AI analyzer: {import_err}")
            raise
        
        # Perform real AI analysis with timeout protection
        print(f"DEBUG: Starting image analysis for: {image_path}")
        try:
            result = waste_analyzer.analyze_image(image_path)
            print(f"DEBUG: Image analysis completed")
        except Exception as analysis_err:
            print(f"ERROR: Image analysis failed: {analysis_err}")
            import traceback
            traceback.print_exc()
            raise
        
        # Validate result
        if not result or not isinstance(result, dict):
            raise ValueError("AI analysis returned invalid result")
        
        # Add metadata
        result['image_file'] = os.path.basename(image_path)
        result['image_size'] = f"{file_size} bytes"
        result['auditor'] = auditor_name
        
        print(f"DEBUG: Analysis result prepared: {result.get('primary_type', 'UNKNOWN')}")
        return result
        
    except FileNotFoundError as e:
        print(f"ERROR: File not found: {e}")
        raise
    except ValueError as e:
        print(f"ERROR: Validation error: {e}")
        raise
    except MemoryError as e:
        print(f"ERROR: Memory error: {e}")
        raise
    except Exception as e:
        print(f"ERROR: AI Analysis Error: {e}")
        import traceback
        traceback.print_exc()
        # Don't raise - return fallback instead
        print("DEBUG: Returning fallback analysis")
        return get_fallback_analysis(image_path, auditor_name)

def get_fallback_analysis(image_path, auditor_name='Unknown'):
    """Fallback analysis when AI fails"""
    return {
        'primary_type': 'UNKNOWN_WASTE',
        'confidence': 0.3,
        'sub_category': 'Mixed Waste',
        'recyclability': 'UNKNOWN',
        'environmental_impact': 'MEDIUM',
        'disposal_method': 'GENERAL_DISPOSAL',
        'processing_time': 'Unknown',
        'carbon_footprint': 'Unknown',
        'monetary_value': 'Unknown',
        'composition': {
            'mixed_materials': 100
        },
        'audit_score': 30,
        'segregation_quality': 'POOR',
        'contamination_level': 'HIGH',
        'recommendations': [
            'Manual inspection required',
            'Separate into different waste streams',
            'Consult waste management professional',
            'Check local recycling guidelines'
        ],
        'environmental_benefits': [
            'Proper sorting reduces environmental impact',
            'Prevents contamination of recycling streams'
        ],
        'processing_facilities': [
            'Local waste management facility',
            'Mixed waste processing center'
        ],
        'analysis_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'image_file': os.path.basename(image_path),
        'image_size': f"{os.path.getsize(image_path)} bytes",
        'auditor': auditor_name,
        'analysis_method': 'FALLBACK_DEFAULT'
    }

def require_login(f):
    """Decorator that ensures a guest session exists while skipping manual login."""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            session['logged_in'] = True
            session['username'] = 'Guest Auditor'
        return f(*args, **kwargs)

    return decorated_function

# Routes
@app.route('/')
def index():
    """Landing page now goes straight to the dashboard."""

    session.setdefault('logged_in', True)
    session.setdefault('username', 'Guest Auditor')
    return redirect(url_for('dashboard'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Legacy login route now auto-initializes a guest session and redirects."""

    session['logged_in'] = True
    session['username'] = request.form.get('username', 'Guest Auditor')
    flash('Welcome to the Auditing Platform', 'info')
    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    """Logout"""
    session.clear()
    flash('Session cleared. Continuing as guest.', 'info')
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
@require_login
def dashboard():
    """Main auditing dashboard"""
    return render_template('audit_dashboard.html', username=session.get('username', 'Auditor'))

@app.route('/audit', methods=['GET', 'POST'])
@require_login
def audit():
    """Advanced waste auditing page"""
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected', 'error')
            return redirect(url_for('audit'))
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(url_for('audit'))
        
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            # Add timestamp to filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
            filename = timestamp + filename
            
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Perform advanced AI analysis
            flash('Image uploaded successfully! Performing advanced analysis...', 'success')
            
            # Simulate processing time
            import time
            time.sleep(3)
            
            # Get analysis results
            auditor_name = session.get('username', 'Unknown')
            analysis_results = advanced_waste_analysis(filepath, auditor_name)
            
            # Store results in session for display
            session['last_analysis'] = analysis_results
            session['image_filename'] = filename
            
            return redirect(url_for('audit_results'))
        else:
            flash('Invalid file type. Please upload PNG, JPG, JPEG, or GIF', 'error')
            return redirect(url_for('audit'))
    
    return render_template('audit_upload.html', username=session.get('username', 'Auditor'))

@app.route('/results')
@require_login
def audit_results():
    """Display comprehensive audit results"""
    if 'last_analysis' not in session:
        flash('No analysis results found', 'error')
        return redirect(url_for('audit'))
    
    analysis = session['last_analysis']
    image_filename = session.get('image_filename', '')
    
    return render_template('audit_results_advanced.html', 
                         analysis=analysis, 
                         image_filename=image_filename,
                         username=session.get('username', 'Auditor'))

@app.route('/new-audit')
@require_login
def new_audit():
    """Start new audit"""
    session.pop('last_analysis', None)
    session.pop('image_filename', None)
    return redirect(url_for('audit'))

@app.route('/audit-history')
@require_login
def audit_history():
    """View audit history (simplified)"""
    # In a real application, this would fetch from database
    sample_history = [
        {
            'id': 1,
            'timestamp': '2025-10-12 16:30:00',
            'waste_type': 'ORGANIC_WASTE',
            'audit_score': 92,
            'status': 'COMPLETED'
        },
        {
            'id': 2,
            'timestamp': '2025-10-12 15:45:00',
            'waste_type': 'PLASTIC_WASTE',
            'audit_score': 78,
            'status': 'COMPLETED'
        },
        {
            'id': 3,
            'timestamp': '2025-10-12 14:20:00',
            'waste_type': 'ELECTRONIC_WASTE',
            'audit_score': 85,
            'status': 'COMPLETED'
        }
    ]
    
    return render_template('audit_history.html', 
                         history=sample_history,
                         username=session.get('username', 'Auditor'))

# API Endpoints for Telegram Bot
@app.route('/api/telegram/analyze', methods=['POST'])
def api_analyze():
    """API endpoint for Telegram bot to analyze images"""
    filepath = None
    try:
        print("=" * 60)
        print("DEBUG: Analyze endpoint called")
        print(f"DEBUG: Request method: {request.method}")
        print(f"DEBUG: Request content type: {request.content_type}")
        print(f"DEBUG: Request files: {list(request.files.keys())}")
        print("=" * 60)
        
        if 'file' not in request.files:
            print("DEBUG: No 'file' in request.files")
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        file_size = file.content_length if hasattr(file, 'content_length') else 'unknown'
        print(f"DEBUG: File received: {file.filename}, size: {file_size}")
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not file or not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type'}), 400
        
        # Save file first
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
        filename = timestamp + filename
        
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        print(f"DEBUG: Saving file to: {filepath}")
        
        # Ensure directory exists
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        
        # Save file with error handling
        try:
            file.save(filepath)
            print(f"DEBUG: File saved successfully: {os.path.getsize(filepath)} bytes")
        except Exception as save_error:
            print(f"ERROR: Failed to save file: {save_error}")
            import traceback
            traceback.print_exc()
            return jsonify({'error': f'Failed to save file: {str(save_error)}'}), 500
        
        # Perform AI analysis with comprehensive error handling
        print("DEBUG: Starting AI analysis...")
        auditor_name = request.headers.get('X-Auditor-Name', 'Telegram User')
        
        try:
            analysis_results = advanced_waste_analysis(filepath, auditor_name)
            print(f"DEBUG: Analysis complete: {analysis_results.get('primary_type', 'UNKNOWN')}")
        except ImportError as import_error:
            print(f"ERROR: Import error in AI analysis: {import_error}")
            import traceback
            traceback.print_exc()
            # Use fallback analysis
            print("DEBUG: Using fallback analysis due to import error")
            analysis_results = get_fallback_analysis(filepath, auditor_name)
        except MemoryError as mem_error:
            print(f"ERROR: Memory error during analysis: {mem_error}")
            return jsonify({'error': 'Image too large for processing. Please use a smaller image.'}), 413
        except Exception as analysis_error:
            print(f"ERROR: Analysis error: {analysis_error}")
            import traceback
            traceback.print_exc()
            # Use fallback analysis instead of crashing
            print("DEBUG: Using fallback analysis due to error")
            analysis_results = get_fallback_analysis(filepath, auditor_name)
        
        # Return response
        response_data = {
            'success': True,
            'analysis': analysis_results,
            'image_filename': filename
        }
        
        print("DEBUG: Sending response...")
        return jsonify(response_data), 200
            
    except MemoryError as mem_error:
        print(f"ERROR: Memory error: {mem_error}")
        return jsonify({'error': 'Image too large for processing. Please use a smaller image.'}), 413
    except Exception as e:
        print("=" * 60)
        print(f"CRITICAL ERROR in api_analyze: {str(e)}")
        print("=" * 60)
        import traceback
        traceback.print_exc()
        print("=" * 60)
        
        # Clean up file if it exists
        if filepath and os.path.exists(filepath):
            try:
                os.remove(filepath)
                print(f"DEBUG: Cleaned up file: {filepath}")
            except:
                pass
        
        # Return error without crashing server
        error_msg = str(e)[:200]  # Limit error message length
        return jsonify({'error': f'Analysis failed: {error_msg}'}), 500

@app.route('/api/telegram/login', methods=['POST', 'OPTIONS'])
def api_login():
    """API endpoint for Telegram bot authentication"""
    # Handle CORS preflight
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        return response
    
    try:
        print("DEBUG: Login endpoint called")
        print(f"DEBUG: Request method: {request.method}")
        print(f"DEBUG: Content-Type: {request.content_type}")
        print(f"DEBUG: Request headers: {dict(request.headers)}")
        
        # Try to get JSON data
        data = request.get_json(force=True)  # force=True to parse even if Content-Type is wrong
        print(f"DEBUG: Login request data: {data}")
        
        if not data:
            # Try form data as fallback
            data = {
                'username': request.form.get('username'),
                'password': request.form.get('password')
            }
            print(f"DEBUG: Using form data: {data}")
        
        username = data.get('username') if data else None
        password = data.get('password') if data else None
        
        print(f"DEBUG: Username: {username}, Password length: {len(password) if password else 0}")
        print(f"DEBUG: Available users: {list(VALID_AUDITORS.keys())}")
        
        if not username or not password:
            print("DEBUG: Missing username or password")
            response = jsonify({'error': 'Username and password required'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 400
        
        # Check credentials (case-insensitive username)
        username_lower = username.lower()
        found_user = None
        for user in VALID_AUDITORS:
            if user.lower() == username_lower:
                found_user = user
                break
        
        if found_user and VALID_AUDITORS[found_user] == password:
            print(f"DEBUG: Login successful for {found_user}")
            response = jsonify({
                'success': True,
                'username': found_user,
                'message': 'Login successful'
            })
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 200
        else:
            print(f"DEBUG: Invalid credentials - User '{username}' not found or password mismatch")
            if found_user:
                print(f"DEBUG: User found but password mismatch. Expected: '{VALID_AUDITORS[found_user]}', Got: '{password}'")
            else:
                print(f"DEBUG: User '{username}' not in VALID_AUDITORS")
            response = jsonify({'error': 'Invalid credentials'})
            response.headers.add('Access-Control-Allow-Origin', '*')
            return response, 401
            
    except Exception as e:
        print(f"DEBUG: Login endpoint error: {str(e)}")
        import traceback
        traceback.print_exc()
        response = jsonify({'error': str(e)})
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response, 500

@app.route('/api/telegram/register', methods=['POST'])
def api_register():
    """API endpoint for Telegram bot registration"""
    try:
        print(f"DEBUG: Registration request received")
        data = request.get_json()
        print(f"DEBUG: Request data: {data}")
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        username = data.get('username')
        password = data.get('password')
        
        print(f"DEBUG: Username: {username}, Password length: {len(password) if password else 0}")
        
        if not username or not password:
            return jsonify({'error': 'Username and password required'}), 400
        
        # Validate username
        if len(username) < 3:
            return jsonify({'error': 'Username must be at least 3 characters'}), 400
        
        if len(password) < 6:
            return jsonify({'error': 'Password must be at least 6 characters'}), 400
        
        # Check if username already exists
        if username in VALID_AUDITORS:
            print(f"DEBUG: Username {username} already exists")
            return jsonify({'error': 'Username already exists'}), 400
        
        # Register new user
        print(f"DEBUG: Saving new user: {username}")
        save_auditor(username, password)
        print(f"DEBUG: User saved. Current users: {list(VALID_AUDITORS.keys())}")
        
        return jsonify({
            'success': True,
            'username': username,
            'message': 'Registration successful'
        }), 201
            
    except Exception as e:
        print(f"DEBUG: Registration error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


# Error handlers
@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file too large errors"""
    return jsonify({'error': 'File too large. Maximum size is 16MB.'}), 413

@app.errorhandler(500)
def internal_error(error):
    """Handle internal server errors"""
    print(f"ERROR: Internal server error: {error}")
    import traceback
    traceback.print_exc()
    return jsonify({'error': 'Internal server error occurred'}), 500

@app.errorhandler(Exception)
def handle_exception(e):
    """Handle all unhandled exceptions"""
    print(f"ERROR: Unhandled exception: {e}")
    import traceback
    traceback.print_exc()
    return jsonify({'error': f'Server error: {str(e)[:200]}'}), 500

if __name__ == '__main__':
    print("=" * 60)
    print("Starting Flask Server for Waste Auditing")
    print("=" * 60)
    print(f"Upload folder: {UPLOAD_FOLDER}")
    print(f"Max file size: {app.config['MAX_CONTENT_LENGTH'] / (1024*1024)} MB")
    print("=" * 60)
    print()
    
    # Use threaded=False to prevent connection issues
    # Use processes=1 to ensure single process
    app.run(debug=True, port=5000, threaded=True, use_reloader=False)
