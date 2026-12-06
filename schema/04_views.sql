-- ======================================================================
-- SIEJA - View laporan
-- Jalankan setelah 01 sampai 03.
-- ======================================================================
USE `sieja`;
SET NAMES utf8mb4;

-- View untuk modul Laporan (Cetak Jadwal Kelas dan Cetak Nilai Siswa).
-- Nilai akhir tidak disimpan di tabel, dihitung di sini agar tidak bisa tidak sinkron.

-- Contoh pakai:
--   SELECT * FROM v_jadwal_kelas WHERE id_kelas = 1 ORDER BY id_hari, waktu_mulai;
CREATE OR REPLACE VIEW v_jadwal_kelas AS
SELECT j.id_jadwal,
       k.id_kelas,
       k.nama          AS nama_kelas,
       k.tingkat,
       h.id_hari,
       h.nama          AS nama_hari,
       j.waktu_mulai,
       j.waktu_selesai,
       m.id_mapel,
       m.nama          AS nama_mapel,
       g.id_guru,
       g.nama          AS nama_guru,
       a.id_ampu
FROM jadwal j
JOIN kelas      k ON k.id_kelas = j.id_kelas
JOIN hari       h ON h.id_hari  = j.id_hari
JOIN ampu_mapel a ON a.id_ampu  = j.id_ampu
JOIN mapel      m ON m.id_mapel = a.id_mapel
JOIN guru       g ON g.id_guru  = a.id_guru;

-- Contoh pakai:
--   SELECT * FROM v_nilai_siswa WHERE id_kelas = 1 AND id_mapel = 2 ORDER BY nama_siswa;
-- nilai_akhir = tugas x 0.30 + UTS x 0.30 + UAS x 0.40 (NULL bila ada komponen yang kosong)
CREATE OR REPLACE VIEW v_nilai_siswa AS
SELECT n.id_nilai,
       s.id_siswa,
       s.nisn,
       s.nama          AS nama_siswa,
       k.id_kelas,
       k.nama          AS nama_kelas,
       k.tingkat,
       m.id_mapel,
       m.nama          AS nama_mapel,
       n.nilai_tugas,
       n.nilai_uts,
       n.nilai_uas,
       ROUND(n.nilai_tugas * 0.30 + n.nilai_uts * 0.30 + n.nilai_uas * 0.40, 2) AS nilai_akhir
FROM nilai_siswa n
JOIN siswa s ON s.id_siswa = n.id_siswa
JOIN kelas k ON k.id_kelas = s.id_kelas
JOIN mapel m ON m.id_mapel = n.id_mapel;
