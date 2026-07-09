import uuid
from flask import Blueprint, jsonify, request
# Use local import for models
from models import db, Material, ChatSession, ChatMessage
from extensions import collection
from rag import process_and_index_file, answer_question

admin_bp = Blueprint("admin_bp", __name__)
chat_bp = Blueprint("chat_bp", __name__)
# --- ADMIN ROUTES ---

@admin_bp.route("/api/admin/upload-material", methods=["POST"])
def upload_material():
    if 'file' not in request.files:
        return jsonify({"error": "Missing file payload"}), 400
    
    file = request.files['file']
    semester = request.form.get("semester", "").strip().lower()
    subject = request.form.get("subject", "").strip()

    if not semester or not subject or file.filename == '':
        return jsonify({"error": "Missing metadata structural definitions"}), 400

    file_bytes = file.read()
    success = process_and_index_file(file_bytes, file.filename, semester, subject)

    if success:
        return jsonify({"status": "success", "message": f"Successfully ingested {file.filename}"})
    return jsonify({"status": "skipped", "message": "File matching this structural fingerprint already processed"}), 400

@admin_bp.route("/api/admin/delete-material/<int:material_id>", methods=["DELETE"])
def delete_material(material_id):
    # Security: Require the secret header
    if request.headers.get("X-Admin-Secret") != "my-secret-key":
        return jsonify({"error": "Unauthorized"}), 403

    material = Material.query.get(material_id)
    if not material:
        return jsonify({"error": "Material not found in database"}), 404

    # 1. Retrieve all chunk IDs from ChromaDB that match this source filename
    results = collection.get(where={"source": material.file_name})
    ids_to_delete = results.get("ids", [])

    # 2. Delete from Vector Store if IDs are found
    if ids_to_delete:
        collection.delete(ids=ids_to_delete)
        print(f"Successfully removed {len(ids_to_delete)} chunks from ChromaDB.")
    else:
        print(f"Warning: No chunks found in ChromaDB for source: {material.file_name}")

    # 3. Remove from Postgres
    db.session.delete(material)
    db.session.commit()
    
    return jsonify({"status": "success", "message": f"Deleted {material.file_name} from all stores."})

@chat_bp.route("/api/semesters", methods=["GET"])
def semesters():
    items = db.session.query(Material.semester).distinct().order_by(Material.semester.asc()).all()
    return jsonify([i[0] for i in items])

@chat_bp.route("/api/subjects", methods=["GET"])
def subjects():
    sem = request.args.get("semester", "").strip().lower()
    items = db.session.query(Material.subject_name).filter_by(semester=sem).distinct().order_by(Material.subject_name.asc()).all()
    return jsonify([i[0] for i in items])

@chat_bp.route("/api/chat/session", methods=["POST"])
def create_session():
    data = request.get_json(force=True)
    semester, subject = data.get("semester", "").strip().lower(), data.get("subject", "").strip()
    
    if not semester or not subject:
        return jsonify({"error": "Missing constraints"}), 400

    s_id = uuid.uuid4().hex
    session = ChatSession(id=s_id, semester=semester, subject_name=subject)
    db.session.add(session)
    db.session.commit()
    return jsonify({"session_id": s_id})

@chat_bp.route("/api/chat/ask", methods=["POST"])
def ask():
    data = request.get_json(force=True)
    session_id = data.get("session_id", "").strip()
    question = data.get("question", "").strip()
    semester = data.get("semester", "").strip().lower()
    subject = data.get("subject", "").strip()

    if not all([session_id, question, semester, subject]):
        return jsonify({"error": "Missing transaction payload identifiers"}), 400

    db.session.add(ChatMessage(session_id=session_id, role_name="user", message_text=question))
    db.session.commit()

    result = answer_question(session_id, semester, subject, question)

    db.session.add(ChatMessage(session_id=session_id, role_name="assistant", message_text=result["answer"]))
    db.session.commit()

    return jsonify(result)

@chat_bp.route("/api/chat/history", methods=["GET"])
def chat_history():
    s_id = request.args.get("session_id", "").strip()
    rows = ChatMessage.query.filter_by(session_id=s_id).order_by(ChatMessage.created_at.asc()).all()
    return jsonify([{"role": r.role_name, "content": r.message_text} for r in rows])

@chat_bp.route("/api/chat/session/<session_id>", methods=["DELETE"])
def delete_chat_session(session_id):
    # 1. Delete associated messages
    ChatMessage.query.filter_by(session_id=session_id).delete()
    
    # 2. Delete the session
    session = ChatSession.query.filter_by(id=session_id).first()
    if session:
        db.session.delete(session)
        db.session.commit()
        return jsonify({"status": "success"}), 200
        
    return jsonify({"error": "Session not found"}), 404
import uuid
from flask import Blueprint, jsonify, request
# Use package-relative imports for local modules
from models import db, Material, ChatSession, ChatMessage
from extensions import collection
from rag import process_and_index_file, answer_question

admin_bp = Blueprint("admin_bp", __name__)
chat_bp = Blueprint("chat_bp", __name__)
# --- ADMIN ROUTES ---

@admin_bp.route("/api/admin/upload-material", methods=["POST"])
def upload_material():
    if 'file' not in request.files:
        return jsonify({"error": "Missing file payload"}), 400
    
    file = request.files['file']
    semester = request.form.get("semester", "").strip().lower()
    subject = request.form.get("subject", "").strip()

    if not semester or not subject or file.filename == '':
        return jsonify({"error": "Missing metadata structural definitions"}), 400

    file_bytes = file.read()
    success = process_and_index_file(file_bytes, file.filename, semester, subject)

    if success:
        return jsonify({"status": "success", "message": f"Successfully ingested {file.filename}"})
    return jsonify({"status": "skipped", "message": "File matching this structural fingerprint already processed"}), 400

@admin_bp.route("/api/admin/delete-material/<int:material_id>", methods=["DELETE"])
def delete_material(material_id):
    # Security: Require the secret header
    if request.headers.get("X-Admin-Secret") != "my-secret-key":
        return jsonify({"error": "Unauthorized"}), 403

    material = Material.query.get(material_id)
    if not material:
        return jsonify({"error": "Material not found in database"}), 404

    # 1. Retrieve all chunk IDs from ChromaDB that match this source filename
    results = collection.get(where={"source": material.file_name})
    ids_to_delete = results.get("ids", [])

    # 2. Delete from Vector Store if IDs are found
    if ids_to_delete:
        collection.delete(ids=ids_to_delete)
        print(f"Successfully removed {len(ids_to_delete)} chunks from ChromaDB.")
    else:
        print(f"Warning: No chunks found in ChromaDB for source: {material.file_name}")

    # 3. Remove from Postgres
    db.session.delete(material)
    db.session.commit()
    
    return jsonify({"status": "success", "message": f"Deleted {material.file_name} from all stores."})

@chat_bp.route("/api/semesters", methods=["GET"])
def semesters():
    items = db.session.query(Material.semester).distinct().order_by(Material.semester.asc()).all()
    return jsonify([i[0] for i in items])

@chat_bp.route("/api/subjects", methods=["GET"])
def subjects():
    sem = request.args.get("semester", "").strip().lower()
    items = db.session.query(Material.subject_name).filter_by(semester=sem).distinct().order_by(Material.subject_name.asc()).all()
    return jsonify([i[0] for i in items])

@chat_bp.route("/api/chat/session", methods=["POST"])
def create_session():
    data = request.get_json(force=True)
    semester, subject = data.get("semester", "").strip().lower(), data.get("subject", "").strip()
    
    if not semester or not subject:
        return jsonify({"error": "Missing constraints"}), 400

    s_id = uuid.uuid4().hex
    session = ChatSession(id=s_id, semester=semester, subject_name=subject)
    db.session.add(session)
    db.session.commit()
    return jsonify({"session_id": s_id})

@chat_bp.route("/api/chat/ask", methods=["POST"])
def ask():
    data = request.get_json(force=True)
    session_id = data.get("session_id", "").strip()
    question = data.get("question", "").strip()
    semester = data.get("semester", "").strip().lower()
    subject = data.get("subject", "").strip()

    if not all([session_id, question, semester, subject]):
        return jsonify({"error": "Missing transaction payload identifiers"}), 400

    db.session.add(ChatMessage(session_id=session_id, role_name="user", message_text=question))
    db.session.commit()

    result = answer_question(session_id, semester, subject, question)

    db.session.add(ChatMessage(session_id=session_id, role_name="assistant", message_text=result["answer"]))
    db.session.commit()

    return jsonify(result)

@chat_bp.route("/api/chat/history", methods=["GET"])
def chat_history():
    s_id = request.args.get("session_id", "").strip()
    rows = ChatMessage.query.filter_by(session_id=s_id).order_by(ChatMessage.created_at.asc()).all()
    return jsonify([{"role": r.role_name, "content": r.message_text} for r in rows])

@chat_bp.route("/api/chat/session/<session_id>", methods=["DELETE"])
def delete_chat_session(session_id):
    # 1. Delete associated messages
    ChatMessage.query.filter_by(session_id=session_id).delete()
    
    # 2. Delete the session
    session = ChatSession.query.filter_by(id=session_id).first()
    if session:
        db.session.delete(session)
        db.session.commit()
        return jsonify({"status": "success"}), 200
        
    return jsonify({"error": "Session not found"}), 404