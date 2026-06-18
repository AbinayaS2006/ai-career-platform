from flask import Flask, send_from_directory, jsonify
from flask_cors import CORS
import os
from .database import db

from .routes.auth_routes import auth_bp, DEMO_MODE
from .routes.interview_routes import interview_bp
from .routes.ats_routes import ats_bp
from .routes.performance_routes import performance_bp
from .routes.todo_routes import todo_bp
from .routes.ai_chat_routes import chat_bp

# Get absolute paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
DB_PATH = os.path.join(PROJECT_DIR, 'database', 'app.db')
FRONTEND_DIR = os.path.join(PROJECT_DIR, 'frontend')

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DB_PATH}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Enable CORS for all domains
CORS(app, resources={
    r"/api/*": {
        "origins": ["*"],
        "methods": ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization", "Accept"],
        "supports_credentials": True,
        "max_age": 3600
    }
})

# Handle OPTIONS preflight requests
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization,Accept')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,PATCH,OPTIONS')
    return response

# Initialize database
db.init_app(app)

# Register blueprints
app.register_blueprint(auth_bp, url_prefix="/api/auth")
app.register_blueprint(interview_bp, url_prefix="/api/interview")
app.register_blueprint(ats_bp, url_prefix="/api/ats")
app.register_blueprint(performance_bp, url_prefix="/api/performance")
app.register_blueprint(todo_bp, url_prefix="/api/todo")
app.register_blueprint(chat_bp, url_prefix="/api/chat")

# Serve frontend pages
@app.route('/')
def serve_login():
    return send_from_directory(os.path.join(FRONTEND_DIR, 'pages'), 'login.html')

@app.route('/<path:filename>')
def serve_frontend(filename):
    # Check if it's a page
    if filename.endswith('.html'):
        return send_from_directory(os.path.join(FRONTEND_DIR, 'pages'), filename)
    # Check if it's a CSS file
    elif filename.endswith('.css'):
        return send_from_directory(os.path.join(FRONTEND_DIR, 'css'), os.path.basename(filename))
    # Check if it's a JS file
    elif filename.endswith('.js'):
        return send_from_directory(os.path.join(FRONTEND_DIR, 'js'), os.path.basename(filename))
    else:
        return send_from_directory(os.path.join(FRONTEND_DIR, 'pages'), filename + '.html')

# API Health check
@app.route("/api/health")
def health_check():
    return jsonify({"status": "healthy", "message": "Backend is running"}), 200

# Create tables before first request
@app.before_request
def create_tables():
    # This runs before each request, but tables are only created if they don't exist
    pass

# Import for demo data generation
from datetime import datetime, timedelta
import random
from .database import User, Interview, Performance, ATSAnalysis, Todo, ChatHistory

# Initialize database tables
with app.app_context():
    try:
        db.create_all()
        print("Database tables created successfully!")
        
        # Generate demo data if in demo mode
        if DEMO_MODE:
            # Check if demo user exists
            demo_user = User.query.filter_by(username="demo_user").first()
            if not demo_user:
                print("Creating demo user and data...")
                demo_user = User(
                    id=1,
                    username="demo_user",
                    email="demo@example.com",
                    password_hash="demo_hash"  # Not used in demo mode
                )
                db.session.add(demo_user)
                db.session.commit()
                
                # Create sample interview scores
                for i in range(5):
                    interview = Interview(
                        user_id=1,
                        difficulty=random.choice(['easy', 'medium', 'hard']),
                        num_questions=random.randint(3, 5),
                        timer_per_question=120,
                        resume_text="Sample resume for demo",
                        questions=[
                            {"id": 1, "question": "Tell me about yourself", "type": "theory"},
                            {"id": 2, "question": "Explain OOP concepts", "type": "coding"}
                        ],
                        total_score=random.randint(60, 95),
                        completed_at=datetime.utcnow() - timedelta(days=i*2)
                    )
                    db.session.add(interview)
                    
                    performance = Performance(
                        user_id=1,
                        interview_id=i+1,
                        score=interview.total_score,
                        category='interview',
                        notes=f"Demo interview {i+1}"
                    )
                    db.session.add(performance)
                
                # Create sample ATS analysis
                ats = ATSAnalysis(
                    user_id=1,
                    resume_text="Sample resume",
                    ats_score=78,
                    keywords_found=["Python", "Java", "SQL", "React", "Git"],
                    keywords_missing=["Docker", "AWS", "Kubernetes"],
                    structure_feedback="Well structured resume",
                    formatting_feedback="Good formatting",
                    suggestions=["Add more projects", "Include certifications"]
                )
                db.session.add(ats)
                
                # Create sample todos
                todos = [
                    {"title": "Complete Python tutorial", "completed": True},
                    {"title": "Practice SQL queries", "completed": False},
                    {"title": "Update resume", "completed": False},
                    {"title": "Research companies", "completed": True}
                ]
                for todo_data in todos:
                    todo = Todo(
                        user_id=1,
                        title=todo_data["title"],
                        is_completed=todo_data["completed"]
                    )
                    db.session.add(todo)
                
                db.session.commit()
                print("Demo data created successfully!")
                
    except Exception as e:
        print(f"Database initialization error: {e}")

if __name__ == "__main__":
    print(f"Database path: {DB_PATH}")
    print(f"Frontend path: {FRONTEND_DIR}")
    print(f"DEMO MODE: {DEMO_MODE}")
    print("Starting server on http://127.0.0.1:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)