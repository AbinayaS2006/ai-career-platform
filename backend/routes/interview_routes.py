from flask import Blueprint, request, jsonify
from ..services.resume_parser import extract_text
from ..services.ollama_service import safe_ai_call, generate_interview_questions_fallback, evaluate_interview_fallback
from ..database import db, Interview, Performance
from .auth_routes import token_required
from datetime import datetime
import json
import re

interview_bp = Blueprint('interview', __name__)

def parse_questions(ai_response, num_questions):
    """Parse questions from AI response into structured format"""
    lines = ai_response.strip().split('\n')
    questions = []
    current_q = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Match question patterns like "1.", "Q1.", "Question 1:", etc.
        match = re.match(r'^(?:\d+[.\)]\s*|Q\d+[.:\s]|Question\s*\d*[.:\s])?(.+)', line, re.IGNORECASE)
        if match:
            q_text = match.group(1).strip()
            if q_text and len(q_text) > 10:
                # Determine question type based on keywords
                q_lower = q_text.lower()
                if any(kw in q_lower for kw in ['code', 'write', 'implement', 'function', 'program', 'algorithm']):
                    q_type = 'coding'
                else:
                    q_type = 'theory'
                questions.append({
                    'id': len(questions) + 1,
                    'question': q_text,
                    'type': q_type
                })
        
        if len(questions) >= num_questions:
            break
    
    return questions

def parse_evaluation(ai_response):
    """Parse AI evaluation response into structured format"""
    evaluation = {
        'score': 0,
        'strengths': [],
        'weaknesses': [],
        'suggestions': [],
        'detailed_feedback': ai_response
    }
    
    # Try to extract score
    score_match = re.search(r'(?:score|total|rating)[:\s]*(\d+)', ai_response, re.IGNORECASE)
    if score_match:
        evaluation['score'] = min(int(score_match.group(1)), 100)
    
    # Try to extract strengths
    strengths_section = re.search(r'(?:strengths?|positive|good)[:\s]*([^\n]+(?:\n[^\n]+)*)', ai_response, re.IGNORECASE)
    if strengths_section:
        strengths_text = strengths_section.group(1)
        evaluation['strengths'] = [s.strip('- \n') for s in strengths_text.split('\n') if s.strip() and len(s.strip()) > 5]
    
    # Try to extract weaknesses
    weaknesses_section = re.search(r'(?:weaknesses?|areas?\s*(?:for)?\s*improvement|negative)[:\s]*([^\n]+(?:\n[^\n]+)*)', ai_response, re.IGNORECASE)
    if weaknesses_section:
        weaknesses_text = weaknesses_section.group(1)
        evaluation['weaknesses'] = [w.strip('- \n') for w in weaknesses_text.split('\n') if w.strip() and len(w.strip()) > 5]
    
    # Try to extract suggestions
    suggestions_section = re.search(r'(?:suggestions?|recommendations?|tips?)[:\s]*([^\n]+(?:\n[^\n]+)*)', ai_response, re.IGNORECASE)
    if suggestions_section:
        suggestions_text = suggestions_section.group(1)
        evaluation['suggestions'] = [s.strip('- \n') for s in suggestions_text.split('\n') if s.strip() and len(s.strip()) > 5]
    
    return evaluation

@interview_bp.route('/start', methods=['POST'])
@token_required
def start_interview(current_user):
    try:
        # Check if resume file is provided
        if 'resume' not in request.files:
            return jsonify({"status": "error", "message": "Resume file is required"}), 400
        
        file = request.files['resume']
        if file.filename == '':
            return jsonify({"status": "error", "message": "No file selected"}), 400
        
        # Get form data
        level = request.form.get('level', 'medium')
        num_q = int(request.form.get('num_q', 3))
        timer = int(request.form.get('timer', 60))
        
        # Extract text from resume
        try:
            text = extract_text(file)
            if not text or len(text.strip()) < 50:
                return jsonify({"status": "error", "message": "Could not extract sufficient text from resume. Please upload a valid PDF."}), 400
        except Exception as e:
            return jsonify({"status": "error", "message": f"Error parsing resume: {str(e)}"}), 400
        
        # Generate questions using AI
        prompt = f"""You are an expert technical interviewer. Based on the following resume, generate {num_q} {level} difficulty interview questions.

Resume content:
{text[:3000]}

Requirements:
1. Mix of coding and theory questions based on skills mentioned
2. Questions should be relevant to the candidate's experience
3. Format each question as: "1. [Question text]"
4. For coding questions, specify the language if apparent
5. Make questions challenging but fair for {level} level

Generate exactly {num_q} questions:"""
        
        # Try AI first, fallback to local question generation
        try:
            response = safe_ai_call(prompt)
            questions = parse_questions(response, num_q)
        except:
            questions = []
        
        if not questions:
            # Use fallback question generation
            questions = generate_interview_questions_fallback(text, level, num_q)
        
        # Create interview session in database
        interview = Interview(
            user_id=current_user.id,
            difficulty=level,
            num_questions=num_q,
            timer_per_question=timer,
            resume_text=text[:5000],  # Store truncated version
            questions=questions,
            answers=None,
            evaluation=None,
            total_score=None
        )
        
        db.session.add(interview)
        db.session.commit()
        
        return jsonify({
            "status": "success",
            "interview_id": interview.id,
            "questions": questions,
            "timer_per_question": timer,
            "difficulty": level
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

@interview_bp.route('/submit', methods=['POST'])
@token_required
def submit_answers(current_user):
    try:
        data = request.get_json()
        
        if not data or 'interview_id' not in data or 'answers' not in data:
            return jsonify({"status": "error", "message": "Interview ID and answers are required"}), 400
        
        interview_id = data['interview_id']
        answers = data['answers']
        
        # Get interview from database
        interview = Interview.query.filter_by(id=interview_id, user_id=current_user.id).first()
        if not interview:
            return jsonify({"status": "error", "message": "Interview not found"}), 404
        
        if not interview.questions:
            return jsonify({"status": "error", "message": "No questions found for this interview"}), 400
        
        # Store answers
        interview.answers = answers
        
        # Prepare evaluation prompt
        qa_pairs = []
        for q in interview.questions:
            q_id = str(q['id'])
            answer = answers.get(q_id, "No answer provided")
            qa_pairs.append(f"Question {q['id']} ({q['type']}): {q['question']}\nAnswer: {answer}\n")
        
        evaluation_prompt = f"""You are an expert technical interviewer. Evaluate the following interview answers and provide detailed feedback.

Interview Difficulty: {interview.difficulty}

Questions and Answers:
{chr(10).join(qa_pairs)}

Provide your evaluation in this format:

Score: [0-100]

Strengths:
- [List strengths]

Weaknesses:
- [List areas for improvement]

Suggestions:
- [List specific suggestions for improvement]

Be constructive and specific in your feedback."""
        
        # Try AI first, fallback to local evaluation
        try:
            evaluation_response = safe_ai_call(evaluation_prompt)
            evaluation = parse_evaluation(evaluation_response)
        except:
            # Use fallback evaluation
            evaluation = evaluate_interview_fallback(answers)
            evaluation['detailed_feedback'] = "AI unavailable - using fallback evaluation"
        
        # Update interview record
        interview.evaluation = evaluation
        interview.total_score = evaluation['score']
        interview.completed_at = datetime.utcnow()
        
        # Add to performance tracking
        performance = Performance(
            user_id=current_user.id,
            interview_id=interview.id,
            score=evaluation['score'],
            category='interview',
            notes=f"Interview {interview.id} - {interview.difficulty} difficulty"
        )
        db.session.add(performance)
        db.session.commit()
        
        return jsonify({
            "status": "success",
            "evaluation": evaluation,
            "total_score": evaluation['score'],
            "interview_id": interview.id
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

@interview_bp.route('/history', methods=['GET'])
@token_required
def get_interview_history(current_user):
    try:
        interviews = Interview.query.filter_by(user_id=current_user.id).order_by(Interview.created_at.desc()).all()
        
        history = []
        for interview in interviews:
            history.append({
                "id": interview.id,
                "difficulty": interview.difficulty,
                "num_questions": interview.num_questions,
                "timer_per_question": interview.timer_per_question,
                "total_score": interview.total_score,
                "created_at": interview.created_at.isoformat() if interview.created_at else None,
                "completed_at": interview.completed_at.isoformat() if interview.completed_at else None,
                "is_completed": interview.completed_at is not None
            })
        
        return jsonify({
            "status": "success",
            "history": history
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@interview_bp.route('/<int:interview_id>', methods=['GET'])
@token_required
def get_interview_details(current_user, interview_id):
    try:
        interview = Interview.query.filter_by(id=interview_id, user_id=current_user.id).first()
        
        if not interview:
            return jsonify({"status": "error", "message": "Interview not found"}), 404
        
        return jsonify({
            "status": "success",
            "interview": {
                "id": interview.id,
                "difficulty": interview.difficulty,
                "num_questions": interview.num_questions,
                "timer_per_question": interview.timer_per_question,
                "questions": interview.questions,
                "answers": interview.answers,
                "evaluation": interview.evaluation,
                "total_score": interview.total_score,
                "created_at": interview.created_at.isoformat() if interview.created_at else None,
                "completed_at": interview.completed_at.isoformat() if interview.completed_at else None
            }
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500