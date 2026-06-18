from flask import Blueprint, jsonify, request
from ..database import db, Performance, Interview
from .auth_routes import token_required
from sqlalchemy import func
from datetime import datetime, timedelta

performance_bp = Blueprint('performance', __name__)

@performance_bp.route('/', methods=['GET'])
@token_required
def get_performance_data(current_user):
    try:
        # Get all performance records for user
        performances = Performance.query.filter_by(user_id=current_user.id).order_by(Performance.recorded_at.asc()).all()
        
        # Format data for chart
        labels = []
        scores = []
        
        for p in performances:
            labels.append(p.recorded_at.strftime('%Y-%m-%d') if p.recorded_at else '')
            scores.append(p.score)
        
        # If no data, return sample data for demo
        if not scores:
            labels = ['Start']
            scores = [0]
        
        # Calculate statistics
        total_interviews = Interview.query.filter_by(user_id=current_user.id).count()
        completed_interviews = Interview.query.filter(Interview.user_id == current_user.id, Interview.completed_at != None).count()
        
        avg_score = sum(scores) / len(scores) if scores else 0
        max_score = max(scores) if scores else 0
        min_score = min(scores) if scores else 0
        
        # Get trend (compare recent vs older scores)
        trend = 0
        if len(scores) >= 2:
            recent_avg = sum(scores[-3:]) / min(len(scores[-3:]), 3)
            older_avg = sum(scores[:-3]) / max(len(scores[:-3]), 1) if len(scores) > 3 else scores[0]
            trend = recent_avg - older_avg
        
        return jsonify({
            "status": "success",
            "chart_data": {
                "labels": labels,
                "scores": scores
            },
            "statistics": {
                "total_interviews": total_interviews,
                "completed_interviews": completed_interviews,
                "average_score": round(avg_score, 2),
                "highest_score": max_score,
                "lowest_score": min_score,
                "improvement_trend": round(trend, 2)
            }
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@performance_bp.route('/history', methods=['GET'])
@token_required
def get_performance_history(current_user):
    try:
        performances = Performance.query.filter_by(user_id=current_user.id).order_by(Performance.recorded_at.desc()).all()
        
        history = []
        for p in performances:
            history.append({
                "id": p.id,
                "score": p.score,
                "category": p.category,
                "notes": p.notes,
                "recorded_at": p.recorded_at.isoformat() if p.recorded_at else None
            })
        
        return jsonify({
            "status": "success",
            "history": history
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@performance_bp.route('/stats', methods=['GET'])
@token_required
def get_detailed_stats(current_user):
    try:
        # Get interviews grouped by difficulty
        easy_count = Interview.query.filter_by(user_id=current_user.id, difficulty='easy').count()
        medium_count = Interview.query.filter_by(user_id=current_user.id, difficulty='medium').count()
        hard_count = Interview.query.filter_by(user_id=current_user.id, difficulty='hard').count()
        
        # Get average scores by difficulty
        easy_avg = db.session.query(func.avg(Interview.total_score)).filter_by(user_id=current_user.id, difficulty='easy').scalar()
        medium_avg = db.session.query(func.avg(Interview.total_score)).filter_by(user_id=current_user.id, difficulty='medium').scalar()
        hard_avg = db.session.query(func.avg(Interview.total_score)).filter_by(user_id=current_user.id, difficulty='hard').scalar()
        
        # Get best scores by difficulty
        easy_best = db.session.query(func.max(Interview.total_score)).filter_by(user_id=current_user.id, difficulty='easy').scalar()
        medium_best = db.session.query(func.max(Interview.total_score)).filter_by(user_id=current_user.id, difficulty='medium').scalar()
        hard_best = db.session.query(func.max(Interview.total_score)).filter_by(user_id=current_user.id, difficulty='hard').scalar()
        
        # Get recent activity (today, last 7 days, last 30 days)
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        today_interviews = Interview.query.filter(
            Interview.user_id == current_user.id,
            Interview.created_at >= today
        ).count()
        
        last_7_days = Interview.query.filter(
            Interview.user_id == current_user.id,
            Interview.created_at >= seven_days_ago
        ).count()
        
        last_30_days = Interview.query.filter(
            Interview.user_id == current_user.id,
            Interview.created_at >= thirty_days_ago
        ).count()
        
        return jsonify({
            "status": "success",
            "difficulty_stats": {
                "easy": {
                    "count": easy_count, 
                    "avg_score": round(easy_avg, 2) if easy_avg else 0,
                    "best_score": round(easy_best, 2) if easy_best else 0
                },
                "medium": {
                    "count": medium_count, 
                    "avg_score": round(medium_avg, 2) if medium_avg else 0,
                    "best_score": round(medium_best, 2) if medium_best else 0
                },
                "hard": {
                    "count": hard_count, 
                    "avg_score": round(hard_avg, 2) if hard_avg else 0,
                    "best_score": round(hard_best, 2) if hard_best else 0
                }
            },
            "recent_activity": {
                "today": today_interviews,
                "last_7_days": last_7_days,
                "last_30_days": last_30_days
            }
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500