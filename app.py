import streamlit as st
import pandas as pd

# Sayfa Genişlik ve Başlık Ayarları
st.set_page_config(page_title="B2B Risk ve Anomali Tespit Platformu", layout="wide", page_icon="🛡️")

# --- KURAL MOTORU SINIFI ---
class FraudRuleEngine:
    def evaluate_transaction(self, tx):
        risk_score = 0
        triggered_rules = []

        if tx.get('country') != tx.get('bin_country'):
            risk_score += 40
            triggered_rules.append("Ülke ve Kart BIN Uyuşmazlığı")
        if tx.get('cvv_result') == 0:
            risk_score += 30
            triggered_rules.append("Geçersiz CVV")
        if tx.get('three_ds_flag') == 0:
            risk_score += 20
            triggered_rules.append("3D Secure Tamamlanmadı")
        if tx.get('amount', 0) > (tx.get('avg_amount_user', 0) * 3):
            risk_score += 25
            triggered_rules.append("Ortalama Üstü Tutar")
        if tx.get('shipping_distance_km', 0) > 1000:
            risk_score += 15
            triggered_rules.append("Yüksek Kargo Mesafesi")

        if risk_score >= 80: return "REJECTED", risk_score, triggered_rules
        elif risk_score >= 50: return "REVIEW", risk_score, triggered_rules
        else: return "APPROVED", risk_score, triggered_rules

engine = FraudRuleEngine()

# --- ARKA PLAN VERİ İŞLEME VE ÖNBELLEKLEME ---
@st.cache_data
def load_and_analyze_data():
    df = pd.read_csv('transactions.csv')
    
    total_tx = len(df)
    real_fraud = int(df['is_fraud'].sum())
    
    # Hızlı analiz için vektörel kural kontrolleri
    df['risk_score'] = 0
    df.loc[df['country'] != df['bin_country'], 'risk_score'] += 40
    df.loc[df['cvv_result'] == 0, 'risk_score'] += 30
    df.loc[df['three_ds_flag'] == 0, 'risk_score'] += 20
    df.loc[df['amount'] > (df['avg_amount_user'] * 3), 'risk_score'] += 25
    df.loc[df['shipping_distance_km'] > 1000, 'risk_score'] += 15
    
    df['system_action'] = 'APPROVED'
    df.loc[df['risk_score'] >= 50, 'system_action'] = 'REVIEW'
    df.loc[df['risk_score'] >= 80, 'system_action'] = 'REJECTED'
    
    true_positive = int(((df['is_fraud'] == 1) & (df['system_action'] == 'REJECTED')).sum())
    false_positive = int(((df['is_fraud'] == 0) & (df['system_action'] == 'REJECTED')).sum())
    false_negative = int(((df['is_fraud'] == 1) & (df['system_action'] != 'REJECTED')).sum())
    
    return total_tx, real_fraud, true_positive, false_positive, false_negative

with st.spinner("300.000 işlem analizi panel için optimize ediliyor..."):
    total_tx, real_fraud, tp, fp, fn = load_and_analyze_data()

# --- ANA ARAYÜZ ---
st.title("🛡️ B2B E-Ticaret Risk ve Anomali Tespit Merkezi")
st.markdown("İşlem loglarındaki anomalileri kural motoru filtreleriyle denetleyen analitik takip paneli.")
st.divider()

# Sekmeleri Oluşturma
tab1, tab2 = st.tabs(["📊 Sistem Performans Raporu", "🧠 Canlı İşlem Simülasyonu"])

# --- SEKME 1: PERFORMANS VE GRAFİKLER ---
with tab1:
    st.subheader("📈 Kural Motoru Verimlilik Karnesi")
    
    # Üst Metrik Kartları
    col_m1, col_m2, col_m3, col_m4 = st.columns(4)
    col_m1.metric("Toplam Analiz Edilen İşlem", f"{total_tx:,}")
    col_m2.metric("Sistemdeki Gerçek Fraud", f"{real_fraud:,}", delta_color="inverse")
    col_m3.metric("Başarıyla Engellenen (True Positive)", f"{tp:,}", "Güvenli Dönüş")
    col_m4.metric("Yanlış Alarm (False Positive)", f"{fp:,}", "- Mağdur Müşteri", delta_color="inverse")
    
    st.divider()
    
    # Grafik Alanı
    col_g1, col_g2 = st.columns(2)
    
    with col_g1:
        st.subheader("🎯 Yakalama Başarı Oranı")
        yakalanma_orani = (tp / real_fraud) * 100
        st.info(f"Yazılan kurallar, sistemdeki dolandırıcıların **%{yakalanma_orani:.1f}** kadarını tek adımda otomatik olarak engellemiştir.")
        
        chart_data = pd.DataFrame({
            "Durum": ["Engellenen Dolandırıcı", "Kaçan Dolandırıcı"],
            "İşlem Sayısı": [tp, fn]
        }).set_index("Durum")
        st.bar_chart(chart_data)
        
    with col_g2:
        st.subheader("💡 Operasyonel Verimlilik Yorumu")
        st.markdown(f"""
        * **Müşteri Koruma:** 300 bine yakın işlem içinde yalnızca **{fp}** normal müşteri yanlış alarm filtresine takılmıştır. Bu, ciro kaybının sıfıra yakın olduğunu gösterir.
        * **Doğruluk Katsayısı:** Kural tabanlı sistemler hızlı ve maliyetsiz bir ilk savunma hattıdır. 
        * **Geliştirme Tavsiyesi:** Kaçan **{fn}** adet dolandırıcılık işlemini yakalamak için sisteme Makine Öğrenimi (Machine Learning) modelleri entegre edilmelidir.
        """)

# --- SEKME 2: CANLI SİMÜLASYON ---
with tab2:
    st.subheader("🛒 Gerçek Zamanlı Sipariş Denetimi")
    st.markdown("Sol panelden gelen sipariş bilgilerini değiştirerek motorun anlık karar mekanizmasını test edin.")
    
    # Sol Tarafa Veri Giriş Alanları (Sidebar)
    st.sidebar.header("🕹️ İşlem Parametreleri")
    country = st.sidebar.text_input("Fatura Ülkesi (Örn: TR)", "TR")
    bin_country = st.sidebar.text_input("Kartın Ülkesi (Örn: TR)", "TR")
    cvv_result = st.sidebar.selectbox("CVV Doğrulaması", [1, 0], format_func=lambda x: "Başarılı" if x==1 else "Hatalı")
    three_ds = st.sidebar.selectbox("3D Secure Durumu", [1, 0], format_func=lambda x: "Tamamlandı" if x==1 else "Yapılmadı")
    amount = st.sidebar.number_input("İşlem Tutarı (TL)", min_value=0, value=500)
    avg_amount = st.sidebar.number_input("Kullanıcının Ortalama Harcaması (TL)", min_value=0, value=200)
    distance = st.sidebar.number_input("Kargo Mesafesi (KM)", min_value=0, value=50)

    # Motoru Çalıştırma
    transaction = {
        "country": country.upper(),
        "bin_country": bin_country.upper(),
        "cvv_result": cvv_result,
        "three_ds_flag": three_ds,
        "amount": amount,
        "avg_amount_user": avg_amount,
        "shipping_distance_km": distance
    }
    
    action, score, rules = engine.evaluate_transaction(transaction)
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 🚨 Sinyal Kararı")
        if action == "APPROVED":
            st.success(f"✅ ONAYLANDI (Risk Skoru: {score})")
        elif action == "REVIEW":
            st.warning(f"⚠️ İNCELEMEYE ALINDI (Risk Skoru: {score})")
        else:
            st.error(f"⛔ ENGELLENDİ - ŞÜPHELİ İŞLEM! (Risk Skoru: {score})")
            
    with col2:
        st.markdown("### 📋 Tetiklenen İş Kuralları")
        if len(rules) == 0:
            st.info("İşlem temiz. Herhangi bir kural ihlali yok.")
        else:
            for r in rules:
                st.error(f"- {r}")