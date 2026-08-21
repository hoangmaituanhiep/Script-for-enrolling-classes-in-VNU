import requests
from bs4 import BeautifulSoup
import time
from datetime import datetime

BASE_URL = "https://dangkyhoc.vnu.edu.vn"
COURSES_URL = f"{BASE_URL}/danh-sach-mon-hoc/1/1"

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html, */*; q=0.01',
    'Accept-Language': 'vi,en-US;q=0.9,en;q=0.8',
    'X-Requested-With': 'XMLHttpRequest',
    'Referer': f'{BASE_URL}/dang-ky-mon-hoc-nganh-1',
    'Cookie': None
}

def fetch_and_print_courses(session):
    current_time = datetime.now().strftime("%H:%M:%S")
    print(f"\n================ [{current_time}] ĐANG QUÉT MÔN MỞ ĐĂNG KÝ ================")
    
    try:
        response = session.post(COURSES_URL, timeout=20)
        response.encoding = 'utf-8'
        
        soup = BeautifulSoup(response.text, 'html.parser')
        rows = soup.find_all('tr')
        
        if not rows:
            print("[ERROR] Không tìm thấy dữ liệu. Cookie có thể đã hết hạn!")
            return False

        registerable_courses = []

        for row in rows:
            checkbox = row.find('input', {'type': 'checkbox'})
            if checkbox:
                cols = row.find_all('td')
                if cols:
                    col_data = [col.get_text(strip=True) for col in cols if col.get_text(strip=True)]
                    registerable_courses.append(col_data)

        if not registerable_courses:
            print("---> Hiện chưa có môn nào mở/có thể tích chọn.")
        else:
            print(f"---> PHÁT HIỆN {len(registerable_courses)} MÔN CÓ THỂ ĐĂNG KÝ:\n")
            for idx, course in enumerate(registerable_courses, 1):
                print(f"{idx}. {' | '.join(course)}")

        return True

    except requests.exceptions.RequestException as e:
        print(f"[ERROR] Lỗi mạng/kết nối: {e}")
        return True

if __name__ == '__main__':
    cookie = input("Nhập Cookie: ").strip()
    HEADERS['Cookie'] = cookie
    
    session = requests.Session()
    session.headers.update(HEADERS)
    
    while True:
        success = fetch_and_print_courses(session)
        if not success:
            break
            
        print("\n [INFO] Chờ 20 giây quét lại...")
        time.sleep(10)