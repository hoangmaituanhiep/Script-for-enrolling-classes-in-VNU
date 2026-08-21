import requests
from bs4 import BeautifulSoup
import re
import time
from typing import List, Dict, Optional, Tuple

BASE_URL = "https://dangkyhoc.vnu.edu.vn"

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html, */*; q=0.01', 
    'Accept-Language': 'vi,en-US;q=0.9,en;q=0.8',
    'X-Requested-With': 'XMLHttpRequest',
    'Referer': f'{BASE_URL}/dang-ky-mon-hoc-nganh-1',
    'Origin': BASE_URL,
    'Connection': 'keep-alive',
    'Cookie': None
}
class VNURegistrationPro:
    def __init__(self, cookie: str):
        self.session = requests.Session()
        headers = HEADERS.copy()
        headers['Cookie'] = cookie
        self.session.headers.update(headers)
        
        adapter = requests.adapters.HTTPAdapter(pool_connections=20, pool_maxsize=20)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    def _extract_all_potential_ids(self, row_tag) -> List[str]:
        if not row_tag:
            return []
        
        row_html = str(row_tag)
        
        potential_ids = []
        
        js_matches = re.findall(r'ChonMonHoc\s*\(\s*[\'\"]?(\d{5,8})[\'\"]?', row_html, re.I)
        potential_ids.extend(js_matches)
        
        chk_matches = re.findall(r'chk_?(\d{5,8})', row_html, re.I)
        potential_ids.extend(chk_matches)
        
        val_matches = re.findall(r'value=[\'\"]?(\d{5,8})[\'\"]?', row_html, re.I)
        potential_ids.extend(val_matches)

        if not potential_ids:
            inputs = row_tag.find_all('input')
            for inp in inputs:
                inp_html = str(inp)
                all_numbers = re.findall(r'\b(\d{5,8})\b', inp_html)
                potential_ids.extend(all_numbers)
                
        return list(dict.fromkeys(potential_ids))

    def _parse_response_message(self, response: requests.Response) -> str:
        try:
            data = response.json()
            if isinstance(data, dict):
                msg = data.get('Message') or data.get('message') or data.get('msg')
                if msg:
                    return str(msg)
                if 'Success' in data:
                    return "Thành công" if data['Success'] else "Thất bại (Server từ chối)"
            return str(data)
        except Exception:
            text = response.text.strip()
            if "login" in response.url.lower() or "đăng nhập" in text.lower():
                return "COOKIE_EXPIRED"
            soup = BeautifulSoup(text, 'html.parser')
            msg_tag = soup.find(class_=re.compile(r'message|alert|notification|error', re.I))
            if msg_tag:
                return msg_tag.text.strip()
            return text[:100] if text else "Phản hồi rỗng"

    def xem_mon_da_dang_ky(self) -> List[Dict]:
        url = f"{BASE_URL}/danh-sach-mon-hoc-da-dang-ky/1"
        print("\n[INFO] Đang đồng bộ danh sách môn đã đăng ký từ Server...")
        try:
            res = self.session.post(url, timeout=8)
            res.encoding = 'utf-8'
            
            if "login" in res.url.lower() or "đăng nhập" in res.text.lower():
                print("[ERROR] Cookie đã hết hạn! Vui lòng lấy Cookie mới.")
                return []

            soup = BeautifulSoup(res.text, 'html.parser')
            rows = soup.find_all('tr')
            courses = []
            res_text = []

            print("-> CÁC MÔN ĐÃ ĐĂNG KÝ THÀNH CÔNG:")
            
            stt = 1
            for row in rows:
                cols = row.find_all(['td', 'th'])
                if len(cols) >= 3 and row.find('td'): 
                    row_data = [col.text.strip() for col in cols if col.text.strip()]
                    
                    row_html = str(row)
                    match = re.search(r'huy-mon-hoc/(\d+)', row_html, re.I) or \
                            re.search(r'HuyMonHoc\s*\(\s*[\'\"]?(\d+)[\'\"]?', row_html, re.I) or \
                            re.search(r'value=[\'\"]?(\d+)[\'\"]?', row_html, re.I)
                    id_lop = match.group(1) if match else None

                    course_info = {
                        'stt': stt,
                        'id_lop': id_lop,
                        'raw_info': ' | '.join(row_data[1:5]) if len(row_data) >= 5 else ' | '.join(row_data)
                    }
                    courses.append(course_info)
                    
                    id_str = f" [ID Hủy: {id_lop}]" if id_lop else " [Không rõ ID]"
                    res_text.append(f" {stt:2d}. {course_info['raw_info']}{id_str}")
                    print(res_text[-1])
                    stt += 1
                    
            try:
                import os
                os.makedirs("classes", exist_ok=True)
                with open("classes/mon_da_dang_ky.txt", "w", encoding="utf-8") as output:
                    output.write("\n".join(res_text))
            except Exception as e:
                print(f"[WARNING] Không thể lưu file .txt: {e}")

            if not courses:
                print(" (Chưa ghi nhận môn nào trong danh sách đã đăng ký)")
            return courses

        except Exception as e:
            print(f"[ERROR] Lỗi khi lấy danh sách: {e}")
            return []

    def chon_mon_truc_tiep(self, id_lop: Optional[str], ma_mon: Optional[str] = None) -> Tuple[bool, str]:
        if not id_lop or not str(id_lop).strip():
            return False, "ID Lớp bị rỗng! Không thể gửi request chọn môn."

        id_lop = str(id_lop).strip()

        if ma_mon:
            try:
                url_tq = f"{BASE_URL}/kiem-tra-tien-quyet/{ma_mon}/1"
                self.session.post(url_tq, timeout=3)
            except Exception:
                pass

        url_chon = f"{BASE_URL}/chon-mon-hoc/{id_lop}/1/1/novalue"
        try:
            res = self.session.post(url_chon, timeout=5)
            
            if res.status_code == 500:
                return False, f"HTTP Error 500: Server VNU báo lỗi với ID {id_lop} (Có thể ID này không phải ID Lớp)."
                
            msg = self._parse_response_message(res)
            
            if msg == "COOKIE_EXPIRED":
                return False, "Cookie đã hết hạn!"
                
            if res.status_code == 200:
                return True, msg
            return False, f"HTTP Error {res.status_code}: {msg}"
            
        except Exception as e:
            return False, f"Lỗi kết nối: {e}"

    def tim_va_dang_ky_theo_ten(self, ten_hoac_ma: str):
        print(f"\n[INFO] Đang tìm kiếm '{ten_hoac_ma}' trong danh sách môn mở...")
        url_ds = f"{BASE_URL}/danh-sach-mon-hoc/1/1"
        
        try:
            res = self.session.post(url_ds, timeout=8)
            res.encoding = 'utf-8'
            soup = BeautifulSoup(res.text, 'html.parser')
            
            found_count = 0
            for row in soup.find_all('tr'):
                row_text = row.text.strip()
                if ten_hoac_ma.lower() in row_text.lower():
                    if not row.find(['input', 'button', 'a']):
                        continue
                    
                    found_count += 1
                    ma_mon_match = re.search(r'\b[A-Z]{3}\d{4}\b|\b\d{7}\b', row_text)
                    ma_mon = ma_mon_match.group(0) if ma_mon_match else None

                    print(f"\n[+] Phát hiện lớp phù hợp:")
                    print(f"    - Chi tiết : {row_text[:70]}...")
                    if ma_mon:
                        print(f"    - Mã Môn   : {ma_mon}")

                    potential_ids = self._extract_all_potential_ids(row)
                    
                    if not potential_ids:
                        print(f"[ERROR] Không tìm thấy chuỗi số nào đóng vai trò là ID Lớp trong mã HTML của dòng này.")
                        print(f"    -> [DEBUG HTML]: {str(row.find('input'))}")
                        continue

                    print(f"    - Tìm thấy các ID Lớp tiềm năng: {potential_ids}")
                    
                    success_overall = False
                    for p_id in potential_ids:
                        print(f"      * Đang thử với ID Lớp [{p_id}]...")
                        success, msg = self.chon_mon_truc_tiep(p_id, ma_mon)
                        print(f"        -> Kết quả : {msg}")
                        
                        if "500" not in msg and "rỗng" not in msg:
                            success_overall = True
                            break
                            
                    if not success_overall:
                        print("    [!] Tất cả các ID tiềm năng đều thất bại (hoặc không phải ID Lớp).")

            if found_count == 0:
                print(f"[ERROR] Không tìm thấy môn '{ten_hoac_ma}' có thể đăng ký (có thể lớp đã đầy/bị khóa).")

        except Exception as e:
            print(f"[ERROR] Lỗi khi tra cứu môn: {e}")

    def camp_mon_auto(self, id_lop: str, interval: float = 1.0, max_attempts: int = 100):
        if not id_lop or not id_lop.strip():
            print("[ERROR] ID Lớp không được để trống!")
            return

        print(f"\nBắt đầu tự động gửi request cho ID Lớp: {id_lop}")
        print(f"   - Tần suất: {interval} giây/lần")
        print(f"   - Tối đa   : {max_attempts} lần thử (Bấm Ctrl+C để dừng sớm)\n")
        
        attempt = 0
        try:
            while attempt < max_attempts:
                attempt += 1
                timestamp = time.strftime("%H:%M:%S")
                
                success, msg = self.chon_mon_truc_tiep(id_lop)
                print(f"[{timestamp}] Lần {attempt}/{max_attempts} | ID: {id_lop} -> Phản hồi: {msg}")
                
                if "thành công" in msg.lower() or "đã chọn" in msg.lower():
                    print(f"\n[INFO] Đăng ký thành công ID lớp {id_lop} ở lần thử thứ {attempt}!")
                    break
                elif msg == "Cookie đã hết hạn!":
                    print("\n[ERROR] Dừng Camp do Cookie đã hết hạn.")
                    break
                    
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\n[INFO] Đã dừng Camp môn theo yêu cầu người dùng.")

    def huy_mon_hoc(self, id_lop: str) -> bool:
        if not id_lop or not str(id_lop).strip():
            print("[ERROR] ID Lớp để hủy không hợp lệ!")
            return False

        print(f"\n[INFO] ĐANG THỰC HIỆN CHUỖI 4 REQUEST HỦY MÔN (ID: {id_lop})...")
        try:
            u1 = f"{BASE_URL}/huy-mon-hoc/{id_lop}/1/1"
            r1 = self.session.post(u1, timeout=8)
            msg1 = self._parse_response_message(r1)
            print(f"  [1/4] POST Huy môn -> Status: {r1.status_code} ({msg1})")

            u2 = f"{BASE_URL}/xac-nhan-dang-ky/1"
            r2 = self.session.post(u2, timeout=8)
            print(f"  [2/4] POST Xác nhận -> Status: {r2.status_code}")

            u3 = f"{BASE_URL}/danh-sach-mon-hoc/1/1"
            r3 = self.session.post(u3, timeout=8)
            print(f"  [3/4] Đồng bộ DS môn khả dụng -> Status: {r3.status_code}")

            u4 = f"{BASE_URL}/danh-sach-mon-hoc-da-dang-ky/1"
            r4 = self.session.post(u4, timeout=8)
            print(f"  [4/4] Đồng bộ DS môn đã đăng ký -> Status: {r4.status_code}")

            print(f"\n[INFO] Đã hoàn tất chuỗi hủy môn ID {id_lop}.")
            return True

        except Exception as e:
            print(f"[ERROR] Lỗi khi gửi request hủy môn: {e}")
            return False

    def ghi_nhan_va_chot(self):
        url = f"{BASE_URL}/xac-nhan-dang-ky/1"
        print("\n[INFO] ĐANG GỬI LỆNH GHI NHẬN CHỐT MÔN LÊN SERVER VNU...")
        try:
            res = self.session.post(url, timeout=12)
            msg = self._parse_response_message(res)
            
            if res.status_code == 200:
                print(f"[INFO] GHI NHẬN THÀNH CÔNG! Phản hồi: {msg}")
            else:
                print(f"[ERROR] Lỗi ghi nhận: {res.status_code} - {msg}")

        except Exception as e:
            print(f"[ERROR] Lỗi kết nối ghi nhận: {e}")


def main_menu():
    cookie = input("-> Nhập Cookie: ").strip()
    if not cookie:
        print("[ERROR] Cookie không được để trống!")
        return

    tool = VNURegistrationPro(cookie)

    while True:
        print("\n1. Xem danh sách môn ĐÃ ĐĂNG KÝ")
        print("2. Chọn môn theo TÊN / MÃ MÔN")
        print("3. Chọn môn bằng ID LỚP")
        print("4. CAMP MÔN AUTO (Treo máy đăng ký liên tục)")
        print("5. HỦY MÔN HỌC")
        print("6. GHI NHẬN VÀ CHỐT MÔN")
        print("0. Thoát")
        
        choice = input("\n-> Nhập lựa chọn (0-6): ").strip()

        if choice == '1':
            tool.xem_mon_da_dang_ky()

        elif choice == '2':
            query = input("Nhập tên lớp hoặc mã môn (VD: FLF1107, Tiếng Anh...): ").strip()
            if query:
                tool.tim_va_dang_ky_theo_ten(query)

        elif choice == '3':
            id_lop = input("Nhập trực tiếp ID Lớp (VD: 123456): ").strip()
            if id_lop:
                success, msg = tool.chon_mon_truc_tiep(id_lop)
                print(f"\n[INFO] Kết quả: {msg}")

        elif choice == '4':
            id_lop = input("Nhập ID Lớp cần Camp: ").strip()
            interval = input("Nhập thời gian giãn cách (giây, mặc định 1.0): ").strip()
            interval_val = float(interval) if interval else 1.0
            if id_lop:
                tool.camp_mon_auto(id_lop, interval=interval_val)

        elif choice == '5':
            courses = tool.xem_mon_da_dang_ky()
            if courses:
                inp = input("\nNhập STT muốn hủy (hoặc gõ thẳng ID Lớp): ").strip()
                target_id = None
                
                if inp.isdigit():
                    stt_val = int(inp)
                    matched = [c for c in courses if c['stt'] == stt_val]
                    if matched and matched[0]['id_lop']:
                        target_id = matched[0]['id_lop']
                    else:
                        target_id = inp

                if target_id:
                    confirm = input(f"Xác nhận hủy môn có ID {target_id}? (y/n): ").strip().lower()
                    if confirm == 'y':
                        tool.huy_mon_hoc(target_id)

        elif choice == '6':
            confirm = input("Bạn có chắc muốn GHI NHẬN? (Server sẽ chốt phiếu và đóng Session Cookie này) (y/n): ").strip().lower()
            if confirm == 'y':
                tool.ghi_nhan_va_chot()
                break

        elif choice == '0':
            print("Đã thoát chương trình.")
            break
        else:
            print("[ERROR] Lựa chọn không hợp lệ!")

if __name__ == '__main__':
    main_menu()