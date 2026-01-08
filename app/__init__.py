import time 
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from config import Config

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config['SESSION_PERMANENT'] = False
    app.config['SESSION_COOKIE_NAME'] = f"music_nations_session_{int(time.time())}"
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_TYPE'] = 'null'

    db.init_app(app)

    with app.app_context():
        from .controller.shop_ctrl import shop_bp
        from .controller.admin_ctlr import admin_bp
        
        app.register_blueprint(shop_bp)
        app.register_blueprint(admin_bp)

    return app