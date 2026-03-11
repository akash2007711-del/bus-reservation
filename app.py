from flask import Flask, render_template, request, session, redirect, url_for, jsonify
import random
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'swiftbus_secret_2026'

# ============================================================
# IN-MEMORY DATA (No Database)
# ============================================================

ROUTES = [
    {"id": 1,  "from": "Chennai",    "to": "Coimbatore",   "distance": 505, "base_price": 800,  "duration_hrs": 8.5},
    {"id": 2,  "from": "Chennai",    "to": "Madurai",      "distance": 462, "base_price": 750,  "duration_hrs": 7.75},
    {"id": 3,  "from": "Chennai",    "to": "Trichy",       "distance": 332, "base_price": 550,  "duration_hrs": 5.5},
    {"id": 4,  "from": "Chennai",    "to": "Salem",        "distance": 340, "base_price": 500,  "duration_hrs": 5.75},
    {"id": 5,  "from": "Chennai",    "to": "Bangalore",    "distance": 346, "base_price": 600,  "duration_hrs": 6.0},
    {"id": 6,  "from": "Salem",      "to": "Erode",        "distance": 64,  "base_price": 150,  "duration_hrs": 1.5},
    {"id": 7,  "from": "Salem",      "to": "Namakkal",     "distance": 55,  "base_price": 120,  "duration_hrs": 1.25},
    {"id": 8,  "from": "Madurai",    "to": "Tirunelveli",  "distance": 160, "base_price": 300,  "duration_hrs": 3.0},
    {"id": 9,  "from": "Trichy",     "to": "Thanjavur",    "distance": 57,  "base_price": 130,  "duration_hrs": 1.17},
    {"id": 10, "from": "Coimbatore", "to": "Ooty",         "distance": 86,  "base_price": 200,  "duration_hrs": 2.5},
    {"id": 11, "from": "Erode",      "to": "Karur",        "distance": 100, "base_price": 180,  "duration_hrs": 2.0},
]

CITIES = sorted(list(set([r["from"] for r in ROUTES] + [r["to"] for r in ROUTES])))

BUS_OPERATORS = [
    {"name": "GreenLine Travels",  "owner_id": "OWN001", "type": "AC Sleeper",      "rating": 4.5},
    {"name": "Royal Superfast",    "owner_id": "OWN001", "type": "Volvo Multi-Axle", "rating": 4.7},
    {"name": "Skyline Express",    "owner_id": "OWN002", "type": "Non-AC Seater",    "rating": 4.2},
    {"name": "Swift Transports",   "owner_id": "OWN002", "type": "AC Seater",        "rating": 4.0},
    {"name": "KPN Travels",        "owner_id": "OWN003", "type": "AC Sleeper",       "rating": 4.8},
    {"name": "SRS Travels",        "owner_id": "OWN003", "type": "Volvo Multi-Axle", "rating": 4.6},
]

# Global runtime stores
BOOKINGS = {}
OWNER_BUSES = []
USERS = {"user@gmail.com": {"password": "user123", "name": "John Doe", "role": "user"}}
ADMINS = {"admin@gmail.com": {"password": "admin123", "role": "admin"}}
OWNERS = {
    "OWN001": {"password": "owner123", "name": "Rajesh Kumar", "company": "GreenLine & Royal"},
    "OWN002": {"password": "owner123", "name": "Suresh Babu",  "company": "Skyline & Swift"},
    "OWN003": {"password": "owner123", "name": "Priya Menon",  "company": "KPN & SRS"},
}

# ============================================================
# HELPERS
# ============================================================

def format_duration(hrs):
    """Convert decimal hours to readable string like '5h 30m'."""
    h = int(hrs)
    m = int((hrs - h) * 60)
    return f"{h}h {m:02d}m"

def compute_arrival(dep_str, duration_hrs):
    """Given departure like '08:30' and duration in hours, return arrival string."""
    try:
        dep = datetime.strptime(dep_str, "%H:%M")
        arr = dep + timedelta(hours=duration_hrs)
        return arr.strftime("%I:%M %p")
    except Exception:
        return "—"

def format_departure(dep_str):
    """Format '08:30' to '08:30 AM'."""
    try:
        return datetime.strptime(dep_str, "%H:%M").strftime("%I:%M %p")
    except Exception:
        return dep_str

def find_route(from_city, to_city):
    """Find route data between two cities."""
    for r in ROUTES:
        if (r["from"] == from_city and r["to"] == to_city) or \
           (r["to"] == from_city and r["from"] == to_city):
            return r
    return None

def generate_buses(from_city, to_city, date_str):
    """Generate bus options for a route."""
    route = find_route(from_city, to_city)
    base_price = route["base_price"] if route else 500
    duration_hrs = route["duration_hrs"] if route else 5.0
    duration_str = format_duration(duration_hrs)

    buses = []
    random.seed(f"{from_city}{to_city}{date_str}")

    for i, op in enumerate(random.sample(BUS_OPERATORS, min(4, len(BUS_OPERATORS)))):
        dep_hour = random.randint(5, 22)
        dep_min = random.choice([0, 15, 30, 45])
        dep_str = f"{dep_hour:02d}:{dep_min:02d}"
        price_var = random.randint(-100, 200)
        bus = {
            "id": i + 1,
            "name": op["name"],
            "type": op["type"],
            "rating": op["rating"],
            "departure": format_departure(dep_str),
            "arrival": compute_arrival(dep_str, duration_hrs),
            "duration": duration_str,
            "price": max(100, base_price + price_var),
            "seats_available": random.randint(8, 35),
            "from": from_city,
            "to": to_city,
            "owner_id": op["owner_id"],
        }
        buses.append(bus)

    # Add owner-created buses
    for ob in OWNER_BUSES:
        if ob.get("from") == from_city and ob.get("to") == to_city and not ob.get("paused"):
            buses.append({
                "id": len(buses) + 1,
                "name": ob["name"], "type": ob.get("type", "AC Seater"),
                "rating": 4.0,
                "departure": format_departure(ob.get("departure", "08:00")),
                "arrival": compute_arrival(ob.get("departure", "08:00"), duration_hrs),
                "duration": duration_str,
                "price": ob.get("price", base_price),
                "seats_available": ob.get("capacity", 40),
                "from": from_city, "to": to_city,
                "owner_id": ob.get("owner_id", ""),
            })
    return buses

def get_booked_seat_numbers(bus_name, date_str):
    """Return list of seat numbers already booked."""
    booked = []
    for b in BOOKINGS.values():
        if b.get("bus_name") == bus_name and b.get("date") == date_str and b.get("status") == "confirmed":
            booked.extend([str(s) for s in b.get("seats", [])])
    return booked

# ============================================================
# AUTH ROUTES
# ============================================================

@app.route('/login', methods=['POST'])
def login():
    """Handle login for User, Admin, Owner."""
    try:
        role = request.form.get('login_role', 'user')

        if role == 'admin':
            email = request.form.get('email', '')
            pwd = request.form.get('password', '')
            admin = ADMINS.get(email)
            if admin and admin['password'] == pwd:
                session['logged_in'] = True
                session['role'] = 'admin'
                session['user_name'] = 'Administrator'
                return redirect(url_for('admin_dashboard'))
            return render_template('index.html', cities=CITIES, routes=ROUTES,
                                   error="Invalid admin credentials.")

        elif role == 'owner':
            oid = request.form.get('owner_id', '')
            pwd = request.form.get('password', '')
            owner = OWNERS.get(oid)
            if owner and owner['password'] == pwd:
                session['logged_in'] = True
                session['role'] = 'owner'
                session['owner_id'] = oid
                session['user_name'] = owner['name']
                return redirect(url_for('owner_dashboard'))
            return render_template('index.html', cities=CITIES, routes=ROUTES,
                                   error="Invalid owner credentials.")

        else:
            email = request.form.get('email', '')
            pwd = request.form.get('password', '')
            user = USERS.get(email)
            if user and user['password'] == pwd:
                session['logged_in'] = True
                session['role'] = 'user'
                session['user_email'] = email
                session['user_name'] = user['name']
                return redirect(url_for('user_dashboard'))
            # Auto-register
            USERS[email] = {"password": pwd, "name": email.split('@')[0].title(), "role": "user"}
            session['logged_in'] = True
            session['role'] = 'user'
            session['user_email'] = email
            session['user_name'] = USERS[email]['name']
            return redirect(url_for('user_dashboard'))
    except Exception:
        return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/toggle_theme')
def toggle_theme():
    """Toggle dark/light theme via server session."""
    current = session.get('theme', 'light')
    session['theme'] = 'dark' if current == 'light' else 'light'
    return redirect(request.referrer or url_for('index'))

# ============================================================
# PUBLIC ROUTES
# ============================================================

@app.route('/')
def index():
    return render_template('index.html', cities=CITIES, routes=ROUTES)

@app.route('/routes')
def routes_page():
    """Dedicated routes page with all Tamil Nadu routes."""
    return render_template('routes.html', routes=ROUTES, cities=CITIES)

@app.route('/select_route', methods=['POST'])
def select_route():
    """Handle Book Now from route cards — store route in session, redirect to search."""
    try:
        from_city = request.form.get('from_city')
        to_city = request.form.get('to_city')
        today = datetime.now().strftime("%Y-%m-%d")

        session['query'] = {'from': from_city, 'to': to_city, 'date': today, 'passengers': '1'}
        buses = generate_buses(from_city, to_city, today)
        session['buses'] = buses
        return render_template('search.html', buses=buses, query=session['query'])
    except Exception:
        return redirect(url_for('index'))

@app.route('/search', methods=['POST'])
def search():
    """Search buses from homepage form."""
    try:
        from_city = request.form.get('from_city')
        to_city = request.form.get('to_city')
        date = request.form.get('travel_date')
        passengers = request.form.get('passengers', '1')

        if not all([from_city, to_city, date]):
            return render_template('index.html', cities=CITIES, routes=ROUTES,
                                   error="Please fill all search fields.")

        session['query'] = {'from': from_city, 'to': to_city, 'date': date, 'passengers': passengers}
        buses = generate_buses(from_city, to_city, date)
        session['buses'] = buses
        return render_template('search.html', buses=buses, query=session['query'])
    except Exception:
        return redirect(url_for('index'))

@app.route('/seats/<int:bus_id>')
def seats(bus_id):
    """Seat selection page."""
    try:
        selected_bus = None
        for b in session.get('buses', []):
            if b['id'] == bus_id:
                selected_bus = b
                break
        if not selected_bus:
            return redirect(url_for('index'))

        session['selected_bus'] = selected_bus
        booked = get_booked_seat_numbers(
            selected_bus['name'],
            session.get('query', {}).get('date', '')
        )
        return render_template('seats.html', bus=selected_bus, booked_seats=booked)
    except Exception:
        return redirect(url_for('index'))

@app.route('/passenger', methods=['POST'])
def passenger():
    """Collect selected seats, show passenger form."""
    try:
        selected_seats = request.form.getlist('selected_seats')
        if not selected_seats:
            # Re-render seats page with error
            bus = session.get('selected_bus')
            if bus:
                booked = get_booked_seat_numbers(bus['name'], session.get('query', {}).get('date', ''))
                return render_template('seats.html', bus=bus, booked_seats=booked,
                                       error="Please select at least one seat.")
            return redirect(url_for('index'))

        session['selected_seats'] = selected_seats
        session['total_fare'] = len(selected_seats) * session['selected_bus']['price']
        return render_template('passenger.html', num=len(selected_seats))
    except Exception:
        return redirect(url_for('index'))

@app.route('/summary', methods=['POST'])
def summary():
    """Review booking before confirmation."""
    try:
        name = request.form.get('name_0', '').strip()
        age = request.form.get('age_0', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()

        if not name or not age or not phone:
            return render_template('passenger.html', num=len(session.get('selected_seats', [1])),
                                   error="Please fill all required fields.")

        session['lead_passenger'] = name
        session['phone'] = phone
        return render_template('summary.html',
                               bus=session['selected_bus'],
                               seats=session['selected_seats'],
                               name=name,
                               total=session['total_fare'])
    except Exception:
        return redirect(url_for('index'))

@app.route('/confirm_booking', methods=['POST'])
def confirm_booking():
    """Create booking and redirect to ticket."""
    try:
        booking_id = "BK" + str(random.randint(10000, 99999))
        booking = {
            "id": booking_id,
            "bus_name": session['selected_bus']['name'],
            "from": session['query']['from'],
            "to": session['query']['to'],
            "date": session['query']['date'],
            "seats": session['selected_seats'],
            "passenger": session['lead_passenger'],
            "phone": session.get('phone', ''),
            "fare": session['total_fare'],
            "status": "confirmed",
            "booked_by": session.get('user_email', 'guest'),
            "booked_at": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        }
        BOOKINGS[booking_id] = booking
        return redirect(url_for('ticket', booking_id=booking_id))
    except Exception:
        return redirect(url_for('index'))

@app.route('/ticket/<booking_id>')
def ticket(booking_id):
    """Display generated ticket."""
    try:
        booking = BOOKINGS.get(booking_id)
        if not booking:
            return render_template('index.html', cities=CITIES, routes=ROUTES,
                                   error="Booking not found.")
        return render_template('ticket.html',
                               booking_id=booking_id,
                               bus=session.get('selected_bus', {}),
                               seats=booking['seats'],
                               name=booking['passenger'],
                               query=session.get('query', {}))
    except Exception:
        return redirect(url_for('index'))

# ============================================================
# USER DASHBOARD
# ============================================================

@app.route('/user/dashboard')
def user_dashboard():
    if session.get('role') != 'user':
        return redirect(url_for('index'))
    email = session.get('user_email', '')
    my = [b for b in BOOKINGS.values() if b.get('booked_by') == email]
    return render_template('user_dashboard.html', bookings=my)

@app.route('/cancel_booking', methods=['POST'])
def cancel_booking():
    """Cancel a booking (user or admin)."""
    try:
        bid = request.form.get('booking_id', '')
        booking = BOOKINGS.get(bid)
        if booking:
            role = session.get('role', '')
            # User can cancel own, admin can cancel any
            if role == 'admin' or booking.get('booked_by') == session.get('user_email'):
                booking['status'] = 'cancelled'

        if session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('user_dashboard'))
    except Exception:
        return redirect(url_for('index'))

# ============================================================
# ADMIN DASHBOARD
# ============================================================

@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
    all_bookings = list(BOOKINGS.values())
    stats = {
        "total_bookings": len([b for b in all_bookings if b['status'] == 'confirmed']),
        "total_revenue": sum(b['fare'] for b in all_bookings if b['status'] == 'confirmed'),
        "cancelled": len([b for b in all_bookings if b['status'] == 'cancelled']),
        "total_routes": len(ROUTES),
    }
    return render_template('admin_dashboard.html', bookings=all_bookings, stats=stats)

# ============================================================
# OWNER DASHBOARD
# ============================================================

@app.route('/owner/dashboard')
def owner_dashboard():
    if session.get('role') != 'owner':
        return redirect(url_for('index'))
    oid = session.get('owner_id', '')
    my_buses = [ob for ob in OWNER_BUSES if ob.get('owner_id') == oid]
    my_bookings = [b for b in BOOKINGS.values()
                   if b['status'] == 'confirmed' and
                   any(ob['name'] == b['bus_name'] for ob in OWNER_BUSES if ob.get('owner_id') == oid)]
    return render_template('owner_dashboard.html',
                           buses=my_buses, bookings=my_bookings,
                           cities=CITIES, owner=OWNERS.get(oid, {}))

@app.route('/owner/add-bus', methods=['POST'])
def owner_add_bus():
    if session.get('role') != 'owner':
        return redirect(url_for('index'))
    try:
        bus = {
            "name": request.form.get('bus_name', 'New Bus'),
            "from": request.form.get('from_city'),
            "to": request.form.get('to_city'),
            "departure": request.form.get('departure', '08:00'),
            "price": int(request.form.get('price', 500)),
            "capacity": int(request.form.get('capacity', 40)),
            "type": request.form.get('bus_type', 'AC Seater'),
            "owner_id": session.get('owner_id'),
            "paused": False,
        }
        OWNER_BUSES.append(bus)
    except Exception:
        pass
    return redirect(url_for('owner_dashboard'))

@app.route('/owner/pause/<int:bus_idx>')
def owner_pause(bus_idx):
    if session.get('role') != 'owner':
        return redirect(url_for('index'))
    oid = session.get('owner_id', '')
    my_buses = [ob for ob in OWNER_BUSES if ob.get('owner_id') == oid]
    if 0 <= bus_idx < len(my_buses):
        my_buses[bus_idx]['paused'] = not my_buses[bus_idx].get('paused', False)
    return redirect(url_for('owner_dashboard'))

# ============================================================
# RUN
# ============================================================

if __name__ == '__main__':
    print("\n🚌 Starting SwiftBus Reservation System...")
    print("   Running on http://127.0.0.1:5000\n")
    app.run(debug=True, port=5000)
