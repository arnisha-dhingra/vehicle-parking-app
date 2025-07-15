from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from models.models import db, User, ParkingLot, ParkingSpot, Reservation

app = Flask(__name__) 


# Configure the SQLite database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///parking_app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False


db.init_app(app)


# Create the database and tables
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("Database and tables created successfully.")
