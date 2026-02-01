from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_bcrypt import Bcrypt
from sqlalchemy import case, func
from math import radians, cos, sin, asin, sqrt
import requests


def calc(lat1, lon1, lat2, lon2):
    R = 6371
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = sin(dlat/2)**2 + cos(lat1)*cos(lat2)*sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    return R * c


app = Flask(__name__)

CORS(app, resources={r"/*": {"origins": "http://localhost:5173"}})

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
    city = db.Column(db.String(150), index=True)
    state = db.Column(db.String(150))
    road = db.Column(db.String(300))
    tags = db.Column(db.String(200))
    vehicles = db.Column(db.Integer)
    latitude = db.Column(db.Float, index=True)
    longitude = db.Column(db.Float, index=True)
    severity = db.Column(db.String(100))


with app.app_context():
    db.create_all()


@app.route("/register", methods=["POST"])
def register():
    data = request.get_json()

    if not data:
        return {"msg": "Missing data"}, 400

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

    user = User.query.filter_by(username=data.get("username")).first()

    if not user:
        return {"msg": "User not found"}, 404

    if not bcrypt.check_password_hash(user.password, data.get("password")):
        return {"msg": "Invalid credentials"}, 401

    return {"msg": "Login successful"}, 200



@app.route("/issues/city/<city>")
def by_city(city):
    issues = Issue.query.filter(
        Issue.city.ilike(f"%{city.strip()}%")
    ).limit(15000).all()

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
            "severity": i.severity
        }
        for i in issues
    ])


@app.route("/route-risk")
def route_risk():

    start_lat = request.args.get("start_lat", type=float)
    start_lon = request.args.get("start_lon", type=float)
    end_lat = request.args.get("end_lat", type=float)
    end_lon = request.args.get("end_lon", type=float)

    if not start_lat or not start_lon or not end_lat or not end_lon:
        return {"msg": "Missing coordinates"}, 400

    url = f"https://router.project-osrm.org/route/v1/driving/{start_lon},{start_lat};{end_lon},{end_lat}?overview=full&geometries=geojson&alternatives=true"

    response = requests.get(url)
    data = response.json()

    if "routes" not in data:
        return {"msg": "Route not found"}, 404

    safest_route = None
    lowest_risk = float("inf")

    for route in data["routes"]:

        coords = route["geometry"]["coordinates"]
        lats = [pt[1] for pt in coords]
        lons = [pt[0] for pt in coords]

        margin = 0.003  # ~300m
        min_lat, max_lat = min(lats)-margin, max(lats)+margin
        min_lon, max_lon = min(lons)-margin, max(lons)+margin

        nearby_accidents = Issue.query.filter(
            Issue.latitude.between(min_lat, max_lat),
            Issue.longitude.between(min_lon, max_lon)
        ).limit(2000).all()   

        risk_score = 0
        for point in coords[::60]:  

            for accident in nearby_accidents:
                distance = calc(
                    accident.latitude,
                    accident.longitude,
                    point[1],
                    point[0]
                )

                if distance < 0.2:
                    risk_score += 1

        if risk_score < lowest_risk:
            lowest_risk = risk_score
            safest_route = coords

    if lowest_risk > 50:
        level = "High"
    elif lowest_risk > 20:
        level = "Medium"
    else:
        level = "Low"

    if level != "Low":
        return jsonify({
            "risk_score": lowest_risk,
            "risk_level": level,
            "route": None
        })

    return jsonify({
        "risk_score": lowest_risk,
        "risk_level": level,
        "route": safest_route
    })


@app.route("/issues/add", methods=["POST"])
def add_issue():
    data = request.get_json()

    issue = Issue(
        city=data.get("city"),
        state=data.get("state"),
        road=data.get("road"),
        tags="user_added",
        latitude=data.get("latitude"),
        longitude=data.get("longitude"),
        vehicles=0,
        severity="User Reported"
    )

    db.session.add(issue)
    db.session.commit()

    return {"msg": "Issue added"}, 201



@app.route("/debug-one")
def debug_one():
    first = Issue.query.first()
    return {
        "city": first.city if first else "No data",
        "count": Issue.query.count()
    }


if __name__ == "__main__":
    app.run(debug=True)
