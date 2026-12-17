# Panduan Mengaktifkan Ollama AI di ARITHMETRIX

Project ini menggunakan Python, Pygame, OOP, FastAPI, dan Pygbag. Ollama berjalan secara lokal di komputer, sedangkan game meminta soal melalui backend FastAPI.

## 1. Yang dibutuhkan

- Windows 10/11.
- Python 3.10 atau lebih baru.
- Ollama untuk Windows.
- Ruang disk yang cukup untuk model AI.
- Model default: `qwen3.5:4b` (unduhan sekitar 3,3–4 GB, ukuran dapat berubah).

Ollama lokal tidak membutuhkan akun, login, atau API key. Internet hanya dibutuhkan untuk mengunduh Ollama dan model pertama kali.

Unduh Ollama dari https://ollama.com/download.

## 2. Siapkan model dan konfigurasi

1. Instal dan buka aplikasi Ollama.
2. Jalankan `setup_ollama.bat` dari folder project.
3. Script akan membuat/menimpa `ai_backend/.env` dengan konfigurasi Ollama yang aman.
4. Script akan mengunduh model `qwen3.5:4b` menggunakan perintah `ollama pull`.
5. Jika komputer memiliki RAM terbatas, model dapat diganti ke `qwen3.5:2b` di `ai_backend/.env` setelah model tersebut diunduh dengan `ollama pull qwen3.5:2b`.

Konfigurasi default:

```env
AI_PROVIDER=ollama
AI_BASE_URL=http://127.0.0.1:11434/v1
AI_MODEL=qwen3.5:4b
AI_TIMEOUT=90
AI_API_KEY=ollama
CORS_ALLOW_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
```

`AI_API_KEY=ollama` hanya placeholder untuk kompatibilitas OpenAI. Itu bukan API key rahasia. Ollama lokal tidak memerlukan API key.

## 3. Jalankan backend

1. Pastikan aplikasi Ollama berjalan.
2. Jalankan `run_backend.bat`.
3. Buka http://127.0.0.1:8001/health.

Jika siap, respons akan memuat nilai berikut:

```json
{
  "status": "ok",
  "ai_enabled": true,
  "provider": "ollama",
  "model": "qwen3.5:4b",
  "ollama_reachable": true,
  "model_available": true
}
```

Jika `ollama_reachable` false, buka aplikasi Ollama dan pastikan server lokal aktif.

Jika `model_available` false, jalankan:

```bash
ollama pull qwen3.5:4b
```

Periksa model yang sudah terpasang:

```bash
ollama list
```

Biarkan jendela backend tetap terbuka selama bermain.

## 4. Jalankan game

Untuk versi browser lokal:

1. Buka terminal kedua.
2. Jalankan `run_web.bat`.
3. Buka alamat Pygbag yang ditampilkan, biasanya http://localhost:8000.

Untuk versi desktop:

1. Buka terminal kedua.
2. Jalankan `run_desktop.bat`.

Game tetap menggunakan Pygame dan class OOP yang sudah ada. Browser/desktop hanya berkomunikasi dengan FastAPI. FastAPI yang berkomunikasi dengan Ollama.

## 5. Cara kerja AI + Offline Fallback

1. Pemain memilih kategori dan tingkat kesulitan.
2. Backend meminta Ollama membuat spesifikasi soal dalam JSON.
3. Python `QuestionSpecBuilder` memvalidasi angka dan operasi.
4. Python menghitung jawaban, membuat opsi jawaban, dan penjelasan.
5. `QuestionHistory` dan SQLite memeriksa soal yang sudah pernah diberikan.
6. Jika Ollama tidak aktif, model belum terpasang, respons tidak valid, atau soal terduplikasi, game menggunakan generator soal offline.

Saat model pertama kali dimuat, proses dapat lebih lama. Game memberi waktu awal hingga 12 detik, lalu memakai soal offline agar permainan tidak macet. Permintaan AI tetap berjalan di latar belakang.

## 6. Riwayat soal

- Browser menyimpan riwayat pada `localStorage` di profil browser yang sama.
- Desktop menyimpan riwayat di folder data game.
- Backend menyimpan fingerprint dan teks soal AI di SQLite.
- Riwayat lokal pemain digunakan kembali saat memulai permainan berikutnya.
- Menghapus data browser atau folder data desktop akan menghapus riwayat lokal tersebut.

Riwayat mengurangi pengulangan soal, tetapi tidak dapat menjamin semua soal selalu unik selamanya. Generator offline juga memiliki ruang variasi yang terbatas.

## 7. Versi web yang dipublikasikan

`localhost` hanya untuk pengembangan di komputer sendiri. Jika game Pygbag dipublikasikan, backend FastAPI dan Ollama harus berjalan di server yang dapat dijangkau melalui HTTPS. Ollama tidak otomatis berjalan di komputer setiap pemain.

Jangan mengekspos port Ollama `11434` langsung ke internet. Tempatkan Ollama di belakang backend yang memiliki autentikasi, pembatasan akses, dan rate limit.

## 8. Troubleshooting

**Health menunjukkan `ollama_reachable: false`**
- Buka aplikasi Ollama.
- Pastikan layanan lokal berjalan.
- Coba buka http://127.0.0.1:11434/api/tags.

**Health menunjukkan `model_available: false`**
- Jalankan `ollama list`.
- Jika model belum ada, jalankan `ollama pull qwen3.5:4b`.
- Pastikan `AI_MODEL` di `.env` sama dengan nama model pada `ollama list`.

**Game selalu menampilkan OFFLINE**
- Pastikan backend berjalan pada port 8001.
- Periksa halaman `/health`.
- Jalankan game melalui `run_web.bat` atau `run_desktop.bat`.
- Jangan menutup jendela Ollama atau backend saat bermain.

**Model terasa lambat**
- Model lokal menggunakan RAM/VRAM komputer.
- Tutup aplikasi berat.
- Coba model lebih kecil seperti `qwen3.5:2b` dan samakan `AI_MODEL` dengan model yang sudah diunduh.

## 9. Catatan keamanan

- Jangan masukkan API key Gemini ke project Ollama.
- Jangan membagikan file `.env`.
- File `.env` dan database runtime tidak disertakan dalam ZIP distribusi.
- Backend ini ditujukan untuk pengembangan lokal, bukan server publik tanpa pengamanan tambahan.
