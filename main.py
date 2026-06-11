# main.py
import sys
import mysql.connector
from collections import defaultdict
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QLineEdit, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QComboBox, 
                             QMessageBox, QStackedWidget, QListWidget,
                             QFrame, QSpinBox, QDialog, QTextEdit)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt
from db_config import DB_CONFIG, DB_NAME
import bcrypt

# ===================================================================
# === STYLESHEET (Updated)
# ===================================================================
STYLESHEET = """
    QWidget { 
        font-family: 'Segoe UI', Arial, sans-serif; 
        font-size: 10pt; 
    }
    #nav_panel { 
        background-color: #0d2139; 
        max-width: 250px; 
        min-width: 200px;
    }
    #nav_title { 
        color: #ffffff; 
        font-size: 16pt; 
        font-weight: bold; 
        padding: 15px; 
    }
    /* UPDATED: Student sidebar info text is now black */
    #sidebar_info { 
        color: #000000; /* Black text */
        font-size: 10pt; 
        padding: 5px 15px; 
    }
    #nav_list { 
        background-color: #0d2139; 
        color: #ffffff; 
        border: none; 
        font-size: 11pt; 
        /* UPDATED: Removed scrollbar */
        overflow: hidden;
    }
    #nav_list::item { 
        padding: 12px 20px; 
    }
    #nav_list::item:selected, #nav_list::item:hover { 
        background-color: #1a3658; 
        border-left: 3px solid #3498db; 
    }
    #content_area, QDialog { 
        background-color: #f4f7fa; 
    }
    #page_title { 
        font-size: 20pt; 
        font-weight: bold; 
        color: #333; 
        padding-bottom: 10px; 
    }
    QFrame { 
        background-color: #ffffff; 
        border-radius: 8px; 
    }
    #logout_button {
        background-color: #7f8c8d;
        margin: 10px;
    }
    #logout_button:hover {
        background-color: #95a5a6;
    }
    QTableWidget { 
        background-color: #ffffff; 
        border: 1px solid #e0e0e0; 
        border-radius: 5px; 
        gridline-color: #f0f0f0; 
    }
    QHeaderView::section { 
        background-color: #f8f9fa; 
        border: none; 
        padding: 8px; 
        font-weight: bold; 
        border-bottom: 1px solid #e0e0e0; 
    }
    QPushButton { 
        background-color: #3498db; 
        color: white; 
        border: none; 
        padding: 10px 20px; 
        font-size: 10pt; 
        border-radius: 5px; 
        font-weight: bold; 
    }
    QPushButton:hover { 
        background-color: #2980b9; 
    }
    #delete_button, QPushButton[objectName="delete_button"] { 
        background-color: #e74c3c; 
    }
    #delete_button:hover, QPushButton[objectName="delete_button"]:hover { 
        background-color: #c0392b; 
    }
    QLineEdit, QComboBox, QSpinBox, QTextEdit { 
        border: 1px solid #cccccc; 
        padding: 8px; 
        border-radius: 4px; 
        background-color: #fdfdfd; 
    }
"""

# ===================================================================
# === LOGIN WINDOW & STUDENT DASHBOARD (No functional changes)
# ===================================================================
class LoginWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Course Management System - Login"); self.setGeometry(400, 200, 400, 500)
        self.user_id = None; self.user_role = None; self.setStyleSheet(STYLESHEET)
        main_layout = QVBoxLayout(self); main_layout.setAlignment(Qt.AlignCenter)
        login_frame = QFrame(); login_frame.setMaximumWidth(350)
        form_layout = QVBoxLayout(login_frame); form_layout.setContentsMargins(30, 30, 30, 30); form_layout.setSpacing(15)
        title = QLabel("Welcome Back!"); title.setObjectName("page_title"); title.setAlignment(Qt.AlignCenter); form_layout.addWidget(title)
        form_layout.addWidget(QLabel("Login as:"))
        self.role_combo = QComboBox(); self.role_combo.addItems(["Student", "Admin"]); form_layout.addWidget(self.role_combo)
        form_layout.addWidget(QLabel("Email:"))
        self.email_input = QLineEdit(); self.email_input.setPlaceholderText("user@example.com"); form_layout.addWidget(self.email_input)
        form_layout.addWidget(QLabel("Password:"))
        self.password_input = QLineEdit(); self.password_input.setPlaceholderText("Password"); self.password_input.setEchoMode(QLineEdit.Password); form_layout.addWidget(self.password_input)
        login_button = QPushButton("Login"); login_button.clicked.connect(self.handle_login); form_layout.addWidget(login_button)
        main_layout.addWidget(login_frame)
    def handle_login(self):
        email, password, role = self.email_input.text(), self.password_input.text().encode('utf-8'), self.role_combo.currentText().lower()
        if not email or not password: QMessageBox.warning(self, "Error", "Please enter both email and password."); return
        try:
            conn = mysql.connector.connect(database=DB_NAME, **DB_CONFIG)
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT user_id, password, role FROM users WHERE email = %s AND role = %s", (email, role))
            user = cursor.fetchone()
            if user and bcrypt.checkpw(password, user['password'].encode('utf-8')): self.user_id, self.user_role = user['user_id'], user['role']; self.accept()
            else: QMessageBox.warning(self, "Login Failed", "Invalid credentials or role.")
        except mysql.connector.Error as err: QMessageBox.critical(self, "Database Error", str(err))
        finally:
            if 'conn' in locals() and conn.is_connected(): cursor.close(); conn.close()

class StudentDashboard(QWidget):
    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id
        self.logout_triggered = False
        self.db_connection = mysql.connector.connect(database=DB_NAME, **DB_CONFIG)
        self.student_info = self.fetch_student_data()
        if not self.student_info: QMessageBox.critical(self, "Error", "Could not retrieve student data."); return
        self.student_id = self.student_info['student_id']
        self.init_ui()
        self.apply_stylesheet()
        self.load_available_courses()
        self.load_my_enrollments()
    def execute_query(self, query, params=None, fetch=None):
        if not self.db_connection.is_connected(): self.db_connection.connect()
        cursor = self.db_connection.cursor(dictionary=True)
        try:
            cursor.execute(query, params or ())
            if fetch == 'one': return cursor.fetchone()
            if fetch == 'all': return cursor.fetchall()
            self.db_connection.commit()
        except mysql.connector.Error as err: QMessageBox.critical(self, "Database Error", str(err))
        finally: cursor.close()
    def fetch_student_data(self): return self.execute_query("SELECT * FROM students WHERE user_id = %s", (self.user_id,), fetch='one')
    def init_ui(self):
        self.setWindowTitle(f"Student Dashboard - {self.student_info.get('name', 'Student')}"); self.setGeometry(100, 100, 1000, 600)
        main_layout = QHBoxLayout(self); main_layout.setContentsMargins(0, 0, 0, 0); main_layout.setSpacing(0)
        sidebar = QFrame(); sidebar.setObjectName("nav_panel"); sidebar_layout = QVBoxLayout(sidebar)
        # REMOVED white box by removing top-level blank label
        title = QLabel(self.student_info['name']); title.setObjectName("nav_title"); sidebar_layout.addWidget(title)
        
        # Info labels will now use black text from the stylesheet
        sidebar_layout.addWidget(QLabel(f"Roll No: {self.student_info['roll_number']}", objectName="sidebar_info"))
        sidebar_layout.addWidget(QLabel(f"Semester: {self.student_info['semester']}", objectName="sidebar_info"))
        sidebar_layout.addWidget(QLabel(f"Credits: {self.student_info['total_credits']}", objectName="sidebar_info"))
        
        self.nav_list = QListWidget(); self.nav_list.setObjectName("nav_list"); self.nav_list.addItems(["Available Courses", "My Enrollments"]); sidebar_layout.addWidget(self.nav_list)
        sidebar_layout.addStretch()
        logout_btn = QPushButton("Logout"); logout_btn.setObjectName("logout_button"); logout_btn.clicked.connect(self.handle_logout); sidebar_layout.addWidget(logout_btn)
        main_layout.addWidget(sidebar)
        content_area = QWidget(); content_area.setObjectName("content_area"); content_layout = QVBoxLayout(content_area)
        self.stacked_widget = QStackedWidget(); content_layout.addWidget(self.stacked_widget)
        self.stacked_widget.addWidget(self.create_available_courses_page()); self.stacked_widget.addWidget(self.create_my_enrollments_page())
        self.nav_list.currentRowChanged.connect(self.stacked_widget.setCurrentIndex); main_layout.addWidget(content_area)
    def create_available_courses_page(self):
        page = QWidget(); layout = QVBoxLayout(page); layout.addWidget(QLabel("Available Courses", objectName="page_title"))
        self.available_courses_table = QTableWidget(); self.available_courses_table.setColumnCount(5); self.available_courses_table.setHorizontalHeaderLabels(["ID", "Code", "Name", "Credits", "Prerequisites"]); self.available_courses_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); layout.addWidget(self.available_courses_table)
        btn_enroll = QPushButton("Request Enrollment"); btn_enroll.clicked.connect(self.request_enrollment); layout.addWidget(btn_enroll, alignment=Qt.AlignRight); return page
    def create_my_enrollments_page(self):
        page = QWidget(); layout = QVBoxLayout(page); layout.addWidget(QLabel("My Enrollments", objectName="page_title"))
        self.my_enrollments_table = QTableWidget(); self.my_enrollments_table.setColumnCount(3); self.my_enrollments_table.setHorizontalHeaderLabels(["Course Code", "Course Name", "Status"]); self.my_enrollments_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); layout.addWidget(self.my_enrollments_table); return page
    def handle_logout(self): self.logout_triggered = True; self.close()
    def load_available_courses(self):
        query = "SELECT c.course_id, c.course_code, c.course_name, c.credits, GROUP_CONCAT(prereq.course_code SEPARATOR ', ') as prerequisites FROM courses c LEFT JOIN prerequisites p ON c.course_id = p.course_id LEFT JOIN courses prereq ON p.prerequisite_course_id = prereq.course_id WHERE c.semester = %s GROUP BY c.course_id"
        courses = self.execute_query(query, (self.student_info['semester'],), fetch='all')
        if courses is None: return
        self.available_courses_table.setRowCount(0)
        for row_num, course in enumerate(courses):
            self.available_courses_table.insertRow(row_num); self.available_courses_table.setItem(row_num, 0, QTableWidgetItem(str(course['course_id']))); self.available_courses_table.setItem(row_num, 1, QTableWidgetItem(course['course_code'])); self.available_courses_table.setItem(row_num, 2, QTableWidgetItem(course['course_name'])); self.available_courses_table.setItem(row_num, 3, QTableWidgetItem(str(course['credits']))); self.available_courses_table.setItem(row_num, 4, QTableWidgetItem(course['prerequisites'] or 'None'))
    def load_my_enrollments(self):
        query = "SELECT c.course_code, c.course_name, e.status FROM enrollments e JOIN courses c ON e.course_id = c.course_id WHERE e.student_id = %s"
        enrollments = self.execute_query(query, (self.student_id,), fetch='all')
        if enrollments is None: return
        self.my_enrollments_table.setRowCount(0)
        for row_num, enroll in enumerate(enrollments):
            self.my_enrollments_table.insertRow(row_num); self.my_enrollments_table.setItem(row_num, 0, QTableWidgetItem(enroll['course_code'])); self.my_enrollments_table.setItem(row_num, 1, QTableWidgetItem(enroll['course_name'])); self.my_enrollments_table.setItem(row_num, 2, QTableWidgetItem(enroll['status']))
    def request_enrollment(self):
        selected_rows = self.available_courses_table.selectedItems()
        if not selected_rows: QMessageBox.warning(self, "Selection Error", "Please select a course to enroll in."); return
        course_id = self.available_courses_table.item(selected_rows[0].row(), 0).text()
        existing = self.execute_query("SELECT * FROM enrollments WHERE student_id = %s AND course_id = %s", (self.student_id, course_id), fetch='one')
        if existing: QMessageBox.information(self, "Already Applied", f"You have already applied. Status: '{existing['status']}'."); return
        self.execute_query("INSERT INTO enrollments (student_id, course_id, status) VALUES (%s, %s, 'pending_approval')", (self.student_id, course_id))
        QMessageBox.information(self, "Success", "Enrollment request sent."); self.load_my_enrollments()
    def apply_stylesheet(self): self.setStyleSheet(STYLESHEET)
    def closeEvent(self, event):
        if self.db_connection.is_connected(): self.db_connection.close(); event.accept()

# ===================================================================
# === ADMIN DASHBOARD CLASS (Updated)
# ===================================================================
class CourseManagementSystem(QWidget):
    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id; self.logout_triggered = False
        self.db_connection = mysql.connector.connect(database=DB_NAME, **DB_CONFIG)
        self.init_ui(); self.apply_stylesheet()
        self.load_all_data()

    def execute_query(self, query, params=None, fetch=None):
        if not self.db_connection.is_connected(): self.db_connection.connect()
        cursor = self.db_connection.cursor(dictionary=True)
        try:
            cursor.execute(query, params or ());
            if fetch == 'one': return cursor.fetchone()
            if fetch == 'all': return cursor.fetchall()
            self.db_connection.commit()
        except mysql.connector.Error as err: QMessageBox.warning(self, "Query Error", str(err)); self.db_connection.rollback()
        finally: cursor.close()

    def init_ui(self):
        self.setWindowTitle('Admin Panel'); self.setGeometry(100, 100, 1200, 700)
        main_layout = QHBoxLayout(self); main_layout.setContentsMargins(0, 0, 0, 0); main_layout.setSpacing(0)
        nav_panel = QFrame(); nav_panel.setObjectName("nav_panel"); nav_layout = QVBoxLayout(nav_panel)
        # REMOVED white box by removing top-level blank label
        title_label = QLabel("Admin Panel"); title_label.setObjectName("nav_title"); nav_layout.addWidget(title_label)
        self.nav_list = QListWidget(); self.nav_list.setObjectName("nav_list"); self.nav_list.addItems(["Promote Students", "Course Enrollments", "Students", "Instructors", "Courses", "Manage Enrollments"])
        nav_layout.addWidget(self.nav_list); nav_layout.addStretch()
        logout_btn = QPushButton("Logout"); logout_btn.setObjectName("logout_button"); logout_btn.clicked.connect(self.handle_logout); nav_layout.addWidget(logout_btn)
        main_layout.addWidget(nav_panel)
        content_area = QWidget(); content_area.setObjectName("content_area"); content_layout = QVBoxLayout(content_area)
        self.stacked_widget = QStackedWidget(); content_layout.addWidget(self.stacked_widget)
        self.stacked_widget.addWidget(self.create_promotion_page())
        self.stacked_widget.addWidget(self.create_course_enrollments_page())
        self.stacked_widget.addWidget(self.create_students_page()); self.stacked_widget.addWidget(self.create_instructors_page())
        self.stacked_widget.addWidget(self.create_courses_page()); self.stacked_widget.addWidget(self.create_enrollments_page())
        self.nav_list.currentRowChanged.connect(self.stacked_widget.setCurrentIndex); main_layout.addWidget(content_area)
    
    def handle_logout(self): self.logout_triggered = True; self.close()

    def create_promotion_page(self):
        page = QWidget(); layout = QVBoxLayout(page); layout.addWidget(QLabel("Promote Students", objectName="page_title"))
        main_split = QHBoxLayout(); left_panel = QFrame(); left_layout = QVBoxLayout(left_panel)
        self.promo_students_table = QTableWidget(); self.promo_students_table.setColumnCount(3); self.promo_students_table.setHorizontalHeaderLabels(["ID", "Name", "Current Semester"])
        left_layout.addWidget(self.promo_students_table); main_split.addWidget(left_panel, 1)
        right_panel = QFrame(); right_layout = QVBoxLayout(right_panel)
        self.promo_details_text = QTextEdit(); self.promo_details_text.setReadOnly(True); right_layout.addWidget(self.promo_details_text)
        btn_check = QPushButton("Check Eligibility"); btn_check.clicked.connect(self.check_promotion_eligibility)
        self.btn_promote = QPushButton("Promote Student"); self.btn_promote.clicked.connect(self.promote_student); self.btn_promote.setEnabled(False)
        right_layout.addWidget(btn_check); right_layout.addWidget(self.btn_promote); main_split.addWidget(right_panel, 1); layout.addLayout(main_split)
        return page

    def create_course_enrollments_page(self):
        page = QWidget(); layout = QVBoxLayout(page); layout.addWidget(QLabel("Course Enrollments", objectName="page_title"))
        top_layout = QHBoxLayout()
        top_layout.addWidget(QLabel("Filter by Semester:"))
        self.course_enroll_sem_filter = QComboBox(); self.course_enroll_sem_filter.addItems(["All", "1", "2", "3", "4", "5", "6", "7", "8"]); self.course_enroll_sem_filter.currentIndexChanged.connect(self.filter_courses_for_enrollment_view)
        top_layout.addWidget(self.course_enroll_sem_filter)
        top_layout.addWidget(QLabel("Select Course:"))
        self.course_enroll_combo = QComboBox(); self.course_enroll_combo.currentIndexChanged.connect(self.load_enrollments_for_course)
        top_layout.addWidget(self.course_enroll_combo, 1)
        self.enroll_count_label = QLabel("Enrolled: 0"); top_layout.addWidget(self.enroll_count_label); top_layout.addStretch(); layout.addLayout(top_layout)
        self.course_enroll_table = QTableWidget(); self.course_enroll_table.setColumnCount(4); self.course_enroll_table.setHorizontalHeaderLabels(["Student ID", "Name", "Semester", "Enrollment Status"]); self.course_enroll_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.course_enroll_table)
        return page
    
    def create_students_page(self):
        page = QWidget(); layout = QVBoxLayout(page); layout.addWidget(QLabel("Manage Students", objectName="page_title"))
        sort_layout = QHBoxLayout(); sort_layout.addStretch(); sort_layout.addWidget(QLabel("Sort by:")); self.student_sort_combo = QComboBox(); self.student_sort_combo.addItems(["ID", "Semester", "Total Credits"]); self.student_sort_combo.currentIndexChanged.connect(self.load_students); sort_layout.addWidget(self.student_sort_combo); layout.addLayout(sort_layout)
        self.admin_students_table = QTableWidget(); self.admin_students_table.setColumnCount(6); self.admin_students_table.setHorizontalHeaderLabels(["ID", "Name", "Roll Number", "Semester", "Degree", "Credits"]); self.admin_students_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.admin_students_table); return page

    def create_instructors_page(self):
        page = QWidget(); layout = QVBoxLayout(page); layout.addWidget(QLabel("Manage Instructors", objectName="page_title"))
        self.instructors_table = QTableWidget(); self.instructors_table.setColumnCount(3); self.instructors_table.setHorizontalHeaderLabels(["ID", "Name", "Email"]); self.instructors_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); self.instructors_table.itemSelectionChanged.connect(self.display_instructor_in_form); layout.addWidget(self.instructors_table)
        form_frame = QFrame(); form_layout = QHBoxLayout(form_frame); self.instructor_name_input = QLineEdit(); self.instructor_email_input = QLineEdit(); form_layout.addWidget(QLabel("Name:")); form_layout.addWidget(self.instructor_name_input); form_layout.addWidget(QLabel("Email:")); form_layout.addWidget(self.instructor_email_input); layout.addWidget(form_frame)
        btn_layout = QHBoxLayout(); btn_add = QPushButton("Add"); btn_update = QPushButton("Update"); btn_delete = QPushButton("Delete", objectName="delete_button"); btn_add.clicked.connect(self.add_instructor); btn_update.clicked.connect(self.update_instructor); btn_delete.clicked.connect(self.delete_instructor)
        btn_layout.addStretch(); btn_layout.addWidget(btn_add); btn_layout.addWidget(btn_update); btn_layout.addWidget(btn_delete); layout.addLayout(btn_layout)
        return page

    def create_courses_page(self):
        page = QWidget(); layout = QVBoxLayout(page); layout.addWidget(QLabel("Manage Courses", objectName="page_title"))
        sort_layout = QHBoxLayout(); sort_layout.addStretch(); sort_layout.addWidget(QLabel("Filter by Semester:"))
        self.course_sem_filter = QComboBox(); self.course_sem_filter.addItems(["All", "1", "2", "3", "4", "5", "6", "7", "8"]); self.course_sem_filter.currentIndexChanged.connect(self.load_courses)
        sort_layout.addWidget(self.course_sem_filter); sort_layout.addWidget(QLabel("Sort by:")); self.course_sort_combo = QComboBox(); self.course_sort_combo.addItems(["ID", "Semester", "Credits"]); self.course_sort_combo.currentIndexChanged.connect(self.load_courses)
        sort_layout.addWidget(self.course_sort_combo); layout.addLayout(sort_layout)
        self.courses_table = QTableWidget(); self.courses_table.setWordWrap(True); self.courses_table.setColumnCount(7); self.courses_table.setHorizontalHeaderLabels(["ID", "Code", "Name", "Semester", "Credits", "Category", "Instructor"]); self.courses_table.itemSelectionChanged.connect(self.display_course_in_form)
        header = self.courses_table.horizontalHeader(); header.setSectionResizeMode(QHeaderView.ResizeToContents); header.setSectionResizeMode(2, QHeaderView.Stretch); header.setSectionResizeMode(6, QHeaderView.Stretch)
        layout.addWidget(self.courses_table)
        form_frame = QFrame(); form_layout = QHBoxLayout(form_frame); self.course_code_input = QLineEdit(); self.course_name_input = QLineEdit(); self.course_instructor_combo = QComboBox(); self.course_category_combo = QComboBox(); self.course_category_combo.addItems(['BSC', 'HSSM', 'MC-MDM', 'PC-PCC']); self.course_credits_input = QSpinBox(); self.course_credits_input.setRange(0, 10); self.course_semester_input = QSpinBox(); self.course_semester_input.setRange(1, 8)
        form_layout.addWidget(QLabel("Code:")); form_layout.addWidget(self.course_code_input); form_layout.addWidget(QLabel("Name:")); form_layout.addWidget(self.course_name_input); form_layout.addWidget(QLabel("Instructor:")); form_layout.addWidget(self.course_instructor_combo); form_layout.addWidget(QLabel("Category:")); form_layout.addWidget(self.course_category_combo); form_layout.addWidget(QLabel("Credits:")); form_layout.addWidget(self.course_credits_input); form_layout.addWidget(QLabel("Semester:")); form_layout.addWidget(self.course_semester_input); layout.addWidget(form_frame)
        btn_layout = QHBoxLayout(); btn_add = QPushButton("Add"); btn_update = QPushButton("Update"); btn_delete = QPushButton("Delete", objectName="delete_button"); btn_add.clicked.connect(self.add_course); btn_update.clicked.connect(self.update_course); btn_delete.clicked.connect(self.delete_course)
        btn_layout.addStretch(); btn_layout.addWidget(btn_add); btn_layout.addWidget(btn_update); btn_layout.addWidget(btn_delete); layout.addLayout(btn_layout)
        return page

    def create_enrollments_page(self):
        page = QWidget(); layout = QVBoxLayout(page); layout.addWidget(QLabel("Manage Enrollments", objectName="page_title"))
        self.enrollments_table = QTableWidget(); self.enrollments_table.setColumnCount(4); self.enrollments_table.setHorizontalHeaderLabels(["ID", "Student Name", "Course Name", "Status"]); self.enrollments_table.itemSelectionChanged.connect(self.display_enrollment_details)
        main_split = QHBoxLayout(); table_container = QFrame(); table_layout = QVBoxLayout(table_container); table_layout.addWidget(self.enrollments_table); main_split.addWidget(table_container, 2)
        right_panel = QFrame(); right_layout = QVBoxLayout(right_panel); right_layout.addWidget(QLabel("Actions & Details")); self.details_text = QTextEdit(); self.details_text.setReadOnly(True); right_layout.addWidget(self.details_text)
        action_layout = QHBoxLayout(); self.btn_approve = QPushButton("Approve"); self.btn_reject = QPushButton("Reject", objectName="delete_button"); self.btn_pass = QPushButton("Pass"); self.btn_fail = QPushButton("Fail", objectName="delete_button")
        self.btn_approve.clicked.connect(lambda: self.update_enrollment_status('enrolled')); self.btn_reject.clicked.connect(self.reject_enrollment); self.btn_pass.clicked.connect(lambda: self.update_enrollment_status('passed')); self.btn_fail.clicked.connect(lambda: self.update_enrollment_status('failed'))
        action_layout.addWidget(self.btn_approve); action_layout.addWidget(self.btn_reject); action_layout.addWidget(self.btn_pass); action_layout.addWidget(self.btn_fail)
        self.btn_approve.hide(); self.btn_reject.hide(); self.btn_pass.hide(); self.btn_fail.hide()
        right_layout.addLayout(action_layout); main_split.addWidget(right_panel, 1); layout.addLayout(main_split)
        return page

    def load_all_data(self):
        self.load_students(); self.load_instructors(); self.load_courses(); self.load_enrollments()
        self.filter_courses_for_enrollment_view()

    def load_students(self, *args):
        sort_map = {"ID": "student_id", "Semester": "semester", "Total Credits": "total_credits"}; order_by = sort_map.get(self.student_sort_combo.currentText(), "student_id")
        students = self.execute_query(f"SELECT * FROM students ORDER BY {order_by} ASC", fetch='all')
        if students is None: return
        self.admin_students_table.setRowCount(0); self.promo_students_table.setRowCount(0)
        for row, s in enumerate(students):
            self.admin_students_table.insertRow(row); self.admin_students_table.setItem(row, 0, QTableWidgetItem(str(s['student_id']))); self.admin_students_table.setItem(row, 1, QTableWidgetItem(s['name'])); self.admin_students_table.setItem(row, 2, QTableWidgetItem(s['roll_number'])); self.admin_students_table.setItem(row, 3, QTableWidgetItem(str(s['semester']))); self.admin_students_table.setItem(row, 4, QTableWidgetItem(s['degree'])); self.admin_students_table.setItem(row, 5, QTableWidgetItem(str(s['total_credits'])))
            self.promo_students_table.insertRow(row); self.promo_students_table.setItem(row, 0, QTableWidgetItem(str(s['student_id']))); self.promo_students_table.setItem(row, 1, QTableWidgetItem(s['name'])); self.promo_students_table.setItem(row, 2, QTableWidgetItem(str(s['semester'])))

    def load_instructors(self, *args):
        instructors = self.execute_query("SELECT * FROM instructors", fetch='all')
        if instructors is None: return
        self.instructors_table.setRowCount(0); self.course_instructor_combo.clear(); self.course_instructor_combo.addItem("N/A", None)
        for row, i in enumerate(instructors):
            self.instructors_table.insertRow(row); self.instructors_table.setItem(row, 0, QTableWidgetItem(str(i['instructor_id']))); self.instructors_table.setItem(row, 1, QTableWidgetItem(i['name'])); self.instructors_table.setItem(row, 2, QTableWidgetItem(i['email'])); self.course_instructor_combo.addItem(i['name'], i['instructor_id'])
    
    def load_courses(self, *args):
        sort_map = {"ID": "c.course_id", "Semester": "c.semester", "Credits": "c.credits"}; order_by = sort_map.get(self.course_sort_combo.currentText(), "c.course_id")
        base_query = "SELECT c.*, i.name as instructor_name FROM courses c LEFT JOIN instructors i ON c.instructor_id = i.instructor_id"
        
        params = []
        semester_filter = self.course_sem_filter.currentText()
        if semester_filter != "All":
            base_query += " WHERE c.semester = %s"
            params.append(int(semester_filter))

        query = f"{base_query} ORDER BY {order_by} ASC"
        courses = self.execute_query(query, params, fetch='all')
        if courses is None: return
        self.courses_table.setRowCount(0)
        for row, c in enumerate(courses):
            self.courses_table.insertRow(row); self.courses_table.setItem(row, 0, QTableWidgetItem(str(c['course_id']))); self.courses_table.setItem(row, 1, QTableWidgetItem(c['course_code'])); self.courses_table.setItem(row, 2, QTableWidgetItem(c['course_name'])); self.courses_table.setItem(row, 3, QTableWidgetItem(str(c['semester']))); self.courses_table.setItem(row, 4, QTableWidgetItem(str(c['credits']))); self.courses_table.setItem(row, 5, QTableWidgetItem(c['category'])); self.courses_table.setItem(row, 6, QTableWidgetItem(c['instructor_name'] or "N/A"))

    def load_enrollments(self, *args):
        query = "SELECT e.enrollment_id, s.name as student_name, c.course_name, e.status, c.credits FROM enrollments e JOIN students s ON e.student_id = s.student_id JOIN courses c ON e.course_id = c.course_id WHERE e.status IN ('pending_approval', 'enrolled')"
        enrollments = self.execute_query(query, fetch='all')
        if enrollments is None: return
        self.enrollments_table.setRowCount(0)
        for row, en in enumerate(enrollments):
            self.enrollments_table.insertRow(row); self.enrollments_table.setItem(row, 0, QTableWidgetItem(str(en['enrollment_id']))); self.enrollments_table.setItem(row, 1, QTableWidgetItem(en['student_name'])); self.enrollments_table.setItem(row, 2, QTableWidgetItem(en['course_name'])); self.enrollments_table.setItem(row, 3, QTableWidgetItem(en['status']))
            self.enrollments_table.setItem(row, 4, QTableWidgetItem(str(en['credits'])))

    def filter_courses_for_enrollment_view(self):
        semester = self.course_enroll_sem_filter.currentText()
        query = "SELECT course_id, course_code, course_name FROM courses"
        params = []
        if semester != "All":
            query += " WHERE semester = %s"
            params.append(int(semester))
        
        courses = self.execute_query(query, params, fetch='all')
        self.course_enroll_combo.clear()
        if courses:
            for c in courses:
                self.course_enroll_combo.addItem(f"{c['course_code']} - {c['course_name']}", c['course_id'])

    def load_enrollments_for_course(self):
        course_id = self.course_enroll_combo.currentData()
        if not course_id: self.course_enroll_table.setRowCount(0); self.enroll_count_label.setText("Enrolled: 0"); return
        query = "SELECT s.student_id, s.name, s.semester, e.status FROM enrollments e JOIN students s ON e.student_id = s.student_id WHERE e.course_id = %s"
        enrolled_students = self.execute_query(query, (course_id,), fetch='all')
        if enrolled_students is None: self.course_enroll_table.setRowCount(0); self.enroll_count_label.setText("Enrolled: 0"); return
        self.enroll_count_label.setText(f"Enrolled: {len(enrolled_students)}"); self.course_enroll_table.setRowCount(0)
        for row, s in enumerate(enrolled_students):
            self.course_enroll_table.insertRow(row); self.course_enroll_table.setItem(row, 0, QTableWidgetItem(str(s['student_id']))); self.course_enroll_table.setItem(row, 1, QTableWidgetItem(s['name'])); self.course_enroll_table.setItem(row, 2, QTableWidgetItem(str(s['semester']))); self.course_enroll_table.setItem(row, 3, QTableWidgetItem(s['status']))

    def check_promotion_eligibility(self):
        selected = self.promo_students_table.selectedItems()
        if not selected: QMessageBox.warning(self, "Selection Error", "Please select a student to check."); return
        student_id = self.promo_students_table.item(selected[0].row(), 0).text()
        criteria = {'BSC': 1, 'HSSM': 2, 'MC-MDM': 1, 'PC-PCC': 3}
        query = "SELECT c.category, COUNT(*) as count FROM enrollments e JOIN courses c ON e.course_id = c.course_id WHERE e.student_id = %s AND e.status = 'passed' GROUP BY c.category"
        passed_counts = self.execute_query(query, (student_id,), fetch='all')
        passed_map = defaultdict(int)
        if passed_counts:
            for item in passed_counts: passed_map[item['category']] = item['count']
        details = "Promotion Eligibility Check:\n\n"; eligible = True
        for category, required in criteria.items():
            completed = passed_map[category]
            details += f"- {category}: {completed} / {required} completed"
            if completed < required: details += " (INCOMPLETE)\n"; eligible = False
            else: details += " (MET)\n"
        details += "\n--- RESULT ---\n"
        if eligible: details += "✅ Student is ELIGIBLE for promotion."; self.btn_promote.setEnabled(True)
        else: details += "❌ Student is NOT eligible for promotion."; self.btn_promote.setEnabled(False)
        self.promo_details_text.setText(details)

    def promote_student(self):
        selected = self.promo_students_table.selectedItems()
        if not selected: return
        student_id = self.promo_students_table.item(selected[0].row(), 0).text()
        if QMessageBox.question(self, "Confirm Promotion", "Promote this student to the next semester?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            self.execute_query("UPDATE students SET semester = semester + 1 WHERE student_id = %s", (student_id,))
            QMessageBox.information(self, "Success", "Student has been promoted.")
            self.load_students(); self.btn_promote.setEnabled(False); self.promo_details_text.clear()

    def display_instructor_in_form(self, *args):
        selected = self.instructors_table.selectedItems();
        if not selected: return
        row = selected[0].row(); self.instructor_name_input.setText(self.instructors_table.item(row, 1).text()); self.instructor_email_input.setText(self.instructors_table.item(row, 2).text())
        
    def display_course_in_form(self, *args):
        selected = self.courses_table.selectedItems()
        if not selected: return
        row = selected[0].row(); self.course_code_input.setText(self.courses_table.item(row, 1).text()); self.course_name_input.setText(self.courses_table.item(row, 2).text())
        self.course_semester_input.setValue(int(self.courses_table.item(row, 3).text())); self.course_credits_input.setValue(int(self.courses_table.item(row, 4).text()))
        self.course_category_combo.setCurrentText(self.courses_table.item(row, 5).text()); self.course_instructor_combo.setCurrentText(self.courses_table.item(row, 6).text() or "N/A")

    def display_enrollment_details(self, *args):
        self.btn_approve.hide(); self.btn_reject.hide(); self.btn_pass.hide(); self.btn_fail.hide()
        selected = self.enrollments_table.selectedItems()
        if not selected: self.details_text.clear(); return
        row = selected[0].row()
        enroll_id = self.enrollments_table.item(row, 0).text()
        status = self.enrollments_table.item(row, 3).text()
        if status == 'pending_approval': self.btn_approve.show(); self.btn_reject.show()
        elif status == 'enrolled': self.btn_pass.show(); self.btn_fail.show()
        info = self.execute_query("SELECT student_id, course_id FROM enrollments WHERE enrollment_id = %s", (enroll_id,), fetch='one')
        if not info: return
        prereqs = self.execute_query("SELECT c.course_code FROM prerequisites p JOIN courses c ON p.prerequisite_course_id = c.course_id WHERE p.course_id = %s", (info['course_id'],), fetch='all')
        passed = self.execute_query("SELECT c.course_code FROM enrollments e JOIN courses c ON e.course_id = c.course_id WHERE e.student_id = %s AND e.status = 'passed'", (info['student_id'],), fetch='all')
        details = f"Status: {status.upper()}\n\n"; details += "Prerequisites:\n" + (", ".join([p['course_code'] for p in prereqs]) if prereqs else "None")
        details += "\n\nStudent's Passed Courses:\n" + (", ".join([p['course_code'] for p in passed]) if passed else "None")
        passed_codes = {p['course_code'] for p in passed} if passed else set(); required_codes = {p['course_code'] for p in prereqs} if prereqs else set()
        details += "\n\n--- VERIFICATION ---\n" + ("✅ MET" if required_codes.issubset(passed_codes) else "❌ NOT MET")
        self.details_text.setText(details)

    def add_instructor(self):
        name, email = self.instructor_name_input.text(), self.instructor_email_input.text()
        if not name or not email: QMessageBox.warning(self, "Input Error", "Name and Email are required."); return
        self.execute_query("INSERT INTO instructors (name, email) VALUES (%s, %s)", (name, email)); self.load_instructors()

    def update_instructor(self):
        selected = self.instructors_table.selectedItems();
        if not selected: QMessageBox.warning(self, "Selection Error", "Please select an instructor."); return
        inst_id = self.instructors_table.item(selected[0].row(), 0).text(); name, email = self.instructor_name_input.text(), self.instructor_email_input.text()
        if not name or not email: QMessageBox.warning(self, "Input Error", "Name and Email are required."); return
        self.execute_query("UPDATE instructors SET name=%s, email=%s WHERE instructor_id=%s", (name, email, inst_id)); self.load_instructors(); self.load_courses()

    def delete_instructor(self):
        selected = self.instructors_table.selectedItems();
        if not selected: QMessageBox.warning(self, "Selection Error", "Please select an instructor."); return
        inst_id = self.instructors_table.item(selected[0].row(), 0).text()
        if QMessageBox.question(self, "Confirm", "Delete this instructor?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            self.execute_query("DELETE FROM instructors WHERE instructor_id = %s", (inst_id,)); self.load_instructors(); self.load_courses()

    def add_course(self):
        code, name, cat = self.course_code_input.text(), self.course_name_input.text(), self.course_category_combo.currentText()
        cred, sem, inst_id = self.course_credits_input.value(), self.course_semester_input.value(), self.course_instructor_combo.currentData()
        if not code or not name: QMessageBox.warning(self, "Input Error", "Code and Name are required."); return
        query = "INSERT INTO courses (course_code, course_name, category, credits, semester, instructor_id) VALUES (%s, %s, %s, %s, %s, %s)"
        self.execute_query(query, (code, name, cat, cred, sem, inst_id)); self.load_courses()

    def update_course(self):
        selected = self.courses_table.selectedItems();
        if not selected: QMessageBox.warning(self, "Selection Error", "Please select a course."); return
        course_id = self.courses_table.item(selected[0].row(), 0).text(); code, name, cat = self.course_code_input.text(), self.course_name_input.text(), self.course_category_combo.currentText()
        cred, sem, inst_id = self.course_credits_input.value(), self.course_semester_input.value(), self.course_instructor_combo.currentData()
        if not code or not name: QMessageBox.warning(self, "Input Error", "Code and Name are required."); return
        query = "UPDATE courses SET course_code=%s, course_name=%s, category=%s, credits=%s, semester=%s, instructor_id=%s WHERE course_id=%s"
        self.execute_query(query, (code, name, cat, cred, sem, inst_id, course_id)); self.load_courses()

    def delete_course(self):
        selected = self.courses_table.selectedItems();
        if not selected: QMessageBox.warning(self, "Selection Error", "Please select a course."); return
        course_id = self.courses_table.item(selected[0].row(), 0).text()
        if QMessageBox.question(self, "Confirm", "Delete this course?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            self.execute_query("DELETE FROM courses WHERE course_id = %s", (course_id,)); self.load_courses()
    
    def reject_enrollment(self):
        selected = self.enrollments_table.selectedItems();
        if not selected: QMessageBox.warning(self, "Error", "Please select an enrollment to reject."); return
        enroll_id = self.enrollments_table.item(selected[0].row(), 0).text(); enroll_info = self.execute_query("SELECT status FROM enrollments WHERE enrollment_id = %s", (enroll_id,), fetch='one')
        if not enroll_info: return
        if enroll_info['status'] != 'pending_approval': QMessageBox.information(self, "Action Not Applicable", "You can only reject 'pending_approval' requests."); return
        if QMessageBox.question(self, "Confirm", "Reject and delete this enrollment request?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            self.execute_query("DELETE FROM enrollments WHERE enrollment_id = %s", (enroll_id,)); self.load_enrollments(); self.details_text.clear()

    def update_enrollment_status(self, new_status):
        selected = self.enrollments_table.selectedItems();
        if not selected: QMessageBox.warning(self, "Error", "Please select an enrollment."); return
        enroll_id = self.enrollments_table.item(selected[0].row(), 0).text(); enroll_info = self.execute_query("SELECT student_id, course_id, status FROM enrollments WHERE enrollment_id = %s", (enroll_id,), fetch='one')
        if not enroll_info: return
        current_status = enroll_info['status']
        if new_status == 'enrolled' and current_status != 'pending_approval': QMessageBox.warning(self, "Invalid Action", "Can only approve a 'pending_approval' request."); return
        if new_status in ['passed', 'failed'] and current_status != 'enrolled': QMessageBox.warning(self, "Invalid Action", "Can only pass/fail an 'enrolled' student."); return
        
        if new_status == 'passed' and current_status != 'passed':
            course_info = self.execute_query("SELECT credits FROM courses WHERE course_id = %s", (enroll_info['course_id'],), fetch='one')
            self.execute_query("UPDATE students SET total_credits = total_credits + %s WHERE student_id = %s", (course_info['credits'], enroll_info['student_id']))
            QMessageBox.information(self, "Success", f"Awarded {course_info['credits']} credits."); self.load_students()
        
        self.execute_query("UPDATE enrollments SET status = %s WHERE enrollment_id = %s", (new_status, enroll_id)); self.load_enrollments(); self.details_text.clear()

    def apply_stylesheet(self): self.setStyleSheet(STYLESHEET)
    def closeEvent(self, event):
        if self.db_connection.is_connected(): self.db_connection.close(); event.accept()

# ===================================================================
# === APPLICATION ENTRY POINT
# ===================================================================
if __name__ == '__main__':
    app = QApplication(sys.argv)
    current_window = None
    while True:
        login_dialog = LoginWindow()
        if login_dialog.exec_() == QDialog.Accepted:
            if login_dialog.user_role == 'admin':
                current_window = CourseManagementSystem(login_dialog.user_id)
            else:
                current_window = StudentDashboard(login_dialog.user_id)
            current_window.show()
            app.exec_()
            if hasattr(current_window, 'logout_triggered') and current_window.logout_triggered:
                current_window = None
                continue
            else:
                break
        else:
            break
    sys.exit(0)