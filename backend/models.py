from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Material(db.Model):
    __tablename__ = 'materials'
    id = db.Column(db.Integer, primary_key=True)
    semester = db.Column(db.String(20), nullable=False)
    subject_name = db.Column(db.String(100), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.Text, nullable=False)
    file_hash = db.Column(db.String(64), unique=True, nullable=False)
    # Using server_default ensures Postgres handles the time
    created_at = db.Column(db.DateTime, server_default=db.func.now())

class ChatSession(db.Model):
    __tablename__ = 'chat_sessions'
    id = db.Column(db.String(64), primary_key=True)
    semester = db.Column(db.String(20), nullable=False)
    subject_name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    messages = db.relationship('ChatMessage', backref='session', lazy=True, cascade="all, delete-orphan")

class ChatMessage(db.Model):
    __tablename__ = 'chat_messages'
    id = db.Column(db.Integer, primary_key=True)
    # Ensure foreign key column name matches correctly in Postgres
    session_id = db.Column(db.String(64), db.ForeignKey('chat_sessions.id', ondelete="CASCADE"), nullable=False)
    role_name = db.Column(db.String(20), nullable=False)
    message_text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

def init_db(app):
    """Initializes the database connection pool with the Flask app context"""
    db.init_app(app)
    
    with app.app_context():
        # Creates all tables automatically in your Postgres database
        db.create_all()