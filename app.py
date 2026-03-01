import streamlit as st
import json
import os
import plotly.express as px
import pandas as pd
from fpdf import FPDF
from arabic_reshaper import reshape
from bidi.algorithm import get_display

# Constants
FONT_PATH = "Amiri-Regular.ttf"
REPORTS_FILE = "reports.json"

# Utility for Arabic text in PDF
def process_arabic(text):
    if not text:
        return ""
    # Remove newlines for reshaping as it might cause issues in some versions
    text = text.replace('\n', ' ')
    reshaped_text = reshape(text)
    bidi_text = get_display(reshaped_text)
    return bidi_text

class PDF(FPDF):
    def __init__(self):
        super().__init__()
        self.add_font("Amiri", "", FONT_PATH)

    def header(self):
        if os.path.exists("image.png"):
            self.image("image.png", 10, 8, 33)

        self.set_font("Amiri", "", 16)
        title = process_arabic("تقرير تفتيش حفارة غاز")
        company = process_arabic("شركة البترول الوطنية")
        engineer = process_arabic("المهندس سليم الصمادي")

        self.cell(0, 10, company, ln=True, align='C')
        self.cell(0, 10, title, ln=True, align='C')
        self.set_font("Amiri", "", 12)
        self.cell(0, 10, engineer, ln=True, align='C')
        self.ln(15)

    def footer(self):
        self.set_y(-15)
        self.set_font("Amiri", "", 10)
        page_num = process_arabic(f"صفحة {self.page_no()}")
        self.cell(0, 10, page_num, align='C')

def save_report(data):
    reports = []
    if os.path.exists(REPORTS_FILE):
        with open(REPORTS_FILE, "r", encoding="utf-8") as f:
            try:
                reports = json.load(f)
            except:
                reports = []
    reports.append(data)
    with open(REPORTS_FILE, "w", encoding="utf-8") as f:
        json.dump(reports, f, ensure_ascii=False, indent=4)

def load_all_reports():
    if os.path.exists(REPORTS_FILE):
        with open(REPORTS_FILE, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except:
                return []
    return []

def main():
    st.set_page_config(page_title="نظام التفتيش على الحفارات", layout="wide")

    # Arabic CSS for Right-to-Left and better alignment
    st.markdown("""
        <style>
        .main {
            direction: rtl;
            text-align: right;
        }
        [data-testid="stSidebar"] {
            direction: rtl;
        }
        div[data-testid="stText"] {
            text-align: right;
        }
        label {
            justify-content: right !important;
            text-align: right !important;
            width: 100%;
        }
        .stButton>button {
            width: 100%;
        }
        /* Fix radio button alignment */
        div[data-testid="stRadio"] > label {
            display: block;
            text-align: right;
        }
        div[role="radiogroup"] {
            flex-direction: row-reverse;
            justify-content: flex-start;
        }
        </style>
    """, unsafe_allow_html=True)

    # Branding Header
    col_logo1, col_logo2 = st.columns([1, 4])
    with col_logo1:
        if os.path.exists("image.png"):
            st.image("image.png", width=150)
    with col_logo2:
        st.title("نظام التفتيش على الحفارات")
        st.subheader("شركة البترول الوطنية")
        st.write("### المهندس سليم الصمادي")

    # Tabs
    tab1, tab2, tab3 = st.tabs(["لوحة التحكم", "تفتيش جديد", "سجل التقارير"])

    with tab1:
        st.write("### ملخص التفتيش العام")
        saved_reports = load_all_reports()
        if not saved_reports:
            st.info("لا توجد تقارير محفوظة حالياً.")
        else:
            st.write(f"إجمالي التقارير: {len(saved_reports)}")

            # Aggregate stats
            all_statuses = []
            for rep in saved_reports:
                res = rep.get("results", {})
                for cat, items in res.items():
                    for item, details in items.items():
                        all_statuses.append(details.get("status"))

                customs = rep.get("custom_checks", [])
                for c in customs:
                    all_statuses.append(c.get("status"))

            if all_statuses:
                df_stats = pd.DataFrame(all_statuses, columns=["Status"])
                status_counts = df_stats["Status"].value_counts().reset_index()
                status_counts.columns = ["الحالة", "العدد"]

                fig = px.pie(status_counts, values="العدد", names="الحالة",
                             title="توزيع نتائج التفتيش (كافة التقارير)",
                             color="الحالة",
                             color_discrete_map={"مطابق": "green", "غير مطابق": "red", "غير ينطبق": "gray"})
                st.plotly_chart(fig, on_select="ignore")

    with tab2:
        # Basic Info
        col1, col2 = st.columns(2)
        with col1:
            rig_name = st.text_input("اسم الحفارة المخصص", value=st.session_state.get('current_report', {}).get('rig_name', ""))
            inspector_name = st.text_input("اسم الشخص الذي قام بالتفتيش", value=st.session_state.get('current_report', {}).get('inspector', ""))
        with col2:
            location = st.text_input("موقع الحفارة والبئر ورقمه", value=st.session_state.get('current_report', {}).get('location', ""))
            inspection_date = st.date_input("تاريخ التفتيش")

        # Inspection Categories
        categories = {
            "مكونات الحفارة": ["المحركات", "المضخات", "نظام الرفع", "نظام الدوران", "مانع الانفجار (BOP)"],
            "البيئة": ["التخلص من النفايات", "منع التسرب", "النظافة العامة"],
            "معدات السلامة": ["طفايات الحريق", "أجهزة كشف الغاز", "صندوق الإسعافات الأولية", "أدوات الوقاية الشخصية"],
            "الرافعات": ["جاهزية الرافعة", "أسلاك الرفع", "صلاحية المشغل"],
            "المركبات": ["الجاهزية الميكانيكية", "أدوات السلامة بالمركبة", "رخص القيادة"],
            "الغذاء والأمن الغذائي": ["طريقة التخزين", "نظافة المطبخ", "صلاحية المواد الغذائية"],
            "الشهادات والوثائق": ["الشهادات الصحية", "شهادات المعايرة", "شهادة الحفار", "شهادة رئيس الحفارة", "الرخص المطلوبة"]
        }

        results = {}
        saved_results = st.session_state.get('current_report', {}).get('results', {})

        for cat, items in categories.items():
            with st.expander(cat, expanded=True):
                cat_results = {}
                for item in items:
                    cols = st.columns([2, 1, 2])
                    saved_item = saved_results.get(cat, {}).get(item, {})
                    with cols[0]:
                        status = st.radio(f"حالة {item}", ["مطابق", "غير مطابق", "غير ينطبق"],
                                         index=["مطابق", "غير مطابق", "غير ينطبق"].index(saved_item.get("status", "مطابق")),
                                         key=f"{cat}_{item}")
                    with cols[2]:
                        comment = st.text_input(f"ملاحظات {item}", value=saved_item.get("comment", ""), key=f"comment_{cat}_{item}")
                    cat_results[item] = {"status": status, "comment": comment}
                results[cat] = cat_results

        # Custom Inspections
        st.write("### فحوصات مخصصة إضافية")
        if 'custom_checks' not in st.session_state:
            st.session_state.custom_checks = []

        def add_custom():
            st.session_state.custom_checks.append({"name": "", "status": "مطابق", "comment": ""})

        if st.button("إضافة فحص مخصص"):
            add_custom()

        for i, custom in enumerate(st.session_state.custom_checks):
            c_cols = st.columns([2, 1, 2])
            with c_cols[0]:
                st.session_state.custom_checks[i]["name"] = st.text_input(f"اسم الفحص {i+1}", value=custom["name"], key=f"custom_name_{i}")
            with c_cols[1]:
                st.session_state.custom_checks[i]["status"] = st.radio(f"الحالة {i+1}", ["مطابق", "غير مطابق", "غير ينطبق"],
                                                                    index=["مطابق", "غير مطابق", "غير ينطبق"].index(custom["status"]),
                                                                    key=f"custom_status_{i}")
            with c_cols[2]:
                st.session_state.custom_checks[i]["comment"] = st.text_input(f"ملاحظات {i+1}", value=custom["comment"], key=f"custom_comment_{i}")

        # References
        st.write("### المراجع")
        default_refs = "1. API Standards\n2. IADC Regulations\n3. NPC Safety Manual"
        references = st.text_area("المراجع المعتمدة", value=st.session_state.get('current_report', {}).get('references', default_refs))

        # Actions
        col_btn1, col_btn2 = st.columns(2)

        report_data = {
            "rig_name": rig_name,
            "inspector": inspector_name,
            "location": location,
            "date": str(inspection_date),
            "results": results,
            "custom_checks": st.session_state.custom_checks,
            "references": references,
            "signature": "Eng. Saleem Al-Smadi / المهندس سليم الصمادي"
        }

        with col_btn1:
            if st.button("حفظ التقرير"):
                save_report(report_data)
                st.success("تم حفظ التقرير بنجاح")

        with col_btn2:
            if st.button("تصدير PDF"):
                try:
                    pdf = PDF()
                    pdf.add_page()
                    pdf.set_font("Amiri", "", 12)

                    # Basic Info Box
                    pdf.set_fill_color(245, 245, 245)
                    pdf.rect(10, pdf.get_y(), 190, 45, 'F')
                    pdf.cell(0, 10, process_arabic(f"اسم الحفارة: {rig_name}"), ln=True, align='R')
                    pdf.cell(0, 10, process_arabic(f"المفتش: {inspector_name}"), ln=True, align='R')
                    pdf.cell(0, 10, process_arabic(f"الموقع: {location}"), ln=True, align='R')
                    pdf.cell(0, 10, process_arabic(f"التاريخ: {inspection_date}"), ln=True, align='R')
                    pdf.ln(10)

                    # Table Header
                    pdf.set_draw_color(50, 50, 50)
                    pdf.set_line_width(0.5)
                    pdf.set_fill_color(200, 220, 255)
                    pdf.cell(60, 10, process_arabic("ملاحظات"), 1, 0, 'C', 1)
                    pdf.cell(30, 10, process_arabic("الحالة"), 1, 0, 'C', 1)
                    pdf.cell(100, 10, process_arabic("البند"), 1, 1, 'C', 1)

                    for cat, items in results.items():
                        pdf.set_fill_color(230, 230, 230)
                        pdf.set_font("Amiri", "", 13)
                        pdf.cell(190, 10, process_arabic(cat), 1, 1, 'R', 1)
                        pdf.set_font("Amiri", "", 11)
                        for item, details in items.items():
                            # Check for page break
                            if pdf.get_y() > 260:
                                pdf.add_page()
                            pdf.cell(60, 10, process_arabic(details["comment"]), 1, 0, 'R')
                            # Color coding status
                            status_text = details["status"]
                            if status_text == "غير مطابق":
                                pdf.set_text_color(255, 0, 0)
                            elif status_text == "مطابق":
                                pdf.set_text_color(0, 128, 0)
                            else:
                                pdf.set_text_color(0, 0, 0)
                            pdf.cell(30, 10, process_arabic(status_text), 1, 0, 'C')
                            pdf.set_text_color(0, 0, 0)
                            pdf.cell(100, 10, process_arabic(item), 1, 1, 'R')

                    # Custom Checks in PDF
                    if st.session_state.custom_checks:
                        pdf.set_fill_color(240, 240, 240)
                        pdf.cell(190, 10, process_arabic("فحوصات مخصصة"), 1, 1, 'R', 1)
                        for custom in st.session_state.custom_checks:
                            if custom["name"]:
                                pdf.cell(60, 10, process_arabic(custom["comment"]), 1, 0, 'R')
                                pdf.cell(40, 10, process_arabic(custom["status"]), 1, 0, 'R')
                                pdf.cell(90, 10, process_arabic(custom["name"]), 1, 1, 'R')

                    pdf.ln(10)
                    pdf.set_font("Amiri", "", 14)
                    pdf.cell(0, 10, process_arabic("المراجع:"), ln=True, align='R')
                    pdf.set_font("Amiri", "", 12)
                    for ref in references.split('\n'):
                        if ref.strip():
                            pdf.cell(0, 8, process_arabic(ref), ln=True, align='R')

                    pdf.ln(15)
                    pdf.cell(0, 10, process_arabic("توقيع المهندس سليم الصمادي"), ln=True, align='L')
                    pdf.cell(0, 10, process_arabic("شركة البترول الوطنية"), ln=True, align='L')

                    pdf_data = pdf.output()
                    st.download_button(
                        label="تحميل ملف PDF",
                        data=pdf_data,
                        file_name=f"Rig_Inspection_{rig_name}.pdf",
                        mime="application/pdf"
                    )
                except Exception as e:
                    st.error(f"حدث خطأ أثناء إنشاء ملف PDF: {e}")

    with tab3:
        st.write("### سجل التقارير المحفوظة")
        if saved_reports:
            for i, rep in enumerate(saved_reports):
                col_rep1, col_rep2 = st.columns([3, 1])
                with col_rep1:
                    st.write(f"**{rep.get('rig_name')}** - {rep.get('date')} (المفتش: {rep.get('inspector')})")
                with col_rep2:
                    if st.button("عرض التقرير", key=f"view_{i}"):
                        st.session_state.current_report = rep
                        st.session_state.custom_checks = rep.get("custom_checks", [])
                        # We might need a way to switch tabs or just show it here.
                        # For now, let's just re-run and it will load in Tab 2 due to session_state
                        st.rerun()
        else:
            st.info("لا توجد تقارير.")

if __name__ == "__main__":
    main()
