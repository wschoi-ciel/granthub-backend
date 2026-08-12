# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import requests
import xmltodict
from datetime import datetime, timedelta

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 💡 발급받으신 디코딩 인증키를 꼭 넣어주세요!
API_KEY = "lDpqHKw03FVcEF6uH9+slbO+iI3vMLFLDhgYh2/3P8sSVXK2G3SvgBnLxE2wvClN4mrZaJk/xFpqof6z/vvGRA=="

def calculate_dday(end_date_str):
    if not end_date_str:
        return "상시"
    try:
        clean_date = end_date_str.replace("-", "").replace(".", "")[:8]
        target_date = datetime.strptime(clean_date, "%Y%m%d").date()
        today = datetime.now().date()
        delta = (target_date - today).days
        
        if delta < 0:
            return "마감"
        elif delta == 0:
            return "D-Day"
        else:
            return f"D-{delta}"
    except:
        return "확인필요"

@app.get("/api/grants")
def get_real_grants():
    url = "https://apis.data.go.kr/1421000/mssBizService_v2/getbizList_v2"
    today = datetime.now()
    start_date = (today - timedelta(days=90)).strftime("%Y-%m-%d")
    end_date = today.strftime("%Y-%m-%d")
    
    params = {
        "serviceKey": API_KEY,
        "pageNo": "1",
        "numOfRows": "30", # 조금 더 많이(30개) 가져오도록 늘렸습니다.
        "startDate": start_date,
        "endDate": end_date
    }
    
    try:
        response = requests.get(url, params=params)
        xml_data = response.text
        dict_data = xmltodict.parse(xml_data)
        
        items = dict_data.get('response', {}).get('body', {}).get('items', {}).get('item', [])
        
        if not items:
            return []
        if isinstance(items, dict):
            items = [items]
            
        grants = []
        for item in items:
            end_date = item.get('applicationEndDate')
            dday = calculate_dday(end_date)
            
            # 💡 [요청사항 반영] 마감된 공고는 보여주지 않고 건너뜁니다!
            if dday == "마감":
                continue
                
            title = item.get('title', '제목 없음')
            link = item.get('viewUrl', '#')
            # 💡 [요청사항 반영] 터미널에서 확인한 상세 내용(dataContents)을 가져옵니다.
            content = item.get('dataContents', '상세 내용이 제공되지 않았습니다.') 
            
            department = item.get('writerPosition', '')
            org_name = f"중소벤처기업부 {department}".strip()
            
            grants.append({
                "id": item.get('itemId', str(hash(title))),
                "title": title,
                "org": org_name,
                "dday": dday,
                "link": link,
                "content": content # 화면으로 넘겨줄 상세내용
            })
            
        return grants
        
    except Exception as e:
        print(f"데이터 수집 에러 상세: {e}")
        return [{"id": "error", "title": "중기부 API에서 공고를 불러오지 못했습니다.", "org": "시스템", "dday": "-", "link": "#"}]