import requests
from bs4 import BeautifulSoup

BASE_URL = "https://dangkyhoc.vnu.edu.vn"  
COURSES_URL = f"{BASE_URL}/danh-sach-mon-hoc/1/1"  

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html, */*; q=0.01',
    'Accept-Language': 'vi,en-US;q=0.9,en;q=0.8',
    'X-Requested-With': 'XMLHttpRequest',
    'Referer': f'{BASE_URL}/dang-ky-mon-hoc-nganh-1',
    'Cookie': '_gid=GA1.3.88077482.1787208744; __RequestVerificationToken=NfTP_-W-U-SGk2x0rEPveKf0cf6AE_UruHQXN766-dH0-j-6SnVadn4r97E_6BW1Tdx1pmHwNA8mQu0n0T1EYxWY-9o1; ASP.NET_SessionId=pi4mcxtoxmdofxjyl4owlo3s; _gat=1; _ga=GA1.1.260695873.1787208744; _ga_M0LRYQLRVC=GS2.1.s1787229610$o2$g1$t1787230659$j60$l0$h0; _ga_TWJDHBTXLL=GS2.3.s1787230659$o4$g0$t1787230659$j60$l0$h0'
}

def fetch_and_export_html():
    session = requests.Session()
    session.headers.update(HEADERS)
    
    print("Đang gửi POST request lấy danh sách môn...")
    response = session.post(COURSES_URL, timeout=10)
    response.encoding = 'utf-8'
    
    soup = BeautifulSoup(response.text, 'html.parser')
    rows = soup.find_all('tr')
    
    if not rows:
        print("❌ Không tìm thấy môn học. Vui lòng kiểm tra lại Cookie.")
        return

    html_template = """<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <title>Danh Sách Môn Học VNU</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background-color: #f4f6f9; }
        h2 { color: #0056b3; }
        .note { margin-bottom: 15px; font-size: 14px; }
        .badge-green { background: #28a745; color: white; padding: 4px 8px; border-radius: 4px; font-weight: bold; }
        table { border-collapse: collapse; width: 100%; background: #ffffff; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        th, td { border: 1px solid #dddddd; padding: 10px; text-align: left; }
        th { background-color: #0056b3; color: white; }
        
        tr.can-register { background-color: #e6f4ea !important; font-weight: 500; }
        tr.can-register:hover { background-color: #c8e6c9 !important; }
        
        /* Môn không đăng ký được */
        tr.cannot-register { color: #6c757d; }
        input[type="checkbox"] { transform: scale(1.3); cursor: pointer; }
    </style>
</head>
<body>
    <h2>Danh Sách Môn Học VNU</h2>
    <table>
"""

    table_content = ""
    registerable_count = 0

    for row in rows:
        cols = row.find_all(['td', 'th'])
        if not cols:
            continue
            
        checkbox = row.find('input', {'type': 'checkbox'})
        is_registerable = checkbox is not None
        
        if is_registerable:
            registerable_count += 1
            tr_class = 'class="can-register"'
        else:
            tr_class = 'class="cannot-register"' if row.find('td') else ''

        table_content += f"        <tr {tr_class}>\n"
        for col in cols:
            tag = col.name
            cell_html = col.decode_contents().strip()
            table_content += f"            <{tag}>{cell_html}</{tag}>\n"
        table_content += "        </tr>\n"

    full_html = html_template + table_content + """    </table>
</body>
</html>"""

    with open("classes/vnu_courses.html", "w", encoding="utf-8") as f:
        f.write(full_html)
        
    print(f"Thành công")
    print(f"- Tổng số dòng: {len(rows)}")
    print(f"- Số môn CÓ THỂ ĐĂNG KÝ (có Checkbox): {registerable_count}")
    print(f"- Đã xuất ra file: 'classes/vnu_courses.html'")

if __name__ == '__main__':
    fetch_and_export_html()