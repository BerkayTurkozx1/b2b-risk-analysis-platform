import csv

class FraudRuleEngine:
    def __init__(self):
        self.threshold_review = 50   
        self.threshold_block = 80    

    def evaluate_transaction(self, tx):
        risk_score = 0
        
        if tx.get('country') != tx.get('bin_country'): risk_score += 40
        if tx.get('cvv_result') == 0: risk_score += 30
        if tx.get('three_ds_flag') == 0: risk_score += 20
        if tx.get('amount', 0) > (tx.get('avg_amount_user', 0) * 3): risk_score += 25
        if tx.get('shipping_distance_km', 0) > 1000: risk_score += 15

        if risk_score >= self.threshold_block: return "REJECTED"
        elif risk_score >= self.threshold_review: return "REVIEW"
        else: return "APPROVED"

# --- PERFORMANS METRİKLERİ ---
engine = FraudRuleEngine()

toplam_islem = 0
gercek_fraud_sayisi = 0

dogru_yakalanan = 0       # Dolandırıcıydı ve engelledik (True Positive)
yanlis_alarm = 0          # Normal müşteriydi ama engelledik (False Positive)
kacan_fraud = 0           # Dolandırıcıydı ama onay verdik (False Negative)

print("Kural motoru gerçek verilerle test ediliyor...")

try:
    with open('transactions.csv', mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        for row in reader:
            toplam_islem += 1
            gercek_durum = int(row["is_fraud"]) # 1 ise fraud, 0 ise normal
            
            if gercek_durum == 1:
                gercek_fraud_sayisi += 1
            
            transaction = {
                "country": row["country"],
                "bin_country": row["bin_country"],
                "cvv_result": int(row["cvv_result"]),
                "three_ds_flag": int(row["three_ds_flag"]),
                "amount": float(row["amount"]),
                "avg_amount_user": float(row["avg_amount_user"]),
                "shipping_distance_km": float(row["shipping_distance_km"])
            }
            
            karar = engine.evaluate_transaction(transaction)
            
            # Sonuçları Kıyaslama
            if gercek_durum == 1 and karar == "REJECTED":
                dogru_yakalanan += 1
            elif gercek_durum == 1 and karar in ["APPROVED", "REVIEW"]:
                kacan_fraud += 1
            elif gercek_durum == 0 and karar == "REJECTED":
                yanlis_alarm += 1

    print("\n--- PERFORMANS KARNESİ ---")
    print(f"Sistemdeki Gerçek Dolandırıcılık İşlemi: {gercek_fraud_sayisi}")
    print(f"✅ Başarıyla Engellenen (True Positive): {dogru_yakalanan}")
    print(f"⛔ Kaçırılan Dolandırıcılar (False Negative): {kacan_fraud}")
    print(f"⚠️ Yanlış Alarm - Mağdur Müşteriler (False Positive): {yanlis_alarm}")

except FileNotFoundError:
    print("HATA: 'transactions.csv' dosyası bulunamadı.")