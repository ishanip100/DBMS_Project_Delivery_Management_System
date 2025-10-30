from flask import Flask, render_template, request, redirect
from config import get_db_connection

app = Flask(__name__)

# Home Page: All Packages
@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Join packages with deliveries and deliverypartners to get all details
    cursor.execute("""
    SELECT 
        p.package_id,
        c.name AS customer_name,
        p.source,
        p.destination,
        p.status,
        d.delivery_id,
        COALESCE(d.delivery_status, 'Pending') AS delivery_status,
        COALESCE(dp.name, 'Not Assigned') AS partner_name
    FROM packages p
    JOIN customers c ON p.customer_id = c.customer_id
    LEFT JOIN deliveries d ON p.package_id = d.package_id
    LEFT JOIN deliverypartners dp ON d.partner_id = dp.partner_id
""")
    
    packages = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('index.html', packages=packages)

# Add Customer
@app.route('/add_customer', methods=['GET','POST'])
def add_customer():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO customers (name,email,phone) VALUES (%s,%s,%s)", (name,email,phone))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect('/')
    return render_template('add_customer.html')

# Add Package
@app.route('/add_package', methods=['GET', 'POST'])
def add_package():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT customer_id, name FROM customers")
    customers = cursor.fetchall()

    if request.method == 'POST':
        customer_id = request.form['customer_id']
        weight = request.form['weight']
        source = request.form['source']
        destination = request.form['destination']

        # 1️⃣ Insert the new package
        cursor.execute("""
            INSERT INTO packages (customer_id, weight, source, destination)
            VALUES (%s, %s, %s, %s)
        """, (customer_id, weight, source, destination))

        # 2️⃣ Auto-insert route if not already present
        cursor.execute("""
            INSERT INTO route (source, destination)
            SELECT %s, %s
            WHERE NOT EXISTS (
                SELECT 1 FROM route WHERE source = %s AND destination = %s
            )
        """, (source, destination, source, destination))

        # 3️⃣ Commit both inserts
        conn.commit()

        cursor.close()
        conn.close()
        return redirect('/')

    cursor.close()
    conn.close()
    return render_template('add_package.html', customers=customers)

    

# Add Partner
@app.route('/add_partner', methods=['GET','POST'])
def add_partner():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        vehicle_no = request.form['vehicle_no']
        rating = request.form['rating']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO deliverypartners (name,phone,vehicle_no,rating) VALUES (%s,%s,%s,%s)",
                       (name,phone,vehicle_no,rating))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect('/')
    return render_template('add_partner.html')

@app.route('/assign_delivery', methods=['GET', 'POST'])
def assign_delivery():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch packages
    cursor.execute("SELECT package_id, source, destination FROM packages WHERE status = 'Pending'")
    packages = cursor.fetchall()

    # Fetch partners
    cursor.execute("SELECT partner_id, name FROM deliverypartners")
    partners = cursor.fetchall()

    # Fetch routes
    cursor.execute("SELECT route_id, source, destination FROM route")
    routes = cursor.fetchall()

    if request.method == 'POST':
        package_id = request.form['package_id']
        partner_id = request.form['partner_id']
        route_id = request.form['route_id']

        # 1️⃣ Create the delivery record and set to In Transit
        cursor.execute("""
            INSERT INTO deliveries (package_id, partner_id, route_id, delivery_status, dispatch_time)
            VALUES (%s, %s, %s, 'In Transit', NOW())
        """, (package_id, partner_id, route_id))

        # 2️⃣ Update the corresponding package’s status
        cursor.execute("""
            UPDATE packages
            SET status = 'In Transit'
            WHERE package_id = %s
        """, (package_id,))

        conn.commit()
        cursor.close()
        conn.close()
        return redirect('/')

    cursor.close()
    conn.close()
    return render_template('assign_delivery.html', packages=packages, partners=partners, routes=routes)

@app.route('/analytics')
def analytics():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT dp.name AS partner,
               COUNT(d.delivery_id) AS total_deliveries,
               AVG(TIMESTAMPDIFF(HOUR, d.dispatch_time, d.delivery_time)) AS avg_hours
        FROM deliveries d
        JOIN deliverypartners dp ON d.partner_id = dp.partner_id
        JOIN packages p ON d.package_id = p.package_id
        WHERE p.status = 'Delivered'
          AND d.dispatch_time IS NOT NULL
          AND d.delivery_time IS NOT NULL
        GROUP BY dp.partner_id
    """)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('analytics.html', data=data)



@app.route('/mark_delivered/<int:delivery_id>')
def mark_delivered(delivery_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1️⃣ Update delivery status and delivery time
    cursor.execute("""
        UPDATE deliveries
        SET delivery_status = 'Delivered', delivery_time = NOW()
        WHERE delivery_id = %s
    """, (delivery_id,))

    # 2️⃣ Update corresponding package status
    cursor.execute("""
        UPDATE packages p
        JOIN deliveries d ON p.package_id = d.package_id
        SET p.status = 'Delivered'
        WHERE d.delivery_id = %s
    """, (delivery_id,))

    conn.commit()
    cursor.close()
    conn.close()
    return redirect('/')


@app.route('/add_route', methods=['GET', 'POST'])
def add_route():
    if request.method == 'POST':
        source = request.form['source']
        destination = request.form['destination']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO route (source, destination) VALUES (%s, %s)", (source, destination))
        conn.commit()
        conn.close()
        return redirect('/assign_delivery')
    return render_template('add_route.html')



if __name__ == '__main__':
    app.run(debug=True)
