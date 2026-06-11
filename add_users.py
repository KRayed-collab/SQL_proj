# add_users.py
import mysql.connector
import bcrypt
from db_config import DB_CONFIG, DB_NAME

# --- The 4 new users you provided ---
new_users = [
    {
        'role': 'student',
        'email': 'khan.rayed@vit.edu.in',
        'password': 'rayed123',
        'full_name': 'Khan Rayed',
        'roll_number': '24102B0001',
        'semester': 3,
        'degree': 'Computer Science'
    },
    {
        'role': 'student',
        'email': 'abaan.mahaishker@vit.edu.in',
        'password': 'abaan123',
        'full_name': 'Abaan Mahaishker',
        'roll_number': '24102B0010',
        'semester': 1,
        'degree': 'Information Technology'
    },
    {
        'role': 'student',
        'email': 'Arjun.Kumar@vit.edu.in',
        'password': 'arjun123',
        'full_name': 'Arjun Kumar Yadav',
        'roll_number': '24102B0013',
        'semester': 2,
        'degree': 'Computer Science'
    },
    {
        'role': 'student',
        'email': 'mustafa.sheikh@vit.edu.in',
        'password': 'mustafa123',
        'full_name': 'Mustafa',
        'roll_number': '24102A0006',
        'semester': 4,
        'degree': 'Computer Science'
    }
]

def add_users_to_db():
    """Connects to the database and inserts the new users."""
    try:
        conn = mysql.connector.connect(database=DB_NAME, **DB_CONFIG)
        cursor = conn.cursor()
        print("Successfully connected to the database.")

        for user_data in new_users:
            email = user_data['email']
            # Check if user already exists
            cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                print(f"User with email '{email}' already exists. Skipping.")
                continue

            # Hash the password for secure storage
            password = user_data['password'].encode('utf-8')
            hashed_password = bcrypt.hashpw(password, bcrypt.gensalt())
            
            # Insert into the 'users' table
            user_insert_query = "INSERT INTO users (email, password, role) VALUES (%s, %s, %s)"
            cursor.execute(user_insert_query, (email, hashed_password, user_data['role']))
            
            # Get the new user_id
            user_id = cursor.lastrowid
            
            # Insert into the 'students' table
            student_insert_query = """
                INSERT INTO students (user_id, name, roll_number, semester, degree) 
                VALUES (%s, %s, %s, %s, %s)
            """
            student_info = (
                user_id,
                user_data['full_name'],
                user_data['roll_number'],
                user_data['semester'],
                user_data['degree']
            )
            cursor.execute(student_insert_query, student_info)
            print(f"Successfully added student: {user_data['full_name']} ({email})")

        conn.commit()

    except mysql.connector.Error as err:
        print(f"Database Error: {err}")
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()
            print("Database connection closed.")

if __name__ == '__main__':
    add_users_to_db()