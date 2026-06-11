# setup_database.py
import mysql.connector
from mysql.connector import errorcode
from db_config import DB_CONFIG, DB_NAME
import bcrypt

def create_database():
    """Connects to MySQL and creates/rebuilds the entire database schema with specified user accounts."""
    try:
        cnx = mysql.connector.connect(
            user=DB_CONFIG['user'], password=DB_CONFIG['password'], host=DB_CONFIG['host']
        )
        cursor = cnx.cursor()
        
        cursor.execute(f"DROP DATABASE IF EXISTS {DB_NAME}")
        cursor.execute(f"CREATE DATABASE {DB_NAME} DEFAULT CHARACTER SET 'utf8'")
        cursor.execute(f"USE {DB_NAME}")
        print(f"Database '{DB_NAME}' created successfully.")

        # --- Table Schemas ---
        TABLES = {
            'users': "CREATE TABLE `users` (`user_id` INT AUTO_INCREMENT PRIMARY KEY, `email` VARCHAR(100) NOT NULL UNIQUE, `password` VARCHAR(255) NOT NULL, `role` ENUM('admin', 'student') NOT NULL) ENGINE=InnoDB",
            'students': "CREATE TABLE `students` (`student_id` INT AUTO_INCREMENT PRIMARY KEY, `user_id` INT NOT NULL UNIQUE, `name` VARCHAR(100) NOT NULL, `roll_number` VARCHAR(50), `semester` INT, `degree` VARCHAR(100), `total_credits` INT NOT NULL DEFAULT 0, FOREIGN KEY (`user_id`) REFERENCES `users`(`user_id`) ON DELETE CASCADE) ENGINE=InnoDB",
            'instructors': "CREATE TABLE `instructors` (`instructor_id` INT AUTO_INCREMENT PRIMARY KEY, `name` VARCHAR(100) NOT NULL, `email` VARCHAR(100) NOT NULL UNIQUE) ENGINE=InnoDB",
            'courses': "CREATE TABLE `courses` (`course_id` INT AUTO_INCREMENT PRIMARY KEY, `course_code` VARCHAR(20) NOT NULL UNIQUE, `course_name` VARCHAR(100) NOT NULL, `instructor_id` INT, `credits` INT NOT NULL DEFAULT 0, `category` ENUM('BSC', 'HSSM', 'MC-MDM', 'PC-PCC') NOT NULL, `semester` INT NOT NULL, FOREIGN KEY (`instructor_id`) REFERENCES `instructors`(`instructor_id`) ON DELETE SET NULL) ENGINE=InnoDB",
            'prerequisites': "CREATE TABLE `prerequisites` (`course_id` INT NOT NULL, `prerequisite_course_id` INT NOT NULL, PRIMARY KEY (`course_id`, `prerequisite_course_id`), FOREIGN KEY (`course_id`) REFERENCES `courses`(`course_id`) ON DELETE CASCADE, FOREIGN KEY (`prerequisite_course_id`) REFERENCES `courses`(`course_id`) ON DELETE CASCADE) ENGINE=InnoDB",
            'enrollments': "CREATE TABLE `enrollments` (`enrollment_id` INT AUTO_INCREMENT PRIMARY KEY, `student_id` INT NOT NULL, `course_id` INT NOT NULL, `status` ENUM('pending_approval', 'enrolled', 'passed', 'failed') NOT NULL DEFAULT 'pending_approval', FOREIGN KEY (`student_id`) REFERENCES `students`(`student_id`) ON DELETE CASCADE, FOREIGN KEY (`course_id`) REFERENCES `courses`(`course_id`) ON DELETE CASCADE, UNIQUE KEY (`student_id`, `course_id`)) ENGINE=InnoDB"
        }
        for name, ddl in TABLES.items():
            cursor.execute(ddl)
            print(f"Table '{name}' created.")

        print("\nPopulating database with user accounts and sample data...")
        
        # --- Default Admin ---
        admin_pass = bcrypt.hashpw(b'admin123', bcrypt.gensalt())
        cursor.execute("INSERT INTO users (email, password, role) VALUES ('admin@example.com', %s, 'admin')", (admin_pass,))

        # --- Your Requested Student Users ---
        students_to_add = [
            {'email': 'student@example.com', 'password': 'student123', 'full_name': 'Arjun Sharma', 'roll_number': 'S001', 'semester': 3, 'degree': 'Computer Science'},
            {'email': 'khan.rayed@vit.edu.in', 'password': 'rayed123', 'full_name': 'Khan Rayed', 'roll_number': '24102B0001', 'semester': 3, 'degree': 'Computer Science'},
            {'email': 'abaan.mahaishker@vit.edu.in', 'password': 'abaan123', 'full_name': 'Abaan Mahaishker', 'roll_number': '24102B0010', 'semester': 1, 'degree': 'Information Technology'},
            {'email': 'Arjun.Kumar@vit.edu.in', 'password': 'arjun123', 'full_name': 'Arjun Kumar Yadav', 'roll_number': '24102B0013', 'semester': 2, 'degree': 'Computer Science'},
            {'email': 'mustafa.sheikh@vit.edu.in', 'password': 'mustafa123', 'full_name': 'Mustafa', 'roll_number': '24102A0006', 'semester': 4, 'degree': 'Computer Science'}
        ]
        
        student_ids = {}
        for student in students_to_add:
            hashed_pass = bcrypt.hashpw(student['password'].encode('utf-8'), bcrypt.gensalt())
            cursor.execute("INSERT INTO users (email, password, role) VALUES (%s, %s, 'student')", (student['email'], hashed_pass))
            user_id = cursor.lastrowid
            cursor.execute("INSERT INTO students (user_id, name, roll_number, semester, degree) VALUES (%s, %s, %s, %s, %s)", 
                           (user_id, student['full_name'], student['roll_number'], student['semester'], student['degree']))
            student_ids[student['full_name']] = cursor.lastrowid
            print(f"Added student: {student['full_name']} ({student['email']})")

        # --- Sample Courses ---
        courses_to_add = [
            ('CS101', 'Intro to Programming', 3, 'BSC', 1), ('CS201', 'Data Structures', 4, 'PC-PCC', 2),
            ('CS301', 'Advanced Algorithms', 4, 'PC-PCC', 3), ('HM101', 'Communication Skills', 2, 'HSSM', 3)
        ]
        course_ids = {}
        for code, name, credits, category, sem in courses_to_add:
            cursor.execute("INSERT INTO courses (course_code, course_name, credits, category, semester) VALUES (%s, %s, %s, %s, %s)", (code, name, credits, category, sem))
            course_ids[code] = cursor.lastrowid

        # --- Sample Prerequisites and Enrollments ---
        cursor.execute("INSERT INTO prerequisites (course_id, prerequisite_course_id) VALUES (%s, %s)", (course_ids['CS301'], course_ids['CS201']))
        cursor.execute("INSERT INTO enrollments (student_id, course_id, status) VALUES (%s, %s, 'passed')", (student_ids['Arjun Sharma'], course_ids['CS101']))
        cursor.execute("INSERT INTO enrollments (student_id, course_id, status) VALUES (%s, %s, 'pending_approval')", (student_ids['Khan Rayed'], course_ids['CS301']))

        print("\nSample data populated successfully.")
        cnx.commit()
    except mysql.connector.Error as err:
        print(f"Error: {err}")
    finally:
        if 'cnx' in locals() and cnx.is_connected():
            cursor.close()
            cnx.close()

if __name__ == '__main__':
    create_database()