-- RouteMates tables. Every row that history depends on is kept: nothing is deleted with its parent.

CREATE TABLE IF NOT EXISTS accounts (
    id                BIGINT       NOT NULL AUTO_INCREMENT,
    email             VARCHAR(190) NOT NULL,
    password_hash     VARCHAR(255) NOT NULL,
    full_name         VARCHAR(100) NOT NULL,
    role              VARCHAR(10)  NOT NULL,
    status            VARCHAR(20)  NOT NULL,
    home_junction_id  BIGINT       NULL,
    home_label        VARCHAR(120) NULL,
    created_at        DATETIME     NOT NULL,
    updated_at        DATETIME     NOT NULL,
    -- 1 for the Admin and NULL for everyone else. UNIQUE allows many NULLs but only one 1.
    admin_slot        TINYINT GENERATED ALWAYS AS (IF(role = 'ADMIN', 1, NULL)) STORED,
    PRIMARY KEY (id),
    UNIQUE KEY one_account_per_email (email),
    UNIQUE KEY only_one_admin (admin_slot),
    KEY accounts_by_role_and_status (role, status),
    CONSTRAINT account_role CHECK (role IN ('STUDENT', 'DRIVER', 'ADMIN')),
    CONSTRAINT account_status CHECK (status IN
        ('PENDING_APPROVAL', 'ACTIVE', 'REJECTED', 'SUSPENDED', 'DEACTIVATED')),
    CONSTRAINT account_email_lowercase CHECK (BINARY email = BINARY LOWER(email))
) ENGINE=InnoDB CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

-- The browser holds a random token. Only its SHA-256 value is stored here.
CREATE TABLE IF NOT EXISTS sessions (
    token_hash  CHAR(64)  NOT NULL,
    account_id  BIGINT    NOT NULL,
    created_at  DATETIME  NOT NULL,
    last_seen   DATETIME  NOT NULL,
    expires_at  DATETIME  NOT NULL,
    PRIMARY KEY (token_hash),
    KEY sessions_by_account (account_id),
    CONSTRAINT session_account FOREIGN KEY (account_id) REFERENCES accounts (id)
) ENGINE=InnoDB;

-- Failed logins only. A successful login removes the failures of that email.
CREATE TABLE IF NOT EXISTS login_failures (
    id            BIGINT       NOT NULL AUTO_INCREMENT,
    email         VARCHAR(190) NOT NULL,
    address       VARCHAR(64)  NOT NULL,
    attempted_at  DATETIME     NOT NULL,
    PRIMARY KEY (id),
    KEY failures_by_email (email, attempted_at),
    KEY failures_by_address (address, attempted_at)
) ENGINE=InnoDB CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS vehicles (
    id                   BIGINT      NOT NULL AUTO_INCREMENT,
    driver_id            BIGINT      NOT NULL,
    category             VARCHAR(10) NOT NULL,
    make                 VARCHAR(40) NOT NULL,
    model                VARCHAR(40) NOT NULL,
    color                VARCHAR(30) NOT NULL,
    registration_number  VARCHAR(20) NOT NULL,
    passenger_capacity   INT         NOT NULL,
    status               VARCHAR(10) NOT NULL,
    created_at           DATETIME    NOT NULL,
    retired_at           DATETIME    NULL,
    -- A driver has at most one current vehicle, and a number plate has at most one current owner.
    current_driver       BIGINT GENERATED ALWAYS AS (IF(status IN ('PENDING', 'ACTIVE'), driver_id, NULL)) STORED,
    current_plate        VARCHAR(20) GENERATED ALWAYS AS
                             (IF(status IN ('PENDING', 'ACTIVE'), registration_number, NULL)) STORED,
    PRIMARY KEY (id),
    UNIQUE KEY one_current_vehicle_per_driver (current_driver),
    UNIQUE KEY one_current_owner_per_plate (current_plate),
    UNIQUE KEY vehicle_and_its_driver (id, driver_id),
    CONSTRAINT vehicle_driver FOREIGN KEY (driver_id) REFERENCES accounts (id),
    CONSTRAINT vehicle_category CHECK (category IN ('CAR', 'MOTORCYCLE')),
    CONSTRAINT vehicle_status CHECK (status IN ('PENDING', 'ACTIVE', 'REJECTED', 'RETIRED')),
    CONSTRAINT vehicle_capacity CHECK (
        (category = 'MOTORCYCLE' AND passenger_capacity = 1)
        OR (category = 'CAR' AND passenger_capacity BETWEEN 1 AND 14))
) ENGINE=InnoDB CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS ride_offers (
    id                 BIGINT       NOT NULL AUTO_INCREMENT,
    driver_id          BIGINT       NOT NULL,
    vehicle_id         BIGINT       NOT NULL,
    start_junction_id  BIGINT       NOT NULL,
    start_label        VARCHAR(120) NOT NULL,
    departure_at       DATETIME     NOT NULL,
    radius_m           INT          NOT NULL,
    detour_m           INT          NOT NULL,
    seats_offered      INT          NOT NULL,
    seats_available    INT          NOT NULL,
    status             VARCHAR(10)  NOT NULL,
    created_at         DATETIME     NOT NULL,
    updated_at         DATETIME     NOT NULL,
    PRIMARY KEY (id),
    KEY offers_by_status_and_time (status, departure_at),
    KEY offers_by_driver (driver_id, departure_at),
    -- The pair makes sure that the vehicle belongs to this driver.
    CONSTRAINT offer_vehicle FOREIGN KEY (vehicle_id, driver_id) REFERENCES vehicles (id, driver_id),
    CONSTRAINT offer_driver FOREIGN KEY (driver_id) REFERENCES accounts (id),
    CONSTRAINT offer_status CHECK (status IN ('ACTIVE', 'FULL', 'CANCELLED', 'COMPLETED')),
    CONSTRAINT offer_limits CHECK (radius_m >= 0 AND detour_m >= 0),
    CONSTRAINT offer_seats CHECK (seats_offered >= 1 AND seats_available BETWEEN 0 AND seats_offered),
    CONSTRAINT offer_full_means_no_seats CHECK (
        (status <> 'ACTIVE' OR seats_available > 0) AND (status <> 'FULL' OR seats_available = 0))
) ENGINE=InnoDB CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS ride_requests (
    id                  BIGINT       NOT NULL AUTO_INCREMENT,
    student_id          BIGINT       NOT NULL,
    pickup_junction_id  BIGINT       NOT NULL,
    pickup_label        VARCHAR(120) NOT NULL,
    departure_at        DATETIME     NOT NULL,
    status              VARCHAR(10)  NOT NULL,
    created_at          DATETIME     NOT NULL,
    updated_at          DATETIME     NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY request_and_its_student (id, student_id),
    KEY requests_by_status_and_time (status, departure_at),
    KEY requests_by_student (student_id, departure_at),
    CONSTRAINT request_student FOREIGN KEY (student_id) REFERENCES accounts (id),
    CONSTRAINT request_status CHECK (status IN ('ACTIVE', 'BOOKED', 'CANCELLED', 'COMPLETED'))
) ENGINE=InnoDB CHARACTER SET utf8mb4;

-- One booking is always one seat. The distances are copied from the match, so history stays readable.
CREATE TABLE IF NOT EXISTS bookings (
    id                BIGINT       NOT NULL AUTO_INCREMENT,
    offer_id          BIGINT       NOT NULL,
    request_id        BIGINT       NOT NULL,
    student_id        BIGINT       NOT NULL,
    status            VARCHAR(10)  NOT NULL,
    pickup_m          INT          NOT NULL,
    to_uet_m          INT          NOT NULL,
    detour_m          INT          NOT NULL,
    reason            VARCHAR(200) NULL,
    created_at        DATETIME     NOT NULL,
    updated_at        DATETIME     NOT NULL,
    open_student      BIGINT GENERATED ALWAYS AS (IF(status IN ('PENDING', 'ACCEPTED'), student_id, NULL)) STORED,
    accepted_request  BIGINT GENERATED ALWAYS AS (IF(status = 'ACCEPTED', request_id, NULL)) STORED,
    PRIMARY KEY (id),
    UNIQUE KEY one_open_booking_per_offer_and_student (offer_id, open_student),
    UNIQUE KEY one_accepted_booking_per_request (accepted_request),
    KEY bookings_by_student (student_id, status),
    KEY bookings_by_request (request_id, status),
    CONSTRAINT booking_offer FOREIGN KEY (offer_id) REFERENCES ride_offers (id),
    CONSTRAINT booking_request FOREIGN KEY (request_id, student_id) REFERENCES ride_requests (id, student_id),
    CONSTRAINT booking_status CHECK (status IN ('PENDING', 'ACCEPTED', 'REJECTED', 'CANCELLED', 'COMPLETED'))
) ENGINE=InnoDB CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS notifications (
    id          BIGINT       NOT NULL AUTO_INCREMENT,
    account_id  BIGINT       NOT NULL,
    message     VARCHAR(300) NOT NULL,
    link        VARCHAR(100) NOT NULL,
    created_at  DATETIME     NOT NULL,
    read_at     DATETIME     NULL,
    PRIMARY KEY (id),
    KEY notifications_by_account (account_id, read_at),
    CONSTRAINT notification_account FOREIGN KEY (account_id) REFERENCES accounts (id)
) ENGINE=InnoDB CHARACTER SET utf8mb4;

-- The application only ever adds rows here.
CREATE TABLE IF NOT EXISTS audit_logs (
    id           BIGINT       NOT NULL AUTO_INCREMENT,
    admin_id     BIGINT       NOT NULL,
    action       VARCHAR(40)  NOT NULL,
    record_type  VARCHAR(20)  NOT NULL,
    record_id    BIGINT       NOT NULL,
    details      VARCHAR(300) NOT NULL,
    reason       VARCHAR(200) NOT NULL,
    created_at   DATETIME     NOT NULL,
    PRIMARY KEY (id),
    KEY audit_by_time (created_at),
    CONSTRAINT audit_admin FOREIGN KEY (admin_id) REFERENCES accounts (id)
) ENGINE=InnoDB CHARACTER SET utf8mb4;
