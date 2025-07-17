from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from models.models import db, User, Admin, ParkingLot, ParkingSpot, Reservation  # Ensure Admin is imported
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__) 
app.secret_key = 'your_strong_secret_key'  # Use a strong secret key

# Configure the SQLite database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///parking_app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# Create the database and tables
with app.app_context():
    db.create_all()
    # Check if admin user exists, if not create one
    admin_username = 'admin'
    admin_password = 'admin123'  # Default password, can be changed later
    existing_admin = Admin.query.filter_by(username=admin_username).first()
    if not existing_admin:
        hashed_password = generate_password_hash(admin_password, method='pbkdf2:sha256')
        new_admin = Admin(username=admin_username, password=hashed_password)
        db.session.add(new_admin)
        db.session.commit()

@app.route('/')
def home():
    return render_template('home.html')  # Choose the appropriate implementation

# Admin login route
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password, password):
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials. Please try again.')
    return render_template('admin_login.html')

# User registration route
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        full_name = request.form['full_name']
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, password=hashed_password, full_name=full_name)
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful! You can now log in.')
        return redirect(url_for('login'))
    return render_template('register.html')

# User login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_logged_in'] = True
            session['user_id'] = user.id
            return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid credentials. Please try again.')
    return render_template('login.html')

# Admin dashboard route
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))

    search_query = request.args.get('search', '').strip()

    # Query parking lots with optional search filter
    if search_query:
        # Filter parking lots by prime_location_name matching search
        parking_lots = ParkingLot.query.filter(ParkingLot.prime_location_name.ilike(f'%{search_query}%')).all()

        # Also find lots that have spots matching spot_number or status matching search
        spots_matching = ParkingSpot.query.filter(
            (ParkingSpot.spot_number.ilike(f'%{search_query}%')) |
            (ParkingSpot.status.ilike(f'%{search_query}%'))
        ).all()
        lot_ids_from_spots = set(spot.lot_id for spot in spots_matching)

        # Add lots from spots to parking_lots if not already included
        for lot_id in lot_ids_from_spots:
            lot = ParkingLot.query.get(lot_id)
            if lot and lot not in parking_lots:
                parking_lots.append(lot)
    else:
        parking_lots = ParkingLot.query.all()

    # Calculate available spots for each lot
    lots_with_availability = []
    for lot in parking_lots:
        total_spots = lot.maximum_number_of_spots
        occupied_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status='occupied').count()
        available_spots = total_spots - occupied_spots
        lot.available_spots = available_spots
        lots_with_availability.append(lot)

    # Query users with optional search filter
    if search_query:
        users = User.query.filter(
            (User.full_name.ilike(f'%{search_query}%')) |
            (User.username.ilike(f'%{search_query}%'))
        ).all()
    else:
        users = User.query.all()

    users_with_spot = []
    for user in users:
        # Find current active reservation (end_time in future)
        current_reservation = Reservation.query.filter(
            Reservation.user_id == user.id,
            Reservation.end_time > db.func.now()
        ).first()
        current_spot = None
        if current_reservation:
            spot = ParkingSpot.query.get(current_reservation.spot_id)
            if spot:
                current_spot = f"{spot.spot_number} (Lot: {spot.lot.prime_location_name})"
        user.current_spot = current_spot
        users_with_spot.append(user)

    return render_template('admin_dashboard.html', parking_lots=lots_with_availability, users=users_with_spot, search_query=search_query)

# New route: User reservation history
@app.route('/user/reservation_history')
def user_reservation_history():
    if 'user_logged_in' not in session:
        return redirect(url_for('login'))
    user_id = session['user_id']
    reservations = Reservation.query.filter_by(user_id=user_id).order_by(Reservation.start_time.desc()).all()
    # Calculate duration in minutes for each reservation
    total_cost = 0
    for res in reservations:
        duration = (res.end_time - res.start_time).total_seconds() / 60
        res.duration = round(duration, 2)
        total_cost += res.parking_cost if res.parking_cost else 0
    total_cost = round(total_cost, 2)
    return render_template('user_reservation_history.html', reservations=reservations, total_cost=total_cost)

# New route: Admin view user reservation history
@app.route('/admin/user/<int:user_id>/reservation_history')
def admin_user_reservation_history(user_id):
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
    reservations = Reservation.query.filter_by(user_id=user_id).order_by(Reservation.start_time.desc()).all()
    # Calculate duration in minutes for each reservation
    total_cost = 0
    for res in reservations:
        duration = (res.end_time - res.start_time).total_seconds() / 60
        res.duration = round(duration, 2)
        total_cost += res.parking_cost if res.parking_cost else 0
    total_cost = round(total_cost, 2)
    return render_template('user_reservation_history.html', reservations=reservations, total_cost=total_cost)

# New route: Admin parking records
@app.route('/admin/parking_records')
def admin_parking_records():
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
    records = Reservation.query.order_by(Reservation.start_time.desc()).all()
    # Calculate duration in minutes for each record
    for rec in records:
        duration = (rec.end_time - rec.start_time).total_seconds() / 60
        rec.duration = round(duration, 2)
    return render_template('admin_parking_records.html', records=records)

# Route to create a new parking lot
@app.route('/admin/parking_lot/create', methods=['GET', 'POST'])
def create_parking_lot():
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))

    if request.method == 'POST':
        prime_location_name = request.form['prime_location_name']
        price = float(request.form['price'])
        address = request.form['address']
        pin_code = request.form['pin_code']
        maximum_number_of_spots = int(request.form['maximum_number_of_spots'])

        # Create new parking lot
        new_lot = ParkingLot(
            prime_location_name=prime_location_name,
            price=price,
            address=address,
            pin_code=pin_code,
            maximum_number_of_spots=maximum_number_of_spots
        )
        db.session.add(new_lot)
        db.session.commit()

        # Auto-create parking spots for the lot
        for i in range(1, maximum_number_of_spots + 1):
            spot_number = f"S{i}"
            new_spot = ParkingSpot(
                lot_id=new_lot.id,
                spot_number=spot_number,
                status='available'
            )
            db.session.add(new_spot)
        db.session.commit()

        flash('Parking lot created successfully.')
        return redirect(url_for('admin_dashboard'))

    return render_template('parking_lot_form.html', lot=None)

# Route to edit a parking lot
@app.route('/admin/parking_lot/edit/<int:lot_id>', methods=['GET', 'POST'])
def edit_parking_lot(lot_id):
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))

    lot = ParkingLot.query.get_or_404(lot_id)

    if request.method == 'POST':
        lot.prime_location_name = request.form['prime_location_name']
        lot.price = float(request.form['price'])
        lot.address = request.form['address']
        lot.pin_code = request.form['pin_code']
        new_max_spots = int(request.form['maximum_number_of_spots'])

        # Adjust parking spots if max spots changed
        current_spots_count = ParkingSpot.query.filter_by(lot_id=lot.id).count()
        if new_max_spots > current_spots_count:
            # Add new spots
            for i in range(current_spots_count + 1, new_max_spots + 1):
                spot_number = f"S{i}"
                new_spot = ParkingSpot(
                    lot_id=lot.id,
                    spot_number=spot_number,
                    status='available'
                )
                db.session.add(new_spot)
        elif new_max_spots < current_spots_count:
            # Remove spots only if they are available
            spots_to_remove = ParkingSpot.query.filter_by(lot_id=lot.id).order_by(ParkingSpot.id.desc()).limit(current_spots_count - new_max_spots).all()
            for spot in spots_to_remove:
                if spot.status != 'available':
                    flash('Cannot reduce spots because some spots are occupied or reserved.')
                    return redirect(url_for('edit_parking_lot', lot_id=lot.id))
                db.session.delete(spot)

        lot.maximum_number_of_spots = new_max_spots
        db.session.commit()
        flash('Parking lot updated successfully.')
        return redirect(url_for('admin_dashboard'))

    return render_template('parking_lot_form.html', lot=lot)

# Route to delete a parking lot
@app.route('/admin/parking_lot/delete/<int:lot_id>')
def delete_parking_lot(lot_id):
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))

    lot = ParkingLot.query.get_or_404(lot_id)

    # Check for active reservations in any spot within this lot
    from datetime import datetime
    now = datetime.now()
    active_reservations_exist = Reservation.query.join(ParkingSpot).filter(
        ParkingSpot.lot_id == lot.id,
        Reservation.end_time > now
    ).first()
    if active_reservations_exist:
        flash('Cannot delete parking lot because it has active reservations.')
        return redirect(url_for('admin_dashboard'))

    # Check if all spots are available (not occupied or reserved)
    occupied_spots = ParkingSpot.query.filter_by(lot_id=lot.id).filter(ParkingSpot.status != 'available').count()
    if occupied_spots > 0:
        flash('Cannot delete parking lot because some spots are occupied or reserved.')
        return redirect(url_for('admin_dashboard'))

    # Delete all spots and their reservations
    spots = ParkingSpot.query.filter_by(lot_id=lot.id).all()
    for spot in spots:
        # Delete all reservations for this spot
        reservations = Reservation.query.filter_by(spot_id=spot.id).all()
        for res in reservations:
            db.session.delete(res)
        db.session.delete(spot)

    # Delete the lot
    db.session.delete(lot)
    db.session.commit()
    flash('Parking lot deleted successfully.')
    return redirect(url_for('admin_dashboard'))

# User dashboard route
from datetime import datetime, timedelta

@app.route('/user/dashboard')
def user_dashboard():
    if 'user_logged_in' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    # Find current active reservation (end_time in future)
    current_reservation = Reservation.query.filter(
        Reservation.user_id == user_id,
        Reservation.end_time > datetime.now()
    ).first()

    if current_reservation:
        return render_template('user_dashboard.html', current_reservation=current_reservation, available_lots=[])
    else:
        # Show available parking lots with at least one available spot
        parking_lots = ParkingLot.query.all()
        available_lots = []
        for lot in parking_lots:
            total_spots = lot.maximum_number_of_spots
            occupied_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status='occupied').count()
            available_spots = total_spots - occupied_spots
            if available_spots > 0:
                available_lots.append(lot)
        return render_template('user_dashboard.html', current_reservation=None, available_lots=available_lots)


# Route to reserve a parking spot
@app.route('/user/reserve_spot', methods=['POST'])
def reserve_spot():
    if 'user_logged_in' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    lot_id = int(request.form['parking_lot_id'])

    # Check if user already has an active reservation
    active_reservation = Reservation.query.filter(
        Reservation.user_id == user_id,
        Reservation.end_time > datetime.now()
    ).first()
    if active_reservation:
        flash('You already have an active reservation.')
        return redirect(url_for('user_dashboard'))

    # Find first available spot in the selected lot
    available_spot = ParkingSpot.query.filter_by(lot_id=lot_id, status='available').first()
    if not available_spot:
        flash('No available spots in the selected parking lot.')
        return redirect(url_for('user_dashboard'))

    # Reserve the spot
    available_spot.status = 'occupied'
    start_time = datetime.now()
    # For simplicity, set end_time to 1 hour later; can be adjusted
    end_time = start_time + timedelta(hours=1)
    parking_cost = (end_time - start_time).total_seconds() / 3600 * ParkingLot.query.get(lot_id).price

    new_reservation = Reservation(
        user_id=user_id,
        spot_id=available_spot.id,
        start_time=start_time,
        end_time=end_time,
        parking_cost=parking_cost
    )
    db.session.add(new_reservation)
    db.session.commit()

    flash(f'Spot {available_spot.spot_number} reserved successfully.')
    return redirect(url_for('user_dashboard'))

# Route to release a parking spot
@app.route('/user/release_spot', methods=['POST'])
def release_spot():
    if 'user_logged_in' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    current_reservation = Reservation.query.filter(
        Reservation.user_id == user_id,
        Reservation.end_time > datetime.now()
    ).first()

    if not current_reservation:
        flash('No active reservation found.')
        return redirect(url_for('user_dashboard'))

    # Update reservation end_time to now
    current_reservation.end_time = datetime.now()

    # Recalculate parking cost based on updated end_time
    duration_hours = (current_reservation.end_time - current_reservation.start_time).total_seconds() / 3600
    lot_price = ParkingLot.query.get(current_reservation.spot.lot_id).price
    current_reservation.parking_cost = duration_hours * lot_price

    # Update spot status to available
    spot = ParkingSpot.query.get(current_reservation.spot_id)
    spot.status = 'available'

    db.session.commit()
    flash('Parking spot released successfully.')
    return redirect(url_for('user_dashboard'))

# Logout route
@app.route('/logout')
def logout():
    session.clear()  # Clear the session
    flash('You have been logged out.')
    return redirect(url_for('home'))

from flask import jsonify, abort

# API route: Get all parking lots
@app.route('/api/lots', methods=['GET'])
def api_get_lots():
    lots = ParkingLot.query.all()
    lots_data = []
    for lot in lots:
        total_spots = lot.maximum_number_of_spots
        occupied_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status='occupied').count()
        available_spots = total_spots - occupied_spots
        lots_data.append({
            'id': lot.id,
            'prime_location_name': lot.prime_location_name,
            'price': lot.price,
            'address': lot.address,
            'pin_code': lot.pin_code,
            'maximum_number_of_spots': lot.maximum_number_of_spots,
            'available_spots': available_spots
        })
    return jsonify({'lots': lots_data})

# API route: Get all spots for a given lot
@app.route('/api/lots/<int:lot_id>/spots', methods=['GET'])
def api_get_spots(lot_id):
    lot = ParkingLot.query.get(lot_id)
    if not lot:
        return jsonify({'error': 'Parking lot not found'}), 404
    spots = ParkingSpot.query.filter_by(lot_id=lot_id).all()
    spots_data = []
    for spot in spots:
        spots_data.append({
            'id': spot.id,
            'spot_number': spot.spot_number,
            'status': spot.status
        })
    return jsonify({'lot_id': lot_id, 'spots': spots_data})

# API route: Get reservations for logged-in user or all if admin
@app.route('/api/reservations', methods=['GET'])
def api_get_reservations():
    if 'user_logged_in' in session:
        user_id = session['user_id']
        reservations = Reservation.query.filter_by(user_id=user_id).all()
    elif 'admin_logged_in' in session:
        reservations = Reservation.query.all()
    else:
        return jsonify({'error': 'Unauthorized'}), 401

    reservations_data = []
    for res in reservations:
        reservations_data.append({
            'id': res.id,
            'user_id': res.user_id,
            'spot_id': res.spot_id,
            'start_time': res.start_time.isoformat(),
            'end_time': res.end_time.isoformat(),
            'parking_cost': res.parking_cost
        })
    return jsonify({'reservations': reservations_data})

# API route: Create a new reservation
@app.route('/api/reservations', methods=['POST'])
def api_create_reservation():
    if 'user_logged_in' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.get_json()
    if not data or 'lot_id' not in data:
        return jsonify({'error': 'Missing lot_id in request body'}), 400

    user_id = session['user_id']
    lot_id = data['lot_id']

    # Check if user already has an active reservation
    from datetime import datetime, timedelta
    active_reservation = Reservation.query.filter(
        Reservation.user_id == user_id,
        Reservation.end_time > datetime.now()
    ).first()
    if active_reservation:
        return jsonify({'error': 'You already have an active reservation'}), 400

    # Find first available spot in the selected lot
    available_spot = ParkingSpot.query.filter_by(lot_id=lot_id, status='available').first()
    if not available_spot:
        return jsonify({'error': 'No available spots in the selected parking lot'}), 400

    # Reserve the spot
    available_spot.status = 'occupied'
    start_time = datetime.now()
    end_time = start_time + timedelta(hours=1)
    parking_cost = (end_time - start_time).total_seconds() / 3600 * ParkingLot.query.get(lot_id).price

    new_reservation = Reservation(
        user_id=user_id,
        spot_id=available_spot.id,
        start_time=start_time,
        end_time=end_time,
        parking_cost=parking_cost
    )
    db.session.add(new_reservation)
    db.session.commit()

    return jsonify({'message': f'Spot {available_spot.spot_number} reserved successfully.', 'reservation_id': new_reservation.id})

# API route: Cancel a reservation
@app.route('/api/reservations/<int:reservation_id>/cancel', methods=['POST'])
def api_cancel_reservation(reservation_id):
    if 'user_logged_in' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    user_id = session['user_id']
    reservation = Reservation.query.get(reservation_id)
    if not reservation or reservation.user_id != user_id:
        return jsonify({'error': 'Reservation not found or unauthorized'}), 404

    from datetime import datetime
    if reservation.end_time <= datetime.now():
        return jsonify({'error': 'Reservation already ended'}), 400

    # Update reservation end_time to now
    reservation.end_time = datetime.now()

    # Recalculate parking cost based on updated end_time
    duration_hours = (reservation.end_time - reservation.start_time).total_seconds() / 3600
    lot_price = ParkingLot.query.get(reservation.spot.lot_id).price
    reservation.parking_cost = duration_hours * lot_price

    # Update spot status to available
    spot = ParkingSpot.query.get(reservation.spot_id)
    spot.status = 'available'

    db.session.commit()
    return jsonify({'message': 'Reservation cancelled successfully.'})

if __name__ == '__main__':
    app.run(debug=True)
    