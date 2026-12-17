# ARITHMETRIX — Math Battle Game

Game edukasi matematika 2D dengan perspektif **Side-View Battle Arena**, dibuat menggunakan Python dan Pygame.

## 1. Cara menjalankan

1. Ekstrak folder `ARITHMETRIX_Game`.
2. Pastikan Python 3.10 atau lebih baru sudah terpasang.
3. Buka terminal di dalam folder proyek.
4. Install Pygame:

   ```bash
   python -m pip install -r requirements.txt
   ```

5. Jalankan game:

   ```bash
   python main.py
   ```

Jika perintah `python` tidak dikenali di Windows, coba gunakan `py`:

```bash
py -m pip install -r requirements.txt
py main.py
```

## 2. Alur permainan

Alur mengikuti presentasi PBO ARITHMETRIX:

**Main Menu → Difficulty Selection → Battle Begins → Math Challenge → Battle Result → HP Check → Result Screen**

- Klik **START** untuk memulai.
- Pilih **EASY**, **MEDIUM**, atau **HARD**.
- Player dan monster muncul di arena.
- Soal matematika muncul secara acak dan timer mulai menghitung mundur.
- Jawaban benar membuat Player menyerang Monster.
- Jawaban salah atau waktu habis membuat Monster menyerang Player.
- Pertarungan berakhir ketika HP salah satu karakter mencapai nol.
- Result Screen menampilkan skor dan high score.

## 3. Materi pertanyaan

Question Factory memilih salah satu kategori secara acak:

- **Aritmetika:** penjumlahan, pengurangan, perkalian, dan pembagian.
- **Pecahan:** operasi dasar pecahan.
- **Geometri:** persegi, persegi panjang, segitiga, dan lingkaran.

Tingkat kesulitan memengaruhi kompleksitas soal.

## 4. Kontrol

- Mouse: klik tombol menu, tingkat kesulitan, dan jawaban.
- Tombol `1`–`4` atau `A`–`D`: memilih salah satu dari empat jawaban.
- Tombol `1`, `2`, `3` pada Difficulty Selection: memilih Easy, Medium, Hard.
- `ESC`: kembali ke Main Menu.

## 5. Pengaturan gameplay

Buka `settings.py` untuk mengubah nilai awal:

| Konfigurasi | Nilai |
|---|---:|
| Player HP | 140 |
| Monster HP | 100 |
| Waktu per soal | 30 detik |
| Damage Player | 20 |
| Damage Monster | 20 |
| Poin jawaban benar | 100 |

**Catatan:** Angka HP, damage, waktu, dan poin tersebut merupakan nilai awal implementasi karena presentasi tidak menetapkan angka pastinya. Semua bisa diubah di `settings.py`.

Untuk mengganti karakter Player, ubah:

```python
PLAYER_GENDER = "Male"
```

menjadi:

```python
PLAYER_GENDER = "Female"
```

Kedua set sprite Player sudah disertakan.

## 6. Penerapan OOP

Struktur class disesuaikan dengan rancangan pada presentasi:

| Class | Tugas |
|---|---|
| `Character` | Class induk karakter, menyimpan HP dan animasi |
| `Player` | Karakter yang dikendalikan pemain |
| `Monster` | Musuh dalam pertarungan |
| `Question` | Class induk pertanyaan |
| `ArithmeticQuestion` | Menghasilkan soal aritmetika |
| `FractionQuestion` | Menghasilkan soal pecahan |
| `GeometryQuestion` | Menghasilkan soal geometri |
| `QuestionFactory` | Memilih kategori pertanyaan secara acak |
| `BattleSystem` | Memeriksa jawaban dan mengatur serangan |
| `TimerManager` | Mengatur hitung mundur |
| `GameManager` | Mengatur alur dan state permainan |
| `ScoreManager` | Menghitung skor |
| `SaveManager` | Menyimpan dan memuat high score melalui JSON |

### Encapsulation
HP karakter disimpan sebagai atribut internal `_hp`, skor disimpan di dalam `ScoreManager`, dan sisa waktu dikelola oleh `TimerManager`. Perubahan dilakukan melalui method.

### Inheritance
`Player` dan `Monster` mewarisi `Character`. `ArithmeticQuestion`, `FractionQuestion`, dan `GeometryQuestion` mewarisi `Question`.

### Polymorphism
Setiap subclass pertanyaan memiliki implementasi `generate()` yang berbeda. `QuestionFactory` dapat memanggil generator yang sesuai tanpa perlu mengetahui detail setiap kategori.

## 7. Catatan aset

- Player memiliki animasi idle, attack, dan death.
- Sprite Player tidak menyediakan animasi hurt khusus; ketika terkena serangan, game memberi efek kilat merah dan recoil.
- Monster kelinci memiliki animasi idle, attack, hurt, dan knockdown/death.
- Damage number dibuat secara dinamis agar nilainya selalu sesuai dengan damage aktual.
- High score disimpan di `save_data.json`.


## AI + Web Edition

This project now includes an optional AI question backend and Pygbag support.
See `../README_AI_WEB.md` for setup, AI provider configuration, offline fallback,
and browser build instructions.
