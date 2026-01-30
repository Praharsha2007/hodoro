from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_bcrypt import Bcrypt
from sqlalchemy import case, func
from math import radians, cos, sin, asin, sqrt
def calc(lat1, lon1, lat2, lon2):
    R = 6371  

    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))

    return R * c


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
    road = db.Column(db.String(300))   
    tags = db.Column(db.String(200))
    longitude = db.Column(db.DECIMAL)
    latitude = db.Column(db.DECIMAL)
    severity = db.Column(db.String(100))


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

@app.route("/analytics/location-risk", methods=["GET"])
def location_risk():

    user_lat = float(request.args.get("lat"))
    user_lon = float(request.args.get("lon"))
    radius = float(request.args.get("radius", 1)) 

    accidents = Issue.query.filter(
        Issue.latitude != None,
        Issue.longitude != None
    ).all()

    total = 0
    fatal = 0
    grievous = 0
    damage = 0

    for accident in accidents:
        distance = calc(
            user_lat,
            user_lon,
            float(accident.latitude),
            float(accident.longitude)
        )

        if distance <= radius:
            total += 1

            if accident.severity == "Fatal":
                fatal += 1
            elif accident.severity == "Grievous Injury":
                grievous += 1
            elif accident.severity == "Damage Only":
                damage += 1

    risk_score = (fatal * 5) + (grievous * 3) + (damage * 1)

    if risk_score > 50:
        risk_level = "High"
    elif risk_score > 20:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    return jsonify({
        "risk_score": risk_score,
        "risk_level": risk_level
    })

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
            "latitude": i.latitude,
            "road": i.road,
            "severity_of_Accidents": i.severity
        }
        for i in issues
    ])


@app.route("/analytics/road-risk/<district>", methods=["GET"])
def road_risk_by_district(district):

    data = db.session.query(
        Issue.road.label("road"),
        func.count(Issue.id).label("total_accidents"),
        func.sum(
            case(
                (Issue.severity == "Fatal", 5),
                (Issue.severity == "Grievous Injury", 3),
                (Issue.severity == "Damage Only", 1),
                else_=0
            )
        ).label("risk_score")
    ).filter(
        Issue.city.ilike(f"%{district.strip()}%"),
        Issue.road != None,
        Issue.road != ""
    ).group_by(Issue.road).all()

    results = []

    for row in data:
        score = int(row.risk_score or 0)

        if score > 100:
            level = "High"
        elif score > 50:
            level = "Medium"
        else:
            level = "Low"

        results.append({
            "road": row.road,
            "total_accidents": row.total_accidents,
            "risk_score": score,
            "risk_level": level
        })

    results.sort(key=lambda x: x["risk_score"], reverse=True)

    return jsonify({
        "district": district,
        "roads": results[:15] 
    })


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

@app.route("/analytics/road-risk", methods=["GET"])
def road_risk():

    data = db.session.query(
        Issue.road.label("road"),
        func.count(Issue.id).label("total_accidents"),
        func.sum(
            case(
                (Issue.severity == "Fatal", 5),
                (Issue.severity == "Grievous Injury", 3),
                (Issue.severity == "Damage Only", 1),
                else_=0
            )
        ).label("risk_score")
    ).filter(
        Issue.road != None,
        Issue.road != ""
    ).group_by(Issue.road).all()

    results = []

    for row in data:
        score = int(row.risk_score or 0)

        if score > 100:
            level = "High"
        elif score > 50:
            level = "Medium"
        else:
            level = "Low"

        results.append({
            "road": row.road,
            "total_accidents": row.total_accidents,
            "risk_score": score,
            "risk_level": level
        })

    results.sort(key=lambda x: x["risk_score"], reverse=True)

    return jsonify(results[:20]) 


@app.route("/analytics/risk", methods=["GET"])
def district_risk():

    data = db.session.query(
        Issue.city.label("district"),
        func.count(Issue.id).label("total_accidents"),
        func.sum(
            case(
                (Issue.severity == "Fatal", 5),
                (Issue.severity == "Grievous Injury", 3),
                (Issue.severity == "Damage Only", 1),
                else_=0
            )
        ).label("risk_score")
    ).group_by(Issue.city).all()

    results = [
        {
            "district": row.district,
            "total_accidents": row.total_accidents,
            "risk_score": int(row.risk_score or 0)
        }
        for row in data
    ]

    
    results.sort(key=lambda x: x["risk_score"], reverse=True)

    return jsonify(results)

if __name__ == '__main__':
    app.run(debug=True)
