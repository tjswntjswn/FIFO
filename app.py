import sqlite3
import re  # ✅ 정규표현식 모듈 추가 (숫자+문자 분리용)
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DB_FILE = "fifo.db"

@app.route('/')
def home():
    return """
    <div style="text-align:center; padding-top:50px; font-family:sans-serif;">
        <h1>🚀 Project FIFO 서버가 정상 작동 중입니다!</h1>
        <p>index.html 파일을 실행하세요.</p>
    </div>
    """

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # 테이블 정의
    c.execute('CREATE TABLE IF NOT EXISTS inventory (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, qty TEXT, exp TEXT, storage TEXT, cat TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS categories (id TEXT PRIMARY KEY, name TEXT, icon TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS shopping_list (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, qty TEXT, storage TEXT, cat TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS storages (id TEXT PRIMARY KEY, name TEXT, icon TEXT)')
    
    # 식단표 테이블 (owner 컬럼 포함)
    c.execute('''
        CREATE TABLE IF NOT EXISTS meal_plan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            type TEXT,
            menu TEXT,
            owner TEXT
        )
    ''')
    
    # 초기 데이터 삽입
    c.execute("SELECT count(*) FROM storages")
    if c.fetchone()[0] == 0:
        print("🌱 초기 데이터를 심는 중...")
        
        init_storages = [
            ("FRIDGE", "냉장고", "❄️"), ("FREEZER", "냉동실", "🧊"),
            ("PANTRY_1", "실외 1", "🍜"), ("PANTRY_2", "실외 2", "🧂"),
            ("PANTRY_3", "실외 3", "🍚"), ("PANTRY_4", "실외 4", "💪"),
            ("PANTRY_5", "실외 5", "🍪")
        ]
        c.executemany("INSERT INTO storages (id, name, icon) VALUES (?, ?, ?)", init_storages)

        init_cats = [
            ("FRESH", "신선", "🥦"), ("MEAT", "육류", "🥩"), ("SEAFOOD", "해산물", "🦐"),
            ("SAUCE", "소스", "🍯"), ("NOODLE", "면류", "🍜"), ("RAMEN", "라면", "🥘"),
            ("CANNED", "통조림", "🥫"), ("GRAIN", "곡물", "🌾"), ("HEALTH", "헬스", "💪"),
            ("SNACK", "간식", "🍫"), ("PROCESSED", "가공", "🥟"), ("SEASONING", "양념", "🧂"),
            ("SIDE", "반찬", "🍱"), ("DRINK", "음료", "🧃"), ("DRIED", "건어물", "🦑"),
            ("INSTANT", "간편식", "🍲"), ("ETC", "기타", "📦")
        ]
        c.executemany("INSERT OR IGNORE INTO categories (id, name, icon) VALUES (?, ?, ?)", init_cats)

        # 사용자 제공 초기 데이터
        init_inv = [
            ("자른 당면", "1개", "2027-06-13", "PANTRY_1", "면류"),
            ("리가토니", "1개", "2027-09-20", "PANTRY_1", "면류"),
            ("옥수수 국수", "1개", "2026-12-06", "PANTRY_1", "면류"),
            ("스파게티면", "1개", "2027-12-03", "PANTRY_1", "면류"),
            ("라이스 페이퍼", "1개", "2027-09-03", "PANTRY_1", "면류"),
            ("참치캔 90g", "14개", "2032-09-08", "PANTRY_1", "통조림"),
            ("참치캔 135g", "9개", "2032-09-04", "PANTRY_1", "통조림"),
            ("고추 참치캔", "1개", "2028-04-04", "PANTRY_1", "통조림"),
            ("리챔", "1개", "2027-11-24", "PANTRY_1", "통조림"),
            ("우리팜 델리", "2개", "2027-05-27", "PANTRY_1", "통조림"),
            ("안심팜", "1개", "2026-01-26", "PANTRY_1", "통조림"),
            ("스팸 200g", "7개", "2027-10-21", "PANTRY_1", "통조림"),
            ("스팸 340g", "2개", "2026-07-18", "PANTRY_1", "통조림"),
            ("명란김", "23개", "2026-06-23", "PANTRY_1", "반찬"),
            ("숯불김", "24개", "2026-09-12", "PANTRY_1", "반찬"),
            ("김밥용 김", "1개", "2026-02-28", "PANTRY_1", "반찬"),
            ("미역-1", "1개", "2026-07-22", "PANTRY_1", "건어물"),
            ("미역-2", "1개", "", "PANTRY_1", "건어물"),
            ("사골 미역국 분말", "4개", "2026-09-11", "PANTRY_1", "간편식"),
            ("버섯 스프 분말", "3개", "2027-09-23", "PANTRY_1", "간편식"),
            ("감자전 믹스", "1개", "2026-05-22", "PANTRY_1", "간편식"),
            ("갈비 곰탕", "3개", "2026-12-28", "PANTRY_1", "간편식"),
            ("올리고당-1", "1개", "2026-12-13", "PANTRY_2", "양념"),
            ("올리고당-2", "1개", "2026-06-09", "PANTRY_2", "양념"),
            ("고체 카레 분말", "2개", "", "PANTRY_2", "양념"),
            ("간장 계란밥 양념", "4개", "", "PANTRY_2", "양념"),
            ("육수 1분링", "1개", "2027-08-03", "PANTRY_2", "양념"),
            ("멸치 육수 팩", "1개", "", "PANTRY_2", "양념"),
            ("떡볶이 소스", "5개", "2026-08-26", "PANTRY_2", "양념"),
            ("바닐라 잼", "1개", "2027-12-31", "PANTRY_2", "양념"),
            ("쇠고기 감치미", "1개", "2027-01-07", "PANTRY_2", "양념"),
            ("고춧가루", "1개", "2026-02-25", "PANTRY_2", "양념"),
            ("맛소금", "1개", "", "PANTRY_2", "양념"),
            ("순후추", "1개", "", "PANTRY_2", "양념"),
            ("흑후추", "2개", "", "PANTRY_2", "양념"),
            ("파슬리", "1개", "", "PANTRY_2", "양념"),
            ("구운 소금", "1개", "", "PANTRY_2", "양념"),
            ("참기름", "1개", "", "PANTRY_2", "양념"),
            ("볶음 참깨", "1개", "", "PANTRY_2", "양념"),
            ("백설탕", "1개", "", "PANTRY_2", "양념"),
            ("흑설탕", "1개", "", "PANTRY_2", "양념"),
            ("허브솔트 와사비맛", "1개", "", "PANTRY_2", "양념"),
            ("감자 전분", "1개", "2027-05-27", "PANTRY_2", "양념"),
            ("오리 스톡", "4개", "", "PANTRY_2", "양념"),
            ("치킨 스톡", "9개", "", "PANTRY_2", "양념"),
            ("카놀라유", "1개", "", "PANTRY_2", "양념"),
            ("아보카도 오일", "1개", "", "PANTRY_2", "양념"),
            ("망고잼", "1개", "", "PANTRY_2", "양념"),
            ("페페론치노", "1개", "", "PANTRY_2", "양념"),
            ("월계수 잎", "1개", "", "PANTRY_2", "양념"),
            ("병아리콩", "3kg", "", "PANTRY_3", "곡물"),
            ("햅쌀", "5kg", "", "PANTRY_3", "곡물"),
            ("잡곡", "5kg", "", "PANTRY_3", "곡물"),
            ("안성탕면", "8개", "2026-05-09", "PANTRY_3", "라면"),
            ("진짬뽕", "2개", "2026-05-28", "PANTRY_3", "라면"),
            ("서울 짜장", "1개", "2026-01-12", "PANTRY_3", "라면"),
            ("배홍동 비빔면", "4개", "2026-05-20", "PANTRY_3", "라면"),
            ("플라이밀 초코", "630g", "2027-05-26", "PANTRY_4", "헬스"),
            ("플라이밀 돌체라떼", "630g", "2027-05-15", "PANTRY_4", "헬스"),
            ("카스타드", "1개", "2026-03-08", "PANTRY_5", "간식"),
            ("마가렛트", "1개", "", "PANTRY_5", "간식"),
            ("밤양갱", "1개", "2026-04-09", "PANTRY_5", "간식"),
            ("아몬드 빼빼로", "1개", "2026-09-14", "PANTRY_5", "간식"),
            ("참쌀 누룽지맛", "15개", "2026-07-03", "PANTRY_5", "간식"),
            ("에너지바", "10개", "2026-06-06", "PANTRY_5", "간식"),
            ("쿠키", "1개", "2026-08-12", "PANTRY_5", "간식"),
            ("어성초", "1개", "2027-03-17", "PANTRY_5", "간식"),
            ("페페론치노 아라비아따", "1개", "2026-07-23", "FRIDGE", "소스"),
            ("바질 페스토", "1개", "2026-10-31", "FRIDGE", "소스"),
            ("명란 & 생크림", "1개", "2026-05-29", "FRIDGE", "소스"),
            ("양송이 & 치즈", "1개", "2026-05-16", "FRIDGE", "소스"),
            ("까르보나라", "1개", "2026-06-19", "FRIDGE", "소스"),
            ("갈릭 로제", "1개", "2026-07-15", "FRIDGE", "소스"),
            ("바질 토마토", "1개", "2026-08-24", "FRIDGE", "소스"),
            ("토마토 케찹", "1개", "2026-10-08", "FRIDGE", "소스"),
            ("와사비 마요네즈", "1개", "2026-03-06", "FRIDGE", "소스"),
            ("쓰리라차", "1개", "2026-07-23", "FRIDGE", "소스"),
            ("칠리 소스", "1개", "2027-03-04", "FRIDGE", "소스"),
            ("스테이크 소스", "1개", "2026-02-03", "FRIDGE", "소스"),
            ("저당 쌈장", "1개", "2026-06-11", "FRIDGE", "소스"),
            ("숯불매콤소스", "1개", "2026-06-14", "FRIDGE", "소스"),
            ("아이올리 마요네즈", "1개", "2026-04-14", "FRIDGE", "소스"),
            ("하프 마요네즈", "1개", "2026-06-21", "FRIDGE", "소스"),
            ("저당 허니머스타드", "1개", "2026-03-29", "FRIDGE", "소스"),
            ("저당 케챂", "1개", "2026-10-20", "FRIDGE", "소스"),
            ("알룰로스", "1개", "2027-01-24", "FRIDGE", "소스"),
            ("사과 식초", "1개", "2028-08-17", "FRIDGE", "소스"),
            ("국간장", "1개", "2027-04-28", "FRIDGE", "소스"),
            ("진간장", "1개", "2027-01-14", "FRIDGE", "소스"),
            ("굴소스", "1개", "2027-06-04", "FRIDGE", "소스"),
            ("맛술", "1개", "2026-12-23", "FRIDGE", "소스"),
            ("연두", "1개", "2026-12-05", "FRIDGE", "소스"),
            ("저당 간장", "1개", "2026-05-01", "FRIDGE", "소스"),
            ("멸치 액젓", "1개", "2026-09.06", "FRIDGE", "소스"),
            ("참소스", "2개", "2026-08-28", "FRIDGE", "소스"),
            ("닭볶음탕 양념", "1개", "2026-09-19", "FRIDGE", "소스"),
            ("배홍동 소스", "1개", "2026-05-12", "FRIDGE", "소스"),
            ("다진 마늘", "1개", "2026-01-18", "FRIDGE", "소스"),
            ("피클", "1개", "2027-07-24", "FRIDGE", "소스"),
            ("볶음 고추장", "1개", "2026-08-19", "FRIDGE", "소스"),
            ("파르미지아노 치즈", "1개", "2026-06-11", "FRIDGE", "소스"),
            ("고추장", "1개", "2026-05-06", "FRIDGE", "소스"),
            ("크림치즈", "1개", "2026-06-10", "FRIDGE", "소스"),
            ("딸기잼", "1개", "2026-07-22", "FRIDGE", "소스"),
            ("땅콩잼", "1개", "2026-09-24", "FRIDGE", "소스"),
            ("레몬즙", "1개", "2027-03-11", "FRIDGE", "소스"),
            ("고깃집 된장 양념", "1개", "2026-08-17", "FRIDGE", "소스"),
            ("밥 비빔 소스", "1개", "2027-08-03", "FRIDGE", "소스"),
            ("파마산 치즈 가루", "4개", "2026-09-14", "FRIDGE", "소스"),
            ("매실", "1개", "", "FRIDGE", "음료"),
            ("파워 에이드", "1개", "2026-12-20", "FRIDGE", "음료"),
            ("진로 토닉워터", "2개", "2026-11-15", "FRIDGE", "음료"),
            ("아몬드 브리즈", "1개", "2026-05-11", "FRIDGE", "음료"),
            ("까스 활명수", "2개", "2027-08-10", "FRIDGE", "음료"),
            ("호박즙", "14개", "2026-08-06", "FRIDGE", "음료"),
            ("카카오 그래놀라", "1개", "2026-07-13", "FRIDGE", "간식"),
            ("또띠아", "1개", "2026-05-03", "FRIDGE", "면류"),
            ("소면", "1개", "2027-05-21", "FRIDGE", "면류"),
            ("두부봉", "1개", "2026-01-08", "FRIDGE", "신선"),
            ("떡국떡", "1개", "2026-03-18", "FRIDGE", "신선"),
            ("실곤약", "1개", "2026-02-12", "FRIDGE", "신선"),
            ("체다치즈", "30개", "", "FRIDGE", "신선"),
            ("팽이 버섯", "1개", "", "FRIDGE", "신선"),
            ("새송이 버섯", "6개", "", "FRIDGE", "신선"),
            ("숙주", "1봉", "", "FRIDGE", "신선"),
            ("양배추", "1통", "", "FRIDGE", "신선"),
            ("양상추", "1통", "", "FRIDGE", "신선"),
            ("양파", "1망", "", "FRIDGE", "신선"),
            ("호박 고구마", "1봉", "", "FRIDGE", "신선"),
            ("배", "1개", "", "FRIDGE", "신선"),
            ("무생채", "1통", "", "FRIDGE", "반찬"),
            ("진미채", "1통", "", "FRIDGE", "반찬"),
            ("멸치 볶음", "1통", "", "FRIDGE", "반찬"),
            ("청포묵 무침", "1통", "", "FRIDGE", "반찬"),
            ("배추 김치", "1통", "", "FRIDGE", "반찬"),
            ("총각 김치", "1통", "", "FRIDGE", "반찬"),
            ("날계란", "20개", "", "FRIDGE", "신선"),
            ("구운란", "12개", "", "FRIDGE", "신선"),
            ("토마토", "1팩", "", "FRIDGE", "신선"),
            ("순수 고구마", "2개", "2026-02-28", "FRIDGE", "간식"),
            ("롤케이크", "1개", "", "FREEZER", "간식"),
            ("아이스크림 케이크", "1개", "", "FREEZER", "간식"),
            ("새우", "2개", "", "FREEZER", "해산물"),
            ("목살", "2개", "", "FREEZER", "육류"),
            ("오리고기", "1개", "", "FREEZER", "육류"),
            ("떡갈비", "1개", "", "FREEZER", "가공"),
            ("식빵", "1개", "", "FREEZER", "간식"),
            ("돼지고기 찌개용", "1개", "", "FREEZER", "육류"),
            ("돼지고기 카레용", "1개", "", "FREEZER", "육류"),
            ("우삼겹", "1개", "", "FREEZER", "육류"),
            ("점보 윙", "1개", "", "FREEZER", "가공"),
            ("조개", "2개", "", "FREEZER", "해산물"),
            ("칼국수면", "1개", "", "FREEZER", "면류"),
            ("갈치", "2개", "", "FREEZER", "해산물"),
            ("청양고추", "1봉", "", "FREEZER", "신선"),
            ("버터", "1개", "", "FREEZER", "소스"),
            ("치즈", "2개", "", "FREEZER", "신선"),
            ("스콘", "2개", "", "FREEZER", "간식"),
            ("만두", "4개", "", "FREEZER", "가공"),
            ("명란", "1개", "", "FREEZER", "해산물"),
            ("떡볶이 떡", "1봉", "", "FREEZER", "간식"),
            ("초콜릿", "1개", "", "FREEZER", "간식"),
            ("냉동 아보카도", "1개", "", "FREEZER", "신선"),
            ("냉동 블루베리", "1개", "", "FREEZER", "신선"),
            ("냉동 잡곡밥", "1개", "", "FREEZER", "곡물"),
            ("감자튀김", "1봉", "", "FREEZER", "가공"),
            ("탕수육", "2개", "", "FREEZER", "가공"),
            ("곤약 가래떡", "1개", "", "FREEZER", "간식"),
            ("폴라포", "1개", "", "FREEZER", "간식"),
            ("순살 아구", "1개", "", "FREEZER", "해산물"),
            ("닭 목살", "1개", "", "FREEZER", "육류"),
            ("LA 갈비", "4개", "", "FREEZER", "육류"),
            ("치마살", "1개", "", "FREEZER", "육류"),
            ("꽃등심", "1개", "", "FREEZER", "육류"),
            ("한우 불고기", "1개", "", "FREEZER", "육류"),
            ("삼겹살", "1개", "", "FREEZER", "육류"),
            ("미니 피자", "2개", "", "FREEZER", "가공"),
            ("닭가슴살", "4개", "", "FREEZER", "헬스"),
            ("주먹밥", "3개", "", "FREEZER", "가공")
        ]
        c.executemany("INSERT INTO inventory (name, qty, exp, storage, cat) VALUES (?, ?, ?, ?, ?)", init_inv)
        conn.commit()
    
    conn.close()

# --- Inventory API ---
@app.route('/api/inventory', methods=['GET'])
def get_inventory():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM inventory")
    rows = c.fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

@app.route('/api/inventory', methods=['POST'])
def add_item():
    data = request.get_json()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO inventory (name, qty, exp, storage, cat) VALUES (?, ?, ?, ?, ?)",
              (data.get('name'), data.get('qty', '1'), data.get('exp', ''), data.get('storage', 'FRIDGE'), data.get('cat', '기타')))
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return jsonify({"message": "Saved", "id": new_id})

@app.route('/api/inventory/<int:item_id>', methods=['PUT'])
def update_item(item_id):
    data = request.get_json()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        UPDATE inventory 
        SET name=?, qty=?, exp=?, storage=?, cat=?
        WHERE id=?
    """, (data['name'], data['qty'], data['exp'], data['storage'], data['cat'], item_id))
    conn.commit()
    conn.close()
    return jsonify({"message": "Updated"})

@app.route('/api/inventory/<int:item_id>', methods=['DELETE'])
def delete_item(item_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM inventory WHERE id=?", (item_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Deleted", "id": item_id})

# ✅ 수정됨: 숫자+문자(예: 3개, 500g)도 계산해주는 똑똑한 차감 API
@app.route('/api/inventory/use', methods=['POST'])
def use_ingredient():
    data = request.get_json()
    item_id = data.get('id')
    used_amount = int(data.get('amount', 1))

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT qty FROM inventory WHERE id=?", (item_id,))
    row = c.fetchone()
    
    if not row:
        conn.close()
        return jsonify({"status": "error"}), 404

    current_qty_str = str(row[0]) # "3개"
    
    # 정규식으로 숫자와 나머지 문자 분리 (예: "3개" -> 3, "개")
    match = re.match(r"(\d+)(.*)", current_qty_str)
    
    if match:
        current_num = int(match.group(1))
        suffix = match.group(2) # "개", "g", "봉" 등
        
        new_num = current_num - used_amount
        status = "updated"
        
        if new_num <= 0:
            status = "depleted" # 다 씀
            new_qty_str = "0" + suffix
        else:
            new_qty_str = f"{new_num}{suffix}" # 다시 합침 (예: "2개")
            c.execute("UPDATE inventory SET qty=? WHERE id=?", (new_qty_str, item_id))
            conn.commit()
    else:
        # 숫자로 시작하지 않는 경우 (예: "약간", "조금") -> 그냥 삭제 모드로 유도
        status = "ignored" 

    conn.close()
    return jsonify({"status": status, "id": item_id})

# --- 기타 API ---
@app.route('/api/storages', methods=['GET'])
def get_storages():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM storages")
    rows = c.fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

@app.route('/api/storages', methods=['POST'])
def add_storage():
    data = request.get_json()
    sid = f"LOC_{data.get('name')}"
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute("INSERT INTO storages (id, name, icon) VALUES (?, ?, ?)", (sid, data.get('name'), data.get('icon')))
        conn.commit()
    except: pass
    conn.close()
    return jsonify({"message": "Saved"})

@app.route('/api/categories', methods=['GET'])
def get_categories():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM categories")
    rows = c.fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

@app.route('/api/categories', methods=['POST'])
def add_category():
    data = request.get_json()
    cat_id = f"CAT_{data.get('name')}"
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute("INSERT INTO categories (id, name, icon) VALUES (?, ?, ?)", (cat_id, data.get('name'), data.get('icon')))
        conn.commit()
    except: pass
    conn.close()
    return jsonify({"message": "Saved"})

@app.route('/api/cart', methods=['GET'])
def get_cart():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM shopping_list")
    rows = c.fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

@app.route('/api/cart', methods=['POST'])
def add_to_cart():
    data = request.get_json()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO shopping_list (name, qty, storage, cat) VALUES (?, ?, ?, ?)",
              (data.get('name'), data.get('qty'), data.get('storage'), data.get('cat')))
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return jsonify({"message": "Added", "id": new_id})

@app.route('/api/cart/<int:item_id>', methods=['DELETE'])
def delete_from_cart(item_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM shopping_list WHERE id=?", (item_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Deleted", "id": item_id})

# --- 식단표 API (함께 저장 기능 포함) ---
@app.route('/api/meals', methods=['GET'])
def get_meals():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM meal_plan")
    rows = c.fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

@app.route('/api/meals', methods=['POST'])
def save_meal():
    data = request.get_json()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    owner_input = data['owner']
    # '함께'라면 targets 리스트에 둘 다 넣고, 아니면 해당 유저만 넣음
    targets = ['선주', '동수'] if owner_input == '함께' else [owner_input]

    for user in targets:
        c.execute("SELECT id FROM meal_plan WHERE date=? AND type=? AND owner=?", 
                  (data['date'], data['type'], user))
        exists = c.fetchone()
        
        if exists:
            c.execute("UPDATE meal_plan SET menu=? WHERE id=?", (data['menu'], exists[0]))
        else:
            c.execute("INSERT INTO meal_plan (date, type, menu, owner) VALUES (?, ?, ?, ?)", 
                      (data['date'], data['type'], data['menu'], user))
                      
    conn.commit()
    conn.close()
    return jsonify({"message": "Meal Saved"})

@app.route('/api/meals', methods=['DELETE'])
def delete_meal():
    date = request.args.get('date')
    meal_type = request.args.get('type')
    owner = request.args.get('owner')
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # '함께'라면 둘 다 삭제
    if owner == '함께':
        c.execute("DELETE FROM meal_plan WHERE date=? AND type=? AND owner IN ('선주', '동수')", (date, meal_type))
    else:
        c.execute("DELETE FROM meal_plan WHERE date=? AND type=? AND owner=?", (date, meal_type, owner))
        
    conn.commit()
    conn.close()
    return jsonify({"message": "Meal Deleted"})

if __name__ == '__main__':
    init_db()
    app.run(port=5001, debug=True)