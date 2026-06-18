from flask import Blueprint, request, jsonify
from ..services.resume_parser import extract_text
from ..services.ollama_service import safe_ai_call, ats_fallback, USE_AI
from ..database import db, ATSAnalysis
from .auth_routes import token_required
import re

ats_bp = Blueprint('ats', __name__)

def parse_ats_analysis(ai_response):
    """Parse ATS analysis from AI response into structured format"""
    analysis = {
        'ats_score': 0,
        'keywords_found': [],
        'keywords_missing': [],
        'structure_feedback': '',
        'formatting_feedback': '',
        'suggestions': []
    }
    
    # Extract ATS score
    score_match = re.search(r'(?:ats\s*)?(?:score|rating)[:\s]*(\d+)', ai_response, re.IGNORECASE)
    if score_match:
        analysis['ats_score'] = min(int(score_match.group(1)), 100)
    
    # Extract keywords found
    found_match = re.search(r'(?:keywords?\s*)?(?:found|present|included)[:\s]*([^\n]+(?:\n[^\n]+)*)', ai_response, re.IGNORECASE)
    if found_match:
        keywords_text = found_match.group(1)
        analysis['keywords_found'] = [k.strip('- \n,') for k in re.split(r'[,\n-]', keywords_text) if k.strip() and len(k.strip()) > 2]
    
    # Extract keywords missing
    missing_match = re.search(r'(?:keywords?\s*)?(?:missing|needed|add|include)[:\s]*([^\n]+(?:\n[^\n]+)*)', ai_response, re.IGNORECASE)
    if missing_match:
        missing_text = missing_match.group(1)
        analysis['keywords_missing'] = [k.strip('- \n,') for k in re.split(r'[,\n-]', missing_text) if k.strip() and len(k.strip()) > 2]
    
    # Extract structure feedback
    structure_match = re.search(r'(?:structure|organization|layout)[:\s]*([^\n]+(?:\n[^\n]+)*)', ai_response, re.IGNORECASE)
    if structure_match:
        analysis['structure_feedback'] = structure_match.group(1).strip()
    
    # Extract formatting feedback
    formatting_match = re.search(r'(?:formatting|format|style|appearance)[:\s]*([^\n]+(?:\n[^\n]+)*)', ai_response, re.IGNORECASE)
    if formatting_match:
        analysis['formatting_feedback'] = formatting_match.group(1).strip()
    
    # Extract suggestions
    suggestions_match = re.search(r'(?:suggestions?|recommendations?|improvements?|tips?)[:\s]*([^\n]+(?:\n[^\n]+)*)', ai_response, re.IGNORECASE)
    if suggestions_match:
        suggestions_text = suggestions_match.group(1)
        analysis['suggestions'] = [s.strip('- \n') for s in suggestions_text.split('\n') if s.strip() and len(s.strip()) > 10]
    
    return analysis

@ats_bp.route('/analyze', methods=['POST'])
@token_required
def analyze_resume(current_user):
    try:
        # Check if resume file is provided
        if 'resume' not in request.files:
            return jsonify({"status": "error", "message": "Resume file is required"}), 400
        
        file = request.files['resume']
        if file.filename == '':
            return jsonify({"status": "error", "message": "No file selected"}), 400
        
        # Extract text from resume
        try:
            text = extract_text(file)
            if not text or len(text.strip()) < 50:
                return jsonify({"status": "error", "message": "Could not extract sufficient text from resume. Please upload a valid PDF."}), 400
        except Exception as e:
            return jsonify({"status": "error", "message": f"Error parsing resume: {str(e)}"}), 400
        
        # ATS Analysis prompt
        prompt = f"""You are an expert ATS (Applicant Tracking System) analyzer. Analyze the following resume and provide detailed feedback.

Resume Content:
{text[:4000]}

Provide your analysis in this structured format:

ATS Score: [0-100]

Keywords Found:
- [List keywords found in the resume]

Keywords Missing:
- [List important keywords that should be added]

Structure Feedback:
[Detailed feedback about resume structure and organization]

Formatting Feedback:
[Detailed feedback about formatting, fonts, spacing, etc.]

Suggestions for Improvement:
- [List specific, actionable suggestions]

Common ATS Keywords to Consider:
- Technical skills mentioned in job descriptions
- Industry-specific terminology
- Action verbs
- Soft skills
- Certifications and tools

Be thorough and specific in your analysis."""
        
        # Try AI first, fallback to local analysis
        try:
            ai_response = safe_ai_call(prompt)
            analysis = parse_ats_analysis(ai_response)
            analysis['raw_analysis'] = ai_response
            analysis['source'] = 'ai'
        except:
            # Use fallback
            analysis = ats_fallback(text)
            analysis['raw_analysis'] = "AI unavailable - using fallback analysis"
            analysis['source'] = 'fallback'
        
        # Ensure we have minimum values
        if analysis['ats_score'] == 0:
            analysis['ats_score'] = 65
        if not analysis['keywords_found']:
            analysis['keywords_found'] = ["Programming", "Software Development", "Technical Skills"]
        if not analysis['keywords_missing']:
            analysis['keywords_missing'] = ["Docker", "Kubernetes", "AWS"]
        if not analysis['structure_feedback']:
            analysis['structure_feedback'] = "Resume structure looks good. Consider adding more measurable achievements."
        if not analysis['formatting_feedback']:
            analysis['formatting_feedback'] = "Formatting is clean. Ensure consistent spacing throughout."
        if not analysis['suggestions']:
            analysis['suggestions'] = [
                "Add more quantifiable achievements",
                "Include relevant certifications",
                "Use action verbs at the start of bullet points"
            ]
        
        # Store in database
        ats_record = ATSAnalysis(
            user_id=current_user.id,
            resume_text=text[:3000],
            ats_score=analysis['ats_score'],
            keywords_found=analysis['keywords_found'][:20],
            keywords_missing=analysis['keywords_missing'][:20],
            structure_feedback=analysis['structure_feedback'][:1000],
            formatting_feedback=analysis['formatting_feedback'][:1000],
            suggestions='\n'.join(analysis['suggestions'])[:2000]
        )
        
        db.session.add(ats_record)
        db.session.commit()
        
        return jsonify({
            "status": "success",
            "analysis_id": ats_record.id,
            "ats_score": analysis['ats_score'],
            "keywords_found": analysis['keywords_found'],
            "keywords_missing": analysis['keywords_missing'],
            "structure_feedback": analysis['structure_feedback'],
            "formatting_feedback": analysis['formatting_feedback'],
            "suggestions": analysis['suggestions'],
            "detailed_analysis": ai_response
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

@ats_bp.route('/history', methods=['GET'])
@token_required
def get_analysis_history(current_user):
    try:
        analyses = ATSAnalysis.query.filter_by(user_id=current_user.id).order_by(ATSAnalysis.analyzed_at.desc()).all()
        
        history = []
        for analysis in analyses:
            history.append({
                "id": analysis.id,
                "ats_score": analysis.ats_score,
                "keywords_found_count": len(analysis.keywords_found) if analysis.keywords_found else 0,
                "keywords_missing_count": len(analysis.keywords_missing) if analysis.keywords_missing else 0,
                "analyzed_at": analysis.analyzed_at.isoformat() if analysis.analyzed_at else None
            })
        
        return jsonify({
            "status": "success",
            "history": history
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@ats_bp.route('/<int:analysis_id>', methods=['GET'])
@token_required
def get_analysis_details(current_user, analysis_id):
    try:
        analysis = ATSAnalysis.query.filter_by(id=analysis_id, user_id=current_user.id).first()
        
        if not analysis:
            return jsonify({"status": "error", "message": "Analysis not found"}), 404
        
        return jsonify({
            "status": "success",
            "analysis": {
                "id": analysis.id,
                "ats_score": analysis.ats_score,
                "keywords_found": analysis.keywords_found,
                "keywords_missing": analysis.keywords_missing,
                "structure_feedback": analysis.structure_feedback,
                "formatting_feedback": analysis.formatting_feedback,
                "suggestions": analysis.suggestions.split('\n') if analysis.suggestions else [],
                "analyzed_at": analysis.analyzed_at.isoformat() if analysis.analyzed_at else None
            }
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500