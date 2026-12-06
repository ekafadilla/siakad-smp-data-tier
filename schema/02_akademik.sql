-- ======================================================================
-- SIEJA - Skema modul Akademik (hari, ampu_mapel, jadwal)
-- Urutan import: 00 -> 01 -> 02 -> 03 -> 04 (mengikuti ketergantungan foreign key).
-- ======================================================================
USE `sieja`;
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS hari (
  id_hari  INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nama     VARCHAR(10) NOT NULL,
  PRIMARY KEY (id_hari),
  UNIQUE KEY uq_hari_nama (nama)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS ampu_mapel (
  id_ampu   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_guru   INT UNSIGNED NOT NULL,
  id_mapel  INT UNSIGNED NOT NULL,
  PRIMARY KEY (id_ampu),
  UNIQUE KEY uq_ampu_guru_mapel (id_guru, id_mapel),
  KEY idx_ampu_mapel (id_mapel),
  CONSTRAINT fk_ampu_guru  FOREIGN KEY (id_guru)  REFERENCES guru (id_guru)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_ampu_mapel FOREIGN KEY (id_mapel) REFERENCES mapel (id_mapel)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Bentrok pada rentang waktu yang tumpang tindih tidak bisa dicegah UNIQUE.
-- Validasi tumpang tindih dilakukan di JadwalService (PHP), dalam transaksi.
CREATE TABLE IF NOT EXISTS jadwal (
  id_jadwal      INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_ampu        INT UNSIGNED NOT NULL,
  id_hari        INT UNSIGNED NOT NULL,
  id_kelas       INT UNSIGNED NOT NULL,
  waktu_mulai    TIME NOT NULL,
  waktu_selesai  TIME NOT NULL,
  PRIMARY KEY (id_jadwal),
  UNIQUE KEY uq_jadwal_kelas_slot (id_kelas, id_hari, waktu_mulai),
  KEY idx_jadwal_ampu (id_ampu, id_hari, waktu_mulai),
  KEY idx_jadwal_hari (id_hari),
  CONSTRAINT chk_jadwal_waktu CHECK (waktu_mulai < waktu_selesai),
  CONSTRAINT fk_jadwal_ampu  FOREIGN KEY (id_ampu)  REFERENCES ampu_mapel (id_ampu)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_jadwal_hari  FOREIGN KEY (id_hari)  REFERENCES hari (id_hari)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_jadwal_kelas FOREIGN KEY (id_kelas) REFERENCES kelas (id_kelas)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
