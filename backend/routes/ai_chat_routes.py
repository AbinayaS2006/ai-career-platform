from flask import Blueprint, request, jsonify
from ..services.ollama_service import safe_ai_call, chat_fallback
from ..database import db, ChatHistory
from .auth_routes import token_required

chat_bp = Blueprint('chat', __name__)

@chat_bp.route('/', methods=['POST'])
@token_required
def chat(current_user):
    try:
        data = request.get_json()
        
        if not data or not data.get('message'):
            return jsonify({"status": "error", "message": "Message is required"}), 400
        
        user_message = data['message']
        
        # Enhance prompt for career context
        enhanced_prompt = f"""You are an AI Career Assistant helping with interview preparation, coding help, and career advice. 

User message: {user_message}

Provide helpful, constructive, and professional advice. If this is a coding question, include code examples where appropriate. If this is interview advice, be encouraging but realistic. Be conversational and friendly."""
        
        # Try AI first, fallback to templates
        try:
            ai_response = safe_ai_call(enhanced_prompt)
            if not ai_response or len(ai_response.strip()) < 10:
                raise Exception("Empty AI response")
        except:
            ai_response = chat_fallback(user_message)
        
        # Store chat history
        chat_entry = ChatHistory(
            user_id=current_user.id,
            message=user_message,
            response=ai_response
        )
        db.session.add(chat_entry)
        db.session.commit()
        
        return jsonify({
            "status": "success",
            "reply": ai_response,
            "message_id": chat_entry.id
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

@chat_bp.route('/history', methods=['GET'])
@token_required
def get_chat_history(current_user):
    try:
        # Get limit parameter (default 50)
        limit = request.args.get('limit', 50, type=int)
        
        chats = ChatHistory.query.filter_by(user_id=current_user.id).order_by(ChatHistory.created_at.desc()).limit(limit).all()
        
        history = []
        for chat in reversed(chats):  # Reverse to get chronological order
            history.append({
                "id": chat.id,
                "message": chat.message,
                "response": chat.response,
                "created_at": chat.created_at.isoformat() if chat.created_at else None
            })
        
        return jsonify({
            "status": "success",
            "history": history
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@chat_bp.route('/clear', methods=['DELETE'])
@token_required
def clear_chat_history(current_user):
    try:
        ChatHistory.query.filter_by(user_id=current_user.id).delete()
        db.session.commit()
        
        return jsonify({
            "status": "success",
            "message": "Chat history cleared"
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500