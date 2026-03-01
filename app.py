import streamlit as st
import json
import os
import plotly.express as px
import pandas as pd
from fpdf import FPDF
from arabic_reshaper import reshape
from bidi.algorithm import get_display
from datetime import datetime

# Constants
FONT_PATH = "Amiri-Regular.ttf"
REPORTS_FILE = "reports.json"

# Utility for Arabic text in PDF and UI
def process_arabic(text):
    if not text:
        return ""
    # Remove newlines for single-line cells in PDF
    clean_text = text.replace('\n', ' ')
    reshaped_text = reshape(clean_text)
    bidi_text = get_display(reshaped_text)
    return bidi_text

class PDF(FPDF):
    def __init__(self):
        super().__init__()
        self.add_font("Amiri", "", FONT_PATH)

    def header(self):
        if os.path.exists("image.png"):
            self.image("image.png", 10, 8, 30)

        self.set_font("Amiri", "", 12)
        company = process_arabic("شركة البترول الوطنية (NPC)")
        engineer = process_arabic("المهندس سليم الصمادي")
        self.set_x(140)
        self.cell(60, 8, company, ln=False, align='R')
        self.ln(6)
        self.set_x(140)
        self.cell(60, 8, engineer, ln=True, align='R')

        self.set_font("Amiri", "", 18)
        self.set_text_color(0, 51, 102)
        self.ln(5)
        title = process_arabic("تقرير التفتيش الفني الشامل - حفارات الغاز")
        self.cell(0, 15, title, ln=True, align='C')
        self.set_text_color(0, 0, 0)
        self.set_draw_color(0, 51, 102)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font("Amiri", "", 9)
        self.set_text_color(128, 128, 128)
        page_num = process_arabic(f"صفحة {self.page_no()}")
        self.cell(0, 10, page_num, align='C')
        self.cell(0, 10, process_arabic("نظام التفتيش الذكي - NPC"), align='L')

def save_report(data):
    reports = load_all_reports()
    # Check if we are updating an existing report (by date and rig name for simplicity, or we could use an ID)
    updated = False
    for i, r in enumerate(reports):
        if r.get("rig_name") == data["rig_name"] and r.get("date") == data["date"]:
            reports[i] = data
            updated = True
            break
    if not updated:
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

def generate_pdf_bytes(report_final):
    pdf = PDF()
    pdf.add_page()
    pdf.set_font("Amiri", "", 12)

    # Info Box
    pdf.set_fill_color(245, 248, 255)
    pdf.rect(10, pdf.get_y(), 190, 35, 'F')
    pdf.set_text_color(0, 51, 102)
    pdf.cell(190, 8, process_arabic(f"الحفارة: {report_final['rig_name']} | الموقع: {report_final['location']}"), ln=True, align='R')
    pdf.cell(190, 8, process_arabic(f"المفتش المسـؤول: {report_final['inspector']}"), ln=True, align='R')
    pdf.cell(190, 8, process_arabic(f"تاريخ التفتيش: {report_final['date']}"), ln=True, align='R')
    pdf.ln(10)

    # Table Header
    pdf.set_fill_color(0, 51, 102)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(60, 10, process_arabic("الملاحظات الفنية"), 1, 0, 'C', 1)
    pdf.cell(30, 10, process_arabic("الحالة"), 1, 0, 'C', 1)
    pdf.cell(100, 10, process_arabic("بند الفحص"), 1, 1, 'C', 1)

    pdf.set_text_color(0, 0, 0)
    for cat, items in report_final["results"].items():
        pdf.set_fill_color(230, 235, 245)
        pdf.set_font("Amiri", "", 13)
        pdf.cell(190, 10, process_arabic(cat), 1, 1, 'R', 1)
        pdf.set_font("Amiri", "", 11)
        for item, details in items.items():
            if pdf.get_y() > 260: pdf.add_page()
            pdf.cell(60, 10, process_arabic(details["comment"]), 1, 0, 'R')
            status_text = details["status"]
            if status_text == "غير مطابق": pdf.set_text_color(200, 0, 0)
            elif status_text == "مطابق": pdf.set_text_color(0, 150, 0)
            pdf.cell(30, 10, process_arabic(status_text), 1, 0, 'C')
            pdf.set_text_color(0, 0, 0)
            pdf.cell(100, 10, process_arabic(item), 1, 1, 'R')

    # Custom Checks
    if report_final.get("custom_checks"):
        pdf.set_fill_color(230, 235, 245)
        pdf.cell(190, 10, process_arabic("فحوصات مخصصة إضافية"), 1, 1, 'R', 1)
        for c in report_final["custom_checks"]:
            if c["name"]:
                pdf.cell(60, 10, process_arabic(c["comment"]), 1, 0, 'R')
                pdf.cell(30, 10, process_arabic(c["status"]), 1, 0, 'C')
                pdf.cell(100, 10, process_arabic(c["name"]), 1, 1, 'R')

    pdf.ln(10)
    pdf.set_text_color(0, 51, 102)
    pdf.set_font("Amiri", "", 12)
    pdf.cell(0, 10, process_arabic("المراجع والأسس المعتمدة:"), ln=True, align='R')
    pdf.set_font("Amiri", "", 10)
    pdf.set_text_color(50, 50, 50)
    pdf.multi_cell(0, 7, process_arabic(report_final.get("references", "")), align='R')

    pdf.ln(15)
    pdf.set_font("Amiri", "", 14)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 10, process_arabic("توقيع المهندس سليم الصمادي"), ln=True, align='L')
    pdf.cell(0, 10, process_arabic("شركة البترول الوطنية - NPC"), ln=True, align='L')

    return bytes(pdf.output())

def main():
    st.set_page_config(page_title="نظام التفتيش NPC", layout="wide", initial_sidebar_state="expanded")

    # Advanced Professional CSS
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700&display=swap');

        :root {
            --primary-color: #003366;
            --secondary-color: #00509d;
            --accent-color: #ffcc00;
            --bg-light: #f4f7f9;
        }

        html, body, [class*="css"], .stMarkdown {
            font-family: 'Tajawal', sans-serif;
            direction: rtl;
            text-align: right;
        }

        .main { background-color: var(--bg-light); }

        /* Sidebar Styling */
        [data-testid="stSidebar"] {
            background-color: #ffffff;
            border-left: 2px solid #e0e0e0;
            box-shadow: 2px 0 5px rgba(0,0,0,0.05);
        }

        /* Header Box */
        .header-container {
            background: linear-gradient(135deg, #002d5e 0%, #0056b3 100%);
            color: white;
            padding: 2.5rem;
            border-radius: 15px;
            margin-bottom: 2rem;
            box-shadow: 0 10px 30px rgba(0,51,102,0.15);
            position: relative;
            overflow: hidden;
        }
        .header-container::after {
            content: "";
            position: absolute;
            top: -50%;
            left: -10%;
            width: 50%;
            height: 200%;
            background: rgba(255,255,255,0.05);
            transform: rotate(30deg);
        }

        /* Cards */
        .st-emotion-cache-12w0qpk { background-color: white; border-radius: 12px; padding: 1.5rem; border: 1px solid #e0e6ed; }

        .card-stat {
            background: white;
            padding: 1.5rem;
            border-radius: 12px;
            border-right: 6px solid var(--primary-color);
            box-shadow: 0 4px 12px rgba(0,0,0,0.03);
            text-align: center;
        }

        /* Buttons */
        .stButton>button {
            border-radius: 8px !important;
            padding: 0.6rem 1.2rem !important;
            font-weight: 600 !important;
            transition: all 0.3s ease !important;
        }
        .stButton>button:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }

        /* RTL Specifics */
        .stRadio div[role="radiogroup"] {
            flex-direction: row-reverse !important;
            justify-content: flex-start !important;
            gap: 25px;
        }

        .stExpander {
            background-color: white !important;
            border: 1px solid #e0e6ed !important;
            border-radius: 10px !important;
            margin-bottom: 10px !important;
        }

        /* Metrics */
        [data-testid="stMetricValue"] { font-size: 2rem !important; color: var(--primary-color) !important; }
        </style>
    """, unsafe_allow_html=True)

    # Sidebar Navigation
    with st.sidebar:
        if os.path.exists("image.png"):
            st.image("image.png", use_container_width=True)
        else:
            st.markdown("<h2 style='text-align:center; color:#003366;'>NPC</h2>", unsafe_allow_html=True)

        st.markdown("<hr style='margin: 1rem 0;'>", unsafe_allow_html=True)
        menu = st.radio("القائمة الرئيسية", ["📊 لوحة التحكم", "📝 تفتيش جديد", "📂 سجل التقارير", "ℹ️ حول النظام"])

        st.markdown("<div style='position: fixed; bottom: 20px; width: 260px;'>", unsafe_allow_html=True)
        st.markdown("<hr>", unsafe_allow_html=True)
        st.caption("شركة البترول الوطنية - المهندس سليم الصمادي")
        st.markdown("</div>", unsafe_allow_html=True)

    # Main Header
    st.markdown(f"""
        <div class="header-container">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <h1 style='margin:0; font-size: 2.2rem;'>نظام دعم التفتيش الذكي</h1>
                    <p style='margin:5px 0 0 0; opacity:0.8; font-size: 1.1rem;'>شركة البترول الوطنية | National Petroleum Company</p>
                </div>
                <div style='text-align:left;'>
                    <h3 style='margin:0; color:#ffcc00;'>المهندس سليم الصمادي</h3>
                    <p style='margin:0; font-size: 0.9rem;'>إدارة العمليات والإنتاج</p>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    if menu == "📊 لوحة التحكم":
        st.subheader("تحليلات التفتيش العام")
        saved_reports = load_all_reports()
        if not saved_reports:
            st.info("لم يتم العثور على تقارير سابقة. ابدأ بإجراء تفتيش جديد.")
            # Seed demo data for first look
            if st.button("تحميل بيانات تجريبية للمعاينة"):
                demo_data = {
                    "rig_name": "Demo Rig 01", "inspector": "سليم الصمادي", "location": "بئر 45 - الريشة",
                    "date": "2023-10-25", "results": {}, "custom_checks": [],
                    "references": "API Standards", "signature": "Eng. Saleem Al-Smadi"
                }
                save_report(demo_data)
                st.rerun()
        else:
            c1, c2, c3, c4 = st.columns(4)
            total_reps = len(saved_reports)

            all_statuses = []
            for rep in saved_reports:
                for cat, items in rep.get("results", {}).items():
                    for item, details in items.items():
                        all_statuses.append(details.get("status"))

            pass_count = all_statuses.count("مطابق")
            fail_count = all_statuses.count("غير مطابق")
            na_count = all_statuses.count("غير ينطبق")

            with c1: st.markdown(f"<div class='card-stat'><h6>إجمالي التقارير</h6><h2>{total_reps}</h2></div>", unsafe_allow_html=True)
            with c2: st.markdown(f"<div class='card-stat'><h6>بنود مطابقة</h6><h2 style='color:#28a745;'>{pass_count}</h2></div>", unsafe_allow_html=True)
            with c3: st.markdown(f"<div class='card-stat'><h6>بنود غير مطابقة</h6><h2 style='color:#dc3545;'>{fail_count}</h2></div>", unsafe_allow_html=True)
            with c4:
                comp_rate = (pass_count / (pass_count + fail_count)) * 100 if (pass_count + fail_count) > 0 else 0
                st.markdown(f"<div class='card-stat'><h6>نسبة الالتزام</h6><h2 style='color:#00509d;'>{comp_rate:.1f}%</h2></div>", unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)

            col_chart, col_recent = st.columns([1, 1])
            with col_chart:
                st.markdown("<div style='background:white; padding:20px; border-radius:12px; border:1px solid #e0e6ed;'>", unsafe_allow_html=True)
                st.write("#### توزيع حالات الفحص")
                if all_statuses:
                    df_pie = pd.DataFrame({"الحالة": ["مطابق", "غير مطابق", "غير ينطبق"], "العدد": [pass_count, fail_count, na_count]})
                    fig = px.pie(df_pie, values="العدد", names="الحالة", hole=0.5,
                                 color="الحالة", color_discrete_map={"مطابق": "#28a745", "غير مطابق": "#dc3545", "غير ينطبق": "#6c757d"})
                    fig.update_layout(margin=dict(t=0, b=0, l=0, r=0), legend=dict(orientation="h", y=-0.1))
                    st.plotly_chart(fig, use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)

            with col_recent:
                st.markdown("<div style='background:white; padding:20px; border-radius:12px; border:1px solid #e0e6ed;'>", unsafe_allow_html=True)
                st.write("#### آخر التقارير المضافة")
                recent_df = pd.DataFrame(saved_reports).tail(5)[["date", "rig_name", "inspector"]]
                recent_df.columns = ["التاريخ", "اسم الحفارة", "المفتش"]
                st.table(recent_df)
                st.markdown("</div>", unsafe_allow_html=True)

    elif menu == "📝 تفتيش جديد":
        # Initialize session state for current report if not exists
        if 'current_inspection' not in st.session_state:
            st.session_state.current_inspection = {
                "rig_name": "", "inspector": "المهندس سليم الصمادي", "location": "",
                "date": datetime.now().date(), "results": {}, "custom_checks": [], "references": ""
            }

        st.subheader("إجراء تفتيش ميداني جديد")

        with st.container():
            st.markdown("<div style='background:white; padding:25px; border-radius:12px; border:1px solid #e0e6ed; margin-bottom:20px;'>", unsafe_allow_html=True)
            st.write("##### 🛠️ البيانات الأساسية")
            c1, c2, c3 = st.columns(3)
            with c1:
                st.session_state.current_inspection["rig_name"] = st.text_input("اسم الحفارة (Rig Name)", value=st.session_state.current_inspection["rig_name"])
            with c2:
                st.session_state.current_inspection["inspector"] = st.text_input("اسم المفتش", value=st.session_state.current_inspection["inspector"])
            with c3:
                st.session_state.current_inspection["location"] = st.text_input("الموقع والبئر (Location/Well)", value=st.session_state.current_inspection["location"])
            st.markdown("</div>", unsafe_allow_html=True)

        categories = {
            "مكونات الحفارة الرئيسية": [
                "المحركات والمولدات (Engines/Generators)", "مضخات الطين (Mud Pumps)", "جهاز الرفع (Drawworks)",
                "البرج والهيكل (Mast/Substructure)", "نظام الدوران (Top Drive/Rotary)", "مانع الانفجار (BOP Stack)",
                "نظام معالجة الطين (Solids Control)", "خزانات الوقود والمياه"
            ],
            "السلامة والبيئة (HSE)": [
                "أنظمة إطفاء الحريق", "أجهزة كشف الغاز (H2S Detectors)", "معدات الوقاية الشخصية (PPE)",
                "خطة الطوارئ (ERP)", "إضاءة الطوارئ", "الإسعافات الأولية"
            ],
            "الرافعات والمركبات": [
                "الرافعات (Cranes)", "الرافعات الشوكية", "المركبات الميكانيكية", "أدوات سلامة المركبات"
            ],
            "الغذاء والشهادات": [
                "تخزين الأغذية والمبردات", "النظافة العامة", "الشهادات الصحية", "شهادات المعايرة",
                "شهادات الحفار وصلاحيتها", "شهادات رئيس الحفارة وصلاحيتها", "رخص التشغيل"
            ]
        }

        inspection_results = {}

        for cat, items in categories.items():
            with st.expander(f"🔍 {cat}", expanded=False):
                cat_data = {}
                for item in items:
                    st.markdown(f"**{item}**")
                    col_status, col_notes = st.columns([1, 2])
                    with col_status:
                        status = st.radio(f"الحالة - {item}", ["مطابق", "غير مطابق", "غير ينطبق"], key=f"status_{cat}_{item}", label_visibility="collapsed")
                    with col_notes:
                        note = st.text_input(f"ملاحظات - {item}", key=f"note_{cat}_{item}", placeholder="إضافة ملاحظة فنية...", label_visibility="collapsed")
                    cat_data[item] = {"status": status, "comment": note}
                    st.markdown("<hr style='margin:5px 0; opacity:0.3;'>", unsafe_allow_html=True)
                inspection_results[cat] = cat_data

        with st.expander("➕ فحوصات مخصصة (إضافة بند جديد)", expanded=False):
            if 'custom_items' not in st.session_state: st.session_state.custom_items = []
            if st.button("إضافة بند فحص مخصص"):
                st.session_state.custom_items.append({"name": "", "status": "مطابق", "comment": ""})

            for i, custom in enumerate(st.session_state.custom_items):
                cols = st.columns([2, 1, 2])
                with cols[0]: st.session_state.custom_items[i]["name"] = st.text_input(f"البند {i+1}", value=custom["name"], key=f"c_name_{i}")
                with cols[1]: st.session_state.custom_items[i]["status"] = st.radio(f"الحالة {i+1}", ["مطابق", "غير مطابق", "غير ينطبق"], key=f"c_status_{i}")
                with cols[2]: st.session_state.custom_items[i]["comment"] = st.text_input(f"ملاحظة {i+1}", value=custom["comment"], key=f"c_note_{i}")

        st.markdown("<div style='background:white; padding:20px; border-radius:12px; border:1px solid #e0e6ed;'>", unsafe_allow_html=True)
        st.write("##### 📚 المراجع الفنية")
        default_refs = "1. API RP 54 (Safety in Drilling Operations)\n2. IADC Drilling Manual\n3. NPC Internal Safety Guidelines\n4. Manufacturer Specifications"
        references = st.text_area("المراجع المعتمدة لهذا التقرير", value=default_refs, height=100)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        col_save, col_pdf, col_clear = st.columns([1, 1, 1])

        report_final = {
            "rig_name": st.session_state.current_inspection["rig_name"],
            "inspector": st.session_state.current_inspection["inspector"],
            "location": st.session_state.current_inspection["location"],
            "date": str(st.session_state.current_inspection["date"]),
            "results": inspection_results,
            "custom_checks": st.session_state.custom_items,
            "references": references
        }

        with col_save:
            if st.button("💾 حفظ التقرير محلياً", use_container_width=True):
                if report_final["rig_name"]:
                    save_report(report_final)
                    st.success("✅ تم حفظ التقرير في السجل بنجاح")
                else:
                    st.error("⚠️ يرجى إدخال اسم الحفارة قبل الحفظ")

        with col_pdf:
            if st.button("📄 تصدير إلى PDF والطباعة", use_container_width=True):
                if not report_final["rig_name"]:
                    st.error("⚠️ يرجى إدخال بيانات الحفارة أولاً")
                else:
                    try:
                        pdf_bytes = generate_pdf_bytes(report_final)
                        st.download_button(label="📥 بدأ تحميل ملف PDF", data=pdf_bytes, file_name=f"Report_{report_final['rig_name']}_{report_final['date']}.pdf", mime="application/pdf", use_container_width=True)
                    except Exception as e: st.error(f"حدث خطأ أثناء إنشاء PDF: {e}")

        with col_clear:
            if st.button("🗑️ مسح النموذج", use_container_width=True):
                st.session_state.current_inspection = {"rig_name": "", "inspector": "المهندس سليم الصمادي", "location": "", "date": datetime.now().date(), "results": {}, "custom_checks": [], "references": ""}
                st.session_state.custom_items = []
                st.rerun()

    elif menu == "📂 سجل التقارير":
        st.subheader("أرشيف تقارير التفتيش")
        reports = load_all_reports()
        if not reports:
            st.warning("لا توجد تقارير في الأرشيف حالياً.")
        else:
            search = st.text_input("🔍 بحث عن حفارة أو تاريخ...", placeholder="أدخل اسم الحفارة هنا")
            for i, rep in enumerate(reversed(reports)):
                if search.lower() in rep['rig_name'].lower() or search in rep['date']:
                    with st.expander(f"📄 {rep['rig_name']} - {rep['date']} (المفتش: {rep['inspector']})"):
                        c1, c2 = st.columns(2)
                        with c1:
                            st.write(f"**الموقع:** {rep['location']}")
                        with c2:
                            pdf_bytes_old = generate_pdf_bytes(rep)
                            st.download_button(label="📥 تحميل كـ PDF", data=pdf_bytes_old, file_name=f"Archive_{rep['rig_name']}_{rep['date']}.pdf", mime="application/pdf", key=f"dl_old_{i}")

                        # Summary table
                        st.write("---")
                        cat_summaries = []
                        for cat, res in rep.get("results", {}).items():
                            cat_summaries.append({"التصنيف": cat, "عدد البنود": len(res)})
                        st.table(pd.DataFrame(cat_summaries))

    elif menu == "ℹ️ حول النظام":
        st.markdown("""
            <div style='background:white; padding:30px; border-radius:15px; border:1px solid #e0e6ed;'>
                <h3>نظام دعم عمليات التفتيش على حفارات الغاز</h3>
                <p>تم تصميم هذا التطبيق ليكون رفيقاً تقنياً للمهندس سليم الصمادي وفريق التفتيش في شركة البترول الوطنية (NPC).</p>
                <ul>
                    <li>دعم كامل للغة العربية والاتجاه من اليمين لليسار.</li>
                    <li>تصدير تقارير احترافية بصيغة PDF قابلة للطباعة.</li>
                    <li>قاعدة بيانات محلية لحفظ واسترجاع التقارير في أي وقت.</li>
                    <li>مرونة كاملة في إضافة بنود فحص مخصصة حسب طبيعة الموقع.</li>
                </ul>
                <p style='color:#003366; font-weight:bold;'>شركة البترول الوطنية - التميز في الطاقة</p>
            </div>
        """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
