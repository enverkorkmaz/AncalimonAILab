# OkxWaveLab

OKX **SWAP (USDT Perpetual)** piyasası için **repaint-safe Pivot Engine**, **Elliott Wave (1–5 itki + ABC Zigzag)** ve **Harmonic Pattern (Gartley, Bat, Butterfly, Crab, Cypher, Shark)** analiz ve tarama platformu.

## Mimari Kararlar (Nedenleri)

1. **Veri / Pivot / Formasyon / Arayüz ayrımı:** OKX REST adaptörü yerel SQLite önbelleğiyle analizden ayrılmıştır; böylece rate limit (`20 req / 2s`) korunur ve aynı arşiv verisiyle tekrar edilebilir testler yapılır.
2. **Tek `Pivot Engine` (`confirm_idx` zorunlu):** Hem Elliott hem Harmonic aynı yapısal tepe/dip dizisini kullanır. Her pivot yalnızca ters yönlü eşik aşıldığı mumda kesinleşir; `confirm_idx` ve `confirm_ts` saklanarak look-ahead bias engellenir.
3. **Sadece kapanmış mum (`confirm == "1"`):** Açık mumlar (`"0"`) API yanıtında filtrelenerek grafiğin sürekli şekil değiştirmesi (repaint) önlenir.
4. **Sıfır build'li hafif Web UI (`Canvas2D` + vanilla JS/CSS):** Ekstra `npm`/CDN bağımlılığı olmadan yerel FastAPI sunucusundan anında açılır; API katmanı ayrık olduğu için ileride React / TradingView Lightweight Charts'a kolayca geçirilebilir.
5. **Kural ≠ Skor:** Elliott'un 3 kırılmaz kuralı ve Harmonic oran sınırları *hard filter* olarak; Fibonacci yakınlıkları ise *uyum skoru (0–100)* olarak ayrı raporlanır.

## Çalıştırma

```powershell
python -m uvicorn backend.server:app --host 127.0.0.1 --port 8765
```

Tarayıcıda `http://127.0.0.1:8765` adresini açın.

## Testler

```powershell
python -m unittest discover -s backend/tests -v
```

> **Uyarı:** Üretilen Elliott ve Harmonic desenleri geometrik/istatistiksel analiz amaçlıdır; yatırım tavsiyesi veya kârlılık garantisi değildir.
