"""สร้างฐานข้อมูล Smart_Office.db พร้อม Mock Data (รันครั้งเดียว: python init_db.py)"""
import sqlite3, os, random

DB = "Smart_Office.db"
if os.path.exists(DB):
    os.remove(DB)

conn = sqlite3.connect(DB)
conn.execute("PRAGMA foreign_keys = ON")
cur = conn.cursor()

cur.executescript("""
CREATE TABLE Buildings (
    building_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    building_name TEXT NOT NULL UNIQUE,
    floors        INTEGER NOT NULL CHECK (floors > 0),
    location      TEXT
);

CREATE TABLE Rooms (
    room_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    building_id INTEGER NOT NULL,
    room_number TEXT NOT NULL,
    floor       INTEGER NOT NULL,
    room_type   TEXT NOT NULL,
    FOREIGN KEY (building_id) REFERENCES Buildings(building_id),
    UNIQUE (building_id, room_number)
);

CREATE TABLE Assets (
    asset_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id       INTEGER NOT NULL,
    asset_name    TEXT NOT NULL,
    asset_type    TEXT NOT NULL,
    serial_number TEXT UNIQUE,
    install_date  DATE,
    FOREIGN KEY (room_id) REFERENCES Rooms(room_id)
);

CREATE TABLE Technicians (
    tech_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    tech_name TEXT NOT NULL,
    specialty TEXT NOT NULL,
    phone     TEXT NOT NULL UNIQUE
);

CREATE TABLE Departments (
    dept_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    dept_name TEXT NOT NULL UNIQUE,
    floor_loc TEXT
);

CREATE TABLE Employees (
    employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
    dept_id     INTEGER NOT NULL,
    emp_name    TEXT NOT NULL,
    position    TEXT NOT NULL,
    email       TEXT NOT NULL UNIQUE,
    FOREIGN KEY (dept_id) REFERENCES Departments(dept_id)
);

CREATE TABLE Maintenance_Requests (
    request_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id     INTEGER NOT NULL,
    tech_id      INTEGER,
    employee_id  INTEGER NOT NULL,
    issue        TEXT NOT NULL,
    priority     TEXT NOT NULL DEFAULT 'ปกติ' CHECK (priority IN ('ต่ำ','ปกติ','สูง','เร่งด่วน')),
    status       TEXT NOT NULL DEFAULT 'รอดำเนินการ' CHECK (status IN ('รอดำเนินการ','กำลังซ่อม','เสร็จสิ้น')),
    request_date DATE NOT NULL,
    FOREIGN KEY (asset_id) REFERENCES Assets(asset_id),
    FOREIGN KEY (tech_id)  REFERENCES Technicians(tech_id),
    FOREIGN KEY (employee_id) REFERENCES Employees(employee_id)
);
""")

# ---- Buildings (10) ----
buildings = [
    ("อาคารเรียนรวม 1", 5, "โซน A"), ("อาคารเรียนรวม 2", 6, "โซน A"),
    ("อาคารวิทยาศาสตร์", 4, "โซน B"), ("อาคารคอมพิวเตอร์", 8, "โซน B"),
    ("อาคารห้องสมุด", 3, "โซน C"), ("อาคารกิจกรรมนักศึกษา", 2, "โซน C"),
    ("อาคารบริหาร", 7, "โซน D"), ("อาคารวิศวกรรม", 6, "โซน D"),
    ("อาคารโรงอาหาร", 2, "โซน E"), ("อาคารศูนย์กีฬา", 3, "โซน E"),
]
cur.executemany("INSERT INTO Buildings(building_name,floors,location) VALUES (?,?,?)", buildings)

# ---- Rooms (12) ----
rooms = [
    (1,"101",1,"ห้องเรียน"),(1,"205",2,"ห้องเรียน"),(2,"301",3,"ห้องเรียน"),
    (3,"LAB-1",1,"ห้องปฏิบัติการ"),(3,"LAB-2",2,"ห้องปฏิบัติการ"),
    (4,"401",4,"ห้องคอมพิวเตอร์"),(4,"402",4,"ห้องคอมพิวเตอร์"),
    (5,"R-101",1,"ห้องอ่านหนังสือ"),(7,"701",7,"ห้องประชุม"),
    (7,"201",2,"สำนักงาน"),(8,"E-303",3,"ห้องเรียน"),(9,"CT-1",1,"โรงอาหาร"),
]
cur.executemany("INSERT INTO Rooms(building_id,room_number,floor,room_type) VALUES (?,?,?,?)", rooms)

# ---- Assets (15) ----
assets = [
    (1,"แอร์ Daikin 24000 BTU","เครื่องปรับอากาศ","AC-0001","2022-03-15"),
    (1,"โปรเจกเตอร์ Epson","โปรเจกเตอร์","PJ-0002","2021-06-01"),
    (2,"แอร์ Carrier 18000 BTU","เครื่องปรับอากาศ","AC-0003","2022-07-20"),
    (3,"หลอดไฟ LED ห้องเรียน","ระบบไฟฟ้า","LT-0004","2023-01-10"),
    (4,"ตู้ดูดควัน","อุปกรณ์ห้องแล็บ","LB-0005","2020-09-12"),
    (5,"เครื่องชั่งดิจิทัล","อุปกรณ์ห้องแล็บ","LB-0006","2021-11-30"),
    (6,"คอมพิวเตอร์ PC-01","คอมพิวเตอร์","PC-0007","2023-05-05"),
    (6,"คอมพิวเตอร์ PC-02","คอมพิวเตอร์","PC-0008","2023-05-05"),
    (7,"สวิตช์เครือข่าย 24 พอร์ต","อุปกรณ์เครือข่าย","NW-0009","2022-12-01"),
    (8,"เครื่องปริ้นท์ HP","เครื่องพิมพ์","PR-0010","2021-02-18"),
    (9,"ทีวีจอใหญ่ 75 นิ้ว","จอแสดงผล","TV-0011","2023-08-08"),
    (9,"ระบบเสียงห้องประชุม","เครื่องเสียง","SD-0012","2022-04-25"),
    (10,"ตู้เย็นสำนักงาน","เครื่องใช้ไฟฟ้า","RF-0013","2020-10-10"),
    (11,"ปั๊มน้ำประจำชั้น","ระบบประปา","PM-0014","2019-07-07"),
    (12,"พัดลมดูดอากาศ","ระบบระบายอากาศ","FN-0015","2021-09-09"),
]
cur.executemany("INSERT INTO Assets(room_id,asset_name,asset_type,serial_number,install_date) VALUES (?,?,?,?,?)", assets)

# ---- Technicians (10) ----
techs = [
    ("สมชาย ใจดี","ช่างแอร์","081-111-0001"),("วิชัย แสงทอง","ช่างไฟฟ้า","081-111-0002"),
    ("ประเสริฐ มั่นคง","ช่างคอมพิวเตอร์","081-111-0003"),("สุรชัย พงษ์ไทย","ช่างประปา","081-111-0004"),
    ("นพดล ศรีสุข","ช่างเครือข่าย","081-111-0005"),("อนุชา วงศ์ทอง","ช่างแอร์","081-111-0006"),
    ("ธีรพงษ์ เก่งกล้า","ช่างไฟฟ้า","081-111-0007"),("กิตติ รุ่งเรือง","ช่างอุปกรณ์แล็บ","081-111-0008"),
    ("ศักดิ์ชัย บุญมา","ช่างเครื่องเสียง","081-111-0009"),("ปรีชา สุขสม","ช่างทั่วไป","081-111-0010"),
]
cur.executemany("INSERT INTO Technicians(tech_name,specialty,phone) VALUES (?,?,?)", techs)

# ---- Departments (10) ----
depts = [
    ("ฝ่ายวิชาการ","อาคารบริหาร ชั้น 2"),("ฝ่ายทะเบียน","อาคารบริหาร ชั้น 1"),
    ("ฝ่ายไอที","อาคารคอมพิวเตอร์ ชั้น 4"),("ฝ่ายอาคารสถานที่","อาคารบริหาร ชั้น 1"),
    ("ฝ่ายห้องสมุด","อาคารห้องสมุด ชั้น 1"),("ฝ่ายการเงิน","อาคารบริหาร ชั้น 3"),
    ("ฝ่ายบุคคล","อาคารบริหาร ชั้น 3"),("ฝ่ายกิจการนักศึกษา","อาคารกิจกรรมนักศึกษา ชั้น 1"),
    ("ภาควิชาวิทยาศาสตร์","อาคารวิทยาศาสตร์ ชั้น 2"),("ภาควิชาคอมพิวเตอร์","อาคารคอมพิวเตอร์ ชั้น 3"),
]
cur.executemany("INSERT INTO Departments(dept_name,floor_loc) VALUES (?,?)", depts)

# ---- Employees (12) ----
emps = [
    (1,"สมศรี รักเรียน","อาจารย์","somsri@office.ac.th"),
    (1,"ประภา ใจงาม","อาจารย์","prapa@office.ac.th"),
    (2,"วิภา สุขใจ","เจ้าหน้าที่","wipa@office.ac.th"),
    (1,"ธนา วัฒนา","อาจารย์","thana@office.ac.th"),
    (9,"พรทิพย์ ชัยชนะ","อาจารย์","pornthip@office.ac.th"),
    (9,"ณัฐพล มีชัย","ผู้ช่วยสอน","nattapon@office.ac.th"),
    (10,"กมล ดีเลิศ","ผู้ช่วยสอน","kamon@office.ac.th"),
    (10,"ศิริพร นามดี","ผู้ช่วยสอน","siriporn@office.ac.th"),
    (3,"อรุณ เทคโนโลยี",9,"arun@office.ac.th"),
    (5,"มาลี อ่านดี",10,"malee@office.ac.th"),
    (4,"สมหมาย ขยันงาน","เจ้าหน้าที่อาคาร","sommai@office.ac.th"),
    (6,"จินตนา เก่งเลข","เจ้าหน้าที่การเงิน","jintana@office.ac.th"),
]
cur.executemany("INSERT INTO Employees(dept_id,emp_name,position,email) VALUES (?,?,?,?)", emps)

# ---- Maintenance_Requests (12) ----
reqs = [
    (1,1,1,"แอร์ไม่เย็น มีน้ำหยด","สูง","กำลังซ่อม","2026-11-20"),
    (2,2,2,"โปรเจกเตอร์ภาพเบลอ","ปกติ","รอดำเนินการ","2026-11-22"),
    (3,6,3,"แอร์มีเสียงดังผิดปกติ","ปกติ","เสร็จสิ้น","2026-11-10"),
    (4,2,4,"หลอดไฟดับ 3 ดวง","ต่ำ","เสร็จสิ้น","2026-11-05"),
    (5,8,5,"ตู้ดูดควันไม่ดูด","เร่งด่วน","กำลังซ่อม","2026-11-25"),
    (6,8,6,"เครื่องชั่งแสดงค่าผิด","ปกติ","รอดำเนินการ","2026-11-28"),
    (7,3,7,"เปิดเครื่องไม่ติด","สูง","กำลังซ่อม","2026-11-29"),
    (8,3,8,"จอภาพกะพริบ","ปกติ","รอดำเนินการ","2026-11-30"),
    (9,5,9,"อินเทอร์เน็ตหลุดบ่อย","เร่งด่วน","เสร็จสิ้น","2026-11-15"),
    (10,3,10,"เครื่องปริ้นท์กระดาษติด","ต่ำ","เสร็จสิ้น","2026-11-12"),
    (1,1,1,"แอร์รีโมทไม่ทำงาน","ต่ำ","เสร็จสิ้น","2026-09-02"),
    (14,4,11,"ปั๊มน้ำไม่ทำงาน น้ำไม่ขึ้นชั้น 3","เร่งด่วน","รอดำเนินการ","2026-12-03"),
]
cur.executemany("""INSERT INTO Maintenance_Requests
 (asset_id,tech_id,employee_id,issue,priority,status,request_date) VALUES (?,?,?,?,?,?,?)""", reqs)

conn.commit()
for t in ["Buildings","Rooms","Assets","Technicians","Departments","Employees","Maintenance_Requests"]:
    print(t, cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
conn.close()
