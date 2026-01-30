from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_bcrypt import Bcrypt

app = Flask(__name__)
CORS(app)
bcrypt = Bcrypt(app)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///melofi.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)


class Issue(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    city = db.Column(db.String(150))
    state = db.Column(db.String(150))
    description = db.Column(db.Text)
    vehicles = db.Column(db.Integer)
    tags = db.Column(db.String(200))
    longitude = db.Column(db.DECIMAL)
    latitude = db.Column(db.DECIMAL)


with app.app_context():
    db.create_all()


@app.route("/register", methods=["POST"])
def register():
    data = request.get_json()

    if not data or not data.get("username") or not data.get("password") or not data.get("email"):
        return {"msg": "Missing fields"}, 400

    if User.query.filter_by(username=data["username"]).first():
        return {"msg": "User already exists"}, 409

    if User.query.filter_by(email=data["email"]).first():
        return {"msg": "Email already registered"}, 409

    password_hash = bcrypt.generate_password_hash(data["password"]).decode("utf-8")

    user = User(
        username=data["username"],
        email=data["email"],
        password=password_hash
    )

    db.session.add(user)
    db.session.commit()

    return {"msg": "User created"}, 201


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()

    if not data or not data.get("username") or not data.get("password"):
        return {"msg": "Missing credentials"}, 400

    user = User.query.filter_by(username=data["username"]).first()

    if not user:
        return {"msg": "User not found"}, 404

    if not bcrypt.check_password_hash(user.password, data["password"]):
        return {"msg": "Invalid credentials"}, 401

    return {"msg": "Login successful"}, 200


@app.route("/issues", methods=["GET"])
def get_issues():
    issues = Issue.query.limit(1000).all()  

    return jsonify([
        {
            "id": i.id,
            "city": i.city,
            "state": i.state,
            "tags": i.tags,
            "vehicles": i.vehicles,
            "longitude": i.longitude,
            "latitude": i.latitude
        }
        for i in issues
    ])


@app.route("/issues/city/<city>", methods=["GET"])
def by_city(city):
    issues = Issue.query.filter(
        Issue.city.ilike(f"%{city.strip()}%")
    ).all()

    return jsonify([
        {
            "id": i.id,
            "city": i.city,
            "state": i.state,
            "tags": i.tags,
            "vehicles": i.vehicles,
            "longitude": i.longitude,
            "latitude": i.latitude
        }
        for i in issues
    ])


@app.route("/issues/search/<text>", methods=["GET"])
def search(text):
    q = f"%{text.strip()}%"

    issues = Issue.query.filter(
        (Issue.city.ilike(q)) |
        (Issue.state.ilike(q))
        
    ).all()

    return jsonify([
        {
            "id": i.id,
            "city": i.city,
            "state": i.state,
            "tags": i.tags,
            "vehicles": i.vehicles,
            "longitude": i.longitude,
            "latitude": i.latitude
        }
        for i in issues
    ])


if __name__ == '__main__':
    app.run(debug=True)
