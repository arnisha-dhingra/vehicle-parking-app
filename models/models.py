from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# ----------------------
# User Model
# ----------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(120), unique=True, nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(10), nullable=False, default='user')  # 'user' or 'admin'
    reservations = db.relationship('Reservation', backref='user', lazy=True)
    #Each user can have multiple reservations, and from each reservation, I can easily access its user. Also, don’t load reservations unless someone asks for them
# ----------------------
# Parking Lot Model
# ----------------------
class ParkingLot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    prime_location_name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    address = db.Column(db.String(255), nullable=False)
    pin_code = db.Column(db.String(10), nullable=False)
    maximum_number_of_spots = db.Column(db.Integer, nullable=False)
    spots = db.relationship('ParkingSpot', backref='lot', lazy=True)
# ----------------------
# Parking Spot Model
# ----------------------
class ParkingSpot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    lot_id = db.Column(db.Integer, db.ForeignKey('parking_lot.id'), nullable=False)
    spot_number = db.Column(db.String(20), nullable=False)  # e.g., A1, B3, etc.
    status = db.Column(db.String(10), nullable=False, default='available')  # "available", "reserved", "occupied"

    reservations = db.relationship('Reservation', backref='spot', lazy=True)

# ----------------------
# Reservation Model
# ----------------------
class Reservation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    spot_id = db.Column(db.Integer, db.ForeignKey('parking_spot.id'), nullable=False)

    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    parking_cost = db.Column(db.Float, nullable=False)

# ----------------------
# Admin
# ----------------------
class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(128), nullable=False)