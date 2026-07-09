from flask import Flask
from flask_cors import CORS
from config import Config
from models import db 
from routes import admin_bp, chat_bp 

app = Flask(__name__)
app.config.from_object(Config)

CORS(app)
db.init_app(app)

app.register_blueprint(admin_bp)
app.register_blueprint(chat_bp)

if __name__ == "__main__":
    with app.app_context():
        db.create_all() 
    app.run(debug=True, port=5000)
