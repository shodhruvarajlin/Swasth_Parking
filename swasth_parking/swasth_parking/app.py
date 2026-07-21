from flask import Flask, redirect, render_template, request, session, url_for, flash
import mysql.connector, random, string, os, csv
import subprocess
import socket
from datetime import datetime

app = Flask(__name__)
app.secret_key = "Qazwsx@123"
# 1. Define the function first
def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='',
        database='smartparking_2025'
    )

link = mysql.connector.connect(
    host='localhost',
    user='root',
    password='',
    database='smartparking_2025'
)


@app.after_request
def add_header(response):
    response.cache_control.no_store = True
    return response


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user' in session:
        return redirect(url_for('upload'))

    if request.method == "GET":
        return render_template('login.html')

    else:
        cursor = link.cursor()
        try:
            email = request.form["email"]
            password = request.form["password"]
            cursor.execute(
                "SELECT * FROM smartparking_2025_user WHERE email = '" + email + "' AND password = '" + password + "'")
            user = cursor.fetchone()
            if user:
                session['user'] = user[3]
                session['username'] = user[2]
                return redirect(url_for('upload'))
            else:
                return render_template('login.html', error='Invalid email or password')

        except Exception as e:
            error = e
            return render_template('login.html', error=error)

        finally:
            cursor.close()


@app.route('/alogin', methods=['GET', 'POST'])
def alogin():
    if 'admin' in session:
        return redirect(url_for('addspace'))

    if request.method == "GET":
        return render_template('alogin.html')

    else:
        cursor = link.cursor()
        try:
            email = request.form["email"]
            password = request.form["password"]

            if email == "admin@admin.com" and password == "admin":
                session['admin'] = "admin@admin.com"
                session['adminname'] = "admin"
                return redirect(url_for('addspace'))

            else:
                return render_template('alogin.html', error='Invalid email or password')

        except Exception as e:
            error = e
            return render_template('alogin.html', error=error)

        finally:
            cursor.close()


@app.route('/addspace')
def addspace():
    if 'admin' not in session:
        return redirect(url_for('alogin'))

    return render_template('addspace.html')


@app.route('/savespace', methods=['POST'])
def savespace():
    if 'admin' not in session:
        return redirect(url_for('alogin'))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        stype = request.form.get("type")
        size = request.form.get("size")
        slotno = request.form.get("slotno")
        location = request.form.get("location")
        duration = request.form.get("duration")
        starttime = request.form.get("starttime", "")
        endtime = request.form.get("endtime", "")

        image = request.files.get("image")
        filename = image.filename if image else ""

        uid = 'uid_' + ''.join(random.choices(string.ascii_letters + string.digits, k=10))

        # --- UPDATED LOGIC ---
        # Instead of checking just slotno, we check BOTH slotno and location
        cursor.execute("SELECT * FROM smartparking_2025_spaces WHERE slotno = %s AND location = %s", (slotno, location))

        if cursor.fetchone():
            flash('exists')  # Now "exists" only triggers if both match
            return redirect(url_for('addspace'))

        sql = """INSERT INTO smartparking_2025_spaces 
                 (uid, type, size, slotno, duration, starttime, endtime, location, image) 
                 VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
        cursor.execute(sql, (uid, stype, size, slotno, duration, starttime, endtime, location, filename))
        conn.commit()

        if image:
            filepath = os.path.join(app.root_path, 'static', 'docs', filename)
            image.save(filepath)

        flash('success')
        return redirect(url_for('addspace'))

    except Exception as e:
        return f"Error: {str(e)}"
    finally:
        cursor.close()
        conn.close()

@app.route('/allspaces', methods=['GET', 'POST'])
def allspaces():
    if 'admin' not in session:
        return redirect(url_for('alogin'))

    cursor = link.cursor()
    try:
        cursor.execute(
            "SELECT s.*, COALESCE(AVG(b.rating), 0) AS avg_rating FROM smartparking_2025_spaces s LEFT JOIN smartparking_2025_booking b ON s.uid = b.space GROUP BY s.uid;")
        data = cursor.fetchall()
        cursor.execute("SHOW COLUMNS FROM smartparking_2025_spaces")
        columns = [column[0] for column in cursor.fetchall()]
        link.commit()
        return render_template('allspaces.html', data=data, columns=columns)

    except Exception as e:
        error = e
        return render_template('error.html', error=error)

    finally:
        cursor.close()




@app.route('/deletespace', methods=['POST'])
def deletespace():
    if 'admin' not in session:
        return redirect(url_for('alogin'))

    cursor = link.cursor()
    try:
        uid = request.form["butdel"]
        query = "delete from smartparking_2025_spaces where uid = '" + uid + "'"
        cursor.execute(query)

        link.commit()
        flash('success')
        return redirect(url_for('allspaces'))

    except Exception as e:
        error = e
        return render_template('error.html', error=error)

    finally:
        cursor.close()


@app.route('/allbookings', methods=['GET', 'POST'])
def allbookings():
    if 'admin' not in session:
        return redirect(url_for('alogin'))

    cursor = link.cursor()
    try:
        cursor.execute("SELECT * FROM smartparking_2025_booking")
        data = cursor.fetchall()
        cursor.execute("SHOW COLUMNS FROM smartparking_2025_booking")
        columns = [column[0] for column in cursor.fetchall()]
        link.commit()
        return render_template('allbookings.html', data=data, columns=columns)

    except Exception as e:
        error = e
        return render_template('error.html', error=error)

    finally:
        cursor.close()


@app.route('/admindetails', methods=['GET', 'POST'])
def admindetails():
    if 'admin' not in session:
        return redirect(url_for('alogin'))

    uid = request.args.get('details')

    if uid:
        cursor = link.cursor()

        try:
            querycheck = f"SELECT * FROM smartparking_2025_transactions WHERE spaceid = '{uid}'"
            print(querycheck)
            cursor.execute(querycheck)
            data = cursor.fetchall()
            if not data:
                return redirect(url_for('allbookings'))
            else:
                return render_template('admindetails.html', data=data)

        except Exception as e:
            error = e
            return render_template('error.html', error=error)

        finally:
            cursor.close()

    else:
        return redirect(url_for('allbookings'))


@app.route('/allusers', methods=['GET', 'POST'])
def allusers():
    if 'admin' not in session:
        return redirect(url_for('alogin'))

    cursor = link.cursor()
    try:
        cursor.execute("SELECT * FROM smartparking_2025_users limit 1000")
        data = cursor.fetchall()
        cursor.execute("SHOW COLUMNS FROM smartparking_2025_users")
        columns = [column[0] for column in cursor.fetchall()]
        link.commit()
        return render_template('allusers.html', data=data, columns=columns)

    except Exception as e:
        error = e
        return render_template('error.html', error=error)

    finally:
        cursor.close()


@app.route('/searchuser', methods=['GET', 'POST'])
def searchuser():
    # Fix: Check for 'admin' session instead of 'user'
    if 'admin' not in session:
        return redirect(url_for('alogun')) # Redirect to admin login if not logged in

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    users = []
    search_query = ""

    if request.method == 'POST':
        search_query = request.form.get('search_query', '')
        # Search by Name, Email, or Phone
        sql = "SELECT * FROM smartparking_2025_users WHERE name LIKE %s OR email LIKE %s OR phone LIKE %s"
        cursor.execute(sql, (f"%{search_query}%", f"%{search_query}%", f"%{search_query}%"))
        users = cursor.fetchall()
    else:
        # Show all users by default when the page first loads
        cursor.execute("SELECT * FROM smartparking_2025_users")
        users = cursor.fetchall()

    conn.close()
    return render_template('searchuser.html', users=users, search_query=search_query)

@app.route('/alogout')
def alogout():
    session.pop('admin', None)
    session.pop('adminname', None)
    return redirect(url_for('alogin'))


@app.route('/ulogin', methods=['GET', 'POST'])
def ulogin():
    if 'user' in session:
        return redirect(url_for('spaces'))

    if request.method == "GET":
        return render_template('ulogin.html')

    else:
        cursor = link.cursor()
        try:
            email = request.form["email"]
            password = request.form["password"]

            cursor.execute(
                "SELECT * FROM smartparking_2025_users WHERE email = '" + email + "' AND password = '" + password + "'")
            user = cursor.fetchone()

            if user:
                session['user'] = user[3]
                session['username'] = user[2]
                session['userphone'] = user[5]
                session['usertype'] = user[6]
                session['usernumber'] = user[7]
                return redirect(url_for('spaces'))

            else:
                return render_template('ulogin.html', error='Invalid email or password')

        except Exception as e:
            error = e
            return render_template('ulogin.html', error=error)

        finally:
            cursor.close()


@app.route('/uregister', methods=['GET', 'POST'])
def uregister():
    if 'user' in session:
        return redirect(url_for('spaces'))

    if request.method == "GET":
        return render_template('uregister.html')

    else:
        cursor = link.cursor()
        try:
            name = request.form["name"]
            email = request.form["email"]
            password = request.form["password"]
            phone = request.form["phone"]
            type = request.form["type"]
            number = request.form["vhnodlno"]

            uid = 'uid_' + ''.join(random.choices(string.ascii_letters + string.digits, k=10))
            cursor.execute("SELECT * FROM smartparking_2025_users WHERE email = '" + email + "'")
            coordinator = cursor.fetchone()

            if coordinator:
                return render_template('uregister.html', exists='User already exists')

            else:
                cursor.execute(
                    "INSERT INTO smartparking_2025_users (uid,name,email,password,phone,type,number) VALUES ('" + uid + "','" + name + "','" + email + "','" + password + "','" + phone + "','" + type + "','" + number + "')")
                link.commit()
                return render_template('uregister.html', success='Registration successful')

        except Exception as e:
            error = e
            return render_template('uregister.html', error=error)

        finally:
            cursor.close()


@app.route('/spaces', methods=['GET', 'POST'])
def spaces():
    if 'user' not in session:
        return redirect(url_for('ulogin'))

    # Use the connection function we defined earlier
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        current_time = datetime.now().strftime('%H:%M')

        # This query does 3 things:
        # 1. Calculates average rating.
        # 2. Filters by current time/24h availability.
        # 3. EXCLUDES any space that currently has a status of 'parked' in the booking table.
        query = f"""
            SELECT s.*, COALESCE(AVG(b.rating), 0) AS avg_rating 
            FROM smartparking_2025_spaces s 
            LEFT JOIN smartparking_2025_booking b ON s.uid = b.space 
            WHERE (('{current_time}' BETWEEN s.starttime AND s.endtime) OR s.duration = '24')
            AND s.uid NOT IN (
                SELECT space FROM smartparking_2025_booking WHERE status = 'parked'
            )
            GROUP BY s.uid
        """

        cursor.execute(query)
        data = cursor.fetchall()

        # Get column names for the template
        cursor.execute("SHOW COLUMNS FROM smartparking_2025_spaces")
        columns = [column[0] for column in cursor.fetchall()]
        columns.append("avg_rating")

        # In this version, we don't need the 'isbooked' loop anymore
        # because only available (not booked) slots will even show up in 'data'.

        return render_template('spaces.html', data=data, columns=columns)

    except Exception as e:
        return render_template('error.html', error=str(e))

    finally:
        cursor.close()
        conn.close()


@app.route('/bookspace', methods=['GET', 'POST'])
def bookspace():
    if 'user' not in session:
        return redirect(url_for('ulogin'))

    uid = request.args.get('butbook')
    if uid:
        conn = get_db_connection()  # Calling the defined function
        cursor = conn.cursor()
        try:
            # Check if already parked
            cursor.execute(
                "SELECT * FROM smartparking_2025_booking WHERE space = %s AND user = %s AND status = 'parked'",
                (uid, session['user']))
            if cursor.fetchone():
                return redirect(url_for('spaces'))

            # Fetch space details
            cursor.execute("SELECT * FROM smartparking_2025_spaces WHERE uid = %s", (uid,))
            data = cursor.fetchall()
            return render_template('bookspace.html', data=data)
        finally:
            cursor.close()
            conn.close()
    return redirect(url_for('spaces'))


@app.route('/savebooking', methods=['POST'])
def savebooking():
    if 'user' not in session:
        return redirect(url_for('ulogin'))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Using .get("key", "default_value") prevents the NULL error
        spaceid = request.form.get("spaceid")
        v_type = request.form.get("type")
        size = request.form.get("size")

        # If 'duration' is missing from the form, it will now default to '1'
        duration = request.form.get("duration", "1")

        number = request.form.get("number")
        starttime = datetime.now().strftime('%H:%M')
        uid = 'uid_' + ''.join(random.choices(string.ascii_letters + string.digits, k=10))

        query = """INSERT INTO smartparking_2025_booking 
                   (uid, username, user, type, size, duration, numbertype, number, space, status, starttime, payment) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'parked', %s, 'pending')"""

        cursor.execute(query, (uid, session['username'], session['user'], v_type, size, duration,
                               session['usertype'], number, spaceid, starttime))
        conn.commit()
        flash('success')
        return redirect(url_for('spaces'))
    except Exception as e:
        return f"Database Error: {str(e)}"
    finally:
        cursor.close()
        conn.close()

@app.route('/bookings', methods=['GET', 'POST'])
def bookings():
    if 'user' not in session:
        return redirect(url_for('ulogin'))

    cursor = link.cursor()
    try:
        cursor.execute("SELECT * FROM smartparking_2025_booking where user = '" + session['user'] + "'")
        data = cursor.fetchall()
        cursor.execute("SHOW COLUMNS FROM smartparking_2025_booking")
        columns = [column[0] for column in cursor.fetchall()]
        link.commit()
        return render_template('bookings.html', data=data, columns=columns)

    except Exception as e:
        error = e
        return render_template('error.html', error=error)

    finally:
        cursor.close()


@app.route('/userdetails', methods=['GET', 'POST'])
def userdetails():
    if 'user' not in session:
        return redirect(url_for('ulogin'))

    uid = request.args.get('details')

    if uid:
        cursor = link.cursor()

        try:
            querycheck = f"SELECT * FROM smartparking_2025_transactions WHERE spaceid = '{uid}'"
            print(querycheck)
            cursor.execute(querycheck)
            data = cursor.fetchall()
            if not data:
                return redirect(url_for('bookings'))
            else:
                return render_template('userdetails.html', data=data)

        except Exception as e:
            error = e
            return render_template('error.html', error=error)

        finally:
            cursor.close()

    else:
        return redirect(url_for('bookings'))


@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user' not in session:
        return redirect(url_for('ulogin'))

    uid = request.args.get('butexit')
    if not uid:
        return redirect(url_for('bookings'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM smartparking_2025_booking WHERE uid = %s", (uid,))
        data = cursor.fetchone()

        if data:
            nowtime = datetime.now()
            endtime = nowtime.strftime('%H:%M')

            # Convert the starttime string from DB back to a datetime object
            starttime_str = data['starttime'].strip()
            starttime_obj = datetime.strptime(starttime_str, '%H:%M')

            # Synchronize dates to calculate the difference correctly
            starttime_today = starttime_obj.replace(year=nowtime.year, month=nowtime.month, day=nowtime.day)

            # Calculate total minutes
            duration_diff = nowtime - starttime_today
            totalminutes = max(1, duration_diff.seconds // 60)  # Ensure at least 1 minute

            # PRICING LOGIC: 2 paisa per minute (0.02 Rupees)
            # Formula: Total = Minutes * 0.02
            rate_per_minute = 0.02
            result = round(totalminutes * rate_per_minute, 2)

            return render_template('checkout.html',
                                   starttime=data['starttime'],
                                   endtime=endtime,
                                   result=result,
                                   totalminutes=totalminutes,
                                   uid=uid)

        return redirect(url_for('bookings'))
    finally:
        cursor.close()
        conn.close()

@app.route('/savetransaction', methods=['POST'])
def savetransaction():
    if 'user' not in session:
        return redirect(url_for('ulogin'))

    cursor = link.cursor()
    try:
        uid = request.form["uid"]
        user = session['user']
        username = session['username']
        totalamount = request.form["totalamount"]
        totalminutes = request.form["totalminutes"]
        endtime = request.form["endtime"]
        nameoncard = request.form["nameoncard"]
        cardnumber = request.form["cardnumber"]
        cvvcvc = request.form["cvvcvc"]
        expiration = request.form["expiration"]
        rating = request.form["totalrating"] if request.form["totalrating"] else 0

        cursor.execute(
            "update smartparking_2025_booking set status = 'exited', endtime = '" + endtime + "', time = '" + totalminutes + "', total = '" + totalamount + "', payment = 'completed', rating = '" + rating + "' where uid = '" + uid + "'")

        uid2 = 'uid_' + ''.join(random.choices(string.ascii_letters + string.digits, k=10))

        cursor.execute(
            "INSERT INTO smartparking_2025_transactions (uid,spaceid,user,username,totalminutes,totalamount,nameoncard,cardnumber,cvvcvc,expiration) VALUES ('" + uid2 + "','" + uid + "','" + user + "','" + username + "','" + totalminutes + "','" + totalamount + "','" + nameoncard + "','" + cardnumber + "','" + cvvcvc + "','" + expiration + "')")
        link.commit()

        flash('success')
        return redirect(url_for('bookings'))

    except Exception as e:
        error = e
        return render_template('error.html', error=error)

    finally:
        cursor.close()


@app.route('/profile', methods=['POST', 'GET'])
def profile():
    if 'user' not in session:
        return redirect(url_for('ulogin'))

    if request.method == "GET":

        cursor = link.cursor()
        try:
            user = session['user']
            cursor.execute("select * from smartparking_2025_users where email = '" + user + "'")
            data = cursor.fetchall()

            cursor.execute("SHOW COLUMNS FROM smartparking_2025_users")
            columns = [column[0] for column in cursor.fetchall()]
            link.commit()
            return render_template('profile.html', data=data, columns=columns)

        except Exception as e:
            error = e
            return render_template('error.html', error=error)

        finally:
            cursor.close()

    else:

        cursor = link.cursor()
        try:
            name = request.form["name"]
            password = request.form["password"]
            phone = request.form["phone"]
            user = session['user']

            if request.files["image"]:
                image = request.files["image"]
                imagepath = os.path.join(os.path.dirname(os.path.abspath(__file__)) + '\\static\\docs', image.filename)
                image.save(imagepath)
                cursor.execute(
                    "update smartparking_2025_users set name = '" + name + "', phone = '" + phone + "', password = '" + password + "', image = '" + image.filename + "' where email = '" + user + "'")
                session['userimage'] = image.filename

            else:
                cursor.execute(
                    "update smartparking_2025_users set name = '" + name + "', phone = '" + phone + "', password = '" + password + "' where email = '" + user + "'")
                session['username'] = name
                session['userphone'] = phone

            cursor.execute("select * from smartparking_2025_users where email = '" + user + "'")
            data = cursor.fetchall()

            cursor.execute("SHOW COLUMNS FROM smartparking_2025_users")
            columns = [column[0] for column in cursor.fetchall()]
            link.commit()
            return render_template('profile.html', data=data, columns=columns, success='Profile Updated Successfully')

        except Exception as e:
            error = e
            return render_template('error.html', error=error)

        finally:
            cursor.close()


@app.route('/ulogout')
def ulogout():
    session.pop('user', None)
    session.pop('username', None)
    session.pop('userphone', None)
    session.pop('usertype', None)
    session.pop('usernumber', None)
    session.pop('userimage', None)
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True)