# moto-weather-planner

Moto-weather-planner adalah perencana rute cerdas yang dirancang khusus untuk pengendara sepeda motor. Aplikasi ini tidak hanya mencarikan rute tercepat, tetapi juga memantau perkiraan cuaca di setiap titik perjalanan untuk memastikan Anda tetap aman dan kering.

## Fitur Utama
- Motorcycle-Specific Routing: Menggunakan OSRM untuk kalkulasi rute yang optimal bagi kendaraan roda dua.
- Real-Time Weather Evaluation: Terintegrasi dengan Open-Meteo untuk mengecek suhu dan presipitasi di sepanjang rute.
- Smart Warnings:
  - Rain Warning: Peringatan otomatis jika ada potensi hujan (>0mm).
  - Heat Warning: Peringatan jika suhu melebihi batas aman (>35°C).
- Interactive Map: Pilih titik awal dan akhir langsung dengan mengeklik peta.
- Customizable Thresholds: Atur sendiri batas toleransi hujan dan panas Anda di sidebar.

## Tech Stack
- Bahasa: Python 3.x
- Framework UI: [Streamlit](https://streamlit.io/)
- Routing: [OSRM API](https://project-osrm.org/)
- Weather: [Open-Meteo API](https://open-meteo.com/)
- Visualisasi: [Folium](https://python-visualization.github.io/folium/)

## Cara Menjalankan
1. Clone repository ini:
   ```bash
   git clone https://github.com/Mediana17/moto-weather-planner.git
   cd moto-weather-planner
   ```

2. Install dependensi:
   ```bash
   pip install -r requirements.txt
   ```

3. Jalankan aplikasi:
   ```bash
   streamlit run app.py
   ```

## Pengujian
Kami menyertakan unit test untuk memastikan logika evaluasi cuaca berjalan dengan benar:
```bash
pytest test_engine.py
```

## Arsitektur
Untuk penjelasan teknis lebih mendalam mengenai keputusan desain dan aliran data, silakan baca [ARCHITECTURE.md](./ARCHITECTURE.md).

---
Dibuat untuk keselamatan pengendara motor.
