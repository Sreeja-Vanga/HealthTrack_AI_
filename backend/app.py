import logging, os
from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS

load_dotenv()

def create_app():
    from database.db import DatabaseUnavailable, init_db
    from model.predict import supported_symptoms
    from routes.auth_routes import bp as auth_bp
    from routes.prediction_routes import bp as pred_bp
    from routes.profile_routes import bp as profile_bp

    app = Flask(__name__)
    CORS(app, origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")])
    for bp in (auth_bp, pred_bp, profile_bp):
        app.register_blueprint(bp)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    @app.errorhandler(DatabaseUnavailable)
    def db_down(e):
        logging.getLogger(__name__).error("Database unavailable: %s", e)
        return jsonify(error="The service is temporarily unavailable. Please try again shortly."), 503

    @app.errorhandler(404)
    def nf(e): return jsonify(error="Not found"), 404

    @app.errorhandler(Exception)
    def boom(e):
        logging.getLogger(__name__).exception("Unhandled error")
        return jsonify(error="Something went wrong. Please try again."), 500

    try:
        init_db(supported_symptoms())
    except Exception as e:  # app still starts; requests report a clear 503
        logging.getLogger(__name__).warning("Database init skipped: %s", e)
    return app

if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")
