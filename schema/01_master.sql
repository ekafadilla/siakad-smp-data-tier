-- ======================================================================
-- SIEJA - Skema modul Data Master (guru, mapel, kelas, siswa)
-- Urutan import: 00 -> 01 -> 02 -> 03 -> 04 (mengikuti ketergantungan foreign key).
-- ======================================================================
USE `sieja`;
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS guru (
  id_guru        INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nama           VARCHAR(100) NOT NULL,
  jenis_kelamin  ENUM('L','P') NOT NULL,
  nip            VARCHAR(18)  NULL,
  PRIMARY KEY (id_guru),
  UNIQUE KEY uq_guru_nip (nip)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS mapel (
  id_mapel  INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nama      VARCHAR(100) NOT NULL,
  PRIMARY KEY (id_mapel),
  UNIQUE KEY uq_mapel_nama (nama)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS kelas (
  id_kelas    INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nama        VARCHAR(10)  NOT NULL,
  wali_kelas  INT UNSIGNED NULL,
  tingkat     ENUM('VII','VIII','IX') NOT NULL,
  PRIMARY KEY (id_kelas),
  UNIQUE KEY uq_kelas_nama (nama),
  UNIQUE KEY uq_kelas_wali (wali_kelas),
  CONSTRAINT fk_kelas_wali FOREIGN KEY (wali_kelas) REFERENCES guru (id_guru)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS siswa (
  id_siswa       INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nama           VARCHAR(100) NOT NULL,
  jenis_kelamin  ENUM('L','P') NOT NULL,
  nisn           VARCHAR(10)  NOT NULL,
  id_kelas       INT UNSIGNED NOT NULL,
  PRIMARY KEY (id_siswa),
  UNIQUE KEY uq_siswa_nisn (nisn),
  KEY idx_siswa_kelas (id_kelas),
  CONSTRAINT fk_siswa_kelas FOREIGN KEY (id_kelas) REFERENCES kelas (id_kelas)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
