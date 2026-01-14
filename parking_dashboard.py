import streamlit as st
import pandas as pd
import json
import os
import random
import time
from datetime import datetime, timedelta, date

# --- 檔案資料庫設定 ---
DB_FILE = "parking_system_v8.json"

# --- 1. 基礎資料結構 ---
DEFAULT_DATA = {
    "capacity": {
        "B1": {"car": 23, "moto": 3004, "big_bus": 5, "medium_bus": 11, "heavy_moto": 4},
        "B2": {"car": 456},
        "B3": {"car": 499}
    },
    "occupancy": {
        "B1": {"car": 10, "moto": 1500, "big_bus": 1, "medium_bus": 3, "heavy_moto": 2},
        "B2": {"car": 300},
        "B3": {"car": 120}
    },
    "env": {
        "weather": "陰天",
        "rain_prob": 20,
        "aqi": 42,
        "traffic_exit_a": "壅塞", 
        "traffic_exit_b": "順暢", 
        "broadcast_msg": "", 
        "last_update": ""
    },
    "validations": [],
    "rentals": []
}

def load_data():
    if not os.path.exists(DB_FILE):
        return DEFAULT_DATA
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

st.set_page_config(page_title="新北第二行政中心 - 智慧停管 V8", page_icon="🏢", layout="wide")

def main():
    data = load_data()
    current_time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    data['env']['last_update'] = current_time_str

    with st.sidebar:
        st.header("⚙️ 系統控制中心")
        if st.button("🔄 手動更新數據", use_container_width=True):
            data['env']['rain_prob'] = random.randint(0, 30)
            save_data(data)
            st.rerun()
            
        auto_refresh = st.checkbox("啟用 30秒自動更新")
        if auto_refresh:
            time.sleep(30)
            st.rerun()

        st.divider()
        role = st.radio("請選擇操作介面", [
            "1. 民眾端 (資訊看板)", 
            "2. 櫃台端 (洽公登記)", 
            "3. 申請端 (月租登記)", 
            "4. 管理端 (後台廣播與審核)"
        ])

    if data['env']['broadcast_msg']:
        st.warning(f"📢 **【重要廣播】**：{data['env']['broadcast_msg']}")

    # =========================================================
    # 1. 民眾端
    # =========================================================
    if role == "1. 民眾端 (資訊看板)":
        st.title("🅿️ 新北市第二行政大樓 - 即時資訊")
        st.caption(f"最後更新：{data['env']['last_update']}")

        with st.container(border=True):
            c1, c2, c3 = st.columns(3)
            c1.metric("🌤️ 天氣 / AQI", f"{data['env']['weather']} (AQI {data['env']['aqi']})", f"降雨 {data['env']['rain_prob']}%")
            c2.metric("🚇 捷運先嗇宮", "正常營運", "往台北 3 min")
            c3.metric("🚌 公車動態", "299 路線", "進站中")

        st.subheader("🚦 出口路況偵測")
        col_exit_a, col_exit_b = st.columns(2)
        with col_exit_a:
            status_a = data['env']['traffic_exit_a']
            color_a = "red" if status_a == "壅塞" else "green"
            st.markdown(f"<div style='border:2px solid {color_a};padding:10px;text-align:center;color:{color_a}'><h3>出口A：往重新路</h3><h1>{status_a}</h1></div>", unsafe_allow_html=True)
        with col_exit_b:
            status_b = data['env']['traffic_exit_b']
            color_b = "red" if status_b == "壅塞" else "green"
            st.markdown(f"<div style='border:2px solid {color_b};padding:10px;text-align:center;color:{color_b}'><h3>出口B：往光復路</h3><h1>{status_b}</h1></div>", unsafe_allow_html=True)

        st.divider()
        st.subheader("🚗 各樓層剩餘車位")
        r1, r2, r3 = st.columns(3)
        r1.info(f"B1 機車剩餘：{data['capacity']['B1']['moto'] - data['occupancy']['B1']['moto']}")
        r2.success(f"B2 汽車剩餘：{data['capacity']['B2']['car'] - data['occupancy']['B2']['car']}")
        r3.success(f"B3 汽車剩餘：{data['capacity']['B3']['car'] - data['occupancy']['B3']['car']}")

    # =========================================================
    # 2. 櫃台端 (重點更新：時間段選擇)
    # =========================================================
    elif role == "2. 櫃台端 (洽公登記)":
        st.title("💻 洽公車輛折抵登記系統")
        
        with st.form("validation_form_v8"):
            st.subheader("1. 訪客與單位資訊")
            c_input1, c_input2 = st.columns(2)
            with c_input1:
                visit_unit = st.selectbox("受訪單位", ["衛生局", "交通局", "警察局", "消防局", "其他"])
                visit_type = st.radio("折抵類型", ["一般洽公 (限時免費)", "貴賓/公務 (全日免費)"])
            
            with c_input2:
                visit_date = st.date_input("登記日期", datetime.now())
                
                # --- 新增：時間段選擇邏輯 ---
                st.write("🕒 **設定停車時段**")
                t_col1, t_col2 = st.columns(2)
                with t_col1:
                    start_time = st.time_input("開始時間", datetime.now().time())
                with t_col2:
                    # 預設結束時間為 1 小時後
                    default_end = (datetime.now() + timedelta(hours=1)).time()
                    end_time = st.time_input("結束時間", default_end)
                
                # 自動計算時數
                dummy_date = date.today()
                dt_start = datetime.combine(dummy_date, start_time)
                dt_end = datetime.combine(dummy_date, end_time)
                
                if dt_end < dt_start:
                    st.error("⚠️ 結束時間不能早於開始時間！")
                    duration = 0
                else:
                    duration = (dt_end - dt_start).total_seconds() / 3600
                    st.caption(f"⏱️ 系統自動計算：共計 **{duration:.1f}** 小時")

            st.markdown("---")
            st.write("🚙 **車牌輸入 (支援多筆批次)**")
            raw_plates = st.text_area("車牌清單 (換行輸入)", height=100)

            submitted = st.form_submit_button("✅ 確認登記")

            if submitted and raw_plates and duration > 0:
                plate_list = raw_plates.replace(",", "\n").split("\n")
                plate_list = [p.strip().upper() for p in plate_list if p.strip()]
                
                count = 0
                for p in plate_list:
                    new_record = {
                        "time_log": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "unit": visit_unit,
                        "type": visit_type,
                        "plate": p,
                        "visit_date": str(visit_date),
                        "time_range": f"{start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}",
                        "hours_total": round(duration, 1)
                    }
                    data['validations'].insert(0, new_record)
                    count += 1
                
                save_data(data)
                st.success(f"成功登錄 {count} 筆！")
                st.dataframe(pd.DataFrame(data['validations']).head(count))

    # =========================================================
    # 3. 申請端 (月租)
    # =========================================================
    elif role == "3. 申請端 (月租登記)":
        st.title("📝 停車場月租線上申請")
        with st.form("rental_form_v8"):
            c1, c2 = st.columns(2)
            with c1:
                app_name = st.text_input("真實姓名")
                app_id = st.text_input("身分證字號")
                app_unit = st.text_input("服務單位")
            with c2:
                app_plate = st.text_input("車牌號碼").upper()
                app_phone = st.text_input("手機號碼")
                app_type = st.selectbox("申請方案", ["請選擇...", "🔷 公務員 - 汽車月租", "🔷 公務員 - 機車月租", "🔶 一般民眾 - 汽車全日"])
            
            if st.form_submit_button("送出申請"):
                if app_name and "請選擇" not in app_type:
                    new_app = {"date": str(datetime.now().date()), "name": app_name, "id": app_id, "unit": app_unit, "plate": app_plate, "type": app_type, "status": "待審核"}
                    data['rentals'].append(new_app)
                    save_data(data)
                    st.success("申請已送出！")
                else:
                    st.error("請填寫完整資訊")

    # =========================================================
    # 4. 管理端 (後台)
    # =========================================================
    elif role == "4. 管理端 (後台廣播與審核)":
        st.title("📊 智慧營運管理後台")
        
        with st.expander("📢 廣播控制台", expanded=True):
            col_b1, col_b2 = st.columns([3, 1])
            with col_b1:
                new_msg = st.text_input("輸入廣播內容", value=data['env']['broadcast_msg'])
            with col_b2:
                st.write("")
                st.write("")
                if st.button("發送廣播", type="primary"):
                    data['env']['broadcast_msg'] = new_msg
                    save_data(data)
                    st.rerun()

        st.divider()
        st.subheader("📋 月租申請審核 (無加密)")
        if data['rentals']:
            st.data_editor(pd.DataFrame(data['rentals']), use_container_width=True)
        else:
            st.write("無待審核案件")

        st.subheader("📂 今日洽公紀錄")
        if data['validations']:
            st.dataframe(pd.DataFrame(data['validations']))

if __name__ == "__main__":
    main()
