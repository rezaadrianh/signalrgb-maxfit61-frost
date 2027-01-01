# Eksperimen SignalRGB untuk Fantech MAXFIT61 Frost Wired

Cadangan pengujian untuk MAXFIT61 Frost Wired (MK857), USB VID/PID `3151:4003`, ID perangkat internal `608`. VID/PID yang sama juga dipakai keyboard Royuan lain.

## Hasil di perangkat

- Plugin Royuan bawaan SignalRGB mengontrol lampu tombol sebagai satu zona. Lampu casing memiliki pengaturan warna sendiri.
- Pengujian USB langsung berhasil mengubah casing ke biru tanpa mengubah warna tombol. Pengujian berikutnya menyamakan casing dan tombol ke warna solid `#FF4400`. Warna casing diverifikasi dengan membaca ulang pengaturannya.
- Penulisan warna casing dari loop render SignalRGB memicu timeout USB, termasuk setelah penambahan jeda. Plugin percobaan dilepas dan kontrol tombol dikembalikan ke plugin Royuan bawaan. Casing mempertahankan warna statisnya saat efek SignalRGB berubah.

## Isi cadangan

- [`experimental/Fantech_Maxfit61_Frost_Wired.js`](experimental/Fantech_Maxfit61_Frost_Wired.js) adalah versi percobaan yang terakhir diuji. Simpan sebagai referensi pengembangan karena sinkronisasi otomatis belum stabil.
- [`tools/probe-maxfit61.py`](tools/probe-maxfit61.py) adalah alat diagnostik Windows yang dipakai saat pengujian. `--live-color` membaca frame warna tombol dari SignalRGB. Untuk menyamakan casing dengan warna solid secara manual, catat nilainya, tutup SignalRGB sepenuhnya, jalankan `python tools/probe-maxfit61.py --match-side FF4400` dengan nilai yang dicatat, lalu buka kembali SignalRGB. Opsi `--test-side` dan `--restore-side` menyimpan prosedur pengujian awal dan setelan awal unit yang diuji.

[Manual Fantech MAXFIT61 Frost Wired](https://cdn.shopify.com/s/files/1/0630/1689/4649/files/Maxfit61_F__MK857_UM_23110600.pdf?v=1699419872) · [Referensi protokol Royuan](https://github.com/dniminenn/sharkfin/blob/master/docs/PROTOCOL.md#edge-light)
