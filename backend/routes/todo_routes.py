from flask import Blueprint, request, jsonify
from ..database import db, Todo
from .auth_routes import token_required
from datetime import datetime

todo_bp = Blueprint('todo', __name__)

@todo_bp.route('/', methods=['GET'])
@token_required
def get_todos(current_user):
    try:
        # Get filter parameter
        filter_type = request.args.get('filter', 'all')
        
        query = Todo.query.filter_by(user_id=current_user.id)
        
        if filter_type == 'completed':
            query = query.filter_by(is_completed=True)
        elif filter_type == 'pending':
            query = query.filter_by(is_completed=False)
        
        todos = query.order_by(Todo.created_at.desc()).all()
        
        todo_list = []
        for todo in todos:
            todo_list.append({
                "id": todo.id,
                "title": todo.title,
                "description": todo.description,
                "is_completed": todo.is_completed,
                "reminder_date": todo.reminder_date.isoformat() if todo.reminder_date else None,
                "created_at": todo.created_at.isoformat() if todo.created_at else None,
                "updated_at": todo.updated_at.isoformat() if todo.updated_at else None
            })
        
        return jsonify({
            "status": "success",
            "todos": todo_list,
            "count": len(todo_list)
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@todo_bp.route('/', methods=['POST'])
@token_required
def create_todo(current_user):
    try:
        data = request.get_json()
        
        if not data or not data.get('title'):
            return jsonify({"status": "error", "message": "Title is required"}), 400
        
        # Parse reminder date if provided
        reminder_date = None
        if data.get('reminder_date'):
            try:
                reminder_date = datetime.fromisoformat(data['reminder_date'].replace('Z', '+00:00'))
            except:
                pass
        
        todo = Todo(
            user_id=current_user.id,
            title=data['title'],
            description=data.get('description', ''),
            is_completed=data.get('is_completed', False),
            reminder_date=reminder_date
        )
        
        db.session.add(todo)
        db.session.commit()
        
        return jsonify({
            "status": "success",
            "message": "Todo created successfully",
            "todo": {
                "id": todo.id,
                "title": todo.title,
                "description": todo.description,
                "is_completed": todo.is_completed,
                "reminder_date": todo.reminder_date.isoformat() if todo.reminder_date else None,
                "created_at": todo.created_at.isoformat() if todo.created_at else None
            }
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

@todo_bp.route('/<int:todo_id>', methods=['PUT'])
@token_required
def update_todo(current_user, todo_id):
    try:
        todo = Todo.query.filter_by(id=todo_id, user_id=current_user.id).first()
        
        if not todo:
            return jsonify({"status": "error", "message": "Todo not found"}), 404
        
        data = request.get_json()
        
        if 'title' in data:
            todo.title = data['title']
        if 'description' in data:
            todo.description = data['description']
        if 'is_completed' in data:
            todo.is_completed = data['is_completed']
        if 'reminder_date' in data:
            try:
                if data['reminder_date']:
                    todo.reminder_date = datetime.fromisoformat(data['reminder_date'].replace('Z', '+00:00'))
                else:
                    todo.reminder_date = None
            except:
                pass
        
        todo.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            "status": "success",
            "message": "Todo updated successfully",
            "todo": {
                "id": todo.id,
                "title": todo.title,
                "description": todo.description,
                "is_completed": todo.is_completed,
                "reminder_date": todo.reminder_date.isoformat() if todo.reminder_date else None,
                "updated_at": todo.updated_at.isoformat() if todo.updated_at else None
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

@todo_bp.route('/<int:todo_id>', methods=['DELETE'])
@token_required
def delete_todo(current_user, todo_id):
    try:
        todo = Todo.query.filter_by(id=todo_id, user_id=current_user.id).first()
        
        if not todo:
            return jsonify({"status": "error", "message": "Todo not found"}), 404
        
        db.session.delete(todo)
        db.session.commit()
        
        return jsonify({
            "status": "success",
            "message": "Todo deleted successfully"
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

@todo_bp.route('/<int:todo_id>/toggle', methods=['PATCH'])
@token_required
def toggle_todo(current_user, todo_id):
    try:
        todo = Todo.query.filter_by(id=todo_id, user_id=current_user.id).first()
        
        if not todo:
            return jsonify({"status": "error", "message": "Todo not found"}), 404
        
        todo.is_completed = not todo.is_completed
        todo.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            "status": "success",
            "message": f"Todo marked as {'completed' if todo.is_completed else 'pending'}",
            "todo": {
                "id": todo.id,
                "title": todo.title,
                "is_completed": todo.is_completed
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

@todo_bp.route('/stats', methods=['GET'])
@token_required
def get_todo_stats(current_user):
    try:
        total = Todo.query.filter_by(user_id=current_user.id).count()
        completed = Todo.query.filter_by(user_id=current_user.id, is_completed=True).count()
        pending = total - completed
        
        return jsonify({
            "status": "success",
            "stats": {
                "total": total,
                "completed": completed,
                "pending": pending,
                "completion_rate": round((completed / total * 100), 2) if total > 0 else 0
            }
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500