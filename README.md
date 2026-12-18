# Rapor Dashboard

Dashboard Streamlit untuk menganalisis nilai rapor: tren per semester, perbandingan kategori, peringkat mapel, dan peta nilai.

## Sumber data

Database **Nilai Raport** di Notion (https://app.notion.com/p/3845fb425859807c8b8dfd3db4dd917a), diekspor 2026-12-18 lewat Notion MCP ke `data/nilai_raport.json`.

Notion tetap sumber utama. JSON di proyek ini hanya salinan statis. Sel yang kosong di Notion dibiarkan kosong di sini, karena tiap semester bisa punya mapel yang berbeda. Baris kosong tanpa nama mapel ikut tersimpan tetapi diabaikan dashboard.

## Menjalankan

```bash
cd ~/.Projects/raport-dashboard
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

Buka http://localhost:8501.

## Struktur

```
raport-dashboard/
├── app.py                  # dashboard Streamlit
├── data/nilai_raport.json  # salinan data Notion
├── requirements.txt
└── .streamlit/config.toml   # tema
```

## Memperbarui data

Ekspor ulang database lewat MCP Notion, lalu timpa `data/nilai_raport.json` dengan format yang sama (subject, category, url, grades per semester). Dashboard menghitung sendiri rata-rata, tren, dan perubahannya.

## Deploy (Streamlit Community Cloud)

Repo boleh private, asalkan akun Community Cloud diberi akses ke repo tersebut (Settings → Linked accounts → Connect GitHub, atau GitHub → Settings → Applications → Streamlit → grant access).

Karena `data/` di-ignore, isi nilainya lewat Secrets di dashboard Community Cloud:

1. Buka app → Settings → Secrets.
2. Tambahkan `NILAI_RAPORT_JSON` berisi seluruh isi `data/nilai_raport.json`.
3. Main file path: `app.py`, branch: `main`.

App membaca file lokal kalau ada, dan jatuh ke Secrets kalau tidak ada.

### Kalau muncul "Data nilai tidak ditemukan"

- Nama key harus persis `NILAI_RAPORT_JSON`.
- Nilainya harus string TOML, bukan JSON mentah: apit dengan `''' ... '''`.
- Setelah disimpan, reboot app dari menu Manage app.

Snippet siap tempel dari file lokal:

```bash
.venv/bin/python - <<'EOF'
raw = open("data/nilai_raport.json").read()
print("NILAI_RAPORT_JSON = '''" + raw + "'''")
EOF
```


