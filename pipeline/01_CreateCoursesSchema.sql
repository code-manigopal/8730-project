-- ============================================================================
-- university_enrolment_db — Courses schema (MySQL Workbench)
-- ----------------------------------------------------------------------------
-- Grain: one row per course (matches Processed_Data course-level rows).
-- UniversityID / CityID are soft references to documents in Firestore /
-- MongoDB Atlas respectively — MySQL can't enforce a cross-engine FK
-- constraint, so these are plain indexed columns, not FOREIGN KEY clauses.
-- The merge script is what actually joins across the three stores.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS university_enrolment_db
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE university_enrolment_db;

DROP TABLE IF EXISTS Courses;

CREATE TABLE Courses (
    CourseID                     INT AUTO_INCREMENT PRIMARY KEY,

    -- soft references (resolved at merge time, not enforced by MySQL)
    UniversityID                 VARCHAR(64)     NOT NULL,   -- Firestore doc ID
    CityID                       VARCHAR(64)     NOT NULL,   -- Mongo doc ID

    CourseName                   VARCHAR(255)    NOT NULL,
    CourseType                   ENUM(
                                      'Full-Time',
                                      'Part-Time',
                                      'Distance Learning',
                                      'Dual Degree',
                                      'Executive MBA'
                                  )               NOT NULL,

    NumberOfIntakes              TINYINT UNSIGNED,
    DurationMonths               TINYINT UNSIGNED,
    InternationalTuitionFeeCAD   DECIMAL(10, 2),

    CreatedAt                    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_university (UniversityID),
    INDEX idx_city (CityID),

    -- a university shouldn't have the exact same course name + type twice
    UNIQUE KEY uq_course (UniversityID, CourseName, CourseType)
);